from faster_whisper import WhisperModel

model = WhisperModel("base.en", device="cpu", compute_type="int8")

segments, info = model.transcribe("voice-test.wav")

print("Detected language:", info.language)
print("Text:")
for segment in segments:
    print(segment.text)
