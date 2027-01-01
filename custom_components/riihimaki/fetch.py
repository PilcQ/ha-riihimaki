"""Shared HTTP helper: one polite GET with a clear User-Agent and a timeout."""

from __future__ import annotations

import asyncio
import logging

import aiohttp

from .const import REQUEST_TIMEOUT

_LOGGER = logging.getLogger(__name__)

USER_AGENT = "HomeAssistant-Riihimaki (+https://github.com/PilcQ/ha-riihimaki)"
# YouTube serves a consent page instead of the channel to unknown clients.
BROWSER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/130.0 Safari/537.36"
)


class FetchError(Exception):
    """A request failed or the server answered with an error.

    ``unreachable`` when the server did not answer at all: asking it for more would
    only wait for the same timeout again.
    """

    def __init__(self, message: str, *, unreachable: bool = False) -> None:
        super().__init__(message)
        self.unreachable = unreachable


async def async_fetch(
    session: aiohttp.ClientSession,
    url: str,
    *,
    browser: bool = False,
    params: dict[str, str] | None = None,
    headers: dict[str, str] | None = None,
) -> bytes:
    """GET a URL and return its body."""
    extra = headers or {}
    headers = {
        **extra,
        "User-Agent": BROWSER_AGENT if browser else USER_AGENT,
        "Accept-Language": "fi,en;q=0.8",
    }
    if browser:
        # Skips the cookie consent interstitial that YouTube shows in the EU.
        headers["Cookie"] = "CONSENT=YES+cb; SOCS=CAI"
    try:
        async with asyncio.timeout(REQUEST_TIMEOUT):
            async with session.get(url, headers=headers, params=params) as response:
                if response.status >= 400:
                    raise FetchError(f"HTTP {response.status} from {response.url.host}")
                return await response.read()
    except (aiohttp.ClientError, TimeoutError) as err:
        raise FetchError(
            f"{type(err).__name__} from {url.split('/')[2]}",
            unreachable=isinstance(err, (aiohttp.ClientConnectionError, TimeoutError)),
        ) from err
