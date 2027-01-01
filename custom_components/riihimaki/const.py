"""Constants for the Riihimäki city council integration."""

from __future__ import annotations

from datetime import timedelta
from typing import Final

DOMAIN: Final = "riihimaki"
NAME: Final = "Riihimäki"
TIME_ZONE: Final = "Europe/Helsinki"

# KTweb (Triplan) publication system of the city. Built so that another
# municipality running KTweb only needs a different base URL and body list.
KTWEB_BASE: Final = "https://kunta2.riihimaki.fi/ktwebscr/"
CITY_COUNCIL_PAGE: Final = (
    "https://www.riihimaki.fi/vaikuta-ja-tutustu/paatoksenteko/kaupunginvaltuusto/"
)
YOUTUBE_CHANNEL_ID: Final = "UCn-_8yjgB9MASUR1IXnql2Q"
YOUTUBE_CHANNEL_URL: Final = f"https://www.youtube.com/channel/{YOUTUBE_CHANNEL_ID}"
YOUTUBE_FEED_URL: Final = (
    f"https://www.youtube.com/feeds/videos.xml?channel_id={YOUTUBE_CHANNEL_ID}"
)
YOUTUBE_LIVE_URL: Final = f"{YOUTUBE_CHANNEL_URL}/live"
YOUTUBE_API_URL: Final = "https://www.googleapis.com/youtube/v3/search"
ATTRIBUTION: Final = "Data: Riihimäen kaupunki (kunta2.riihimaki.fi, riihimaki.fi, YouTube)"

# KTweb body ids ("kirjaamo") as listed on epj_tek_tweb.htm in December 2026.
COUNCIL: Final = "250"
BOARD: Final = "241"
BODIES: Final[dict[str, str]] = {
    COUNCIL: "Kaupunginvaltuusto",
    BOARD: "Kaupunginhallitus",
    "4843": "Elinvoimalautakunta",
    "6177": "Sivistyksen ja hyvinvoinnin lautakunta",
    "257": "Tekninen lautakunta",
    "271": "Sosiaali- ja terveyslautakunta",
    "299": "Tarkastuslautakunta",
    "292": "Vesihuoltoliikelaitoksen johtokunta",
    "738": "Keskusvaalilautakunta",
    "6196": "Hyvinvointijaosto",
    "6102": "Alueellinen ympäristöterveysjaosto",
    "7546": "Alueellinen työllisyysjaosto",
    "6261": "Vammaisneuvosto",
    "6253": "Vanhusneuvosto",
}

CONF_BODIES: Final = "bodies"
CONF_KEYWORDS: Final = "keywords"
CONF_LIVE: Final = "live_tracking"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_YOUTUBE_API_KEY: Final = "youtube_api_key"

DEFAULT_BODIES: Final = [COUNCIL]
DEFAULT_SCAN_MINUTES: Final = 60
MIN_SCAN_MINUTES: Final = 30
MAX_SCAN_MINUTES: Final = 240

# The city page (meeting dates and councillors) changes a few times a year.
CITY_PAGE_INTERVAL: Final = timedelta(hours=24)
# Declarations of interests change rarely; read once a day.
INTERESTS_INTERVAL: Final = timedelta(hours=24)
# The election compass and missing portraits are tried again once a day.
COMPASS_RETRY_INTERVAL: Final = timedelta(hours=24)
# Item lists of published minutes do not change; agendas are re-read this often.
AGENDA_REFRESH: Final = timedelta(hours=3)
# Decisions of the newest council minutes are read once; what failed, after this.
DECISIONS_RETRY_INTERVAL: Final = timedelta(hours=3)
# YouTube: recordings with the normal update, the live page more often on meeting days.
LIVE_INTERVAL: Final = timedelta(minutes=3)
LIVE_WINDOW_BEFORE: Final = timedelta(minutes=30)
LIVE_WINDOW_AFTER: Final = timedelta(hours=5)

# Default start time of council meetings when the city page names none.
DEFAULT_MEETING_HOUR: Final = 18

# Seconds for one request. The sources normally answer in about a second.
REQUEST_TIMEOUT: Final = 15
STORAGE_VERSION: Final = 1
MEETINGS_KEPT: Final = 6
UPCOMING_KEPT: Final = 12
RECORDINGS_KEPT: Final = 6

EVENT_NEW_AGENDA: Final = "riihimaki_new_agenda"
EVENT_NEW_MINUTES: Final = "riihimaki_new_minutes"
EVENT_KEYWORD_MATCH: Final = "riihimaki_keyword_match"
EVENT_BROADCAST_STARTED: Final = "riihimaki_broadcast_started"
