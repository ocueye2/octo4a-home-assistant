"""Minimal OctoPrint HTTP API client.

Talks straight to the REST API with an API/application key. No
discovery plugin, no UPnP UUID, no MQTT broker required -- which is
the whole point for octo4a, where discovery may be unavailable.
"""

from __future__ import annotations

import asyncio
from typing import Any

import aiohttp

from .models import PrinterData, parse_state

_TIMEOUT = aiohttp.ClientTimeout(total=15)


class OctoPrintError(Exception):
    """Base error."""


class OctoPrintAuthError(OctoPrintError):
    """API key rejected (401/403)."""


class OctoPrintConnectionError(OctoPrintError):
    """Could not reach OctoPrint."""


class OctoPrintConflictError(OctoPrintError):
    """409: printer/job state does not allow the command."""


class OctoPrintClient:
    """Async client for one OctoPrint instance."""

    def __init__(
        self,
        session: aiohttp.ClientSession,
        host: str,
        port: int,
        api_key: str,
        ssl: bool = False,
        path: str = "/",
    ) -> None:
        self._session = session
        self.host = host
        self.port = port
        self._api_key = api_key
        scheme = "https" if ssl else "http"
        clean_path = "/" + path.strip("/") + "/" if path.strip("/") else "/"
        self.base_url = f"{scheme}://{host}:{port}{clean_path}"

    @property
    def _headers(self) -> dict[str, str]:
        return {"X-Api-Key": self._api_key}

    def _url(self, endpoint: str) -> str:
        return self.base_url + endpoint.lstrip("/")

    async def _request_json(
        self, method: str, endpoint: str, **kwargs: Any
    ) -> dict[str, Any]:
        try:
            async with self._session.request(
                method,
                self._url(endpoint),
                headers=self._headers,
                timeout=_TIMEOUT,
                **kwargs,
            ) as resp:
                if resp.status in (401, 403):
                    raise OctoPrintAuthError(f"OctoPrint rejected the API key ({resp.status})")
                if resp.status == 409:
                    raise OctoPrintConflictError(
                        "OctoPrint returned 409: printer not operational or "
                        "job state does not allow this command"
                    )
                if resp.status >= 400:
                    raise OctoPrintError(f"OctoPrint {endpoint} returned {resp.status}")
                if resp.status == 204:
                    return {}
                data = await resp.json(content_type=None)
                return data if isinstance(data, dict) else {}
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise OctoPrintConnectionError(str(err)) from err

    async def async_validate(self) -> dict[str, Any]:
        """Check reachability + key. Returns /api/version payload."""
        version = await self._request_json("GET", "api/version")
        await self._request_json("GET", "api/job")
        return version

    async def async_get_data(self) -> PrinterData:
        """Fetch and normalize job/printer/settings."""
        job = await self._request_json("GET", "api/job")
        printer: dict[str, Any] | None
        try:
            printer = await self._request_json("GET", "api/printer")
        except OctoPrintConflictError:
            printer = None  # printer not connected to OctoPrint
        settings: dict[str, Any] | None
        try:
            settings = await self._request_json("GET", "api/settings")
        except OctoPrintError:
            settings = None  # webcam URLs fall back to defaults
        return parse_state(job, printer, settings, self.base_url)

    async def async_job_command(self, command: str, action: str | None = None) -> None:
        """POST /api/job -- start, cancel, pause (action pause/resume/toggle)."""
        payload: dict[str, Any] = {"command": command}
        if action:
            payload["action"] = action
        await self._request_json("POST", "api/job", json=payload)

    async def async_snapshot(self, snapshot_url: str) -> bytes | None:
        """Fetch one camera snapshot image."""
        try:
            async with self._session.get(
                snapshot_url, headers=self._headers, timeout=_TIMEOUT
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.read()
        except (aiohttp.ClientError, asyncio.TimeoutError):
            return None
