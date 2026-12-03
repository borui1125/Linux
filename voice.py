
import io
import wave

import sounddevice as sd
import speech_recognition as sr

from audio_player import configure_console

configure_console()

SAMPLE_RATE = 16000
DURATION = 5

recognizer = sr.Recognizer()

print("🎤 請說：老大、開燈或關燈")

recording = sd.rec(
    int(SAMPLE_RATE * DURATION),
    samplerate=SAMPLE_RATE,
    channels=1,
    dtype="int16"
)
sd.wait()

with io.BytesIO() as buffer:
    with wave.open(buffer, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(recording.tobytes())

    buffer.seek(0)

    with sr.AudioFile(buffer) as source:
        audio = recognizer.record(source)

try:
    text = recognizer.recognize_google(
        audio,
        language="zh-TW"
    )
    print("✅ 辨識結果：", text)

except sr.UnknownValueError:
    print("❌ 聽不清楚，請再說一次")

except sr.RequestError as e:
    print("❌ 語音辨識服務連線失敗：", e)

