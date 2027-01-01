"""Councillors' portraits from Yle's election compass, saved on this Home Assistant.

Each picture is downloaded once and served from here, so the dashboard never
calls Yle. No portraits are shipped with the integration.
"""

from __future__ import annotations

from collections.abc import Iterable
import logging
from pathlib import Path
import re
import shutil

import aiohttp
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .fetch import FetchError, async_fetch

_LOGGER = logging.getLogger(__name__)

IMAGE_BASE = "https://vaalikone.yle.fi/"
PHOTO_URL = f"/{DOMAIN}/photos"
DATA_PHOTOS_SERVED = f"{DOMAIN}_photos_served"
MAX_PHOTO_BYTES = 2_000_000
FILE_RE = re.compile(r"^(\d+)-[a-z0-9-]*\.(?:jpg|png|webp)$")


def photo_extension(content: bytes) -> str | None:
    """File type from the first bytes, None if the content is not a picture."""
    if content.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


def photo_name(number: int, first: str, last: str, extension: str) -> str:
    """107, 'Taru', 'Ahoniemi' -> '107-taru-ahoniemi.jpg'."""
    text = f"{first} {last}".casefold().translate(str.maketrans("äöå", "aoa"))
    return f"{number}-{re.sub(r'[^a-z0-9]+', '-', text).strip('-')}.{extension}"


def photo_dir(hass: HomeAssistant) -> Path:
    """In .storage, so that the pictures are included in backups."""
    return Path(hass.config.path(".storage", f"{DOMAIN}_photos"))


def _scan(directory: Path) -> dict[int, str]:
    directory.mkdir(parents=True, exist_ok=True)
    return {int(m[1]): f.name for f in directory.iterdir() if (m := FILE_RE.match(f.name))}


def _write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(content)
    temporary.replace(path)


class PhotoStore:
    """Councillors' portraits saved on this Home Assistant."""

    def __init__(self, hass: HomeAssistant, session: aiohttp.ClientSession) -> None:
        self.hass = hass
        self.session = session
        self.directory = photo_dir(hass)
        self.files: dict[int, str] = {}

    async def async_load(self) -> None:
        """Find the saved pictures and serve their directory, once per Home Assistant run."""
        self.files = await self.hass.async_add_executor_job(_scan, self.directory)
        if self.hass.http is None or self.hass.data.get(DATA_PHOTOS_SERVED):
            return
        self.hass.data[DATA_PHOTOS_SERVED] = True
        await self.hass.http.async_register_static_paths(
            [StaticPathConfig(PHOTO_URL, str(self.directory), False)]
        )

    def url(self, number: int) -> str | None:
        name = self.files.get(number)
        return f"{PHOTO_URL}/{name}" if name else None

    async def async_fetch(self, people: Iterable[tuple[int, str, str, str]]) -> int:
        """Download pictures one at a time: (number, first, last, image).

        Stops if the server does not answer; the rest are tried again a day later.
        """
        added = 0
        for number, first, last, image in people:
            try:
                content = await async_fetch(self.session, f"{IMAGE_BASE}{image}")
                extension = photo_extension(content)
                if extension is None or len(content) > MAX_PHOTO_BYTES:
                    _LOGGER.debug("Portrait of candidate %s is not a usable picture", number)
                    continue
                name = photo_name(number, first, last, extension)
                await self.hass.async_add_executor_job(_write, self.directory / name, content)
            except (FetchError, OSError) as err:
                _LOGGER.debug("Portrait of candidate %s could not be saved: %s", number, err)
                if isinstance(err, FetchError) and err.unreachable:
                    break
                continue
            self.files[number] = name
            added += 1
        return added


def remove_photos(directory: Path) -> None:
    shutil.rmtree(directory, ignore_errors=True)
