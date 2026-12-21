"""Fetch the real sources once and check that the parsers still understand them.

Run by hand or weekly in CI: python scripts/live_check.py
Polite: six requests in total, with the integration's User-Agent.
"""

from __future__ import annotations

from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from custom_components.riihimaki.broadcast import parse_live_page, parse_recordings  # noqa: E402
from custom_components.riihimaki.const import (  # noqa: E402
    CITY_COUNCIL_PAGE,
    COUNCIL,
    KTWEB_BASE,
    YOUTUBE_FEED_URL,
    YOUTUBE_LIVE_URL,
)
from custom_components.riihimaki.fetch import BROWSER_AGENT, USER_AGENT  # noqa: E402
from custom_components.riihimaki.ktweb import parse_feed, parse_meeting_page  # noqa: E402
from custom_components.riihimaki.schedule import parse_city_page  # noqa: E402


def get(url: str, browser: bool = False) -> bytes:
    headers = {"User-Agent": BROWSER_AGENT if browser else USER_AGENT}
    if browser:
        headers["Cookie"] = "CONSENT=YES+cb; SOCS=CAI"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return r.read()


def main() -> int:
    minutes = parse_feed(get(f"{KTWEB_BASE}pk_rssfeed.htm?toimielin={COUNCIL}"))
    assert minutes, "no council minutes in the KTweb feed"
    print(f"KTweb minutes feed: {len(minutes)} meetings, newest {minutes[0].number}")
    page = parse_meeting_page(get(minutes[0].url))
    assert page.items, "no items on the newest minutes"
    print(f"KTweb item list: {len(page.items)} items, PDF {bool(page.document_url)}")
    agendas = parse_feed(get(f"{KTWEB_BASE}epj_rssfeed.htm?toimielin={COUNCIL}"))
    print(f"KTweb agenda feed: {len(agendas)} meetings")
    city = parse_city_page(get(CITY_COUNCIL_PAGE))
    assert city.schedule and len(city.councillors) >= 30, "city page changed"
    print(f"City page: {len(city.schedule)} meeting dates, {len(city.councillors)} councillors")
    videos = parse_recordings(get(YOUTUBE_FEED_URL))
    assert videos, "no videos in the YouTube feed"
    print(f"YouTube feed: {len(videos)} videos")
    live = parse_live_page(get(YOUTUBE_LIVE_URL, browser=True))
    print(f"YouTube live page: live={live.live} upcoming={live.upcoming}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
