
import io
import wave
import subprocess
from pathlib import Path

import sounddevice as sd
import speech_recognition as sr

SAMPLE_RATE = 16000
DURATION = 4

audio_dir = Path(__file__).parent / "audio"
recognizer = sr.Recognizer()

led_on = False
awake = False


def play_audio(filename):
    path = audio_dir / filename

    if path.exists():
        subprocess.run(["afplay", str(path)])
    else:
        print(f"找不到音效：{filename}")


def listen():
    print("\n🎤 正在聆聽...")

    recording = sd.rec(
        int(SAMPLE_RATE * DURATION),
        samplerate=SAMPLE_RATE,
        channels=1,
        dtype="int16"
    )
    sd.wait()

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(recording.tobytes())

    buffer.seek(0)

    with sr.AudioFile(buffer) as source:
        audio = recognizer.record(source)

    try:
        text = recognizer.recognize_google(
            audio, language="zh-TW"
        )
        text = text.replace(" ", "")
        print("✅ 聽到：", text)
        return text

    except sr.UnknownValueError:
        print("❌ 聽不清楚")

    except sr.RequestError as e:
        print("❌ 辨識服務連線失敗：", e)

    return ""


print("=== Mamba IoT 智慧聲控系統 ===")
print("請先說「老大」來喚醒系統")
print("按 Control + C 結束程式")

try:
    while True:
        if not awake:
            print("\n💤 待機中，等待「老大」")

        else:
            print("\n🟢 已喚醒，請說「開燈」或「關燈」")

        text = listen()

        if not text:
            continue

        # 尚未喚醒
        if not awake:
            if "老大" in text:
                awake = True
                print("👋 老大，我在！")
                play_audio("man.aiff")

            else:
                print("💤 尚未喚醒，忽略指令")

        # 已經喚醒
        else:
            if "開燈" in text and "關燈" in text:
                print("⚠️ 同時偵測到開燈與關燈，請重新說一次")

            elif "開燈" in text:
                led_on = True
                print("💡 LED 已開啟（模擬）")
                play_audio("open.aiff")
                awake = False

            elif "關燈" in text:
                led_on = False
                print("🌙 LED 已關閉（模擬）")
                play_audio("close.aiff")
                awake = False

            elif "取消" in text:
                print("已取消本次操作")
                awake = False

            else:
                print("無法辨識有效指令，請再說一次")

except KeyboardInterrupt:
    print("\n系統已安全結束")

