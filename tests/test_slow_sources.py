"""Sources that hang or fail must not hold up Home Assistant or the other sources."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
import re

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import (
    AiohttpClientMocker,
    AiohttpClientMockResponse,
)

from custom_components.riihimaki.const import (
    CITY_COUNCIL_PAGE,
    CONF_BODIES,
    EVENT_NEW_MINUTES,
    KTWEB_BASE,
    YOUTUBE_FEED_URL,
    YOUTUBE_LIVE_URL,
)
from custom_components.riihimaki.photos import IMAGE_BASE

from .conftest import NOW, city_page, feed, fixture_bytes, page, register_sources

MEETING_DAY = "2027-02-01 15:40:00+00:00"


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)


async def _later(hass: HomeAssistant, freezer: FrozenDateTimeFactory, minutes: int) -> None:
    freezer.tick(timedelta(minutes=minutes))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)


def _requests(mocker: AiohttpClientMocker, start: str) -> int:
    return sum(str(call[1]).startswith(start) for call in mocker.mock_calls)


def _override(mocker: AiohttpClientMocker, register: Callable[[], None]) -> None:
    """Put an answer before the ones already registered (the first match is used)."""
    count = len(mocker._mocks)
    register()
    mocker._mocks[:] = mocker._mocks[count:] + mocker._mocks[:count]


@pytest.mark.freeze_time(NOW)
async def test_hanging_ktweb_is_asked_once(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """One timeout is enough: not one for every feed of every followed body."""
    aioclient_mock.get(re.compile(re.escape(KTWEB_BASE)), exc=TimeoutError())
    await _setup(hass, entry)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert aioclient_mock.call_count == 1


@pytest.mark.freeze_time(NOW)
async def test_ktweb_hangs_after_setup(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Old data stays, and the next update tries again."""
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    register_sources(aioclient_mock)
    _override(
        aioclient_mock,
        lambda: aioclient_mock.get(re.compile(re.escape(KTWEB_BASE)), exc=TimeoutError()),
    )
    await _later(hass, freezer, 61)
    assert _requests(aioclient_mock, KTWEB_BASE) == 1
    assert hass.states.get("sensor.riihimaki_latest_decisions").state == "2026-12-07"
    assert hass.states.get("sensor.riihimaki_board_latest").state == "2026-12-14"

    register_sources(aioclient_mock)
    await _later(hass, freezer, 61)
    assert _requests(aioclient_mock, KTWEB_BASE) >= 4


@pytest.mark.freeze_time(NOW)
async def test_other_sources_read_at_the_same_time(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """A slow city page does not delay YouTube, so the waits do not add up."""
    youtube = {YOUTUBE_FEED_URL: asyncio.Event(), YOUTUBE_LIVE_URL: asyncio.Event()}

    async def city(method, url, data):
        for _ in range(100):  # the clock is frozen, so a timeout would never fire
            await asyncio.sleep(0)
        if not all(asked.is_set() for asked in youtube.values()):
            raise TimeoutError
        return AiohttpClientMockResponse(method, url, response=city_page())

    def answer(source: str, name: str):
        async def respond(method, url, data):
            youtube[source].set()
            return AiohttpClientMockResponse(method, url, response=fixture_bytes(name))

        return respond

    def slow() -> None:
        aioclient_mock.get(CITY_COUNCIL_PAGE, side_effect=city)
        aioclient_mock.get(
            YOUTUBE_FEED_URL, side_effect=answer(YOUTUBE_FEED_URL, "youtube_feed.xml")
        )
        aioclient_mock.get(
            YOUTUBE_LIVE_URL, side_effect=answer(YOUTUBE_LIVE_URL, "youtube_live_off.html")
        )

    register_sources(aioclient_mock)
    _override(aioclient_mock, slow)
    await _setup(hass, entry)
    assert hass.states.get("sensor.riihimaki_council_seats").state == "43"


@pytest.mark.freeze_time(NOW)
async def test_hanging_portraits_stop_the_button(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """The button does not wait for a timeout of every portrait."""
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    register_sources(aioclient_mock)
    _override(
        aioclient_mock,
        lambda: aioclient_mock.get(re.compile(re.escape(IMAGE_BASE + "kuvat")), exc=TimeoutError()),
    )
    try:
        await hass.services.async_call(
            "button", "press", {"entity_id": "button.riihimaki_refresh_compass"}, blocking=True
        )
    except HomeAssistantError:
        pytest.fail("the profiles themselves were read")
    assert _requests(aioclient_mock, IMAGE_BASE + "kuvat") == 1


@pytest.mark.freeze_time(MEETING_DAY)
async def test_live_checks_do_not_postpone_the_update(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The live page is read every 3 minutes, the feeds still once an hour."""
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    aioclient_mock.mock_calls.clear()
    for _ in range(22):
        await _later(hass, freezer, 3)
    assert _requests(aioclient_mock, YOUTUBE_LIVE_URL) >= 20
    assert _requests(aioclient_mock, feed("pk", "250")) == 1


@pytest.mark.freeze_time(MEETING_DAY)
async def test_slow_live_check_keeps_newer_data(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Data read while the live page was being waited for is not replaced by older data."""
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    coordinator = entry.runtime_data
    register_sources(aioclient_mock)
    newer = None

    async def live(method, url, data):
        nonlocal newer
        if newer is None:
            newer = object()  # the refresh below reads the live page too
            await coordinator.async_refresh()
            newer = coordinator.data
        return AiohttpClientMockResponse(
            method, url, response=fixture_bytes("youtube_live_on.html")
        )

    _override(aioclient_mock, lambda: aioclient_mock.get(YOUTUBE_LIVE_URL, side_effect=live))
    await _later(hass, freezer, 4)
    assert coordinator.data.agendas is newer.agendas
    assert hass.states.get("binary_sensor.riihimaki_live_broadcast").state == "on"


@pytest.mark.freeze_time(NOW)
async def test_failed_feed_after_restart_is_not_announced(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A feed that fails once does not make its old meetings new again."""
    register_sources(aioclient_mock)
    minutes = async_capture_events(hass, EVENT_NEW_MINUTES)
    await _setup(hass, entry)

    register_sources(aioclient_mock)
    _override(aioclient_mock, lambda: aioclient_mock.get(feed("pk", "250"), status=503))
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    register_sources(aioclient_mock)
    await _later(hass, freezer, 61)
    assert hass.states.get("sensor.riihimaki_latest_decisions").state == "2026-12-07"
    assert not minutes


@pytest.mark.freeze_time(NOW)
async def test_new_body_is_a_baseline(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """Following one more body does not read and announce all its old meetings."""
    register_sources(aioclient_mock)
    # Like the real feeds: 20 meetings, here under the board's address.
    _override(
        aioclient_mock,
        lambda: [
            aioclient_mock.get(
                feed("pk", "241"),
                content=fixture_bytes("ktweb_pk_rss_250.xml").replace(b"bid=", b"bid=7"),
            ),
            aioclient_mock.get(
                re.compile(re.escape(page("pk", "7"))),
                content=fixture_bytes("ktweb_pk_asil_9775.htm"),
            ),
        ],
    )
    minutes = async_capture_events(hass, EVENT_NEW_MINUTES)
    options = dict(entry.options)
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(entry, options={**options, CONF_BODIES: ["250"]})
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    aioclient_mock.mock_calls.clear()

    hass.config_entries.async_update_entry(entry, options=options)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.riihimaki_board_latest") is not None
    assert _requests(aioclient_mock, page("pk", "7")) == 1
    assert not minutes


@pytest.mark.freeze_time(NOW)
async def test_seen_meetings_of_older_versions(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    hass_storage: dict,
) -> None:
    """Data saved before feeds were recorded: what is new is still announced."""
    register_sources(aioclient_mock)
    hass_storage[f"riihimaki.{entry.entry_id}"] = {
        "version": 1,
        "key": f"riihimaki.{entry.entry_id}",
        "data": {"seen": ["minutes:9744"], "live_video": None, "decisions": {}},
    }
    # Only the board's newest minutes are missing from what was seen.
    _override(
        aioclient_mock,
        lambda: aioclient_mock.get(
            feed("pk", "250"), content=fixture_bytes("ktweb_epj_rss_empty.xml")
        ),
    )
    minutes = async_capture_events(hass, EVENT_NEW_MINUTES)
    await _setup(hass, entry)
    assert [e.data["number"] for e in minutes] == ["21/2026"]
