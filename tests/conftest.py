"""Shared fixtures: saved pages of kunta2.riihimaki.fi, riihimaki.fi and YouTube.

Real responses saved on 21.12.2026 (e-mail addresses replaced on the city
page), except ktweb_epj_*_9800 / *_250 / *_empty and youtube_live_on /
_upcoming, which are synthetic but shaped like the real pages (there was no
council agenda or live broadcast on that day). See fixtures/README.md.
"""

from __future__ import annotations

import asyncio
import functools
import importlib
import json
from pathlib import Path
import re

import aiohttp
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from custom_components.riihimaki.compass import CANDIDATES_URL
from custom_components.riihimaki.const import (
    CITY_COUNCIL_PAGE,
    CONF_BODIES,
    CONF_KEYWORDS,
    CONF_LIVE,
    CONF_SCAN_INTERVAL,
    CONF_YOUTUBE_API_KEY,
    DOMAIN,
    KTWEB_BASE,
    YOUTUBE_FEED_URL,
    YOUTUBE_LIVE_URL,
)
from custom_components.riihimaki.election import DATA_FILE
from custom_components.riihimaki.interests import API_BASE, DEFAULT_LIST
from custom_components.riihimaki.photos import IMAGE_BASE

FIXTURES = Path(__file__).parent / "fixtures"
NOW = "2026-12-21 10:00:00+00:00"
# Only the first bytes matter: no real portrait is stored in the repository.
PORTRAIT = b"\xff\xd8\xff\xe0 synthetic portrait"


def fixture_bytes(name: str) -> bytes:
    return (FIXTURES / name).read_bytes()


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in every test."""
    return


# Slow parsing that must run in an executor thread, never in Home Assistant's event loop.
# Add every new parser here as "module used from.function".
PARSERS = [
    "custom_components.riihimaki.coordinator.parse_api_live",
    "custom_components.riihimaki.ktweb.parse_feed",
    "custom_components.riihimaki.ktweb.parse_meeting_page",
    "custom_components.riihimaki.ktweb.parse_decision",
    "custom_components.riihimaki.coordinator.parse_city_page",
    "custom_components.riihimaki.coordinator.parse_recordings",
    "custom_components.riihimaki.coordinator.parse_live_page",
    "custom_components.riihimaki.coordinator.parse_register",
    "custom_components.riihimaki.coordinator.load_election",
    "custom_components.riihimaki.coordinator.parse_candidates",
    "custom_components.riihimaki.photos._scan",
    "custom_components.riihimaki.photos._write",
]


def _only_outside_event_loop(func, name):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return func(*args, **kwargs)
        raise AssertionError(f"{name} ran in the event loop; use an executor job")

    return wrapper


@pytest.fixture(autouse=True)
def no_parsing_in_event_loop(monkeypatch):
    """Fail every test in which a parser blocks the event loop."""
    for name in PARSERS:
        module, _, attribute = name.rpartition(".")
        owner = importlib.import_module(module)
        monkeypatch.setattr(
            owner, attribute, _only_outside_event_loop(getattr(owner, attribute), name)
        )


@pytest.fixture(autouse=True)
def photo_directory(monkeypatch, tmp_path) -> Path:
    """Portraits go to a temporary directory."""
    directory = tmp_path / "photos"
    monkeypatch.setattr("custom_components.riihimaki.photo_dir", lambda hass: directory)
    monkeypatch.setattr("custom_components.riihimaki.photos.photo_dir", lambda hass: directory)
    return directory


def feed(kind: str, body: str) -> str:
    return f"{KTWEB_BASE}{kind}_rssfeed.htm?toimielin={body}"


def page(kind: str, bid: str) -> str:
    return f"{KTWEB_BASE}{kind}_asil_tweb.htm?bid={bid}"


def register_sources(
    aioclient_mock: AiohttpClientMocker,
    *,
    council_agenda: bool = True,
    live: str = "off",
    board: bool = True,
    ktweb_down: bool = False,
    register: bool = True,
    compass: bool = True,
    photos: bool = True,
    decisions: bool = True,
) -> None:
    aioclient_mock.clear_requests()
    if compass:
        aioclient_mock.get(CANDIDATES_URL, content=compass_candidates())
    else:
        aioclient_mock.get(CANDIDATES_URL, status=503)
    portraits = re.compile(re.escape(IMAGE_BASE))
    if photos:
        aioclient_mock.get(portraits, content=PORTRAIT)
    else:
        aioclient_mock.get(portraits, exc=aiohttp.ClientError())
    items = re.compile(re.escape(f"{KTWEB_BASE}fileshow?doctype=7"))
    if decisions:
        aioclient_mock.get(items, content=decision_page())
    else:
        aioclient_mock.get(items, exc=aiohttp.ClientError())
    if ktweb_down:
        for kind in ("epj", "pk"):
            for body in ("250", "241"):
                aioclient_mock.get(feed(kind, body), status=500)
    aioclient_mock.get(
        feed("epj", "250"),
        content=fixture_bytes(
            "ktweb_epj_rss_250.xml" if council_agenda else "ktweb_epj_rss_empty.xml"
        ),
    )
    aioclient_mock.get(feed("pk", "250"), content=fixture_bytes("ktweb_pk_rss_250.xml"))
    aioclient_mock.get(page("epj", "9800"), content=fixture_bytes("ktweb_epj_asil_9800.htm"))
    aioclient_mock.get(page("pk", "9744"), content=fixture_bytes("ktweb_pk_asil_9744.htm"))
    if board:
        aioclient_mock.get(feed("epj", "241"), content=fixture_bytes("ktweb_epj_rss_empty.xml"))
        aioclient_mock.get(feed("pk", "241"), content=_board_feed())
        aioclient_mock.get(page("pk", "9775"), content=fixture_bytes("ktweb_pk_asil_9775.htm"))
    aioclient_mock.get(CITY_COUNCIL_PAGE, content=city_page())
    base = f"{API_BASE}/shared/list/{DEFAULT_LIST}"
    if register:
        aioclient_mock.get(f"{base}/entities", content=fixture_bytes("interests_entities.json"))
        aioclient_mock.get(f"{base}/users", content=fixture_bytes("interests_users.json"))
    else:
        aioclient_mock.get(f"{base}/entities", status=503)
        aioclient_mock.get(f"{base}/users", status=503)
    aioclient_mock.get(YOUTUBE_FEED_URL, content=fixture_bytes("youtube_feed.xml"))
    aioclient_mock.get(YOUTUBE_LIVE_URL, content=fixture_bytes(f"youtube_live_{live}.html"))


def compass_candidates() -> bytes:
    """Synthetic answer of the election compass: everyone in the bundled official
    results with a made-up year of birth, link and promises."""
    people = json.loads(DATA_FILE.read_text(encoding="utf-8"))["candidates"]
    return json.dumps(
        [
            {
                "id": 1000 + p["number"],
                "election_number": p["number"],
                "first_name": p["first"],
                "last_name": p["last"],
                "image": f"kuvat/akv2025/{1000 + p['number']}/00000000-0000-4000-8000-000000000000",
                "candidate_hidden": None,
                "info": {
                    "age": 2025 - p["age"],
                    "homepage_url": "http://example.fi/testi",
                    "election_promise_1": {"fi": "Testilupaus 1"},
                    "election_promise_2": {"fi": "Testilupaus 2"},
                },
            }
            for p in people
        ]
    ).encode()


def decision_page(
    decision: str = "Ehdotus hyväksyttiin.",
    handling: str = "",
    proposal: str = "Kaupunginvaltuusto päättää:<br />1. hyväksyä testin.<br />",
) -> bytes:
    """Synthetic text of one item in the real layout: the council's own handling,
    then the city board's. The real pages are UTF-16 without a byte order mark."""
    return (
        "<html><head><title>§ 1</title></head><body><main>"
        "<header><p>Kaupunginvaltuusto</p></header>"
        "<h1>86 § Testiasia</h1><p>Kaupunginvaltuusto 7.12.2026 86 §</p>"
        f"<h2>Päätös</h2><p>{decision}</p>"
        + (f"<h2>Käsittely</h2><p>{handling}</p>" if handling else "")
        + f"<h2>Päätösehdotus</h2><p>{proposal}</p>"
        "<h2>Esittelijä</h2><p>Kaupunginhallitus</p><p>-----------------</p>"
        "<p>Kaupunginhallitus 30.11.2026 301§</p><h2>Päätös</h2><p>Hallituksen päätös.</p>"
        "<h2>Käsittely</h2><p>Suoritetussa äänestyksessä annettiin 1 jaa-ääni ja 2 ei-ääntä.</p>"
        "</main></body></html>"
    ).encode("utf-16-le")


def city_page() -> bytes:
    """The real council page with one councillor renamed to a synthetic person of the
    register fixture, so that no real person's interests appear in the tests."""
    return fixture_bytes("city_council.html").replace(b"Aittola Eija", b"Testinen Teemu")


def _board_feed() -> bytes:
    """The minutes feed filtered to the city board (one meeting from the real feed)."""
    text = fixture_bytes("ktweb_pk_rss_250.xml").decode("latin-1")
    head = text[: text.index("<item>")]
    item = (
        "<item>\n<title>Kaupunginhallitus: 21/2026 14.12.2026 17:05</title>\n"
        "<link>https://kunta2.riihimaki.fi/ktwebscr/pk_asil_tweb.htm?bid=9775</link>\n"
        "<category>Kaupunginhallitus</category>\n</item>\n"
    )
    return (head + item + "</channel>\n</rss>\n").encode("latin-1")


@pytest.fixture
def sources(aioclient_mock: AiohttpClientMocker) -> AiohttpClientMocker:
    register_sources(aioclient_mock)
    return aioclient_mock


@pytest.fixture
def entry() -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Riihimäki",
        unique_id=DOMAIN,
        data={},
        options={
            CONF_BODIES: ["250", "241"],
            CONF_KEYWORDS: ["Uramo", "eduskuntavaal"],
            CONF_LIVE: True,
            CONF_SCAN_INTERVAL: 60,
            CONF_YOUTUBE_API_KEY: "",
        },
    )
