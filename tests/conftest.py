"""Global fixtures for savantaudio integration."""
import re
from unittest.mock import patch

import pytest

pytest_plugins = "pytest_homeassistant_custom_component"

# Output number -> input number reported by the fake switch. Outputs that are
# not listed report input 1. Tests may modify this; it is reset after each test.
FAKE_LINKS: dict = {}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable loading custom integrations in all tests."""
    yield


def fake_replies(command: str):
    """Return the canned replies of the fake switch for a command."""
    match = re.match(r"([a-z\-]+?)(\d+)?(?:[:.](.*))?$", command)
    name, num, arg = match.group(1), match.group(2), match.group(3)
    if command == "fwrev":
        yield "fwrevPrimary; 1.2.3"
    elif command == "fpga-rev":
        yield "fpga-rev7"
    elif command == "status":
        yield (
            "statusAPI1.0; pn=PN1; sn=SN123; rev=A; ready=yes; "
            "Standalone-Audio-Switch-With-Delay"
        )
    elif name == "switch-get":
        yield f"switch{num}.{FAKE_LINKS.get(int(num), 1)}"
    elif name == "switch-set":
        FAKE_LINKS[int(num)] = 0 if arg == "disconnect" else int(arg)
        yield f"switch{num}.{FAKE_LINKS[int(num)]}"
    elif name == "ainput-trim-get":
        yield f"ainput-trim{num}:0dB"
    elif name == "ainput-conf-get":
        yield f"ainput-conf{num}:coaxial"
    elif name == "aoutput-vol-get":
        yield f"aoutput-vol{num}:-10dB"
    elif name == "aoutput-conf-get":
        yield f"aoutput-conf{num}:processed"
    elif name == "aoutput-mute-get":
        yield f"aoutput-mute{num}:off"
    elif name == "aoutput-mono-get":
        yield f"aoutput-mono{num}:off"
    elif name == "aoutput-delayboth-get":
        yield f"aoutput-delayleft{num}:0ms"
        yield f"aoutput-delayright{num}:0ms"
    elif "-set" in name:
        yield f"{name.replace('-set', '')}{num}:{arg}"
    else:
        raise AssertionError(f"unexpected command: {command}")


async def fake_send(self, command: str):
    """Stand in for savantaudio.client.Connection.send with canned replies.

    Like the real connection, the lock is held while replies are yielded, so a
    reply handler that sends another command deadlocks here too.
    """
    async with self._lock:
        for reply in fake_replies(command):
            yield reply


@pytest.fixture(autouse=True)
def fake_switch():
    """Replace the switch's TCP connection with canned replies."""
    with patch("savantaudio.client.Connection.send", fake_send):
        yield FAKE_LINKS
    FAKE_LINKS.clear()
