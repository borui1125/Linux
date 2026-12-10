
import io
import wave

import speech_recognition as sr

from audio_player import configure_console, play_audio
from voice_recorder import record_until_silence
from led_bridge import get_led_api_url, set_led_state
from led_controller import LedControllerError, led_controller

configure_console()
SAMPLE_RATE = 16000
DURATION = 4

recognizer = sr.Recognizer()

led_on = False
awake = False
def listen():
    print("\n🎤 正在聆聽...")

    recording = record_until_silence(SAMPLE_RATE, DURATION)

    buffer = io.BytesIO()

    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(recording)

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
print(
    "LED 控制模式：",
    "Pi 遠端（SSH tunnel）"
    if get_led_api_url()
    else "WS2812B"
    if led_controller.mode == "ws281x"
    else "模擬",
)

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
                play_audio("man.mp3")

            else:
                print("💤 尚未喚醒，忽略指令")

        # 已經喚醒
        else:
            if "開燈" in text and "關燈" in text:
                print("⚠️ 同時偵測到開燈與關燈，請重新說一次")

            elif "開燈" in text:
                try:
                    set_led_state(True)
                except LedControllerError as error:
                    print("❌ LED 控制失敗：", error)
                    continue
                led_on = True
                print("💡 LED 已開啟")
                play_audio("what.mp3")
                awake = False

            elif "關燈" in text:
                try:
                    set_led_state(False)
                except LedControllerError as error:
                    print("❌ LED 控制失敗：", error)
                    continue
                led_on = False
                print("🌙 LED 已關閉")
                play_audio("manbaout.mp3")
                awake = False

            elif "取消" in text:
                print("已取消本次操作")
                awake = False

            else:
                print("無法辨識有效指令，請再說一次")

except KeyboardInterrupt:
    print("\n系統已安全結束")
finally:
    led_controller.close()

