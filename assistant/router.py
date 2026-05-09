from assistant.intents import detect_intent
from assistant.tools.datetime_tools import get_time, get_today, get_tomorrow
from assistant.tools.system_tools import get_status, get_help
from assistant.tools.ha_tools import lights_on, lights_off, all_lights_on, all_lights_off


def route_text(text: str, state, llm_fallback):
    intent = detect_intent(text)
    state.last_user_text = text
    state.last_intent = intent

    if intent == "TIME_QUERY":
        reply = get_time()

    elif intent == "TODAY_QUERY":
        reply = get_today()

    elif intent == "TOMORROW_QUERY":
        reply = get_tomorrow()

    elif intent == "STATUS_QUERY":
        reply = get_status()

    elif intent == "HELP_QUERY":
        reply = get_help()

    elif intent == "REPEAT":
        reply = state.last_reply or "I don't have anything to repeat yet."

    elif intent == "ALL_LIGHTS_ON":
        reply = all_lights_on()

    elif intent == "ALL_LIGHTS_OFF":
        reply = all_lights_off()

    elif intent == "BEDROOM_LIGHTS_ON":
        reply = lights_on("bedroom")

    elif intent == "BEDROOM_LIGHTS_OFF":
        reply = lights_off("bedroom")

    elif intent == "LIVING_ROOM_LIGHTS_ON":
        reply = lights_on("living_room")

    elif intent == "LIVING_ROOM_LIGHTS_OFF":
        reply = lights_off("living_room")

    elif intent == "LIGHTS_ON":
        reply = lights_on()

    elif intent == "LIGHTS_OFF":
        reply = lights_off()

    elif intent == "IDENTITY_QUERY":
        reply = "I'm Atlas, your local voice assistant running on the Jetson."

    elif intent == "JOKE_QUERY":
        reply = "I told my CPU a joke, but it needed more cache to get it."

    else:
        reply = llm_fallback(text)

    state.last_reply = reply
    return reply
