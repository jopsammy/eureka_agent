"""f43 ui5 — real Tk splash evidence: compact single row, real centring, soft easing.

Runs the *actual* :class:`startup_ui.render_tk.TkRenderer` (synthetic snapshots;
never starts dev / kernel / bridge / Cherry) and pins:

* window is compact (~320x52 logical) and much smaller than the old 380x200;
* first geometry is centred (never top-left) — no "左上角闪出";
* entrance alpha/Y ease over ~220ms (ease-out-quint) and exit over ~180ms
  (ease-in) — sampled from the real renderer tick trace, not instant;
* single-row status/seconds text bboxes do not overlap and stay in bounds;
* hold state expands the window to a second row.

It also runs a red-first judge so the old oversized / top-left / instant design
must be FAIL.

Usage::

    python test_reports/f43/ui5/live_splash_check.py

Each Tk session runs in its own subprocess so no Tk `after` callbacks leak.
Code-level watchdog (hard): 90s. Screenshots + report.json + RESULTS.md land in
``test_reports/f43/ui5``.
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
OUT = REPO / "test_reports" / "f43" / "ui5"
FRAMES = OUT / "frames"
sys.path.insert(0, str(REPO / "modules" / "模块0_核适配层"))

WATCHDOG_S = 90.0
_done = threading.Event()


def _watchdog() -> None:
    if not _done.wait(WATCHDOG_S):
        print(f"watchdog fired after {WATCHDOG_S:.0f}s", file=sys.stderr)
        os._exit(124)


# ---------------------------------------------------------------------------
# red-first judge (old design must be red, new must be green)
# ---------------------------------------------------------------------------
def judge(spec: dict) -> list[str]:
    problems = []
    if spec["w"] * spec["h"] >= 0.40 * 380 * 200:
        problems.append("too_large")
    if not spec.get("has_position"):
        problems.append("geometry_without_position_top_left")
    if spec.get("big_ring"):
        problems.append("big_centred_ring")
    if not spec.get("withdraw_first"):
        problems.append("no_withdraw")
    if not spec.get("eased_enter") or not spec.get("eased_exit"):
        problems.append("instant")
    return problems


OLD = {"w": 380, "h": 200, "has_position": False, "big_ring": True,
       "withdraw_first": False, "eased_enter": False, "eased_exit": False}
NEW = {"w": 320, "h": 52, "has_position": True, "big_ring": False,
       "withdraw_first": True, "eased_enter": True, "eased_exit": True}


BUTTON_TAGS = {"btn_close", "btn_stop", "btn_continue", "btn_retry", "btn_log"}


def _intersects(a, b) -> bool:
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def analyze(renderer) -> dict:
    c = renderer.canvas
    w, h = c.winfo_width(), c.winfo_height()
    texts, ovals = [], []
    for item in c.find_all():
        tags = set(c.gettags(item))
        bbox = c.bbox(item)
        if c.type(item) == "text":
            texts.append({"text": c.itemcget(item, "text"), "bbox": list(bbox) if bbox else None,
                          "tags": sorted(tags)})
        elif c.type(item) == "oval":
            ovals.append({"bbox": list(bbox) if bbox else None})
    main = [t for t in texts if not (set(t["tags"]) & BUTTON_TAGS) and t["bbox"]]
    overlaps = []
    for i in range(len(main)):
        for j in range(i + 1, len(main)):
            if _intersects(main[i]["bbox"], main[j]["bbox"]):
                overlaps.append([main[i]["text"], main[j]["text"]])
    out_of_bounds = [t["text"] for t in main
                     if t["bbox"][0] < 0 or t["bbox"][1] < 0
                     or t["bbox"][2] > w or t["bbox"][3] > h]
    return {
        "canvas_w": w, "canvas_h": h,
        "main_texts": [t["text"] for t in main],
        "main_overlaps": overlaps,
        "out_of_bounds": out_of_bounds,
        "dot_count": len(ovals),
    }


def _grab(renderer, path: pathlib.Path) -> bool:
    try:
        from PIL import ImageGrab

        try:
            renderer.root.update_idletasks()
        except Exception:
            pass
        x, y = renderer.root.winfo_rootx(), renderer.root.winfo_rooty()
        w, h = renderer.root.winfo_width(), renderer.root.winfo_height()
        path.parent.mkdir(parents=True, exist_ok=True)
        ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(path)
        return True
    except Exception as exc:  # pragma: no cover - diagnostic
        print(f"capture error {path.name}: {type(exc).__name__}: {exc}", file=sys.stderr)
        return False


def _snap(state, elapsed_ms=0):
    from startup_ui.engine import Snapshot

    return Snapshot(state=state, elapsed_ms=elapsed_ms)


def _timeline_stats(trace: list[dict], t0: float,
                    enter_start: float | None, fade_start: float | None) -> dict:
    rel = [{"t": (e["t"] - t0) * 1000.0, "alpha": e["alpha"], "y": e["y"], "h": e["h"]}
           for e in trace]
    fade_ms = (fade_start - t0) * 1000.0 if fade_start else None
    enter = [s for s in rel if fade_ms is None or s["t"] <= fade_ms]
    a0 = next((s for s in enter if s["alpha"] > 0.0), None)
    a1 = next((s for s in enter if s["alpha"] >= 0.999), None)
    enter_dur = (a1["t"] - a0["t"]) if a0 and a1 else None
    mid_enter = sum(1 for s in enter if 0.08 < s["alpha"] < 0.95)
    y0 = a0["y"] if a0 else None
    y1 = a1["y"] if a1 else None
    if fade_ms is None:
        fade_dur = None
        mid_fade = 0
    else:
        fade = [s for s in rel if s["t"] >= fade_ms]
        f_end = next((s for s in fade if s["alpha"] <= 0.02), None)
        if f_end is None and fade:
            f_end = fade[-1]
        fade_dur = (f_end["t"] - fade_ms) if f_end else None
        mid_fade = sum(1 for s in fade if 0.05 < s["alpha"] < 0.95)
    return {
        "trace_points": len(rel),
        "enter_duration_ms": enter_dur,
        "enter_intermediate_samples": mid_enter,
        "enter_y_start": y0,
        "enter_y_end": y1,
        "fade_duration_ms": fade_dur,
        "fade_intermediate_samples": mid_fade,
    }


def motion_session(with_shots: bool) -> dict:
    from startup_ui.render_tk import TkRenderer

    result: dict = {"frames": {}, "analysis": {}}
    renderer = TkRenderer(always_on_top=True, reduced_motion=False)
    renderer.trace_enabled = True
    root = renderer.root
    t0 = time.monotonic()
    result["first_geometry"] = renderer.first_geometry
    result["screen"] = [renderer.screen_w, renderer.screen_h]
    result["scale"] = renderer._scale
    result["logical"] = [renderer.logical_w, renderer.logical_h]
    renderer.update_snapshot(_snap("WAITING", 0))

    marks = {"enter1": False, "enter2": False, "enter3": False,
             "breath": False, "ready": False, "fade": False}

    def capture(name: str) -> None:
        if with_shots and renderer.is_alive() and not marks[name]:
            marks[name] = True
            result["frames"][name] = str(FRAMES / f"{name}.png")
            _grab(renderer, FRAMES / f"{name}.png")

    def frame_watch() -> None:
        if not renderer.is_alive():
            return
        a = renderer._alpha
        if 0.18 <= a <= 0.45:
            capture("enter1")
        if 0.55 <= a <= 0.80:
            capture("enter2")
        if a >= 0.999:
            capture("enter3")
        if with_shots:
            root.after(10, frame_watch)

    def capture_breath() -> None:
        capture("breath")
        if with_shots:
            result["analysis"]["breathing"] = analyze(renderer)
            result["breathing_geom"] = root.geometry()

    def capture_ready() -> None:
        capture("ready")
        if with_shots:
            result["analysis"]["ready"] = analyze(renderer)
            result["ready_geom"] = root.geometry()
            result["ready_rect"] = [root.winfo_rootx(), root.winfo_rooty(),
                                    root.winfo_width(), root.winfo_height()]

    def frame_watch_fade() -> None:
        if renderer.is_alive() and 0.15 <= renderer._alpha <= 0.55:
            capture("fade")
        if with_shots and renderer.is_alive():
            root.after(8, frame_watch_fade)

    if with_shots:
        root.after(5, frame_watch)
        root.after(5, frame_watch_fade)
    root.after(360, lambda: renderer.update_snapshot(_snap("RUNNING", 700)))
    root.after(900, capture_breath)
    root.after(1150, lambda: renderer.update_snapshot(_snap("READY_CLOSING", 1500)))
    root.after(1320, capture_ready)
    root.after(1600, lambda: renderer.fade_out(180))
    root.after(2400, renderer.close)
    try:
        root.mainloop()
    except Exception as exc:  # pragma: no cover - diagnostic
        result["mainloop_error"] = f"{type(exc).__name__}: {exc}"
    result["timeline"] = _timeline_stats(
        renderer.trace, t0, renderer._enter_start, renderer._fade_start
    )
    result["trace_dbg"] = [
        [round((e["t"] - t0) * 1000.0, 1), round(e["alpha"], 4), e["y"]]
        for e in renderer.trace
    ]
    return result


def hold_session() -> dict:
    from startup_ui.render_tk import TkRenderer

    result: dict = {"frames": {}, "analysis": {}}
    renderer = TkRenderer(always_on_top=True, reduced_motion=False)
    root = renderer.root
    result["logical"] = [renderer.logical_w, renderer.logical_h]
    result["first_geometry"] = renderer.first_geometry
    renderer.update_snapshot(_snap("FAILED_HOLD", 2500))

    def capture_hold() -> None:
        result["analysis"]["hold"] = analyze(renderer)
        result["hold_h_logical"] = round(renderer._cur_h_logical, 2)
        result["hold_geom"] = root.geometry()
        result["hold_rect"] = [root.winfo_rootx(), root.winfo_rooty(),
                               root.winfo_width(), root.winfo_height()]
        result["frames"]["hold"] = str(FRAMES / "hold.png")
        _grab(renderer, FRAMES / "hold.png")

    root.after(700, capture_hold)
    root.after(1400, renderer.close)
    try:
        root.mainloop()
    except Exception as exc:  # pragma: no cover - diagnostic
        result["mainloop_error"] = f"{type(exc).__name__}: {exc}"
    return result


def _mode() -> str | None:
    if "--mode" in sys.argv:
        return sys.argv[sys.argv.index("--mode") + 1]
    return None


def _run_sub(mode: str) -> dict:
    path = OUT / f"_{mode}.json"
    try:
        path.unlink()
    except FileNotFoundError:
        pass
    proc = subprocess.run(
        [sys.executable, str(pathlib.Path(__file__).resolve()), "--mode", mode],
        capture_output=True, text=True, timeout=60,
    )
    if proc.returncode != 0:
        print(proc.stdout, proc.stderr, file=sys.stderr)
        raise RuntimeError(f"{mode} session failed rc={proc.returncode}")
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    mode = _mode()
    if mode in ("motion-trace", "motion-shots", "hold"):
        OUT.mkdir(parents=True, exist_ok=True)
        if mode == "hold":
            data = hold_session()
        else:
            data = motion_session(with_shots=(mode == "motion-shots"))
        (OUT / f"_{mode}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return 0

    FRAMES.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    threading.Thread(target=_watchdog, daemon=True).start()

    red = judge(OLD)
    green = judge(NEW)
    trace_run = _run_sub("motion-trace")
    shots_run = _run_sub("motion-shots")
    hold = _run_sub("hold")
    stats = trace_run["timeline"]

    sw, sh = trace_run["screen"]
    scale = trace_run["scale"]
    lw, lh = trace_run["logical"]
    expected_w = int(round(lw * scale))
    expected_h = int(round(lh * scale))
    cx = (sw - expected_w) // 2
    cy = (sh - expected_h) // 2
    rect = shots_run.get("ready_rect")
    centered = None
    if rect:
        wx, wy, ww, wh = rect
        centered = abs((wx + ww / 2) - sw / 2) <= 3 and abs((wy + wh / 2) - sh / 2) <= 3

    first_geom = trace_run["first_geometry"]
    no_top_left = f"+{cx}+{cy}" in first_geom and not first_geom.endswith("+0+0")

    ready_an = shots_run["analysis"].get("ready", {})
    breath_an = shots_run["analysis"].get("breathing", {})
    hold_an = hold["analysis"].get("hold", {})
    single_line_ok = (
        not ready_an.get("main_overlaps")
        and not ready_an.get("out_of_bounds")
        and not breath_an.get("main_overlaps")
    )
    hold_ok = (
        bool(hold_an)
        and not hold_an.get("main_overlaps")
        and lh < hold.get("hold_h_logical", 0)
    )

    checks = {
        "red_old_fails": bool(red),
        "green_new_passes": green == [],
        "compact_area_ratio": round((lw * lh) / (380 * 200), 4),
        "much_smaller_than_380x200": lw * lh < 0.40 * 380 * 200,
        "centered": bool(centered),
        "no_top_left_flash": bool(no_top_left),
        "enter_eased_130_340ms": bool(stats["enter_duration_ms"]
                                      and 130 <= stats["enter_duration_ms"] <= 340),
        "enter_has_intermediate_frames": stats["enter_intermediate_samples"] >= 3,
        "enter_y_moves_down_to_center": bool(
            stats["enter_y_start"] is not None
            and stats["enter_y_end"] is not None
            and stats["enter_y_start"] >= stats["enter_y_end"]
        ),
        "fade_eased_120_260ms": bool(stats["fade_duration_ms"]
                                    and 120 <= stats["fade_duration_ms"] <= 260),
        "fade_has_intermediate_frames": stats["fade_intermediate_samples"] >= 2,
        "single_line_no_overlap": bool(single_line_ok),
        "hold_expands_second_row": bool(hold_ok),
        "screenshots_present": all(
            pathlib.Path(p).exists() for p in
            list(shots_run["frames"].values()) + list(hold["frames"].values())
        ),
    }
    ok = all(checks.values())

    report = {
        "ok": ok,
        "checks": checks,
        "red_first": {"old_problems": red, "new_problems": green},
        "window": {
            "screen": [sw, sh],
            "logical": [lw, lh],
            "expected_px": [expected_w, expected_h],
            "expected_center": [cx, cy],
            "first_geometry": first_geom,
            "ready_rect_xywh": rect,
            "hold_geometry": hold.get("hold_geom"),
            "hold_h_logical": hold.get("hold_h_logical"),
        },
        "timeline": stats,
        "analysis": {
            "breathing": breath_an,
            "ready": ready_an,
            "hold": hold_an,
        },
        "frames": {**shots_run["frames"], **hold["frames"]},
    }
    (OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# f43 ui5 — splash 单行 / 居中 / 柔和 证据",
        "",
        f"- verdict: **{'PASS' if ok else 'FAIL'}**",
        f"- 窗口逻辑尺寸: {lw}×{lh}（旧 380×200；面积比 {checks['compact_area_ratio']}）",
        f"- 屏幕: {sw}×{sh} · expected px: {expected_w}×{expected_h} · expected center: {cx},{cy}",
        f"- 首次 geometry: `{first_geom}`（no_top_left_flash={checks['no_top_left_flash']}）",
        f"- ready rect(x,y,w,h): {rect}（centered={checks['centered']}）",
        f"- 入场: {stats['enter_duration_ms']}ms, 中间帧 {stats['enter_intermediate_samples']}，Y {stats['enter_y_start']}→{stats['enter_y_end']}",
        f"- 淡出: {stats['fade_duration_ms']}ms, 中间帧 {stats['fade_intermediate_samples']}",
        f"- 单行无重叠/无越界: {checks['single_line_no_overlap']}",
        f"- hold 扩展第二行: {checks['hold_expands_second_row']} (h_logical={hold.get('hold_h_logical')})",
        f"- 红先证: old -> {red}；new -> {green or 'PASS'}",
        "",
        "## checks",
        *[f"- {k}: {v}" for k, v in checks.items()],
        "",
        "## frames",
        *[f"- {k}: {v}" for k, v in report["frames"].items()],
    ]
    (OUT / "RESULTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({"ok": ok, "checks": checks}, ensure_ascii=False, indent=2))
    _done.set()
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
