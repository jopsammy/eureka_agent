import json

from startup_ui import mock_events
from startup_ui.engine import evaluate
from startup_ui.events import EventStream
from startup_ui.observe import ObservationRecorder


def _snap(scenario="ok"):
    stream = EventStream()
    for ev in mock_events.build(scenario):
        stream.feed_obj(ev)
    return evaluate(stream.events, stream.anomalies, stream.phase_order)


def test_observation_roundtrip(tmp_path):
    out = tmp_path / "obs.json"
    rec = ObservationRecorder(out, mock=True, render_epoch=7)
    data = rec.record(_snap("ok"), extra={"headless": True})
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["mock"] is True
    assert loaded["render_epoch"] == 7
    assert loaded["snapshot"]["state"] == "READY_CLOSING"
    assert loaded["snapshot"]["progress"]["done"] == 13
    assert len(loaded["displayed_phases"]) == 13
    assert data["first_render_ts"] == loaded["first_render_ts"]


def test_observation_records_anomaly(tmp_path):
    out = tmp_path / "obs.json"
    rec = ObservationRecorder(out, mock=True)
    rec.record(_snap("gap"))
    loaded = json.loads(out.read_text(encoding="utf-8"))
    assert loaded["snapshot"]["state"] == "UNDECIDABLE"
    assert loaded["snapshot"]["anomaly"]["code"] == "seq_gap"
