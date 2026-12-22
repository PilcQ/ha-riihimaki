"""Build the bundled 2025 municipal election results for Riihimäki.

The Ministry of Justice publishes the official results as open data
(https://tulospalvelu.vaalit.fi/KV-2025/fi/ladattavat_tiedostot.html). The
candidate file covers the whole country (24 MB zipped, 390 MB unzipped), and
the results of a past election never change, so the integration does not
download it: this script extracts Riihimäki's elected councillors and
deputies once and writes them to custom_components/riihimaki/data/kv2025.json.

    python scripts/build_election_data.py [path/to/kv-2025_ehd_maa.csv.zip]

Without a path the file is downloaded. Its checksum (SHA-256 of the CSV, as
published in kv-2025_ehd_maa.csv.chk) is checked before use.
"""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import sys
import urllib.request
import zipfile

BASE = "https://tulospalvelu.vaalit.fi/KV-2025/"
ZIP = "kv-2025_ehd_maa.csv.zip"
MUNICIPALITY = "694"  # Riihimäki
OUT = Path(__file__).resolve().parent.parent / "custom_components/riihimaki/data/kv2025.json"
USER_AGENT = "HomeAssistant-Riihimaki (+https://github.com/PilcQ/ha-riihimaki)"

# Field positions of the candidate file (0-based), from
# https://tulospalvelu.vaalit.fi/KV-2025/ohje/AKV2025_CSV-tiedostojen_kuvaus_fi.pdf
RECORD, AREA_ID, PARTY, NUMBER, AREA_NAME = 3, 4, 11, 14, 15
FIRST, LAST, GENDER, AGE, PROFESSION = 17, 18, 19, 20, 21
ADVANCE, ELECTION_DAY, TOTAL, SHARE = 32, 33, 34, 37
STATUS, COMPARATIVE, STATE, PHASE, UPDATED = 38, 39, 42, 43, 44
KEPT = {"1": "elected", "2": "deputy"}

# The official data names the districts only by number, and the city has not
# published their boundaries. Shown instead: the neighbourhood where the
# district's polling place is, when the polling place's own name gives it
# (Jukka's choice), otherwise the polling place. Polling places from the city's
# press release of the 2025 elections:
# https://www.riihimaki.fi/tiedotteet/alue-ja-kuntavaalien-ennakkoaanestys-alkaa-keskiviikkona-2-huhtikuuta/
PLACES = {
    "001": "Kalevantalo",
    "002": "Hyria Riihimäki liikuntahalli",
    "003": "Uramo",  # Uramon koulu
    "004": "Peltosaari",  # Peltosaaren nuorisotila
    "005": "Herajoki",  # Herajoen koulu
    "006": "Lasitehtaan koulu",
    "007": "Istuinkiven liikuntahalli",
    "008": "Patastenmäki",  # Patastenmäen koulu
}


def get(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def rows(archive: bytes) -> tuple[bytes, list[list[str]]]:
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        content = zf.read(zf.namelist()[0])
    return content, [
        [cell.strip() for cell in line.split(";")]
        for line in content.decode("iso-8859-1").splitlines()
        if line[8:11] == MUNICIPALITY and line.startswith("K ")
    ]


def build(records: list[list[str]]) -> dict:
    candidates: dict[str, dict] = {}
    districts: dict[str, list] = {}
    updated = ""
    for r in records:
        if r[RECORD] == "A":
            districts.setdefault(r[NUMBER], []).append(
                [r[AREA_ID], r[AREA_NAME], int(r[TOTAL]), PLACES.get(r[AREA_ID])]
            )
            continue
        if r[RECORD] != "K" or r[STATUS] not in KEPT:
            continue
        if r[STATE] != "V" or r[PHASE] != "T":
            raise SystemExit(f"Candidate {r[NUMBER]}: the count is not final")
        updated = max(updated, r[UPDATED])
        candidates[r[NUMBER]] = {
            "number": int(r[NUMBER]),
            "first": r[FIRST],
            "last": r[LAST],
            "party": r[PARTY],
            "gender": {"1": "male", "2": "female"}.get(r[GENDER]),
            "age": int(r[AGE]),
            "profession": r[PROFESSION],
            "status": KEPT[r[STATUS]],
            "votes": int(r[TOTAL]),
            "advance": int(r[ADVANCE]),
            "election_day": int(r[ELECTION_DAY]),
            "share": int(r[SHARE]) / 10,
            "comparative": int(r[COMPARATIVE]) / 1000,
        }
    for number, person in candidates.items():
        person["districts"] = sorted(districts.get(number, []), key=lambda d: (-d[2], d[0]))
    return {
        "election": "KV-2025",
        "date": "2025-04-13",
        "municipality": MUNICIPALITY,
        "source": f"{BASE}fi/ehdkutulos_{MUNICIPALITY}.html",
        "updated": updated,
        "candidates": sorted(candidates.values(), key=lambda c: c["number"]),
    }


def main() -> int:
    archive = Path(sys.argv[1]).read_bytes() if len(sys.argv) > 1 else get(BASE + ZIP)
    content, records = rows(archive)
    expected = get(BASE + ZIP.replace(".zip", ".chk")).decode().split()[0].lower()
    if hashlib.sha256(content).hexdigest() != expected:
        raise SystemExit("Checksum does not match kv-2025_ehd_maa.csv.chk")
    data = build(records)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts = {s: sum(c["status"] == s for c in data["candidates"]) for s in KEPT.values()}
    print(f"{OUT.name}: {counts}, updated {data['updated']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
