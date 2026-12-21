"""Group-level fairness anchor: default generator constants, 7-tier support, heldout seed.

Fills the comparability gap between R1-b's 6-tier baseline slope (0.5006) and the
7-tier cell slopes. Read-only against the frozen instrument; writes only this dir.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
H0 = r"D:\eureka_agent\test_reports\f38\h0_calibration_20261116"
MOD = r"D:\eureka_agent\modules\模块14_崔判官系统"
for p in (H0, MOD):
    if p not in sys.path:
        sys.path.insert(0, p)

import numpy as np
import generator
import probe_round3 as r3
from cui_calibration import estimate_q


def slope(xs, ys):
    x = np.asarray(xs, dtype=float)
    y = np.asarray(ys, dtype=float)
    xm, ym = x.mean(), y.mean()
    return float(((x - xm) * (y - ym)).sum() / ((x - xm) ** 2).sum())


def run(tiers, label):
    calib = generator.generate_split(20261119, tiers=tiers)
    params, diag = r3.fit_v3_params(calib)
    held = generator.generate_split(20261118, tiers=tiers)
    q = np.array([estimate_q(r, algorithm="v3-eb-posterior", params=params)["q"]
                  for r in held["features"]], dtype=float)
    p = np.array(held["p_true"], dtype=float)
    y = np.array(held["y"], dtype=int)
    means, ns = [], []
    for t in tiers:
        m = p == t
        means.append(float(q[m].mean()))
        ns.append(int(m.sum()))
    out = {
        "label": label,
        "n_tiers": len(tiers),
        "tier_mean_q": means,
        "tier_n": ns,
        "slope": slope(tiers, means),
        "bias_at_070": (means[list(tiers).index(0.70)] - 0.70
                        if 0.70 in tiers else None),
        "pearson": float(np.corrcoef(q, p)[0, 1]),
        "n": int(q.size),
    }
    return out


T7 = (0.01, 0.05, 0.10, 0.20, 0.40, 0.70, 0.80)
T6 = (0.01, 0.05, 0.10, 0.20, 0.40, 0.80)

res = [run(T6, "default-constants / 6-tier / heldout"),
       run(T7, "default-constants / 7-tier / heldout")]
for r in res:
    print(json.dumps(r, ensure_ascii=False))
with open(os.path.join(HERE, "baseline7_fairness.json"), "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)
