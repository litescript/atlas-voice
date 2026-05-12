import subprocess
import time
import wave
import numpy as np
from scipy.signal import resample_poly
from openwakeword.model import Model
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

PIPER_MODEL_EN = "/home/litescript/piper-voices/en_US-ryan-high.onnx"
PIPER_MODEL_VI = "/home/litescript/piper-voices/vi_VN-vais1000-medium.onnx"
PIPER_MODEL = PIPER_MODEL_EN

last_wake_time = 0

vad = webrtcvad.Vad(2)

audio = pyaudio.PyAudio()

stream = audio.open(
    format=FORMAT,
    channels=CHANNELS,
    rate=RATE,
    input=True,
    input_device_index=INPUT_DEVICE_INDEX,
    frames_per_buffer=CHUNK_SIZE,
)

state = AssistantState()

print("Loading Whisper...", flush=True)
whisper = WhisperModel("base", device="cpu", compute_type="int8")
print("Ready.", flush=True)

print("Loading OpenWakeWord...", flush=True)
oww_model = Model()
print("OpenWakeWord ready.", flush=True)

def reset_wake_model():
    global oww_model
    oww_model = Model()

def record_utterance(output_path="input.wav", start_timeout_chunks=None):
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
            else:
                idle_chunks += 1

        if (
            not started
            and start_timeout_chunks is not None
            and idle_chunks > start_timeout_chunks
        ):
            print("\nNo speech heard.")
            return None

        if started and silence_chunks > 50:
            break

    print("\nDone.")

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

def drain_audio(seconds=0.5):
    chunks = int(seconds * 1000 / CHUNK_DURATION_MS)
    for _ in range(chunks):
        stream.read(CHUNK_SIZE, exception_on_overflow=False)

def wait_for_wake_word():
    global last_wake_time
    print("\n=== LISTENING FOR WAKE ===", flush=True)

    while True:
        audio_data = stream.read(CHUNK_SIZE, exception_on_overflow=False)

        pcm48 = np.frombuffer(audio_data, dtype=np.int16)

        pcm16 = resample_poly(pcm48, up=1, down=3).astype(np.int16)

        prediction = oww_model.predict(pcm16)

        score = prediction.get("hey_jarvis", 0)

        if score > 0.85 and time.time() - last_wake_time > 8:
            print(f"[wake] detected hey_jarvis: {score:.2f}")
            last_wake_time = time.time()
            return

def process_utterance(text, info):
    global PIPER_MODEL

    if not text:
        print("Didn't catch anything.")
        return False

    print(f"\nYou said: {text}")

    if heard_quit_phrase(text):
        print("Debug quit received.")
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
    subprocess.run(["sox", "reply.wav", "reply-padded.wav", "pad", "0.20", "0"], check=True)
    print(f"[timing] piper: {time.perf_counter() - t0:.2f}s")

    t0 = time.perf_counter()
    subprocess.run(["aplay", "-D", "plughw:2,0", "reply-padded.wav"], check=True)
    print(f"[timing] aplay: {time.perf_counter() - t0:.2f}s")

    return False

def heard_quit_phrase(text: str) -> bool:
    t = text.lower().strip().rstrip(".")

    return any(phrase in t for phrase in [
        "quit",
        "exit",
        "stop",
        "debug quit",
        "debug quick",
        "bug quit",
        "bug quick",
        "big quit",
        "big quick",
        "pig quit",
        "pig quick",
        "to bug quick",
        "do you vote quit",
        "do you vote, quit",
    ])

while True:
    wait_for_wake_word()

    print("[wake] ACTIVATED")
    subprocess.run(["aplay", "-D", "plughw:2,0", "wake-padded.wav"], check=False)

    audio_path = record_utterance(start_timeout_chunks=100)

    if audio_path is None:
        subprocess.run(["aplay", "-D", "plughw:2,0", "cancel-padded.wav"], check=False)
        print("[wake] canceled: no command heard")
        drain_audio(1.25)
        reset_wake_model()
        continue

    text, info = transcribe_audio(audio_path)

    if not text:
        subprocess.run(["aplay", "-D", "plughw:2,0", "cancel-padded.wav"], check=False)
        print("[wake] canceled: no command understood")
        drain_audio(1.25)
        reset_wake_model()
        continue

    should_quit = process_utterance(text, info)

    if should_quit:
        break
    
    drain_audio(1.25)
    reset_wake_model()

stream.stop_stream()
stream.close()
audio.terminate()
print("Audio terminated cleanly.")

