# -*- coding: utf-8 -*-
"""f43 ui2 evidence: capture the *runtime* startup UI states (no product truth).

Dev evidence tool only.  Renders startup_ui.render_tk.TkRenderer with runtime
snapshots and saves PNGs to test_reports/f43/ui2/.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[3]
MOD = ROOT / "modules" / "模块0_核适配层"
for p in (str(MOD), str(MOD / "startup_ui" / "tests")):
    if p not in sys.path:
        sys.path.insert(0, p)

from startup_ui import runtime_engine  # noqa: E402
from startup_ui.render_tk import TkRenderer  # noqa: E402
from startup_ui.runtime_events import RuntimeEventStream  # noqa: E402

import runtime_fixtures as fx  # noqa: E402

OUT = ROOT / "test_reports" / "f43" / "ui2"


def _snap(events, prewarm_expected=False):
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    rt = runtime_engine.evaluate(stream.events, stream.anomalies)
    return runtime_engine.to_display_snapshot(rt, prewarm_expected=prewarm_expected)


def _scenarios():
    success = _snap(fx.build_prewarm_only()[:5], prewarm_expected=True)
    ready = _snap(fx.build_prewarm_only())
    degraded = _snap(fx.build_prewarm_degraded())
    failed = _snap(fx.build_prewarm_skipped())
    chatbox = _snap(fx.build_chatbox_only())
    # timeout: force the runtime to UNDECIDABLE (cannot confirm)
    rt = runtime_engine.evaluate(*_stream(fx.build_chatbox_only()))
    rt = runtime_engine.with_undecidable(rt, "无法确认状态（25 秒无新进展）")
    undecidable = runtime_engine.to_display_snapshot(rt)
    return [
        ("2_success.png", success, False),
        ("3_ready.png", ready, False),
        ("4_degraded.png", degraded, False),
        ("5_failed.png", failed, False),
        ("6_timeout.png", undecidable, False),
        ("7_chatbox_only.png", chatbox, False),
        ("8_details.png", failed, True),
    ]


def _stream(events):
    stream = RuntimeEventStream()
    for ev in events:
        stream.feed_obj(ev)
    return stream.events, stream.anomalies


def _capture(name, snap, details=False):
    from PIL import ImageGrab

    renderer = TkRenderer(width=528, height=384, always_on_top=True)
    renderer.set_mock(False)
    renderer.update_snapshot(snap)
    renderer._show_details = details
    if snap.state == runtime_engine.bringup_engine.DEGRADED_HOLD:
        renderer.set_mock(False)
    out = OUT / name
    result = {"ok": False}

    def raise_window():
        try:
            renderer.root.deiconify()
            renderer.root.lift()
            renderer.root.attributes("-topmost", True)
            renderer.root.focus_force()
            renderer.root.update_idletasks()
            renderer.root.update()
        except Exception:
            pass

    def do_capture():
        try:
            raise_window()
            renderer._draw()
            renderer.root.update()
            x = renderer.root.winfo_rootx()
            y = renderer.root.winfo_rooty()
            w = renderer.root.winfo_width()
            h = renderer.root.winfo_height()
            out.parent.mkdir(parents=True, exist_ok=True)
            ImageGrab.grab(bbox=(x, y, x + w, y + h)).save(out)
            result["ok"] = True
        finally:
            renderer.root.after(50, renderer.root.destroy)

    renderer.root.after(150, raise_window)
    renderer.root.after(700, do_capture)
    try:
        renderer.root.mainloop()
    except Exception:
        pass
    return result["ok"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ok = 0
    for name, snap, details in _scenarios():
        got = _capture(name, snap, details)
        print(("saved" if got else "FAILED"), name, "state=", snap.state,
              f"{snap.progress_done}/{snap.progress_total}")
        ok += 1 if got else 0
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
