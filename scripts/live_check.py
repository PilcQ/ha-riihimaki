"""Fetch the real sources once and check that the parsers still understand them.

Run by hand or weekly in CI: python scripts/live_check.py
Polite: ten requests in total, with the integration's User-Agent.
"""

from __future__ import annotations

from pathlib import Path
import sys
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from custom_components.riihimaki.broadcast import parse_live_page, parse_recordings
from custom_components.riihimaki.compass import CANDIDATES_URL, parse_candidates
from custom_components.riihimaki.const import (
    CITY_COUNCIL_PAGE,
    COUNCIL,
    KTWEB_BASE,
    YOUTUBE_FEED_URL,
    YOUTUBE_LIVE_URL,
)
from custom_components.riihimaki.election import councillor_result, load_election
from custom_components.riihimaki.fetch import BROWSER_AGENT, USER_AGENT
from custom_components.riihimaki.interests import (
    API_BASE,
    DEFAULT_LIST,
    TENANT,
    councillor_key,
    parse_register,
)
from custom_components.riihimaki.ktweb import parse_decision, parse_feed, parse_meeting_page
from custom_components.riihimaki.schedule import parse_city_page


def get(url: str, browser: bool = False, extra: dict[str, str] | None = None) -> bytes:
    headers = {**(extra or {}), "User-Agent": BROWSER_AGENT if browser else USER_AGENT}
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
    item = next(i for i in page.items if not i.routine)
    decision = parse_decision(get(item.url))
    assert decision.get("decision"), f"no decision text on {item.url}"
    print(f"KTweb item text: decision and {', '.join(k for k in decision if k != 'decision')}")
    agendas = parse_feed(get(f"{KTWEB_BASE}epj_rssfeed.htm?toimielin={COUNCIL}"))
    print(f"KTweb agenda feed: {len(agendas)} meetings")
    city = parse_city_page(get(CITY_COUNCIL_PAGE))
    assert city.schedule and len(city.councillors) >= 30, "city page changed"
    print(f"City page: {len(city.schedule)} meeting dates, {len(city.councillors)} councillors")
    election = load_election()
    missing = [c.name for c in city.councillors if not councillor_result(election, c.name, c.party)]
    assert not missing, f"no 2025 election result for {missing}"
    print(f"Election 2025: all {len(city.councillors)} councillors matched")
    profiles = parse_candidates(get(CANDIDATES_URL), list(election["people"].values()))
    results = [councillor_result(election, c.name, c.party) for c in city.councillors]
    found = [profiles[r["number"]] for r in results if r["number"] in profiles]
    assert found, "election compass changed"
    counts = ", ".join(
        f"{sum(k in p for p in found)} {k}" for k in ("image", "birth_year", "socials", "promises")
    )
    print(f"Election compass: {len(found)} councillors matched ({counts})")
    base = f"{API_BASE}/shared/list/{city.register_list or DEFAULT_LIST}"
    headers = {"Tenant": TENANT, "Accept": "application/json"}
    people = parse_register(
        get(f"{base}/entities", extra=headers), get(f"{base}/users", extra=headers)
    )
    matched = sum(1 for c in city.councillors if councillor_key(c.name) in people)
    assert people and matched, "register of interests changed"
    print(f"Register of interests: {len(people)} declarations, {matched} councillors matched")
    videos = parse_recordings(get(YOUTUBE_FEED_URL))
    assert videos, "no videos in the YouTube feed"
    print(f"YouTube feed: {len(videos)} videos")
    live = parse_live_page(get(YOUTUBE_LIVE_URL, browser=True))
    print(f"YouTube live page: live={live.live} upcoming={live.upcoming}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
