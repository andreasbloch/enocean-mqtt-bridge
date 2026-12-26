import json
import logging
import re


def publish_light_discovery(mqtt, device):
    """
    HA MQTT Discovery for light devices.
    - D2-01-0F (NodOn): on/off only, state from D2 status response
    - A5-38-08 (Dimmer): on/off + brightness 0-255, optimistic state
    """
    eep       = device.get("eep", "")
    object_id = re.sub(r"[^a-z0-9_]", "_", device["name"].lower())
    topic     = f"homeassistant/light/{object_id}/config"

    if eep == "A5-38-08" or (eep == "F6-02-01" and device.get("dimmer")):
        _publish_dimmer_discovery(mqtt, device, topic)
    else:
        _publish_onoff_discovery(mqtt, device, topic)


def _publish_onoff_discovery(mqtt, device, topic):
    """D2-01-0F NodOn — simple on/off light."""
    payload = {
        "name":          device["name"],
        "unique_id":     f"enocean_{device['enocean_id']}",
        "command_topic": f"enocean/{device['name']}/command",
        "state_topic":   f"enocean/{device['name']}/state",
        "payload_on":    "ON",
        "payload_off":   "OFF",
        "optimistic":    False,
        "device": {
            "identifiers":  [f"enocean_{device['enocean_id']}"],
            "name":         device["name"].replace("_", " "),
            "manufacturer": "NodOn",
            "model":        device.get("eep", "D2-01-0F"),
            "via_device":   "enocean_bridge",
        },
    }
    mqtt.client.publish(topic, json.dumps(payload), retain=True)
    logging.info("Published HA discovery for light %s", device["name"])


# The bridge publishes dimmer states mostly as JSON {"state": "ON", "brightness": N},
# but some paths publish a plain "ON"/"OFF" string (local toggle, state.json seeding).
# These templates accept both; a plain string carries no brightness -> ignored by HA.
_STATE_TPL = ("{% if value_json is defined and value_json is mapping %}"
              "{{ value_json.state }}{% else %}{{ value }}{% endif %}")
_BRIGHTNESS_TPL = ("{% if value_json is defined and value_json is mapping %}"
                   "{{ value_json.brightness }}{% endif %}")


def _publish_dimmer_discovery(mqtt, device, topic):
    """Dimmer (A5-38-08 or F6-02-01 Synergie21) — on/off + brightness control."""
    name  = device["name"]
    is_f6 = device.get("eep") == "F6-02-01"

    if is_f6:
        # Bridge publishes AND expects brightness as percent (0-100).
        brightness_scale    = 100
        command_tpl         = "brightness:{{ value }}"
        manufacturer        = "Synergie21"
    else:
        # A5-38-08: state brightness is 0-255, but "brightness:N" commands are
        # interpreted as percent by the sender -> convert HA's 0-255 to percent.
        brightness_scale    = 255
        command_tpl         = "brightness:{{ (value | int * 100 / 255) | round(0) | int }}"
        manufacturer        = "Synergie21"

    payload = {
        "name":                    name,
        "unique_id":               f"enocean_{device['enocean_id']}",
        "command_topic":           f"enocean/{name}/command",
        # Must match the state strings published by the bridge ("ON"/"OFF").
        # HA compares case-sensitive; commands are lower-cased by the bridge.
        "payload_on":              "ON",
        "payload_off":             "OFF",
        "state_topic":             f"enocean/{name}/state",
        "state_value_template":    _STATE_TPL,
        "brightness_command_topic": f"enocean/{name}/command",
        "brightness_command_template": command_tpl,
        "brightness_state_topic":  f"enocean/{name}/state",
        "brightness_value_template": _BRIGHTNESS_TPL,
        "brightness_scale":        brightness_scale,
        "on_command_type":         "brightness",
        "optimistic":              False,
        "device": {
            "identifiers":  [f"enocean_{device['enocean_id']}"],
            "name":         name.replace("_", " "),
            "manufacturer": manufacturer,
            "model":        device.get("eep", "LED Driver"),
            "via_device":   "enocean_bridge",
        },
    }
    mqtt.client.publish(topic, json.dumps(payload), retain=True)
    logging.info("Published HA discovery for dimmer %s", device["name"])
