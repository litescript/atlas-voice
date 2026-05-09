import os
import requests
from dotenv import load_dotenv


load_dotenv()
HA_URL = os.getenv("HA_URL", "").rstrip("/")
HA_TOKEN = os.getenv("HA_TOKEN", "")

ENTITIES = {
    "bedroom": "switch.third_reality_inc_3rsp02028bz_2",
    "living_room": "switch.third_reality_inc_3rsp02028bz",
}


def ha_configured() -> bool:
    return bool(HA_URL and HA_TOKEN)


def room_label(room: str) -> str:
    return room.replace("_", " ")


def call_ha_service(domain: str, service: str, payload: dict) -> bool:
    if not ha_configured():
        return False

    url = f"{HA_URL}/api/services/{domain}/{service}"
    headers = {
        "Authorization": f"Bearer {HA_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        r = requests.post(url, headers=headers, json=payload, timeout=5)
        r.raise_for_status()
        return True
    except Exception:
        return False


def lights_on(room: str = "bedroom") -> str:
    entity_id = ENTITIES.get(room)

    if not entity_id:
        return "I don't know which light that is yet."

    if "YOUR_" in entity_id:
        return f"I don't have the {room_label(room)} light entity set yet."

    if not ha_configured():
        return f"Home Assistant control for the {room_label(room)} light is not connected yet."

    ok = call_ha_service("switch", "turn_on", {"entity_id": entity_id})
    return f"{room_label(room).title()} light on." if ok else f"I couldn't turn on the {room_label(room)} light."


def lights_off(room: str = "bedroom") -> str:
    entity_id = ENTITIES.get(room)

    if not entity_id:
        return "I don't know which light that is yet."

    if "YOUR_" in entity_id:
        return f"I don't have the {room_label(room)} light entity set yet."

    if not ha_configured():
        return f"Home Assistant control for the {room_label(room)} light is not connected yet."

    ok = call_ha_service("switch", "turn_off", {"entity_id": entity_id})
    return f"{room_label(room).title()} light off." if ok else f"I couldn't turn off the {room_label(room)} light."

def all_lights_on() -> str:
    results = [lights_on(room) for room in ENTITIES]
    if all("on." in result.lower() for result in results):
        return "All lights on."
    return "I couldn't turn on all the lights."


def all_lights_off() -> str:
    results = [lights_off(room) for room in ENTITIES]
    if all("off." in result.lower() for result in results):
        return "All lights off."
    return "I couldn't turn off all the lights."
