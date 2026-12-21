# -*- coding: utf-8 -*-
"""Independent recompute of W48-a headline numbers (group lead verification).

Deliberately does NOT reuse the leaf's metric functions: slope via np.polyfit,
Pearson via np.corrcoef, bias@0.70 directly, ECE via numpy equal-width bins.
"""
from __future__ import annotations

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
H0 = os.path.join(WS, "test_reports", "f38", "h0_calibration_20261116")
for p in (WS, H0):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np

import generator
from modules.模块14_崔判官系统.bench.f38b.v2.w48.qhat import fit_qhat

TIERS7 = (0.01, 0.05, 0.10, 0.20, 0.40, 0.70, 0.80)
CALIB = 20261119
HELD = [20261118, 20261120, 20261121, 20261122, 20261123, 20261124, 20261125,
        20261126, 20261127, 20261201, 20261202, 20261203, 20261204, 20261205,
        20261206]
DEADLINE = 110.0
T0 = time.monotonic()


def ece(q, y, bins=10):
    q = np.asarray(q, float); y = np.asarray(y, float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    tot = 0.0
    for b in range(bins):
        lo, hi = edges[b], edges[b + 1]
        m = (q >= lo) & ((q < hi) if b < bins - 1 else (q <= hi))
        if m.any():
            tot += m.sum() * abs(q[m].mean() - y[m].mean())
    return tot / len(q)


def score(q, split):
    p = np.array(split["p_true"], float)
    y = np.array(split["y"], float)
    means = np.array([q[p == t].mean() for t in split["tiers"]], float)
    slope = float(np.polyfit(np.array(split["tiers"], float), means, 1)[0])
    return {
        "slope": slope,
        "bias70": float(means[list(split["tiers"]).index(0.70)] - 0.70),
        "pearson": float(np.corrcoef(q, p)[0, 1]),
        "mae": float(np.mean(np.abs(q - p))),
        "ece10": float(ece(q, y)),
        "tier_means": [float(v) for v in means],
    }


def main():
    calib = generator.generate_split(CALIB, tiers=TIERS7)
    held = generator.generate_split(HELD[0], tiers=TIERS7)
    model = fit_qhat(calib)
    q_h1 = model.predict(held["features"])
    q_iso = model.predict_isotonic(held["features"])
    if time.monotonic() - T0 > DEADLINE:
        raise SystemExit("deadline")
    out = {"heldout_seed": HELD[0], "H1": score(q_h1, held), "H1_iso": score(q_iso, held)}

    per_seed = []
    for s in HELD:
        if time.monotonic() - T0 > DEADLINE:
            raise SystemExit("deadline")
        h = generator.generate_split(s, tiers=TIERS7)
        q = model.predict(h["features"])
        m = score(q, h)
        per_seed.append({"seed": s, "slope": m["slope"], "pearson": m["pearson"]})
    sl = np.array([r["slope"] for r in per_seed])
    pe = np.array([r["pearson"] for r in per_seed])
    out["cross_seed_H1"] = {
        "n": len(per_seed),
        "slope_min": float(sl.min()), "slope_max": float(sl.max()),
        "slope_mean": float(sl.mean()),
        "pearson_min": float(pe.min()), "pearson_max": float(pe.max()),
        "pearson_mean": float(pe.mean()),
        "pass_both": int(((sl >= 0.80) & (pe >= 0.65)).sum()),
        "rows": per_seed,
    }
    out["elapsed_s"] = round(time.monotonic() - T0, 3)
    with open(os.path.join(HERE, "verify_a.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: v for k, v in out.items() if k != "cross_seed_H1"}, ensure_ascii=False))
    print(json.dumps(out["cross_seed_H1"], ensure_ascii=False))


if __name__ == "__main__":
    main()
