"""Setting up the integration with saved pages, entities, events and diagnostics."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path
import re

from freezegun.api import FrozenDateTimeFactory
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.riihimaki.compass import CANDIDATES_URL
from custom_components.riihimaki.const import (
    CONF_BODIES,
    CONF_KEYWORDS,
    EVENT_BROADCAST_STARTED,
    EVENT_KEYWORD_MATCH,
    EVENT_NEW_AGENDA,
    EVENT_NEW_MINUTES,
)
from custom_components.riihimaki.diagnostics import async_get_config_entry_diagnostics
from custom_components.riihimaki.interests import DEFAULT_LIST, REGISTER_HOST
from custom_components.riihimaki.photos import IMAGE_BASE

from .conftest import NOW, feed, register_sources


async def _setup(hass: HomeAssistant, entry: MockConfigEntry) -> None:
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


@pytest.mark.freeze_time(NOW)
async def test_entities(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert entry.state is ConfigEntryState.LOADED

    status = hass.states.get("sensor.riihimaki_council_status")
    assert status.state == "christmas_break"
    assert status.attributes["season"] == "winter"
    assert status.attributes["session_period"] == "autumn"
    assert status.attributes["days_until_next"] == 42
    assert status.attributes["break"] == "christmas_break"

    nxt = hass.states.get("sensor.riihimaki_next_meeting")
    assert nxt.state == "2027-02-01T16:00:00+00:00"
    assert nxt.attributes["title"] == "Kaupunginvaltuusto 1/2027"
    assert nxt.attributes["item_count"] == 8
    assert nxt.attributes["agenda_url"].endswith("epj_asil_tweb.htm?bid=9800")
    uramo = nxt.attributes["agenda_items"][2]
    assert uramo["number"] == "3"
    assert uramo["keywords"] == ["Uramo"]
    assert uramo["attachments"] == 2
    assert nxt.attributes["agenda_items"][0]["routine"] is True

    latest = hass.states.get("sensor.riihimaki_latest_decisions")
    assert latest.state == "2026-12-07"
    assert latest.attributes["number"] == "8/2026"
    assert latest.attributes["item_count"] > 3
    assert latest.attributes["earlier"][0]["number"] == "7/2026"

    board = hass.states.get("sensor.riihimaki_board_latest")
    assert board.state == "2026-12-14"
    assert board.attributes["type"] == "minutes"
    assert board.attributes["number"] == "21/2026"

    seats = hass.states.get("sensor.riihimaki_council_seats")
    assert seats.state == "43"
    assert seats.attributes["seats"]["SDP"] == 14
    first = dict(seats.attributes["councillors"][0])
    election = first.pop("election")
    # Read from the election compass in the background.
    assert first.pop("promises") == ["Testilupaus 1", "Testilupaus 2"]
    assert first.pop("promises_url").endswith("/kuntavaalit2025/305/ehdokkaat/1107")
    assert first.pop("socials") == {"website": "https://example.fi/testi"}
    assert first.pop("photo") == "/riihimaki/photos/107-taru-ahoniemi.jpg"
    assert first == {
        "name": "Ahoniemi Taru",
        "party": "SDP",
        "email": "taru.ahoniemi@example.fi",
        "profession": "maankäyttöasiantuntija",
    }
    # Official results of the 2025 municipal election (bundled).
    assert election["number"] == 107
    assert election["age"] == 39
    assert election["birth_year"] == 1986  # from the election compass
    assert election["votes"] == election["advance"] + election["election_day"] == 145
    assert election["status"] == "elected"
    assert election["date"] == "2025-04-13"
    assert election["districts"][0] == {
        "id": "008",
        "name": "Äänestysalue 8",
        "votes": 41,
        "place": "Patastenmäki",
    }
    assert sum(d["votes"] for d in election["districts"]) == 145
    # Everyone but the councillor renamed to a synthetic test person.
    assert [c["name"] for c in seats.attributes["councillors"] if "election" not in c] == [
        "Testinen Teemu"
    ]
    assert seats.attributes["interests_url"] == f"{REGISTER_HOST}/shared/list/{DEFAULT_LIST}"
    declared = [c for c in seats.attributes["councillors"] if "interests" in c]
    assert [c["name"] for c in declared] == ["Testinen Teemu"]
    assert [g["category"] for g in declared[0]["interests"]] == [
        "Johtotehtävät ja luottamustoimet",
        "Merkittävä varallisuus",
        "Muu sidonnaisuus",
    ]
    assert declared[0]["interests_url"].endswith("/user/00000000-0000-4000-8000-000000000001")

    matches = hass.states.get("sensor.riihimaki_keyword_matches")
    assert int(matches.state) >= 4  # Uramo + three parliamentary election items
    assert {m["body"] for m in matches.attributes["matches"]} == {
        "Kaupunginvaltuusto",
        "Kaupunginhallitus",
    }

    live = hass.states.get("binary_sensor.riihimaki_live_broadcast")
    assert live.state == "off"
    assert live.attributes["latest_recording_title"] == "Valtuusto 7.12.2026"
    assert live.attributes["council_meeting"] is False

    calendar = hass.states.get("calendar.riihimaki_meetings")
    assert calendar.attributes["message"] == "Kaupunginvaltuusto 1/2027"


@pytest.mark.freeze_time(NOW)
async def test_calendar_events(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    await _setup(hass, entry)
    events = await hass.services.async_call(
        "calendar",
        "get_events",
        {
            "entity_id": "calendar.riihimaki_meetings",
            "start_date_time": "2026-12-01T00:00:00+02:00",
            "end_date_time": "2027-12-31T00:00:00+02:00",
        },
        blocking=True,
        return_response=True,
    )
    found = events["calendar.riihimaki_meetings"]["events"]
    summaries = [e["summary"] for e in found]
    assert summaries[:3] == [
        "Kaupunginvaltuusto 8/2026",
        "Kaupunginhallitus 21/2026",
        "Kaupunginvaltuusto 1/2027",
    ]
    assert "Kaupunginvaltuusto (varaus)" in summaries
    # One event per day: the agenda of 1.2.2027 replaces the date on the city page.
    assert sum(1 for e in found if e["start"].startswith("2027-02-01")) == 1


@pytest.mark.freeze_time(NOW)
async def test_upcoming_meetings(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    await _setup(hass, entry)
    upcoming = hass.states.get("sensor.riihimaki_next_meeting").attributes["upcoming"]
    assert upcoming[0] == {
        "body": "Kaupunginvaltuusto",
        "start": "2027-02-01T18:00:00+02:00",
        "number": "1/2027",
        "url": upcoming[0]["url"],
    }
    assert upcoming[0]["url"].endswith("bid=9800")
    starts = [m["start"] for m in upcoming]
    assert 1 < len(starts) <= 12
    assert starts == sorted(starts)
    assert any(m.get("tentative") for m in upcoming)


@pytest.mark.freeze_time(NOW)
async def test_decisions_read_once(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    """What was decided is read once per item, kept over restarts and retried later."""

    def requests() -> int:
        return sum("doctype=7" in str(c[1]) for c in aioclient_mock.mock_calls)

    def items() -> list[dict]:
        return hass.states.get("sensor.riihimaki_latest_decisions").attributes["items"]

    async def later(minutes: int) -> None:
        freezer.tick(timedelta(minutes=minutes))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    register_sources(aioclient_mock, decisions=False)
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert requests() == 1  # the server is down: the rest is not tried
    assert not any("decision" in i for i in items())
    await later(61)
    assert requests() == 1

    register_sources(aioclient_mock)
    aioclient_mock.mock_calls.clear()
    await later(181)
    wanted = [i for i in items() if not i.get("routine")]
    assert requests() == len(wanted) > 3
    assert all(i["decision"] == "Ehdotus hyväksyttiin." for i in wanted)
    assert not any("decision" in i for i in items() if i.get("routine"))

    aioclient_mock.mock_calls.clear()
    await later(200)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert requests() == 0
    assert sum("decision" in i for i in items()) == len(wanted)


async def test_setup_fails_without_ktweb(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    for kind in ("epj", "pk"):
        for body in ("250", "241"):
            aioclient_mock.get(feed(kind, body), status=503)
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.freeze_time(NOW)
async def test_events_only_for_new(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    register_sources(aioclient_mock, council_agenda=False)
    agendas = async_capture_events(hass, EVENT_NEW_AGENDA)
    minutes = async_capture_events(hass, EVENT_NEW_MINUTES)
    keywords = async_capture_events(hass, EVENT_KEYWORD_MATCH)
    await _setup(hass, entry)
    assert not agendas and not minutes and not keywords  # first run is only a baseline

    register_sources(aioclient_mock, council_agenda=True)
    freezer.tick(timedelta(minutes=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(agendas) == 1
    assert agendas[0].data["number"] == "1/2027"
    assert "Uramon koulun peruskorjauksen hankesuunnitelma" in agendas[0].data["items"]
    assert "Pöytäkirjantarkastajien vaali" not in agendas[0].data["items"]
    assert [e.data["keyword"] for e in keywords] == ["Uramo"]
    assert keywords[0].data["item_number"] == "3"
    assert not minutes

    # Nothing again on a reload: what was seen is stored.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert len(agendas) == 1


@pytest.mark.freeze_time("2027-02-01 15:40:00+00:00")
async def test_live_broadcast(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    register_sources(aioclient_mock, live="off")
    started = async_capture_events(hass, EVENT_BROADCAST_STARTED)
    await _setup(hass, entry)
    assert hass.states.get("sensor.riihimaki_council_status").state == "meeting_today"
    assert hass.states.get("binary_sensor.riihimaki_live_broadcast").state == "off"

    register_sources(aioclient_mock, live="on")
    freezer.tick(timedelta(minutes=4))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    live = hass.states.get("binary_sensor.riihimaki_live_broadcast")
    assert live.state == "on"
    assert live.attributes["video_url"] == "https://www.youtube.com/watch?v=LiVeVidEo01"
    assert live.attributes["council_meeting"] is True
    assert hass.states.get("sensor.riihimaki_council_status").state == "live"
    assert len(started) == 1
    assert started[0].data["council"] is True

    # Still live on the next check: no second event.
    freezer.tick(timedelta(minutes=4))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert len(started) == 1


@pytest.mark.freeze_time(NOW)
async def test_live_page_not_polled_outside_meetings(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    sources: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    before = sources.call_count
    freezer.tick(timedelta(minutes=10))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert sources.call_count == before


@pytest.mark.freeze_time(NOW)
async def test_keep_data_when_ktweb_fails(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    register_sources(aioclient_mock, ktweb_down=True)
    freezer.tick(timedelta(minutes=61))
    async_fire_time_changed(hass)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert hass.states.get("sensor.riihimaki_latest_decisions").state == "2026-12-07"
    assert hass.states.get("sensor.riihimaki_next_meeting").state == "2027-02-01T16:00:00+00:00"


@pytest.mark.freeze_time(NOW)
async def test_register_of_interests_daily_and_kept(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
) -> None:
    register_sources(aioclient_mock)
    await _setup(hass, entry)
    entities = f"https://api.sidonnaisuudet.fi/shared/list/{DEFAULT_LIST}/entities"
    assert sum(1 for call in aioclient_mock.mock_calls if str(call[1]) == entities) == 1
    # Hourly updates do not read the register again; a failed daily read keeps it.
    register_sources(aioclient_mock, register=False)

    async def hours(count: int) -> int:
        for _ in range(count):
            freezer.tick(timedelta(minutes=61))
            async_fire_time_changed(hass)
            await hass.async_block_till_done(wait_background_tasks=True)
        return sum(1 for call in aioclient_mock.mock_calls if str(call[1]) == entities)

    assert await hours(22) == 0
    assert await hours(3) >= 1
    seats = hass.states.get("sensor.riihimaki_council_seats")
    assert any("interests" in c for c in seats.attributes["councillors"])


@pytest.mark.freeze_time(NOW)
async def test_no_register(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    register_sources(aioclient_mock, register=False)
    await _setup(hass, entry)
    seats = hass.states.get("sensor.riihimaki_council_seats")
    assert seats.state == "43"
    assert not any("interests" in c for c in seats.attributes["councillors"])


@pytest.mark.freeze_time(NOW)
async def test_unfollowed_body_removed(
    hass: HomeAssistant, entry: MockConfigEntry, sources
) -> None:
    await _setup(hass, entry)
    registry = er.async_get(hass)
    assert registry.async_get("sensor.riihimaki_board_latest")
    hass.config_entries.async_update_entry(
        entry, options={**entry.options, CONF_BODIES: ["250"], CONF_KEYWORDS: []}
    )
    await hass.async_block_till_done()
    assert registry.async_get("sensor.riihimaki_board_latest") is None
    assert registry.async_get("sensor.riihimaki_keyword_matches") is None
    assert hass.states.get("sensor.riihimaki_latest_decisions").state == "2026-12-07"


@pytest.mark.freeze_time(NOW)
async def test_other_body_sensor(hass: HomeAssistant, sources) -> None:
    sources.get(feed("epj", "257"), content=b"<rss><channel></channel></rss>")
    sources.get(feed("pk", "257"), content=b"<rss><channel></channel></rss>")
    entry = MockConfigEntry(
        domain="riihimaki", unique_id="riihimaki", options={CONF_BODIES: ["250", "257"]}
    )
    await _setup(hass, entry)
    state = hass.states.get("sensor.riihimaki_tekninen_lautakunta_latest")
    assert state.state == "unknown"
    assert state.attributes["body"] == "Tekninen lautakunta"
    assert state.attributes["friendly_name"] == "Riihimäki Tekninen lautakunta"


@pytest.mark.freeze_time(NOW)
async def test_diagnostics(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    await _setup(hass, entry)
    result = await async_get_config_entry_diagnostics(hass, entry)
    assert result["entry"]["options"][CONF_KEYWORDS] == "**REDACTED**"
    assert result["coordinator"]["keyword_count"] == 2
    assert result["data"]["councillors"] == 43
    assert result["data"]["interests"] == 2
    assert result["data"]["election_matches"] == 42
    assert "Esimerkki" not in str(result)
    text = str(result)
    assert "Uramo" not in text
    assert "@" not in text


@pytest.mark.freeze_time(NOW)
async def test_compass_read_once(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    photo_directory: Path,
    hass_storage: dict,
) -> None:
    """The compass and the portraits are read once and what fails is retried the next day."""

    def requests(start: str = IMAGE_BASE) -> int:
        return sum(str(c[1]).startswith(start) for c in aioclient_mock.mock_calls)

    def with_photo() -> list[dict]:
        seats = hass.states.get("sensor.riihimaki_council_seats")
        return [c for c in seats.attributes["councillors"] if "photo" in c]

    async def hours(count: int) -> None:
        freezer.tick(timedelta(hours=count))
        async_fire_time_changed(hass)
        await hass.async_block_till_done(wait_background_tasks=True)

    register_sources(aioclient_mock, compass=False)
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert requests(CANDIDATES_URL) == 1
    assert requests() == 0
    seats = hass.states.get("sensor.riihimaki_council_seats")
    assert seats.state == "43"
    assert not any("promises" in c for c in seats.attributes["councillors"])
    await hours(2)
    assert requests(CANDIDATES_URL) == 1  # not again on the same day

    register_sources(aioclient_mock, photos=False)
    aioclient_mock.mock_calls.clear()
    await hours(24)
    assert requests(CANDIDATES_URL) == 1
    seats = hass.states.get("sensor.riihimaki_council_seats")
    assert sum("promises" in c for c in seats.attributes["councillors"]) == 42
    wanted = requests()
    assert wanted > 30
    assert not with_photo()
    await hours(2)
    assert requests() == wanted

    register_sources(aioclient_mock)
    aioclient_mock.mock_calls.clear()
    await hours(24)
    assert requests(CANDIDATES_URL) == 0  # saved, only the portraits were missing
    people = with_photo()
    assert len(people) == wanted == len(list(photo_directory.iterdir()))
    assert all(re.match(r"^/riihimaki/photos/\d+-[a-z-]+\.jpg$", p["photo"]) for p in people)

    aioclient_mock.mock_calls.clear()
    await hours(25)
    assert requests() == 0

    # Saved pictures are found after a restart and deleted with the integration.
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert requests() == requests(CANDIDATES_URL) == 0
    assert len(with_photo()) == wanted
    assert all("promises" in p for p in with_photo())
    assert "riihimaki.compass" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert not photo_directory.exists()
    assert "riihimaki.compass" not in hass_storage


@pytest.mark.freeze_time(NOW)
async def test_refresh_button(
    hass: HomeAssistant, entry: MockConfigEntry, aioclient_mock: AiohttpClientMocker
) -> None:
    """The user can read the compass again; a failure keeps what was read earlier."""

    async def press() -> None:
        aioclient_mock.mock_calls.clear()
        await hass.services.async_call(
            "button", "press", {"entity_id": "button.riihimaki_refresh_compass"}, blocking=True
        )

    def councillor() -> dict:
        return hass.states.get("sensor.riihimaki_council_seats").attributes["councillors"][0]

    register_sources(aioclient_mock)
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    await press()
    urls = [str(c[1]) for c in aioclient_mock.mock_calls]
    assert urls[0] == CANDIDATES_URL
    assert len(urls) == 43  # the compass and the portraits of 42 councillors

    register_sources(aioclient_mock, compass=False)
    with pytest.raises(HomeAssistantError):
        await press()
    assert councillor()["promises"] == ["Testilupaus 1", "Testilupaus 2"]
    assert councillor()["photo"]


@pytest.mark.freeze_time(NOW)
async def test_unload(hass: HomeAssistant, entry: MockConfigEntry, sources) -> None:
    await _setup(hass, entry)
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED


async def test_card_registered(hass: HomeAssistant) -> None:
    """The bundled card is served and added to every dashboard, once."""
    from unittest.mock import AsyncMock, MagicMock, patch

    from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL

    from custom_components.riihimaki import frontend

    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    hass.data[DATA_EXTRA_MODULE_URL] = MagicMock()
    with patch.object(frontend, "add_extra_js_url") as add:
        await frontend.async_register_card(hass)
        await frontend.async_register_card(hass)
    add.assert_called_once()
    assert add.call_args[0][1].startswith("/riihimaki/riihimaki-card.js?v=")
    paths = hass.http.async_register_static_paths.call_args[0][0]
    assert paths[0].path.endswith("frontend/riihimaki-card.js")


@pytest.mark.freeze_time(NOW)
async def test_removing_entry_deletes_storage(
    hass: HomeAssistant, entry: MockConfigEntry, sources, hass_storage
) -> None:
    await _setup(hass, entry)
    await hass.async_block_till_done(wait_background_tasks=True)
    key = f"riihimaki.{entry.entry_id}"
    assert key in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage
