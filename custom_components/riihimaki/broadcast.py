"""Live broadcasts and recordings of the city's YouTube channel, without an API key.

- The channel's Atom feed (``feeds/videos.xml``) lists the newest uploads,
  council recordings among them ("Valtuusto 7.12.2026").
- The channel's ``/live`` page points (``<link rel="canonical">``) to the
  current or next live video when there is one, and to the channel itself
  when there is none. The player data on the page tells whether it is live
  now (``"isLiveNow":true``) or only scheduled (``"isUpcoming":true``).
- With an optional YouTube Data API key, ``search?eventType=live`` is used
  instead of the page, which is exact but costs quota.
"""

from __future__ import annotations

from datetime import datetime
import html
import re
from typing import Any
import xml.etree.ElementTree as ET

from .model import LiveStatus, Video

ATOM = "{http://www.w3.org/2005/Atom}"
YT = "{http://www.youtube.com/xml/schemas/2015}"
MEDIA = "{http://search.yahoo.com/mrss/}"

COUNCIL_WORDS = ("valtuusto", "valtuuston")
CANONICAL_RE = re.compile(r"<link rel=\"canonical\" href=\"([^\"]+)\"")
VIDEO_ID_RE = re.compile(r"[?&]v=([A-Za-z0-9_-]{11})")
TITLE_RE = re.compile(r"<meta (?:property=\"og:title\"|name=\"title\") content=\"([^\"]*)\"")
LIVE_RE = re.compile(r"\"isLiveNow\":\s*true|\"isLive\":\s*true")
UPCOMING_RE = re.compile(r"\"isUpcoming\":\s*true|\"upcomingEventData\"")


class BroadcastError(Exception):
    """The YouTube page or feed could not be understood."""


def is_council(title: str) -> bool:
    lowered = title.casefold()
    return any(word in lowered for word in COUNCIL_WORDS)


def watch_url(video_id: str) -> str:
    return f"https://www.youtube.com/watch?v={video_id}"


def _time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def parse_recordings(content: bytes) -> list[Video]:
    """All videos in the channel feed, newest first."""
    try:
        root = ET.fromstring(content)
    except ET.ParseError as err:
        raise BroadcastError(f"Feed is not XML: {err}") from err
    videos: list[Video] = []
    for entry in root.iter(f"{ATOM}entry"):
        video_id = entry.findtext(f"{YT}videoId")
        if not video_id:
            continue
        thumb = entry.find(f"{MEDIA}group/{MEDIA}thumbnail")
        videos.append(
            Video(
                video_id=video_id,
                title=(entry.findtext(f"{ATOM}title") or "").strip(),
                url=watch_url(video_id),
                published=_time(entry.findtext(f"{ATOM}published")),
                thumbnail=thumb.get("url") if thumb is not None else None,
            )
        )
    return sorted(videos, key=lambda v: v.published or datetime.min, reverse=True)


def parse_live_page(content: bytes) -> LiveStatus:
    """Whether the channel's /live page shows a live or upcoming broadcast."""
    page = content.decode("utf-8", errors="replace")
    canonical = CANONICAL_RE.search(page)
    if canonical is None:
        raise BroadcastError("No canonical link on the live page")
    video_id = VIDEO_ID_RE.search(html.unescape(canonical[1]))
    if video_id is None:
        return LiveStatus(live=False)
    title = TITLE_RE.search(page)
    video = Video(
        video_id=video_id[1],
        title=html.unescape(title[1]) if title else "",
        url=watch_url(video_id[1]),
    )
    live = bool(LIVE_RE.search(page))
    return LiveStatus(live=live, upcoming=not live and bool(UPCOMING_RE.search(page)), video=video)


def parse_api_live(payload: dict[str, Any]) -> LiveStatus:
    """A YouTube Data API ``search?eventType=live`` answer."""
    for item in payload.get("items") or []:
        video_id = (item.get("id") or {}).get("videoId")
        if not video_id:
            continue
        snippet = item.get("snippet") or {}
        return LiveStatus(
            live=True,
            video=Video(
                video_id=video_id,
                title=html.unescape(snippet.get("title") or ""),
                url=watch_url(video_id),
                published=_time(snippet.get("publishedAt")),
            ),
        )
    return LiveStatus(live=False)
