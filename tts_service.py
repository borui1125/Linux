import sys
import tempfile
from pathlib import Path
from datetime import datetime

try:
    from gtts import gTTS
except ModuleNotFoundError:
    sys.path.append("/tmp/mamba-tts-deps")
    from gtts import gTTS

from audio_player import play_audio


def speak(text):
    text = text.strip()

    if not text:
        return

    print("Mamba：" + text, flush=True)

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "speech.mp3"

        gTTS(
            text=text,
            lang="zh-TW",
            timeout=15
        ).save(str(path))

        play_audio(str(path))


def get_time_text():
    now = datetime.now()
    hour = now.hour

    if hour < 5:
        period = "凌晨"
    elif hour < 12:
        period = "早上"
    elif hour < 13:
        period = "中午"
    elif hour < 18:
        period = "下午"
    else:
        period = "晚上"

    hour = hour % 12 or 12

    return (
        f"老大，現在是{period}"
        f"{hour}點{now.minute}分。"
    )


def speak_time():
    speak(get_time_text())


if __name__ == "__main__":
    if len(sys.argv) > 1:
        speak(" ".join(sys.argv[1:]))
    else:
        speak_time()
