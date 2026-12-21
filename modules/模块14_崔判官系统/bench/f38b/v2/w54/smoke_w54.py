# -*- coding: utf-8 -*-
"""W54 smoke check for the group-level instrument (no experiment judgement)."""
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


def main() -> int:
    sess = ins.build_session(BASE, ins.N_STEPS, ins.CANVAS_SEED)
    print("session", sess["sid"], "n", sess["n"], "windows", sess["window_sizes"])
    model, diag = ins.fit_qhat(BASE)
    print("qhat rows", diag["n_rows"], "rate", diag["rate_params"])
    q = ins.q_by_step(model, sess)
    print("q range", float(q.min()), float(q.max()), "mean", float(q.mean()))
    hz = ins.true_hazard(sess, "medium")
    print("h range", float(hz.min()), float(hz.max()), "mean", float(hz.mean()))
    crash = ins.crash_matrix(sess, "medium", ins.RHO, 50, 7, haz=hz)
    print("crash events/50 reps", int(crash.sum()))

    # loss_vector vs loss_matrix agreement
    c = ins.threshold_place(q, 2.0)
    Lv = ins.loss_vector(c)
    Lm = ins.loss_matrix(c[None, :])[0]
    print("loss agree", bool(np.array_equal(Lv, Lm)), "ckpts", int(c.sum()),
          "perwin", ins.per_window_counts(c, sess))

    for d in (0, 1, 3, 10):
        cal = ins.calibrate_theta(q, q, d)
        e = ins.eval_det(cal["placement"], crash, (d,))
        print("d=%d theta=%.4g EL_hat=%.3f density=%.3f prot=%.3f"
              % (d, cal["theta"], cal["expected_loss"], cal["density"],
                 e[d]["point"]))

    dense = np.ones(sess["n"], dtype=bool)
    print("dense d0 prot", ins.eval_det(dense, crash, (0,))[0]["point"])

    # inclusive DP brute-force cross-check on a small synthetic instance
    import itertools
    def brute(weights, n, C, d):
        best = -1.0
        for comb in itertools.combinations(range(n), min(C, n)):
            c = np.zeros(n, dtype=bool); c[list(comb)] = True
            L = ins.loss_vector(c)
            best = max(best, float(sum(weights[j] for j in range(n) if L[j] <= d)))
        return best
    wtest = np.round(np.linspace(1, 3, 8), 3)
    for C in (1, 2, 3):
        for d in (0, 1, 2):
            cdp = ins.dp_place(wtest, 8, C, d)
            L = ins.loss_vector(cdp)
            vdp = float(sum(wtest[j] for j in range(8) if L[j] <= d))
            vbf = brute(wtest, 8, C, d)
            print("dpcheck C=%d d=%d dp=%.3f brute=%.3f ok=%s"
                  % (C, d, vdp, vbf, abs(vdp - vbf) < 1e-9))

    n = sess["n"]
    for C in (5, 20):
        co = ins.oracle_place(hz, n, C, 1)
        cs = ins.spacing_place(n, C, 1)
        eo = ins.eval_det(co, crash)
        es = ins.eval_det(cs, crash)
        print("C=%d oracle_d1=%.3f spacing_d1=%.3f (ckpts %d/%d)"
              % (C, eo[1]["point"], es[1]["point"], int(co.sum()), int(cs.sum())))

    p = np.full(n, 0.2)
    P = ins.bernoulli_place_many(p, n, 50, 11)
    em = ins.eval_many(P, crash)
    print("uniform p=0.2 density=%.3f d1=%.3f d5=%.3f"
          % (em["density"], em[1]["point"], em[5]["point"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
