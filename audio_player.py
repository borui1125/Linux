import sys
import threading
from pathlib import Path

import sounddevice as sd
import soundfile as sf


ROOT = Path(__file__).parent
AUDIO_DIR = ROOT / "audio"
MP3_DIR = ROOT / "mp3"
PLAYBACK_LOCK = threading.Lock()


def configure_console():
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="replace")


def play_audio(filename):
    if filename.lower().endswith(".mp3"):
        path = MP3_DIR / filename
    else:
        path = AUDIO_DIR / filename

    if not path.is_file():
        raise FileNotFoundError(f"找不到音效檔：{path}")

    sound, sample_rate = sf.read(path, dtype="float32", always_2d=True)
    with PLAYBACK_LOCK:
        sd.play(sound, sample_rate, blocking=True)
