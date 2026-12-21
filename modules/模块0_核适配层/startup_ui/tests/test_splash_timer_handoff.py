"""f43 closeout: real splash timer + seamless splash→chatbox hand-off.

Headless (no Tk root): pins three human-reported defects so they cannot return:

1. the read-out timer was stuck at ``0.0s`` (it used the event ``elapsed_ms``);
   it must now advance from the splash's own ``time.monotonic()`` and freeze at
   the real total when ready;
2. the normal ``×`` must be calm text colour, red only on hover / real failure;
3. splash must wait for ``chatbox_ready + window_visible`` (with a bounded
   fallback), never fade to an empty desktop.
"""

from __future__ import annotations

import inspect
import time

from startup_ui import runtime_engine, runtime_events
from startup_ui.app import App, build_parser
from startup_ui.engine import (
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    RUNNING,
    UNDECIDABLE,
    WAITING,
    Snapshot,
)
from startup_ui.render_tk import (
    BASE01,
    RED,
    TkRenderer,
    _close_color,
)

import runtime_fixtures as fx


# ---------------------------------------------------------------------------
# 1. Real timer (red-first: a constant "0.0s" must FAIL the judge)
# ---------------------------------------------------------------------------
def _renderer_with_start(offset_s: float) -> TkRenderer:
    """Build a TkRenderer shell without creating a Tk root (headless)."""
    r = object.__new__(TkRenderer)
    r._start_ts = time.monotonic() - offset_s
    r._frozen_seconds = None
    return r


def judge_timer_advances(text: str, expected_offset_s: float) -> bool:
    """True only if the read-out reflects elapsed time (not a constant 0.0s)."""
    if not text.endswith("s"):
        return False
    try:
        value = float(text[:-1])
    except ValueError:
        return False
    return text != "0.0s" and value >= max(0.0, expected_offset_s - 0.3)


def test_timer_advances_from_monotonic_and_old_zero_fails() -> None:
    text = _renderer_with_start(2.0)._seconds_text(None)
    assert judge_timer_advances(text, 2.0), f"expected ~2.0s, got {text!r}"

    # RED counterfactual: the old behaviour (constant "0.0s") must be rejected.
    assert not judge_timer_advances("0.0s", 2.0)

    # Two different start points must read differently (never a fixed value).
    a = _renderer_with_start(1.0)._seconds_text(None)
    b = _renderer_with_start(2.0)._seconds_text(None)
    assert a != b


def test_freeze_seconds_pins_total() -> None:
    r = _renderer_with_start(1.0)
    r.freeze_seconds()
    frozen = r._seconds_text(None)
    time.sleep(0.15)
    assert r._seconds_text(None) == frozen
    # freeze is idempotent (does not extend the total on a later call)
    r.freeze_seconds()
    assert r._seconds_text(None) == frozen


def test_fade_out_default_is_crossfade_window() -> None:
    default = inspect.signature(TkRenderer.fade_out).parameters["ms"].default
    assert default == 360
    assert 320 <= default <= 400


# ---------------------------------------------------------------------------
# 2. Close colour: normal states calm, red only hover / real failure
# ---------------------------------------------------------------------------
def test_close_color_matrix() -> None:
    for state in (WAITING, RUNNING, READY_CLOSING, DEGRADED_HOLD):
        assert _close_color(state, False) == BASE01
        assert _close_color(state, False) != RED
        assert _close_color(state, True) == RED  # hover always red
    for state in (FAILED_HOLD, UNDECIDABLE):
        assert _close_color(state, False) == RED
        assert _close_color(state, True) == RED


# ---------------------------------------------------------------------------
# 3. Contract plumbing: event type + window_visible projection
# ---------------------------------------------------------------------------
def test_event_types_include_window_visible_after_chatbox_ready() -> None:
    assert "window_visible" in runtime_events.EVENT_TYPES
    assert runtime_events.EVENT_TYPES.index("window_visible") == (
        runtime_events.EVENT_TYPES.index("chatbox_ready") + 1
    )


def test_window_visible_set_but_never_ready() -> None:
    events = [
        fx.ev(1, "run", "run", "started", "run started tag=dev-0"),
        fx.ev(2, "chatbox_ready", "chatbox", "ok", "chatbox 首屏可交互"),
        fx.ev(3, "window_visible", "chatbox", "ok", "主窗口已显示并聚焦"),
    ]
    stream = runtime_events.RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    snap = runtime_engine.evaluate(stream.events, stream.anomalies)
    assert snap.window_visible is True
    assert snap.ready is False
    assert snap.state != runtime_engine.READY
    assert snap.as_dict()["window_visible"] is True


# ---------------------------------------------------------------------------
# 4. _should_destroy: wait for window_visible after grace, then bounded timeout
# ---------------------------------------------------------------------------
def _app(runtime: bool, *, visible: bool | None) -> App:
    args = build_parser().parse_args([])
    a = object.__new__(App)
    a.args = args
    a.active_schema = "runtime" if runtime else "bringup"
    a.ready_since = None
    a.snapshot = Snapshot(state=READY_CLOSING)
    rt = runtime_engine.RuntimeSnapshot()
    if visible is not None:
        rt.window_visible = visible
    a.runtime_snapshot = rt
    return a


def test_runtime_waits_for_window_visible_then_bounded_timeout() -> None:
    a = _app(True, visible=False)
    assert a._should_destroy(0.0) is False  # inside grace
    # grace (600ms) passed, still no window_visible, before fallback timeout (800ms)
    assert a._should_destroy(0.7) is False
    # fallback timeout reached -> must not leave the desktop empty
    assert a._should_destroy(0.9) is True


def test_runtime_closes_after_grace_when_window_visible() -> None:
    a = _app(True, visible=True)
    assert a._should_destroy(0.0) is False  # inside grace
    assert a._should_destroy(0.7) is True  # grace passed + window visible


def test_legacy_bringup_keeps_auto_close() -> None:
    a = _app(False, visible=None)
    assert a._should_destroy(0.0) is False
    assert a._should_destroy(0.7) is True


def test_hold_states_never_auto_close() -> None:
    for state in (FAILED_HOLD, UNDECIDABLE, DEGRADED_HOLD):
        args = build_parser().parse_args([])
        a = object.__new__(App)
        a.args = args
        a.active_schema = "runtime"
        a.ready_since = None
        a.snapshot = Snapshot(state=state)
        a.runtime_snapshot = runtime_engine.RuntimeSnapshot()
        assert a._should_destroy(10.0) is False
