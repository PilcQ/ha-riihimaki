"""Calendar of council (and other followed bodies') meetings."""

from __future__ import annotations

from datetime import datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import BODIES, COUNCIL
from .coordinator import RiihimakiConfigEntry, RiihimakiCoordinator
from .entity import RiihimakiEntity
from .model import AGENDA
from .schedule import TZ

PARALLEL_UPDATES = 0

COUNCIL_LENGTH = timedelta(hours=3)
MEETING_LENGTH = timedelta(hours=2)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RiihimakiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([MeetingCalendar(entry.runtime_data)])


def meeting_events(coordinator: RiihimakiCoordinator) -> list[CalendarEvent]:
    """Meetings from KTweb, plus council dates announced on the city website."""
    data = coordinator.data
    if data is None:
        return []
    events: dict[tuple[str, object], CalendarEvent] = {}
    for lists in (data.minutes, data.agendas):  # an agenda overrides the minutes link
        for body, meetings in lists.items():
            for m in meetings:
                if m.start is None:
                    continue
                kind = "Esityslista" if m.kind == AGENDA else "Pöytäkirja"
                length = COUNCIL_LENGTH if body == COUNCIL else MEETING_LENGTH
                key = (body, m.start.astimezone(TZ).date())
                events[key] = CalendarEvent(
                    start=m.start,
                    end=m.start + length,
                    summary=f"{m.body} {m.number or ''}".strip(),
                    description=f"{kind}: {m.url}",
                    uid=f"riihimaki-{m.bid}",
                )
    if data.city:
        for planned in data.city.schedule:
            key = (COUNCIL, planned.start.date())
            if key in events:
                continue
            summary = BODIES[COUNCIL] + (" (varaus)" if planned.tentative else "")
            events[key] = CalendarEvent(
                start=planned.start,
                end=planned.start + COUNCIL_LENGTH,
                summary=summary,
                description=planned.note,
                uid=f"riihimaki-council-{planned.start.date().isoformat()}",
            )
    return sorted(events.values(), key=lambda e: e.start)


class MeetingCalendar(RiihimakiEntity, CalendarEntity):
    """Meetings of the council and of the other followed bodies."""

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "meetings", "calendar")

    @property
    def event(self) -> CalendarEvent | None:
        now = dt_util.utcnow()
        return next((e for e in meeting_events(self.coordinator) if e.end > now), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        return [
            e for e in meeting_events(self.coordinator) if e.end > start_date and e.start < end_date
        ]
