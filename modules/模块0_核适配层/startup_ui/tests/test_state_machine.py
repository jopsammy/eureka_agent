from startup_ui import mock_events, phases
from startup_ui.engine import (
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    RUNNING,
    UNDECIDABLE,
    Snapshot,
    evaluate,
    with_undecidable,
)
from startup_ui.events import EventStream


def _eval(events):
    stream = EventStream()
    for ev in events:
        stream.feed_obj(ev)
    return evaluate(stream.events, stream.anomalies, stream.phase_order)


def test_phase_order_has_13_phases():
    assert len(phases.PHASE_ORDER) == 13
    assert "renderer_interactive" in phases.PHASE_ORDER
    assert "ports_ready" in phases.PHASE_ORDER


def test_ok_stream_is_ready_to_close():
    snap = _eval(mock_events.build("ok"))
    assert snap.state == READY_CLOSING
    assert snap.close_permitted is True
    assert snap.progress_done == 13
    assert snap.progress_total == 13
    assert snap.progress_ratio == 1.0


def test_ports_ready_is_not_a_close_signal():
    events = mock_events.build("ok")
    # cut renderer_interactive and the run terminal, but keep run started
    cut = [
        e
        for e in events
        if e["phase_id"] != "renderer_interactive"
        and not (e["phase_id"] == phases.RUN_PHASE and e.get("terminal"))
    ]
    snap = _eval(cut)
    assert snap.state == RUNNING
    assert snap.close_permitted is False
    assert any(p.phase_id == "ports_ready" and p.status == "ok" for p in snap.phases)


def test_fail_is_sticky():
    snap = _eval(mock_events.build("fail"))
    assert snap.state == FAILED_HOLD
    assert snap.close_permitted is False
    assert snap.error_code == "dev_bringup"
    assert snap.error_hint


def test_degraded_is_yellow_hold():
    snap = _eval(mock_events.build("degraded"))
    assert snap.state == DEGRADED_HOLD
    assert snap.degraded is True
    assert snap.close_permitted is True
    assert "hsg_disabled" in snap.degraded_reasons


def test_seq_gap_is_undecidable():
    snap = _eval(mock_events.build("gap"))
    assert snap.state == UNDECIDABLE
    assert snap.close_permitted is False
    assert snap.anomaly is not None and snap.anomaly.code == "seq_gap"


def test_no_renderer_cannot_fake_close():
    snap = _eval(mock_events.build("no_renderer"))
    assert snap.state == UNDECIDABLE
    assert snap.close_permitted is False
    assert "renderer" in snap.close_block_reason


def test_renderer_after_run_terminal_is_not_ready():
    events = mock_events.build("ok")
    run_term = next(e for e in events if e["phase_id"] == phases.RUN_PHASE and e["terminal"])
    renderer_ok = next(
        e for e in events if e["phase_id"] == "renderer_interactive" and e["status"] == "ok"
    )
    events = [e for e in events if e is not run_term]
    idx = events.index(renderer_ok)
    events.insert(idx, run_term)
    events = mock_events.renumber(events)
    snap = _eval(events)
    assert snap.state == UNDECIDABLE
    assert snap.close_permitted is False


def test_skip_counts_as_terminal_for_progress():
    events = mock_events.build("degraded")
    snap = _eval(events)
    hsg = next(p for p in snap.phases if p.phase_id == "hsg")
    assert hsg.status == "skip"
    assert snap.progress_done == 13


def test_progress_denominator_uses_phase_order():
    events = mock_events.build("ok")
    # keep only a 2-phase declared order, drop events for other phases
    keep = ["boot", "renderer_interactive"]
    run_start = events[0]
    run_start = dict(run_start)
    run_start["run"] = dict(run_start["run"])
    run_start["run"]["phase_order"] = keep
    trimmed = [run_start]
    for ev in events:
        if ev is events[0]:
            continue
        if ev["phase_id"] in keep or ev["phase_id"] == phases.RUN_PHASE:
            trimmed.append(ev)
    trimmed = mock_events.renumber(trimmed)
    snap = _eval(trimmed)
    assert snap.progress_total == 2
    assert snap.progress_done == 2


def test_with_undecidable_overrides():
    snap = _eval(mock_events.build("ok"))
    forced = with_undecidable(snap, "producer dead")
    assert forced.state == UNDECIDABLE
    assert forced.close_permitted is False
    assert forced.close_block_reason == "producer dead"


def test_empty_is_waiting():
    snap = evaluate([], [], None)
    assert snap.state == "WAITING"
    assert snap.close_permitted is False
