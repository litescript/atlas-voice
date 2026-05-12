import re


def normalize_text(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s']", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text


def detect_intent(text: str) -> str:
    t = normalize_text(text)

    if any(p in t for p in [
        "who are you",
        "what are you",
        "what is your name",
        "who am i talking to",
    ]):
        return "IDENTITY_QUERY"

    if any(p in t for p in [
        "what time is it",
        "what's the time",
        "current time",
        "tell me the time",
    ]):
        return "TIME_QUERY"

    if any(p in t for p in [
        "what day is today",
        "what is today's date",
        "what's today's date",
        "what day is it",
        "what date is it",
        "what's the date",
    ]):
        return "TODAY_QUERY"

    if any(p in t for p in [
        "what day is tomorrow",
        "what's tomorrow",
        "what is tomorrow",
        "what's the date tomorrow",
        "what's the day tomorrow",
        "what is the day tomorrow",
        "what day tomorrow",
        "what is the date tomorrow",
    ]):
        return "TOMORROW_QUERY"

    if any(p in t for p in [
        "status",
        "what's your status",
        "how are you",
        "are you online",
    ]):
        return "STATUS_QUERY"

    if any(p in t for p in [
        "help",
        "what can you do",
        "commands",
        "capabilities",
    ]):
        return "HELP_QUERY"

    if any(p in t for p in [
        "repeat that",
        "say that again",
        "what did you say",
    ]):
        return "REPEAT"

    if any(p in t for p in [
        "turn on all lights",
        "turn on all the lights",
        "all lights on",
        "lights all on",
        "all light on",
        "i'll light on",
        "turn the lights all on",
    ]):
        return "ALL_LIGHTS_ON"

    if any(p in t for p in [
        "turn off all lights",
        "turn off all the lights",
        "all lights off",
        "lights all off",
        "turn the lights all off",
        "shut off all lights",
        "shut off all the lights",
        "all light off",
        "i'll light off",
    ]):
        return "ALL_LIGHTS_OFF"

    if "phòng ngủ" in t and any(p in t for p in [
        "bật đèn",
        "mở đèn",
        "bật",
        "mở",
    ]):
        return "BEDROOM_LIGHTS_ON"

    if "phòng ngủ" in t and any(p in t for p in [
        "tắt đèn",
        "tắt",
    ]):
        return "BEDROOM_LIGHTS_OFF"

    if "phòng khách" in t and any(p in t for p in [
        "bật đèn",
        "mở đèn",
        "bật",
        "mở",
    ]):
        return "LIVING_ROOM_LIGHTS_ON"

    if "phòng khách" in t and any(p in t for p in [
        "tắt đèn",
        "tắt",
    ]):
        return "LIVING_ROOM_LIGHTS_OFF"

    if any(p in t for p in [
        "bật tất cả đèn",
        "mở tất cả đèn",
        "bật hết đèn",
        "mở hết đèn",
    ]):
        return "ALL_LIGHTS_ON"

    if any(p in t for p in [
        "tắt tất cả đèn",
        "tắt hết đèn",
    ]):
        return "ALL_LIGHTS_OFF"

    if "bedroom" in t and any(p in t for p in [
        "turn on",
        "light on",
        "lights on",
    ]):
        return "BEDROOM_LIGHTS_ON"

    if "bedroom" in t and any(p in t for p in [
        "turn off",
        "light off",
        "lights off",
    ]):
        return "BEDROOM_LIGHTS_OFF"

    if "living room" in t and any(p in t for p in [
        "turn on",
        "light on",
        "lights on",
    ]):
        return "LIVING_ROOM_LIGHTS_ON"

    if "living room" in t and any(p in t for p in [
        "turn off",
        "light off",
        "lights off",
    ]):
        return "LIVING_ROOM_LIGHTS_OFF"

    if any(p in t for p in [
        "turn on the light",
        "turn on the lights",
        "lights on",
        "light on",
    ]):
        return "LIGHTS_ON"

    if any(p in t for p in [
        "turn off the light",
        "turn off the lights",
        "lights off",
        "light off",
    ]):
        return "LIGHTS_OFF"

    if any(p in t for p in [
        "tell me something funny",
        "tell me a joke",
        "say something funny",
        "make me laugh",
    ]):
        return "JOKE_QUERY"

    if any(p in t for p in [
        "mấy giờ rồi",
        "bây giờ là mấy giờ",
    ]):
        return "TIME_QUERY"

    if any(p in t for p in [
        "hôm nay là ngày gì",
        "hôm nay ngày mấy",
    ]):
        return "TODAY_QUERY"

    if any(p in t for p in [
        "ngày mai là ngày gì",
        "ngày mai ngày mấy",
    ]):
        return "TOMORROW_QUERY"

    if "time" in t and any(word in t for word in [
        "what",
        "current",
        "tell",
    ]):
        return "TIME_QUERY"

    if "tomorrow" in t and any(word in t for word in [
        "day",
        "date",
        "days",
    ]):
        return "TOMORROW_QUERY"

    return "UNKNOWN"
