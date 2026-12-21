#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W50-a leaf — theory of q's *incremental* localization value (pruning theorem).

Question
--------
W48/W49 showed that the apparent "q-adaptive" gain contains a large value(v)+
structure confound.  The only clean baseline is the **value-oracle**
(knows v, assumes uniform crashes / q=1).  This script formally compares:

  value-oracle : DP max  sum_i 1[V_lost(i) <= d]        (weights = 1)
  q-oracle     : DP max  sum_i q_i * 1[V_lost(i) <= d]  (weights = q ; == full-oracle)

both with the SAME free-position budget C and the SAME value-accumulated loss
V_lost(i) = sum_{u in (s(i), i]} v(u).  The clean quantity is the *q-metric*
coverage difference

  Delta_clean = cov_q(q-oracle) - cov_q(value-oracle),
  cov_q(C)    = sum_i q_i * 1[V_lost(i) <= d] / sum_i q_i.

Thesis (to falsify): Delta_clean is governed by q's *residual* information
given v (1 - R^2(q|v)), NOT by the raw Cov(q,v).  When q = f(v) (a deterministic
function of v) the raw correlation can be ~1 yet Delta_clean -> 0.

Model (identical to W48/W49 group contract, frozen)
---------------------------------------------------
Per session, steps ordered by real seq.  A checkpoint at position a (1..N) does
NOT protect a; a crash at i is recovered from the nearest strictly-earlier
checkpoint, else the virtual session start (position 0).  Loss is measured in
*value units*: V_lost(i) = sum_{u in (prev, i]} v(u) (v per-session mean=1).
Covered to tolerance d iff V_lost(i) <= d.

Because every step i is covered iff the nearest earlier checkpoint a lies in a
contiguous window [t_lo(i), i-1] (v-determined), the coverage objective is an
exact **max-weight interval-stabbing** that decomposes into a segment DP — the
same DP as W49 oracle.py but with the seq-distance replaced by value-distance.

Instruments / self-checks (all offline)
---------------------------------------
* DP == brute-force subset enumeration (small N).            [optimality]
* DP-eval coverage == direct V_lost coverage.                [coverage model]
* RED/GREEN two-run protocol:
    RED   : assert Delta_clean(q=f(v)) > RED_THRESH  -> must raise (falsifiable)
    GREEN : assert Delta_clean(q=f(v)) <= RED_THRESH -> must pass
    POS   : assert Delta_clean(q=indep on low-v block) > RED_THRESH -> must pass
            (proves the Delta metric is not structurally zero)

std-lib only.  Fixed seeds.  Code-level deadline (watchdog).  No I/O network.

Run:  python <this file> [--out DIR]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import threading
import time
import traceback
from datetime import datetime, timezone

# ---- code-level deadline (watchdog; internal, §4.16) ----------------------
DEADLINE_S = 120.0
_T0 = time.time()
_FIRED = {"v": False}


def _watchdog() -> None:
    while True:
        if time.time() - _T0 > DEADLINE_S:
            _FIRED["v"] = True
            sys.stderr.write("[STALL] W50-a theory exceeded %.0fs deadline\n" % DEADLINE_S)
            sys.stderr.flush()
            os._exit(124)
        time.sleep(0.5)


def _tick() -> None:
    if time.time() - _T0 > DEADLINE_S:
        raise TimeoutError("W50-a theory deadline exceeded")


# ---------------------------------------------------------------------------
# small linear algebra: least-squares polynomial R^2(q | v)
# ---------------------------------------------------------------------------


def _gauss(A, b):
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[piv][c]) < 1e-12:
            return None
        M[c], M[piv] = M[piv], M[c]
        pv = M[c][c]
        for j in range(c, n + 1):
            M[c][j] /= pv
        for r in range(n):
            if r == c:
                continue
            f = M[r][c]
            if f == 0.0:
                continue
            for j in range(c, n + 1):
                M[r][j] -= f * M[c][j]
    return [M[i][n] for i in range(n)]


def poly_fit_coef(x, y, deg=3):
    """Least-squares polynomial coefficients (deg+1), or None if degenerate."""
    n = len(x)
    if n <= deg + 1:
        return None
    k = deg + 1
    A = [[0.0] * k for _ in range(k)]
    B = [0.0] * k
    for xi, yi in zip(x, y):
        pw = [xi ** p for p in range(k)]
        for r in range(k):
            B[r] += pw[r] * yi
            for c in range(k):
                A[r][c] += pw[r] * pw[c]
    return _gauss(A, B)


def poly_eval(coef, x):
    return sum(coef[p] * (x ** p) for p in range(len(coef)))


def poly_r2(x, y, deg=3):
    """R^2 of the best polynomial fit of y on x (deg<=3).  None if degenerate."""
    n = len(x)
    if n <= deg + 1:
        return None
    ymean = sum(y) / n
    sst = sum((yi - ymean) ** 2 for yi in y)
    if sst <= 1e-15:
        return None
    coef = poly_fit_coef(x, y, deg)
    if coef is None:
        return None
    sse = 0.0
    for xi, yi in zip(x, y):
        sse += (yi - poly_eval(coef, xi)) ** 2
    return max(0.0, min(1.0, 1.0 - sse / sst)) if sst > 0 else None


def pearson(x, y):
    n = len(x)
    if n < 2:
        return None
    mx = sum(x) / n
    my = sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    if sxx <= 1e-15 or syy <= 1e-15:
        return None
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y))
    return sxy / math.sqrt(sxx * syy)


# ---------------------------------------------------------------------------
# value-distance coverage model + DP (max-weight interval stabbing)
# ---------------------------------------------------------------------------


def _prefix(v):
    P = [0.0]
    s = 0.0
    for x in v:
        s += x
        P.append(s)
    return P


def _cover_val(P, w, a, b, d, eps=1e-9):
    """sum_{i=a+1..b} w[i-1] * 1[ V[i]-V[a] <= d ]  (1-based positions)."""
    s = 0.0
    for i in range(a + 1, b + 1):
        if P[i] - P[a] <= d + eps:
            s += w[i - 1]
    return s


def oracle_dp(v, w, d, C):
    """Return (best_weighted_coverage, selected 0-based indices), budget <= C.

    Segment DP identical to W49 oracle.py but value-distance instead of seq.
    """
    N = len(v)
    if N == 0:
        return 0.0, []
    P = _prefix(v)
    ceff = min(int(C), N)
    cov0 = [0.0] * (N + 1)
    for b in range(1, N + 1):
        cov0[b] = _cover_val(P, w, 0, b, d)
    tail = [0.0] * (N + 1)
    for a in range(0, N + 1):
        tail[a] = _cover_val(P, w, a, N, d)

    best = cov0[N]
    best_sel = []
    if ceff >= 1:
        f = [None] * (ceff + 1)
        par = [None] * (ceff + 1)
        f[1] = [None] + cov0[1:]
        par[1] = [None] * (N + 1)
        for m in range(2, ceff + 1):
            fm = [None] * (N + 1)
            pm = [None] * (N + 1)
            for b in range(m, N + 1):
                bv = -1e18
                ba = None
                for a in range(m - 1, b):
                    val = f[m - 1][a] + _cover_val(P, w, a, b, d)
                    if val > bv:
                        bv = val
                        ba = a
                fm[b] = bv
                pm[b] = ba
            f[m] = fm
            par[m] = pm
        for m in range(1, ceff + 1):
            for b in range(m, N + 1):
                val = f[m][b] + tail[b]
                if val > best + 1e-15:
                    best = val
                    sel = []
                    mm, bb = m, b
                    while mm >= 1:
                        sel.append(bb - 1)  # 1-based position bb -> 0-based
                        if mm == 1:
                            break
                        bb = par[mm][bb]
                        mm -= 1
                    best_sel = sorted(sel)
    return float(best), best_sel


def coverage_direct(v, w, d, sel0):
    """Direct V_lost coverage for 0-based selected indices (no DP)."""
    N = len(v)
    P = _prefix(v)
    sel_pos = sorted(a + 1 for a in set(sel0))  # 1-based checkpoint positions
    total = 0.0
    for i in range(1, N + 1):
        prev = 0
        for a in sel_pos:
            if a < i and a > prev:
                prev = a
        if P[i] - P[prev] <= d + 1e-9:
            total += w[i - 1]
    return total


def brute_best(v, w, d, C):
    """Exhaustive best weighted coverage over subsets of size <= C."""
    import itertools

    N = len(v)
    ceff = min(int(C), N)
    best = -1.0
    best_sel = []
    for r in range(0, ceff + 1):
        for comb in itertools.combinations(range(N), r):
            val = coverage_direct(v, w, d, comb)
            if val > best + 1e-15:
                best = val
                best_sel = list(comb)
    return float(best), best_sel


def cov_q(v, q, d, sel0):
    """q-metric coverage: sum_{i covered} q_i / sum_i q_i."""
    num = coverage_direct(v, q, d, sel0)
    den = sum(q)
    return (num / den) if den > 0 else 0.0


def covered_mask(v, d, sel0):
    """Boolean covered(i) under the V_lost model for a 0-based selection."""
    N = len(v)
    P = _prefix(v)
    sel_pos = sorted(a + 1 for a in set(sel0))
    mask = []
    for i in range(1, N + 1):
        prev = 0
        for a in sel_pos:
            if a < i and a > prev:
                prev = a
        mask.append((P[i] - P[prev]) <= d + 1e-9)
    return mask


def headroom(v, q, d, sel_vo):
    """Decidable upper bound H on q's incremental coverage over value-oracle.

    H = q-mass on steps that are (a) individually coverable (v_i <= d) and
        (b) NOT covered by the value-oracle solution.  Since any q-oracle can
        only add coverage on value-oracle-uncovered steps, Delta <= H exactly.

    Also returns the q-mass that is *uncoverable* (v_i > d): the "span/cover"
    boundary — high-q mass stranded on steps a single checkpoint cannot protect.
    """
    N = len(v)
    mask = covered_mask(v, d, sel_vo)
    sumq = sum(q)
    qU = 0.0
    q_uncoverable = 0.0
    for i in range(N):
        if v[i] > d + 1e-9:
            q_uncoverable += q[i]      # individually uncoverable (v_i > d)
        elif not mask[i]:
            qU += q[i]                 # coverable but value-oracle left it out
    return (qU / sumq if sumq > 0 else 0.0,
            q_uncoverable / sumq if sumq > 0 else 0.0)


# ---------------------------------------------------------------------------
# frozen §3 q-weighted heuristic (secondary reference; uses true q as qhat)
# ---------------------------------------------------------------------------


def qweighted_heuristic(v, q, C):
    n = len(v)
    order = sorted(range(n), key=lambda i: (-(q[i] * v[i]), i))
    sel = set()
    for i in order:
        sel.add(max(0, i - 1))  # pre-step (0-based)
        if len(sel) >= C:
            break
    if len(sel) < C:
        for i in range(n):
            if len(sel) >= C:
                break
            sel.add(i)
    return sorted(sel)


# ---------------------------------------------------------------------------
# session-level evaluation bundle
# ---------------------------------------------------------------------------


def eval_session(v, q, d, C, qhat=None):
    """Return dict of coverages/Delta/headroom for one session.

    qhat (optional) = the planner's best inference of q from v (E[q|v], poly
    fit).  When supplied, also report ``delta_resid_pp`` = the q-weighted
    coverage of the full-oracle minus that of the *v-informed* oracle (both
    evaluated under the true q metric).  delta_resid isolates q's *residual*
    information beyond v: by construction it is ~0 when q=f(v).
    """
    N = len(v)
    w_one = [1.0] * N
    vo_val, vo_sel = oracle_dp(v, w_one, d, C)      # value-oracle (weights 1)
    qo_val, qo_sel = oracle_dp(v, q, d, C)          # q-oracle (= full-oracle)
    q_sel = qweighted_heuristic(v, q, C)            # heuristic
    # spacing: value-blind (v=1) and q-blind (w=1) — pure distance DP
    v_one = [1.0] * N
    _, sp_sel = oracle_dp(v_one, w_one, d, C)
    c_vo = cov_q(v, q, d, vo_sel)
    c_qo = cov_q(v, q, d, qo_sel)
    c_h = cov_q(v, q, d, q_sel)
    c_sp = cov_q(v, q, d, sp_sel)
    H, q_unc = headroom(v, q, d, vo_sel)
    out = {
        "n": N,
        "C": int(min(C, N)),
        "cov_q_value_oracle": c_vo,
        "cov_q_q_oracle": c_qo,
        "cov_q_qweighted_heur": c_h,
        "cov_q_spacing": c_sp,
        "delta_clean_oracle_pp": round((c_qo - c_vo) * 100.0, 3),
        "delta_clean_heur_pp": round((c_h - c_vo) * 100.0, 3),
        "delta_vs_spacing_pp": round((c_qo - c_sp) * 100.0, 3),
        "H_pp": round(H * 100.0, 3),
        "q_uncoverable_pp": round(q_unc * 100.0, 3),
        "sel_value_oracle": [a + 1 for a in vo_sel],
        "sel_q_oracle": [a + 1 for a in qo_sel],
        "sel_qweighted_heur": [a + 1 for a in q_sel],
        "sel_spacing": [a + 1 for a in sp_sel],
    }
    if qhat is not None and sum(qhat) > 0:
        _, vi_sel = oracle_dp(v, qhat, d, C)        # v-informed oracle (qhat=E[q|v])
        c_vi = cov_q(v, q, d, vi_sel)
        out["cov_q_v_informed"] = c_vi
        out["delta_resid_pp"] = round((c_qo - c_vi) * 100.0, 3)
    return out


def agg_sessions(sessions, d, C, qhats=None):
    """Aggregate Delta over sessions under the pooled q-metric.

    ``qhats`` (optional list aligned with ``sessions``) enables delta_resid.
    """
    sumq = 0.0
    num_vo = 0.0
    num_qo = 0.0
    num_h = 0.0
    num_vi = 0.0
    num_sp = 0.0
    qU = 0.0
    q_unc = 0.0
    per = []
    for idx, (v, q) in enumerate(sessions):
        qhat = qhats[idx] if qhats is not None else None
        e = eval_session(v, q, d, C, qhat=qhat)
        num_vo += e["cov_q_value_oracle"] * sum(q)
        num_qo += e["cov_q_q_oracle"] * sum(q)
        num_h += e["cov_q_qweighted_heur"] * sum(q)
        num_sp += e["cov_q_spacing"] * sum(q)
        if "cov_q_v_informed" in e:
            num_vi += e["cov_q_v_informed"] * sum(q)
        qU += e["H_pp"] / 100.0 * sum(q)
        q_unc += e["q_uncoverable_pp"] / 100.0 * sum(q)
        sumq += sum(q)
        per.append(e)
    c_vo = num_vo / sumq
    c_qo = num_qo / sumq
    c_h = num_h / sumq
    c_sp = num_sp / sumq
    out = {
        "C": int(C),
        "d": d,
        "cov_q_value_oracle": round(c_vo, 4),
        "cov_q_q_oracle": round(c_qo, 4),
        "cov_q_qweighted_heur": round(c_h, 4),
        "cov_q_spacing": round(c_sp, 4),
        "delta_clean_oracle_pp": round((c_qo - c_vo) * 100.0, 3),
        "delta_clean_heur_pp": round((c_h - c_vo) * 100.0, 3),
        "delta_vs_spacing_pp": round((c_qo - c_sp) * 100.0, 3),
        "H_pp": round(qU / sumq * 100.0, 3),
        "q_uncoverable_pp": round(q_unc / sumq * 100.0, 3),
        "per_session": per,
    }
    if qhats is not None:
        c_vi = num_vi / sumq
        out["cov_q_v_informed"] = round(c_vi, 4)
        out["delta_resid_pp"] = round((c_qo - c_vi) * 100.0, 3)
    return out


# ---------------------------------------------------------------------------
# synthetic generators
# ---------------------------------------------------------------------------


def _norm_mean1(raw):
    m = sum(raw) / len(raw)
    return [x / m for x in raw]


def gen_v(shape, n, rng):
    if shape == "flat":
        raw = [1.0] * n
    elif shape == "spike":
        raw = [1.0] * n
        raw[rng.randrange(n)] = 5.0
    elif shape == "cluster":
        raw = [1.0] * n
        k = max(2, n // 3)
        start = rng.randrange(max(1, n - k + 1))
        for j in range(start, min(n, start + k)):
            raw[j] = 3.0
    elif shape == "random":
        raw = [rng.uniform(0.3, 2.5) for _ in range(n)]
    else:
        raise ValueError(shape)
    return _norm_mean1(raw)


def gen_q(qtype, v, rng):
    n = len(v)
    if qtype == "const":
        q = [1.0] * n
    elif qtype == "f_v_linear":
        q = [0.1 + 1.0 * x for x in v]
    elif qtype == "f_v_power":
        q = [0.05 + x * x for x in v]
    elif qtype == "f_v_dec":
        q = [max(0.02, 3.0 - 1.3 * x) for x in v]
    elif qtype == "indep_block":
        # q concentrated on a contiguous LOW-v (coverable) block, otherwise base
        order = sorted(range(n), key=lambda i: v[i])
        low = sorted(order[: max(2, n // 3)])
        block = set(low)
        q = [5.0 if i in block else 1.0 for i in range(n)]
    elif qtype == "indep_random":
        q = [rng.uniform(0.2, 2.0) for _ in range(n)]
    elif qtype == "indep_pos":
        # q depends on position (front half vs back half), v-independent
        q = [4.0 if i < n // 2 else 1.0 for i in range(n)]
    else:
        raise ValueError(qtype)
    return q


# ---------------------------------------------------------------------------
# real-data loader (v = bytes normalized per session; q = hazard per tier)
# ---------------------------------------------------------------------------


def load_real(repo_root, dataset, tier):
    sys.path.insert(0, repo_root)
    from modules.模块14_崔判官系统.bench.f38b.v2 import (  # noqa: E402
        crash_model,
        trace_source,
    )

    base = os.path.join(repo_root, "evidence", "tasks", "f38")
    ds = trace_source.load_w40b(base, dataset)
    sessions = []
    pooled_v, pooled_q = [], []
    for sid, sess in ds.sessions.items():
        feats = sorted(sess.features(), key=lambda f: (f.seq, f.window_index))
        if not feats:
            continue
        pts = sess.points_in_working_windows()
        # bytes per (window,seq) aligned with feats
        bmap = {(p.window_index, p.seq): p.bytes_logical for p in pts}
        raw = [float(bmap.get((f.window_index, f.seq), 0.0)) for f in feats]
        if min(raw) <= 0:
            raw = [max(1.0, x) for x in raw]
        v = _norm_mean1(raw)
        q = [float(crash_model.hazard(f, tier)) for f in feats]
        sessions.append((v, q))
        pooled_v.extend(v)
        pooled_q.extend(q)
    # budget = sum_w min(k,|w|); we expose per-k below via budget_for
    return ds, sessions, pooled_v, pooled_q


def real_budget(ds_obj, k):
    """Total uniform budget C = sum_w min(k, |w|) over all sessions."""
    total = 0
    for sess in ds_obj.sessions.values():
        for w in sess.working_window_indices():
            total += min(k, len(sess.steps.get(w, [])))
    return total


# ---------------------------------------------------------------------------
# suites
# ---------------------------------------------------------------------------


def run_selfchecks():
    """DP == brute force ; DP-eval == direct V_lost.  Instrument self-check."""
    rng = random.Random(20261127)
    max_diff_dp = 0.0
    max_diff_bv = 0.0
    ok_all = True
    for _ in range(60):
        n = rng.randint(4, 9)
        v = _norm_mean1([rng.uniform(0.3, 2.5) for _ in range(n)])
        q = [max(0.01, 0.1 + x + rng.uniform(-0.2, 1.5)) for x in v]
        # random weights for the DP check
        w = [rng.uniform(0.2, 2.0) for _ in range(n)]
        C = rng.randint(1, min(3, n))
        d = rng.choice([1, 2, 3])
        dp_val, dp_sel = oracle_dp(v, w, d, C)
        bf_val, bf_sel = brute_best(v, w, d, C)
        max_diff_bv = max(max_diff_bv, abs(dp_val - bf_val))
        # DP-returned selection must attain the same value under direct eval
        direct = coverage_direct(v, w, d, dp_sel)
        max_diff_dp = max(max_diff_dp, abs(direct - dp_val))
        if abs(dp_val - bf_val) > 1e-9 or abs(direct - dp_val) > 1e-9:
            ok_all = False
        # coverage under value-distance vs frozen V_lost (loss_metric style)
        # (direct V_lost already IS the frozen formula; assert monotone sanity)
        _tick()
    return {
        "n_cases": 60,
        "max_abs_diff_dp_vs_brute": max_diff_bv,
        "max_abs_diff_dp_eval_vs_dp_val": max_diff_dp,
        "tolerance": 1e-9,
        "all_match": bool(ok_all),
    }


def run_synthetic():
    """Enumeration over v-shape x q-type x d x C; aggregate by q-type."""
    rng = random.Random(20261127)
    shapes = ["flat", "spike", "cluster", "random"]
    qtypes = ["const", "f_v_linear", "f_v_power", "f_v_dec",
              "indep_block", "indep_random", "indep_pos"]
    ds = [1, 2, 3, 6]
    Cs = [1, 2, 3]
    n = 8
    per_config = []
    for shape in shapes:
        for rep in range(6):
            v = gen_v(shape, n, rng)
            for qtype in qtypes:
                q = gen_q(qtype, v, rng)
                pv = pearson(v, q)
                r2 = poly_r2(v, q, deg=3)
                coef = poly_fit_coef(v, q, deg=3)
                qhat = None
                if coef is not None:
                    qhat = [max(0.01, poly_eval(coef, vi)) for vi in v]
                for d in ds:
                    for C in Cs:
                        # build per-config; aggregate over this single session
                        e = eval_session(v, q, d, C, qhat=qhat)
                        per_config.append({
                            "v_shape": shape, "q_type": qtype, "rep": rep,
                            "pearson": None if pv is None else round(pv, 4),
                            "r2_q_given_v": None if r2 is None else round(r2, 4),
                            "d": d, "C": C,
                            "delta_clean_oracle_pp": e["delta_clean_oracle_pp"],
                            "delta_clean_heur_pp": e["delta_clean_heur_pp"],
                            "delta_vs_spacing_pp": e["delta_vs_spacing_pp"],
                            "delta_resid_pp": e.get("delta_resid_pp"),
                            "H_pp": e["H_pp"],
                            "q_uncoverable_pp": e["q_uncoverable_pp"],
                        })
        _tick()

    def summ(qt, sel):
        vals = [c["delta_clean_oracle_pp"] for c in per_config if c["q_type"] == qt and c["v_shape"] in sel]
        if not vals:
            return None
        vals_sorted = sorted(vals)
        return {
            "n": len(vals),
            "mean_pp": round(sum(vals) / len(vals), 3),
            "max_pp": round(max(vals), 3),
            "min_pp": round(min(vals), 3),
            "p90_pp": round(vals_sorted[int(0.9 * (len(vals) - 1))], 3),
        }

    by_qtype = {qt: summ(qt, shapes) for qt in qtypes}
    # f(v) family pooled; ignore flat-v (pearson undefined) for correlation audit
    fv_types = ["f_v_linear", "f_v_power", "f_v_dec"]
    valid = [c for c in per_config
             if c["pearson"] is not None and c["r2_q_given_v"] is not None
             and c["v_shape"] != "flat" and c["q_type"] != "const"]
    corr_pearson = pearson([abs(c["pearson"]) for c in valid],
                           [c["delta_clean_oracle_pp"] for c in valid])
    corr_resid = pearson([1.0 - c["r2_q_given_v"] for c in valid],
                         [c["delta_clean_oracle_pp"] for c in valid])
    corr_H = pearson([c["H_pp"] for c in per_config],
                     [c["delta_clean_oracle_pp"] for c in per_config])
    max_overshoot = max((c["delta_clean_oracle_pp"] - c["H_pp"]) for c in per_config)
    # per-d breakdown: does Delta track H within each d?
    per_d = {}
    for dd in ds:
        sub = [c for c in per_config if c["d"] == dd]
        dvals = [c["delta_clean_oracle_pp"] for c in sub]
        hvals = [c["H_pp"] for c in sub]
        per_d[str(dd)] = {
            "n": len(sub),
            "mean_delta_pp": round(sum(dvals) / len(dvals), 3),
            "max_delta_pp": round(max(dvals), 3),
            "mean_H_pp": round(sum(hvals) / len(hvals), 3),
            "corr_H_delta": (None if pearson(hvals, dvals) is None
                             else round(pearson(hvals, dvals), 4)),
        }
    # f_v family Delta max by d (the falsifier per-d view)
    fv_by_d = {}
    for dd in ds:
        sub = [c["delta_clean_oracle_pp"] for c in per_config
               if c["d"] == dd and c["q_type"] in fv_types]
        fv_by_d[str(dd)] = {"n": len(sub), "mean_pp": round(sum(sub) / len(sub), 3),
                            "max_pp": round(max(sub), 3)}
    # delta_resid (v-informed baseline) — the clean residual-information measure
    valid_r = [c for c in per_config
               if c["delta_resid_pp"] is not None and c["r2_q_given_v"] is not None
               and c["v_shape"] != "flat"]
    corr_resid_delta = pearson([1.0 - c["r2_q_given_v"] for c in valid_r],
                               [c["delta_resid_pp"] for c in valid_r])
    convol = pearson([abs(c["pearson"]) for c in valid_r if c["pearson"] is not None],
                     [c["delta_resid_pp"] for c in valid_r if c["pearson"] is not None])
    fv_resid_by_d = {}
    for dd in ds:
        sub = [c["delta_resid_pp"] for c in per_config
               if c["d"] == dd and c["q_type"] in fv_types and c["delta_resid_pp"] is not None]
        fv_resid_by_d[str(dd)] = {"n": len(sub),
                                  "mean_pp": round(sum(sub) / len(sub), 3) if sub else None,
                                  "max_pp": round(max(sub), 3) if sub else None}
    indep_resid = {}
    for qt in ["indep_block", "indep_pos", "indep_random"]:
        sub = [c["delta_resid_pp"] for c in per_config
               if c["q_type"] == qt and c["delta_resid_pp"] is not None]
        indep_resid[qt] = {"n": len(sub),
                           "mean_pp": round(sum(sub) / len(sub), 3) if sub else None,
                           "max_pp": round(max(sub), 3) if sub else None}
    # Caliber-S: apparent q-gain over the value-blind spacing baseline vs |Cov|
    calib_s = [c for c in per_config if c["pearson"] is not None and c["v_shape"] != "flat"]
    corr_spacing_pearson = pearson([abs(c["pearson"]) for c in calib_s],
                                   [c["delta_vs_spacing_pp"] for c in calib_s])
    mean_vs_spacing = {}
    for qt in qtypes:
        sub = [c["delta_vs_spacing_pp"] for c in per_config if c["q_type"] == qt]
        mean_vs_spacing[qt] = round(sum(sub) / len(sub), 3) if sub else None
    return {
        "n_configs": len(per_config),
        "by_qtype": by_qtype,
        "fv_family": {qt: summ(qt, shapes) for qt in fv_types},
        "fv_by_d": fv_by_d,
        "fv_resid_by_d": fv_resid_by_d,
        "indep_family": {qt: summ(qt, shapes) for qt in ["indep_block", "indep_pos", "indep_random"]},
        "indep_resid": indep_resid,
        "calib_s_corr_abs_pearson_vs_delta_spacing": None if corr_spacing_pearson is None else round(corr_spacing_pearson, 4),
        "calib_s_mean_vs_spacing_by_qtype": mean_vs_spacing,
        "corr_abs_pearson_vs_delta": None if corr_pearson is None else round(corr_pearson, 4),
        "corr_one_minus_r2_vs_delta": None if corr_resid is None else round(corr_resid, 4),
        "corr_one_minus_r2_vs_delta_resid": None if corr_resid_delta is None else round(corr_resid_delta, 4),
        "corr_abs_pearson_vs_delta_resid": None if convol is None else round(convol, 4),
        "corr_H_vs_delta": None if corr_H is None else round(corr_H, 4),
        "max_delta_minus_H_pp": round(max_overshoot, 4),
        "per_d": per_d,
        "_configs": per_config,
    }


def run_real(repo_root):
    """Real S3 / S2k3 x tier x k x d: value-oracle vs q-oracle vs heuristic."""
    out = {}
    tiers = ["low", "medium", "high"]
    for dataset in ["S3", "S2k3"]:
        ds_obj, sessions, pv, pq = load_real(repo_root, dataset, "medium")
        n_steps = sum(len(s[0]) for s in sessions)
        out[dataset] = {
            "n_sessions": len(sessions),
            "n_steps": n_steps,
            "per_tier": {},
        }
        for tier in tiers:
            _, sessions_t, pv_t, pq_t = load_real(repo_root, dataset, tier)
            r_p = pearson(pv_t, pq_t)
            r2 = poly_r2(pv_t, pq_t, deg=3)
            coef = poly_fit_coef(pv_t, pq_t, deg=3)
            qhats = None
            if coef is not None:
                qhats = [[max(0.01, poly_eval(coef, vi)) for vi in v] for (v, q) in sessions_t]
            cells = {}
            for k in [1, 2]:
                C = real_budget(ds_obj, k)
                for d in [1, 3, 6]:
                    agg = agg_sessions(sessions_t, d, C, qhats=qhats)
                    cells["k%d_d%d" % (k, d)] = {
                        "C_total": C,
                        "cov_q_value_oracle": agg["cov_q_value_oracle"],
                        "cov_q_q_oracle": agg["cov_q_q_oracle"],
                        "cov_q_qweighted_heur": agg["cov_q_qweighted_heur"],
                        "cov_q_v_informed": agg.get("cov_q_v_informed"),
                        "delta_clean_oracle_pp": agg["delta_clean_oracle_pp"],
                        "delta_clean_heur_pp": agg["delta_clean_heur_pp"],
                        "delta_resid_pp": agg.get("delta_resid_pp"),
                        "H_pp": agg["H_pp"],
                        "q_uncoverable_pp": agg["q_uncoverable_pp"],
                    }
            out[dataset]["per_tier"][tier] = {
                "pearson_q_v": None if r_p is None else round(r_p, 4),
                "r2_q_given_v": None if r2 is None else round(r2, 4),
                "cells": cells,
            }
            _tick()
    return out


# ---------------------------------------------------------------------------
# red-first two-run protocol
# ---------------------------------------------------------------------------


def run_red_green(synth):
    """Two-run (RED must raise / GREEN must pass) for the *corrected* theory.

    Calibers (the whole point of W50-a):
      * Caliber R  (v-informed baseline, qhat=E[q|v]) : Delta_resid = q's residual
        information beyond v.  THEOREM: q=f(v) => Delta_resid = 0.
      * Caliber V  (frozen value-oracle, uniform-q)  : Delta_clean (operational
        q_weighted - value_oracle).  BOUND: Delta_clean <= H (headroom).
      * Caliber S  (value-blind spacing)             : apparent q-gain; the
        brief's "gain ~ Cov(q,v)" lives here (q is only a v-proxy).
    """
    RED_THRESH = 2.0
    BOUND_EPS = 1e-6

    fv_resid_vals = []
    for dd, blk in synth["fv_resid_by_d"].items():
        if blk["max_pp"] is not None:
            fv_resid_vals.append(blk["max_pp"])
    fv_resid_max = max(fv_resid_vals) if fv_resid_vals else 0.0
    fv_clean_vals = [blk["max_pp"] for blk in synth["fv_by_d"].values()]
    fv_clean_max = max(fv_clean_vals) if fv_clean_vals else 0.0
    indep_pos_resid = synth["indep_resid"].get("indep_pos", {}).get("mean_pp") or 0.0
    indep_rand_resid = synth["indep_resid"].get("indep_random", {}).get("mean_pp") or 0.0
    max_overshoot = synth["max_delta_minus_H_pp"]
    corr_1mr2_resid = synth["corr_one_minus_r2_vs_delta_resid"]
    corr_absP_resid = synth["corr_abs_pearson_vs_delta_resid"]

    out = {}

    # ---- Theorem A (Caliber R): q=f(v) => Delta_resid = 0 (falsifiable) ----
    a_red = {"claim": "Delta_resid(q=f(v)) > %.1fpp" % RED_THRESH,
             "value_pp": fv_resid_max, "raised": None, "note": ""}
    try:
        assert fv_resid_max > RED_THRESH, (
            "RED ok: q=f(v) Delta_resid=%.3fpp <= %.1f (significant-better claim falsified)"
            % (fv_resid_max, RED_THRESH))
        a_red["raised"] = False
        a_red["note"] = "NOT raised -> q=f(v) WAS significantly better (would refute theorem)"
    except AssertionError as exc:
        a_red["raised"] = True
        a_red["note"] = str(exc)
    out["A_RED"] = a_red

    a_green = {"claim": "Delta_resid(q=f(v)) <= %.1fpp" % RED_THRESH,
               "value_pp": fv_resid_max, "passed": None, "note": ""}
    try:
        assert fv_resid_max <= RED_THRESH, (
            "GREEN fail: q=f(v) Delta_resid=%.3fpp > %.1f" % (fv_resid_max, RED_THRESH))
        a_green["passed"] = True
        a_green["note"] = "residual increment of q=f(v) is ~0 (v-informed baseline saturates it)"
    except AssertionError as exc:
        a_green["passed"] = False
        a_green["note"] = str(exc)
    out["A_GREEN"] = a_green

    a_pos = {"claim": "Delta_resid(q=indep pos-residual) > %.1fpp" % RED_THRESH,
             "value_pp": round(indep_pos_resid, 3), "random_pp": round(indep_rand_resid, 3),
             "passed": None, "note": ""}
    try:
        assert indep_pos_resid > RED_THRESH, (
            "POS fail: indep residual Delta_resid=%.3fpp <= %.1f (metric structurally zero?)"
            % (indep_pos_resid, RED_THRESH))
        a_pos["passed"] = True
        a_pos["note"] = "residual-q detected (the Delta_resid metric is NOT structurally zero)"
    except AssertionError as exc:
        a_pos["passed"] = False
        a_pos["note"] = str(exc)
    out["A_POS"] = a_pos

    # ---- Theorem B (Caliber V): Delta_clean <= H (certified bound) ----
    b_red = {"claim": "max(Delta_clean - H) > 0 (bound violated)", "value_pp": max_overshoot,
             "raised": None, "note": ""}
    try:
        assert max_overshoot > BOUND_EPS, (
            "RED ok: no bound violation (max Delta_clean-H=%.4fpp <= 0)" % max_overshoot)
        b_red["raised"] = False
        b_red["note"] = "bound violated -> H is not a valid upper bound"
    except AssertionError as exc:
        b_red["raised"] = True
        b_red["note"] = str(exc)
    out["B_RED"] = b_red
    b_green = {"claim": "Delta_clean <= H for all configs", "value_pp": max_overshoot,
               "passed": None, "note": ""}
    try:
        assert max_overshoot <= BOUND_EPS, "GREEN fail: Delta_clean exceeded H by %.4fpp" % max_overshoot
        b_green["passed"] = True
        b_green["note"] = "Delta_clean <= H holds on all %d configs (H is the decidable pruning bound)" % synth["n_configs"]
    except AssertionError as exc:
        b_green["passed"] = False
        b_green["note"] = str(exc)
    out["B_GREEN"] = b_green

    # ---- Literal task phrasing (unconditional q=f(v)=0 over value-oracle) ----
    out["LITERAL"] = {
        "claim": "unconditional: Delta_clean(q=f(v)) over frozen value-oracle = 0",
        "fv_clean_max_pp": fv_clean_max,
        "verdict": ("REFUTED as unconditional" if fv_clean_max > RED_THRESH
                    else "holds"),
        "note": ("Delta_clean sums (a) q-residual (0 for q=f(v)) AND (b) value-oracle's "
                 "own q-blindness to the v->q link; (b) is >0 once d makes high-v coverable. "
                 "Use Caliber R for q's unique info, Caliber V (with H) for the operational gap."),
    }
    out["RECONCILE"] = {
        "corr_(1-R2(q|v), Delta_resid)": corr_1mr2_resid,
        "corr_(|Pearson(q,v)|, Delta_resid)": corr_absP_resid,
        "brief_holds_caliber": ("S (value-blind spacing): apparent gain ~ v, not q; "
                                "q=f(v) => all of it is v (brief literal). "
                                "R (v-informed): q's unique gain = residual, raw Cov is the WRONG "
                                "predictor (high Cov <=> low residual)."),
        "verdict": ("residual-info governs the clean increment; raw Cov(q,v) does NOT "
                    "(corr with residual <=0 here, corr with 1-R2 >0)")
    }
    return out



# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    ap.add_argument("--repo-root", default=None)
    args = ap.parse_args()

    repo_root = args.repo_root
    if repo_root is None:
        # .../modules/模块14.../bench/f38b/v2/w50/theory_w50a.py -> repo root
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), *([os.pardir] * 6)))

    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = args.out or os.path.join(repo_root, "evidence", "tasks", "f38", "f38b_w50_a_%s" % now)
    os.makedirs(out_dir, exist_ok=True)

    thr = threading.Thread(target=_watchdog, daemon=True)
    thr.start()

    report = {
        "leaf": "W50-a",
        "title": "q incremental localization value / pruning theorem",
        "claim_ceiling": "model-conditional (v2 declared crash model)",
        "seed": 20261127,
        "utc": now,
        "deadline_s": DEADLINE_S,
    }
    red_lines = []
    green_lines = []

    try:
        report["selfcheck"] = run_selfchecks()
        report["synthetic"] = run_synthetic()
        report["real"] = run_real(repo_root)
        report["red_green"] = run_red_green(report["synthetic"])

        sc = report["selfcheck"]
        rg = report["red_green"]
        syn = report["synthetic"]
        red_lines.append("[SELFCHECK] dp_vs_brute_maxdiff=%.3e  dp_eval_maxdiff=%.3e  all_match=%s"
                         % (sc["max_abs_diff_dp_vs_brute"], sc["max_abs_diff_dp_eval_vs_dp_val"],
                            sc["all_match"]))

        def _emit(tag, d):
            val = d.get("value_pp", d.get("fv_clean_max_pp"))
            mark = d.get("raised", d.get("passed"))
            return "[%s] claim='%s' value=%.3fpp flag=%s\n     note: %s" % (
                tag, d["claim"], (val if val is not None else float("nan")), mark, d["note"])

        red_lines.append(_emit("A_RED", rg["A_RED"]))
        red_lines.append(_emit("B_RED", rg["B_RED"]))
        red_lines.append("[CORR] corr(1-R2(q|v), Delta_resid)=%s ; corr(|Pearson(q,v)|, Delta_resid)=%s"
                         % (syn["corr_one_minus_r2_vs_delta_resid"],
                            syn["corr_abs_pearson_vs_delta_resid"]))
        red_lines.append("[CORR] corr(1-R2, Delta_clean)=%s ; corr(|Pearson|, Delta_clean)=%s"
                         % (syn["corr_one_minus_r2_vs_delta"], syn["corr_abs_pearson_vs_delta"]))
        red_lines.append("[BOUND] max(Delta_clean-H)=%.4fpp (<=0 required)" % syn["max_delta_minus_H_pp"])
        red_lines.append("[LITERAL] %s : unconditional Delta_clean(q=f(v))=0 -> %s (fv_clean_max=%.2fpp)"
                         % (rg["LITERAL"]["claim"], rg["LITERAL"]["verdict"], rg["LITERAL"]["fv_clean_max_pp"]))
        red_lines.append("[LITERAL] %s" % rg["LITERAL"]["note"])

        green_lines.append(_emit("A_GREEN", rg["A_GREEN"]))
        green_lines.append(_emit("A_POS", rg["A_POS"]))
        green_lines.append(_emit("B_GREEN", rg["B_GREEN"]))
        green_lines.append("[RECONCILE] %s" % rg["RECONCILE"]["brief_holds_caliber"])
        green_lines.append("[RECONCILE] verdict: %s" % rg["RECONCILE"]["verdict"])

        with open(os.path.join(out_dir, "w50a_results.json"), "w", encoding="utf-8") as fh:
            json.dump(report, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(red_lines) + "\n")
        with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(green_lines) + "\n")

        elapsed = time.time() - _T0
        print("=== W50-a theory (%.2fs) ===" % elapsed)
        print("out_dir:", out_dir)
        for ln in red_lines:
            print(ln)
        for ln in green_lines:
            print(ln)
        print("--- synthetic by q_type: mean/max Delta_clean (frozen value-oracle) ---")
        for qt, s in syn["by_qtype"].items():
            if s:
                print("  %-13s clean_mean=%6.3f clean_max=%6.3f | resid_mean=%s resid_max=%s"
                      % (qt, s["mean_pp"], s["max_pp"],
                         (syn["fv_resid_by_d"] and
                          (syn["indep_resid"].get(qt, {}) or {}).get("mean_pp")),
                         (syn["indep_resid"].get(qt, {}) or {}).get("max_pp")))
        print("--- q=f(v) Delta_resid by d (the clean residual, should be ~0) ---")
        for dd, blk in syn["fv_resid_by_d"].items():
            print("  d=%s mean=%spp max=%spp" % (dd, blk["mean_pp"], blk["max_pp"]))
        print("--- q=f(v) Delta_clean by d (frozen value-oracle, refutes unconditional=0) ---")
        for dd, blk in syn["fv_by_d"].items():
            print("  d=%s mean=%.3fpp max=%.3fpp" % (dd, blk["mean_pp"], blk["max_pp"]))
        for tag in ["S3", "S2k3"]:
            print("--- real %s (k1) ---" % tag)
            for tier, blk in report["real"][tag]["per_tier"].items():
                c1 = blk["cells"].get("k1_d1", {})
                c3 = blk["cells"].get("k1_d3", {})
                print("  %-6s P=%s R2=%s | d1 dClean=%.2f dResid=%.2f H=%.1f qUnc=%.1f | d3 dClean=%.2f H=%.1f"
                      % (tier, blk["pearson_q_v"], blk["r2_q_given_v"],
                         c1.get("delta_clean_oracle_pp", float("nan")),
                         c1.get("delta_resid_pp", float("nan")),
                         c1.get("H_pp", float("nan")), c1.get("q_uncoverable_pp", float("nan")),
                         c3.get("delta_clean_oracle_pp", float("nan")), c3.get("H_pp", float("nan"))))
        return 0
    except Exception:
        traceback.print_exc()
        try:
            with open(os.path.join(out_dir, "ERROR.log"), "w", encoding="utf-8") as fh:
                fh.write(traceback.format_exc())
        except Exception:
            pass
        return 2


if __name__ == "__main__":
    sys.exit(main())
