"""Matching and cleaning of the election compass data, with synthetic candidates."""

from __future__ import annotations

import json

import pytest

from custom_components.riihimaki import compass
from custom_components.riihimaki.photos import photo_extension, photo_name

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
    assert compass.clean_link(raw) == expected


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


def test_matches_by_number_and_name() -> None:
    candidates = [
        candidate(
            1,
            "Äyräs .SIT",
            "Åke ",
            age=1980,
            homepage_url="https://www.facebook.com/ake",
            facebook_url="https://facebook.com/Åke Äyräs",
            election_promise_1={"fi": " Yksi\n lupaus ", "se": None},
            election_promise_2={"fi": None, "se": "Ett löfte"},
            election_promise_3=None,
        ),
        candidate(2, "Toinen", "Henkilö"),
        candidate(4, "Kaksois", "Juha-Pekka", age=1979),
        {**candidate(5, "Piilotettu", "Pia"), "candidate_hidden": True},
        candidate(6, "Ei-Valittu", "Eino", election_promise_1={"fi": "Lupaus"}),
    ]
    profiles = compass.parse_candidates(
        json.dumps(candidates).encode(),
        [
            official(1, "Äyräs", "Åke Kalevi"),
            official(2, "Eri", "Henkilö"),
            official(3, "Puuttuva", "Pia"),
            official(4, "Kaksois", "Juha"),
            official(5, "Piilotettu", "Pia"),
        ],
    )
    url = "https://vaalit.yle.fi/vaalikone/kuntavaalit2025/305/ehdokkaat/9"
    assert profiles == {
        1: {
            "url": url,
            "image": IMAGE,
            "birth_year": 1980,
            "socials": {"facebook": "https://www.facebook.com/ake"},
            "promises": ["Yksi lupaus", "Ett löfte"],
        },
        # The year of birth does not fit the official age of 44.
        4: {"url": url, "image": IMAGE},
    }


def test_photo_files() -> None:
    assert photo_name(107, "Åke", "Äyräs-Öhman", "jpg") == "107-ake-ayras-ohman.jpg"
    assert photo_extension(b"\xff\xd8\xff\xe0") == "jpg"
    assert photo_extension(b"RIFF\x00\x00\x00\x00WEBPVP8 ") == "webp"
    assert photo_extension(b"<html>") is None
