"""Config flow and options flow tests for savantaudio."""
from custom_components.savantaudio.const import DOMAIN

from .const import MOCK_CONFIG, MOCK_SERIAL
from .test_init import setup_entry, zone_ids


async def test_user_flow(hass):
    """The user flow connects to the switch and creates an entry."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": "user"}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], MOCK_CONFIG
    )
    assert result["type"] == "create_entry"
    assert result["result"].unique_id == MOCK_SERIAL


async def test_options_flow(hass):
    """The options flow walks every step and adds the new zone."""
    entry = await setup_entry(hass)
    options = hass.config_entries.options

    result = await options.async_init(entry.entry_id)
    assert result["step_id"] == "sources"
    result = await options.async_configure(
        result["flow_id"], {"enabled_sources": ["1", "2", "3"]}
    )
    assert result["step_id"] == "source_names"
    result = await options.async_configure(
        result["flow_id"], {"input_1": "Sonos", "input_2": "TV", "input_3": "Phono"}
    )
    assert result["step_id"] == "zones"
    result = await options.async_configure(
        result["flow_id"], {"enabled_zones": ["1", "2", "3"]}
    )
    assert result["step_id"] == "zone_names"
    result = await options.async_configure(
        result["flow_id"], {"zone_1": "Kitchen", "zone_2": "Patio", "zone_3": "Den"}
    )
    assert result["step_id"] == "zone_defaults"
    result = await options.async_configure(
        result["flow_id"],
        {
            "default_zone_1": "Sonos",
            "default_zone_2": "-- None --",
            "default_zone_3": "Phono",
        },
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()

    assert zone_ids(hass) == [
        "media_player.savant_den",
        "media_player.savant_kitchen",
        "media_player.savant_patio",
    ]
