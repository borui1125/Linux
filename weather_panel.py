import json
import threading

from weather_service import get_weather, get_weather_text

SPEECH_LOCK = threading.Lock()


def send_json(handler, data, status=200):
    body = json.dumps(
        data, ensure_ascii=False
    ).encode("utf-8")

    handler.send_response(status)
    handler.send_header(
        "Content-Type", "application/json; charset=utf-8"
    )
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.end_headers()
    handler.wfile.write(body)


def handle_weather(handler):
    try:
        send_json(handler, get_weather())
    except Exception as error:
        print("天氣查詢失敗：", error, flush=True)
        send_json(handler, {
            "error": "目前無法取得天氣資訊"
        }, 503)


def handle_speech(handler):
    if handler.headers.get("X-Mamba-Action") != "speak":
        send_json(handler, {"error": "不允許的請求"}, 403)
        return

    if not SPEECH_LOCK.acquire(blocking=False):
        send_json(handler, {"error": "正在語音播報中"}, 409)
        return

    try:
        from tts_service import speak, get_time_text

        if handler.path.split("?", 1)[0] == "/api/speak/time":
            text = get_time_text()
        else:
            text = get_weather_text()

        speak(text)
        send_json(handler, {"message": "語音播報完成"})

    except Exception as error:
        print("語音播報失敗：", error, flush=True)
        send_json(handler, {
            "error": "語音播報失敗，請檢查網路或音訊設備"
        }, 503)

    finally:
        SPEECH_LOCK.release()


def speak_morning():
    try:
        from tts_service import speak, get_time_text

        with SPEECH_LOCK:
            text = (
                get_time_text()
                + get_weather_text().removeprefix("老大，")
            )
            speak(text)

    except Exception as error:
        print("早安播報失敗：", error, flush=True)
