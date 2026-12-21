import json

import pytest

from startup_ui import mock_events
from startup_ui.events import (
    EventStream,
    parse_all_lines,
    validate_event,
)


def _ok_events():
    return mock_events.build("ok")


def test_valid_ok_stream_feeds_all():
    stream = EventStream()
    for ev in _ok_events():
        assert stream.feed_obj(ev) is not None
    assert stream.frozen is False
    assert stream.anomalies == []
    assert stream.phase_order == mock_events.phases.PHASE_ORDER
    assert stream.last_seq == len(_ok_events())


def test_validate_reports_missing_field():
    ev = dict(_ok_events()[0])
    ev.pop("detail")
    issues = validate_event(ev)
    assert any("missing field: detail" in i for i in issues)


def test_invalid_status_rejected():
    ev = dict(_ok_events()[1])
    ev["status"] = "maybe"
    issues = validate_event(ev)
    assert any("status must be one of" in i for i in issues)


def test_fail_requires_error_code():
    ev = dict(_ok_events()[1])
    ev["status"] = "fail"
    ev["error_code"] = None
    issues = validate_event(ev)
    assert any("requires a non-empty error_code" in i for i in issues)


def test_seq_gap_freezes():
    events = _ok_events()
    # skip seq 2 -> gap
    stream = EventStream()
    stream.feed_obj(events[0])
    result = stream.feed_obj(events[2])
    assert result is None
    assert stream.frozen is True
    assert any(a.code == "seq_gap" for a in stream.anomalies)
    assert stream.last_seq == 1


def test_duplicate_seq_freezes():
    events = _ok_events()
    stream = EventStream()
    stream.feed_obj(events[0])
    stream.feed_obj(events[1])
    result = stream.feed_obj(events[1])
    assert result is None
    assert any(a.code == "seq_duplicate" for a in stream.anomalies)


def test_run_id_mismatch_freezes():
    events = _ok_events()
    stream = EventStream()
    stream.feed_obj(events[0])
    bad = dict(events[1])
    bad["run_id"] = "other@20260101T000000+0800-1"
    assert stream.feed_obj(bad) is None
    assert any(a.code == "run_id_mismatch" for a in stream.anomalies)


def test_unknown_phase_freezes():
    events = _ok_events()
    fake = dict(events[-1])
    fake["seq"] = 3
    fake["phase_id"] = "mystery_phase"
    stream = EventStream()
    stream.feed_obj(events[0])
    stream.feed_obj(events[1])
    assert stream.feed_obj(fake) is None
    assert any(a.code == "unknown_phase" for a in stream.anomalies)


def test_parse_error_is_anomaly_not_exception():
    stream = EventStream()
    assert stream.feed_line("{not json") is None
    assert any(a.code == "parse_error" for a in stream.anomalies)


def test_missing_run_started_is_anomaly():
    events = _ok_events()
    first = dict(events[1])  # boot started
    first["seq"] = 1
    stream = EventStream()
    assert stream.feed_obj(first) is None
    assert any(a.code == "run_started_missing" for a in stream.anomalies)
    assert stream.frozen is True


def test_parse_all_lines_collects_all_anomalies():
    lines = [json.dumps(e) for e in _ok_events()]
    # remove one line -> gap
    del lines[5]
    events, anomalies = parse_all_lines(lines)
    assert any(a.code == "seq_gap" for a in anomalies)
    assert len(events) < len(lines)


def test_parse_all_lines_accepts_clean_stream():
    lines = [json.dumps(e) for e in _ok_events()]
    events, anomalies = parse_all_lines(lines)
    assert anomalies == []
    assert len(events) == len(lines)
