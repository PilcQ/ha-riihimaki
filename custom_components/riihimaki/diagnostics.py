"""Diagnostics of the Riihimäki integration."""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from .const import CONF_KEYWORDS, CONF_YOUTUBE_API_KEY
from .coordinator import RiihimakiConfigEntry
from .election import councillor_result

# Keywords often name the user's own neighbourhood or school.
TO_REDACT = {CONF_KEYWORDS, CONF_YOUTUBE_API_KEY}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: RiihimakiConfigEntry
) -> dict[str, Any]:
    """Diagnostics with public council data only."""
    coordinator = entry.runtime_data
    data = coordinator.data
    summary: dict[str, Any] = {}
    if data is not None:
        summary = {
            "agendas": {b: [m.key for m in ms] for b, ms in data.agendas.items()},
            "minutes": {b: len(ms) for b, ms in data.minutes.items()},
            "items_read": sum(
                1
                for lists in (data.agendas, data.minutes)
                for ms in lists.values()
                for m in ms
                if m.items
            ),
            "decisions": len(coordinator.decisions),
            "schedule": [m.start.isoformat() for m in data.city.schedule] if data.city else None,
            "councillors": len(data.city.councillors) if data.city else None,
            "interests": len(data.interests),
            "interests_list": data.interests_list,
            "election_matches": sum(
                1
                for c in (data.city.councillors if data.city else ())
                if councillor_result(coordinator.election, c.name, c.party)
            ),
            "profiles": len(coordinator.profiles),
            "photos": len(coordinator.photos.files),
            "recordings": len(data.recordings),
            "live": data.live.live if data.live else None,
            "live_checked": data.live_checked.isoformat() if data.live_checked else None,
        }
    return {
        "entry": {
            "title": entry.title,
            "options": async_redact_data(dict(entry.options), TO_REDACT),
        },
        "coordinator": {
            "last_update_success": coordinator.last_update_success,
            "last_exception": type(coordinator.last_exception).__name__
            if coordinator.last_exception
            else None,
            "update_interval": str(coordinator.update_interval),
            "bodies": coordinator.bodies,
            "keyword_count": len(coordinator.keywords),
            "live_tracking": coordinator.live_tracking,
            "api_key_set": bool(coordinator.api_key),
            "in_live_window": coordinator.in_live_window(),
        },
        "data": summary,
    }
