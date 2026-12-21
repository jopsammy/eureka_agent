"""f43 ui6 — live splash evidence: real timer growth, calm ×, 360ms crossfade,
and a real ``run.py`` splash→chatbox hand-off timeline (window_visible).

Two independent subprocess sessions (Tk isolation), each with a code-level
watchdog.  Never starts/stops dev / kernel / bridge / Cherry; only the splash
process (``startup_ui/run.py``) and a standalone Tk renderer are used.

Usage::

    python test_reports/f43/ui6/live_splash_handoff.py

Outputs ``report.json`` + ``RESULTS.md`` + frames under ``test_reports/f43/ui6``.
"""

from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import threading
import time

REPO = pathlib.Path(__file__).resolve().parents[3]
OUT = REPO / "test_reports" / "f43" / "ui6"
FRAMES = OUT / "frames"
sys.path.insert(0, str(REPO / "modules" / "模块0_核适配层"))

WATCHDOG_S = 120.0
_done = threading.Event()


def _watchdog() -> None:
    if not _done.wait(WATCHDOG_S):
        print(f"watchdog fired after {WATCHDOG_S:.0f}s", file=sys.stderr)
        os._exit(124)


def _mode() -> str | None:
    if "--mode" in sys.argv:
        return sys.argv[sys.argv.index("--mode") + 1]
    return None


# ---------------------------------------------------------------------------
# session 1: real Tk renderer — timer growth + × colour + 360ms fade
# ---------------------------------------------------------------------------
def timer_session() -> dict:
    from startup_ui.engine import FAILED_HOLD, READY_CLOSING, RUNNING, Snapshot
    from startup_ui.render_tk import BASE01, RED, TkRenderer

    out: dict = {"frames": {}}
    renderer = TkRenderer(always_on_top=True, reduced_motion=False)
    renderer.trace_enabled = True
    root = renderer.root
    # Event elapsed_ms is 0 (the bug): the splash must ignore it and grow.
    renderer.update_snapshot(Snapshot(state=RUNNING, elapsed_ms=0))
    samples: dict = {}

    def grab(name: str) -> None:
        try:
            from PIL import ImageGrab

            root.update_idletasks()
            x, y = root.winfo_rootx(), root.winfo_rooty()
            w, h = root.winfo_width(), root.winfo_height()
            p = FRAMES / f"{name}.png"
            ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(p)
            out["frames"][name] = str(p)
        except Exception as exc:  # pragma: no cover - diagnostic
            out.setdefault("capture_errors", []).append(f"{name}: {type(exc).__name__}: {exc}")

    def close_color() -> str | None:
        for item in renderer.canvas.find_all():
            if renderer.canvas.type(item) == "text" and renderer.canvas.itemcget(item, "text") == "×":
                return renderer.canvas.itemcget(item, "fill")
        return None

    def early() -> None:
        samples["early"] = renderer._seconds_text(None)

    def late() -> None:
        samples["late"] = renderer._seconds_text(None)
        # ready: normal × must be calm (BASE01), not red.
        renderer.update_snapshot(Snapshot(state=READY_CLOSING, elapsed_ms=0))
        renderer.freeze_seconds()
        renderer._draw()
        out["close_color_ready"] = close_color()
        grab("ready")
        # failure state: × must be red.
        renderer.update_snapshot(Snapshot(state=FAILED_HOLD, elapsed_ms=0))
        renderer._draw()
        out["close_color_failed"] = close_color()
        # back to ready and run the real 360ms crossfade.
        renderer.update_snapshot(Snapshot(state=READY_CLOSING, elapsed_ms=0))
        renderer._draw()
        renderer.fade_out(360)
        out["fade_start"] = renderer._fade_start
        root.after(650, renderer.close)

    root.after(60, early)
    root.after(2150, late)
    try:
        root.mainloop()
    except Exception as exc:  # pragma: no cover
        out["mainloop_error"] = f"{type(exc).__name__}: {exc}"

    # fade duration from the real tick trace
    fade_start = out.pop("fade_start", None)
    dur = None
    if fade_start is not None:
        after = [e for e in renderer.trace if e["t"] >= fade_start]
        end = next((e for e in after if e["alpha"] <= 0.02), None)
        if end is not None:
            dur = (end["t"] - fade_start) * 1000.0
    out["fade_duration_ms"] = dur
    out["seconds_early"] = samples.get("early")
    out["seconds_late"] = samples.get("late")
    out["expected_base01"] = BASE01
    out["expected_red"] = RED
    return out


# ---------------------------------------------------------------------------
# session 2: real run.py splash hand-off against a crafted runtime event file
# ---------------------------------------------------------------------------
def _write_events(path: pathlib.Path, with_window_visible: bool) -> None:
    base = {
        "schema": "eureka-runtime-event/v0.1",
        "run_id": "ui6-run",
        "ts": "2026-12-04T00:00:00.000Z",
        "elapsed_ms": 0,
        "evidence_ref": ["probe:ui6"],
        "terminal": False,
    }
    rows = [
        {**base, "seq": 1, "event": "run", "phase_id": "run", "status": "started",
         "detail": "run started tag=ui6"},
        {**base, "seq": 2, "event": "chatbox_ready", "phase_id": "chatbox", "status": "ok",
         "detail": "chatbox 首屏可交互"},
    ]
    if with_window_visible:
        rows.append({**base, "seq": 3, "event": "window_visible", "phase_id": "chatbox",
                     "status": "ok", "detail": "主窗口已显示并聚焦"})
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")


def handoff_case(with_window_visible: bool, name: str) -> dict:
    ev = OUT / f"{name}_events.jsonl"
    _write_events(ev, with_window_visible)
    obs = OUT / f"{name}_obs.json"
    try:
        obs.unlink()
    except FileNotFoundError:
        pass
    exe = sys.executable
    cmd = [
        exe, str(REPO / "modules/模块0_核适配层/startup_ui/run.py"),
        "--events", str(ev),
        "--tag", f"ui6-{name}",
        "--grace-ms", "400",
        "--no-single-instance",
        "--always-on-top",
        "--observe-out", str(obs),
    ]
    started = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=str(REPO), env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    try:
        code = proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.terminate()
        code = "timeout-terminated"
    elapsed_ms = int((time.monotonic() - started) * 1000)
    timeline = {}
    try:
        data = json.loads(obs.read_text(encoding="utf-8"))
        timeline = data.get("timeline") or {}
    except Exception:
        pass
    return {
        "name": name,
        "with_window_visible": with_window_visible,
        "exit_code": code,
        "elapsed_ms": elapsed_ms,
        "auto_closed": code == 0,
        "timeline": timeline,
    }


def _run_sub(mode: str) -> dict:
    path = OUT / f"_{mode}.json"
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    proc = subprocess.run(
        [sys.executable, str(pathlib.Path(__file__).resolve()), "--mode", mode],
        capture_output=True, text=True, timeout=90,
    )
    if proc.returncode != 0:
        print(proc.stdout, proc.stderr, file=sys.stderr)
        raise RuntimeError(f"{mode} session failed rc={proc.returncode}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    mode = _mode()
    if mode == "timer":
        OUT.mkdir(parents=True, exist_ok=True)
        FRAMES.mkdir(parents=True, exist_ok=True)
        data = timer_session()
        (OUT / "_timer.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return 0

    OUT.mkdir(parents=True, exist_ok=True)
    FRAMES.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_watchdog, daemon=True).start()

    timer = _run_sub("timer")
    prim = handoff_case(True, "primary")
    fallback = handoff_case(False, "fallback")

    def _val(x):
        try:
            if isinstance(x, str):
                x = x.rstrip("s")
            return float(x)
        except (TypeError, ValueError):
            return None

    early = _val(timer.get("seconds_early"))
    late = _val(timer.get("seconds_late"))
    fade = timer.get("fade_duration_ms")
    tl = prim.get("timeline") or {}
    cr, wv, fs = _val(tl.get("chatbox_ready_at")), _val(tl.get("window_visible_at")), _val(tl.get("fade_start_at"))
    fb_tl = fallback.get("timeline") or {}

    checks = {
        "timer_grows_real": bool(early is not None and late is not None and late - early >= 1.5 and late >= 1.8),
        "timer_old_zero_would_fail": not (late is not None and f"{late:.1f}s" == "0.0s"),
        "close_normal_not_red": timer.get("close_color_ready") == timer.get("expected_base01"),
        "close_failure_red": timer.get("close_color_failed") == timer.get("expected_red"),
        "fade_is_360_crossfade": bool(fade is not None and 320 <= fade <= 400),
        "screenshot_present": bool((timer.get("frames") or {}).get("ready")),
        "primary_auto_closed": bool(prim.get("auto_closed")),
        "primary_timeline_ordered": bool(
            cr is not None and wv is not None and fs is not None and cr <= wv <= fs
        ),
        "fallback_auto_closed_without_window_visible": bool(
            fallback.get("auto_closed") and _val(fb_tl.get("window_visible_at")) is None
            and _val(fb_tl.get("fade_start_at")) is not None
        ),
    }
    ok = all(checks.values())

    report = {
        "ok": ok,
        "checks": checks,
        "timer": timer,
        "handoff_primary": prim,
        "handoff_fallback": fallback,
    }
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# f43 ui6 — Splash 读秒 / × / 无缝交接 活测证据",
        "",
        f"- verdict: **{'PASS' if ok else 'FAIL'}**",
        f"- 读秒: early={timer.get('seconds_early')} late={timer.get('seconds_late')}（事件 elapsed_ms 恒 0 仍增长）",
        f"- × 正常色: {timer.get('close_color_ready')}（期望 {timer.get('expected_base01')}）",
        f"- × 失败色: {timer.get('close_color_failed')}（期望 {timer.get('expected_red')}）",
        f"- crossfade: {fade}ms（期望 320–400）",
        f"- 主路径(有 window_visible): exit={prim.get('exit_code')} timeline={tl}",
        f"- fallback(无 window_visible): exit={fallback.get('exit_code')} timeline={fb_tl}",
        "",
        "## checks",
        *[f"- {k}: {v}" for k, v in checks.items()],
    ]
    (OUT / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    _done.set()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
