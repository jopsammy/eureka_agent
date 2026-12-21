"""app.py schema routing: runtime vs bringup replay (headless, no GUI)."""

import hashlib
import json

from startup_ui import app, mock_events

import runtime_fixtures as fx


def _write_jsonl(path, events):
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for ev in events:
            fh.write(json.dumps(ev, ensure_ascii=False) + "\n")


def test_resolve_schema_runtime(tmp_path):
    path = tmp_path / "runtime.jsonl"
    _write_jsonl(path, fx.build_ok_runtime())
    args = app.build_parser().parse_args(["--replay", str(path), "--no-window"])
    assert app._resolve_schema(args) == "runtime"


def test_resolve_schema_bringup(tmp_path):
    path = tmp_path / "bringup.jsonl"
    _write_jsonl(path, mock_events.build("ok"))
    args = app.build_parser().parse_args(["--replay", str(path), "--no-window"])
    assert app._resolve_schema(args) == "bringup"


def test_runtime_replay_headless_reaches_ready(tmp_path):
    events_path = tmp_path / "runtime.jsonl"
    _write_jsonl(events_path, fx.build_ok_runtime())
    obs = tmp_path / "obs.json"
    rc = app.main(
        ["--replay", str(events_path), "--no-window", "--observe-out", str(obs)]
    )
    assert rc == 0
    data = json.loads(obs.read_text(encoding="utf-8"))
    assert data["schema"] == "eureka-runtime-ui-observation/v0.1"
    assert data["snapshot"]["state"] == "READY"
    assert data["snapshot"]["ready"] is True


def test_runtime_gap_headless_is_undecidable(tmp_path):
    events_path = tmp_path / "runtime_gap.jsonl"
    _write_jsonl(events_path, fx.build_seq_gap())
    obs = tmp_path / "obs_gap.json"
    rc = app.main(
        ["--replay", str(events_path), "--no-window", "--observe-out", str(obs)]
    )
    assert rc == 0
    data = json.loads(obs.read_text(encoding="utf-8"))
    assert data["snapshot"]["state"] == "UNDECIDABLE"


def test_runtime_replay_is_read_only(tmp_path):
    """The runtime consumer must never write the event file (read-only proof)."""
    events_path = tmp_path / "runtime_ro.jsonl"
    _write_jsonl(events_path, fx.build_ok_runtime())
    before_hash = hashlib.md5(events_path.read_bytes()).hexdigest()
    before_mtime = events_path.stat().st_mtime_ns
    obs = tmp_path / "obs_ro.json"
    assert app.main(
        ["--replay", str(events_path), "--no-window", "--observe-out", str(obs)]
    ) == 0
    assert hashlib.md5(events_path.read_bytes()).hexdigest() == before_hash
    assert events_path.stat().st_mtime_ns == before_mtime


def test_bringup_replay_headless_no_regression(tmp_path):
    events_path = tmp_path / "bringup.jsonl"
    _write_jsonl(events_path, mock_events.build("ok"))
    obs = tmp_path / "obs_bringup.json"
    rc = app.main(
        ["--replay", str(events_path), "--no-window", "--observe-out", str(obs)]
    )
    assert rc == 0
    data = json.loads(obs.read_text(encoding="utf-8"))
    assert data["snapshot"]["state"] == "READY_CLOSING"
    assert data["snapshot"]["progress"]["done"] == 13
