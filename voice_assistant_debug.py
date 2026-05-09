import collections
import subprocess
import wave
import time

import pyaudio
import webrtcvad

from faster_whisper import WhisperModel

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 48000
CHUNK_DURATION_MS = 30
CHUNK_SIZE = int(RATE * CHUNK_DURATION_MS / 1000)

INPUT_DEVICE_INDEX = 24

PIPER_MODEL = "/home/litescript/piper-voices/en_US-lessac-medium.onnx"

print("init vad...", flush=True)
t0=time.perf_counter()
vad = webrtcvad.Vad(2)
print(f"vad ready in {time.perf_counter()-t0:.2f}s", flush=True)

print("init pyaudio...", flush=True)
t0=time.perf_counter()
audio = pyaudio.PyAudio()
print(f"pyaudio ready in {time.perf_counter()-t0:.2f}s", flush=True)

print("Loading Whisper...", flush=True)
t0=time.perf_counter()
whisper = WhisperModel("base.en", device="cpu", compute_type="int8")
print(f"Whisper ready in {time.perf_counter()-t0:.2f}s", flush=True)

while True:
    print("\n=== READY ===", flush=True)
    print("Press Enter to speak, or q to quit: ", end="", flush=True)
    cmd = input().strip().lower()
    if cmd in {"q", "quit", "exit"}:
        print("Goodbye.")
        break

    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        input_device_index=INPUT_DEVICE_INDEX,
        frames_per_buffer=CHUNK_SIZE,
    )

    frames = []
    silence_chunks = 0
    started = False

    print("Listening...")

    while True:
        chunk = stream.read(CHUNK_SIZE, exception_on_overflow=False)

        is_speech = vad.is_speech(chunk, RATE)

        if is_speech:
            started = True
            silence_chunks = 0
            frames.append(chunk)
            print("█", end="", flush=True)
        else:
            if started:
                silence_chunks += 1
                frames.append(chunk)

        # ~1.5 sec silence ends recording
        if started and silence_chunks > 50:
            break

    print("\nDone.")

    stream.stop_stream()
    stream.close()

    with wave.open("input.wav", "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))

    print("Transcribing...")

    segments, _ = whisper.transcribe("input.wav")

    text = " ".join(seg.text.strip() for seg in segments).strip()

    if not text:
        print("Didn't catch anything.")
        continue

    print(f"\nYou said: {text}")

    if text.lower() in {"quit", "exit", "stop"}:
        break

    reply = f"You said: {text}"

    print("Speaking...")

    subprocess.run([
        "piper",
        "--model", PIPER_MODEL,
        "--output_file", "reply.wav"
    ], input=reply.encode(), check=True)

    subprocess.run(["paplay", "reply.wav"], check=True)

audio.terminate()
print("Audio terminated cleanly.")
