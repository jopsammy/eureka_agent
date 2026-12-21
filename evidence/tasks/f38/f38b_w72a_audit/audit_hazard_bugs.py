#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A audit: hazard-family confound probe + implementation bug checks.

(a) Hazard-family sensitivity: keep mean=mu, shrink the hot/cold gap. If the
    qhat advantage is driven by overdispersion SEPARABILITY (not scale), it
    should shrink as the gap shrinks even at the same L/R.
(b) inclusive-loss unit test, d/S consistency, analytic-density dead-code check.
Read-only import. Deadline in-script (<=110s).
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


def over():
    return (time.monotonic() - T0) > DEADLINE


def write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=lambda o: str(o))


# ------------------------------------------------------------ (a) hazard-family
def run_cfg(L, nseed, cfg):
    se = []
    qe = []
    for sd in range(1000, 1000 + nseed):
        r = M.run_session_mc(int(L), cfg, sd)
        se.append(float(r["S-stride"]["O_exp"]))
        qe.append(float(r["qhat-DP"]["O_exp"]))
    s = float(np.mean(se)); q = float(np.mean(qe))
    return {"S_stride_O_exp": round(s, 4), "qhat_O_exp": round(q, 4),
            "rel_adv": round((s - q) / s, 4) if s else None}


hazfam = {"note": "two-point hot/cold, mean held at 0.068; gap shrinks; R=64 (main n_regions)"}
fams = {
    "extreme(h=.005/.131)": (0.005, 0.131),
    "moderate(h=.030/.106)": (0.030, 0.106),
    "mild(h=.050/.086)": (0.050, 0.086),
    "near_uniform(h=.065/.071)": (0.065, 0.071),
}
for name, (hlo, hhi) in fams.items():
    cfg = dict(M.DEFAULT_CFG); cfg["h_lo"] = hlo; cfg["h_hi"] = hhi
    fam = {}
    for L, ns in ((10 ** 4, 12), (10 ** 6, 8)):
        if over():
            fam[str(L)] = {"status": "UNDECIDABLE_deadline"}
            continue
        fam[str(L)] = run_cfg(L, ns, cfg)
    hazfam[name] = fam


# ------------------------------------------------------------ (b) bug checks
bugs = {}

# b1: structural spacing == d+1 == 20 (coverage-optimal by construction)
s = M.structural_spacing(M.DEFAULT_CFG)
bugs["structural_spacing"] = {
    "value": round(s, 6), "d": M.DEFAULT_CFG["d"], "d_plus_1": M.DEFAULT_CFG["d"] + 1,
    "equals_d_plus_1": bool(abs(s - (M.DEFAULT_CFG["d"] + 1)) < 1e-9),
}

# b2: inclusive-loss unit test (fixed S=20, known fault positions)
acc = {"n": 0, "sum_loss": 0.0, "cov": 0, "d": float(M.DEFAULT_CFG["d"])}
hist = np.zeros(4096, dtype=np.float64)
positions = np.array([0.0, 5.0, 19.0, 20.0, 21.0, 40.0])
M._place_region(positions, 100, (lambda: 20.0), (lambda j, p: None), 4096, hist, acc)
bugs["inclusive_loss_unit"] = {
    "faults": positions.tolist(),
    "expected_losses": [0, 5, 19, 0, 1, 0],
    "observed_sum_loss": acc["sum_loss"],
    "expected_sum_loss": 25.0,
    "observed_cov": acc["cov"],
    "n": acc["n"],
    "sum_loss_ok": bool(acc["sum_loss"] == 25.0),
    "cov_all_le_d_ok": bool(acc["cov"] == 6),
    "note": "d=19 inclusive: loss 19 counted covered; loss=f-last_cp in {0..S-1}",
}

# b3: S-stride O_cov must be exactly 1.0 (coverage-optimal by construction)
cov_checks = {}
for L in (10 ** 4, 10 ** 5):
    r = M.run_session_mc(L, M.DEFAULT_CFG, 1000)
    cov_checks[str(L)] = {"S_stride_O_cov": round(float(r["S-stride"]["O_cov"]), 6),
                          "qhat_O_cov": round(float(r["qhat-DP"]["O_cov"]), 6)}
bugs["coverage_by_construction"] = {
    "checks": cov_checks,
    "S_stride_is_1": bool(all(abs(v["S_stride_O_cov"] - 1.0) < 1e-9 for v in cov_checks.values())),
    "implication": "O_cov<=1 and S-stride==1 => RED#1 'qhat O_cov > struct' is mathematically impossible (near-tautological red)",
}

# b4: analytic density dead-code (inv_s overwritten) vs recomputed 1/s_eff
analytic = M.analytic_objectives(10 ** 6, M.DEFAULT_CFG)
# recompute expected density under the SAME s_eff scheme the code implies
kappa = M.DEFAULT_CFG["kappa"]; mu = M.DEFAULT_CFG["mu"]
a0 = mu * M.DEFAULT_CFG["prior_m0"]; b0 = M.DEFAULT_CFG["prior_m0"]
L = 10 ** 6; R = M.n_regions(L); ell = L / R
dens_manual = 0.0
for h, pr in ((M.DEFAULT_CFG["h_lo"], 0.5), (M.DEFAULT_CFG["h_hi"], 0.5)):
    e_inv = M._e_hat_pow(h, ell, a0, b0, -0.5)
    s_blk = math.sqrt(2 * kappa) * e_inv
    s_eff = min(s_blk, ell)
    dens_manual += pr * (1.0 / s_eff)
bugs["analytic_density_dead_code"] = {
    "analytic_qhat_density": round(float(analytic["qhat-DP"]["density"]), 8),
    "manual_1_over_s_eff_density": round(float(dens_manual), 8),
    "equal": bool(abs(analytic["qhat-DP"]["density"] - dens_manual) < 1e-9),
    "code_lines": "scale_model.py L507-513: inv_s computed via _e_hat_pow then UNCONDITIONALLY overwritten by 1/s_eff (dead branch)",
    "impact": "density only (descriptive); headline O_exp/O_cov/O_cvar unaffected",
}

bugs["fano_check_is_any_not_all"] = {
    "code": "run_scale.py L275: fano_ok = any(|f-2.05|<0.25 for f in fano_vals)",
    "note": "passes if ANY scale is within 0.25; weaker than 'all scales'",
}
bugs["burst_check_unmeasured"] = {
    "code": "scale_model.fault_stats L379-380 computes ac_num/ac_den but never returns them; 'no burst' is asserted by construction note only",
    "note": "within-region i.i.d. => autocorr 0 by construction; apparatus does not empirically report it",
}

write("audit_hazard.json", hazfam)
write("audit_bugs.json", bugs)

print("=== hazard-family sensitivity (rel_adv vs gap; mean=0.068, R=64) ===")
for name in fams:
    line = "%-26s" % name
    for L in ("10000", "1000000"):
        v = hazfam[name].get(L, {})
        if "rel_adv" in v:
            line += " L=%s adv=%.3f |" % (L, v["rel_adv"])
        else:
            line += " L=%s %s |" % (L, v.get("status", "?"))
    print(line)
print("=== BUGS ===")
print("structural_spacing:", bugs["structural_spacing"])
print("inclusive_loss ok:", bugs["inclusive_loss_unit"]["sum_loss_ok"], "cov ok:", bugs["inclusive_loss_unit"]["cov_all_le_d_ok"])
print("S-stride O_cov==1:", bugs["coverage_by_construction"]["S_stride_is_1"], cov_checks)
print("analytic density dead-code equal:", bugs["analytic_density_dead_code"]["equal"], bugs["analytic_density_dead_code"]["analytic_qhat_density"])
print("elapsed", round(time.monotonic() - T0, 2), "s")
