#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A audit: red-first validity.

Re-runs the 6 proof pairs on the recorded table, then classifies each RED as a
genuine falsifier vs a construction-guaranteed (non-discriminating) assertion.
Checks floor equality (L=100 => all strategies identical by construction).
Read-only import. Deadline in-script.
"""
from __future__ import annotations
import json
import os
import sys
import time

import numpy as np

T0 = time.monotonic()
DEADLINE = 110.0
MOD = r"D:\eureka_agent\modules\模块14_崔判官系统\bench\f38b\v5"
EV = r"D:\eureka_agent\test_reports\f38\f38b_w72a_scale\20261201T064551Z"
OUT = r"D:\eureka_agent\test_reports\f38\f38b_w72a_audit"
sys.path.insert(0, MOD)
os.makedirs(OUT, exist_ok=True)

from w72a import scale_model as M  # noqa: E402
from w72a import redgreen as RG  # noqa: E402


def write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=lambda o: str(o))


with open(os.path.join(EV, "summary.json"), "r", encoding="utf-8") as f:
    summary = json.load(f)
table = {int(k): v for k, v in summary["table"].items()}

# ---- reproduce the 6 pairs (same table) -------------------------------------
rg = RG.run_redgreen(table, dict(M.DEFAULT_CFG))

# ---- floor equality: L=100 region_len=10 < spacing 20 => all strategies equal
floor = {}
for L in (100,):
    for sd in (1000, 1001, 1002):
        r = M.run_session_mc(L, M.DEFAULT_CFG, sd)
        floor[str(sd)] = {s: round(float(r[s]["O_exp"]), 6) for s in M.STRATEGIES}
floor_diff = {sd: max(v.values()) - min(v.values()) for sd, v in floor.items()}

# ---- construction-derived facts --------------------------------------------
d = M.DEFAULT_CFG["d"]
sp = M.structural_spacing(M.DEFAULT_CFG)
struct_cov_exact1 = all(abs(float(table[L]["S-stride"]["O_cov"]) - 1.0) < 1e-12 for L in table)
qhat_cov_le1 = all(float(table[L]["qhat-DP"]["O_cov"]) <= 1.0 + 1e-12 for L in table)

# ---- classify each pair -----------------------------------------------------
classification = {
    "R1_O_cov_q_never_beats_struct@1e7": {
        "verdict": "near-tautological / construction self-consistency",
        "why": "S-stride O_cov==1.0 exactly (=1 by S=d+1=%.0f) and O_cov<=1 for any probability; 'qhat O_cov > struct' is mathematically impossible. It validates the S=d+1 construction, not an independent falsification of qhat behavior." % sp,
        "genuine_falsifier": False,
    },
    "R2_O_exp_no_advantage_at_floor": {
        "verdict": "construction self-consistency (floor)",
        "why": "L=100 => region_len=10 < spacing 20 => only region-start checkpoint for ALL strategies => q==s exactly by construction; RED strict-ineq impossible, GREEN equality guaranteed. Falsifiable only if floor logic breaks.",
        "genuine_falsifier": False,
    },
    "R3_O_exp_advantage_grows_with_N": {
        "verdict": "genuine data-dependent falsifier",
        "why": "adv@1e7 vs adv@1e3 is a real number comparison; could fail under a wrong estimator. (Caveat: 'grows' is really threshold-crossing in the tested range; see hazard/R audit.)",
        "genuine_falsifier": True,
    },
    "R4_O_cvar_q_never_beats_struct@1e7": {
        "verdict": "genuine data-dependent falsifier",
        "why": "CVaR reversal at 1e7 is empirically robust (CI struct-qhat=-3.7[-5.2,-2.3]); RED could pass if the tail flipped.",
        "genuine_falsifier": True,
    },
    "R5_overdispersion_drives_ceiling": {
        "verdict": "genuine control",
        "why": "compares uniform-hazard ceiling (~0) vs overdispersed ceiling (>0.5); real falsifiable control.",
        "genuine_falsifier": True,
    },
    "R6_floor_suppresses_ceiling": {
        "verdict": "construction self-consistency (floor)",
        "why": "same floor identity as R2: oracle==struct at L=100 by construction.",
        "genuine_falsifier": False,
    },
}

out = {
    "reproduced_pairs_ok": rg["all_ok"],
    "reproduced_n_ok": "%d/%d" % (rg["n_ok"], rg["n_pairs"]),
    "reproduced_pairs": rg["pairs"],
    "floor_L100_per_seed_O_exp": floor,
    "floor_max_minus_min": {k: round(v, 9) for k, v in floor_diff.items()},
    "floor_all_identical": bool(all(v < 1e-9 for v in floor_diff.values())),
    "struct_cov_exact_1_all_scales": struct_cov_exact1,
    "qhat_cov_le_1_all_scales": qhat_cov_le1,
    "classification": classification,
    "n_genuine_falsifiers": sum(1 for c in classification.values() if c["genuine_falsifier"]),
    "note": "6/6 reproduce, but only 3/6 are genuine independent falsifiers; R1/R2/R6 are construction self-consistency checks (cannot detect a regression that preserves cov<=1 and floor identity).",
}

write("audit_redfirst.json", out)

print("reproduced:", out["reproduced_n_ok"], "all_ok:", out["reproduced_pairs_ok"])
print("floor L=100 all strategies identical:", out["floor_all_identical"], out["floor_max_minus_min"])
print("S-stride O_cov==1 all scales:", struct_cov_exact1, " qhat O_cov<=1:", qhat_cov_le1)
print("genuine falsifiers: %d/6" % out["n_genuine_falsifiers"])
for k, v in classification.items():
    print("  %-42s genuine=%s" % (k, v["genuine_falsifier"]))
print("elapsed", round(time.monotonic() - T0, 2), "s")
