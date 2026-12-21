# -*- coding: utf-8 -*-
"""R18_CHILD3 host-correlation + tail A_ker/B_render recompute (read-only).

For batch <batch>:
  - read samples.jsonl (valid child samples)
  - read cdp_health.jsonl for per-case avail_MB (start/end)
  - for each case read run/stop_pilot.json -> child_stop_target_kernel
  - read kernel truth DB event.session.terminal appended_at_ms (child target, first terminal)
    A_ker = t_kernel_terminal - t_stop ; B_render = t_ui - t_kernel_terminal
  - classify tail (D_total >= 300) vs fast, correlate with avail, per-segment position
  - recompute nearest-rank stats and compare to SUMMARY.json

Never fabricates: missing pieces are recorded as null with a reason.
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import sys

ROOT = r"D:\eureka_agent"
RUNS = os.path.join(ROOT, "test_reports", "r17_rerun_v4_20261122", "runs")
TRUTH_DB = os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                        "kernel-data-70", "truth_eureka.db")
TAIL_MS = 300.0


def _finite(v):
    try:
        return v is not None and math.isfinite(float(v))
    except (TypeError, ValueError):
        return False


def nearest_rank(sorted_vals, p):
    n = len(sorted_vals)
    if n == 0:
        return None
    rank = max(1, min(n, int(math.ceil(p * n))))
    return sorted_vals[rank - 1]


def stats(values):
    vals = sorted(float(v) for v in values if _finite(v))
    n = len(vals)
    if n == 0:
        return {"n": 0, "p50": None, "p95": None, "max": None, "min": None, "mean": None}
    return {"n": n,
            "p50": round(nearest_rank(vals, 0.50), 1),
            "p95": round(nearest_rank(vals, 0.95), 1),
            "max": round(vals[-1], 1),
            "min": round(vals[0], 1),
            "mean": round(sum(vals) / float(n), 1)}


def median(values):
    vals = sorted(float(v) for v in values if _finite(v))
    n = len(vals)
    if n == 0:
        return None
    if n % 2:
        return round(vals[n // 2], 1)
    return round((vals[n // 2 - 1] + vals[n // 2]) / 2.0, 1)


def read_jsonl(path):
    out = []
    if not os.path.isfile(path):
        return out
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def terminal_appended_ms(sid):
    if not sid or not os.path.isfile(TRUTH_DB):
        return None, "no_sid_or_db"
    try:
        con = sqlite3.connect("file:%s?mode=ro" % TRUTH_DB.replace("\\", "/"), uri=True)
        try:
            rows = list(con.execute(
                "SELECT seq, appended_at_ms FROM event "
                "WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq ASC",
                (sid,)))
        finally:
            con.close()
    except Exception as exc:  # noqa: BLE001
        return None, "%s:%s" % (type(exc).__name__, str(exc)[:120])
    if not rows:
        return None, "no_terminal_event"
    return rows[0][1], "ok(seq=%s,n=%d)" % (rows[0][0], len(rows))


def main():
    batch = sys.argv[1] if len(sys.argv) > 1 else "R18_FIX_CHILD3"
    bdir = os.path.join(RUNS, batch)
    samples = read_jsonl(os.path.join(bdir, "samples.jsonl"))
    health = read_jsonl(os.path.join(bdir, "cdp_health.jsonl"))
    hmap = {h.get("case_id"): h for h in health}
    summary = {}
    sp = os.path.join(bdir, "SUMMARY.json")
    if os.path.isfile(sp):
        summary = json.load(open(sp, "r", encoding="utf-8"))

    rows = []
    missing = []
    for s in samples:
        if not s.get("valid"):
            continue
        cid = s.get("case_id")
        seg = s.get("segment")
        D = s.get("D_total")
        t_stop = s.get("t_stop")
        t_ui = s.get("t_ui")
        h = hmap.get(cid) or {}
        case_dir = s.get("case_dir")
        if not case_dir or not os.path.isdir(case_dir):
            case_dir = os.path.join(bdir, cid or "")
        rec = {"case": cid, "segment": seg, "D": D,
               "avail_start_mb": h.get("avail_start_mb"),
               "avail_end_mb": h.get("avail_end_mb"),
               "t_stop": t_stop, "t_ui": t_ui,
               "A_ker": None, "B_render": None, "kernel_sid": None,
               "kernel_probe": None}
        # per-case probe resource series (read-only; captures host avail inside the case)
        res_path = os.path.join(case_dir, cid or "", "resources.json")
        if os.path.isfile(res_path):
            try:
                rj = json.load(open(res_path, "r", encoding="utf-8"))
                rec["avail_mb_before"] = rj.get("avail_mb_before")
                rec["avail_mb_min_case"] = rj.get("avail_mb_min")
                rec["child_rss_mb_max"] = rj.get("child_rss_mb_max")
                rec["adapter_rss_mb_max"] = rj.get("adapter_rss_mb_max")
                rsamples = rj.get("samples") or []
                if rsamples:
                    rec["avail_series_min"] = min(x.get("avail_mb") for x in rsamples
                                                  if _finite(x.get("avail_mb")))
                    rec["avail_series_last"] = rsamples[-1].get("avail_mb")
            except Exception as exc:  # noqa: BLE001
                rec["resources_err"] = "%s:%s" % (type(exc).__name__, str(exc)[:80])
        sp_path = os.path.join(case_dir, "run", "stop_pilot.json")
        if not os.path.isfile(sp_path):
            missing.append((cid, "stop_pilot_missing"))
            rows.append(rec)
            continue
        try:
            spj = json.load(open(sp_path, "r", encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            missing.append((cid, "stop_pilot_bad:%s" % type(exc).__name__))
            rows.append(rec)
            continue
        sid = spj.get("child_stop_target_kernel")
        rec["kernel_sid"] = sid
        at, why = terminal_appended_ms(sid)
        rec["kernel_probe"] = why
        if at is None:
            missing.append((cid, "terminal_appended_missing:%s" % why))
            rows.append(rec)
            continue
        if _finite(t_stop):
            rec["A_ker"] = round(float(at) - float(t_stop), 1)
        if _finite(t_ui):
            rec["B_render"] = round(float(t_ui) - float(at), 1)
        rows.append(rec)

    # segment ordering
    rows.sort(key=lambda r: (r.get("segment") or 0, r.get("case") or ""))
    pos = {}
    for r in rows:
        seg = r.get("segment")
        pos[seg] = pos.get(seg, 0) + 1
        r["seg_pos"] = pos[seg]
    tail = [r for r in rows if _finite(r["D"]) and float(r["D"]) >= TAIL_MS]
    fast = [r for r in rows if _finite(r["D"]) and float(r["D"]) < TAIL_MS]
    fast_avails = [r["avail_start_mb"] for r in fast if _finite(r["avail_start_mb"])]
    tail_avails = [r["avail_start_mb"] for r in tail if _finite(r["avail_start_mb"])]
    fast_mins = [r.get("avail_mb_min_case") for r in fast if _finite(r.get("avail_mb_min_case"))]
    tail_mins = [r.get("avail_mb_min_case") for r in tail if _finite(r.get("avail_mb_min_case"))]
    fast_before = [r.get("avail_mb_before") for r in fast if _finite(r.get("avail_mb_before"))]
    tail_before = [r.get("avail_mb_before") for r in tail if _finite(r.get("avail_mb_before"))]

    # local trough: for each tail, compare its avail to the other cases in same segment
    for r in tail:
        others = [o["avail_start_mb"] for o in rows
                  if o is not r and o.get("segment") == r.get("segment")
                  and _finite(o["avail_start_mb"])]
        r["seg_fast_avail_median"] = median(others)
        if others and _finite(r["avail_start_mb"]):
            r["seg_local_min"] = r["avail_start_mb"] <= min(others)
        else:
            r["seg_local_min"] = None

    out = {
        "batch": batch,
        "samples_n": len(samples),
        "valid_n": len(rows),
        "stats_recomputed": stats([r["D"] for r in rows]),
        "stats_summary": summary.get("D_total_ms"),
        "verdict_summary": summary.get("verdict"),
        "attempts_summary": summary.get("count_attempted"),
        "threshold": summary.get("threshold"),
        "tail": tail,
        "fast_n": len(fast),
        "host_corr": {
            "tail_avail_median": median(tail_avails),
            "fast_avail_median": median(fast_avails),
            "tail_avail_min": min(tail_avails) if tail_avails else None,
            "fast_avail_min": min(fast_avails) if fast_avails else None,
            "tail_avail_min_case_median": median(tail_mins),
            "fast_avail_min_case_median": median(fast_mins),
            "tail_avail_before_median": median(tail_before),
            "fast_avail_before_median": median(fast_before),
            "tail_D": [r["D"] for r in tail],
        },
        "missing": missing,
        "truth_db": TRUTH_DB,
    }
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

