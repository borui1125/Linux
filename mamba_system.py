import io
import wave
import time
import threading
from datetime import datetime, timedelta

import speech_recognition as sr

from audio_player import configure_console, play_audio
from voice_recorder import record_until_silence
from led_controller import LedControllerError, led_controller

configure_console()
SAMPLE_RATE = 16000
DURATION = 4

recognizer = sr.Recognizer()
led_on = False
awake = False
alarm_time = None
timer_deadline = None
lock = threading.Lock()
running = True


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
        ).replace(" ", "")
        print("✅ 聽到：", text)
        return text
    except sr.UnknownValueError:
        print("❌ 聽不清楚")
    except sr.RequestError as e:
        print("❌ 語音辨識服務失敗：", e)

    return ""


def scheduler():
    global alarm_time, timer_deadline

    while running:
        alarm_due = False
        timer_due = False

        with lock:
            now = datetime.now()

            if alarm_time and now >= alarm_time:
                alarm_time = None
                alarm_due = True

            if timer_deadline and time.monotonic() >= timer_deadline:
                timer_deadline = None
                timer_due = True

        if alarm_due:
            print("\n⏰ 鬧鐘時間到了！")
            threading.Thread(
                target=play_audio,
                args=("alarm.aiff",),
                daemon=True
            ).start()

        if timer_due:
            print("\n⏳ 倒數計時結束！")
            threading.Thread(
                target=play_audio,
                args=("timer.aiff",),
                daemon=True
            ).start()

        time.sleep(0.2)


def command_input():
    global alarm_time, timer_deadline

    print("\n=== 終端機指令 ===")
    print("alarm 07:30  設定鬧鐘")
    print("timer 10     倒數10秒")
    print("status       查看狀態")
    print("cancel       取消鬧鐘與倒數")
    print("使用 Control+C 結束")

    while running:
        try:
            command = input().strip()

            if command.startswith("alarm "):
                value = command.split(maxsplit=1)[1]
                hour, minute = map(int, value.split(":"))

                if not (0 <= hour <= 23 and 0 <= minute <= 59):
                    raise ValueError

                now = datetime.now()
                target = now.replace(
                    hour=hour,
                    minute=minute,
                    second=0,
                    microsecond=0
                )
                if target <= now:
                    target += timedelta(days=1)

                with lock:
                    alarm_time = target

                print("⏰ 鬧鐘設定：", target.strftime("%m/%d %H:%M"))

            elif command.startswith("timer "):
                seconds = float(command.split(maxsplit=1)[1])

                if not 0 < seconds <= 86400:
                    raise ValueError

                with lock:
                    timer_deadline = time.monotonic() + seconds

                print(f"⏳ 倒數 {seconds:g} 秒開始")

            elif command == "status":
                with lock:
                    alarm = alarm_time
                    timer = timer_deadline

                print("鬧鐘：", alarm.strftime("%m/%d %H:%M") if alarm else "未設定")
                print("倒數：", f"剩餘 {max(0, timer - time.monotonic()):.0f} 秒" if timer else "未設定")
                print("LED：", "開啟" if led_on else "關閉")

            elif command == "cancel":
                with lock:
                    alarm_time = None
                    timer_deadline = None
                print("✅ 已取消鬧鐘與倒數")

            elif command:
                print("未知指令，請輸入 alarm、timer、status 或 cancel")

        except ValueError:
            print("❌ 格式錯誤，例如 alarm 07:30 或 timer 10")
        except (EOFError, OSError):
            break


threading.Thread(target=scheduler, daemon=True).start()
threading.Thread(target=command_input, daemon=True).start()

print("\n=== Mamba-IoT 整合系統 ===")
print("請說「老大」喚醒語音控制")
print("LED 控制模式：", "WS2812B" if led_controller.mode == "ws281x" else "模擬")

try:
    while True:
        if not awake:
            print("\n💤 等待「老大」")
        else:
            print("\n🟢 請說「開燈」或「關燈」")

        text = listen()

        if not text:
            continue

        if not awake:
            if "老大" in text:
                awake = True
                print("👋 老大，我在！")
                play_audio("man.mp3")
            else:
                print("💤 尚未喚醒，忽略指令")

        else:
            if "開燈" in text and "關燈" in text:
                print("⚠️ 指令衝突，請重新說一次")

            elif "開燈" in text:
                try:
                    led_controller.set_power(True)
                except LedControllerError as error:
                    print("❌ LED 控制失敗：", error)
                    continue
                led_on = True
                print("💡 LED 已開啟")
                play_audio("what.mp3")
                awake = False

            elif "關燈" in text:
                try:
                    led_controller.set_power(False)
                except LedControllerError as error:
                    print("❌ LED 控制失敗：", error)
                    continue
                led_on = False
                print("🌙 LED 已關閉")
                play_audio("manbaout.mp3")
                awake = False

            elif "取消" in text:
                awake = False
                print("已取消本次語音操作")

            else:
                print("無法辨識有效指令，請再說一次")

except KeyboardInterrupt:
    running = False
    print("\n系統已安全結束")
finally:
    led_controller.close()
