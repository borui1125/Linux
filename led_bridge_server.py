import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

from led_controller import LedControllerError, led_controller


HOST = "127.0.0.1"
PORT = 8765
led_lock = threading.Lock()


class LedBridgeHandler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if urlsplit(self.path).path == "/health":
            self.send_json(200, {"ok": True, "mode": led_controller.mode})
            return
        self.send_json(404, {"error": "找不到此功能"})

    def do_POST(self):
        if urlsplit(self.path).path != "/api/led":
            self.send_json(404, {"error": "找不到此功能"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 1024:
                raise ValueError("請求內容大小無效")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict) or not isinstance(payload.get("on"), bool):
                raise ValueError("LED 狀態必須是開啟或關閉")

            on = payload["on"]
            with led_lock:
                led_controller.set_power(on)
            self.send_json(200, {"led_on": on})
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            self.send_json(400, {"error": str(error)})
        except LedControllerError as error:
            self.send_json(503, {"error": str(error)})

    def log_message(self, format_string, *args):
        print("%s - %s" % (self.address_string(), format_string % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer((HOST, PORT), LedBridgeHandler)
    print(f"LED bridge listening on {HOST}:{PORT} (SSH tunnel only)")
    print("LED mode:", led_controller.mode)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nLED bridge shutting down")
    finally:
        server.server_close()
        led_controller.close()
