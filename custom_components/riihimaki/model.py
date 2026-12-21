"""Data structures of the Riihimäki integration."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

AGENDA = "agenda"
MINUTES = "minutes"


@dataclass(frozen=True)
class FeedEntry:
    """One meeting in a KTweb RSS feed."""

    bid: str
    body: str
    number: str | None
    start: datetime | None
    url: str


@dataclass(frozen=True)
class Item:
    """One item (pykälä) of an agenda or minutes."""

    number: str | None
    title: str
    url: str
    pdf_url: str | None = None
    attachments: int = 0
    routine: bool = False
    keywords: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        data: dict[str, Any] = {"number": self.number, "title": self.title, "url": self.url}
        if self.pdf_url:
            data["pdf_url"] = self.pdf_url
        if self.attachments:
            data["attachments"] = self.attachments
        if self.routine:
            data["routine"] = True
        if self.keywords:
            data["keywords"] = list(self.keywords)
        return data


@dataclass(frozen=True)
class MeetingPage:
    """What a KTweb item list page (pk_asil / epj_asil) tells about a meeting."""

    caption: str
    document_url: str | None
    items: tuple[Item, ...]


@dataclass
class Meeting:
    """An agenda or minutes of one meeting of one body."""

    kind: str
    bid: str
    body_id: str
    body: str
    number: str | None
    start: datetime | None
    url: str
    document_url: str | None = None
    items: list[Item] = field(default_factory=list)
    fetched: datetime | None = None

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.bid}"

    @property
    def keyword_items(self) -> list[Item]:
        return [i for i in self.items if i.keywords]

    def as_dict(self, limit: int | None = None) -> dict[str, Any]:
        items = self.items if limit is None else self.items[:limit]
        return {
            "kind": self.kind,
            "body": self.body,
            "number": self.number,
            "start": self.start.isoformat() if self.start else None,
            "url": self.url,
            "document_url": self.document_url,
            "item_count": len(self.items),
            "items": [i.as_dict() for i in items],
        }


@dataclass(frozen=True)
class ScheduledMeeting:
    """A council meeting date announced on the city website."""

    start: datetime
    note: str | None = None
    tentative: bool = False


@dataclass(frozen=True)
class Councillor:
    name: str
    party: str
    role: str | None = None
    email: str | None = None


@dataclass(frozen=True)
class CityPage:
    """Meeting dates and councillors from the city's council page."""

    schedule: tuple[ScheduledMeeting, ...]
    councillors: tuple[Councillor, ...]
    term: str | None = None
    register_list: str | None = None


@dataclass(frozen=True)
class Video:
    video_id: str
    title: str
    url: str
    published: datetime | None = None
    thumbnail: str | None = None

    @property
    def embed_url(self) -> str:
        return f"https://www.youtube-nocookie.com/embed/{self.video_id}"

    def as_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "url": self.url,
            "published": self.published.isoformat() if self.published else None,
            "thumbnail": self.thumbnail,
        }


@dataclass(frozen=True)
class LiveStatus:
    """What the channel's /live page shows."""

    live: bool
    upcoming: bool = False
    video: Video | None = None


@dataclass
class RiihimakiData:
    """Everything the coordinator knows."""

    agendas: dict[str, list[Meeting]] = field(default_factory=dict)
    minutes: dict[str, list[Meeting]] = field(default_factory=dict)
    city: CityPage | None = None
    recordings: list[Video] = field(default_factory=list)
    live: LiveStatus | None = None
    live_checked: datetime | None = None
    # Declared interests by name key (interests.name_key), from sidonnaisuudet.fi.
    interests: dict[str, Any] = field(default_factory=dict)
    interests_list: str | None = None

    def latest_agenda(self, body_id: str) -> Meeting | None:
        meetings = self.agendas.get(body_id) or []
        return meetings[0] if meetings else None

    def latest_minutes(self, body_id: str) -> Meeting | None:
        meetings = self.minutes.get(body_id) or []
        return meetings[0] if meetings else None


def day_of(value: datetime | None) -> date | None:
    return value.date() if value else None
