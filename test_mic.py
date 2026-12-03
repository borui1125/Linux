
import sounddevice as sd
import numpy as np
import wave

from audio_player import configure_console

configure_console()

SAMPLE_RATE = 16000
DURATION = 5

print("🎤 5 秒錄音開始，請對麥克風說：老大、開燈、關燈")

audio = sd.rec(
    int(DURATION * SAMPLE_RATE),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="int16"
)

sd.wait()
print("✅ 錄音完成")

with wave.open("test.wav", "wb") as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(SAMPLE_RATE)
    f.writeframes(audio.tobytes())

print("已儲存 test.wav")

