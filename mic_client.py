import argparse
import json
import time
import urllib.request

API = "http://127.0.0.1:8000/api/voice"
armed_until = 0


def play_reply(text, result):
    message = result.get("message", "")

    if result.get("friend_playing"):
        return

    sound = None

    if text == "老大" and message.startswith("喚醒成功"):
        sound = "man.mp3"
    elif text == "開燈" and message.startswith("LED 已開啟"):
        sound = "what.mp3"
    elif text == "關燈" and message.startswith("LED 已關閉"):
        sound = "manbaout.mp3"

    if sound:
        try:
            from audio_player import play_audio
            play_audio(sound)
        except Exception as error:
            print("語音回應失敗：", error, flush=True)


def send_voice(text):
    request = urllib.request.Request(
        API,
        data=json.dumps({"text": text}).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=5) as response:
        result = json.load(response)

    print(result.get("message", ""), flush=True)
    play_reply(text, result)


def handle_text(text):
    global armed_until

    text = "".join(text.split())
    print("辨識結果：", text, flush=True)

    if "老大" in text:
        send_voice("老大")
        armed_until = time.monotonic() + 10

    if time.monotonic() >= armed_until:
        return

    if "開燈" in text and "關燈" in text:
        print("請重新說一次指令")
        return

    if any(word in text for word in (
        "天氣", "下雨", "降雨", "氣溫", "幾度", "溫度"
    )):
        armed_until = 0
        try:
            from weather_service import speak_weather
            print("正在查詢天氣...", flush=True)
            speak_weather()
        except Exception as error:
            print("天氣播報失敗：", error, flush=True)
        return

    for command in ("開燈", "關燈", "取消"):
        if command in text:
            send_voice(command)
            armed_until = 0
            break


def select_device(sd, kind, requested=None):
    if requested is not None:
        sd.query_devices(requested, kind)
        return requested

    devices = sd.query_devices()
    candidates = [
        i for i, d in enumerate(devices)
        if d["max_" + kind + "_channels"] > 0
    ]

    if not candidates:
        raise RuntimeError("找不到音訊裝置：" + kind)

    default = sd.default.device[0 if kind == "input" else 1]

    if kind == "output" and default in candidates:
        if "hdmi" not in devices[default]["name"].lower():
            return default

    for keyword in ("usb", "headphones"):
        for i in candidates:
            if keyword in devices[i]["name"].lower():
                return i

    return default if default in candidates else candidates[0]


def listen_microphone(device, output=None):
    import sounddevice as sd
    import speech_recognition as sr

    device = select_device(sd, "input", device)
    output = select_device(sd, "output", output)
    sd.default.device = (device, output)

    print("輸出裝置：", sd.query_devices(output)["name"], flush=True)
    info = sd.query_devices(device, "input")
    rate = int(info["default_samplerate"])

    class MicSource(sr.AudioSource):
        SAMPLE_RATE = rate
        SAMPLE_WIDTH = 2
        CHUNK = 1024

        def __init__(self):
            self.stream = None

        def __enter__(self):
            self.raw = sd.RawInputStream(
                device=device,
                samplerate=rate,
                channels=1,
                dtype="int16"
            )
            self.raw.start()
            self.stream = self
            return self

        def read(self, frames):
            data, overflow = self.raw.read(frames)
            return bytes(data)

        def __exit__(self, *args):
            self.raw.close()
            self.stream = None

    recognizer = sr.Recognizer()
    recognizer.operation_timeout = 8

    print("麥克風：", info["name"])

    with MicSource() as source:
        recognizer.adjust_for_ambient_noise(
            source, duration=1
        )

    print("Mamba 正在等待語音指令")

    while True:
        try:
            with MicSource() as source:
                audio = recognizer.listen(
                    source,
                    timeout=5,
                    phrase_time_limit=5
                )

            text = recognizer.recognize_google(
                audio, language="zh-TW"
            )

            handle_text(text)

        except (sr.WaitTimeoutError, sr.UnknownValueError):
            continue

        except Exception as error:
            print("語音處理失敗：", error)
            time.sleep(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--text", action="store_true")
    parser.add_argument("--device", type=int)
    parser.add_argument("--output", type=int)
    args = parser.parse_args()

    try:
        if args.text:
            while True:
                handle_text(input("模擬語音："))
        else:
            listen_microphone(args.device, args.output)

    except KeyboardInterrupt:
        print("\n語音控制已停止")
