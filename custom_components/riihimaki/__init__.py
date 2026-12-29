"""The Riihimäki integration: city council agendas, decisions, meetings and broadcasts."""

from __future__ import annotations

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import BOARD
from .coordinator import (
    RiihimakiConfigEntry,
    RiihimakiCoordinator,
    entry_store,
    profile_store,
)
from .frontend import async_register_card
from .photos import photo_dir, remove_photos

PLATFORMS: list[Platform] = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.CALENDAR,
    Platform.SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: RiihimakiConfigEntry) -> bool:
    """Set up Riihimäki from a config entry."""
    await async_register_card(hass)
    coordinator = RiihimakiCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    entry.async_on_unload(coordinator.stop_live_polling)
    _remove_unfollowed_bodies(hass, entry, coordinator.bodies, bool(coordinator.keywords))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload))
    return True


def _remove_unfollowed_bodies(
    hass: HomeAssistant, entry: RiihimakiConfigEntry, bodies: list[str], keywords: bool
) -> None:
    """Drop sensors of bodies no longer followed (and of keywords once none are set)."""
    registry = er.async_get(hass)
    prefix = f"{entry.entry_id}_"
    keep = {f"{prefix}body_{b}_latest" for b in bodies}
    for entity in er.async_entries_for_config_entry(registry, entry.entry_id):
        uid = entity.unique_id
        stale_body = uid.startswith(f"{prefix}body_") and uid not in keep
        stale_board = uid == f"{prefix}board_latest" and BOARD not in bodies
        stale_keywords = uid == f"{prefix}keyword_matches" and not keywords
        if stale_body or stale_board or stale_keywords:
            registry.async_remove(entity.entity_id)


async def _async_reload(hass: HomeAssistant, entry: RiihimakiConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: RiihimakiConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: RiihimakiConfigEntry) -> None:
    """Delete everything the integration saved."""
    await entry_store(hass, entry.entry_id).async_remove()
    await profile_store(hass).async_remove()
    await hass.async_add_executor_job(remove_photos, photo_dir(hass))
