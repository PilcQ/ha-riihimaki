"""Base entity of the Riihimäki integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTRIBUTION, CITY_COUNCIL_PAGE, DOMAIN, NAME
from .coordinator import RiihimakiCoordinator


class RiihimakiEntity(CoordinatorEntity[RiihimakiCoordinator]):
    """An entity of the city's decision-making, on one service device."""

    _attr_has_entity_name = True
    _attr_attribution = ATTRIBUTION

    def __init__(self, coordinator: RiihimakiCoordinator, key: str, domain: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.config_entry.entry_id}_{key}"
        # English object ids (sensor.riihimaki_next_meeting) whatever the UI language.
        self.entity_id = f"{domain}.{DOMAIN}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.config_entry.entry_id)},
            name=NAME,
            manufacturer="Riihimäen kaupunki",
            model="Kaupunginvaltuusto",
            entry_type=DeviceEntryType.SERVICE,
            configuration_url=CITY_COUNCIL_PAGE,
        )
