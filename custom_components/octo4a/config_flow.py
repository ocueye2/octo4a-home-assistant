"""Config flow for Octo4a -- host + API key, no discovery required."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_NAME, CONF_PATH, CONF_PORT, CONF_SSL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .api import OctoPrintAuthError, OctoPrintClient, OctoPrintConnectionError, OctoPrintError
from .const import DEFAULT_NAME, DEFAULT_PATH, DEFAULT_PORT, DOMAIN

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): vol.All(
            vol.Coerce(int), vol.Range(min=1, max=65535)
        ),
        vol.Required(CONF_API_KEY): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
        vol.Optional(CONF_PATH, default=DEFAULT_PATH): str,
        vol.Optional(CONF_SSL, default=False): bool,
    }
)


class Octo4aConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Octo4a."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            # Tolerate pasting a full URL into the host field.
            for prefix in ("http://", "https://"):
                if host.lower().startswith(prefix):
                    host = host[len(prefix):]
            host = host.split("/")[0].split(":")[0]
            user_input[CONF_HOST] = host

            client = OctoPrintClient(
                session=async_get_clientsession(self.hass),
                host=host,
                port=user_input[CONF_PORT],
                api_key=user_input[CONF_API_KEY].strip(),
                ssl=user_input.get(CONF_SSL, False),
                path=user_input.get(CONF_PATH, DEFAULT_PATH),
            )
            try:
                await client.async_validate()
            except OctoPrintAuthError:
                errors["base"] = "invalid_auth"
            except OctoPrintConnectionError:
                errors["base"] = "cannot_connect"
            except OctoPrintError:
                errors["base"] = "unknown"
            else:
                unique_id = f"{host}:{user_input[CONF_PORT]}{user_input.get(CONF_PATH, DEFAULT_PATH)}"
                await self.async_set_unique_id(unique_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=user_input[CONF_NAME], data=user_input
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_SCHEMA, errors=errors
        )
