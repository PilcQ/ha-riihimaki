"""The shipped automation blueprints are valid and react to the integration's events."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from freezegun.api import FrozenDateTimeFactory
from homeassistant.components.automation.config import (
    AUTOMATION_BLUEPRINT_SCHEMA,
    PLATFORM_SCHEMA,
)
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.setup import async_setup_component
from homeassistant.util.yaml import load_yaml
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
    async_fire_time_changed,
)
from pytest_homeassistant_custom_component.test_util.aiohttp import AiohttpClientMocker

from .conftest import register_sources

BLUEPRINTS = sorted(
    (Path(__file__).parent.parent / "blueprints" / "automation" / "riihimaki").glob("*.yaml")
)


def test_all_blueprints() -> None:
    assert [p.stem for p in BLUEPRINTS] == [
        "keyword_match",
        "live_broadcast",
        "meeting_reminder",
        "new_agenda",
    ]


@pytest.mark.parametrize("path", BLUEPRINTS, ids=lambda p: p.stem)
async def test_blueprint_is_valid(hass: HomeAssistant, path: Path) -> None:
    blueprint = Blueprint(
        load_yaml(path), expected_domain="automation", schema=AUTOMATION_BLUEPRINT_SCHEMA
    )
    assert blueprint.metadata["source_url"].endswith(
        f"/blueprints/automation/riihimaki/{path.name}"
    )
    assert blueprint.metadata["author"] == "PilcQ"
    config = BlueprintInputs(
        blueprint, {"use_blueprint": {"path": path.name, "input": {"notify_device": "abc"}}}
    )
    config.validate()
    automation = PLATFORM_SCHEMA(dict(config.async_substitute()))
    trigger = automation["triggers"][0]
    if path.stem == "meeting_reminder":
        assert trigger["entity_id"] == "calendar.riihimaki_meetings"
    else:
        assert trigger["event_type"].startswith("riihimaki_")
    assert automation["actions"][0]["domain"] == "mobile_app"


def _condition(name: str) -> str:
    return load_yaml(BLUEPRINTS[0].parent / name)["conditions"][0]["value_template"]


async def test_agenda_filter(hass: HomeAssistant) -> None:
    source = _condition("new_agenda.yaml")
    event = {"kind": "agenda", "body": "Kaupunginvaltuusto"}
    render = lambda kinds, bodies, data: Template(source, hass).async_render(  # noqa: E731
        {"trigger": {"event": {"data": data}}, "kinds": kinds, "bodies": bodies}
    )
    assert render(["agenda"], ["Kaupunginvaltuusto"], event) is True
    assert render(["agenda"], [], {**event, "body": "Tekninen lautakunta"}) is True
    assert (
        render(["agenda"], ["Kaupunginvaltuusto"], {**event, "body": "Tekninen lautakunta"})
        is False
    )
    assert render(["minutes"], [], event) is False


async def test_live_filter(hass: HomeAssistant) -> None:
    source = _condition("live_broadcast.yaml")
    render = lambda only, council: Template(source, hass).async_render(  # noqa: E731
        {"trigger": {"event": {"data": {"council": council}}}, "council_only": only}
    )
    assert render(True, True) is True
    assert render(True, False) is False
    assert render(False, False) is True


async def test_agenda_message(hass: HomeAssistant) -> None:
    await hass.config.async_set_time_zone("Europe/Helsinki")
    action = load_yaml(BLUEPRINTS[0].parent / "new_agenda.yaml")["actions"][0]
    data = {
        "kind": "agenda",
        "body": "Kaupunginvaltuusto",
        "number": "1/2027",
        "start": "2027-02-01T18:00:00+02:00",
        "items": ["Uramon koulu", "Asemakaava", "Aloite", "Aikataulu", "Viides"],
    }
    variables = {"trigger": {"event": {"data": data}}, "time_format": "%-d.%-m.%Y %H.%M"}
    title = Template(str(action["title"]), hass).async_render(variables)
    message = Template(str(action["message"]), hass).async_render(variables)
    assert title.split() == ["Kaupunginvaltuusto:", "esityslista", "1/2027"]
    assert message.strip().startswith("1.2.2027 18.00:")
    assert "Viides" not in message


@pytest.mark.freeze_time("2027-02-01 14:20:00+00:00")
@pytest.mark.parametrize(
    ("agenda", "bodies", "expected"),
    [
        (True, ["Kaupunginvaltuusto"], "Kaupunginvaltuusto 1/2027|agenda"),
        (False, [], "Kaupunginvaltuusto|calendar"),
        (True, ["Tekninen lautakunta"], None),
    ],
)
async def test_meeting_reminder(
    hass: HomeAssistant,
    entry: MockConfigEntry,
    aioclient_mock: AiohttpClientMocker,
    freezer: FrozenDateTimeFactory,
    agenda: bool,
    bodies: list[str],
    expected: str | None,
) -> None:
    """The reminder comes once, an hour before the meeting at 18.00 (16.00 UTC)."""
    await hass.config.async_set_time_zone("Europe/Helsinki")
    register_sources(aioclient_mock, council_agenda=agenda)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done(wait_background_tasks=True)

    blueprint = Blueprint(
        load_yaml(BLUEPRINTS[0].parent / "meeting_reminder.yaml"),
        expected_domain="automation",
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
    )
    inputs = {"notify_device": "abc", "bodies": bodies}
    config = BlueprintInputs(
        blueprint, {"use_blueprint": {"path": "meeting_reminder.yaml", "input": inputs}}
    ).async_substitute()
    # The same texts in an event instead of a notification to a phone.
    notify = config["actions"][0]
    fields = {"title": notify["title"], "message": notify["message"], **notify["data"]}
    config["actions"] = [{"event": "test_reminder", "event_data": fields}]
    assert await async_setup_component(hass, "automation", {"automation": {**config, "alias": "x"}})
    await hass.async_block_till_done()
    reminders = async_capture_events(hass, "test_reminder")

    async def until(minutes: int) -> None:
        for _ in range(minutes // 5):
            freezer.tick(timedelta(minutes=5))
            async_fire_time_changed(hass)
            await hass.async_block_till_done(wait_background_tasks=True)

    await until(35)  # 16.55
    assert not reminders
    await until(180)
    await hass.services.async_call(
        "automation", "turn_off", {"entity_id": "automation.x"}, blocking=True
    )
    if expected is None:
        assert not reminders
        return
    assert len(reminders) == 1
    title, target = expected.split("|")
    data = reminders[0].data
    assert data["title"] == title
    assert "1.2.2027 18.00" in data["message"]
    if target == "agenda":
        assert data["url"].endswith("epj_asil_tweb.htm?bid=9800")
        assert "napauttamalla" in data["message"]
    else:
        assert data["url"] == "/calendar"
        assert "ei ole vielä julkaistu" in data["message"]
