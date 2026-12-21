"""Reader for KTweb (Triplan) publication sites, such as kunta2.riihimaki.fi.

KTweb is used by many Finnish municipalities, so nothing here is specific to
Riihimäki: give another site's ``ktwebscr/`` base URL and its body ids.

- ``pk_rssfeed.htm?toimielin=<id>`` and ``epj_rssfeed.htm?toimielin=<id>``:
  RSS feeds of a body's minutes and published agendas. One ``<item>`` per
  meeting, title ``Kaupunginvaltuusto: 8/2026 7.12.2026 18:00``, link to the
  item list. An agenda drops out of the feed once its minutes are out.
- ``pk_asil_tweb.htm?bid=<n>`` / ``epj_asil_tweb.htm?bid=<n>``: the item list
  of one meeting: a table with § number, title (HTML document, doctype=7),
  a PDF (doctype=3) and the number of attachments.

Pages are windows-1252 and the feeds ISO-8859-1. Parsing is done in an
executor thread, never in Home Assistant's event loop.
"""

from __future__ import annotations

from datetime import datetime
import html
import re
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

import aiohttp
from homeassistant.core import HomeAssistant

from .const import KTWEB_BASE, TIME_ZONE
from .fetch import FetchError, async_fetch
from .model import AGENDA, FeedEntry, Item, MeetingPage

TZ = ZoneInfo(TIME_ZONE)
PREFIX = {AGENDA: "epj", "minutes": "pk"}

TITLE_RE = re.compile(
    r"^(?P<body>.+?):\s*(?P<number>\d+/\d{4})?\s*"
    r"(?P<day>\d{1,2})\.(?P<month>\d{1,2})\.(?P<year>\d{4})"
    r"(?:\s+(?P<hour>\d{1,2})[:.](?P<minute>\d{2}))?"
)
BID_RE = re.compile(r"bid=(\d+)")
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
LINK_RE = re.compile(r"<a\s[^>]*href=\"([^\"]+)\"[^>]*>(.*?)</a>", re.S | re.I)
CAPTION_RE = re.compile(r"<caption[^>]*>(.*?)</caption>", re.S | re.I)
COUNT_RE = re.compile(r"(\d+)\s*kpl")
TAG_RE = re.compile(r"<[^>]+>")
SPACE_RE = re.compile(r"\s+")

# Items every meeting has; the card hides them unless asked.
ROUTINE = (
    "läsnäolijat",
    "kokouksen avaus",
    "kokouksen laillisuus",
    "laillisuuden ja päätösvaltaisuuden",
    "pöytäkirjantarkastajien vaali",
    "pöytäkirjan tarkastajien vaali",
    "pöytäkirjan tarkastus",
    "käsiteltävät asiat",
    "käsittelyjärjestys",
    "ilmoitusasiat",
    "viranhaltijapäätökset",
    "kokouksen päättäminen",
    "muutoksenhakuohje",
)


class KtwebError(FetchError):
    """KTweb could not be read."""


def text(fragment: str) -> str:
    """Plain text of an HTML fragment."""
    fragment = re.sub(r"<br\s*/?>", " ", fragment, flags=re.I)
    return SPACE_RE.sub(" ", html.unescape(TAG_RE.sub("", fragment))).strip()


def is_routine(title: str) -> bool:
    lowered = title.casefold()
    return any(r in lowered for r in ROUTINE)


def parse_title(title: str) -> tuple[str, str | None, datetime | None]:
    """Body, meeting number and start time of a feed or list title."""
    match = TITLE_RE.match(title.strip())
    if not match:
        return title.strip(), None, None
    start = datetime(
        int(match["year"]),
        int(match["month"]),
        int(match["day"]),
        int(match["hour"] or 0),
        int(match["minute"] or 0),
        tzinfo=TZ,
    )
    return match["body"].strip(), match["number"], start


def parse_feed(content: bytes, base: str = KTWEB_BASE) -> list[FeedEntry]:
    """Meetings in a KTweb RSS feed, newest first, without duplicates."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError as err:
        raise KtwebError(f"Feed is not XML: {err}") from err
    entries: dict[str, FeedEntry] = {}
    for item in root.iter("item"):
        link = (item.findtext("link") or "").strip()
        bid = BID_RE.search(link)
        if not bid or bid[1] in entries:
            continue
        body, number, start = parse_title(item.findtext("title") or "")
        category = (item.findtext("category") or "").strip()
        entries[bid[1]] = FeedEntry(
            bid=bid[1],
            body=category or body,
            number=number,
            start=start,
            url=urljoin(base, link),
        )
    return sorted(
        entries.values(),
        key=lambda e: e.start or datetime.min.replace(tzinfo=TZ),
        reverse=True,
    )


def parse_meeting_page(content: bytes, base: str = KTWEB_BASE) -> MeetingPage:
    """Items of a meeting from its pk_asil / epj_asil page."""
    page = content.decode("cp1252", errors="replace")
    caption = CAPTION_RE.search(page)
    document_url: str | None = None
    items: list[Item] = []
    for row in ROW_RE.findall(page):
        cells = CELL_RE.findall(row)
        if len(cells) == 1 and "Kooste" in cells[0] and document_url is None:
            link = LINK_RE.search(cells[0])
            if link:
                document_url = urljoin(base, html.unescape(link[1]))
            continue
        if len(cells) < 2:
            continue
        number = text(cells[0])
        links = LINK_RE.findall(cells[1])
        if not number or not links:
            continue
        href, label = links[0]
        pdf = next((h for h, t in links[1:] if "PDF" in t), None)
        count = COUNT_RE.search(text(cells[2])) if len(cells) > 2 else None
        items.append(
            Item(
                number=number,
                title=text(label),
                url=urljoin(base, html.unescape(href)),
                pdf_url=urljoin(base, html.unescape(pdf)) if pdf else None,
                attachments=int(count[1]) if count else 0,
                routine=is_routine(text(label)),
            )
        )
    if caption is None and not items:
        raise KtwebError("No meeting table on the page")
    return MeetingPage(
        caption=text(caption[1]) if caption else "",
        document_url=document_url,
        items=tuple(items),
    )


class KtwebClient:
    """Fetch feeds and item lists from one KTweb site."""

    def __init__(
        self, hass: HomeAssistant, session: aiohttp.ClientSession, base: str = KTWEB_BASE
    ) -> None:
        self.hass = hass
        self.session = session
        self.base = base

    def feed_url(self, kind: str, body_id: str) -> str:
        return f"{self.base}{PREFIX[kind]}_rssfeed.htm?toimielin={body_id}"

    def meeting_url(self, kind: str, bid: str) -> str:
        return f"{self.base}{PREFIX[kind]}_asil_tweb.htm?bid={bid}"

    async def _get(self, url: str) -> bytes:
        try:
            return await async_fetch(self.session, url)
        except FetchError as err:
            raise KtwebError(str(err)) from err

    async def async_feed(self, kind: str, body_id: str) -> list[FeedEntry]:
        content = await self._get(self.feed_url(kind, body_id))
        return await self.hass.async_add_executor_job(parse_feed, content, self.base)

    async def async_meeting(self, kind: str, bid: str) -> MeetingPage:
        content = await self._get(self.meeting_url(kind, bid))
        return await self.hass.async_add_executor_job(parse_meeting_page, content, self.base)
