"""Mamba friend HTTP surface. Only exact route/method matches; no fallback to owner."""
from collections import deque
from http.cookies import SimpleCookie, CookieError
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hmac
import json
from pathlib import Path
import sqlite3
from threading import BoundedSemaphore, Lock
import time
from urllib.parse import urlsplit

from friend_gate import Rejected, valid_secret

COOKIE = "__Secure-mamba_friend"
ATTRS = "Path=/api/friend; Secure; HttpOnly; SameSite=Strict"
ROOT = Path(__file__).resolve().parent
CSP = "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"


class Burst:
    def __init__(self, limit):
        self.limit = limit
        self.events = deque()
        self.lock = Lock()

    def check(self):
        with self.lock:
            now = time.monotonic()
            while self.events and self.events[0] <= now - 60:
                self.events.popleft()
            if len(self.events) >= self.limit:
                raise Rejected(429, "traffic_limit")
            self.events.append(now)


class PrivateFriendServer(ThreadingHTTPServer):
    def __init__(self, address, handler):
        if address[0] != "127.0.0.1":
            raise ValueError("friend listener must use loopback")
        self.slots = BoundedSemaphore(12)
        super().__init__(address, handler)

    def process_request(self, request, address):
        request.settimeout(5)
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            super().process_request(request, address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, address):
        try:
            super().process_request_thread(request, address)
        finally:
            self.slots.release()


def reply(handler, status, data, mime=None, cookie=None):
    body = data if mime else json.dumps(data, ensure_ascii=False).encode()
    handler.send_response(status)
    handler.send_header("Content-Type", mime or "application/json; charset=utf-8")
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.send_header("Content-Security-Policy", CSP)
    handler.send_header("X-Frame-Options", "DENY")
    handler.send_header("Connection", "close")
    if cookie:
        handler.send_header("Set-Cookie", cookie)
    handler.end_headers()
    handler.close_connection = True
    if handler.command != "HEAD":
        handler.wfile.write(body)


def json_body(handler):
    sizes = handler.headers.get_all("Content-Length") or []
    if handler.headers.get("Transfer-Encoding") or len(sizes) != 1 or not 1 <= len(sizes[0]) <= 4 or not sizes[0].isascii() or not sizes[0].isdigit():
        raise Rejected(400, "invalid_body")
    size = int(sizes[0])
    if size < 2 or size > 2048:
        raise Rejected(413, "invalid_body")
    if handler.headers.get_content_type() != "application/json":
        raise Rejected(415, "invalid_type")
    try:
        data = json.loads(handler.rfile.read(size))
    except (ValueError, UnicodeError, TimeoutError, RecursionError):
        raise Rejected(400, "invalid_body") from None
    if not isinstance(data, dict):
        raise Rejected(400, "invalid_body")
    return data


def cookie_value(handler):
    raw = handler.headers.get("Cookie", "")
    if len(raw) > 4096:
        return ""
    try:
        cookie = SimpleCookie(raw).get(COOKIE)
        return cookie.value if cookie else ""
    except CookieError:
        return ""


def asset(handler, name):
    mime = {"js": "text/javascript", "css": "text/css", "html": "text/html"}[name.rsplit(".",1)[1]]
    reply(handler, 200, (ROOT / name).read_bytes(), mime + "; charset=utf-8")


def form_origin(handler, origin):
    if handler.headers.get_all("Origin") != [origin]:
        raise Rejected(403, "origin")


class FriendSurface:
    def __init__(self, gate, wake, friend_origin, owner_origin, owner_token):
        self.gate, self.wake = gate, wake
        self.friend_origin, self.owner_origin = friend_origin, owner_origin
        if friend_origin == owner_origin or not all(urlsplit(x).scheme == "https" for x in (friend_origin, owner_origin)):
            raise ValueError("two different HTTPS origins are required")
        if not valid_secret(owner_token):
            raise ValueError("owner credential must be a generated secret")
        self.owner_auth = ("Bearer " + owner_token).encode()
        self.friend_http, self.login_http, self.owner_http = Burst(180), Burst(20), Burst(90)

    def guest_handler(self):
        surface = self
        class Guest(BaseHTTPRequestHandler):
            server_version = "MambaFriend"
            sys_version = ""

            def log_message(self, *args):
                # Never log URL input, credentials or session cookies.
                pass

            def do_GET(self):
                self.dispatch()

            def do_POST(self):
                self.dispatch()

            def dispatch(self):
                try:
                    surface.guest(self)
                except Rejected as e:
                    reply(self, e.status, {"error": e.code})
                except (sqlite3.Error, OSError):
                    self.close_connection = True
                    try:
                        reply(self, 503, {"error": "unavailable"})
                    except OSError:
                        pass
        return Guest

    def guest(self, handler):
        route = (handler.command, handler.path)
        self.friend_http.check()
        pages = {("GET", "/"): "friend.html", ("GET", "/friend.js"): "friend.js",
                 ("GET", "/friend.css"): "friend.css"}
        if route in pages:
            return asset(handler, pages[route])
        namespace = "/api/friend/"
        if route == ("GET", namespace + "session"):
            return reply(handler, 200, self.gate.session(cookie_value(handler)))
        posts = {namespace + name for name in ("login", "logout", "wake", "result")}
        if handler.command != "POST" or handler.path not in posts:
            raise Rejected(404, "not_found")
        form_origin(handler, self.friend_origin)
        if handler.path == namespace + "login":
            self.login_http.check()
        data = json_body(handler)
        if handler.path == namespace + "login":
            secret, age = self.gate.login(data.get("token"))
            return reply(handler, 200, self.gate.session(secret), cookie=f"{COOKIE}={secret}; Max-Age={age}; {ATTRS}")
        if handler.path == namespace + "logout":
            self.gate.revoke_session(cookie_value(handler))
            return reply(handler, 200, {"ok": True}, cookie=f"{COOKIE}=; Max-Age=0; {ATTRS}")
        if handler.path == namespace + "result":
            return reply(handler, 200, self.gate.result(cookie_value(handler), data.get("request_id")))
        result = self.gate.admit(cookie_value(handler), data.get("request_id"),
                                 data.get("sound", "wakeup.wav"), self.wake)
        return reply(handler, 200 if result["duplicate"] else 202, result)

    def owner(self, handler):
        """Called only from the private owner listener. False means existing route."""
        if not (handler.path in ("/friends", "/owner-friends.js", "/friend.css")
                or handler.path.startswith("/api/owner/friends")):
            return False
        try:
            self.owner_http.check()
            if handler.command == "GET":
                if handler.path == "/friends":
                    asset(handler, "owner-friends.html")
                    return True
                if handler.path in ("/owner-friends.js", "/friend.css"):
                    asset(handler, handler.path[1:])
                    return True
            if not hmac.compare_digest(handler.headers.get("Authorization", "").encode(), self.owner_auth):
                raise Rejected(401, "owner_required")
            p = handler.path
            c = handler.command
            if (c, p) == ("GET", "/api/owner/friends"):
                reply(handler, 200, self.gate.owner_state())
                return True
            if c != "POST" or p not in ("/api/owner/friends/create", "/api/owner/friends/revoke", "/api/owner/friends/enabled"):
                raise Rejected(404, "not_found")
            form_origin(handler, self.owner_origin)
            data = json_body(handler)
            if p.endswith("/create"):
                reply(handler, 201, self.gate.create(data.get("name"), data.get("seconds")))
            elif p.endswith("/revoke"):
                self.gate.expire_or_revoke(data.get("id"))
                reply(handler, 200, {"ok": True})
            else:
                self.gate.set_enabled(data.get("enabled"))
                reply(handler, 200, {"ok": True})
        except Rejected as e:
            reply(handler, e.status, {"error": e.code})
        except sqlite3.Error:
            reply(handler, 503, {"error": "unavailable"})
        return True
