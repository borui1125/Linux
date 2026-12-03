import threading
from pathlib import Path

from audio_player import configure_console, play_audio

configure_console()
audio_path = Path(__file__).parent / "audio" / "timer.aiff"

timer = None
timer_lock = threading.Lock()


def time_up():
    global timer

    with timer_lock:
        timer = None

    print("\n🔔 倒數結束！時間到了！")

    if audio_path.exists():
        play_audio(audio_path.name)
    else:
        print("找不到 timer.aiff")


print("=== Mamba 倒數計時器 ===")

while True:
    print("\n1. 設定倒數")
    print("2. 查看倒數")
    print("3. 取消倒數")
    print("4. 離開")

    choice = input("請選擇：").strip()

    if choice == "1":
        try:
            seconds = int(input("請輸入倒數秒數："))

            if seconds <= 0:
                print("請輸入大於 0 的秒數")
                continue

            with timer_lock:
                if timer is not None:
                    timer.cancel()

                timer = threading.Timer(seconds, time_up)
                timer.daemon = True
                timer.start()

            print(f"✅ 已設定倒數 {seconds} 秒")

        except ValueError:
            print("請輸入正確的整數")

    elif choice == "2":
        with timer_lock:
            active = timer is not None

        print("⏳ 倒數進行中" if active else "目前沒有倒數")

    elif choice == "3":
        with timer_lock:
            if timer is not None:
                timer.cancel()
                timer = None

        print("✅ 已取消倒數")

    elif choice == "4":
        with timer_lock:
            if timer is not None:
                timer.cancel()
                timer = None

        print("系統結束")
        break

    else:
        print("請輸入 1～4")
