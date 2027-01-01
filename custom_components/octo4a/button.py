"""Buttons for Octo4a: start, pause, resume, cancel."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Octo4aConfigEntry
from .api import OctoPrintError
from .entity import Octo4aEntity
from .models import PrinterData


@dataclass(frozen=True, kw_only=True)
class Octo4aButtonDescription(ButtonEntityDescription):
    command: str
    action: str | None = None
    available_fn: Callable[[PrinterData], bool]


BUTTONS: tuple[Octo4aButtonDescription, ...] = (
    Octo4aButtonDescription(
        key="start_print", name="Start print", icon="mdi:play",
        command="start",
        available_fn=lambda d: d.operational and not d.printing and not d.paused and bool(d.current_file),
    ),
    Octo4aButtonDescription(
        key="pause_print", name="Pause print", icon="mdi:pause",
        command="pause", action="pause",
        available_fn=lambda d: d.printing and not d.paused,
    ),
    Octo4aButtonDescription(
        key="resume_print", name="Resume print", icon="mdi:play-pause",
        command="pause", action="resume",
        available_fn=lambda d: d.paused,
    ),
    Octo4aButtonDescription(
        key="cancel_print", name="Cancel print", icon="mdi:stop",
        command="cancel",
        available_fn=lambda d: d.printing or d.paused,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant, entry: Octo4aConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        Octo4aButton(coordinator, entry, description) for description in BUTTONS
    )


class Octo4aButton(Octo4aEntity, ButtonEntity):
    entity_description: Octo4aButtonDescription

    def __init__(self, coordinator, entry, description: Octo4aButtonDescription) -> None:
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def available(self) -> bool:
        if not super().available or self.coordinator.data is None:
            return False
        return self.entity_description.available_fn(self.coordinator.data)

    async def async_press(self) -> None:
        try:
            await self.coordinator.client.async_job_command(
                self.entity_description.command, self.entity_description.action
            )
        except OctoPrintError as err:
            raise HomeAssistantError(str(err)) from err
        await self.coordinator.async_request_refresh()
