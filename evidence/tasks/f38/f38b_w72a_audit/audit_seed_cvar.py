#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A audit: seed sensitivity (N*, Spearman) + CVaR advantage CI.

Fresh seed blocks (disjoint from main's range()). Per-seed session runs let us
(a) rebuild the crossover N* and Spearman, and (b) bootstrap a paired CI on the
CVaR advantage (struct - qhat; positive = qhat better). Read-only import of v5.
Deadline in-script (<=110s).
"""
from __future__ import annotations
import json
import math
import os
import sys
import time

import numpy as np

T0 = time.monotonic()
DEADLINE = 110.0
MOD = r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v5"
OUT = r"D:\eureka_agent\test_reports\f38\f38b_w72a_audit"
sys.path.insert(0, MOD)
os.makedirs(OUT, exist_ok=True)

from w72a import scale_model as M  # noqa: E402
from w72a import run_scale as RS  # noqa: E402


def over():
    return (time.monotonic() - T0) > DEADLINE


def write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=lambda o: str(o))


CFG = dict(M.DEFAULT_CFG)
CANON = list(M.SCALES)
FINE_LOW = (150, 200, 300, 500, 700, 1500, 2000, 3000, 5000, 7000)
CANON_N = {10 ** 2: 40, 10 ** 3: 40, 10 ** 4: 30, 10 ** 5: 20, 10 ** 6: 12, 10 ** 7: 8}
FINE_N = 24


def run_block(scales, base_seed, n_map):
    """Return per[L][strategy][obj] = list of per-seed values."""
    per = {}
    for L in scales:
        if over():
            per[L] = {"status": "UNDECIDABLE_deadline"}
            continue
        ns = n_map(L)
        seeds = [base_seed + i for i in range(ns)]
        agg = {s: {"O_cov": [], "O_exp": [], "O_cvar": []} for s in M.STRATEGIES}
        for sd in seeds:
            r = M.run_session_mc(int(L), CFG, sd)
            for s in M.STRATEGIES:
                for o in ("O_cov", "O_exp", "O_cvar"):
                    agg[s][o].append(float(r[s][o]))
        per[L] = agg
    return per


def mean(x):
    return float(np.mean(x)) if len(x) else None


def rel_adv_exp(per, L):
    s = mean(per[L]["S-stride"]["O_exp"])
    q = mean(per[L]["qhat-DP"]["O_exp"])
    return (s - q) / s if s else None


def spearman(xs, ys):
    return RS._spearman(list(xs), list(ys))


def bootstrap_ci(diffs, n_boot=10000, seed=12345):
    d = np.asarray(diffs, dtype=float)
    if d.size < 3:
        return {"mean": float(d.mean()) if d.size else None, "ci_lo": None, "ci_hi": None, "n": int(d.size)}
    rng = np.random.default_rng(seed)
    n = d.size
    means = np.empty(n_boot)
    for i in range(n_boot):
        means[i] = rng.choice(d, size=n, replace=True).mean()
    return {
        "mean": round(float(d.mean()), 4),
        "ci_lo": round(float(np.percentile(means, 2.5)), 4),
        "ci_hi": round(float(np.percentile(means, 97.5)), 4),
        "n": int(n),
        "significant_nonzero": bool(np.percentile(means, 2.5) > 0 or np.percentile(means, 97.5) < 0),
    }


result = {"blocks": {}, "cvar_ci": {}, "exp_ci": {}}

# ---- Block A: full canonical + fine, fresh seeds 1000.. ----------------------
nmapA = lambda L: CANON_N.get(L, 16)
fine_nmap = lambda L: FINE_N
fineA = run_block(FINE_LOW, 1000, fine_nmap)
canonA = run_block(CANON, 1000, nmapA)

combinedA = dict(fineA)
combinedA.update(canonA)
curveA = [(L, rel_adv_exp(combinedA, L)) for L in sorted(combinedA) if combinedA[L].get("S-stride")]
nstarA = RS.find_crossover(curveA, RS.TAU_ADV) if len(curveA) > 3 else None
canonA_pts = [(math.log10(L), rel_adv_exp(canonA, L)) for L in CANON if canonA[L].get("S-stride")]
spearA = spearman([x for x, _ in canonA_pts], [y for _, y in canonA_pts]) if len(canonA_pts) > 2 else None

result["blocks"]["A_seeds_from_1000"] = {
    "N_star_O_exp": nstarA,
    "spearman_canonical": round(spearA, 4) if spearA is not None else None,
    "rel_adv_canonical": {str(L): round(rel_adv_exp(canonA, L), 4) for L in CANON if canonA[L].get("S-stride")},
    "fine_rel_adv": {str(L): round(rel_adv_exp(combinedA, L), 4) for L in FINE_LOW if combinedA[L].get("S-stride")},
}

# ---- Block B: independent N* replication (fine + canonical to 1e6) -----------
CANON_B = (10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6)
fineB = run_block(FINE_LOW, 5_000_000, fine_nmap)
canonB = run_block(CANON_B, 5_000_000, lambda L: CANON_N[L])
combinedB = dict(fineB)
combinedB.update(canonB)
curveB = [(L, rel_adv_exp(combinedB, L)) for L in sorted(combinedB) if combinedB[L].get("S-stride")]
nstarB = RS.find_crossover(curveB, RS.TAU_ADV) if len(curveB) > 3 else None
canonB_pts = [(math.log10(L), rel_adv_exp(canonB, L)) for L in CANON_B if canonB[L].get("S-stride")]
spearB = spearman([x for x, _ in canonB_pts], [y for _, y in canonB_pts]) if len(canonB_pts) > 2 else None
result["blocks"]["B_seeds_from_5e6"] = {
    "N_star_O_exp": nstarB,
    "spearman_canonical_5pt": round(spearB, 4) if spearB is not None else None,
    "rel_adv_canonical": {str(L): round(rel_adv_exp(canonB, L), 4) for L in CANON_B if canonB[L].get("S-stride")},
}

# ---- CVaR / O_exp paired advantage CIs from Block A --------------------------
for L in CANON:
    if not canonA.get(L) or canonA[L].get("status"):
        continue
    qc = np.asarray(canonA[L]["qhat-DP"]["O_cvar"])
    sc = np.asarray(canonA[L]["S-stride"]["O_cvar"])
    qe = np.asarray(canonA[L]["qhat-DP"]["O_exp"])
    se = np.asarray(canonA[L]["S-stride"]["O_exp"])
    n = min(len(qc), len(sc))
    result["cvar_ci"][str(L)] = bootstrap_ci((sc[:n] - qc[:n]).tolist())
    result["exp_ci"][str(L)] = bootstrap_ci((se[:n] - qe[:n]).tolist())

write("audit_seed_cvar.json", result)

print("=== Block A (fresh seeds 1000+) ===")
print("N*(O_exp) =", nstarA)
print("spearman(canonical) =", result["blocks"]["A_seeds_from_1000"]["spearman_canonical"])
print("rel_adv canonical:", result["blocks"]["A_seeds_from_1000"]["rel_adv_canonical"])
print("=== Block B (fresh seeds 5e6+) ===")
print("N*(O_exp) =", nstarB)
print("spearman(5pt) =", result["blocks"]["B_seeds_from_5e6"]["spearman_canonical_5pt"])
print("rel_adv canonical:", result["blocks"]["B_seeds_from_5e6"]["rel_adv_canonical"])
print("=== CVaR advantage CI (struct - qhat; >0 = qhat better) ===")
for L, ci in result["cvar_ci"].items():
    print("  L=%9s mean=%+.3f CI[%+.3f,%+.3f] sig=%s" % (L, ci["mean"], ci["ci_lo"], ci["ci_hi"], ci["significant_nonzero"]))
print("=== O_exp advantage CI (>0 = qhat better) ===")
for L, ci in result["exp_ci"].items():
    print("  L=%9s mean=%+.3f CI[%+.3f,%+.3f] sig=%s" % (L, ci["mean"], ci["ci_lo"], ci["ci_hi"], ci["significant_nonzero"]))
print("elapsed", round(time.monotonic() - T0, 2), "s")
