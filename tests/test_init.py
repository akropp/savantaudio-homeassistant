"""Setup, reload and entity tests for savantaudio."""
from datetime import timedelta
from unittest.mock import patch

from homeassistant.helpers import device_registry as dr
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.savantaudio.const import DOMAIN

from .const import MOCK_CONFIG, MOCK_OPTIONS, MOCK_SERIAL


def make_entry() -> MockConfigEntry:
    """Create a config entry with two zones and two sources."""
    return MockConfigEntry(
        domain=DOMAIN, unique_id=MOCK_SERIAL, data=MOCK_CONFIG, options=MOCK_OPTIONS
    )


async def setup_entry(hass) -> MockConfigEntry:
    """Add and set up a config entry."""
    entry = make_entry()
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def zone_ids(hass) -> list:
    """Return the sorted media_player entity ids."""
    return sorted(state.entity_id for state in hass.states.async_all("media_player"))


async def test_setup_services_and_reload(hass):
    """Zones are created, respond to services and survive a reload."""
    entry = await setup_entry(hass)
    assert zone_ids(hass) == [
        "media_player.savant_kitchen",
        "media_player.savant_patio",
    ]

    state = hass.states.get("media_player.savant_kitchen")
    assert state.state == "on"
    assert state.attributes["source"] == "Sonos"
    assert state.attributes["source_list"] == ["Sonos", "TV"]

    target = {"entity_id": "media_player.savant_kitchen"}
    for service, data in (
        ("volume_set", {"volume_level": 0.5}),
        ("volume_up", {}),
        ("volume_down", {}),
        ("volume_mute", {"is_volume_muted": True}),
        ("select_source", {"source": "TV"}),
        ("select_sound_mode", {"sound_mode": "mono"}),
        ("turn_off", {}),
        ("turn_on", {}),
    ):
        await hass.services.async_call(
            "media_player", service, {**target, **data}, blocking=True
        )

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(zone_ids(hass)) == 2

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_zone_devices_linked_to_switch(hass):
    """Each zone device is attached to the switch device."""
    entry = await setup_entry(hass)
    registry = dr.async_get(hass)
    switch = registry.async_get_device_by_identifier(
        (DOMAIN, MOCK_SERIAL), entry.entry_id
    )
    assert switch is not None
    zones = [
        device
        for device in dr.async_entries_for_config_entry(registry, entry.entry_id)
        if device.id != switch.id
    ]
    assert sorted(device.name for device in zones) == ["Kitchen", "Patio"]
    assert all(device.via_device_id == switch.id for device in zones)


async def test_zone_linked_to_unlisted_source(hass, fake_switch):
    """A zone linked to an input that isn't enabled is still created."""
    fake_switch[2] = 5
    await setup_entry(hass)
    assert len(zone_ids(hass)) == 2
    assert hass.states.get("media_player.savant_patio").attributes["source"] == (
        "Source 5"
    )


async def test_unreachable_switch_is_retried(hass):
    """Setup is retried when the switch cannot be reached at startup."""
    entry = make_entry()
    entry.add_to_hass(hass)
    with patch("savantaudio.client.Switch.connect", side_effect=OSError("down")):
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert zone_ids(hass) == []

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=120))
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(zone_ids(hass)) == 2


async def test_disabled_zone_is_removed(hass):
    """Removing a zone from the options removes its entity and device."""
    entry = await setup_entry(hass)
    options = {
        "sources": MOCK_OPTIONS["sources"],
        "zones": {"savant_kitchen": MOCK_OPTIONS["zones"]["savant_kitchen"]},
    }
    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done()

    assert zone_ids(hass) == ["media_player.savant_kitchen"]
    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert sorted(device.name for device in devices) == ["Kitchen", "Savant"]


async def test_link_changes_update_state(hass):
    """Source and power changes are reflected at once and survive off/on.

    The fake connection holds its lock while replies are handled, as the real
    one does, so this hangs if a link-change handler talks to the switch.
    """
    await setup_entry(hass)
    target = {"entity_id": "media_player.savant_kitchen"}

    async def call(service, **data):
        await hass.services.async_call(
            "media_player", service, {**target, **data}, blocking=True
        )
        return hass.states.get("media_player.savant_kitchen")

    state = await call("select_source", source="TV")
    assert (state.state, state.attributes["source"]) == ("on", "TV")

    state = await call("turn_off")
    assert state.state == "off"

    state = await call("turn_on")
    assert (state.state, state.attributes["source"]) == ("on", "TV")
