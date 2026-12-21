"""Binary sensor of the Riihimäki integration: the live broadcast."""

from __future__ import annotations

from typing import Any

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import YOUTUBE_CHANNEL_URL
from .coordinator import RiihimakiConfigEntry, RiihimakiCoordinator
from .entity import RiihimakiEntity

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: RiihimakiConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities([LiveBroadcastSensor(coordinator)])


class LiveBroadcastSensor(RiihimakiEntity, BinarySensorEntity):
    """On while the city's YouTube channel is live."""

    def __init__(self, coordinator: RiihimakiCoordinator) -> None:
        super().__init__(coordinator, "live_broadcast", "binary_sensor")

    @property
    def is_on(self) -> bool | None:
        data = self.coordinator.data
        if not self.coordinator.live_tracking or data is None or data.live is None:
            return None
        return data.live.live

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        attrs: dict[str, Any] = {"channel_url": YOUTUBE_CHANNEL_URL}
        if data is None:
            return attrs
        live = data.live
        video = live.video if live and (live.live or live.upcoming) else None
        attrs.update(
            {
                "council_meeting": self.coordinator.council_live(),
                "upcoming": bool(live and live.upcoming),
                "video_title": video.title if video else None,
                "video_url": video.url if video else None,
                "embed_url": video.embed_url if video else None,
                "checked": data.live_checked.isoformat() if data.live_checked else None,
            }
        )
        if data.recordings:
            latest = data.recordings[0]
            attrs.update(
                {
                    "latest_recording_title": latest.title,
                    "latest_recording_url": latest.url,
                    "published_at": latest.published.isoformat() if latest.published else None,
                    "recordings": [v.as_dict() for v in data.recordings],
                }
            )
        return attrs
