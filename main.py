from datetime import datetime
from audio_player import configure_console, play_audio_async
from led_controller import LedControllerError, led_controller

configure_console()
led_on = False


print("=== Mamba IoT 智慧聲控系統 ===")
print("LED 控制模式：", "WS2812B" if led_controller.mode == "ws281x" else "模擬")

try:
    while True:
        command = input("\n請輸入指令：").strip()

        if command == "老大":
            print("🔊 播放喚醒音效")
            play_audio_async("man.mp3")

        elif command == "開燈":
            try:
                led_controller.set_power(True)
            except LedControllerError as error:
                print("❌ LED 控制失敗：", error)
                continue
            led_on = True
            print("💡 LED 已開啟")
            play_audio_async("what.mp3")

        elif command == "關燈":
            try:
                led_controller.set_power(False)
            except LedControllerError as error:
                print("❌ LED 控制失敗：", error)
                continue
            led_on = False
            print("🌙 LED 已關閉")
            play_audio_async("manbaout.mp3")

        elif command == "狀態":
            print("LED 狀態：", "開啟" if led_on else "關閉")

        elif command == "時間":
            print(datetime.now().strftime("%H:%M:%S"))

        elif command == "離開":
            print("系統結束")
            break

        else:
            print("無法辨識指令")
finally:
    led_controller.close()
