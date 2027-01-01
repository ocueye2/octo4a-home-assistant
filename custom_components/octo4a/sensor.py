"""Sensors for Octo4a: state, file, progress, ETA, temperatures."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Octo4aConfigEntry
from .entity import Octo4aEntity
from .models import PrinterData


@dataclass(frozen=True, kw_only=True)
class Octo4aSensorDescription(SensorEntityDescription):
    value_fn: Callable[[PrinterData], Any]


SENSORS: tuple[Octo4aSensorDescription, ...] = (
    Octo4aSensorDescription(
        key="state", name="Print status", icon="mdi:printer-3d",
        value_fn=lambda d: d.state,
    ),
    Octo4aSensorDescription(
        key="current_file", name="Current file", icon="mdi:file-outline",
        value_fn=lambda d: d.current_file,
    ),
    Octo4aSensorDescription(
        key="progress", name="Print progress", icon="mdi:progress-clock",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.progress_percent,
    ),
    Octo4aSensorDescription(
        key="estimated_finish", name="Estimated finish time",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda d: d.estimated_finish,
    ),
    Octo4aSensorDescription(
        key="time_remaining", name="Time remaining",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda d: d.time_remaining_seconds,
    ),
    Octo4aSensorDescription(
        key="print_time", name="Print time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda d: d.print_time_seconds,
    ),
    Octo4aSensorDescription(
        key="nozzle_temp", name="Nozzle temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.nozzle_temp,
    ),
    Octo4aSensorDescription(
        key="nozzle_target", name="Nozzle target temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.nozzle_target,
    ),
    Octo4aSensorDescription(
        key="bed_temp", name="Bed temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.bed_temp,
    ),
    Octo4aSensorDescription(
        key="bed_target", name="Bed target temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda d: d.bed_target,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: Octo4aConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        Octo4aSensor(coordinator, entry, description) for description in SENSORS
    )


class Octo4aSensor(Octo4aEntity, SensorEntity):
    entity_description: Octo4aSensorDescription

    def __init__(self, coordinator, entry, description: Octo4aSensorDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> Any:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
