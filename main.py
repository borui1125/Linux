from datetime import datetime
from pathlib import Path
import subprocess

led_on = False
audio_dir = Path(__file__).parent / "audio"


def play_audio(filename):
    path = audio_dir / filename

    if path.exists():
        subprocess.run(["afplay", str(path)])
    else:
        print(f"找不到音效：{filename}")


print("=== Mamba IoT 智慧聲控系統 ===")
print("目前使用 Mac 模擬模式")

while True:
    command = input("\n請輸入指令：").strip()

    if command == "老大":
        print("🔊 播放喚醒音效")
        play_audio("man.aiff")

    elif command == "開燈":
        led_on = True
        print("💡 LED 已開啟")
        play_audio("open.aiff")

    elif command == "關燈":
        led_on = False
        print("🌙 LED 已關閉")
        play_audio("close.aiff")

    elif command == "狀態":
        print("LED 狀態：", "開啟" if led_on else "關閉")

    elif command == "時間":
        print(datetime.now().strftime("%H:%M:%S"))

    elif command == "離開":
        print("系統結束")
        break

    else:
        print("無法辨識指令")
