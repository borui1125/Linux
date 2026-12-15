import sys
import threading
from queue import Queue
from pathlib import Path

import sounddevice as sd
import soundfile as sf


ROOT = Path(__file__).parent
AUDIO_DIR = ROOT / "audio"
MP3_DIR = ROOT / "mp3"
PLAYBACK_LOCK = threading.Lock()
ASYNC_PLAYBACK_QUEUE = Queue()
ASYNC_WORKER_LOCK = threading.Lock()
ASYNC_WORKER_STARTED = False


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


def _async_playback_worker():
    while True:
        filename = ASYNC_PLAYBACK_QUEUE.get()
        try:
            play_audio(filename)
        except (FileNotFoundError, OSError, RuntimeError) as error:
            print(f"音效播放失敗：{error}", file=sys.stderr)
        finally:
            ASYNC_PLAYBACK_QUEUE.task_done()


def play_audio_async(filename):
    global ASYNC_WORKER_STARTED

    with ASYNC_WORKER_LOCK:
        if not ASYNC_WORKER_STARTED:
            threading.Thread(target=_async_playback_worker, daemon=True).start()
            ASYNC_WORKER_STARTED = True
    ASYNC_PLAYBACK_QUEUE.put(filename)
