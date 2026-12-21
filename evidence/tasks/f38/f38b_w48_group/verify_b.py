# -*- coding: utf-8 -*-
"""Group-lead independent verification for W48-b.

Independent aggregation (Wilson / P(L<=d) computed here). Mirrors the leaf's MC
seeding for the main cells (uniform re-drawn per crash seed as seed*1000+17;
q-adaptive deterministic); the W47 self-check uses uniform seeded by `seed`
(exactly as v2 compare.py does).

Checks: (a) W47 danger-front self-check, (b) key cell, (c) pre-step confound
(forward vs reverse vs oracle ranking under an identical placement rule).
"""
from __future__ import annotations

import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if WS not in sys.path:
    sys.path.insert(0, WS)

import numpy as np

from modules.模块14_崔判官系统.bench.f38b.v2 import crash_model, loss_metric, trace_source
from modules.模块14_崔判官系统.bench.f38b.v2.w48 import equal_budget as eb

BASE = os.path.join(WS, "test_reports", "f38")
T0 = time.monotonic()
DEADLINE = 110.0


def wilson_lb(k, n, z=1.959963984540054):
    if n == 0:
        return 0.0
    p = k / n
    den = 1 + z * z / n
    c = p + z * z / (2 * n)
    m = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return max(0.0, (c - m) / den)


def stats(losses, ds):
    n = len(losses)
    out = {d: {"p": round(sum(1 for L in losses if L <= d) / n, 4) if n else 0.0,
               "lb": round(wilson_lb(sum(1 for L in losses if L <= d), n), 4)}
           for d in ds}
    out["n"] = n
    return out


def points_of(feats):
    return [loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical) for f in feats]


def collect(ds, mode, tier, n_seeds, uniform_place, qa_place):
    """Returns (uniform_losses, qa_losses). uniform_place(feats, seed)."""
    acc_u, acc_q = [], []
    for sid, sess in ds.sessions.items():
        feats = sess.features()
        if not feats:
            continue
        sp = sess.all_points()
        qpts = points_of(qa_place(feats, sid))
        for seed in range(n_seeds):
            cs = crash_model.generate_crashes(feats, mode, tier, seed)
            if not cs.y_phys:
                continue
            upts = points_of(uniform_place(feats, seed))
            for f in cs.y_phys:
                c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
                acc_u.append(loss_metric.loss_for_crash(c, upts, sp, loss_metric.CALIBER_SESSION_START))
                acc_q.append(loss_metric.loss_for_crash(c, qpts, sp, loss_metric.CALIBER_SESSION_START))
    return acc_u, acc_q


def main():
    ds = trace_source.load_w40b(BASE, "S3")
    diag = {}

    # (a) W47 self-check: uniform seeded by crash seed (v2 compare.py semantics)
    for tier in ("low", "medium", "high"):
        u, d = collect(ds, "risk_conditioned", tier, 40,
                       lambda fe, s: crash_model.place_uniform(fe, 1, s),
                       lambda fe, sid: crash_model.place_danger_front(fe, tier, 1))
        diag["rc|%s" % tier] = {"gap_d1": round(stats(d, [1])[1]["p"] - stats(u, [1])[1]["p"], 4), "n": len(u)}
        if time.monotonic() - T0 > DEADLINE:
            raise SystemExit("deadline")
    u, d = collect(ds, "uniform_crash", "high", 40,
                   lambda fe, s: crash_model.place_uniform(fe, 1, s),
                   lambda fe, sid: crash_model.place_danger_front(fe, "high", 1))
    diag["uc|high"] = {"gap_d1": round(stats(d, [1])[1]["p"] - stats(u, [1])[1]["p"], 4), "n": len(u)}

    # (b/c) key cell, 60 seeds, uniform seed*1000+17 (leaf main-MC semantics)
    model, calib_diag = eb.fit_calibration(trace_source.load_w15_pooled(BASE, "S2"), "W15S2")
    qcache = {}

    def q_of(feats, sid):
        key = (sid, len(feats))
        if key not in qcache:
            qcache[key] = eb.predict_session_q(model, feats, "W40bS3")
        return qcache[key]

    strategies = {
        "uniform": None,
        "qa_global": lambda fe, sid: eb.place_q(fe, q_of(fe, sid), eb.budget_count(fe, 1), "global"),
        "qa_floor1": lambda fe, sid: eb.place_q(fe, q_of(fe, sid), eb.budget_count(fe, 1), "floor1"),
        "qa_reverse": lambda fe, sid: eb.place_q(fe, q_of(fe, sid), eb.budget_count(fe, 1), "global", reverse=True),
        "qa_reverse_floor1": lambda fe, sid: eb.place_q(fe, q_of(fe, sid), eb.budget_count(fe, 1), "floor1", reverse=True),
        "qa_oracle": lambda fe, sid: eb.place_q(
            fe, np.asarray([crash_model.hazard(f, "high") for f in fe], float),
            eb.budget_count(fe, 1), "global"),
    }
    key = {}
    for name, fn in strategies.items():
        u, q = collect(ds, "risk_conditioned", "high", 60,
                       lambda fe, s: crash_model.place_uniform(fe, 1, s * 1000 + 17),
                       (lambda fe, sid: fe) if fn is None else fn)
        key[name] = stats(u if fn is None else q, [1, 3, 6, 12])
        if time.monotonic() - T0 > DEADLINE:
            raise SystemExit("deadline")

    out = {
        "selfcheck_S3_40seeds": diag,
        "key_cell_S3_rc_high_60seeds": key,
        "delta_d1_vs_uniform": {k: round(v[1]["p"] - key["uniform"][1]["p"], 4) for k, v in key.items()},
        "delta_d6_vs_uniform": {k: round(v[6]["p"] - key["uniform"][6]["p"], 4) for k, v in key.items()},
        "ranking_effect_forward_minus_reverse_d1": round(key["qa_global"][1]["p"] - key["qa_reverse"][1]["p"], 4),
        "calib": calib_diag,
        "elapsed_s": round(time.monotonic() - T0, 3),
    }
    with open(os.path.join(HERE, "verify_b.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
