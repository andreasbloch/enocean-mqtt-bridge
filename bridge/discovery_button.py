import json
import logging
import re

# Event types published by EnOceanReceiver._on_button()
BUTTON_EVENT_TYPES = [
    f"{btn}_{action}"
    for btn in ("A_up", "A_down", "B_up", "B_down")
    for action in ("press", "release")
]


def publish_button_discovery(mqtt, device):
    """Home Assistant MQTT Discovery: F6-02-01 rocker/push button as `event` entity."""

    object_id = re.sub(r"[^a-z0-9_]", "_", device["name"].lower())
    topic     = f"homeassistant/event/{object_id}/config"

    payload = {
        "name":         device["name"].replace("_", " "),
        "unique_id":    f"enocean_{device['enocean_id']}_event",
        "state_topic":  f"enocean/{device['name']}/event",
        "device_class": "button",
        "event_types":  BUTTON_EVENT_TYPES,
        "device": {
            "identifiers":  [f"enocean_{device['enocean_id']}"],
            "name":         device["name"].replace("_", " "),
            "manufacturer": device.get("manufacturer", "EnOcean"),
            "model":        device.get("eep", "F6-02-01"),
            "via_device":   "enocean_bridge",
        },
    }

    # Cached by _CachingClient → re-published after broker reconnect / HA restart
    mqtt.client.publish(topic, json.dumps(payload), retain=True)
    logging.info("Published HA discovery for button %s", device["name"])
