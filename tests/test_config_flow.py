"""Config, options and reconfigure flows."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.riihimaki.const import (
    CONF_BODIES,
    CONF_KEYWORDS,
    CONF_LIVE,
    CONF_SCAN_INTERVAL,
    CONF_YOUTUBE_API_KEY,
    DOMAIN,
)

from .conftest import NOW, feed, register_sources

USER_INPUT = {
    CONF_BODIES: ["250", "241"],
    CONF_KEYWORDS: "Peltosaari, Uramon koulu\nkaavoitus, x",
    CONF_LIVE: True,
    CONF_SCAN_INTERVAL: 45,
}


async def test_user_flow(hass: HomeAssistant, sources: AiohttpClientMocker) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["title"] == "Riihimäki"
    assert result["options"] == {
        CONF_BODIES: ["250", "241"],
        CONF_KEYWORDS: ["Peltosaari", "Uramon koulu", "kaavoitus"],
        CONF_LIVE: True,
        CONF_SCAN_INTERVAL: 45,
        CONF_YOUTUBE_API_KEY: "",
    }


async def test_user_flow_cannot_connect(
    hass: HomeAssistant, aioclient_mock: AiohttpClientMocker
) -> None:
    aioclient_mock.get(feed("pk", "250"), status=503)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}

    register_sources(aioclient_mock)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_single_entry(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] in ("already_configured", "single_instance_allowed")


@pytest.mark.freeze_time(NOW)
async def test_options_flow(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            CONF_BODIES: ["250"],
            CONF_KEYWORDS: "",
            CONF_LIVE: False,
            CONF_SCAN_INTERVAL: 120,
            CONF_YOUTUBE_API_KEY: " abc ",
        },
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_BODIES] == ["250"]
    assert entry.options[CONF_YOUTUBE_API_KEY] == "abc"
    assert entry.runtime_data.live_tracking is False
    assert hass.states.get("binary_sensor.riihimaki_live_broadcast").state == "unknown"


@pytest.mark.freeze_time(NOW)
async def test_reconfigure(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    result = await entry.start_reconfigure_flow(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "reconfigure"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**USER_INPUT, CONF_KEYWORDS: "Peltosaari"}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    assert entry.options[CONF_KEYWORDS] == ["Peltosaari"]
    # Same entity ids after the reload.
    assert hass.states.get("sensor.riihimaki_next_meeting").state == "2027-02-01T16:00:00+00:00"
    assert hass.states.get("sensor.riihimaki_keyword_matches").state == "1"


async def test_reconfigure_cannot_connect(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    entry.add_to_hass(hass)
    aioclient_mock.get(feed("pk", "250"), status=503)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(result["flow_id"], USER_INPUT)
    assert result["errors"] == {"base": "cannot_connect"}
