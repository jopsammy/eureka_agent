#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A audit: streaming-memory check + independent Fano reproduction.

Writes results to the audit dir only. Does NOT modify v5 code. Imports the
audit target (scale_model) read-only. Walking deadline in-script (<=110s).
"""
from __future__ import annotations
import json
import os
import sys
import time
import tracemalloc
import threading

import numpy as np

T0 = time.monotonic()
DEADLINE = 110.0
MOD = r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v5"
OUT = r"D:\eureka_agent\test_reports\f38\f38b_w72a_audit"
sys.path.insert(0, MOD)
os.makedirs(OUT, exist_ok=True)

import psutil  # noqa: E402
from w72a import scale_model as M  # noqa: E402


def over():
    return (time.monotonic() - T0) > DEADLINE


def write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=lambda o: float(o) if isinstance(o, (np.floating,)) else str(o))


# ---------------------------------------------------------------- streaming memory
def measure_rss(L, seed=0):
    """Run one session L and return peak-RSS delta + python alloc peak (tracemalloc)."""
    p = psutil.Process(os.getpid())
    base = p.memory_info().rss
    peak = [base]
    stop = [False]

    def sampler():
        while not stop[0]:
            try:
                peak[0] = max(peak[0], p.memory_info().rss)
            except Exception:
                pass
            time.sleep(0.008)

    th = threading.Thread(target=sampler, daemon=True)
    th.start()
    tracemalloc.start()
    t = time.monotonic()
    r = M.run_session_mc(int(L), M.DEFAULT_CFG, seed)
    dt = time.monotonic() - t
    cur, py_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    stop[0] = True
    th.join(timeout=1.0)
    after = p.memory_info().rss
    return {
        "L": int(L),
        "rss_base_mb": round(base / 1e6, 2),
        "rss_peak_mb": round(peak[0] / 1e6, 2),
        "rss_delta_peak_mb": round((peak[0] - base) / 1e6, 3),
        "rss_delta_end_mb": round((after - base) / 1e6, 3),
        "py_tracemalloc_peak_mb": round(py_peak / 1e6, 3),
        "n_faults": int(r["total_faults"]),
        "n_regions": int(r["n_regions"]),
        "max_region_len": int(max(M.region_lengths(int(L)))),
        "o_L_reference_mb_8B": round(int(L) * 8 / 1e6, 2),
        "duration_s": round(dt, 3),
    }


mem = {"note": "peak RSS / tracemalloc during ONE run_session_mc (per-session)"}
for L in (10 ** 6, 10 ** 7):
    if over():
        mem[str(L)] = {"status": "UNDECIDABLE", "reason": "deadline"}
        continue
    mem[str(L)] = measure_rss(L, 0)
    mem[str(L)]["status"] = "measured"

# streaming verdict: peak should track max-region length, not L
try:
    m6 = mem["1000000"]; m7 = mem["10000000"]
    ratio_L = 10.0
    ratio_peak = m7["py_tracemalloc_peak_mb"] / max(m6["py_tracemalloc_peak_mb"], 1e-9)
    mem["verdict"] = {
        "L_ratio_1e7_over_1e6": ratio_L,
        "py_peak_ratio": round(ratio_peak, 3),
        "streaming_likely": bool(ratio_peak < 3.0 and m7["rss_delta_peak_mb"] < 1024),
        "note": "if implementation stored full sequence, py_peak would scale ~x10 with L",
    }
except Exception as e:
    mem["verdict"] = {"error": str(e)}


# ---------------------------------------------------------------- independent Fano
def draw_independent(L, cfg, seed):
    """Independently draw hot/cold regions and per-step Bernoulli faults."""
    lens = M.region_lengths(L)  # structural split reused; h & faults drawn independently
    R = len(lens)
    rng = np.random.default_rng(seed * 1000003 + L + 7)
    hot = rng.random(R) < float(cfg["p_hot"])
    haz = np.where(hot, float(cfg["h_hi"]), float(cfg["h_lo"]))
    return lens, haz, rng


def window_counts(L, cfg, seed, W):
    lens, haz, rng = draw_independent(L, cfg, seed)
    total_faults = 0
    total_steps = 0
    wc_all = []
    for ell, h in zip(lens, haz):
        ell = int(ell)
        ind = rng.random(ell) < float(h)  # per-step Bernoulli, independent
        total_faults += int(ind.sum())
        total_steps += ell
        n_full = ell // W
        if n_full > 0:
            wc = ind[: n_full * W].reshape(n_full, W).sum(axis=1)
            wc_all.append(wc)
    if not wc_all:
        return None, total_faults / max(total_steps, 1), 0
    counts = np.concatenate(wc_all).astype(float)
    mean_c = float(counts.mean())
    var_c = float(counts.var(ddof=0))
    fano = var_c / mean_c if mean_c > 0 else None
    return fano, total_faults / max(total_steps, 1), int(counts.size)


fano = {"note": "independent per-step Bernoulli, my own RNG; region split via M.region_lengths",
        "analytic_prediction": "Fano(W)=1+W*Var(h)/E[h]; Var(h)/E[h]=%.5f" % ((0.5 * 0.5 * (0.131 - 0.005) ** 2) / 0.068)}
rows = []
for L in (10 ** 5, 10 ** 6, 10 ** 7):
    for W in (10, 20, 50):
        fvals = []
        rvals = []
        nwin = []
        for sd in (1, 2, 3, 4):
            if over():
                break
            f, rate, nw = window_counts(L, M.DEFAULT_CFG, sd, W)
            if f is not None:
                fvals.append(f)
                rvals.append(rate)
                nwin.append(nw)
        if fvals:
            rows.append({
                "L": L, "W": W,
                "fano_mean": round(float(np.mean(fvals)), 4),
                "fano_std": round(float(np.std(fvals)), 4),
                "fano_vals": [round(x, 4) for x in fvals],
                "rate_mean": round(float(np.mean(rvals)), 5),
                "n_windows": int(np.mean(nwin)),
                "analytic_fano": round(1.0 + W * 0.058368, 4),
            })
fano["rows"] = rows
# W=20 emphasis
w20 = [r for r in rows if r["W"] == 20]
fano["w20_conclusion"] = {
    "fano_w20_mean": round(float(np.mean([r["fano_mean"] for r in w20])), 4) if w20 else None,
    "matches_2.05_within_0.25": bool(w20 and abs(np.mean([r["fano_mean"] for r in w20]) - 2.05) < 0.25),
    "sensitivity": "Fano grows ~linearly with W (1+W*Var(h)/E[h]); 2.05 is W=20-tuned, not scale-invariant",
}

write("audit_mem.json", mem)
write("audit_fano.json", fano)
print("=== MEM ===")
print(json.dumps(mem.get("verdict"), ensure_ascii=False))
print("1e6", mem.get("1000000", {}).get("rss_delta_peak_mb"), "MB rss /", mem.get("1000000", {}).get("py_tracemalloc_peak_mb"), "MB py; 1e7",
      mem.get("10000000", {}).get("rss_delta_peak_mb"), "MB rss /", mem.get("10000000", {}).get("py_tracemalloc_peak_mb"), "MB py")
print("=== FANO (independent) ===")
for r in rows:
    print("L=%9d W=%2d fano=%.3f(±%.3f) analytic=%.3f rate=%.4f" % (
        r["L"], r["W"], r["fano_mean"], r["fano_std"], r["analytic_fano"], r["rate_mean"]))
print("elapsed", round(time.monotonic() - T0, 2), "s  (deadline %ds)" % DEADLINE)
