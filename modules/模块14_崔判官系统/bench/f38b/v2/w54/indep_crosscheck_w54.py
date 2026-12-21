# -*- coding: utf-8 -*-
"""W54 group-lead independent cross-check of leaf1 medium-tier key cells.

Recomputes (without reading leaf1's runner): crash event count, X_hazard
calibrated points, uniform at matched / target densities, and oracle at target
budgets.  Compares against the frozen leaf1 evidence values.
"""
from __future__ import annotations

import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402

BASE = os.path.join(WORKSPACE, "evidence", "tasks", "f38")


def theta_for_density(q, target_density, n, iters=80):
    lo, hi = 1e-9, float(q.sum()) + 1.0
    for _ in range(iters):
        mid = (lo + hi) / 2.0
        c = ins.threshold_place(q, mid)
        rho = c.sum() / n
        if rho > target_density:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


def main() -> int:
    sess = ins.build_session(BASE)
    model, _ = ins.fit_qhat(BASE)
    q = ins.q_by_step(model, sess)
    n = sess["n"]
    hz = ins.true_hazard(sess, "medium")
    crash = ins.crash_matrix(sess, "medium", ins.RHO, 500, 20261127)
    print("events", int(crash.sum()), "expected 7154")
    print("q mean %.6f true mean %.6f" % (q.mean(), hz.mean()))

    for d in (1, 3):
        cal = ins.calibrate_theta(q, q, d)
        e = ins.eval_det(cal["placement"], crash, (d,))
        print("X_hazard cal d=%d density=%.4f ckpts=%d prot=%.6f EL=%.4f"
              % (d, cal["density"], int(cal["placement"].sum()), e[d]["point"],
                 cal["expected_loss"]))

    # uniform at matched density (3 independent placement seeds)
    for p in (0.3125, 0.698, 0.782):
        vals = []
        for s in (101, 202, 303):
            P = ins.bernoulli_place_many(np.full(n, p), n, 500, s)
            vals.append(ins.eval_many(P, crash)[1]["point"])
        print("uniform p=%.4f d1 prot mean=%.4f range=[%.4f,%.4f]"
              % (p, float(np.mean(vals)), min(vals), max(vals)))

    # X_hazard at target densities (theta inverted to density)
    for tgt in (0.554, 0.610):
        th = theta_for_density(q, tgt, n)
        c = ins.threshold_place(q, th)
        e = ins.eval_det(c, crash, (1,))
        print("X_hazard target_density=%.3f -> realised=%.4f ckpts=%d d1 prot=%.4f"
              % (tgt, c.sum() / n, int(c.sum()), e[1]["point"]))

    # oracle at target budgets
    for tgt in (0.419, 0.460):
        C = max(1, min(n, int(round(tgt * n))))
        c = ins.oracle_place(hz, n, C, 1)
        e = ins.eval_det(c, crash, (1,))
        print("oracle target_density=%.3f C=%d realised=%.4f d1 prot=%.4f"
              % (tgt, C, c.sum() / n, e[1]["point"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
