
from datetime import datetime, timedelta
from pathlib import Path
import threading

from audio_player import configure_console, play_audio

configure_console()
audio_path = Path(__file__).parent / "audio" / "alarm.aiff"

alarm_time = None
alarm_lock = threading.Lock()


def play_alarm():
    if audio_path.exists():
        print("\n🔔 鬧鐘響了！該起床了！")
        play_audio(audio_path.name)
    else:
        print("找不到鬧鐘音效！")


def alarm_worker():
    global alarm_time

    while True:
        with alarm_lock:
            target = alarm_time

        if target is None:
            threading.Event().wait(0.5)
            continue

        if datetime.now() >= target:
            with alarm_lock:
                if alarm_time == target:
                    alarm_time = None
                else:
                    continue

            play_alarm()

        threading.Event().wait(0.5)


threading.Thread(
    target=alarm_worker,
    daemon=True
).start()


print("=== Mamba 智慧鬧鐘 ===")

while True:
    print("\n1. 設定鬧鐘")
    print("2. 查看鬧鐘")
    print("3. 取消鬧鐘")
    print("4. 離開")

    choice = input("請選擇：").strip()

    if choice == "1":
        value = input("請輸入時間（HH:MM）：").strip()

        try:
            chosen = datetime.strptime(value, "%H:%M").time()
            now = datetime.now()
            target = datetime.combine(now.date(), chosen)

            if target <= now:
                target += timedelta(days=1)

            with alarm_lock:
                alarm_time = target

            print("✅ 鬧鐘已設定：", target.strftime("%Y-%m-%d %H:%M"))

        except ValueError:
            print("❌ 時間格式錯誤，例如 07:30")

    elif choice == "2":
        with alarm_lock:
            target = alarm_time

        if target:
            print("⏰ 鬧鐘：", target.strftime("%Y-%m-%d %H:%M"))
        else:
            print("目前沒有設定鬧鐘")

    elif choice == "3":
        with alarm_lock:
            alarm_time = None

        print("✅ 鬧鐘已取消")

    elif choice == "4":
        print("系統結束")
        break

    else:
        print("請輸入 1～4")

