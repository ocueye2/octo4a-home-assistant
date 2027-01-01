"""Data update coordinator for Octo4a."""

from __future__ import annotations

from datetime import timedelta
import logging

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import OctoPrintAuthError, OctoPrintClient, OctoPrintError
from .const import DOMAIN, SCAN_INTERVAL_SECONDS
from .models import PrinterData

_LOGGER = logging.getLogger(__name__)


class Octo4aCoordinator(DataUpdateCoordinator[PrinterData]):
    """Polls OctoPrint's HTTP API."""

    def __init__(self, hass: HomeAssistant, client: OctoPrintClient) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL_SECONDS),
        )
        self.client = client

    async def _async_update_data(self) -> PrinterData:
        try:
            return await self.client.async_get_data()
        except OctoPrintAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except OctoPrintError as err:
            raise UpdateFailed(str(err)) from err
