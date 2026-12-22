"""Matching and cleaning in scripts/build_yle_data.py, with synthetic candidates."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from custom_components.riihimaki.profiles import load_profiles, photo_extension, photo_name

SCRIPT = Path(__file__).parent.parent / "scripts" / "build_yle_data.py"
spec = importlib.util.spec_from_file_location("build_yle_data", SCRIPT)
script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(script)

IMAGE = "kuvat/akv2025/9/00000000-0000-4000-8000-000000000000"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        (
            "https://www.facebook.com/esimerkki/",
            ("facebook", "https://www.facebook.com/esimerkki/"),
        ),
        ("Https://instagram.com/esi.merkki", ("instagram", "https://instagram.com/esi.merkki")),
        (
            "https://www.instagram.com/esi?igsh=abc&utm_source=qr",
            ("instagram", "https://www.instagram.com/esi"),
        ),
        ("https://twitter.com/@Esimerkki", ("x", "https://x.com/Esimerkki")),
        (
            "https://x.com/i/flow/login?redirect_after_login=%2FEsimerkki",
            ("x", "https://x.com/Esimerkki"),
        ),
        ("https://www.tiktok.com/@esi", ("tiktok", "https://www.tiktok.com/@esi")),
        (
            "https://www.facebook.com/profile.php?id=123&ref=x",
            ("facebook", "https://www.facebook.com/profile.php?id=123"),
        ),
        ("https://www.facebook.com/ esimerkki", ("facebook", "https://www.facebook.com/esimerkki")),
        ("www.linkedin.com/in/esi/", ("linkedin", "https://www.linkedin.com/in/esi/")),
        ("http://www.example.fi/", ("website", "https://www.example.fi/")),
        ("https://facebook.com/Etunimi Sukunimi", None),
        ("https://www.instagram.com/", None),
        ("javascript:alert(1)", None),
        ("ei ole", None),
        ("", None),
        (None, None),
    ],
)
def test_clean_link(raw, expected) -> None:
    assert script.clean_link(raw) == expected


def candidate(number: int, last: str, first: str, **info) -> dict:
    return {
        "id": 9,
        "election_number": number,
        "last_name": last,
        "first_name": first,
        "image": IMAGE,
        "candidate_hidden": None,
        "info": info,
    }


def official(number: int, last: str, first: str) -> dict:
    return {
        "number": number,
        "last": last,
        "first": first,
        "party": "SIT",
        "status": "elected",
        "age": 44,
    }


def test_build_matches_by_number_and_name() -> None:
    data, report = script.build(
        [
            candidate(
                1,
                "Äyräs .SIT",
                "Åke ",
                homepage_url="https://www.facebook.com/ake",
                facebook_url="https://facebook.com/Åke Äyräs",
                age=1980,
                election_promise_1={"fi": " Yksi\n lupaus ", "se": None},
                election_promise_2={"fi": None, "se": "Ett löfte"},
                election_promise_3=None,
            ),
            candidate(2, "Toinen", "Henkilö"),
            candidate(4, "Kaksois", "Juha-Pekka"),
        ],
        [
            official(1, "Äyräs", "Åke Kalevi"),
            official(2, "Eri", "Henkilö"),
            official(3, "Puuttuva", "Pia"),
            official(4, "Kaksois", "Juha"),
        ],
    )
    assert "4" in data["candidates"]
    del data["candidates"]["4"]
    assert data["candidates"] == {
        "1": {
            "url": "https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305/ehdokkaat/9",
            "birth_year": 1980,
            "image": IMAGE,
            "socials": {"facebook": "https://www.facebook.com/ake"},
            "promises": ["Yksi lupaus", "Ett löfte"],
        }
    }
    assert len(report["missing"]) == 2
    assert report["years"] == ["Kaksois Juha (SIT, elected): None, official age 44"]
    assert script.birth_year({"age": 1979}, {"age": 44}) is None
    assert report["rejected"] == ["Äyräs Åke Kalevi (SIT, elected): https://facebook.com/Åke Äyräs"]


def test_bundled_profiles() -> None:
    profiles = load_profiles()
    assert len(profiles) > 60
    for profile in profiles.values():
        assert script.IMAGE_RE.match(profile["image"])
        assert 0 <= len(profile.get("promises", [])) <= 3
        assert all(u.startswith("https://") for u in profile.get("socials", {}).values())


def test_photo_files() -> None:
    assert photo_name(107, "Åke", "Äyräs-Öhman", "jpg") == "107-ake-ayras-ohman.jpg"
    assert photo_extension(b"\xff\xd8\xff\xe0") == "jpg"
    assert photo_extension(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert photo_extension(b"<html>") is None
