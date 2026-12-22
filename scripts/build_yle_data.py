"""Build the bundled candidate profiles from Yle's 2025 election compass.

Yle's election compass (https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305) has
the year of birth, social media accounts and election promises that the
candidates gave themselves. The election is over, so the integration does not query the compass:
this script picks Riihimäki's elected councillors and deputies once and writes
them to custom_components/riihimaki/data/yle2025.json.

    python scripts/build_yle_data.py [candidates.json]

Without a path the candidate list is downloaded. Run build_election_data.py
first: candidates are matched to the official results by candidate number, and
the name is checked too. The portraits are not stored in the repository, only
their addresses: the integration downloads them to the user's Home Assistant.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import parse_qs, quote, unquote, urlsplit
import urllib.request

ELECTION_YEAR = 2025
AREA = 305  # Riihimäki in the compass (not the official municipality code 694)
API = (
    "https://vaalit.yle.fi/vaalikone/alue-ja-kuntavaalit2025/api/public/municipality/"
    f"constituencies/{AREA}/candidates"
)
PAGE = f"https://vaalit.yle.fi/vaalikone/kuntavaalit2025/{AREA}/ehdokkaat/"
DATA = Path(__file__).resolve().parent.parent / "custom_components/riihimaki/data"
USER_AGENT = "HomeAssistant-Riihimaki (+https://github.com/PilcQ/ha-riihimaki)"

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


def socials(info: dict) -> tuple[dict[str, str], list[str]]:
    """Links by network, and the ones that could not be used."""
    found: dict[str, str] = {}
    rejected: list[str] = []
    # The homepage last: some gave a social media profile there.
    for field in FIELDS:
        raw = (info.get(field) or "").strip()
        if not raw:
            continue
        link = clean_link(raw)
        if link is None:
            rejected.append(raw)
            continue
        found.setdefault(*link)
    return {k: found[k] for k in ORDER if k in found}, rejected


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


def build(candidates: list[dict], official: list[dict]) -> tuple[dict, dict]:
    """The bundled data, and a report of what did not match."""
    by_number = {c["election_number"]: c for c in candidates}
    profiles: dict[str, dict] = {}
    report: dict[str, list[str]] = {"missing": [], "rejected": [], "years": []}
    for person in official:
        name = f"{person['last']} {person['first']} ({person['party']}, {person['status']})"
        candidate = by_number.get(person["number"])
        if candidate is None or candidate.get("candidate_hidden"):
            report["missing"].append(f"{name}: not in the election compass")
            continue
        if not same_person(candidate, person):
            other = f"{candidate['last_name']} {candidate['first_name']}"
            report["missing"].append(f"{name}: number {person['number']} is {other} in the compass")
            continue
        info = candidate.get("info") or {}
        links, rejected = socials(info)
        report["rejected"] += [f"{name}: {raw}" for raw in rejected]
        image = candidate.get("image") or ""
        year = birth_year(info, person)
        if year is None:
            report["years"].append(f"{name}: {info.get('age')}, official age {person['age']}")
        profile = {
            "birth_year": year,
            "url": f"{PAGE}{candidate['id']}",
            "image": image if IMAGE_RE.match(image) else None,
            "socials": links,
            "promises": promises(info),
        }
        profiles[str(person["number"])] = {k: v for k, v in profile.items() if v}
    data = {
        "source": f"https://vaalit.yle.fi/vaalikone/kuntavaalit2025/{AREA}",
        "credit": "Yle Vaalikone 2025",
        "candidates": profiles,
    }
    return data, report


def main() -> int:
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
    else:
        request = urllib.request.Request(API, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = response.read()
    official = json.loads((DATA / "kv2025.json").read_text(encoding="utf-8"))["candidates"]
    data, report = build(json.loads(raw), official)
    out = DATA / "yle2025.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for status in ("elected", "deputy"):
        found = [
            data["candidates"][str(p["number"])]
            for p in official
            if p["status"] == status and str(p["number"]) in data["candidates"]
        ]
        total = sum(p["status"] == status for p in official)
        print(
            f"{status}: {len(found)}/{total} matched, "
            + ", ".join(
                f"{sum(1 for p in found if k in p)} with {k}"
                for k in ("image", "birth_year", "socials", "promises")
            )
        )
    print(f"\nNo match ({len(report['missing'])}):", *report["missing"], sep="\n  ")
    print(
        f"\nUnusable links left out ({len(report['rejected'])}):", *report["rejected"], sep="\n  "
    )
    print(f"\nNo usable year of birth ({len(report['years'])}):", *report["years"], sep="\n  ")
    return 0


if __name__ == "__main__":
    sys.exit(main())
