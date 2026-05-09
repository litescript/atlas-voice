import time
from faster_whisper import WhisperModel

AUDIO = "input.wav"
MODELS = ["tiny", "base", "small"]

for model_name in MODELS:
    print(f"\nLoading {model_name}...")
    model = WhisperModel(model_name, device="cpu", compute_type="int8")

    t0 = time.perf_counter()
    segments, info = model.transcribe(AUDIO)
    text = " ".join(s.text.strip() for s in segments).strip()
    dt = time.perf_counter() - t0

    print(f"Model: {model_name}")
    print(f"Lang: {info.language}")
    print(f"Time: {dt:.2f}s")
    print(f"Text: {text}")
