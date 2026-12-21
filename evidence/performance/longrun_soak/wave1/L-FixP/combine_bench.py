# -*- coding: utf-8 -*-
"""L-FixP：汇总 before/after 隔离核复算（11k / 99k）。

读取 bench_http.py 产物 before_<scale>.json / after_<scale>.json，
输出 bench_before_after.json：端点 p50/p95、warm(p50/p95, 排除首轮冷启动)、RSS。
"""
from __future__ import annotations

import json
import os

BASE = os.path.join(r"D:\eureka_agent", "test_reports", "longrun_soak", "wave1", "L-FixP")


def pct(vals, p):
    if not vals:
        return None
    if len(vals) == 1:
        return vals[0]
    k = (len(vals) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(vals) - 1)
    return vals[lo] + (vals[hi] - vals[lo]) * (k - lo)


def warm(measurements, key):
    rows = [s for s in measurements.get(key, [])
            if s.get("round", 0) > 1 and s.get("error") is None
            and s.get("ms") is not None and (s.get("status") or 0) == 200]
    vals = sorted(r["ms"] for r in rows)
    return {"n": len(vals), "p50_ms": round(pct(vals, 50), 1) if vals else None,
            "p95_ms": round(pct(vals, 95), 1) if vals else None}


def load(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main():
    out = {"disclaimer": "隔离实验；EUREKA_COLD_CONSUMER=0；非正式 MDLT 证据；数字须独立盲复算",
           "ports": "26220-26239", "scales": {}}
    for scale in (10000, 100000):
        entry = {}
        for phase in ("before", "after"):
            path = os.path.join(BASE, "%s_%d.json" % (phase, scale))
            if not os.path.exists(path):
                entry[phase] = None
                continue
            d = load(path)
            entry[phase] = {
                "status": d.get("status"),
                "elapsed_s": d.get("elapsed_s"),
                "rss_peak_mb": (d.get("rss") or {}).get("peak_mb"),
                "summary": d.get("summary"),
                "warm_excl_first": {
                    "list": warm(d.get("measurements"), "list"),
                    "status": warm(d.get("measurements"), "status"),
                    "healthz": warm(d.get("measurements"), "healthz_warm"),
                },
                "port": d.get("port"),
                "cleanup_port_still_listening": (d.get("cleanup") or {}).get(
                    "port_still_listening"),
            }
        out["scales"][str(scale)] = entry
    dst = os.path.join(BASE, "bench_before_after.json")
    with open(dst, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
