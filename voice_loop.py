import subprocess
from faster_whisper import WhisperModel

MIC = "plughw:2,0"
MODEL = "/home/litescript/piper-voices/en_US-lessac-medium.onnx"

print("Recording...")
subprocess.run([
    "arecord", "-D", MIC, "-f", "S16_LE", "-r", "16000", "-c", "1",
    "-d", "5", "input.wav"
], check=True)

print("Transcribing...")
model = WhisperModel("base.en", device="cpu", compute_type="int8")
segments, _ = model.transcribe("input.wav")
text = " ".join(seg.text.strip() for seg in segments).strip()

print(f"You said: {text}")

reply = f"You said: {text}"

print("Generating reply...")
subprocess.run([
    "piper",
    "--model", MODEL,
    "--output_file", "reply.wav"
], input=reply.encode(), check=True)

print("Playing reply...")
subprocess.run(["paplay", "reply.wav"], check=True)
