"""Button of the Riihimäki integration: read the election compass again."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN
from .coordinator import RiihimakiConfigEntry, RiihimakiCoordinator
from .entity import RiihimakiEntity

PARALLEL_UPDATES = 1


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RiihimakiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    async_add_entities([RefreshCompassButton(entry.runtime_data)])


class RefreshCompassButton(RiihimakiEntity, ButtonEntity):
    """Councillors' details and portraits are read only once, unless this is pressed."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "refresh_compass", "button")

    @property
    def available(self) -> bool:
        return True

    async def async_press(self) -> None:
        if not await self.coordinator.async_refresh_compass():
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="compass_unavailable"
            )
