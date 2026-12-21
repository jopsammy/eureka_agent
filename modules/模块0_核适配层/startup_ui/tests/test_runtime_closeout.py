"""f43 closeout / stage-table / timeout / event-source tests.

These pin the *startup window* requirements (not the domain READY gate):

* the visible stage table is the real chatbox+prewarm path (7-8 rows, never
  13/14) and its denominator is stable;
* ``chatbox_ready`` + ``prewarm_done`` is close-eligible; degradation / failure
  are held with explicit states; a bare ``prewarm_started`` never closes;
* the runtime event source prefers the ``main@`` producer, filters stale runs,
  and the app converges a stalled runtime to a clear "cannot confirm" page;
* the force-stop action targets *this* instance via ``start_dev.py --stop``.
"""

from __future__ import annotations

import os
import time
from dataclasses import replace

from startup_ui import app, paths, runtime_engine
from startup_ui import engine as bringup_engine
from startup_ui.runtime_events import RuntimeEventStream

import runtime_fixtures as fx


def _eval(events):
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    return runtime_engine.evaluate(stream.events, stream.anomalies)


def _display(events, **kw):
    return runtime_engine.to_display_snapshot(_eval(events), **kw)


def _renumber(events):
    out = []
    for i, ev in enumerate(events, start=1):
        item = dict(ev)
        item["seq"] = i
        out.append(item)
    return out


def _chatbox_only_terminal():
    events = fx.build_chatbox_only()
    events.append(fx.ev(3, "run", "run", "ok", "chatbox 就绪", terminal=True))
    return events


# -- stage table -------------------------------------------------------------
def test_stage_table_is_real_prewarm_path():
    d = _display(fx.build_prewarm_only())
    ids = [p.phase_id for p in d.phases]
    assert ids == ["chatbox", "kernel", "bridge", "api", "models", "agent", "prewarm_done"]
    assert d.progress_total == 7
    assert d.progress_done == 7


def test_no_legacy_13_phase_rows():
    d = _display(fx.build_prewarm_only())
    legacy = {"boot", "config_seed", "preflight", "disk_gate", "dev_spawn",
              "vite", "runtime_ports", "hsg", "ports_ready", "renderer_interactive"}
    assert not (legacy & {p.phase_id for p in d.phases})
    assert d.progress_total != 13 and d.progress_total != 14


def test_denominator_stable_with_prewarm_expected():
    # chatbox ready, prewarm not yet published; lazy runtime expects 7 rows from
    # the first frame so the denominator does not jump.
    events = fx.build_chatbox_only()
    d = _display(events, prewarm_expected=True)
    assert d.progress_total == 7
    assert d.progress_done == 1


def test_prebuilt_build_row_only_when_event_present():
    events = fx.build_prewarm_only()
    prebuilt = fx.ev(100, "prewarm_step", "prebuilt_build", "ok", "构建完成",
                     step="prebuilt_build", duration_ms=4200)
    merged = _renumber([events[0], prebuilt] + events[1:])
    d = _display(merged)
    ids = [p.phase_id for p in d.phases]
    assert ids[0] == "prebuilt_build"
    assert d.progress_total == 8


# -- close / terminal semantics ---------------------------------------------
def test_prewarm_done_is_close_eligible():
    d = _display(fx.build_prewarm_only())
    assert d.state == bringup_engine.READY_CLOSING
    assert d.close_permitted is True


def test_chatbox_only_terminal_is_close_eligible():
    d = _display(_chatbox_only_terminal())
    assert [p.phase_id for p in d.phases] == ["chatbox"]
    assert d.progress_total == 1 and d.progress_done == 1
    assert d.state == bringup_engine.READY_CLOSING
    assert d.close_permitted is True


def test_bare_prewarm_started_never_closes():
    # No chatbox_ready yet (run started only): the splash must stay open.
    d = _display(fx.build_prewarm_only()[:1])
    assert d.state == bringup_engine.RUNNING
    assert d.close_permitted is False


def test_chatbox_ready_closes_splash_even_with_prewarm_degraded():
    # f43 A+: chatbox_ready is the splash endpoint; later prewarm degradation is
    # carried by the renderer breathing lamp, not the splash.
    d = _display(fx.build_prewarm_degraded())
    assert d.state == bringup_engine.READY_CLOSING
    assert d.close_permitted is True


def test_prewarm_degraded_holds_before_chatbox():
    rt = runtime_engine.RuntimeSnapshot(
        state=runtime_engine.DEGRADED,
        chatbox_ready=False,
        prewarm_state="degraded",
    )
    d = runtime_engine.to_display_snapshot(rt)
    assert d.state == bringup_engine.DEGRADED_HOLD
    assert d.close_permitted is False


def test_prewarm_skipped_is_failed_hold_before_chatbox():
    rt = runtime_engine.RuntimeSnapshot(prewarm_state="skipped")
    d = runtime_engine.to_display_snapshot(rt)
    assert d.state == bringup_engine.FAILED_HOLD
    assert d.close_permitted is False


def test_eureka_ready_closes():
    d = _display(fx.build_ok_runtime())
    assert d.state == bringup_engine.READY_CLOSING
    assert d.close_permitted is True


# -- red-first: premature close must be caught ------------------------------
def _premature_close_issue(display, events) -> list[str]:
    has_done = any(e.get("event") == "prewarm_done" and e.get("status") == "ok" for e in events)
    has_ready = any(e.get("event") == "eureka_ready" and e.get("status") == "ok" for e in events)
    has_chatbox = any(
        e.get("event") == "chatbox_ready" and e.get("status") == "ok" for e in events
    )
    issues = []
    # f43 A+: chatbox_ready is a valid splash close signal on its own now.
    if display.state == bringup_engine.READY_CLOSING and not (has_done or has_ready or has_chatbox):
        issues.append("close-eligible without a real terminal signal")
    return issues


def test_green_partial_does_not_close():
    # run started only — no chatbox_ready yet.
    events = fx.build_prewarm_only()[:1]
    d = _display(events)
    assert d.state == bringup_engine.RUNNING
    assert _premature_close_issue(d, events) == []


def test_red_premature_close_flagged():
    events = fx.build_prewarm_only()[:1]
    good = _display(events)
    assert _premature_close_issue(good, events) == []
    buggy = replace(good, state=bringup_engine.READY_CLOSING, close_permitted=True)
    assert _premature_close_issue(buggy, events)


# -- runtime event source resolution ---------------------------------------
def _touch(path, age_s):
    ts = time.time() - age_s
    os.utime(path, (ts, ts))


def test_runtime_source_prefers_fresh_main(tmp_path):
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir()
    main_file = runtime_dir / "main@20260101T000000Z-1.jsonl"
    dev_file = runtime_dir / "dev-default@20260101T000000+0800-2.jsonl"
    main_file.write_text("{}\n", encoding="utf-8")
    dev_file.write_text("{}\n", encoding="utf-8")
    _touch(dev_file, 0)   # fresh chatbox-only writer
    _touch(main_file, 0)  # fresh main writer (preferred)
    src = paths.build_source(runtime_dir=str(runtime_dir), tag="dev-default")
    got = src.resolve_runtime_now(time.time(), 6.0, prefer_main=True, since_start_s=30)
    assert got == main_file


def test_runtime_source_filters_stale_run(tmp_path):
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir()
    old = runtime_dir / "main@20260101T000000Z-1.jsonl"
    old.write_text("{}\n", encoding="utf-8")
    _touch(old, 3600)  # a previous run, finished an hour ago
    src = paths.build_source(runtime_dir=str(runtime_dir), tag="dev-default")
    assert src.resolve_runtime_now(time.time(), 6.0, prefer_main=True, since_start_s=30) is None


def test_runtime_source_waits_for_main_then_falls_back(tmp_path):
    runtime_dir = tmp_path / "runtime"
    runtime_dir.mkdir()
    dev = runtime_dir / "dev-default@20260101T000000+0800-2.jsonl"
    dev.write_text("{}\n", encoding="utf-8")
    _touch(dev, 0)
    src = paths.build_source(runtime_dir=str(runtime_dir), tag="dev-default")
    # still inside the main wait window -> keep waiting
    assert src.resolve_runtime_now(time.time(), 6.0, prefer_main=True, since_start_s=1,
                                   main_wait_s=12) is None
    # after the wait window -> fall back to the fresh chatbox-only writer
    assert src.resolve_runtime_now(time.time(), 6.0, prefer_main=True, since_start_s=13,
                                   main_wait_s=12) == dev


# -- app: stall -> "cannot confirm" (not infinite) --------------------------
def _app(argv=None):
    return app.App(app.build_parser().parse_args(argv or ["--no-window"]))


def test_runtime_stall_converges_to_undeniable_page():
    a = _app(["--no-window", "--no-progress-timeout-s", "20"])
    a.active_schema = "runtime"
    a.prewarm_expected = True
    rt = _eval(fx.build_prewarm_only()[:1])  # run started, no chatbox_ready / no terminal
    a.runtime_snapshot = rt
    a.snapshot = runtime_engine.to_display_snapshot(rt, prewarm_expected=True)
    a.last_seq = rt.last_seq
    now = time.monotonic()
    a.last_event_monotonic = now - 100
    a.started_monotonic = now - 100
    a._check_stall_and_max(now)
    assert a.timed_out is True
    assert a.snapshot.state == bringup_engine.UNDECIDABLE
    assert "无法确认" in a.snapshot.close_block_reason


def test_runtime_terminal_not_forced_undecidable():
    a = _app(["--no-window", "--no-progress-timeout-s", "20"])
    a.active_schema = "runtime"
    rt = _eval(fx.build_prewarm_only())
    a.runtime_snapshot = rt
    a.snapshot = runtime_engine.to_display_snapshot(rt)
    a.last_seq = rt.last_seq
    now = time.monotonic()
    a.last_event_monotonic = now - 100
    a.started_monotonic = now - 100
    a._check_stall_and_max(now)
    assert a.timed_out is False


def test_is_terminal_ignores_prewarm_without_chatbox():
    # H1: prewarm terminal events alone must not disable the safety nets.
    a = _app(["--no-window"])
    a.active_schema = "runtime"
    a.runtime_snapshot = runtime_engine.RuntimeSnapshot(
        state=runtime_engine.PREWARMED, chatbox_ready=False, prewarm_state="done"
    )
    assert a._is_terminal() is False
    a.runtime_snapshot = runtime_engine.RuntimeSnapshot(chatbox_ready=True)
    assert a._is_terminal() is True


# -- app: force-stop targets this instance --------------------------------
def test_force_stop_targets_instance(monkeypatch):
    a = _app(["--no-window", "--tag", "dev-7"])
    captured = {}

    class _R:
        returncode = 0

    def fake_run(cmd, env=None, **kw):
        captured["cmd"] = cmd
        captured["env"] = env
        return _R()

    monkeypatch.setattr(app.subprocess, "run", fake_run)
    a._run_stop()
    assert "--stop" in captured["cmd"]
    assert captured["env"]["EUREKA_INSTANCE_TAG"] == "dev-7"
    assert captured["env"].get("EUREKA_SPECTRUM_OFFSET") == "7"
    assert a.stop_done.is_set()
