"""Private friend authorization and wake admission. No hardware imports."""
import hashlib
import os
from pathlib import Path
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from threading import Lock

SESSION_AGE = 7 * 86400
COOLDOWN = 30
GLOBAL_WINDOW = 300
GLOBAL_LIMIT = 4
SOUNDS = frozenset(("wakeup.wav", "alarm.aiff", "man.mp3"))


class Rejected(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def digest(value):
    return hashlib.sha256(value.encode("ascii")).hexdigest()


def valid_secret(value):
    return isinstance(value, str) and len(value) == 43 and all(
        c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in value
    )


class Gate:
    def __init__(self, db_path, clock=time.time):
        self.path, self.clock = Path(db_path), clock
        self.lock = Lock()
        self.playing = False
        fd = os.open(self.path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        os.fchmod(fd, 0o600)
        os.close(fd)
        with self.tx() as db:
            db.execute("CREATE TABLE IF NOT EXISTS settings (id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL)")
            db.execute("INSERT OR IGNORE INTO settings VALUES (1,0)")
            db.execute("""CREATE TABLE IF NOT EXISTS friends (
                id TEXT PRIMARY KEY, name TEXT NOT NULL, secret TEXT UNIQUE NOT NULL,
                expires INTEGER NOT NULL, revoked INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                secret TEXT PRIMARY KEY, friend_id TEXT UNIQUE NOT NULL REFERENCES friends(id),
                expires INTEGER NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS wakes (
                id INTEGER PRIMARY KEY, friend_id TEXT NOT NULL REFERENCES friends(id), request_id TEXT NOT NULL,
                ts INTEGER NOT NULL, sound TEXT NOT NULL, result TEXT NOT NULL, UNIQUE(friend_id, request_id))""")
            db.execute("CREATE INDEX IF NOT EXISTS wakes_ts ON wakes(ts)")
            # A start may have reached the hardware before a process stopped. Never replay it.
            db.execute("UPDATE wakes SET result='interrupted' WHERE result='pending'")

    @contextmanager
    def tx(self):
        db = sqlite3.connect(self.path, timeout=5)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        finally:
            db.close()

    def now(self):
        return int(self.clock())

    def create(self, name, seconds):
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 40 or not name.strip().isprintable():
            raise Rejected(400, "invalid_name")
        if type(seconds) is not int or not 60 <= seconds <= 90 * 86400:
            raise Rejected(400, "invalid_expiry")
        name = name.strip()
        token, friend, expires = secrets.token_urlsafe(32), str(uuid.uuid4()), self.now() + seconds
        with self.tx() as db:
            db.execute("INSERT INTO friends(id,name,secret,expires) VALUES (?,?,?,?)", (friend, name, digest(token), expires))
        return {"id": friend, "name": name, "token": token, "expires": expires}

    def expire_or_revoke(self, friend):
        if not isinstance(friend, str) or len(friend) != 36:
            raise Rejected(400, "invalid_friend")
        with self.lock, self.tx() as db:
            if not db.execute("UPDATE friends SET revoked=1 WHERE id=?", (friend,)).rowcount:
                raise Rejected(404, "not_found")
            db.execute("DELETE FROM sessions WHERE friend_id=?", (friend,))

    def set_enabled(self, enabled):
        if type(enabled) is not bool:
            raise Rejected(400, "invalid_enabled")
        with self.lock, self.tx() as db:
            db.execute("UPDATE settings SET enabled=? WHERE id=1", (enabled,))

    def login(self, token):
        if not valid_secret(token):
            raise Rejected(401, "invalid_token")
        now = self.now()
        session = secrets.token_urlsafe(32)
        with self.tx() as db:
            friend = db.execute("SELECT id,expires FROM friends WHERE secret=? AND expires>? AND revoked=0", (digest(token), now)).fetchone()
            if not friend:
                raise Rejected(401, "invalid_token")
            until = min(friend["expires"], now + SESSION_AGE)
            # One browser session per friend. Signing in again rotates the cookie.
            db.execute("INSERT OR REPLACE INTO sessions(secret,friend_id,expires) VALUES (?,?,?)", (digest(session), friend["id"], until))
        return session, until - now

    def _friend(self, db, session):
        if not valid_secret(session):
            raise Rejected(401, "sign_in")
        row = db.execute("""SELECT f.id,f.name FROM sessions s JOIN friends f ON f.id=s.friend_id
            WHERE s.secret=? AND s.expires>? AND f.expires>? AND f.revoked=0""",
            (digest(session), self.now(), self.now())).fetchone()
        if not row:
            raise Rejected(401, "sign_in")
        return row

    def session(self, session):
        with self.tx() as db:
            self._friend(db, session)
            return {"enabled": bool(db.execute("SELECT enabled FROM settings WHERE id=1").fetchone()[0])}

    def result(self, session, request_id):
        if not isinstance(request_id, str) or len(request_id) != 36:
            raise Rejected(400, "invalid_request")
        with self.tx() as db:
            friend = self._friend(db, session)
            row = db.execute("SELECT result FROM wakes WHERE friend_id=? AND request_id=?",
                             (friend["id"], request_id)).fetchone()
            if not row:
                raise Rejected(404, "not_found")
            return {"result": row["result"]}

    def revoke_session(self, session):
        if valid_secret(session):
            with self.tx() as db:
                db.execute("DELETE FROM sessions WHERE secret=?", (digest(session),))

    def owner_state(self):
        with self.tx() as db:
            return {
                "enabled": bool(db.execute("SELECT enabled FROM settings WHERE id=1").fetchone()[0]),
                "friends": [dict(x) for x in db.execute("SELECT id,name,expires,revoked FROM friends ORDER BY rowid DESC LIMIT 100")],
                "wakes": [dict(x) for x in db.execute("""SELECT w.ts,w.sound,w.result,f.name FROM wakes w
                  JOIN friends f ON f.id=w.friend_id ORDER BY w.id DESC LIMIT 100""")]
            }

    def admit(self, session, request_id, sound, on_dispatch):
        # The callback only queues playback. It must return promptly and must not call Gate.
        if not isinstance(request_id, str):
            raise Rejected(400, "invalid_request")
        try:
            if str(uuid.UUID(request_id, version=4)) != request_id:
                raise ValueError
        except (ValueError, AttributeError):
            raise Rejected(400, "invalid_request") from None
        if not isinstance(sound, str) or sound not in SOUNDS:
            raise Rejected(400, "invalid_sound")
        with self.lock:
            now = self.now()
            with self.tx() as db:
                friend = self._friend(db, session)
                if not db.execute("SELECT enabled FROM settings WHERE id=1").fetchone()[0]:
                    raise Rejected(403, "disabled")
                repeat = db.execute("SELECT id,sound,result FROM wakes WHERE friend_id=? AND request_id=?",
                                    (friend["id"], request_id)).fetchone()
                if repeat:
                    if repeat["sound"] != sound:
                        raise Rejected(409, "request_mismatch")
                    return {"id": repeat["id"], "result": repeat["result"], "duplicate": True}
                last = db.execute("SELECT max(ts) FROM wakes").fetchone()[0]
                if self.playing or (last is not None and now - last < COOLDOWN):
                    raise Rejected(429, "cooldown")
                if db.execute("SELECT count(*) FROM wakes WHERE ts>?", (now - GLOBAL_WINDOW,)).fetchone()[0] >= GLOBAL_LIMIT:
                    raise Rejected(429, "global_limit")
                event_id = db.execute("INSERT INTO wakes(friend_id,request_id,ts,sound,result) VALUES (?,?,?,?,'pending')",
                                      (friend["id"], request_id, now, sound)).lastrowid
            self.playing = True
            try:
                on_dispatch(event_id, friend["name"], sound)
            except Exception:
                self.playing = False
                with self.tx() as db:
                    db.execute("UPDATE wakes SET result='failed' WHERE id=?", (event_id,))
                raise Rejected(503, "playback_failed") from None
            return {"id": event_id, "result": "pending", "duplicate": False}

    def finished(self, event_id, ok):
        with self.lock:
            try:
                with self.tx() as db:
                    db.execute("UPDATE wakes SET result=? WHERE id=? AND result='pending'", ("completed" if ok else "failed", event_id))
            finally:
                self.playing = False
