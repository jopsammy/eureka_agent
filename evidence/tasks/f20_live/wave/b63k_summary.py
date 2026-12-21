# -*- coding: utf-8 -*-
"""汇总 b63k / b63k2 样本 → b63k_samples_summary.json（只读证据汇总）。"""
import glob
import hashlib
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def pct_linear(vals, p):
    vals = sorted(vals)
    n = len(vals)
    if n == 1:
        return round(vals[0], 3)
    k = (n - 1) * p
    f = int(k)
    c = min(f + 1, n - 1)
    return round(vals[f] + (vals[c] - vals[f]) * (k - f), 3)


def pct_nearest(vals, p):
    vals = sorted(vals)
    n = len(vals)
    import math
    idx = min(n - 1, max(0, int(math.ceil(p * n)) - 1))
    return round(vals[idx], 3)


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(65536), b""):
            h.update(b)
    return h.hexdigest().upper()


def collect(pref):
    files = [f for f in sorted(glob.glob(os.path.join(HERE, pref + "*.json")))
             if not os.path.basename(f)[len(pref):].startswith("r")]
    rows = []
    for f in files:
        j = json.load(open(f, encoding="utf-8"))
        for r in (j.get("rounds") or []):
            if not r.get("click"):
                continue
            g1 = (r.get("verdicts") or {}).get("G1") or {}
            em = r.get("excl_mid") or {}
            rows.append({
                "evidence": os.path.basename(f), "round": r.get("round"),
                "phase_s": r.get("phase_wait_s"), "t_conv": (r.get("mb2") or {}).get("t_conv"),
                "stall_s": (r.get("mb2") or {}).get("stall_s"),
                "mb1_ms": g1.get("mb1_dt_ms"), "mb1_ok": g1.get("mb1_ok"),
                "mb2_line": g1.get("mb2_line"),
                "n_samp": r.get("mb2_samples_n"),
                "frames": (r.get("i7", {}).get("frames") or {}).get("presented_n"),
                "mb3": (r.get("verdicts") or {}).get("MB3"),
                "children": len(r.get("task_children") or []),
                "gate_busy": (r.get("gate_samples_tail") or [{}])[-1].get("busy"),
                "pollution": bool(r.get("pollution")),
                "foreign_busy": em.get("foreign_busy"), "f21_new_n": em.get("f21_new_n"),
                "elapsed_s": j.get("elapsed_s"),
            })
    return rows


def stats(rows):
    tv = [r["t_conv"] for r in rows if r["t_conv"] is not None and not r["pollution"]]
    return {"n": len(tv), "values": tv,
            "p50_linear": pct_linear(tv, 0.5), "p95_linear": pct_linear(tv, 0.95),
            "p50_nearest": pct_nearest(tv, 0.5), "p95_nearest": pct_nearest(tv, 0.95),
            "min": min(tv) if tv else None, "max": max(tv) if tv else None,
            "mean": round(statistics.mean(tv), 3) if tv else None,
            "le2s": sum(1 for t in tv if t <= 2.0), "le3s": sum(1 for t in tv if t <= 3.0)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    out = {"asof": __import__("time").strftime("%Y-%m-%d %H:%M:%S"),
           "probes": {}, "samples": {}}
    for pref in ("b63k_", "b63k2_"):
        rows = collect(pref)
        out["samples"][pref.rstrip("_")] = {"rows": rows, "stats": stats(rows)}
    for fn in ("w6_p1p2_b63k.py", "w6_p1p2_b63k2.py", "b63k_extract.py",
               "b63k_runbatch.py", "b63k_reslog.jsonl"):
        p = os.path.join(HERE, fn)
        if os.path.exists(p):
            out["probes"][fn] = {"sha256": sha(p), "size": os.path.getsize(p)}
    with open(os.path.join(HERE, "b63k_samples_summary.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    for k, v in out["samples"].items():
        print(k, v["stats"])
    for k, v in out["probes"].items():
        print(k, v["sha256"][:16], v["size"])
    print("summary ->", os.path.join(HERE, "b63k_samples_summary.json"))


if __name__ == "__main__":
    main()
