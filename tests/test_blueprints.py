"""The shipped automation blueprints are valid and react to the integration's events."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.automation.config import (
    AUTOMATION_BLUEPRINT_SCHEMA,
    PLATFORM_SCHEMA,
)
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.core import HomeAssistant
from homeassistant.helpers.template import Template
from homeassistant.util.yaml import load_yaml
import pytest

BLUEPRINTS = sorted(
    (Path(__file__).parent.parent / "blueprints" / "automation" / "riihimaki").glob("*.yaml")
)


def test_three_blueprints() -> None:
    assert [p.stem for p in BLUEPRINTS] == ["keyword_match", "live_broadcast", "new_agenda"]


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
    assert automation["triggers"][0]["event_type"].startswith("riihimaki_")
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
