"""Base entity for Octo4a."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import Octo4aCoordinator


class Octo4aEntity(CoordinatorEntity[Octo4aCoordinator]):
    """Common device info + unique ID handling."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: Octo4aCoordinator, entry, key: str) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="OctoPrint (octo4a)",
            model="3D printer",
            configuration_url=coordinator.client.base_url,
        )
