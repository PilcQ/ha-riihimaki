"""Data update coordinator of the Riihimäki integration."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
import json
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .broadcast import (
    BroadcastError,
    is_council,
    parse_api_live,
    parse_live_page,
    parse_recordings,
)
from .compass import CANDIDATES_URL, PROFILE_VERSION, parse_candidates
from .const import (
    AGENDA_REFRESH,
    BODIES,
    CITY_COUNCIL_PAGE,
    CITY_PAGE_INTERVAL,
    COMPASS_RETRY_INTERVAL,
    CONF_BODIES,
    CONF_KEYWORDS,
    CONF_LIVE,
    CONF_SCAN_INTERVAL,
    CONF_YOUTUBE_API_KEY,
    COUNCIL,
    DECISIONS_RETRY_INTERVAL,
    DEFAULT_BODIES,
    DEFAULT_SCAN_MINUTES,
    DOMAIN,
    EVENT_BROADCAST_STARTED,
    EVENT_KEYWORD_MATCH,
    EVENT_NEW_AGENDA,
    EVENT_NEW_MINUTES,
    INTERESTS_INTERVAL,
    LIVE_INTERVAL,
    LIVE_WINDOW_AFTER,
    LIVE_WINDOW_BEFORE,
    RECORDINGS_KEPT,
    STORAGE_VERSION,
    YOUTUBE_API_URL,
    YOUTUBE_CHANNEL_ID,
    YOUTUBE_FEED_URL,
    YOUTUBE_LIVE_URL,
)
from .election import councillor_result, load_election
from .fetch import FetchError, async_fetch
from .interests import API_BASE, DEFAULT_LIST, TENANT, parse_register
from .ktweb import KtwebClient, KtwebError
from .model import AGENDA, MINUTES, FeedEntry, Item, LiveStatus, Meeting, RiihimakiData
from .photos import PhotoStore
from .schedule import merge_starts, parse_city_page

_LOGGER = logging.getLogger(__name__)

type RiihimakiConfigEntry = ConfigEntry[RiihimakiCoordinator]


def parse_keywords(raw: Any) -> list[str]:
    """Keywords from the options: a list, or text separated by commas or lines."""
    if isinstance(raw, str):
        raw = raw.replace("\n", ",").split(",")
    words = [str(w).strip() for w in raw or []]
    return list(dict.fromkeys(w for w in words if len(w) >= 2))


def match_keywords(title: str, keywords: list[str]) -> tuple[str, ...]:
    lowered = title.casefold()
    return tuple(k for k in keywords if k.casefold() in lowered)


def profile_store(hass: HomeAssistant) -> Store[dict[str, Any]]:
    """Profiles read from the election compass, shared by the whole integration."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.compass")


def _parse_api_response(content: bytes) -> LiveStatus:
    return parse_api_live(json.loads(content))


def entry_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Items already seen, so that they are not announced again."""
    return Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry_id}")


class RiihimakiCoordinator(DataUpdateCoordinator[RiihimakiData]):
    """Reads KTweb, the city's council page and the YouTube channel."""

    config_entry: RiihimakiConfigEntry

    def __init__(self, hass: HomeAssistant, entry: RiihimakiConfigEntry) -> None:
        options = entry.options
        minutes = int(options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_MINUTES))
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=minutes),
        )
        self.bodies: list[str] = [
            b for b in options.get(CONF_BODIES, DEFAULT_BODIES) if b in BODIES
        ] or list(DEFAULT_BODIES)
        self.keywords = parse_keywords(options.get(CONF_KEYWORDS))
        self.live_tracking = bool(options.get(CONF_LIVE, True))
        self.api_key: str = str(options.get(CONF_YOUTUBE_API_KEY) or "").strip()
        self.session = async_get_clientsession(hass)
        self.ktweb = KtwebClient(hass, self.session)
        self._store = entry_store(hass, entry.entry_id)
        self._seen: set[str] = set()
        # Feeds read at least once ("minutes:250"): only their new meetings are announced.
        self._known_feeds: set[str] = set()
        # Feeds not read in the current update, and whether KTweb stopped answering.
        self._failed_feeds: set[str] = set()
        self._ktweb_down = False
        self._live_video: str | None = None
        # Decisions of the newest council minutes by the address of the item.
        self.decisions: dict[str, dict[str, Any]] = {}
        self._decisions_tried: tuple[str, datetime] | None = None
        self._pages: dict[str, Meeting] = {}
        self._city_fetched: datetime | None = None
        self._interests_fetched: datetime | None = None
        self.election: dict[str, Any] | None = None
        self.profiles: dict[int, dict[str, Any]] = {}
        self.photos = PhotoStore(hass, self.session)
        self._profile_store = profile_store(hass)
        self._compass_tried: datetime | None = None
        self._compass_lock = asyncio.Lock()
        self._unsub_live: Callable[[], None] | None = None

    # ----- setup and teardown -------------------------------------------------

    async def _async_setup(self) -> None:
        try:
            self.election = await self.hass.async_add_executor_job(load_election)
        except (OSError, ValueError, KeyError) as err:
            _LOGGER.warning("Bundled election results could not be read: %s", err)
            self.election = None
        saved = await self._profile_store.async_load() or {}
        if saved.get("version") == PROFILE_VERSION:
            self.profiles = {int(number): p for number, p in saved["profiles"].items()}
        try:
            await self.photos.async_load()
        except OSError as err:
            _LOGGER.warning("Councillors' portraits cannot be saved: %s", err)
        stored = await self._store.async_load() or {}
        if "seen" in stored:
            self._seen = set(stored["seen"])
            # Saved before 0.6.3 without the feeds: those followed then are known.
            self._known_feeds = set(
                stored.get("feeds", [f"{k}:{b}" for k in (AGENDA, MINUTES) for b in self.bodies])
            )
        self._live_video = stored.get("live_video")
        self.decisions = dict(stored.get("decisions") or {})
        if self.live_tracking:
            self._unsub_live = async_track_time_interval(
                self.hass, self._async_live_tick, LIVE_INTERVAL
            )

    def stop_live_polling(self) -> None:
        if self._unsub_live:
            self._unsub_live()
            self._unsub_live = None

    async def async_shutdown(self) -> None:
        self.stop_live_polling()
        await super().async_shutdown()

    # ----- main update --------------------------------------------------------

    async def _async_update_data(self) -> RiihimakiData:
        previous = self.data
        data = RiihimakiData()
        await self._async_ktweb(previous, data)
        if len(self._failed_feeds) == 2 * len(self.bodies) and previous is None:
            raise UpdateFailed("Could not read kunta2.riihimaki.fi")

        # Separate services, read at the same time: one that hangs does not delay the others.
        _, data.recordings, live = await asyncio.gather(
            self._async_city_and_interests(previous, data),
            self._async_recordings(previous),
            self._async_live_status(),
        )
        if live is not None:
            data.live, data.live_checked = live, dt_util.utcnow()
        elif self.data is not None:
            data.live, data.live_checked = self.data.live, self.data.live_checked
        await self._async_announce(data)
        self._start_compass(data)
        self._start_decisions(data)
        return data

    async def _async_ktweb(self, previous: RiihimakiData | None, data: RiihimakiData) -> None:
        """Agendas and minutes of the followed bodies, one request at a time.

        When the server stops answering, the rest is left for the next update instead
        of waiting for a timeout for every feed and page.
        """
        self._failed_feeds = set()
        self._ktweb_down = False
        for body in self.bodies:
            for kind, target in ((AGENDA, data.agendas), (MINUTES, data.minutes)):
                try:
                    if self._ktweb_down:
                        raise KtwebError("server is not answering")
                    entries = await self.ktweb.async_feed(kind, body)
                except KtwebError as err:
                    self._ktweb_down = self._ktweb_down or err.unreachable
                    self._failed_feeds.add(f"{kind}:{body}")
                    _LOGGER.debug("KTweb %s feed of body %s failed: %s", kind, body, err)
                    if previous is not None:
                        old = previous.agendas if kind == AGENDA else previous.minutes
                        target[body] = old.get(body, [])
                    continue
                target[body] = await self._meetings(kind, body, entries)

    def _start_decisions(self, data: RiihimakiData) -> None:
        """Read in the background what the council decided at its newest meeting.

        Published minutes do not change, so each item is read only once and kept
        over restarts; what fails is tried again a few hours later.
        """
        meeting = data.latest_minutes(COUNCIL)
        if meeting is None or not meeting.items:
            return
        now = dt_util.utcnow()
        if (
            self._decisions_tried is not None
            and self._decisions_tried[0] == meeting.key
            and now - self._decisions_tried[1] < DECISIONS_RETRY_INTERVAL
        ):
            return
        self._decisions_tried = (meeting.key, now)
        urls = [i.url for i in meeting.items if not i.routine and "doctype=7" in i.url]
        self.decisions = {u: d for u, d in self.decisions.items() if u in urls}
        if missing := [u for u in urls if u not in self.decisions]:
            self.config_entry.async_create_background_task(
                self.hass, self._async_decisions(missing), f"{DOMAIN}_decisions"
            )

    async def _async_decisions(self, urls: list[str]) -> None:
        found: dict[str, dict[str, Any]] = {}
        for url in urls:  # one at a time, to be gentle to the city's server
            try:
                found[url] = await self.ktweb.async_decision(url)
            except KtwebError as err:
                _LOGGER.debug("Decision could not be read: %s", err)
                break
        if found:
            self.decisions = {**self.decisions, **found}
            await self._save()
            self.async_update_listeners()

    def _start_compass(self, data: RiihimakiData) -> None:
        """Read what is still missing from the election compass in the background.

        The election is over, so the profiles and each portrait are read only once;
        what fails is tried again a day later.
        """
        now = dt_util.utcnow()
        if (
            data.city is None
            or not self.election
            or (
                self._compass_tried is not None
                and now - self._compass_tried < COMPASS_RETRY_INTERVAL
            )
        ):
            return
        self._compass_tried = now
        if not self.profiles or self._missing_photos(data):
            self.config_entry.async_create_background_task(
                self.hass, self._async_compass(data), f"{DOMAIN}_compass"
            )

    async def _async_compass(self, data: RiihimakiData) -> None:
        async with self._compass_lock:
            if not self.profiles and not await self._async_read_profiles():
                return
            if await self.photos.async_fetch(self._missing_photos(data)):
                self.async_update_listeners()

    async def async_refresh_compass(self) -> bool:
        """Read everything again because the user asked; what fails keeps its old copy."""
        async with self._compass_lock:
            if not await self._async_read_profiles():
                return False
            if self.data is not None:
                await self.photos.async_fetch(self._missing_photos(self.data, saved_too=True))
                self.async_update_listeners()
            return True

    async def _async_read_profiles(self) -> bool:
        if not self.election:
            return False
        try:
            content = await async_fetch(self.session, CANDIDATES_URL)
            profiles = await self.hass.async_add_executor_job(
                parse_candidates, content, list(self.election["people"].values())
            )
        except (FetchError, ValueError, KeyError, TypeError, AttributeError) as err:
            _LOGGER.debug("Election compass could not be read: %s", err)
            return False
        if not profiles:
            _LOGGER.debug("Election compass has none of the councillors")
            return False
        self.profiles = profiles
        await self._profile_store.async_save(
            {
                "version": PROFILE_VERSION,
                "profiles": {str(number): p for number, p in profiles.items()},
            }
        )
        self.async_update_listeners()
        return True

    def _missing_photos(
        self, data: RiihimakiData, saved_too: bool = False
    ) -> list[tuple[int, str, str, str]]:
        """Councillors' portraits to download: number, first and last name, address."""
        missing = []
        for councillor in data.city.councillors if data.city else ():
            result = councillor_result(self.election, councillor.name, councillor.party)
            image = self.profiles.get(result["number"], {}).get("image") if result else None
            if image and (saved_too or result["number"] not in self.photos.files):
                last, _, first = councillor.name.rpartition(" ")
                missing.append((result["number"], first, last, image))
        return missing

    async def _meetings(self, kind: str, body: str, entries: list[FeedEntry]) -> list[Meeting]:
        meetings = [
            Meeting(
                kind=kind,
                bid=e.bid,
                body_id=body,
                body=BODIES.get(body, e.body),
                number=e.number,
                start=e.start,
                url=e.url,
            )
            for e in entries
        ]
        if not meetings:
            return meetings
        # The newest minutes, every agenda still in the feed (they are for upcoming
        # or very recent meetings) and anything new, which is announced with its items.
        newest = 1 if kind == MINUTES else 3
        known = f"{kind}:{body}" in self._known_feeds
        for index, meeting in enumerate(meetings):
            if index < newest or (known and meeting.key not in self._seen):
                await self._fill(meeting)
        return meetings

    async def _fill(self, meeting: Meeting) -> None:
        """Add the items of a meeting, reading its page only when needed."""
        now = dt_util.utcnow()
        cached = self._pages.get(meeting.key)
        fresh = cached is not None and (
            meeting.kind == MINUTES
            or (cached.fetched is not None and now - cached.fetched < AGENDA_REFRESH)
        )
        if not fresh and not self._ktweb_down:
            try:
                page = await self.ktweb.async_meeting(meeting.kind, meeting.bid)
            except KtwebError as err:
                self._ktweb_down = err.unreachable
                _LOGGER.debug("Item list %s could not be read: %s", meeting.key, err)
            else:
                cached = replace(
                    meeting,
                    document_url=page.document_url,
                    items=[self._annotate(i) for i in page.items],
                    fetched=now,
                )
                self._pages[meeting.key] = cached
        if cached is not None:
            meeting.document_url = cached.document_url
            meeting.items = cached.items
            meeting.fetched = cached.fetched

    def _annotate(self, item: Item) -> Item:
        found = match_keywords(item.title, self.keywords)
        return replace(item, keywords=found) if found else item

    async def _async_city_and_interests(
        self, previous: RiihimakiData | None, data: RiihimakiData
    ) -> None:
        """The city page first: it has the address of the register of interests."""
        data.city = await self._async_city(previous)
        data.interests, data.interests_list = await self._async_interests(previous, data)

    async def _async_city(self, previous: RiihimakiData | None):
        now = dt_util.utcnow()
        if (
            previous is not None
            and previous.city is not None
            and self._city_fetched is not None
            and now - self._city_fetched < CITY_PAGE_INTERVAL
        ):
            return previous.city
        try:
            content = await async_fetch(self.session, CITY_COUNCIL_PAGE)
            city = await self.hass.async_add_executor_job(parse_city_page, content)
        except FetchError as err:
            _LOGGER.debug("City council page could not be read: %s", err)
            return previous.city if previous else None
        self._city_fetched = now
        return city

    async def _async_interests(self, previous: RiihimakiData | None, data: RiihimakiData):
        """Declared interests from the city's register, once a day."""
        list_uuid = (data.city.register_list if data.city else None) or DEFAULT_LIST
        now = dt_util.utcnow()
        if (
            previous is not None
            and previous.interests_list == list_uuid
            and self._interests_fetched is not None
            and now - self._interests_fetched < INTERESTS_INTERVAL
        ):
            return previous.interests, previous.interests_list
        base = f"{API_BASE}/shared/list/{list_uuid}"
        headers = {"Tenant": TENANT, "Accept": "application/json"}
        try:
            entities = await async_fetch(self.session, f"{base}/entities", headers=headers)
            users = await async_fetch(self.session, f"{base}/users", headers=headers)
            interests = await self.hass.async_add_executor_job(
                parse_register, entities, users, self.ui_language
            )
        except (FetchError, ValueError, KeyError, TypeError) as err:
            _LOGGER.debug("Register of interests could not be read: %s", err)
            if previous is not None:
                return previous.interests, previous.interests_list
            return {}, None
        self._interests_fetched = now
        return interests, list_uuid

    @property
    def ui_language(self) -> str:
        """Language for drop-down texts of the register (it has Finnish and Swedish)."""
        return "sv" if str(self.hass.config.language).startswith("sv") else "fi"

    async def _async_recordings(self, previous: RiihimakiData | None):
        try:
            content = await async_fetch(self.session, YOUTUBE_FEED_URL)
            videos = await self.hass.async_add_executor_job(parse_recordings, content)
        except (FetchError, BroadcastError) as err:
            _LOGGER.debug("YouTube feed could not be read: %s", err)
            return previous.recordings if previous else []
        return [v for v in videos if is_council(v.title)][:RECORDINGS_KEPT]

    # ----- live broadcasts ----------------------------------------------------

    def council_starts(self, data: RiihimakiData | None = None) -> list[datetime]:
        """Known council meeting times: the city page, corrected by KTweb."""
        data = data or self.data
        if data is None:
            return []
        scheduled = [m.start for m in data.city.schedule] if data.city else []
        exact = [
            m.start
            for m in (*data.agendas.get(COUNCIL, []), *data.minutes.get(COUNCIL, []))
            if m.start
        ]
        return merge_starts(scheduled, exact)

    def in_live_window(self, now: datetime | None = None) -> bool:
        now = now or dt_util.utcnow()
        return any(
            start - LIVE_WINDOW_BEFORE <= now <= start + LIVE_WINDOW_AFTER
            for start in self.council_starts()
        )

    async def _async_live_tick(self, now: datetime) -> None:
        """Check the live page often, but only around council meetings."""
        if self.data is None or not self.in_live_window(now):
            return
        live = await self._async_live_status()
        if live is None:
            return
        # self.data may have been updated during the request. Not async_set_updated_data:
        # it would postpone the normal update every time, for the whole meeting.
        self.data = replace(self.data, live=live, live_checked=dt_util.utcnow())
        self.async_update_listeners()
        await self._async_announce_live(self.data)

    async def _async_live_status(self) -> LiveStatus | None:
        """Whether the channel is live now, None if not followed or not known."""
        if not self.live_tracking:
            return None
        try:
            if self.api_key:
                return await self._async_live_api()
            content = await async_fetch(self.session, YOUTUBE_LIVE_URL, browser=True)
            return await self.hass.async_add_executor_job(parse_live_page, content)
        except (FetchError, BroadcastError, ValueError) as err:
            _LOGGER.debug("Live status could not be checked: %s", err)
            return None

    async def _async_live_api(self) -> LiveStatus:
        content = await async_fetch(
            self.session,
            YOUTUBE_API_URL,
            params={
                "part": "snippet",
                "channelId": YOUTUBE_CHANNEL_ID,
                "eventType": "live",
                "type": "video",
                "key": self.api_key,
            },
        )
        return await self.hass.async_add_executor_job(_parse_api_response, content)

    def council_live(self, data: RiihimakiData | None = None) -> bool:
        """The channel is live with a council meeting (by title or by the meeting time)."""
        data = data or self.data
        if data is None or data.live is None or not data.live.live:
            return False
        title = data.live.video.title if data.live.video else ""
        return is_council(title) or self.in_live_window()

    # ----- events -------------------------------------------------------------

    async def _async_announce(self, data: RiihimakiData) -> None:
        """Fire events for agendas and minutes not seen before.

        The first time a feed is read its meetings are only remembered, not announced.
        """
        feeds = {
            f"{kind}:{body}": meetings
            for kind, lists in ((AGENDA, data.agendas), (MINUTES, data.minutes))
            for body, meetings in lists.items()
        }
        keys = {m.key for meetings in feeds.values() for m in meetings}
        for feed, meetings in feeds.items():
            if feed in self._failed_feeds:
                continue
            if feed not in self._known_feeds:
                self._known_feeds.add(feed)
                self._seen.update(m.key for m in meetings)
                continue
            for meeting in meetings:
                if meeting.key in self._seen or not meeting.items:
                    continue
                self._fire_meeting(meeting)
                self._seen.add(meeting.key)
        # Forget meetings that have dropped out of the feeds, and feeds no longer
        # followed, but not because a feed could not be read.
        if not self._failed_feeds:
            self._seen &= keys
            self._known_feeds &= feeds.keys()
        self._pages = {k: v for k, v in self._pages.items() if k in keys}
        await self._async_announce_live(data, save=False)
        await self._save()

    def _fire_meeting(self, meeting: Meeting) -> None:
        base = {
            "kind": meeting.kind,
            "body": meeting.body,
            "body_id": meeting.body_id,
            "number": meeting.number,
            "start": meeting.start.isoformat() if meeting.start else None,
            "url": meeting.url,
            "document_url": meeting.document_url,
        }
        event = EVENT_NEW_AGENDA if meeting.kind == AGENDA else EVENT_NEW_MINUTES
        self.hass.bus.async_fire(
            event,
            {
                **base,
                "item_count": len(meeting.items),
                "items": [i.title for i in meeting.items if not i.routine][:10],
            },
        )
        for item in meeting.keyword_items:
            for keyword in item.keywords:
                self.hass.bus.async_fire(
                    EVENT_KEYWORD_MATCH,
                    {
                        **base,
                        "keyword": keyword,
                        "item_number": item.number,
                        "item_title": item.title,
                        "item_url": item.url,
                    },
                )

    async def _async_announce_live(self, data: RiihimakiData, save: bool = True) -> None:
        live = data.live
        video = live.video.video_id if live and live.live and live.video else None
        if video and video != self._live_video:
            self.hass.bus.async_fire(
                EVENT_BROADCAST_STARTED,
                {
                    "title": live.video.title if live and live.video else "",
                    "url": live.video.url if live and live.video else "",
                    "video_id": video,
                    "council": self.council_live(data),
                },
            )
        if live is not None and video != self._live_video:
            self._live_video = video
            if save:
                await self._save()

    async def _save(self) -> None:
        await self._store.async_save(
            {
                "seen": sorted(self._seen),
                "feeds": sorted(self._known_feeds),
                "live_video": self._live_video,
                "decisions": self.decisions,
            }
        )
