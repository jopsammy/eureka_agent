#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Leaf-V independent blind recompute of Leaf-C SSE delivery quantization.
Pools per-frame 'deliveries' (recv_ms - appended_at_ms) across all turns for
each run, recomputes p50/p95 (linear interpolation, numpy-style) for kernel & bridge.
Does NOT read Leaf-C summary values; only reads raw per-frame lists.
Read-only over Leaf-C JSONs. Code-level deadline via simple bounded loops.
"""
import json, os, sys, time

BASE = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafC"
OUT = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave2\leafV\recompute_out.json"
RUNS = ["red", "green", "gflush20", "gflush40", "dbase", "dflush"]


def pct(sorted_vals, q):
    if not sorted_vals:
        return None
    n = len(sorted_vals)
    if n == 1:
        return float(sorted_vals[0])
    pos = (n - 1) * q
    lo = int(pos)
    hi = min(lo + 1, n - 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac)


def collect(rows, which):
    vals = []
    per_turn = []
    for r in rows:
        blk = r.get(which) or {}
        d = blk.get("deliveries") or []
        dv = [float(x) for x in d]
        per_turn.append(len(dv))
        vals.extend(dv)
    return vals, per_turn


def stats(vals):
    s = sorted(vals)
    return {
        "n": len(s),
        "mean": round(sum(s) / len(s), 2) if s else None,
        "p50": round(pct(s, 0.50), 2) if s else None,
        "p95": round(pct(s, 0.95), 2) if s else None,
        "min": round(s[0], 2) if s else None,
        "max": round(s[-1], 2) if s else None,
    }


def main():
    deadline = time.monotonic() + 60
    out = {}
    for name in RUNS:
        if time.monotonic() > deadline:
            out[name] = {"error": "deadline"}
            continue
        path = os.path.join(BASE, name + ".json")
        if not os.path.exists(path):
            out[name] = {"error": "missing_file"}
            continue
        with open(path, "r", encoding="utf-8") as f:
            d = json.load(f)
        rows = d.get("rows") or []
        kv, kturn = collect(rows, "kernel_sse")
        bv, bturn = collect(rows, "bridge_sse")
        out[name] = {
            "mode": d.get("mode"),
            "kernel_sse_env": d.get("kernel_sse_env"),
            "coalesce_flush_ms": d.get("coalesce_flush_ms"),
            "n_turns": len(rows),
            "kernel_delivery": stats(kv),
            "bridge_delivery": stats(bv),
            "kernel_frames_per_turn": kturn,
            "bridge_frames_per_turn": bturn,
            "leafC_summary_if_present": d.get("summary"),
        }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
