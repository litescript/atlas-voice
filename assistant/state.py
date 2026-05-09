from dataclasses import dataclass


@dataclass
class AssistantState:
    last_user_text: str = ""
    last_reply: str = ""
    last_intent: str = "UNKNOWN"
