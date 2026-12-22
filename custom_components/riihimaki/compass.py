"""Year of birth, social media links and election promises from Yle's election compass.

The candidates gave these themselves to Yle's 2025 municipal election compass
(https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305). Nothing of it is shipped
with the integration: each Home Assistant reads the candidate list once and
keeps the elected councillors and deputies, matched to the official results by
candidate number and name. Parsing runs in an executor thread.
"""

from __future__ import annotations

from collections.abc import Iterable
import json
import re
from typing import Any
import unicodedata
from urllib.parse import parse_qs, quote, unquote, urlsplit

ELECTION_YEAR = 2025
AREA = 305  # Riihimäki in the compass (not the official municipality code 694)
CANDIDATES_URL = (
    "https://vaalit.yle.fi/vaalikone/alue-ja-kuntavaalit2025/api/public/municipality/"
    f"constituencies/{AREA}/candidates"
)
PAGE = f"https://vaalit.yle.fi/vaalikone/kuntavaalit2025/{AREA}/ehdokkaat/"
# Raise when the parsing changes: saved profiles of another version are read again.
PROFILE_VERSION = 1

FIELDS = {
    "facebook_url": "facebook",
    "instagram_url": "instagram",
    "X_url": "x",
    "linkedin_url": "linkedin",
    "tiktok_url": "tiktok",
    "youtube_url": "youtube",
    "homepage_url": "website",
}
HOSTS = {
    "facebook.com": "facebook",
    "fb.com": "facebook",
    "instagram.com": "instagram",
    "x.com": "x",
    "twitter.com": "x",
    "linkedin.com": "linkedin",
    "tiktok.com": "tiktok",
    "youtube.com": "youtube",
}
ORDER = ("facebook", "instagram", "x", "linkedin", "tiktok", "youtube", "website")
IMAGE_RE = re.compile(r"^kuvat/[\w-]+/\d+/[0-9a-f-]{36}$")


def normalize(text: str) -> str:
    """'Huopana .SIT' -> 'huopana': lower case, one space, no party suffix or brackets."""
    text = unicodedata.normalize("NFC", text or "")
    text = re.sub(r"\s\.\w+$|\([^)]*\)", " ", text)
    return " ".join(text.casefold().split())


def same_person(candidate: dict, official: dict) -> bool:
    if normalize(candidate["last_name"]) != normalize(official["last"]):
        return False
    first, expected = normalize(candidate["first_name"]), normalize(official["first"])
    if not first or not expected:
        return False
    # Called with the candidate number already matched, so the official 'Juha' may
    # be 'Juha-Pekka' in the compass.
    return re.split(r"[\s-]", first)[0] == re.split(r"[\s-]", expected)[0]


def _host(raw: str) -> str:
    return re.sub(r"^(www|m|fi-fi)\.", "", raw.casefold())


def clean_link(raw: str | None) -> tuple[str, str] | None:
    """(network, https address) of a link as the candidate typed it, or None if unusable."""
    text = (raw or "").strip()
    if not text:
        return None
    if not re.match(r"^[a-z]+://", text, re.I):
        text = f"https://{text}"
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        return None
    host = parts.hostname or ""
    if (
        parts.scheme.casefold() not in ("http", "https")
        or port not in (None, 80, 443)
        or parts.username
        or not re.fullmatch(r"[\w-]+(\.[\w-]+)+", host)
    ):
        return None
    network = HOSTS.get(_host(host), "website")
    path = "/".join(segment.strip() for segment in unquote(parts.path).split("/"))
    # A display name instead of an account ('facebook.com/Etunimi Sukunimi') leads nowhere.
    if re.search(r"\s", path):
        return None
    if network == "website":
        query = f"?{parts.query}" if parts.query else ""
        return network, f"https://{host}{quote(path, safe='/@:+,;=~')}{query}"
    query = parse_qs(parts.query)
    if network == "x":
        # Copied from the login page: the account is in the redirect.
        if path.startswith("/i/flow/login"):
            path = (query.get("redirect_after_login") or [""])[0]
        path = path.replace("/@", "/")
    if not path.strip("/@"):
        return None
    keep = ""
    if network == "facebook" and path.rstrip("/") == "/profile.php":
        ident = (query.get("id") or [""])[0]
        if not ident.isdigit():
            return None
        keep = f"?id={ident}"
    # Sharing and tracking parameters are left out.
    host = "x.com" if network == "x" else host
    return network, f"https://{host}{quote(path, safe='/@:+,;=~')}{keep}"


def socials(info: dict) -> dict[str, str]:
    """Usable links by network."""
    found: dict[str, str] = {}
    # The homepage last: some gave a social media profile there.
    for field in FIELDS:
        if link := clean_link(info.get(field)):
            found.setdefault(*link)
    return {k: found[k] for k in ORDER if k in found}


def promises(info: dict) -> list[str]:
    result = []
    for number in (1, 2, 3):
        texts = info.get(f"election_promise_{number}") or {}
        text = " ".join(str(texts.get("fi") or texts.get("se") or "").split())
        if text and text not in result:
            result.append(text)
    return result


def birth_year(info: dict, person: dict) -> int | None:
    """Year of birth (the compass calls it 'age'), only if it fits the official age."""
    year = info.get("age")
    if not isinstance(year, int) or ELECTION_YEAR - year - person["age"] not in (0, 1):
        return None
    return year


def parse_candidates(
    content: bytes, official: Iterable[dict[str, Any]]
) -> dict[int, dict[str, Any]]:
    """Profiles by candidate number, only for people in the official results given."""
    by_number = {c["election_number"]: c for c in json.loads(content)}
    profiles: dict[int, dict[str, Any]] = {}
    for person in official:
        candidate = by_number.get(person["number"])
        if (
            candidate is None
            or candidate.get("candidate_hidden")
            or not same_person(candidate, person)
        ):
            continue
        info = candidate.get("info") or {}
        image = candidate.get("image") or ""
        profile = {
            "url": f"{PAGE}{candidate['id']}",
            "image": image if IMAGE_RE.match(image) else None,
            "birth_year": birth_year(info, person),
            "socials": socials(info),
            "promises": promises(info),
        }
        profiles[person["number"]] = {k: v for k, v in profile.items() if v}
    return profiles
