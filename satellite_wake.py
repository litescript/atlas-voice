import time
import wave
from pathlib import Path
from collections import deque

import numpy as np
import pyaudio
import webrtcvad
from scipy.signal import resample_poly
from openwakeword.model import Model

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 48000
TARGET_RATE = 16000

WAKE_CHUNK_MS = 80
VAD_CHUNK_MS = 30

WAKE_CHUNK_SIZE = int(RATE * WAKE_CHUNK_MS / 1000)
VAD_CHUNK_SIZE = int(RATE * VAD_CHUNK_MS / 1000)

INPUT_DEVICE_INDEX = 1

WAKE_THRESHOLD = 0.85
WAKE_COOLDOWN_SECONDS = 8

OUTPUT_DIR = Path("captures")
OUTPUT_DIR.mkdir(exist_ok=True)

vad = webrtcvad.Vad(2)
audio = pyaudio.PyAudio()


def open_stream(chunk_size):
    return audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        input_device_index=INPUT_DEVICE_INDEX,
        frames_per_buffer=chunk_size,
    )


def save_wav(path, frames):
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))


def drain_audio(seconds=1.0):
    stream = open_stream(WAKE_CHUNK_SIZE)
    end = time.time() + seconds
    while time.time() < end:
        stream.read(WAKE_CHUNK_SIZE, exception_on_overflow=False)
    stream.stop_stream()
    stream.close()


def record_utterance(output_path):
    stream = open_stream(VAD_CHUNK_SIZE)

    frames = []
    started = False
    silence_chunks = 0
    idle_chunks = 0
    pre_roll = deque(maxlen=int(0.75 / (VAD_CHUNK_MS / 1000)))

    max_idle_chunks = int(3.0 / (VAD_CHUNK_MS / 1000))
    max_silence_chunks = int(0.9 / (VAD_CHUNK_MS / 1000))
    max_total_chunks = int(12.0 / (VAD_CHUNK_MS / 1000))

    print("Listening for command...")

    try:
        while len(frames) < max_total_chunks:
            chunk = stream.read(VAD_CHUNK_SIZE, exception_on_overflow=False)
            is_speech = vad.is_speech(chunk, RATE)

            if is_speech:
                if not started:
                    frames.extend(pre_roll)
                started = True
                silence_chunks = 0
                frames.append(chunk)
                print("█", end="", flush=True)
            else:
                if started:
                    silence_chunks += 1
                    frames.append(chunk)
                else:
                    idle_chunks += 1
                    pre_roll.append(chunk)

            if not started and idle_chunks >= max_idle_chunks:
                print("\nNo speech heard.")
                return None

            if started and silence_chunks >= max_silence_chunks:
                print("\nSpeech ended.")
                break

    finally:
        stream.stop_stream()
        stream.close()

    if not frames:
        return None

    save_wav(output_path, frames)
    return output_path


def main():
    print("Loading OpenWakeWord...")
    model = Model()
    print("Satellite wake loop ready.")
    print("Say: Hey Jarvis")

    stream = open_stream(WAKE_CHUNK_SIZE)
    last_wake_time = 0

    try:
        while True:
            audio_data = stream.read(WAKE_CHUNK_SIZE, exception_on_overflow=False)

            pcm48 = np.frombuffer(audio_data, dtype=np.int16)
            pcm16 = resample_poly(pcm48, up=1, down=3).astype(np.int16)

            prediction = model.predict(pcm16)

            for wakeword, score in prediction.items():
                if score > WAKE_THRESHOLD and time.time() - last_wake_time > WAKE_COOLDOWN_SECONDS:
                    last_wake_time = time.time()
                    print(f"\nWake detected: {wakeword} ({score:.2f})")

                    stream.stop_stream()
                    stream.close()

                    output_path = OUTPUT_DIR / f"utterance-{int(time.time())}.wav"
                    result = record_utterance(output_path)

                    if result:
                        print(f"Saved: {result}")

                    drain_audio(1.0)

                    print("Resetting wake model...")
                    model = Model()

                    print("Returning to wake loop.")
                    stream = open_stream(WAKE_CHUNK_SIZE)
                    break

    except KeyboardInterrupt:
        print("\nStopping.")

    finally:
        try:
            stream.stop_stream()
            stream.close()
        except Exception:
            pass
        audio.terminate()


if __name__ == "__main__":
    main()
