"""Lifecycle / auto-close policy tests (no GUI)."""

from startup_ui.app import App, build_parser
from startup_ui.engine import (
    DEGRADED_HOLD,
    FAILED_HOLD,
    READY_CLOSING,
    RUNNING,
    UNDECIDABLE,
    Snapshot,
)


def _app(extra=None):
    args = build_parser().parse_args(extra or [])
    return App(args)


def test_failed_never_auto_closes():
    app = _app()
    app.snapshot = Snapshot(state=FAILED_HOLD)
    now = 1000.0
    for t in (now, now + 1, now + 9999):
        assert app._should_destroy(t) is False


def test_undecidable_never_auto_closes():
    app = _app()
    app.snapshot = Snapshot(state=UNDECIDABLE)
    assert app._should_destroy(1000.0) is False
    assert app._should_destroy(9999.0) is False


def test_running_never_auto_closes():
    app = _app()
    app.snapshot = Snapshot(state=RUNNING)
    assert app._should_destroy(1000.0) is False


def test_ready_closes_after_grace():
    app = _app(["--grace-ms", "500"])
    app.snapshot = Snapshot(state=READY_CLOSING)
    assert app._should_destroy(1000.0) is False  # first observation starts the clock
    assert app._should_destroy(1000.2) is False
    assert app._should_destroy(1000.6) is True


def test_degraded_holds_never_auto_closes():
    # f43 A+: degraded/failed/undecidable hold for user action — no auto-close.
    app = _app(["--degraded-dwell-ms", "1000"])
    app.snapshot = Snapshot(state=DEGRADED_HOLD)
    assert app._should_destroy(1000.0) is False
    assert app._should_destroy(1000.5) is False
    assert app._should_destroy(9999.0) is False

    held = _app(["--degraded-dwell-ms", "1000", "--hold-degraded"])
    held.snapshot = Snapshot(state=DEGRADED_HOLD)
    assert held._should_destroy(1000.0) is False
    assert held._should_destroy(9999.0) is False
