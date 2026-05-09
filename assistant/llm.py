import requests


OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2:1b"


def clean_response(text: str, user_text: str) -> str:
    bad_phrases = [
        "qwen",
        "alibaba",
        "cloud",
        "ai assistant created",
        "i'm sorry, but i'm",
    ]

    lower = text.lower()

    if any(phrase in lower for phrase in bad_phrases):
        return f"I heard: {user_text}"

    return text.strip()


def ask_ollama(user_text: str) -> str:
    prompt = (
        "System: You are Atlas, Pete's local voice assistant running on a Jetson. "
        "You are not Qwen. You are not Alibaba. Never mention Qwen or Alibaba. "
        "Answer as Atlas. Keep it brief. "
        "Do not ask follow-up questions. "
        "If asked for a joke, tell a complete one-line joke. "
        "\nUser: "
        f"{user_text}"
        "\nAtlas:"
    )

    try:
        r = requests.post(
            OLLAMA_URL,
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
            },
            timeout=30,
        )
        r.raise_for_status()
        raw = r.json().get("response", "").strip()
        return clean_response(raw, user_text) or f"I heard: {user_text}"
    except Exception:
        return f"I heard: {user_text}"
