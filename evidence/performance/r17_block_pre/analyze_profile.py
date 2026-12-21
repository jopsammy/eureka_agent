# -*- coding: utf-8 -*-
"""R17-BLOCK-PRE: offline attribution of a timing_decomp case (read-only).

Inputs (same case dir):
  * timing_decomp.json  -> t_click / t_main / t_ui, f02m marks, longtasks, profile_meta,
                           profile_start_epoch / profile_stop_epoch
  * profile.cpuprofile  -> V8 CPU profile (only present when R17_PROFILE=on)

Outputs (stdout + <case>/attribution.json):
  * longtask coverage of each f02m segment (proves busy-vs-waiting)
  * per-segment self-time top-N functions (epoch-aligned via profile start/stop anchors)

Discipline: read-only; no product writes. Numbers are attribution, not KPI.
"""
from __future__ import annotations

import json
import os
import sys


def load(case_dir):
    td = json.load(open(os.path.join(case_dir, "timing_decomp.json"), encoding="utf-8"))
    prof_path = os.path.join(case_dir, "profile.cpuprofile")
    prof = None
    if os.path.isfile(prof_path):
        prof = json.load(open(prof_path, encoding="utf-8"))
    return td, prof


def f02(td):
    cap = (td.get("inner") or {}).get("capture") or {}
    return cap.get("f02m") or {}


def marks_for(m, stage, sid):
    return (m.get(stage) or {}).get(sid)


def segments(td):
    """Derive the four B_render sub-segments from the recorded marks."""
    m = f02(td)
    t_main = td.get("t_main")
    t_click = td.get("t_click")
    t_ui = td.get("t_ui")
    root_id = ((td.get("inner") or {}).get("root") or {}).get("cherry")
    rs = m.get("render_start") or {}
    sib_id = None
    for k, v in rs.items():
        if k != root_id:
            sib_id = k
            break
    out = []
    if None not in (t_click, t_main):
        out.append(("click_to_t_main(main)", t_click, t_main))
    if sib_id:
        out.append(("pre(t_main->sibling_route_chunk)", t_main, marks_for(m, "route_chunk", sib_id)))
        out.append(("sibling_render_start->iso_layout",
                    marks_for(m, "render_start", sib_id), marks_for(m, "iso_layout", sib_id)))
        out.append(("sibling_label_end->label_layout",
                    marks_for(m, "label_end", sib_id), marks_for(m, "label_layout", sib_id)))
        out.append(("sibling_iso_layout->root_recvAt",
                    marks_for(m, "iso_layout", sib_id),
                    ((td.get("inner") or {}).get("capture") or {}).get("apiRecord")
                    and None))
        out.append(("sibling_iso_layout->f02_evt_first",
                    marks_for(m, "iso_layout", sib_id),
                    min((m.get("evt") or {}).values()) if (m.get("evt") or {}) else None))
    if None not in (t_main, marks_for(m, "render_start", root_id)):
        out.append(("t_main->root_render_start(=notify_gap)", t_main,
                    marks_for(m, "render_start", root_id)))
    if None not in (marks_for(m, "render_start", root_id), t_ui):
        out.append(("root_render_start->t_ui(render_ms)", marks_for(m, "render_start", root_id), t_ui))
    return [(n, a, b) for (n, a, b) in out if a is not None and b is not None]


def longtask_coverage(td, segs):
    lt = ((td.get("longtasks") or {}).get("lt")) or []
    rows = []
    for name, a, b in segs:
        span = b - a
        covered = 0.0
        inside = []
        for e in lt:
            s, d = e.get("at"), e.get("dur")
            if s is None or d is None:
                continue
            e0, e1 = s, s + d
            ov = max(0.0, min(b, e1) - max(a, e0))
            if ov > 0:
                covered += ov
                inside.append({"at": round(s, 1), "dur": round(d, 1), "overlap": round(ov, 1)})
        rows.append({"segment": name, "span_ms": round(span, 1),
                     "longtask_overlap_ms": round(covered, 1),
                     "overlap_ratio": round(covered / span, 3) if span > 0 else None,
                     "longtasks": inside})
    return rows


def profile_epoch_offset(td, prof):
    """Map V8 profile ticks (us, monotonic) -> epoch ms using the recorded anchors."""
    meta = td.get("profile_meta") or {}
    st, en = meta.get("startTime_us"), meta.get("endTime_us")
    es, ee = td.get("profile_start_epoch"), td.get("profile_stop_epoch")
    if None in (st, en, es, ee) or en <= st:
        return None
    scale = (ee - es) / ((en - st) / 1000.0)
    return {"start_epoch_ms": es, "start_tick_us": st, "scale": scale,
            "wall_ms": ee - es, "profile_ms": (en - st) / 1000.0}

    # epoch(t_us) = es + (t_us - st)/1000 * scale


def build_nodes(prof):
    nodes = {}
    for n in prof.get("nodes") or []:
        cf = n.get("callFrame") or {}
        nodes[n.get("id")] = {
            "fn": cf.get("functionName") or "(anonymous)",
            "url": (cf.get("url") or "").split("?")[0],
            "line": (cf.get("lineNumber") or 0) + 1,
            "col": (cf.get("columnNumber") or 0) + 1,
            "parent": n.get("parent"),
        }
    return nodes


def self_time(nodes, prof):
    """Return [{t_us_cum, dur_us, node}] per sample (chronological)."""
    samples = prof.get("samples") or []
    deltas = prof.get("timeDeltas") or []
    st = (prof.get("startTime") or 0)
    rows = []
    t = st
    for i, sid in enumerate(samples):
        d = deltas[i] if i < len(deltas) else 0
        rows.append({"t_us": t, "dur_us": d, "node": nodes.get(sid)})
        t += d
    return rows


def top_for_window(rows, nodes, a_ms, b_ms, off, limit=12):
    a_us = off["start_tick_us"] + ((a_ms - off["start_epoch_ms"]) / off["scale"]) * 1000.0
    b_us = off["start_tick_us"] + ((b_ms - off["start_epoch_ms"]) / off["scale"]) * 1000.0
    agg = {}
    total = 0.0
    for r in rows:
        if a_us <= r["t_us"] < b_us:
            n = r["node"] or {}
            key = (n.get("fn"), n.get("url"), n.get("line"))
            agg[key] = agg.get(key, 0.0) + r["dur_us"] / 1000.0
            total += r["dur_us"] / 1000.0
    top = sorted(agg.items(), key=lambda kv: -kv[1])[:limit]
    return {"window_ms": round(b_ms - a_ms, 1), "attributed_ms": round(total, 1),
            "top": [{"fn": k[0], "at": "%s:%s" % ((k[1] or "?"), k[2]), "ms": round(v, 1)}
                    for k, v in top]}


def main():
    case_dir = sys.argv[1] if len(sys.argv) > 1 else "."
    td, prof = load(case_dir)
    segs = segments(td)
    out = {"case_id": td.get("case_id"), "verdict": td.get("verdict"),
           "t_click": td.get("t_click"), "t_main": td.get("t_main"),
           "t_ui": td.get("t_ui"),
           "metrics": td.get("metrics"),
           "segments": [{"name": n, "a": round(a, 1), "b": round(b, 1), "ms": round(b - a, 1)}
                        for n, a, b in segs],
           "longtask_coverage": longtask_coverage(td, segs)}
    if prof:
        off = profile_epoch_offset(td, prof)
        out["profile_offset"] = off
        if off:
            nodes = build_nodes(prof)
            rows = self_time(nodes, prof)
            out["windows"] = [dict(segment=n, **top_for_window(rows, nodes, a, b, off))
                              for n, a, b in segs]
    path = os.path.join(case_dir, "attribution.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1)[:12000])
    print("\nwrote", path)


if __name__ == "__main__":
    main()
