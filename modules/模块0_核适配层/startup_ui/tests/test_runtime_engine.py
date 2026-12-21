"""Runtime snapshot projection + deterministic ready-gate tests."""

from startup_ui import runtime_engine
from startup_ui import engine as bringup_engine
from startup_ui.runtime_events import RuntimeEventStream

import runtime_fixtures as fx


def _eval(events):
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    return runtime_engine.evaluate(stream.events, stream.anomalies)


def test_full_ok_becomes_ready_only_at_eureka_ready():
    snap = _eval(fx.build_ok_runtime())
    assert snap.state == runtime_engine.READY
    assert snap.ready is True
    assert snap.ready_seq == 13
    assert snap.chatbox_ready is True
    assert snap.prewarm_state == "done"
    assert all(p.status == "ok" for p in snap.prewarm)
    assert all(p.status == "ok" for p in snap.eureka)


def test_prewarm_done_is_not_ready():
    snap = _eval(fx.build_prewarm_only())
    assert snap.prewarm_state == "done"
    assert snap.ready is False
    assert snap.state == runtime_engine.PREWARMED
    assert snap.state != runtime_engine.READY


def test_chatbox_ready_is_not_ready():
    snap = _eval(fx.build_chatbox_only())
    assert snap.chatbox_ready is True
    assert snap.ready is False
    assert snap.state == runtime_engine.RUNNING


def test_port_api_listening_rc_idle_never_ready():
    snap = _eval(fx.build_nonready_signals())
    assert snap.ready is False
    assert snap.state != runtime_engine.READY


def test_eureka_error_is_failed_hold_not_ready():
    snap = _eval(fx.build_eureka_error())
    assert snap.fatal_error is True
    assert snap.ready is False
    assert snap.state == runtime_engine.FAILED_HOLD
    assert snap.error_code == "governance_incomplete"


def test_cancelled_is_hold_not_ready():
    snap = _eval(fx.build_cancelled())
    assert snap.cancelled is True
    assert snap.state == runtime_engine.CANCELLED
    assert snap.ready is False


def test_prewarm_degraded_is_degraded_not_ready():
    snap = _eval(fx.build_prewarm_degraded())
    assert snap.state == runtime_engine.DEGRADED
    assert snap.degraded is True
    assert snap.ready is False
    assert snap.degraded_reasons


def test_prewarm_skipped_is_failed_hold_not_ready():
    # f43 requirement change: a skipped prewarm (status=fail) is a *definite
    # failure* (FAILED_HOLD) that must surface a real failure page — not a soft
    # degradation — while still never being READY.
    snap = _eval(fx.build_prewarm_skipped())
    assert snap.state == runtime_engine.FAILED_HOLD
    assert snap.ready is False
    assert snap.error_code == "resource_gate"


def test_seq_gap_is_undecidable():
    snap = _eval(fx.build_seq_gap())
    assert snap.state == runtime_engine.UNDECIDABLE
    assert snap.anomaly is not None and snap.anomaly.code == "seq_gap"


def test_duplicate_seq_is_undecidable():
    snap = _eval(fx.build_duplicate_seq())
    assert snap.state == runtime_engine.UNDECIDABLE
    assert snap.anomaly.code == "seq_duplicate"


def test_unknown_schema_is_undecidable():
    snap = _eval(fx.build_unknown_schema())
    assert snap.state == runtime_engine.UNDECIDABLE
    assert snap.anomaly.code == "unknown_schema"


def test_unknown_event_is_undecidable():
    snap = _eval(fx.build_unknown_event())
    assert snap.state == runtime_engine.UNDECIDABLE
    assert snap.anomaly.code == "unknown_event"


def test_ready_with_fatal_error_is_contradiction():
    events = fx.build_ok_runtime()
    events = events + [
        fx.ev(15, "eureka_error", "runtime", "fail", "boom", error_code="runtime_exception")
    ]
    snap = _eval(events)
    assert snap.state == runtime_engine.UNDECIDABLE
    assert snap.ready is True and snap.fatal_error is True


def test_empty_is_waiting():
    snap = _eval([])
    assert snap.state == runtime_engine.WAITING
    assert snap.ready is False


def test_as_dict_shape():
    snap = _eval(fx.build_ok_runtime())
    data = snap.as_dict()
    for key in ("state", "ready", "chatbox_ready", "prewarm", "eureka", "last_seq"):
        assert key in data
    assert data["ready"] is True
    assert len(data["prewarm"]) == 5
    assert len(data["eureka"]) == 2


def test_display_adapter_ready_maps_to_ready_closing():
    snap = _eval(fx.build_ok_runtime())
    display = runtime_engine.to_display_snapshot(snap)
    assert display.state == bringup_engine.READY_CLOSING
    assert display.close_permitted is True
    assert display.progress_done >= 1


def test_display_adapter_prewarmed_closes():
    # f43 requirement change: chatbox_ready + prewarm_done is the startup
    # window's success terminal and must auto-close.  The domain snapshot stays
    # PREWARMED (never READY — eureka_ready is the only READY signal), but the
    # *display* projection becomes close-eligible.
    snap = _eval(fx.build_prewarm_only())
    assert snap.state == runtime_engine.PREWARMED
    display = runtime_engine.to_display_snapshot(snap)
    assert display.state == bringup_engine.READY_CLOSING
    assert display.close_permitted is True
    assert display.progress_total == 7
    assert display.progress_done == 7


def test_prewarm_done_without_chatbox_does_not_close():
    # H1 red-first: prewarm terminal events must NOT be treated as a splash
    # terminal when chatbox_ready never arrived.  Otherwise the stall / producer
    # death safety nets are disabled and the splash can hang forever.
    snap = runtime_engine.RuntimeSnapshot(
        state=runtime_engine.PREWARMED,
        chatbox_ready=False,
        prewarm_state="done",
    )
    display = runtime_engine.to_display_snapshot(snap)
    assert display.state != bringup_engine.READY_CLOSING
    assert display.close_permitted is False

    # RED counterfactual: claiming this is close-eligible must fail.
    assert not (display.state == bringup_engine.READY_CLOSING and display.close_permitted)
