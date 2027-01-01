"""Pure parsing helpers for OctoPrint HTTP API payloads.

Kept free of Home Assistant imports so the logic can be unit tested
without a Home Assistant install.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any
from urllib.parse import urljoin, urlparse, urlunparse


@dataclass
class PrinterData:
    """Normalized state from /api/job + /api/printer + /api/settings."""

    state: str = "Unknown"
    operational: bool = False
    printing: bool = False
    paused: bool = False
    error: bool = False
    ready: bool = False
    current_file: str | None = None
    progress_percent: float | None = None
    print_time_seconds: int | None = None
    time_remaining_seconds: int | None = None
    estimated_finish: datetime | None = None
    nozzle_temp: float | None = None
    nozzle_target: float | None = None
    bed_temp: float | None = None
    bed_target: float | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None
    raw_job: dict[str, Any] = field(default_factory=dict)
    raw_printer: dict[str, Any] | None = None


def _num(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _int(value: Any) -> int | None:
    num = _num(value)
    return int(num) if num is not None else None


def normalize_completion(value: Any) -> float | None:
    """OctoPrint reports completion as a 0-1 fraction in its examples.

    Some versions/clients surface it as a 0-100 percentage instead, so
    accept both: values <= 1 are treated as fractions.
    """
    num = _num(value)
    if num is None:
        return None
    if num <= 1.0:
        num *= 100.0
    return round(max(0.0, min(100.0, num)), 1)


def resolve_webcam_url(base_url: str, url: str | None) -> str | None:
    """Resolve a webcam URL against the OctoPrint base URL.

    OctoPrint configs often contain localhost snapshot URLs (the camera
    server runs on the same device); rewrite those to the configured
    host so Home Assistant can actually reach them.
    """
    if not url:
        return None
    absolute = urljoin(base_url if base_url.endswith("/") else base_url + "/", url)
    parsed = urlparse(absolute)
    if parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        base = urlparse(base_url)
        netloc = base.hostname or ""
        if parsed.port:
            netloc = f"{netloc}:{parsed.port}"
        absolute = urlunparse(parsed._replace(netloc=netloc))
    return absolute


def extract_webcam_urls(
    settings: dict[str, Any] | None, base_url: str
) -> tuple[str | None, str | None]:
    """Pull snapshot/stream URLs out of /api/settings, both old and new shapes."""
    snapshot = stream = None
    webcam = (settings or {}).get("webcam") or {}
    if isinstance(webcam, dict):
        snapshot = webcam.get("snapshotUrl")
        stream = webcam.get("streamUrl")
        # OctoPrint 1.9+ multi-webcam shape.
        cams = webcam.get("webcams")
        if isinstance(cams, list) and cams:
            default_name = webcam.get("defaultWebcam")
            chosen = next(
                (c for c in cams if isinstance(c, dict) and c.get("name") == default_name),
                cams[0],
            )
            if isinstance(chosen, dict):
                snapshot = snapshot or chosen.get("snapshotUrl")
                stream = stream or chosen.get("streamUrl")
    if not snapshot:
        snapshot = "/webcam/?action=snapshot"
    if not stream:
        stream = "/webcam/?action=stream"
    return (
        resolve_webcam_url(base_url, snapshot),
        resolve_webcam_url(base_url, stream),
    )


def parse_state(
    job: dict[str, Any] | None,
    printer: dict[str, Any] | None,
    settings: dict[str, Any] | None,
    base_url: str,
    now: datetime | None = None,
) -> PrinterData:
    """Normalize OctoPrint payloads into PrinterData."""
    now = now or datetime.now(timezone.utc)
    job = job or {}
    data = PrinterData(raw_job=job, raw_printer=printer)

    data.state = str(job.get("state") or "Unknown")

    job_info = job.get("job") or {}
    file_info = job_info.get("file") or {}
    name = file_info.get("display") or file_info.get("name") or file_info.get("path")
    if name:
        data.current_file = str(name).rsplit("/", 1)[-1]

    progress = job.get("progress") or {}
    data.progress_percent = normalize_completion(progress.get("completion"))
    data.print_time_seconds = _int(progress.get("printTime"))
    data.time_remaining_seconds = _int(progress.get("printTimeLeft"))

    if printer:
        state = printer.get("state") or {}
        flags = state.get("flags") or {}
        data.operational = bool(flags.get("operational"))
        data.printing = bool(flags.get("printing"))
        data.paused = bool(flags.get("paused"))
        data.error = bool(flags.get("error") or flags.get("closedOrError"))
        data.ready = bool(flags.get("ready"))
        if state.get("text"):
            data.state = str(state["text"])

        temps = printer.get("temperature") or {}
        tool0 = temps.get("tool0") or {}
        bed = temps.get("bed") or {}
        data.nozzle_temp = _num(tool0.get("actual"))
        data.nozzle_target = _num(tool0.get("target"))
        data.bed_temp = _num(bed.get("actual"))
        data.bed_target = _num(bed.get("target"))
    else:
        # /api/printer returns 409 when the printer is not connected.
        lowered = data.state.lower()
        data.printing = "printing" in lowered
        data.paused = "paused" in lowered
        data.error = "error" in lowered or "offline" in lowered

    if data.printing and not data.paused and data.time_remaining_seconds is not None:
        data.estimated_finish = now + timedelta(seconds=data.time_remaining_seconds)

    data.snapshot_url, data.stream_url = extract_webcam_urls(settings, base_url)
    return data
