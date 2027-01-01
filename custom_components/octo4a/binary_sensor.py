"""Binary sensors for Octo4a."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Octo4aConfigEntry
from .entity import Octo4aEntity
from .models import PrinterData


@dataclass(frozen=True, kw_only=True)
class Octo4aBinaryDescription(BinarySensorEntityDescription):
    value_fn: Callable[[PrinterData], bool]


BINARY_SENSORS: tuple[Octo4aBinaryDescription, ...] = (
    Octo4aBinaryDescription(
        key="printing", name="Printing", icon="mdi:printer-3d-nozzle",
        value_fn=lambda d: d.printing,
    ),
    Octo4aBinaryDescription(
        key="paused", name="Paused", icon="mdi:pause-circle-outline",
        value_fn=lambda d: d.paused,
    ),
    Octo4aBinaryDescription(
        key="operational", name="Printer connected",
        device_class=BinarySensorDeviceClass.CONNECTIVITY,
        value_fn=lambda d: d.operational,
    ),
    Octo4aBinaryDescription(
        key="error", name="Printer error",
        device_class=BinarySensorDeviceClass.PROBLEM,
        value_fn=lambda d: d.error,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: Octo4aConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        Octo4aBinarySensor(coordinator, entry, description)
        for description in BINARY_SENSORS
    )


class Octo4aBinarySensor(Octo4aEntity, BinarySensorEntity):
    entity_description: Octo4aBinaryDescription

    def __init__(self, coordinator, entry, description: Octo4aBinaryDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def is_on(self) -> bool:
        if self.coordinator.data is None:
            return False
        return self.entity_description.value_fn(self.coordinator.data)
