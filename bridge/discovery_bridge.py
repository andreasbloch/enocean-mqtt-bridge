import json
import logging


def publish_bridge_discovery(mqtt):
    """
    HA MQTT Discovery for the bridge itself.

    All device discovery payloads reference ``via_device: enocean_bridge``.
    Without a device carrying that identifier HA shows "Verbunden über
    Unbenanntes Gerät". This registers the bridge as a real device and gives
    a connectivity sensor fed by the availability topic (online / LWT offline).
    """
    payload = {
        "name":         "Verbindung",
        "unique_id":    "enocean_bridge_connectivity",
        "state_topic":  "enocean/bridge/availability",
        "payload_on":   "online",
        "payload_off":  "offline",
        "device_class": "connectivity",
        "device": {
            "identifiers":  ["enocean_bridge"],
            "name":         "EnOcean Bridge",
            "manufacturer": "enocean-mqtt-bridge",
            "model":        "Raspberry Pi Zero 2W + TCM310",
        },
    }
    # Cached by _CachingClient → re-published after broker reconnect / HA restart
    mqtt.client.publish("homeassistant/binary_sensor/enocean_bridge/config",
                        json.dumps(payload), retain=True)
    logging.info("Published HA discovery for the bridge device")
