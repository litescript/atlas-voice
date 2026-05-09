import subprocess
import time
import wave
from assistant.state import AssistantState
from assistant.router import route_text
from assistant.llm import ask_ollama

import pyaudio
import webrtcvad

from faster_whisper import WhisperModel

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 48000
CHUNK_DURATION_MS = 30
CHUNK_SIZE = int(RATE * CHUNK_DURATION_MS / 1000)

INPUT_DEVICE_INDEX = 24

PIPER_MODEL_EN = "/home/litescript/piper-voices/en_US-lessac-medium.onnx"
PIPER_MODEL_VI = "/home/litescript/piper-voices/vi_VN-vais1000-medium.onnx"
PIPER_MODEL = PIPER_MODEL_EN

vad = webrtcvad.Vad(2)

audio = pyaudio.PyAudio()

state = AssistantState()

print("Loading Whisper...", flush=True)
whisper = WhisperModel("base", device="cpu", compute_type="int8")
print("Ready.", flush=True)

def record_utterance(output_path="input.wav", start_timeout_chunks=None):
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
    idle_chunks = 0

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
            else :
                idle_chunks += 1

        if not started and start_timeout_chunks is not None and idle_chunks > start_timeout_chunks:
            print("\nNo speech heard.")
            stream.stop_stream()
            stream.close()
            return None

        if started and silence_chunks > 50:
            break

    print("\nDone.")

    stream.stop_stream()
    stream.close()

    with wave.open(output_path, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(audio.get_sample_size(FORMAT))
        wf.setframerate(RATE)
        wf.writeframes(b"".join(frames))

    return output_path

def transcribe_audio(path="input.wav"):
    print("Transcribing...")

    t0 = time.perf_counter()
    segments, info = whisper.transcribe(path)
    text = " ".join(seg.text.strip() for seg in segments).strip()
    print(f"[timing] transcribe: {time.perf_counter() - t0:.2f}s")

    return text, info

def process_utterance(text, info):
    global PIPER_MODEL

    if not text:
        print("Didn't catch anything.")
        return False

    print(f"\nYou said: {text}")

    normalized = text.lower().strip().rstrip(".")

    if normalized in {"quit", "exit", "stop", "debug quit"}:
        print("Debug quit received.")
        return True

    if "quit" in normalized and any(word in normalized for word in ["debug", "bug", "big", "pig"]):
        print("Fuzzy debug quit received.")
        return True

    lang = getattr(info, "language", "unknown")
    print(f"Language: {lang}")

    if lang == "vi":
        PIPER_MODEL = PIPER_MODEL_VI
    else:
        PIPER_MODEL = PIPER_MODEL_EN

    t0 = time.perf_counter()
    reply = route_text(text, state, ask_ollama)
    print(f"[intent] {state.last_intent}")
    print(f"[timing] route/reply: {time.perf_counter() - t0:.2f}s")

    print(f"Reply: {reply}")
    print("Speaking...")

    t0 = time.perf_counter()
    subprocess.run([
        "piper",
        "--model", PIPER_MODEL,
        "--output_file", "reply.wav"
    ], input=reply.encode(), check=True)
    print(f"[timing] piper: {time.perf_counter() - t0:.2f}s")

    t0 = time.perf_counter()
    subprocess.run(["paplay", "reply.wav"], check=True)
    print(f"[timing] paplay: {time.perf_counter() - t0:.2f}s")

    return False

def heard_wake_phrase(text: str) -> bool:
    t = text.lower().strip()

    wake_phrases = [
        "atlas",
        "hey atlas",
        "ok atlas",
        "okay atlas",
    ]

    return any(phrase in t for phrase in wake_phrases)

while True:
    print("\n=== LISTENING FOR WAKE ===", flush=True)

    audio_path = record_utterance()
    text, info = transcribe_audio(audio_path)

    if not text:
        continue

    print(f"[wake check] heard: {text}")

    normalized = text.lower().strip()

    if normalized in {"quit", "exit", "stop", "debug quit"}:
        print("Debug quit received.")
        break

    if "quit" in normalized and any(word in normalized for word in ["debug", "bug", "big", "pig"]):
        print("Fuzzy debug quit received.")
        break

    if not heard_wake_phrase(text):
        print("[wake] no wake phrase detected")
        continue

    print("[wake] ACTIVATED")
    subprocess.run(["paplay", "wake.wav"], check=False)

    audio_path = record_utterance(start_timeout_chunks=100)

    if audio_path is None:
        subprocess.run(["paplay", "cancel.wav"], check=False)
        print("[wake] canceled: no command heard")
        continue

    text, info = transcribe_audio(audio_path)

    if not text:
        subprocess.run(["paplay", "cancel.wav"], check=False)
        print("[wake] canceled: no command understood")
        continue

    should_quit = process_utterance(text, info)

    if should_quit:
        break

audio.terminate()
print("Audio terminated cleanly.")
