"""Council meeting calendar, breaks and seats from the city's council page.

riihimaki.fi lists the council's meeting dates per year ("1. helmikuuta",
"15. marraskuuta (talousarviokokous alk. klo 14)") and a table of the 43
councillors with their parties. The page is parsed once, in an executor.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable
from datetime import date, datetime, time
import html
import re
from zoneinfo import ZoneInfo

from .const import DEFAULT_MEETING_HOUR, TIME_ZONE
from .interests import list_from_page
from .model import CityPage, Councillor, ScheduledMeeting

TZ = ZoneInfo(TIME_ZONE)

MONTHS = {
    "tammikuuta": 1,
    "helmikuuta": 2,
    "maaliskuuta": 3,
    "huhtikuuta": 4,
    "toukokuuta": 5,
    "kesäkuuta": 6,
    "heinäkuuta": 7,
    "elokuuta": 8,
    "syyskuuta": 9,
    "lokakuuta": 10,
    "marraskuuta": 11,
    "joulukuuta": 12,
}
TOKEN_RE = re.compile(
    r"<h\d[^>]*>\s*(?P<h>\d{4})\s*</h\d>|<strong>\s*(?P<s>\d{4})\s*</strong>|<li(?:\s[^>]*)?>(?P<li>[^<]*)</li>",
    re.S | re.I,
)
DATE_RE = re.compile(
    r"^(?P<day>\d{1,2})\.\s*(?P<range>[-–]\s*\d{1,2}\.)?\s*(?P<month>[a-zäö]+kuuta)\s*(?P<rest>.*)$",
    re.I,
)
TIME_RE = re.compile(r"klo\s*(\d{1,2})(?:[.:](\d{2}))?", re.I)
ROW_RE = re.compile(r"<tr[^>]*>(.*?)</tr>", re.S | re.I)
CELL_RE = re.compile(r"<td[^>]*>(.*?)</td>", re.S | re.I)
TERM_RE = re.compile(
    r"Kaupunginvaltuusto\s+(\d{1,2}\.\d{1,2}\.\d{4}\s*[–-]\s*\d{1,2}\.\d{1,2}\.\d{4})"
)
TAG_RE = re.compile(r"<[^>]+>")
# The city writes addresses as "etunimi.sukunimi(at)example.fi" against harvesting.
EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")

# Party abbreviations as the city writes them -> stable group keys.
PARTIES = {
    "sdp": "SDP",
    "kok": "KOK",
    "vas": "VAS",
    "ps": "PS",
    "vihr": "VIHR",
    "kd": "KD",
    "kesk": "KESK",
    "keskusta": "KESK",
    "rkp": "RKP",
    "liik": "LIIK",
    "sit": "SIT",
}

STATE_SESSION = "session"
STATE_MEETING_TODAY = "meeting_today"
STATE_LIVE = "live"
STATE_SUMMER_BREAK = "summer_break"
STATE_CHRISTMAS_BREAK = "christmas_break"
STATES = [
    STATE_SESSION,
    STATE_MEETING_TODAY,
    STATE_LIVE,
    STATE_SUMMER_BREAK,
    STATE_CHRISTMAS_BREAK,
]


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(TAG_RE.sub(" ", fragment))).strip()


def party_key(raw: str) -> str:
    """'Kok.' -> 'KOK', 'Keskusta (sit.)' -> 'KESK'."""
    word = re.sub(r"[^a-zäö]", " ", raw.casefold()).split()
    return PARTIES.get(word[0], raw.strip().upper()) if word else "?"


def parse_schedule(page: str) -> list[ScheduledMeeting]:
    year: int | None = None
    meetings: list[ScheduledMeeting] = []
    for token in TOKEN_RE.finditer(page):
        if token["h"] or token["s"]:
            year = int(token["h"] or token["s"])
            continue
        if year is None:
            continue
        entry = _text(token["li"])
        match = DATE_RE.match(entry)
        if not match or match["month"].casefold() not in MONTHS:
            continue
        rest = match["rest"].strip(" ()")
        lowered = entry.casefold()
        # Seminars and info sessions are not decision-making meetings.
        if match["range"] or "seminaari" in lowered or "infovaraus" in lowered:
            continue
        hour, minute = DEFAULT_MEETING_HOUR, 0
        if clock := TIME_RE.search(entry):
            hour, minute = int(clock[1]), int(clock[2] or 0)
        try:
            day = date(year, MONTHS[match["month"].casefold()], int(match["day"]))
        except ValueError:
            continue
        meetings.append(
            ScheduledMeeting(
                start=datetime.combine(day, time(hour, minute), TZ),
                note=rest or None,
                tentative="varaus" in lowered,
            )
        )
    return sorted(set(meetings), key=lambda m: m.start)


def parse_councillors(page: str) -> list[Councillor]:
    start = page.find("tablepress")
    table = page[start:] if start >= 0 else page
    people: list[Councillor] = []
    for row in ROW_RE.findall(table):
        cells = [_text(c) for c in CELL_RE.findall(row)]
        if len(cells) < 2 or not cells[0] or not cells[1]:
            continue
        name, _, role = cells[0].partition(",")
        raw = cells[2] if len(cells) > 2 else ""
        email = re.sub(r"\s*[(\[]\s*(?:at|ät)\s*[)\]]\s*", "@", raw).strip()
        people.append(
            Councillor(
                name=name.strip(),
                party=party_key(cells[1]),
                role=role.strip() or None,
                email=email if EMAIL_RE.match(email) else None,
            )
        )
    return people


def parse_city_page(content: bytes) -> CityPage:
    """Meeting dates and councillors from the council page."""
    page = content.decode("utf-8", errors="replace")
    term = TERM_RE.search(_text(page))
    return CityPage(
        schedule=tuple(parse_schedule(page)),
        councillors=tuple(parse_councillors(page)),
        term=term[1].replace(" ", "") if term else None,
        register_list=list_from_page(page),
    )


def seats(councillors: Iterable[Councillor]) -> dict[str, int]:
    """Seats per party, largest first."""
    return dict(Counter(c.party for c in councillors).most_common())


def season(day: date) -> str:
    return {12: "winter", 1: "winter", 2: "winter", 3: "spring", 4: "spring", 5: "spring"}.get(
        day.month, "summer" if day.month in (6, 7, 8) else "autumn"
    )


def session_period(day: date) -> str:
    """The council works in a spring (Jan-Jul) and an autumn (Aug-Dec) period."""
    return "spring" if day.month <= 7 else "autumn"


def merge_starts(scheduled: Iterable[datetime], exact: Iterable[datetime]) -> list[datetime]:
    """Meeting times: the KTweb time wins over the city page's default on the same day."""
    by_day: dict[date, datetime] = {s.date(): s for s in scheduled}
    for start in exact:
        by_day[start.date()] = start
    return sorted(by_day.values())


def next_meeting(starts: list[datetime], now: datetime) -> datetime | None:
    """The next meeting; a meeting stays 'next' until the end of its day."""
    today = now.astimezone(TZ).date()
    return next((s for s in starts if s.astimezone(TZ).date() >= today), None)


def break_state(starts: list[datetime], now: datetime) -> str | None:
    """summer_break or christmas_break between the last and first meeting of a period."""
    today = now.astimezone(TZ).date()
    past = [s.astimezone(TZ).date() for s in starts if s.astimezone(TZ).date() < today]
    upcoming = [s.astimezone(TZ).date() for s in starts if s.astimezone(TZ).date() >= today]
    if not past:
        return None
    last, following = past[-1], (upcoming[0] if upcoming else None)
    if last.month == 12 and (following is None or following.year > last.year):
        return STATE_CHRISTMAS_BREAK
    if (
        last.month in (5, 6)
        and today.month in (6, 7, 8)
        and (following is None or following.month >= 8)
    ):
        return STATE_SUMMER_BREAK
    return None


def council_state(starts: list[datetime], now: datetime, live: bool) -> str:
    if live:
        return STATE_LIVE
    today = now.astimezone(TZ).date()
    if any(s.astimezone(TZ).date() == today for s in starts):
        return STATE_MEETING_TODAY
    return break_state(starts, now) or STATE_SESSION
