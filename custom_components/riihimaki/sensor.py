"""Sensors of the Riihimäki integration."""

from __future__ import annotations

from datetime import date, datetime
import re
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import BOARD, BODIES, COUNCIL, MEETINGS_KEPT, UPCOMING_KEPT
from .coordinator import RiihimakiConfigEntry, RiihimakiCoordinator
from .election import councillor_result
from .entity import RiihimakiEntity
from .interests import PersonInterests, councillor_key, list_url, person_url
from .model import AGENDA, Councillor, Meeting, RiihimakiData
from .schedule import (
    STATES,
    TZ,
    break_state,
    council_state,
    next_meeting,
    season,
    seats,
    session_period,
)

# Read-only entities backed by one coordinator.
PARALLEL_UPDATES = 0

# Items shown in attributes; the card shows a few and links to the rest.
ITEMS_IN_ATTRIBUTES = 40


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RiihimakiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [
        CouncilStatusSensor(coordinator),
        NextMeetingSensor(coordinator),
        LatestDecisionsSensor(coordinator),
        CouncilSeatsSensor(coordinator),
    ]
    entities += [
        BodyLatestSensor(coordinator, body) for body in coordinator.bodies if body != COUNCIL
    ]
    if coordinator.keywords:
        entities.append(KeywordMatchesSensor(coordinator))
    async_add_entities(entities)


def _day(value: datetime | None) -> date | None:
    return value.astimezone(TZ).date() if value else None


def _slug(text: str) -> str:
    text = text.casefold().replace("ä", "a").replace("ö", "o").replace("å", "a")
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _agenda_for(data: RiihimakiData, start: datetime | None) -> Meeting | None:
    """The council agenda of the meeting on the same day, if published."""
    day = _day(start)
    return next((m for m in data.agendas.get(COUNCIL, []) if _day(m.start) == day), None)


def upcoming_meetings(coordinator: RiihimakiCoordinator, now: datetime) -> list[dict[str, Any]]:
    """Meetings from today on: the council's dates and other followed bodies' agendas."""
    data = coordinator.data
    if data is None:
        return []
    today = now.astimezone(TZ).date()
    planned = {_day(m.start): m for m in data.city.schedule} if data.city else {}
    found: list[tuple[datetime, dict[str, Any]]] = []
    for start in coordinator.council_starts():
        if start.astimezone(TZ).date() < today:
            continue
        meeting: dict[str, Any] = {"body": BODIES[COUNCIL], "start": start.isoformat()}
        agenda = _agenda_for(data, start)
        if agenda:
            meeting["number"] = agenda.number
            meeting["url"] = agenda.url
        elif date_on_page := planned.get(_day(start)):
            meeting["tentative"] = date_on_page.tentative
            meeting["note"] = date_on_page.note
        found.append((start, meeting))
    for body, agendas in data.agendas.items():
        if body == COUNCIL:
            continue
        for m in agendas:
            if m.start and m.start.astimezone(TZ).date() >= today:
                found.append(
                    (
                        m.start,
                        {
                            "body": m.body,
                            "start": m.start.isoformat(),
                            "number": m.number,
                            "url": m.url,
                        },
                    )
                )
    found.sort(key=lambda pair: pair[0])
    return [meeting for _, meeting in found[:UPCOMING_KEPT]]


class CouncilStatusSensor(RiihimakiEntity, SensorEntity):
    """Session, meeting today, live or a break."""

    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = STATES

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "council_status", "sensor")

    @property
    def native_value(self) -> str:
        c = self.coordinator
        return council_state(c.council_starts(), dt_util.utcnow(), c.council_live())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        c = self.coordinator
        now = dt_util.utcnow()
        starts = c.council_starts()
        upcoming = next_meeting(starts, now)
        today = now.astimezone(TZ).date()
        live = c.data.live if c.data else None
        return {
            "season": season(today),
            "session_period": session_period(today),
            "next_meeting": upcoming.isoformat() if upcoming else None,
            "days_until_next": (_day(upcoming) - today).days if upcoming else None,
            "break": break_state(starts, now),
            "live": c.council_live(),
            "live_url": live.video.url if live and live.live and live.video else None,
        }


class NextMeetingSensor(RiihimakiEntity, SensorEntity):
    """Start of the next council meeting, with its agenda once published."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP
    # Long lists for the card; the recorder has no use for them.
    _unrecorded_attributes = frozenset({"agenda_items", "upcoming"})

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "next_meeting", "sensor")

    @property
    def native_value(self) -> datetime | None:
        return next_meeting(self.coordinator.council_starts(), dt_util.utcnow())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        start = self.native_value
        attrs: dict[str, Any] = {"body": BODIES[COUNCIL], "title": BODIES[COUNCIL]}
        if data is None or start is None:
            return attrs
        if data.city:
            planned = next((m for m in data.city.schedule if _day(m.start) == _day(start)), None)
            if planned:
                attrs["note"] = planned.note
                attrs["tentative"] = planned.tentative
        agenda = _agenda_for(data, start)
        if agenda:
            attrs["title"] = f"{agenda.body} {agenda.number or ''}".strip()
            attrs["agenda_url"] = agenda.url
            attrs["document_url"] = agenda.document_url
            attrs["item_count"] = len(agenda.items)
            attrs["agenda_items"] = [i.as_dict() for i in agenda.items[:ITEMS_IN_ATTRIBUTES]]
        else:
            attrs["agenda_url"] = None
            attrs["item_count"] = 0
            attrs["agenda_items"] = []
        attrs["upcoming"] = upcoming_meetings(self.coordinator, dt_util.utcnow())
        return attrs


class LatestDecisionsSensor(RiihimakiEntity, SensorEntity):
    """Date of the newest council minutes, with its items and what was decided."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "latest_decisions", "sensor")

    def _meeting(self) -> Meeting | None:
        data = self.coordinator.data
        return data.latest_minutes(COUNCIL) if data else None

    @property
    def native_value(self) -> date | None:
        meeting = self._meeting()
        return _day(meeting.start) if meeting else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meeting = self._meeting()
        data = self.coordinator.data
        if meeting is None or data is None:
            return {}
        return {
            "meeting_date": meeting.start.isoformat() if meeting.start else None,
            "number": meeting.number,
            "minutes_url": meeting.url,
            "document_url": meeting.document_url,
            "item_count": len(meeting.items),
            "items": [
                {**i.as_dict(), **self.coordinator.decisions.get(i.url, {})}
                for i in meeting.items[:ITEMS_IN_ATTRIBUTES]
            ],
            "earlier": [
                {
                    "number": m.number,
                    "start": m.start.isoformat() if m.start else None,
                    "url": m.url,
                }
                for m in data.minutes.get(COUNCIL, [])[1:MEETINGS_KEPT]
            ],
        }


class BodyLatestSensor(RiihimakiEntity, SensorEntity):
    """Newest agenda or minutes of the city board or another body."""

    _attr_device_class = SensorDeviceClass.DATE
    _unrecorded_attributes = frozenset({"items"})

    def __init__(self, coordinator: RiihimakiCoordinator, body: str) -> None:
        self.body = body
        if body == BOARD:
            super().__init__(coordinator, "board_latest", "sensor")
        else:
            super().__init__(coordinator, "body_latest", "sensor")
            self._attr_unique_id = f"{coordinator.config_entry.entry_id}_body_{body}_latest"
            self.entity_id = f"sensor.riihimaki_{_slug(BODIES[body])}_latest"
            self._attr_translation_placeholders = {"body": BODIES[body]}

    def _meeting(self) -> Meeting | None:
        data = self.coordinator.data
        if data is None:
            return None
        candidates = [
            m for m in (data.latest_agenda(self.body), data.latest_minutes(self.body)) if m
        ]
        # The newest meeting; for the same meeting the agenda (not yet minutes) wins.
        return max(
            candidates,
            key=lambda m: (m.start or datetime.min.replace(tzinfo=TZ), m.kind == AGENDA),
            default=None,
        )

    @property
    def native_value(self) -> date | None:
        meeting = self._meeting()
        return _day(meeting.start) if meeting else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        meeting = self._meeting()
        attrs: dict[str, Any] = {"body": BODIES[self.body], "body_id": self.body}
        if meeting is None:
            return attrs
        return {
            **attrs,
            "type": meeting.kind,
            "date": meeting.start.isoformat() if meeting.start else None,
            "number": meeting.number,
            "url": meeting.url,
            "document_url": meeting.document_url,
            "item_count": len(meeting.items),
            "items": [i.as_dict() for i in meeting.items[:ITEMS_IN_ATTRIBUTES]],
        }


class CouncilSeatsSensor(RiihimakiEntity, SensorEntity):
    """Number of councillors, with seats per council group."""

    # The list of councillors with e-mail and interests is long and changes rarely.
    _unrecorded_attributes = frozenset({"councillors"})

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "council_seats", "sensor")

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        if data is None or data.city is None or not data.city.councillors:
            return None
        return len(data.city.councillors)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        if data is None or data.city is None:
            return {}
        return {
            "term": data.city.term,
            "seats": seats(data.city.councillors),
            "councillors": [_councillor(c, data, self.coordinator) for c in data.city.councillors],
            "interests_url": list_url(data.interests_list) if data.interests_list else None,
        }


def _councillor(
    c: Councillor, data: RiihimakiData, coordinator: RiihimakiCoordinator
) -> dict[str, Any]:
    person: PersonInterests | None = data.interests.get(councillor_key(c.name))
    result: dict[str, Any] = {"name": c.name, "party": c.party}
    if c.role:
        result["role"] = c.role
    if c.email:
        result["email"] = c.email
    if person is not None and data.interests_list:
        result["interests"] = [
            {"category": g.category, "items": list(g.items)} for g in person.groups
        ]
        result["interests_url"] = person_url(data.interests_list, person.uuid)
    if (result_2025 := councillor_result(coordinator.election, c.name, c.party)) is not None:
        result["profession"] = result_2025["profession"]
        result["election"] = result_2025
        number = result_2025["number"]
        profile = coordinator.profiles.get(number, {})
        if profile.get("birth_year"):
            result["election"] = {**result_2025, "birth_year": profile["birth_year"]}
        if photo := coordinator.photos.url(number):
            result["photo"] = photo
        if profile.get("socials"):
            result["socials"] = profile["socials"]
        if profile.get("promises"):
            result["promises"] = profile["promises"]
            result["promises_url"] = profile["url"]
    return result


class KeywordMatchesSensor(RiihimakiEntity, SensorEntity):
    """Items on current agendas and the newest minutes that mention a keyword."""

    _unrecorded_attributes = frozenset({"matches"})

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "keyword_matches", "sensor")

    def _matches(self) -> list[dict[str, Any]]:
        data = self.coordinator.data
        if data is None:
            return []
        found = []
        for lists in (data.agendas, data.minutes):
            for meetings in lists.values():
                for meeting in meetings:
                    for item in meeting.keyword_items:
                        found.append(
                            {
                                **item.as_dict(),
                                "kind": meeting.kind,
                                "body": meeting.body,
                                "start": meeting.start.isoformat() if meeting.start else None,
                            }
                        )
        return found

    @property
    def native_value(self) -> int:
        return len(self._matches())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"keywords": self.coordinator.keywords, "matches": self._matches()}
