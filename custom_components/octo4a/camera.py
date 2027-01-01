"""Camera for Octo4a, from OctoPrint's webcam settings."""

from __future__ import annotations

from homeassistant.components.camera import Camera, CameraEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import Octo4aConfigEntry
from .entity import Octo4aEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: Octo4aConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    async_add_entities([Octo4aCamera(entry.runtime_data.coordinator, entry)])


class Octo4aCamera(Octo4aEntity, Camera):
    """Snapshot + MJPEG stream from octo4a's camera."""

    _attr_name = "Camera"
    _attr_supported_features = CameraEntityFeature.STREAM

    def __init__(self, coordinator, entry) -> None:
        super().__init__(coordinator, entry, "camera")
        Camera.__init__(self)

    async def async_camera_image(
        self, width: int | None = None, height: int | None = None
    ) -> bytes | None:
        data = self.coordinator.data
        if data is None or not data.snapshot_url:
            return None
        return await self.coordinator.client.async_snapshot(data.snapshot_url)

    async def stream_source(self) -> str | None:
        data = self.coordinator.data
        return data.stream_url if data else None
