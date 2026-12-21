#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A audit: R (regime-count) assumption sensitivity.

Main apparatus caps R at R_MAX=64 => region LENGTH grows with L, so per-region
learning data grows. Test: if R grows with L (R=L//1000 or R=L//100), region
length stays fixed and the "advantage grows with scale" should flatten.
Read-only; monkeypatches M.n_regions in-memory only (file untouched).
Deadline in-script (<=110s).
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
OUT = r"D:\eureka_agent\test_reports\f38\f38b_w72a_audit"
sys.path.insert(0, MOD)
os.makedirs(OUT, exist_ok=True)

from w72a import scale_model as M  # noqa: E402


def over():
    return (time.monotonic() - T0) > DEADLINE


def write(name, obj):
    with open(os.path.join(OUT, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=lambda o: str(o))


CFG = dict(M.DEFAULT_CFG)
ORIG = M.n_regions


def run_with_R(L, nseed, Rfn):
    M.n_regions = Rfn
    try:
        agg = {s: {"O_exp": []} for s in M.STRATEGIES}
        for sd in range(1000, 1000 + nseed):
            r = M.run_session_mc(int(L), CFG, sd)
            for s in M.STRATEGIES:
                agg[s]["O_exp"].append(float(r[s]["O_exp"]))
        out = {s: float(np.mean(agg[s]["O_exp"])) for s in M.STRATEGIES}
        out["region_len"] = float(L) / float(Rfn(L))
        out["R"] = int(Rfn(L))
        out["rel_adv"] = (out["S-stride"] - out["qhat-DP"]) / out["S-stride"] if out["S-stride"] else None
        return out
    finally:
        M.n_regions = ORIG


SCHEMES = {
    "fixed_R64 (main)": (lambda L: max(M.R_MIN, min(M.R_MAX, int(L // M.REGION_MIN)))),
    "R_grows_L_over_1000": (lambda L: max(4, int(L // 1000))),
    "R_grows_L_over_100": (lambda L: max(4, int(L // 100))),
}
NS = {10 ** 4: 12, 10 ** 5: 8, 10 ** 6: 6}

res = {"note": "rel_adv = (S-stride - qhat)/S-stride on O_exp (Block same seeds 1000+)"}
for sname, Rfn in SCHEMES.items():
    res[sname] = {}
    for L in (10 ** 4, 10 ** 5, 10 ** 6):
        if over():
            res[sname][str(L)] = {"status": "UNDECIDABLE_deadline"}
            continue
        r = run_with_R(L, NS[L], Rfn)
        res[sname][str(L)] = {
            "R": r["R"],
            "region_len": round(r["region_len"], 1),
            "S_stride_O_exp": round(r["S-stride"], 4),
            "qhat_O_exp": round(r["qhat-DP"], 4),
            "oracle_O_exp": round(r["oracle"], 4),
            "rel_adv": round(r["rel_adv"], 4),
        }

write("audit_R.json", res)

print("=== R-assumption sensitivity (rel_adv_O_exp vs L) ===")
for sname in SCHEMES:
    line = "%-22s" % sname
    for L in (10 ** 4, 10 ** 5, 10 ** 6):
        v = res[sname].get(str(L), {})
        if "rel_adv" in v:
            line += "  L=1e%d R=%-6d len=%-7.0f adv=%.3f |" % (
                int(np.log10(L)), v["R"], v["region_len"], v["rel_adv"])
        else:
            line += "  L=1e%d %s |" % (int(np.log10(L)), v.get("status", "?"))
    print(line)
print("elapsed", round(time.monotonic() - T0, 2), "s")
