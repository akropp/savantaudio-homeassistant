"""Constants for savantaudio tests."""
from homeassistant.const import CONF_HOST, CONF_NAME, CONF_PORT

from custom_components.savantaudio.const import DEFAULT_PORT

# Serial number reported by the fake switch in conftest.py
MOCK_SERIAL = "sn=SN123"

# Mock config data to be used across multiple tests
MOCK_CONFIG = {CONF_HOST: "localhost", CONF_PORT: DEFAULT_PORT, CONF_NAME: "Savant"}

MOCK_OPTIONS = {
    "sources": {
        "1": {"name": "Sonos", "enabled": True},
        "2": {"name": "TV", "enabled": True},
    },
    "zones": {
        "savant_kitchen": {
            "number": 1,
            "name": "Kitchen",
            "enabled": True,
            "default": 1,
        },
        "savant_patio": {
            "number": 2,
            "name": "Patio",
            "enabled": True,
            "default": None,
        },
    },
}
