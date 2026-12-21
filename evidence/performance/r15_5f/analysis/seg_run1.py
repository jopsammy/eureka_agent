"""R15.5f RUN1 (A_clean, --r155f-seg on) segment extraction + instrument self-check.

Reads only: r15_5f/arms/clean/out/cNN/timeline.json (+ cases/cNN/case.json when present).
Writes:     r15_5f/arms/clean/cases/cNN/r155f_seg.json
            r15_5f/analysis/seg_run1.json
            r15_5f/analysis/seg_health.json

Rule: this script produces DATA + shape-based candidate labels only.
It never decides product red/green and never invents segment causes.
"""

from __future__ import annotations

import json
import statistics
from pathlib import Path

ROOT = Path(r"D:\eureka_agent")
ARM = ROOT / "test_reports" / "r15_5f" / "arms" / "clean"
OUT = ARM / "out"
CASES = ARM / "cases"
ANALYSIS = ROOT / "test_reports" / "r15_5f" / "analysis"

TERMINAL_ATTRS = ("data-cluster-state", "data-cluster-terminated")
LABEL_R_READ_PCT = 60.0       # contract prompt: reads >= 60% of D_DOM
LABEL_U_UNACCOUNTED_PCT = 20.0
LABEL_W1_MS = 3.0             # prompt: terminal attr write <= commit+3ms
BUCKET_MS = 5.0


def load(p: Path):
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def overlap_ms(t0, t1, lo, hi):
    a = max(float(t0), float(lo))
    b = min(float(t1), float(hi))
    return max(0.0, b - a)


def analyse_case(case_id: str):
    tl_path = OUT / case_id / "timeline.json"
    rec = {"case": case_id, "timeline": str(tl_path), "valid": False}
    if not tl_path.is_file():
        rec["status"] = "MISSING_TIMELINE"
        return rec, None
    tl = load(tl_path)
    samples = tl.get("samples") or []
    s = samples[0] if samples else {}
    install = tl.get("r155f_seg_install") or {}
    seg = s.get("r155f_seg") or {}
    marks = s.get("marks") or {}
    cid = s.get("child_cherry")
    rm = s.get("r13_metrics") or {}
    inputs = rm.get("inputs") or {}
    metrics = {k: (v or {}).get("value") if isinstance(v, dict) else None
               for k, v in (rm.get("metrics") or {}).items()}
    t_commit = inputs.get("t_commit")
    t_ui = inputs.get("t_ui")
    d_dom = metrics.get("D_DOM")

    # instrumentation facts (from the probe result object)
    wraps = install.get("wraps") or []
    errors = install.get("errors") or []
    flag = tl.get("r155f_seg_flag")
    counts = seg.get("counts") or {}
    checks = {
        "flag_on": flag == "on",
        "install_ok": install.get("ok") is True,
        "wraps_setAttribute": "Element.setAttribute" in wraps,
        "wraps_removeAttribute": "Element.removeAttribute" in wraps,
        "no_MutationObserver_error": not any("MutationObserver" in str(e) for e in errors),
        "seg_present": seg.get("present") is True,
        "seg_attrs_gt0": isinstance(counts.get("attrs"), int) and counts.get("attrs", 0) > 0,
        "t_commit_present": isinstance(t_commit, (int, float)),
        "t_ui_present": isinstance(t_ui, (int, float)),
    }
    if isinstance(d_dom, (int, float)) and isinstance(t_commit, (int, float)) and isinstance(t_ui, (int, float)):
        checks["d_dom_matches_t_ui_minus_commit"] = abs(float(d_dom) - (float(t_ui) - float(t_commit))) <= 0.6
    else:
        checks["d_dom_matches_t_ui_minus_commit"] = False
    health_fail = [k for k, v in checks.items() if not v]
    rec["seg_health"] = {"ok": not health_fail, "checks": checks, "failures": health_fail,
                         "wraps_n": len(wraps), "errors": errors[:10]}
    rec["sample_status"] = s.get("status")
    rec["sample_reason"] = s.get("reason")
    rec["metrics"] = {k: metrics.get(k) for k in
                      ("D_DOM", "A_main", "B_render", "D_commit", "D_total", "D_abort")}
    rec["t_commit"] = t_commit
    rec["t_ui"] = t_ui
    rec["t_store_post"] = inputs.get("t_store_post")
    rec["vm"] = (marks.get("vm") or {}).get(cid) if isinstance(marks.get("vm"), dict) else None
    rec["label_layout"] = ((marks.get("label_layout") or {}).get(cid)
                           if isinstance(marks.get("label_layout"), dict) else None)

    if not rec["seg_health"]["ok"] or not isinstance(t_commit, (int, float)) or not isinstance(t_ui, (int, float)):
        rec["verdict"] = "UNDECIDABLE(seg_instrumentation_%s)" % ",".join(health_fail or ["no_window"])
        return rec, {"case": case_id, "seg": seg, "health": rec["seg_health"], "kept": False}

    # ---- window arithmetic (seg times are in the same timeOrigin+now() space as marks)
    win_from = t_commit - 60.0
    win_to = t_ui + 80.0
    rel = lambda t: round(float(t) - float(t_commit), 3)

    attrs = [a for a in (seg.get("attrs") or []) if isinstance(a.get("t0"), (int, float))]
    reads = [r for r in (seg.get("reads") or []) if isinstance(r.get("t0"), (int, float))]
    storage = [x for x in (seg.get("storage") or []) if isinstance(x.get("t0"), (int, float))]
    events = [e for e in (seg.get("events") or []) if isinstance(e.get("t"), (int, float))]
    mut = [m for m in (seg.get("mut") or []) if isinstance(m.get("t"), (int, float))]
    raf = [r for r in (seg.get("raf") or []) if isinstance(r.get("t"), (int, float))]
    lt = [x for x in (seg.get("lt") or []) if isinstance(x.get("start"), (int, float))]

    by_name = {}
    for a in attrs:
        by_name[a["name"]] = by_name.get(a["name"], 0) + 1
    attrs_sorted = sorted(attrs, key=lambda a: a["t0"])
    after = [a for a in attrs_sorted if float(a["t0"]) > float(t_commit)]
    terminal = [a for a in attrs_sorted if a["name"] in TERMINAL_ATTRS]
    terminal_times = {n: [rel(a["t0"]) for a in terminal if a["name"] == n] for n in TERMINAL_ATTRS}

    # write batches in 5ms buckets (bucket origin = commit)
    buckets = {}
    for a in attrs_sorted:
        b = int((float(a["t0"]) - float(t_commit)) // BUCKET_MS) * int(BUCKET_MS)
        buckets[b] = buckets.get(b, 0) + 1
    write_batches = sorted(({"bucket_rel_ms": k, "count": v} for k, v in buckets.items()),
                           key=lambda x: -x["count"])[:10]

    # reads: slowest 10 + in-D_DOM accumulation
    read_dur = [{"dur": round(float(r["t1"]) - float(r["t0"]), 3),
                 "t0_rel_commit": rel(r["t0"]),
                 "id": r.get("id") or "", "tag": r.get("tag") or "",
                 "sel": r.get("sel") or ""} for r in reads
                if isinstance(r.get("t1"), (int, float))]
    slowest = sorted(read_dur, key=lambda x: -x["dur"])[:10]
    read_ms_in_dom = sum(overlap_ms(r["t0"], r["t1"], t_commit, t_ui) for r in reads
                         if isinstance(r.get("t1"), (int, float)))
    attrs_ms_in_dom = sum(overlap_ms(a["t0"], a["t1"], t_commit, t_ui) for a in attrs
                          if isinstance(a.get("t1"), (int, float)))
    storage_ms_in_dom = sum(overlap_ms(x["t0"], x["t1"], t_commit, t_ui) for x in storage
                            if isinstance(x.get("t1"), (int, float)))
    read_pct = round(100.0 * read_ms_in_dom / d_dom, 1) if d_dom else None
    accounted = read_ms_in_dom + attrs_ms_in_dom + storage_ms_in_dom
    unaccounted = max(0.0, float(d_dom) - accounted)
    unaccounted_pct = round(100.0 * unaccounted / float(d_dom), 1) if d_dom else None

    # ---- shape-only candidate labels ----------------------------------------
    labels = []
    if terminal_times["data-cluster-state"] or terminal_times["data-cluster-terminated"]:
        first_terminal = min([x for v in terminal_times.values() for x in v])
        if first_terminal <= LABEL_W1_MS:
            labels.append("W1_write_before_commit")
        else:
            labels.append("W2_write_after_commit")
    if read_pct is not None and read_pct >= LABEL_R_READ_PCT:
        labels.append("R_reads_dominate")
    if storage or events:
        labels.append("S_storage_or_event")
    if unaccounted_pct is not None and unaccounted_pct > LABEL_U_UNACCOUNTED_PCT:
        labels.append("U_unaccounted")

    # write/event split against the commit task boundary (t_ui)
    d_dom_f = float(d_dom) if isinstance(d_dom, (int, float)) else None
    attrs_split = {
        "pre_commit": [a for a in attrs_sorted if float(a["t0"]) <= float(t_commit)],
        "in_task": [a for a in attrs_sorted
                    if float(a["t0"]) > float(t_commit) and (d_dom_f is None or rel(a["t0"]) <= d_dom_f)],
        "after_task": [a for a in attrs_sorted if d_dom_f is not None and rel(a["t0"]) > d_dom_f],
    }
    vm_abs = (marks.get("vm") or {}).get(cid) if isinstance(marks.get("vm"), dict) else None
    paint_abs = (marks.get("paint") or {}).get(cid) if isinstance(marks.get("paint"), dict) else None

    rec.update({
        "window": {"from_rel_commit": rel(win_from), "to_rel_ui": rel(win_to),
                   "from_abs": win_from, "to_abs": win_to},
        "segments_rel": {
            "commit_to_vm": (round(float(vm_abs) - float(t_commit), 3) if isinstance(vm_abs, (int, float)) else None),
            "vm_to_ui": (round(float(t_ui) - float(vm_abs), 3) if isinstance(vm_abs, (int, float)) else None),
            "commit_to_ui": (round(float(t_ui) - float(t_commit), 3) if isinstance(t_ui, (int, float)) else None),
            "ui_to_paint": (round(float(paint_abs) - float(t_ui), 3)
                            if isinstance(paint_abs, (int, float)) and isinstance(t_ui, (int, float)) else None),
            "paint_rel_commit": (round(float(paint_abs) - float(t_commit), 3)
                                 if isinstance(paint_abs, (int, float)) else None),
        },
        "attrs_split": {
            "pre_commit_n": len(attrs_split["pre_commit"]),
            "in_task_n": len(attrs_split["in_task"]),
            "after_task_n": len(attrs_split["after_task"]),
            "in_task": [{"name": a["name"], "v": a.get("v"), "ms": rel(a["t0"])}
                        for a in attrs_split["in_task"]][:40],
            "after_task": [{"name": a["name"], "v": a.get("v"), "ms": rel(a["t0"])}
                           for a in attrs_split["after_task"]][:40],
        },
        "events_split": {
            "in_task_n": sum(1 for e in events if d_dom_f is not None and 0 <= rel(e["t"]) <= d_dom_f),
            "after_task_n": sum(1 for e in events if d_dom_f is not None and rel(e["t"]) > d_dom_f),
        },
        "dropped": seg.get("dropped"),
        "counts": counts,
        "attrs": {
            "n_in_window": len(attrs),
            "by_name": by_name,
            "first_ms": rel(attrs_sorted[0]["t0"]) if attrs_sorted else None,
            "last_ms": rel(attrs_sorted[-1]["t0"]) if attrs_sorted else None,
            "post_commit_n": len(after),
            "terminal_times_rel_commit": terminal_times,
            "after_commit": [{"name": a["name"], "v": a.get("v"), "ms": rel(a["t0"]),
                              "id": a.get("id") or ""} for a in after[:40]],
            "dur_sum_ms": round(sum(max(0.0, float(a["t1"]) - float(a["t0"])) for a in attrs
                                    if isinstance(a.get("t1"), (int, float))), 3),
        },
        "write_batches_5ms_top10": write_batches,
        "reads": {
            "n_in_window": len(reads),
            "dur_sum_ms": round(sum(x["dur"] for x in read_dur), 3),
            "in_d_dom_ms": round(read_ms_in_dom, 3),
            "pct_of_D_DOM": read_pct,
            "slowest10": slowest,
        },
        "storage": {"n": len(storage),
                    "items": [{"key": x.get("key"), "len": x.get("len"),
                               "dur": round(float(x["t1"]) - float(x["t0"]), 3),
                               "t_rel_commit": rel(x["t0"])} for x in storage]},
        "events": {"n": len(events),
                   "items": [{"type": e.get("type"), "t_rel_commit": rel(e["t"])} for e in events]},
        "mut": {"n_batches": len(mut),
                "records": sum(int(m.get("n") or 0) for m in mut),
                "items": [{"t_rel_commit": rel(m["t"]), "n": m.get("n"),
                           "ids": m.get("ids")} for m in mut]},
        "raf": {"n": len(raf),
                "items": [{"k": r.get("k"), "t_rel_commit": rel(r["t"])} for r in raf]},
        "lt": {"n": len(lt),
               "items": [{"start_rel_commit": rel(x["start"]), "dur": x.get("dur")} for x in lt],
               "max_dur": max([x.get("dur") or 0 for x in lt], default=0)},
        "accounting": {"read_ms_in_dom": round(read_ms_in_dom, 3),
                       "attr_ms_in_dom": round(attrs_ms_in_dom, 3),
                       "storage_ms_in_dom": round(storage_ms_in_dom, 3),
                       "accounted_ms": round(accounted, 3),
                       "unaccounted_ms": round(unaccounted, 3),
                       "unaccounted_pct": unaccounted_pct},
        "labels": labels,
        "verdict": "DATA_ONLY(no_product_conclusion)",
    })
    return rec, {"case": case_id, "seg": seg, "health": rec["seg_health"], "kept": True}


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    results, health_rows = [], []
    for out_dir in sorted(p for p in OUT.glob("c*") if p.is_dir()):
        cid = out_dir.name
        rec, payload = analyse_case(cid)
        results.append(rec)
        if payload:
            CASES.mkdir(parents=True, exist_ok=True)
            (CASES / cid).mkdir(parents=True, exist_ok=True)
            slim = {
                "case": cid,
                "result_flags": {"r155f_seg_flag": payload["health"]["checks"]["flag_on"],
                                 "install": payload["health"]["checks"]["install_ok"]},
                "window": rec.get("window"),
                "t_commit": rec.get("t_commit"),
                "t_ui": rec.get("t_ui"),
                "seg": payload["seg"],
            }
            with open(CASES / cid / "r155f_seg.json", "w", encoding="utf-8") as fh:
                json.dump(slim, fh, ensure_ascii=False, indent=1)
        health_rows.append({"case": cid, "ok": rec["seg_health"]["ok"],
                            "failures": rec["seg_health"]["failures"],
                            "verdict": rec.get("verdict")})

    valid = [r for r in results if r["seg_health"]["ok"] and r.get("metrics", {}).get("D_DOM") is not None]

    def p50(key, rows):
        vals = [r["metrics"][key] for r in rows if isinstance(r["metrics"].get(key), (int, float))]
        return round(statistics.median(vals), 2) if vals else None

    label_counts = {}
    for r in valid:
        for lab in r.get("labels") or []:
            label_counts[lab] = label_counts.get(lab, 0) + 1

    summary = {
        "arm": "clean",
        "seg_flag": "on",
        "attempted": len(results),
        "valid": len(valid),
        "invalid": [{"case": r["case"], "verdict": r.get("verdict"),
                     "sample_status": r.get("sample_status"),
                     "sample_reason": r.get("sample_reason")} for r in results if r not in valid],
        "p50": {k: p50(k, valid) for k in ("D_DOM", "D_commit", "A_main", "B_render", "D_total")},
        "label_counts": label_counts,
        "samples": results,
        "note": ("data + shape-only candidate labels; no product red/green; "
                 "seg instrumentation active for every sample (observer effect not separated in this run)"),
    }
    with open(ANALYSIS / "seg_run1.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    with open(ANALYSIS / "seg_health.json", "w", encoding="utf-8") as fh:
        json.dump({"rows": health_rows}, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"attempted": summary["attempted"], "valid": summary["valid"],
                      "p50": summary["p50"], "labels": label_counts,
                      "invalid": summary["invalid"]}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
