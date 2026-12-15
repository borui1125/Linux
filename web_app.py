import json
import os
import mimetypes
import threading
import time
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from led_controller import LedControllerError, led_controller
import sqlite3
from friend_gate import Gate
from friend_http import FriendSurface, PrivateFriendServer


ROOT = Path(__file__).parent
AUDIO_DIR = ROOT / "audio"
HOST = "127.0.0.1"
PORT = 8000
friend_surface = None

state = {
    "friend_wake": None,
    "friend_last_at": None,
    "friend_playing": False,
    "led_on": False,
    "awake": False,
    "alarm_time": None,
    "timer_deadline": None,
    "events": [],
    "message": "系統已啟動",
}
state_lock = threading.Lock()

GPIO_ENABLED = os.getenv("GPIO_ENABLED", "0") == "1"
hardware_led = None
gpio_factory = None


class GPIOControlError(RuntimeError):
    pass


def init_gpio():
    print("LED 控制模式：", led_controller.mode)


def apply_led(on):
    led_controller.set_power(on)
    state["led_on"] = on
    mode = "（實體）" if led_controller.mode == "ws281x" else "（模擬）"
    state["message"] = (
        "LED 已開啟" if on else "LED 已關閉"
    ) + mode
    add_event("led_on" if on else "led_off", state["message"])


SOUND_FILES = {
    "wake": "man.mp3",
    "led_on": "what.mp3",
    "led_off": "manbaout.mp3",
    "alarm": "alarm.aiff",
    "timer": "timer.aiff",
}


def add_event(kind, message):
    sound = SOUND_FILES.get(kind)
    if sound and sound_path(sound).is_file():
        state["events"].append({"audio": sound, "message": message})


def sound_path(filename):
    if filename.lower().endswith(".mp3"):
        return ROOT / "mp3" / filename
    return AUDIO_DIR / filename


def play_physical_alarm():
    try:
        from audio_player import play_audio
        print("實體鬧鐘開始播放", flush=True)
        play_audio("wakeup.wav")
        print("實體鬧鐘播放完成", flush=True)

        from weather_panel import speak_morning
        speak_morning()
    except Exception as error:
        print(f"實體鬧鐘播放失敗：{error}", flush=True)


def scheduler():
    while True:
        now = datetime.now()
        monotonic_now = time.monotonic()

        with state_lock:
            alarm_time = state["alarm_time"]
            timer_deadline = state["timer_deadline"]

            if alarm_time is not None and now >= alarm_time:
                state["alarm_time"] = None

                try:
                    led_controller.set_power(True)
                    state["led_on"] = True
                except Exception as error:
                    print(f"鬧鐘開燈失敗：{error}", flush=True)

                state["message"] = "鬧鐘時間到了！快起床！"

                threading.Thread(
                    target=play_physical_alarm,
                    daemon=True
                ).start()

            if timer_deadline is not None and monotonic_now >= timer_deadline:
                state["timer_deadline"] = None
                state["message"] = "倒數計時結束！"
                add_event("timer", state["message"])

        time.sleep(0.2)


def current_status(consume_events=False):
    with state_lock:
        timer_deadline = state["timer_deadline"]
        result = {
            "current_time": datetime.now().strftime("%H:%M:%S"),
            "friend_wake": state["friend_wake"],
            "friend_playing": state["friend_playing"],
            "led_on": state["led_on"],
            "led_mode": led_controller.mode,
            "awake": state["awake"],
            "alarm_time": (
                state["alarm_time"].strftime("%Y-%m-%d %H:%M")
                if state["alarm_time"]
                else None
            ),
            "timer_remaining": (
                max(0, round(timer_deadline - time.monotonic()))
                if timer_deadline is not None
                else None
            ),
            "message": state["message"],
            "events": list(state["events"]) if consume_events else [],
        }
        if consume_events:
            state["events"].clear()
        return result


class MambaHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 16384:
                raise ValueError("請求內容大小無效")
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            raise ValueError("請求內容不是有效的 JSON") from error

    def do_GET(self):
        if friend_surface and friend_surface.owner(self):
            return
        path = urlsplit(self.path).path
        if path in ("/", "/index.html"):
            self.send_file(ROOT / "index.html", "text/html; charset=utf-8")
        elif path == "/api/status":
            self.send_json(200, current_status(consume_events=True))
        elif path.startswith("/audio/"):
            filename = path[len("/audio/"):]
            if filename not in SOUND_FILES.values():
                self.send_json(404, {"error": "找不到音效"})
                return
            audio_path = sound_path(filename)
            self.send_file(
                audio_path,
                mimetypes.guess_type(filename)[0] or "audio/aiff",
            )
        else:
            self.send_json(404, {"error": "找不到此頁面"})

    def do_POST(self):
        if friend_surface and friend_surface.owner(self):
            return
        path = urlsplit(self.path).path
        try:
            data = self.read_json()
            if not isinstance(data, dict):
                raise ValueError("請求內容格式錯誤")

            if path == "/api/led":
                self.set_led(data)
            elif path == "/api/voice":
                self.handle_voice(data)
            elif path == "/api/timer":
                self.set_timer(data)
            elif path == "/api/alarm":
                self.set_alarm(data)
            elif path == "/api/cancel":
                self.cancel_timers()
            else:
                self.send_json(404, {"error": "找不到此功能"})
                return

            self.send_json(200, current_status())
        except ValueError as error:
            self.send_json(400, {"error": str(error)})
        except LedControllerError as error:
            self.send_json(500, {"error": str(error)})

    def set_led(self, data):
        led_on = data.get("on")
        if not isinstance(led_on, bool):
            raise ValueError("LED 狀態必須是開啟或關閉")

        with state_lock:
            apply_led(led_on)

    def handle_voice(self, data):
        text = data.get("text")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("沒有收到語音辨識文字")
        text = "".join(text.split())

        with state_lock:
            if not state["awake"]:
                if "老大" in text:
                    state["awake"] = True
                    state["message"] = "喚醒成功，請說開燈或關燈"
                    add_event("wake", "老大，我在！")
                else:
                    state["message"] = "尚未喚醒，請先說「老大」"
                return

            if "開燈" in text and "關燈" in text:
                state["message"] = "同時偵測到開燈與關燈，請重新說一次"
            elif "開燈" in text:
                apply_led(True)
                state["awake"] = False
            elif "關燈" in text:
                apply_led(False)
                state["awake"] = False
            elif "取消" in text:
                state["awake"] = False
                state["message"] = "已取消本次操作"
            else:
                state["message"] = "無法辨識有效指令，請再說一次"

    def set_timer(self, data):
        try:
            seconds = float(data.get("seconds"))
        except (TypeError, ValueError) as error:
            raise ValueError("請輸入有效的倒數秒數") from error
        if not 0 < seconds <= 86400:
            raise ValueError("倒數秒數需大於 0 且不超過 86400 秒")

        with state_lock:
            state["timer_deadline"] = time.monotonic() + seconds
            state["message"] = f"倒數 {seconds:g} 秒開始"

    def set_alarm(self, data):
        value = data.get("time")
        if not isinstance(value, str):
            raise ValueError("請輸入鬧鐘時間")
        try:
            chosen = datetime.strptime(value, "%H:%M").time()
        except ValueError as error:
            raise ValueError("鬧鐘時間格式錯誤") from error

        now = datetime.now()
        target = now.replace(
            hour=chosen.hour,
            minute=chosen.minute,
            second=0,
            microsecond=0,
        )
        if target <= now:
            target += timedelta(days=1)

        with state_lock:
            state["alarm_time"] = target
            state["message"] = f"鬧鐘已設定：{target:%Y-%m-%d %H:%M}"

    def cancel_timers(self):
        with state_lock:
            state["alarm_time"] = None
            state["timer_deadline"] = None
            state["message"] = "已取消鬧鐘與倒數"

    def send_file(self, path, content_type):
        if not path.is_file():
            self.send_json(404, {"error": "找不到檔案"})
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))



def start_friend_playback(name, sound, completed):
    if not sound_path(sound).is_file():
        raise FileNotFoundError("configured sound file is unavailable")
    with state_lock:
        now = time.monotonic()
        last = state["friend_last_at"]

        if state["friend_playing"] or (
            last is not None and now - last < 30
        ):
            raise RuntimeError("existing playback lock is active")

        apply_led(True)
        state["friend_last_at"] = now
        state["friend_playing"] = True
        state["friend_wake"] = {
            "name": name,
            "time": datetime.now().isoformat(timespec="seconds"),
            "sound": sound,
            "status": "playing",
        }
        state["message"] = f"{name} 正在叫你起床！"

    def playback():
        result = "completed"
        try:
            from audio_player import play_audio
            play_audio(sound)
        except Exception as error:
            result = "failed"
            print(f"好友音效播放失敗：{error}", flush=True)
        finally:
            with state_lock:
                state["friend_playing"] = False
                state["friend_wake"]["status"] = result
            completed(result == "completed")

    threading.Thread(
        target=playback, daemon=True
    ).start()


def configure_friends():
    state_dir = Path(os.environ["MAMBA_FRIEND_STATE_DIR"])
    if not state_dir.is_absolute() or not state_dir.is_dir() or state_dir.stat().st_mode & 0o077:
        raise ValueError("friend state directory must exist and be private")
    owner_token = (state_dir / "owner.key").read_text(encoding="ascii").strip()
    gate = Gate(state_dir / "friends.sqlite3")
    def dispatch(event, name, sound):
        start_friend_playback(name, sound, lambda ok: gate.finished(event, ok))
    return FriendSurface(gate, dispatch,
                         os.environ["MAMBA_FRIEND_ORIGIN"],
                         os.environ["MAMBA_OWNER_ORIGIN"],
                         owner_token)


if __name__ == "__main__":
    init_gpio()
    threading.Thread(target=scheduler, daemon=True).start()
    server = ThreadingHTTPServer((HOST, PORT), MambaHandler)
    print(f"Mamba-IoT 網頁控制台：http://{HOST}:{PORT}")
    print("按 Ctrl+C 結束服務")
    print("LED 控制模式：", "WS2812B" if led_controller.mode == "ws281x" else "模擬")
    friend_server = None
    try:
        friend_surface = configure_friends()
        friend_server = PrivateFriendServer((HOST, 8001), friend_surface.guest_handler())
        threading.Thread(target=friend_server.serve_forever, daemon=True).start()
        print("好友叫醒服務：http://127.0.0.1:8001")
    except (KeyError, ValueError, OSError, RuntimeError, sqlite3.Error):
        friend_surface = None
        if friend_server:
            friend_server.server_close()
            friend_server = None
        print("未啟用好友管理：請檢查私有狀態目錄與本機服務設定")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n系統已安全結束")
    finally:
        if friend_server:
            friend_server.shutdown()
            friend_server.server_close()
        server.server_close()
