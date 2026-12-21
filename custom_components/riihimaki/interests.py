"""Declared interests of elected officials from the city's register (sidonnaisuudet.fi).

The public register at riihimaki.sidonnaisuudet.fi is a single page app on
api.sidonnaisuudet.fi. Two requests with the header ``Tenant: riihimaki``
give everything that the public pages show:

- ``/shared/list/<list>/entities``: the categories (positions in the city,
  management and positions of trust, significant wealth, other) and their
  fields, with the texts of drop-down values.
- ``/shared/list/<list>/users``: every person with the declarations
  ("entity collections") they have filed, field by field.

The city's own positions (council member, board chair…) are not interests,
so that category is left out. Parsing runs in an executor thread.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
import re
from typing import Any

REGISTER_HOST = "https://riihimaki.sidonnaisuudet.fi"
API_BASE = "https://api.sidonnaisuudet.fi"
TENANT = "riihimaki"
# The list linked from the city's council and board pages in December 2026.
DEFAULT_LIST = "c6431830-c9dd-49b2-951c-6a4cc93d2a07"
LIST_RE = re.compile(r"sidonnaisuudet\.fi/shared/list/([0-9a-f-]{36})")

# Categories that are the person's own role in the city, not an interest.
SKIPPED = {"LIABILITIES"}


@dataclass(frozen=True)
class InterestGroup:
    category: str
    items: tuple[str, ...]


@dataclass(frozen=True)
class PersonInterests:
    uuid: str
    firstname: str
    lastname: str
    groups: tuple[InterestGroup, ...]

    @property
    def count(self) -> int:
        return sum(len(g.items) for g in self.groups)


def list_url(list_uuid: str) -> str:
    return f"{REGISTER_HOST}/shared/list/{list_uuid}"


def person_url(list_uuid: str, user_uuid: str) -> str:
    return f"{REGISTER_HOST}/shared/list/{list_uuid}/user/{user_uuid}"


def list_from_page(page: str) -> str | None:
    """The register list linked from a city web page, if any."""
    match = LIST_RE.search(page)
    return match[1] if match else None


def name_key(lastname: str, firstname: str) -> str:
    """'Bitter', 'Riku Matias' -> 'bitter riku': last name and first given name."""
    first = (firstname or "").split()
    return f"{(lastname or '').strip()} {first[0] if first else ''}".casefold().strip()


def councillor_key(name: str) -> str:
    """'Bitter Riku' (as the city lists them) -> 'bitter riku'."""
    parts = name.split()
    if len(parts) < 2:
        return name.casefold().strip()
    return name_key(" ".join(parts[:-1]), parts[-1])


def _text(value: Any, lang: str) -> str:
    if isinstance(value, dict):
        return str(value.get(lang) or value.get("fi") or next(iter(value.values()), "") or "")
    return str(value or "")


def _value(field: dict[str, Any], raw: Any, lang: str) -> str:
    if raw in (None, "", [], False):
        return ""
    if field.get("datatype") == "check":
        return _text(field.get("name"), lang) if raw is True else ""
    if field.get("options"):
        texts = {o.get("value"): _text(o.get("text"), lang) for o in field["options"]}
        values = raw if isinstance(raw, list) else [raw]
        return ", ".join(texts.get(v, str(v)) for v in values)
    return re.sub(r"\s+", " ", str(raw)).strip()


def _is_business_id(field: dict[str, Any]) -> bool:
    return "y-tunnus" in _text(field.get("name"), "fi").casefold()


def parse_register(entities: bytes, users: bytes, lang: str = "fi") -> dict[str, PersonInterests]:
    """Approved declarations by name key, only for people who declared something."""
    categories: dict[str, dict[str, Any]] = {}
    for entity in json.loads(entities):
        if entity.get("hide_from_shared") or entity.get("identifier") in SKIPPED:
            continue
        fields = [
            f
            for f in sorted(entity.get("listEntityFields") or [], key=lambda f: f.get("order", 0))
            if not f.get("admin_only") and not _is_business_id(f)
        ]
        # The organisation or the object first, then what the role or the holding is.
        fields.sort(key=lambda f: f.get("identifier") != "ENTITY")
        categories[entity["uuid"]] = {
            "name": _text(entity.get("name"), lang),
            "order": entity.get("order", 0),
            "fields": fields,
        }
    people: dict[str, PersonInterests] = {}
    for user in json.loads(users):
        if user.get("status") != "approved":
            continue
        found: dict[str, list[str]] = {}
        for collection in user.get("entityCollections") or []:
            category = categories.get(collection.get("list_entity_uuid"))
            if category is None or collection.get("secret") or collection.get("nothing_to_declare"):
                continue
            values = {
                v.get("list_entity_field_uuid"): (v.get("data") or {}).get("value")
                for v in collection.get("entityCollectionValues") or []
            }
            parts = [_value(f, values.get(f["uuid"]), lang) for f in category["fields"]]
            text = " — ".join(dict.fromkeys(p for p in parts if p))
            if text:
                found.setdefault(collection["list_entity_uuid"], []).append(text)
        if not found:
            continue
        groups = tuple(
            InterestGroup(category=categories[uuid]["name"], items=tuple(items))
            for uuid, items in sorted(found.items(), key=lambda kv: categories[kv[0]]["order"])
        )
        person = PersonInterests(
            uuid=user["uuid"],
            firstname=user.get("firstname") or "",
            lastname=user.get("lastname") or "",
            groups=groups,
        )
        people[name_key(person.lastname, person.firstname)] = person
    return people
