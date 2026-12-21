"""Config flow of the Riihimäki integration."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)
import voluptuous as vol

from .const import (
    BODIES,
    CONF_BODIES,
    CONF_KEYWORDS,
    CONF_LIVE,
    CONF_SCAN_INTERVAL,
    CONF_YOUTUBE_API_KEY,
    COUNCIL,
    DEFAULT_BODIES,
    DEFAULT_SCAN_MINUTES,
    DOMAIN,
    MAX_SCAN_MINUTES,
    MIN_SCAN_MINUTES,
    NAME,
)
from .coordinator import RiihimakiConfigEntry, parse_keywords
from .ktweb import KtwebClient, KtwebError
from .model import MINUTES


def _schema(current: dict[str, Any]) -> vol.Schema:
    keywords = parse_keywords(current.get(CONF_KEYWORDS))
    return vol.Schema(
        {
            vol.Required(
                CONF_BODIES, default=list(current.get(CONF_BODIES, DEFAULT_BODIES))
            ): SelectSelector(
                SelectSelectorConfig(
                    options=[SelectOptionDict(value=k, label=v) for k, v in BODIES.items()],
                    multiple=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Optional(CONF_KEYWORDS, default=", ".join(keywords)): TextSelector(
                TextSelectorConfig(multiline=True)
            ),
            vol.Required(CONF_LIVE, default=bool(current.get(CONF_LIVE, True))): BooleanSelector(),
            vol.Required(
                CONF_SCAN_INTERVAL,
                default=int(current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_MINUTES)),
            ): NumberSelector(
                NumberSelectorConfig(
                    min=MIN_SCAN_MINUTES,
                    max=MAX_SCAN_MINUTES,
                    step=15,
                    unit_of_measurement="min",
                    mode=NumberSelectorMode.BOX,
                )
            ),
            vol.Optional(
                CONF_YOUTUBE_API_KEY,
                description={"suggested_value": current.get(CONF_YOUTUBE_API_KEY, "")},
            ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
        }
    )


def _clean(user_input: dict[str, Any]) -> dict[str, Any]:
    bodies = [str(b) for b in user_input.get(CONF_BODIES, []) if str(b) in BODIES]
    minutes = int(user_input.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_MINUTES))
    return {
        CONF_BODIES: bodies or [COUNCIL],
        CONF_KEYWORDS: parse_keywords(user_input.get(CONF_KEYWORDS)),
        CONF_LIVE: bool(user_input.get(CONF_LIVE, True)),
        CONF_SCAN_INTERVAL: min(max(minutes, MIN_SCAN_MINUTES), MAX_SCAN_MINUTES),
        CONF_YOUTUBE_API_KEY: str(user_input.get(CONF_YOUTUBE_API_KEY) or "").strip(),
    }


async def _can_connect(flow: ConfigFlow | OptionsFlow) -> bool:
    client = KtwebClient(flow.hass, async_get_clientsession(flow.hass))
    try:
        await client.async_feed(MINUTES, COUNCIL)
    except KtwebError:
        return False
    return True


class RiihimakiConfigFlow(ConfigFlow, domain=DOMAIN):
    """Set up the Riihimäki integration."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        errors: dict[str, str] = {}
        if user_input is not None:
            if await _can_connect(self):
                return self.async_create_entry(title=NAME, data={}, options=_clean(user_input))
            errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input or {}), errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Change the settings; entity ids stay the same."""
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            if await _can_connect(self):
                # The entry's update listener reloads it with the new options.
                self.hass.config_entries.async_update_entry(entry, options=_clean(user_input))
                return self.async_abort(reason="reconfigure_successful")
            errors["base"] = "cannot_connect"
        return self.async_show_form(
            step_id="reconfigure",
            data_schema=_schema(user_input or dict(entry.options)),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: RiihimakiConfigEntry) -> OptionsFlow:
        return RiihimakiOptionsFlow()


class RiihimakiOptionsFlow(OptionsFlow):
    """Change the followed bodies, keywords and live tracking."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(data=_clean(user_input))
        return self.async_show_form(
            step_id="init", data_schema=_schema(dict(self.config_entry.options))
        )
