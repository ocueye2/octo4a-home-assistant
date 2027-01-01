"""Octo4a (OctoPrint) custom integration.

Direct HTTP API polling -- no discovery plugin or MQTT broker needed.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_API_KEY, CONF_HOST, CONF_PATH, CONF_PORT, CONF_SSL, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api import OctoPrintClient
from .coordinator import Octo4aCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.BUTTON, Platform.CAMERA]


@dataclass
class Octo4aRuntimeData:
    client: OctoPrintClient
    coordinator: Octo4aCoordinator


type Octo4aConfigEntry = ConfigEntry[Octo4aRuntimeData]


async def async_setup_entry(hass: HomeAssistant, entry: Octo4aConfigEntry) -> bool:
    client = OctoPrintClient(
        session=async_get_clientsession(hass),
        host=entry.data[CONF_HOST],
        port=entry.data[CONF_PORT],
        api_key=entry.data[CONF_API_KEY],
        ssl=entry.data.get(CONF_SSL, False),
        path=entry.data.get(CONF_PATH, "/"),
    )
    coordinator = Octo4aCoordinator(hass, client)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = Octo4aRuntimeData(client=client, coordinator=coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: Octo4aConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
