from datetime import datetime
from audio_player import configure_console, play_audio

configure_console()
led_on = False


print("=== Mamba IoT 智慧聲控系統 ===")
print("目前使用鍵盤模擬模式（LED 尚未連接實體硬體）")

while True:
    command = input("\n請輸入指令：").strip()

    if command == "老大":
        print("🔊 播放喚醒音效")
        play_audio("man.mp3")

    elif command == "開燈":
        led_on = True
        print("💡 LED 已開啟")
        play_audio("what.mp3")

    elif command == "關燈":
        led_on = False
        print("🌙 LED 已關閉")
        play_audio("manbaout.mp3")

    elif command == "狀態":
        print("LED 狀態：", "開啟" if led_on else "關閉")

    elif command == "時間":
        print(datetime.now().strftime("%H:%M:%S"))

    elif command == "離開":
        print("系統結束")
        break

    else:
        print("無法辨識指令")
