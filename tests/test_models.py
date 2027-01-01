"""Unit tests for the pure parsing logic in models.py."""

import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

MODELS = (
    Path(__file__).parent.parent
    / "custom_components"
    / "octo4a"
    / "models.py"
)
spec = importlib.util.spec_from_file_location("octo4a_models", MODELS)
models = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = models
spec.loader.exec_module(models)

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=timezone.utc)
BASE = "http://192.168.1.50:5000/"

JOB_PRINTING = {
    "job": {"file": {"name": "benchy.gcode", "display": "Benchy.gcode"}},
    "progress": {"completion": 0.2298, "printTime": 276, "printTimeLeft": 912},
    "state": "Printing",
}
PRINTER_PRINTING = {
    "temperature": {
        "tool0": {"actual": 214.8, "target": 220.0},
        "bed": {"actual": 59.7, "target": 60.0},
    },
    "state": {
        "text": "Printing",
        "flags": {"operational": True, "printing": True, "paused": False,
                  "error": False, "ready": False},
    },
}
SETTINGS = {"webcam": {"snapshotUrl": "http://localhost:8080/?action=snapshot",
                        "streamUrl": "/webcam/?action=stream"}}


def test_printing_state():
    data = models.parse_state(JOB_PRINTING, PRINTER_PRINTING, SETTINGS, BASE, NOW)
    assert data.state == "Printing"
    assert data.printing and data.operational and not data.paused
    assert data.current_file == "Benchy.gcode"
    assert data.progress_percent == 23.0
    assert data.time_remaining_seconds == 912
    assert data.estimated_finish == NOW + timedelta(seconds=912)
    assert data.nozzle_temp == 214.8 and data.nozzle_target == 220.0
    assert data.bed_temp == 59.7 and data.bed_target == 60.0


def test_localhost_snapshot_rewritten_to_host():
    data = models.parse_state(JOB_PRINTING, PRINTER_PRINTING, SETTINGS, BASE, NOW)
    assert data.snapshot_url == "http://192.168.1.50:8080/?action=snapshot"
    assert data.stream_url == "http://192.168.1.50:5000/webcam/?action=stream"


def test_completion_as_percent():
    assert models.normalize_completion(45.5) == 45.5
    assert models.normalize_completion(0.455) == 45.5
    assert models.normalize_completion(None) is None


def test_paused_has_no_eta():
    printer = {"temperature": {}, "state": {"text": "Paused", "flags": {
        "operational": True, "printing": True, "paused": True}}}
    data = models.parse_state(JOB_PRINTING, printer, None, BASE, NOW)
    assert data.paused
    assert data.estimated_finish is None
    assert data.time_remaining_seconds == 912


def test_printer_disconnected_409():
    job = {"job": {"file": {}}, "progress": {}, "state": "Offline"}
    data = models.parse_state(job, None, None, BASE, NOW)
    assert not data.operational and not data.printing
    assert data.current_file is None
    assert data.nozzle_temp is None
    # Webcam URLs still fall back to defaults.
    assert data.snapshot_url == "http://192.168.1.50:5000/webcam/?action=snapshot"


def test_multi_webcam_settings():
    settings = {"webcam": {"defaultWebcam": "phone", "webcams": [
        {"name": "other", "snapshotUrl": "/a", "streamUrl": "/b"},
        {"name": "phone", "snapshotUrl": "/snap", "streamUrl": "/stream"},
    ]}}
    snapshot, stream = models.extract_webcam_urls(settings, BASE)
    assert snapshot == "http://192.168.1.50:5000/snap"
    assert stream == "http://192.168.1.50:5000/stream"
