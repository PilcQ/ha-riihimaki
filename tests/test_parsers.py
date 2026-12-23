"""Parsers, run directly on the saved pages."""

from __future__ import annotations

from datetime import datetime

import pytest

from custom_components.riihimaki.broadcast import (
    BroadcastError,
    is_council,
    parse_api_live,
    parse_live_page,
    parse_recordings,
)
from custom_components.riihimaki.election import councillor_result, load_election
from custom_components.riihimaki.interests import (
    DEFAULT_LIST,
    councillor_key,
    list_from_page,
    name_key,
    parse_register,
    person_url,
)
from custom_components.riihimaki.ktweb import (
    KtwebError,
    is_routine,
    parse_decision,
    parse_feed,
    parse_meeting_page,
    parse_title,
)
from custom_components.riihimaki.schedule import (
    TZ,
    council_state,
    merge_starts,
    next_meeting,
    parse_city_page,
    party_key,
    season,
    seats,
    session_period,
)

from .conftest import decision_page, fixture_bytes


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=TZ)


def test_feed_of_minutes() -> None:
    entries = parse_feed(fixture_bytes("ktweb_pk_rss_250.xml"))
    assert len(entries) >= 9
    first = entries[0]
    assert first.bid == "9744"
    assert first.body == "Kaupunginvaltuusto"
    assert first.number == "8/2026"
    assert first.start == at("2026-12-07T18:00")
    assert first.url == "https://kunta2.riihimaki.fi/ktwebscr/pk_asil_tweb.htm?bid=9744"
    assert entries == sorted(entries, key=lambda e: e.start, reverse=True)


def test_feed_of_agendas_all_bodies() -> None:
    entries = parse_feed(fixture_bytes("ktweb_epj_rss_all.xml"))
    assert [(e.bid, e.body) for e in entries] == [("9721", "Vesihuoltoliikelaitoksen johtokunta")]
    assert parse_feed(fixture_bytes("ktweb_epj_rss_empty.xml")) == []


def test_feed_not_xml() -> None:
    with pytest.raises(KtwebError):
        parse_feed(b"<html>Request Rejected")


def test_title() -> None:
    assert parse_title("Kaupunginhallitus: 21/2026 14.12.2026 17:05") == (
        "Kaupunginhallitus",
        "21/2026",
        at("2026-12-14T17:05"),
    )
    assert parse_title("Jotain muuta") == ("Jotain muuta", None, None)


def test_minutes_page() -> None:
    page = parse_meeting_page(fixture_bytes("ktweb_pk_asil_9775.htm"))
    assert page.caption.startswith("Kokouksen tiedot: Kaupunginhallitus 21/2026")
    assert (
        page.document_url == "https://kunta2.riihimaki.fi/ktwebscr/fileshow?doctype=3&docid=608796"
    )
    # "Läsnäolijat" has no § number and is left out.
    assert page.items[0].number == "317"
    assert page.items[0].routine
    campus = next(i for i in page.items if i.number == "324")
    assert campus.title == (
        "Aiesopimus Hämeen Ammattikorkeakoulun ja Hyria koulutus Oy:n kampushankkeesta, "
        "sopimuksen jatkaminen"
    )
    assert campus.url.endswith("doctype=7&docid=607870")
    assert campus.pdf_url.endswith("doctype=3&docid=607870")
    assert campus.attachments == 1
    assert not campus.routine


def test_agenda_page() -> None:
    page = parse_meeting_page(fixture_bytes("ktweb_epj_asil_9721.htm"))
    assert "Esityslista 16.12.2026" in page.caption
    assert page.document_url.endswith("docid=606975")  # the agenda, not the draft minutes
    assert page.items[0].number == "50"


def test_page_without_table() -> None:
    with pytest.raises(KtwebError):
        parse_meeting_page(b"<html><body>Virhe</body></html>")


def test_decision() -> None:
    assert parse_decision(decision_page()) == {
        "decision": "Ehdotus hyväksyttiin.",
        "proposal": "Kaupunginvaltuusto päättää:\n1. hyväksyä testin.",
    }  # the city board's earlier decision and vote are not the council's


def test_decision_votes() -> None:
    page = decision_page(
        decision="P&amp;auml;&amp;auml;tettiin.",
        handling="Suoritetussa äänestyksessä annettiin 24 jaa-ääntä, 18 ei-ääntä ja "
        "1 tyhjä ääni.<br />"
        "Suoritetussa äänestyksessä annettiin 24 jaa-ääntä ja 19 ei-ääntä.",
    )
    result = parse_decision(page)
    assert result["decision"] == "Päätettiin."
    assert result["votes"] == [
        {"yes": 24, "no": 18, "blank": 1},
        {"yes": 24, "no": 19, "blank": 0},
    ]


def test_decision_long_or_missing() -> None:
    result = parse_decision(decision_page(proposal="sana " * 1000))
    assert len(result["proposal"]) <= 1500
    assert result["proposal"].endswith("sana…")
    assert parse_decision("<h1>Kunnallisvalitus</h1><p>Päätökseen</p>".encode("cp1252")) == {}
    assert parse_decision(b"") == {}


def test_routine() -> None:
    assert is_routine("Kokouksen laillisuus ja päätösvaltaisuus")
    assert not is_routine("Asemakaavan muutos, Peltosaari")


def test_city_page() -> None:
    city = parse_city_page(fixture_bytes("city_council.html"))
    starts = [m.start for m in city.schedule]
    assert at("2027-02-01T18:00") in starts
    # The budget meeting starts at 14, seminars and info sessions are left out.
    assert at("2027-11-15T14:00") in starts
    assert not any(m.start.date().isoformat() == "2027-04-02" for m in city.schedule)
    assert not any(m.start.date().isoformat() == "2027-03-15" for m in city.schedule)
    reserve = next(m for m in city.schedule if m.start.date().isoformat() == "2027-10-11")
    assert reserve.tentative
    assert city.term == "1.6.2025–31.5.2029"
    assert len(city.councillors) == 43
    assert seats(city.councillors) == {
        "SDP": 14,
        "KOK": 11,
        "VAS": 7,
        "VIHR": 3,
        "PS": 3,
        "KD": 3,
        "KESK": 2,
    }
    chair = next(c for c in city.councillors if c.role == "puheenjohtaja")
    assert chair.name == "Bitter Riku"
    # "(at)" becomes "@"; two councillors have no address on the page.
    assert chair.email == "riku.bitter@example.fi"
    assert sum(1 for c in city.councillors if c.email is None) == 2
    assert all("@" in c.email for c in city.councillors if c.email)


def test_party_key() -> None:
    assert party_key("Kok.") == "KOK"
    assert party_key("Keskusta (sit.)") == "KESK"
    assert party_key("Uusi") == "UUSI"


def test_states() -> None:
    city = parse_city_page(fixture_bytes("city_council.html"))
    starts = [m.start for m in city.schedule if not m.tentative]
    assert council_state(starts, at("2026-12-21T12:00"), False) == "christmas_break"
    assert council_state(starts, at("2027-01-20T12:00"), False) == "christmas_break"
    assert council_state(starts, at("2027-02-01T12:00"), False) == "meeting_today"
    assert council_state(starts, at("2027-02-01T19:00"), True) == "live"
    assert council_state(starts, at("2027-03-01T12:00"), False) == "session"
    assert council_state(starts, at("2027-06-20T12:00"), False) == "summer_break"
    assert council_state(starts, at("2027-08-20T12:00"), False) == "summer_break"
    assert council_state(starts, at("2027-09-10T12:00"), False) == "session"
    assert next_meeting(starts, at("2027-02-01T20:00")) == at("2027-02-01T18:00")
    assert next_meeting(starts, at("2028-01-01T12:00")) is None


def test_merge_starts() -> None:
    merged = merge_starts([at("2027-02-01T18:00")], [at("2027-02-01T18:30")])
    assert merged == [at("2027-02-01T18:30")]


def test_seasons() -> None:
    assert season(at("2026-12-21T12:00").date()) == "winter"
    assert season(at("2027-04-01T12:00").date()) == "spring"
    assert season(at("2027-07-01T12:00").date()) == "summer"
    assert season(at("2027-10-01T12:00").date()) == "autumn"
    assert session_period(at("2027-03-01T12:00").date()) == "spring"
    assert session_period(at("2027-09-01T12:00").date()) == "autumn"


def test_recordings() -> None:
    videos = parse_recordings(fixture_bytes("youtube_feed.xml"))
    assert videos[0].title == "Tasavallan presidentin vierailu 9.12.2026"
    council = [v for v in videos if is_council(v.title)]
    assert council[0].title == "Valtuusto 7.12.2026"
    assert council[0].url == "https://www.youtube.com/watch?v=CwEYeRcVdBU"
    assert council[0].thumbnail.startswith("https://i")
    assert council[0].embed_url == "https://www.youtube-nocookie.com/embed/CwEYeRcVdBU"
    with pytest.raises(BroadcastError):
        parse_recordings(b"not xml")


def test_live_page() -> None:
    off = parse_live_page(fixture_bytes("youtube_live_off.html"))
    assert not off.live and off.video is None
    on = parse_live_page(fixture_bytes("youtube_live_on.html"))
    assert on.live and on.video.video_id == "LiVeVidEo01"
    assert on.video.title == "Valtuusto 1.2.2027"
    upcoming = parse_live_page(fixture_bytes("youtube_live_upcoming.html"))
    assert not upcoming.live and upcoming.upcoming
    with pytest.raises(BroadcastError):
        parse_live_page(b"<html>consent</html>")


def test_api_live() -> None:
    status = parse_api_live(
        {
            "items": [
                {"id": {"videoId": "abcdefghijk"}, "snippet": {"title": "Valtuusto &amp; info"}}
            ]
        }
    )
    assert status.live and status.video.title == "Valtuusto & info"
    assert not parse_api_live({"items": []}).live


def _register(lang: str = "fi"):
    return parse_register(
        fixture_bytes("interests_entities.json"), fixture_bytes("interests_users.json"), lang
    )


def test_register_only_approved_declarations() -> None:
    people = _register()
    # Kaisa's declaration is still in progress and Riku has nothing to declare.
    assert set(people) == {"testinen teemu", "viranhaltija ville"}
    teemu = people["testinen teemu"]
    assert teemu.uuid == "00000000-0000-4000-8000-000000000001"
    assert teemu.count == 3
    assert [g.category for g in teemu.groups] == [
        "Johtotehtävät ja luottamustoimet",
        "Merkittävä varallisuus",
        "Muu sidonnaisuus",
    ]
    position = teemu.groups[0].items[0]
    # Organisation first, drop-down texts, check box as its label, no business id.
    assert position.startswith("Esimerkki Oy — Hallituksen puheenjohtaja")
    assert "Kunnan/kuntayhtymän nimeämänä edustajana" in position
    assert "1234567-8" not in str(people)
    # A secret declaration and the city's own positions are not shown.
    assert "Salainen" not in str(people)
    assert "Kaupunginvaltuusto" not in str(people)


def test_register_swedish_texts() -> None:
    assert _register("sv")["testinen teemu"].groups[0].category == (
        "Ledningsuppdrag och förtroendeuppdrag"
    )


def test_register_matches_council_names() -> None:
    assert councillor_key("Testinen Teemu") == name_key("Testinen", "Teemu Testi")
    assert councillor_key("Bitter Riku") == "bitter riku"
    assert councillor_key("Nieminen-Virtanen Anna") == name_key("Nieminen-Virtanen", "Anna")
    assert councillor_key("Af Forselles Carl") == name_key("af Forselles", "Carl Johan")


def test_register_list_from_city_page() -> None:
    city = parse_city_page(fixture_bytes("city_council.html"))
    assert city.register_list == DEFAULT_LIST
    assert list_from_page("<p>no register</p>") is None
    assert person_url(DEFAULT_LIST, "u1").endswith(f"/shared/list/{DEFAULT_LIST}/user/u1")


def test_election_results_bundled() -> None:
    election = load_election()
    assert election["election"] == "KV-2025"
    assert len(election["people"]) == 86  # 43 elected and 43 deputies
    city = parse_city_page(fixture_bytes("city_council.html"))
    results = {c.name: councillor_result(election, c.name, c.party) for c in city.councillors}
    assert all(results.values())
    bitter = results["Bitter Riku"]
    assert (bitter["number"], bitter["votes"], bitter["comparative"]) == (22, 279, 2872.0)
    assert bitter["profession"] == "DI, projektijohtaja"
    # Name changed after the election: matched by the first part, within the party.
    assert results["Nurmi-Laitinen Silja"]["number"] == 132
    assert councillor_result(election, "Nurmi-Laitinen Silja", "KOK") is None
    assert councillor_result(election, "Tuntematon Henkilö") is None
    assert councillor_result(None, "Bitter Riku") is None
