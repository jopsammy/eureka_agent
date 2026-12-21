"""Capture real Tk splash screenshots + structural checks (f43 A+ evidence).

This is a *developer evidence tool*, not part of the runtime path.  It renders
the actual :class:`startup_ui.render_tk.TkRenderer` with deterministic snapshots
and saves PNGs plus a JSON report that pins:

* structural non-overlap of the single-column main texts (wordmark / status /
  subline) — the A+ "不重叠" guarantee;
* forbidden-word scan over every text item that reaches the user surface
  (pid/port/http/seq/phase_id/evidence/UNDECIDABLE/percent/progress ...).

It never starts dev, never writes the event file, and never touches the network.

Usage::

    python modules\\模块0_核适配层\\startup_ui\\tools\\capture_screenshots.py \
        --out-dir runtime/f43/ui4/splash
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve()
_PKG_PARENT = _HERE.parent.parent.parent  # .../modules/模块0_核适配层
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))

from startup_ui import mock_events  # noqa: E402
from startup_ui.engine import evaluate  # noqa: E402
from startup_ui.events import EventStream  # noqa: E402

# f43 §5.4 forbidden-word list (user surface must never show these).
FORBIDDEN = (
    "phase_id",
    "seq",
    "evidence_ref",
    "evidence",
    "UNDECIDABLE",
    "honest probe",
    "http",
    "pid",
    "port",
    "%",
    "预计剩余",
    "剩余时间",
    "进度条",
    "加载中",
    "演示",
    "mock",
)

BUTTON_TAGS = {"btn_close", "btn_stop", "btn_continue", "btn_retry", "btn_log"}


def _snapshot(scenario: str, prefix: int | None = None):
    events = mock_events.build(scenario)
    if prefix is not None:
        events = events[:prefix]
    stream = EventStream()
    for ev in events:
        stream.feed_obj(ev)
    return evaluate(stream.events, stream.anomalies, stream.phase_order)


def _intersects(a, b) -> bool:
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    return not (ax1 <= bx0 or bx1 <= ax0 or ay1 <= by0 or by1 <= ay0)


def _analyze(renderer) -> dict:
    c = renderer.canvas
    w = int(c.winfo_width())
    h = int(c.winfo_height())
    items = c.find_all()
    text_items = []
    ovals = []
    for item in items:
        tags = set(c.gettags(item))
        if c.type(item) == "text":
            text = c.itemcget(item, "text")
            bbox = c.bbox(item)
            text_items.append(
                {"text": text, "bbox": list(bbox) if bbox else None, "tags": sorted(tags)}
            )
        elif c.type(item) == "oval":
            bbox = c.bbox(item)
            ovals.append({"bbox": list(bbox) if bbox else None})

    # Main column texts = text items that are not part of a button.
    main = [t for t in text_items if not (set(t["tags"]) & BUTTON_TAGS) and t["bbox"]]
    overlaps = []
    for i in range(len(main)):
        for j in range(i + 1, len(main)):
            if _intersects(main[i]["bbox"], main[j]["bbox"]):
                overlaps.append([main[i]["text"], main[j]["text"]])

    out_of_bounds = [
        t["text"] for t in main if t["bbox"][0] < 0 or t["bbox"][1] < 0 or t["bbox"][2] > w or t["bbox"][3] > h
    ]
    all_text = " ".join(t["text"] for t in text_items)
    hits = [w for w in FORBIDDEN if w.lower() in all_text.lower()]
    return {
        "width": w,
        "height": h,
        "texts": text_items,
        "main_text_overlaps": overlaps,
        "out_of_bounds": out_of_bounds,
        "forbidden_hits": hits,
        "ok": not overlaps and not out_of_bounds and not hits,
    }


def _capture(scenario: str, out: pathlib.Path, prefix: int | None) -> dict:
    from PIL import ImageGrab

    from startup_ui.render_tk import TkRenderer

    snap = _snapshot(scenario, prefix)
    renderer = TkRenderer(always_on_top=True)
    renderer.update_snapshot(snap)
    result = {"scenario": scenario, "prefix": prefix, "state": snap.state, "ok": False, "png": None}

    def raise_window() -> None:
        try:
            renderer.root.deiconify()
            renderer.root.lift()
            renderer.root.attributes("-topmost", True)
            renderer.root.focus_force()
            renderer.root.update_idletasks()
            renderer.root.update()
        except Exception:
            pass

    def do_capture() -> None:
        try:
            raise_window()
            renderer._draw()
            renderer.root.update()
            result.update(_analyze(renderer))
            x = renderer.root.winfo_rootx()
            y = renderer.root.winfo_rooty()
            w = renderer.root.winfo_width()
            h = renderer.root.winfo_height()
            out.parent.mkdir(parents=True, exist_ok=True)
            img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
            img.save(out)
            result["png"] = str(out)
        except Exception as exc:  # pragma: no cover - diagnostic
            result["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            renderer.root.after(60, renderer.root.destroy)

    renderer.root.after(150, raise_window)
    renderer.root.after(900, do_capture)
    try:
        renderer.root.mainloop()
    except Exception as exc:  # pragma: no cover - diagnostic
        result["error"] = f"mainloop {type(exc).__name__}: {exc}"
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="runtime/f43/ui4/splash")
    args = parser.parse_args(argv)
    out_dir = pathlib.Path(args.out_dir)
    jobs = [
        ("running", "ok", 5, "splash_running.png"),
        ("ready", "ok", None, "splash_ready.png"),
        ("degraded", "degraded", None, "splash_degraded.png"),
        ("failed", "fail", None, "splash_failed.png"),
        ("undecidable", "gap", None, "splash_undecidable.png"),
    ]
    report = []
    ok = 0
    for name, scenario, prefix, filename in jobs:
        res = _capture(scenario, out_dir / filename, prefix)
        res["name"] = name
        report.append(res)
        print(f"{name}: state={res.get('state')} ok={res.get('ok')} png={res.get('png')}")
        ok += 1 if res.get("ok") else 0
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "splash_report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"report -> {out_dir / 'splash_report.json'} ({ok}/{len(jobs)} structural OK)")
    return 0 if ok == len(jobs) else 1


if __name__ == "__main__":
    raise SystemExit(main())
