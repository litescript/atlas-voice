import numpy as np
import pyaudio
from scipy.signal import resample_poly
from openwakeword.model import Model

RATE = 48000
TARGET_RATE = 16000
CHUNK = 3840  # 80ms at 48kHz

audio = pyaudio.PyAudio()

stream = audio.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=RATE,
    input=True,
    input_device_index=24,
    frames_per_buffer=CHUNK,
)

print("Loading OpenWakeWord...")
model = Model()

print("Listening for wake words...")
print("Try saying: 'Hey Jarvis'")

while True:
    audio_data = stream.read(CHUNK, exception_on_overflow=False)

    pcm48 = np.frombuffer(audio_data, dtype=np.int16)

    # downsample 48k -> 16k
    pcm16 = resample_poly(pcm48, up=1, down=3).astype(np.int16)

    prediction = model.predict(pcm16)

    for wakeword, score in prediction.items():
        if score > 0.5:
            print(f"Detected {wakeword}: {score:.2f}")
