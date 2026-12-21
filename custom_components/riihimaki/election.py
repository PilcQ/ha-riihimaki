"""Results of the 2025 municipal election for each councillor.

The official results of a past election never change, so they are bundled
(data/kv2025.json, built by scripts/build_election_data.py from the Ministry
of Justice's open data) instead of downloaded. Only the elected councillors
and their deputies are included. Reading the file runs in an executor thread.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .interests import councillor_key, name_key

DATA_FILE = Path(__file__).parent / "data" / "kv2025.json"


def load_election(path: Path = DATA_FILE) -> dict[str, Any]:
    """The bundled results: election facts and candidates by name key."""
    data = json.loads(path.read_text(encoding="utf-8"))
    people: dict[str, dict[str, Any]] = {}
    for candidate in data.get("candidates", []):
        key = name_key(candidate["last"], candidate["first"])
        # Two candidates with the same last and first given name: match neither.
        people[key] = None if key in people else candidate
    return {
        "election": data.get("election"),
        "date": data.get("date"),
        "source": data.get("source"),
        "people": {k: v for k, v in people.items() if v is not None},
    }


def _candidate(people: dict[str, Any], name: str, party: str | None) -> dict[str, Any] | None:
    candidate = people.get(councillor_key(name))
    if candidate is not None:
        return candidate
    # A double-barrelled name taken after the election ('Nurmi-Laitinen Silja' was
    # 'Nurmi Silja'): try each part, but only within the same party.
    parts = name.split()
    if len(parts) < 2 or "-" not in parts[0]:
        return None
    for last in parts[0].split("-"):
        candidate = people.get(councillor_key(f"{last} {parts[-1]}"))
        if candidate is not None and (party is None or candidate["party"] == party):
            return candidate
    return None


def councillor_result(
    election: dict[str, Any] | None, name: str, party: str | None = None
) -> dict[str, Any] | None:
    """The election result of a councillor as listed by the city ('Bitter Riku', 'KOK')."""
    if not election:
        return None
    candidate = _candidate(election["people"], name, party)
    if candidate is None:
        return None
    return {
        "election": election["election"],
        "date": election["date"],
        "source": election["source"],
        **{k: v for k, v in candidate.items() if k not in ("first", "last")},
        "districts": [
            {
                "id": d[0],
                "name": d[1],
                "votes": d[2],
                **({"place": d[3]} if len(d) > 3 and d[3] else {}),
            }
            for d in candidate["districts"]
        ],
    }
