"""``eureka-runtime-event/v0.1`` parser / strict stream tests."""

from startup_ui import runtime_events
from startup_ui.runtime_events import (
    RuntimeEventStream,
    is_ready_signal,
    validate_event,
)

import runtime_fixtures as fx


def test_valid_ok_stream_feeds_all():
    events = fx.build_ok_runtime()
    stream = RuntimeEventStream()
    for ev in events:
        assert stream.feed_obj(ev) is not None
    assert stream.frozen is False
    assert stream.anomalies == []
    assert stream.last_seq == len(events)
    assert stream.run_id == fx.RUN_ID


def test_seq_must_start_at_one():
    events = fx.build_ok_runtime()
    stream = RuntimeEventStream()
    assert stream.feed_obj(events[1]) is None  # seq 2 first
    assert any(a.code == "seq_gap" for a in stream.anomalies)
    assert stream.frozen is True


def test_seq_gap_freezes():
    events = fx.build_seq_gap()
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    assert stream.frozen is True
    assert any(a.code == "seq_gap" for a in stream.anomalies)


def test_duplicate_seq_freezes():
    events = fx.build_duplicate_seq()
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    assert any(a.code == "seq_duplicate" for a in stream.anomalies)
    assert stream.frozen is True


def test_out_of_order_freezes():
    events = fx.build_ok_runtime()
    stream = RuntimeEventStream()
    stream.feed_obj(events[0])
    stream.feed_obj(events[1])
    assert stream.feed_obj(events[0]) is None  # seq 1 again, below expected 3
    assert any(a.code in ("seq_duplicate", "seq_out_of_order") for a in stream.anomalies)


def test_run_id_mismatch_freezes():
    events = fx.build_ok_runtime()
    stream = RuntimeEventStream()
    stream.feed_obj(events[0])
    bad = dict(events[1])
    bad["run_id"] = "other@20261203T000000Z-9"
    assert stream.feed_obj(bad) is None
    assert any(a.code == "run_id_mismatch" for a in stream.anomalies)


def test_unknown_schema_freezes():
    events = fx.build_unknown_schema()
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    assert any(a.code == "unknown_schema" for a in stream.anomalies)
    assert stream.frozen is True


def test_unknown_event_freezes():
    events = fx.build_unknown_event()
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    assert any(a.code == "unknown_event" for a in stream.anomalies)
    assert stream.frozen is True


def test_unknown_phase_freezes():
    events = fx.build_ok_runtime()
    bad = dict(events[2])
    bad["phase_id"] = "mystery_phase"
    stream = RuntimeEventStream()
    stream.feed_obj(events[0])
    stream.feed_obj(events[1])
    assert stream.feed_obj(bad) is None
    assert any(a.code == "unknown_phase" for a in stream.anomalies)


def test_invalid_status_rejected():
    events = fx.build_ok_runtime()
    bad = dict(events[2])
    bad["status"] = "maybe"
    stream = RuntimeEventStream()
    stream.feed_obj(events[0])
    stream.feed_obj(events[1])
    assert stream.feed_obj(bad) is None
    assert any(a.code == "invalid_status" for a in stream.anomalies)


def test_parse_error_is_anomaly_not_exception():
    stream = RuntimeEventStream()
    assert stream.feed_line("{not json") is None
    assert any(a.code == "parse_error" for a in stream.anomalies)


def test_validate_reports_missing_field():
    ev = dict(fx.build_ok_runtime()[0])
    ev.pop("event")
    issues = validate_event(ev)
    assert any("missing field: event" in i for i in issues)


def test_ready_signal_is_only_eureka_ready_ok():
    events = fx.build_ok_runtime()
    ready = [e for e in events if e["event"] == "eureka_ready"][0]
    assert is_ready_signal(ready) is True
    for other in events:
        if other is ready:
            continue
        assert is_ready_signal(other) is False
    # status must be ok
    bad = dict(ready)
    bad["status"] = "fail"
    assert is_ready_signal(bad) is False


def test_parse_all_lines_collects_gap():
    lines = [__import__("json").dumps(e) for e in fx.build_seq_gap()]
    events, anomalies = runtime_events.parse_all_lines(lines)
    assert any(a.code == "seq_gap" for a in anomalies)
    assert len(events) < len(lines)
