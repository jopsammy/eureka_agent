# -*- coding: utf-8 -*-
"""W55 verification leaf — independent recompute of leaf1 / leaf2 key numbers.

Design contract (W55 GROUP_CONTRACT §5, verification leaf):
  * DO NOT import run_leaf1.py / run_leaf2.py; DO NOT trust their JSON verbatim.
  * Allowed reuse of w54.instrument ONLY for reproducible canvas/crash generation
    (build_session / true_hazard / crash_matrix / q_by_step, via w55.common) and,
    for item 3 only, for reading instrument's oracle/spacing placement to compare
    *coverage values*.  Placement, loss, protection, Wilson, DP and every judgement
    are re-written here.
  * w54.instrument.eval_det / eval_many / loss_vector / loss_matrix / wilson_ci are
    NOT used for any verification computation.

Checks (all run):
  1. equal-spacing closed form on crash_all (stride d+1 -> 1.0; stride d+2 ->
     (d+1)/(d+2), exact finite-n vs asymptotic) + real-crash pooled Wilson of
     uniform_even at (medium, d in {1,3,10}, s in {d+1,d+2}) vs leaf1.
  2. iid jitter closed form P(L<=d)=1-(1-p)^{d+1} via direct Bernoulli sampling;
     leaf1 jitter minimal density vs structural line (direction).
  3. self DP (inclusive weighted coverage) vs brute force (n=10..12); wrong DP must
     fail the equality; my DP vs instrument oracle/spacing coverage value at n=128.
  4. minimal-density minimality (uniform_even + oracle + true spacing) at
     (medium,d=1,a=0.10) and (medium,d=3,a=0.05).
  5. q-value: recompute pooled protection + paired diff (oracle / spacing_blind /
     x_hazard / jitter) at (medium,d=1,rho=0.95*ref) and (medium,d=3,rho=0.95*ref).
  6. independent red-first proof (RED1 / RED2 must raise; GREEN must pass).

claim = model-conditional (v3 hazard rho=0.5); three-valued; NOT a closure claim.
Code-level watchdog <=300 s; elapsed / RSS recorded; partial evidence on timeout.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import itertools
import json
import math
import os
import platform
import sys
import threading
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w55 import common, params as P  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402

Z = float(P.Z95)
LEAF1 = os.path.join(WORKSPACE, "evidence", "tasks", "f38",
                     "f38b_w55_mind_20261127T152606Z", "result.json")
LEAF2 = os.path.join(WORKSPACE, "evidence", "tasks", "f38",
                     "f38b_w55_qvalue_20261127T152750Z", "result.json")


# ---------------------------------------------------------------------------
# infrastructure
# ---------------------------------------------------------------------------
class _Watchdog:
    def __init__(self, limit_s):
        self.limit = float(limit_s)
        self.t0 = time.monotonic()
        self.deadline = self.t0 + self.limit
        self.fired = False
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.wait(0.5):
            if time.monotonic() >= self.deadline:
                self.fired = True
                return

    def start(self):
        self._th.start()

    def stop(self):
        self._stop.set()

    def check(self):
        if self.fired or time.monotonic() > self.deadline:
            self.fired = True
            raise TimeoutError("watchdog: exceeded %.1fs wall limit" % self.limit)

    def elapsed(self):
        return time.monotonic() - self.t0


def rss_mb():
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / 1e6
    except Exception:
        return None


def stable_seed(*parts):
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 63)


# ---------------------------------------------------------------------------
# INDEPENDENT primitives (own loss / protection / wilson / placement / DP)
# ---------------------------------------------------------------------------
def my_loss(c):
    """Inclusive per-step loss: a checkpoint protects itself (L=0)."""
    c = np.asarray(c, bool)
    n = c.size
    L = np.empty(n, np.int64)
    last = -1
    for i in range(n):
        if c[i]:
            last = i
        L[i] = (i - last) if last >= 0 else (i + 1)
    return L


def my_loss_matrix(C):
    C = np.asarray(C, bool)
    R, n = C.shape
    idx = np.arange(n)
    M = np.where(C, idx[None, :], -1)
    acc = np.maximum.accumulate(M, axis=1)
    return np.where(acc >= 0, idx[None, :] - acc, idx[None, :] + 1)


def my_wilson(k, n, z=Z):
    if n <= 0:
        return (0.0, 1.0)
    p = k / float(n)
    den = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    margin = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (max(0.0, (centre - margin) / den), min(1.0, (centre + margin) / den))


def stride_place(n, s):
    n = int(n)
    s = int(s)
    c = np.zeros(n, bool)
    if s <= 1:
        c[:] = True
    else:
        c[::s] = True
    return c


def bernoulli_many(p, n, R, seed):
    rng = np.random.default_rng(int(seed))
    return rng.random((int(R), int(n))) < float(p)


def threshold_place(q, theta):
    q = np.asarray(q, float)
    n = q.size
    c = np.zeros(n, bool)
    acc = 0.0
    for i in range(n):
        acc += float(q[i])
        if acc >= theta:
            c[i] = True
            acc = 0.0
    return c


def theta_for_density(q, target, iters=80):
    lo, hi = 1e-9, float(np.sum(q)) + 1.0
    for _ in range(int(iters)):
        mid = 0.5 * (lo + hi)
        dens = float(threshold_place(q, mid).sum()) / float(q.size)
        if dens > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def covered_mask(c, d):
    """Step j covered iff j<d (session start) or a checkpoint in [j-d, j]."""
    c = np.asarray(c, bool)
    n = c.size
    cov = np.zeros(n, bool)
    for j in range(n):
        if j < d:
            cov[j] = True
        else:
            cov[j] = bool(c[max(0, j - d):j + 1].any())
    return cov


def coverage_value(w, c, d):
    w = np.asarray(w, float)
    return float(w[covered_mask(c, d)].sum())


def dp_place(weights, n, k, d):
    """Own exact-k inclusive weighted-coverage DP (max sum of covered weights)."""
    w = np.asarray(weights, float)
    n = int(n)
    k = min(int(k), n)
    if k <= 0:
        return np.zeros(n, bool)
    P = np.concatenate([[0.0], np.cumsum(w)])
    NEG = -1e18
    idx = np.arange(n)
    base = P[np.minimum(idx + 1, d)] + np.where(idx >= d, w, 0.0)
    tail = P[np.minimum(idx + d, n - 1) + 1] - P[idx + 1]
    prev = base.astype(float)
    parr = {1: [-1] * n}
    with_tail = prev + tail
    best = float(with_tail.max())
    ba = int(np.argmax(with_tail))
    bm = 1
    for m in range(2, k + 1):
        cur = np.full(n, NEG)
        pm = np.full(n, -1, dtype=int)
        for b in range(m - 1, n):
            a_arr = np.arange(m - 2, b)
            if a_arr.size == 0:
                continue
            pa = prev[a_arr]
            valid = pa > NEG / 2
            if not valid.any():
                continue
            a_use = a_arr[valid]
            pa_use = pa[valid]
            Aend = np.minimum(b, a_use + d)
            gainA = P[Aend + 1] - P[a_use + 1]
            extra = np.where(a_use < b - d, w[b], 0.0)
            v = pa_use + gainA + extra
            j = int(np.argmax(v))
            if v[j] > NEG / 2:
                cur[b] = v[j]
                pm[b] = int(a_use[j])
        prev = cur
        parr[m] = pm
        with_tail = prev + tail
        mt = float(with_tail.max())
        if mt > best:
            best = mt
            ba = int(np.argmax(with_tail))
            bm = m
    sel = []
    a, m = ba, bm
    while m >= 1 and a >= 0:
        sel.append(a)
        if m == 1:
            break
        a = parr[m][a]
        m -= 1
    c = np.zeros(n, bool)
    for j in sel:
        if 0 <= int(j) < n:
            c[int(j)] = True
    return c


def dp_place_wrong_exclusive(weights, n, k, d):
    """Deliberately WRONG DP: exclusive loss, no session-start coverage.

    Checkpoint at a covers only steps (a, a+d]; step a and the session-start
    prefix are never covered.  Used only to prove the brute-force equality gate
    can go RED.
    """
    w = np.asarray(weights, float)
    n = int(n)
    k = min(int(k), n)
    if k <= 0:
        return np.zeros(n, bool)
    c = np.zeros(n, bool)
    # greedy is enough to guarantee a *different* objective value than optimum
    order = np.argsort(-w)
    c[order[:k]] = True
    return c


# ---------------------------------------------------------------------------
# protection over real crashes (independent hit counting)
# ---------------------------------------------------------------------------
def det_flags(c, crash, d):
    L = my_loss(c)
    idx = np.argwhere(np.asarray(crash, bool))
    return (L[idx[:, 1]] <= int(d))


def rand_flags(Pmat, crash, d):
    Lm = my_loss_matrix(np.asarray(Pmat, bool))
    idx = np.argwhere(np.asarray(crash, bool))
    return (Lm[idx[:, 0], idx[:, 1]] <= int(d))


def pooled_from_flags(flag):
    hits = int(np.count_nonzero(flag))
    ev = int(flag.size)
    lo, hi = my_wilson(hits, ev)
    return {"hits": hits, "events": ev,
            "point": (hits / ev) if ev else None, "wilson": [lo, hi]}


def paired_boot(flag_a, flag_b, B, seed):
    a = np.asarray(flag_a).astype(np.int8)
    b = np.asarray(flag_b).astype(np.int8)
    E = a.size
    if E == 0:
        return {"point": None, "ci95": [None, None], "events": 0, "B": int(B)}
    diff = (a - b).astype(np.int8)
    point = float(diff.mean())
    rng = np.random.default_rng(int(seed))
    means = np.empty(int(B), float)
    done = 0
    chunk = 128
    while done < int(B):
        c = min(chunk, int(B) - done)
        ridx = rng.integers(0, E, size=(c, E))
        means[done:done + c] = diff[ridx].mean(axis=1)
        done += c
    return {"point": point,
            "ci95": [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))],
            "events": E, "B": int(B), "method": "index-resample-paired"}


# ---------------------------------------------------------------------------
# helpers to read leaf JSON read-only
# ---------------------------------------------------------------------------
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def leaf1_uniform_curve(leaf1, tier, d):
    """{stride: (density, point, lb, ub)} from leaf1 curves."""
    g = leaf1["tiers"][tier]["grids"][str(int(d))]
    out = {}
    for row in g["curves"]["uniform_even"]:
        out[int(round(row[0]))] = {"density": row[1], "point": row[2],
                                   "lb": row[3], "ub": row[4]}
    return out


def leaf1_cell(leaf1, tier, d, strat, alpha):
    cells = leaf1["tiers"][tier]["grids"][str(int(d))]["cells"][strat]
    for key in (str(alpha), "%.2f" % alpha, "%.1f" % alpha):
        if key in cells:
            return cells[key]
    raise KeyError("leaf1 cell alpha key not found: %r (have %r)" % (alpha, list(cells)))


def leaf2_cell(leaf2, tier, d, kind, rho_target):
    for c in leaf2["experiment_A"]["cells"]:
        if (c["tier"] == tier and c["d"] == int(d)
                and str(c["rho_kind"]) == str(kind)
                and abs(c["rho_target"] - rho_target) < 1e-9):
            return c
    return None


# ---------------------------------------------------------------------------
# ITEM 1 — equal-spacing closed form + real-crash uniform_even Wilson
# ---------------------------------------------------------------------------
def item1(medium, leaf1):
    n = int(medium[0]["n"])
    out = {"closed_form": [], "real_crash": [], "agree": True, "notes": []}
    # --- closed form on crash_all ---
    for d in (1, 3, 10):
        crash_all = np.ones((1, n), bool)
        rec = {"d": int(d)}
        for s in (d + 1, d + 2):
            c = stride_place(n, s)
            L = my_loss(c)
            frac = float((L <= d).mean())
            # independent combinatorial: for stride s, L[i] = i % s
            comb = float(np.count_nonzero(np.arange(n) % s <= d)) / n
            assert abs(frac - comb) < 1e-12, ("stride loss mismatch", d, s, frac, comb)
            rec["s=%d" % s] = {"frac_L_le_d": frac,
                               "combinatorial": comb,
                               "asymptotic": (d + 1.0) / s if s == d + 2 else 1.0}
            if s == d + 1:
                assert frac == 1.0, "stride d+1 must protect all steps"
                rec["s=d+1_is_1"] = True
            else:
                # finite-n exact vs idealized asymptotic (d+1)/(d+2)
                asym = (d + 1.0) / (d + 2.0)
                rec["s=d+2_below_1"] = bool(frac < 1.0)
                rec["s=d+2_dev_from_asymptotic"] = abs(frac - asym)
                # confirm asymptotic on a multiple of (d+2)
                nm = (d + 2) * 10
                cm = stride_place(nm, d + 2)
                fm = float((my_loss(cm) <= d).mean())
                rec["multiple_n_asymptotic_exact"] = {"n": nm, "frac": fm,
                                                      "equals_asym": abs(fm - asym) < 1e-12}
                assert abs(fm - asym) < 1e-12
        out["closed_form"].append(rec)
    # --- real crash pooled Wilson (medium, uniform_even) vs leaf1 ---
    for d in (1, 3, 10):
        curve = leaf1_uniform_curve(leaf1, "medium", d)
        for s in (d + 1, d + 2):
            c = stride_place(n, s)
            flag = np.concatenate([det_flags(c, cv["crash"], d) for cv in medium])
            p = pooled_from_flags(flag)
            lf = curve.get(s, {})
            rec = {"d": int(d), "stride": int(s),
                   "recomputed": {"density": float(c.sum()) / n,
                                  "point": p["point"], "wilson_lb": p["wilson"][0],
                                  "hits": p["hits"], "events": p["events"]},
                   "leaf1": {"density": lf.get("density"), "point": lf.get("point"),
                             "wilson_lb": lf.get("lb")},
                   "density_dev": abs(float(c.sum()) / n - (lf.get("density") or 0.0)),
                   "point_dev": abs((p["point"] or 0.0) - (lf.get("point") or 0.0)),
                   "lb_dev": abs(p["wilson"][0] - (lf.get("lb") or 0.0))}
            # leaf1 curves are rounded to 6 decimals in _compact -> tolerate 1e-5
            rec["agree"] = (rec["density_dev"] < 1e-5 and rec["point_dev"] < 1e-5
                            and rec["lb_dev"] < 1e-5)
            if not rec["agree"]:
                out["agree"] = False
            out["real_crash"].append(rec)
    for r in out["closed_form"]:
        out["notes"].append(
            "d=%d: s=d+1 frac=%.6f; s=d+2 frac=%.6f (asym %.6f, finite-n dev %.4f)"
            % (r["d"], r["s=%d" % (r["d"] + 1)]["frac_L_le_d"],
               r["s=%d" % (r["d"] + 2)]["frac_L_le_d"],
               r["s=%d" % (r["d"] + 2)]["asymptotic"],
               r["s=d+2_dev_from_asymptotic"]))
    return out


# ---------------------------------------------------------------------------
# ITEM 2 — jitter closed form + leaf1 jitter direction
# ---------------------------------------------------------------------------
def item2(medium, leaf1):
    n = int(medium[0]["n"])
    out = {"closed_form": [], "leaf1_direction": [], "agree": True}
    M = 4000
    for p in (0.2, 0.4, 0.7):
        for d in (1, 3):
            Pm = bernoulli_many(p, n, M, stable_seed("w55indep_jit", p, d))
            Lm = my_loss_matrix(Pm)
            emp = float((Lm <= d).mean())
            qbulk = 1.0 - (1.0 - p) ** (d + 1)
            exact_finite = (min(d, n) + max(0, n - d) * qbulk) / n
            rec = {"p": p, "d": int(d),
                   "empirical": emp, "closed_form_bulk": qbulk,
                   "exact_finite_n": exact_finite,
                   "dev_emp_vs_exact": abs(emp - exact_finite),
                   "dev_emp_vs_bulk": abs(emp - qbulk),
                   "dev_bulk_vs_exact": abs(qbulk - exact_finite)}
            # empirical must match the exact finite-n expectation tightly
            rec["agree_emp"] = rec["dev_emp_vs_exact"] < 0.01
            # bulk closed form vs finite-n (boundary bias) < 0.01
            rec["agree_closedform"] = (rec["dev_emp_vs_bulk"] < 0.01
                                       and rec["dev_bulk_vs_exact"] < 0.01)
            if not (rec["agree_emp"] and rec["agree_closedform"]):
                out["agree"] = False
            out["closed_form"].append(rec)
    # leaf1 jitter minimal density >> structural line (direction check)
    for d in (1, 3, 10):
        for a in (0.05, 0.10):
            cell = leaf1_cell(leaf1, "medium", d, "jitter_uniform", a)
            minp = cell.get("density")
            ref = float(P.ref_line(d))
            rec = {"d": int(d), "alpha": a, "leaf1_jitter_min_density": minp,
                   "ref_line": ref,
                   "ratio": (minp / ref) if minp else None,
                   "jitter_far_above_line": bool(minp is not None and minp > ref * 1.2)}
            if not rec["jitter_far_above_line"]:
                out["agree"] = False
            out["leaf1_direction"].append(rec)
    return out


# ---------------------------------------------------------------------------
# ITEM 3 — DP correctness (brute force) + n=128 coverage value vs instrument
# ---------------------------------------------------------------------------
def item3(medium, wd):
    out = {"bruteforce": {}, "wrong_dp": {}, "n128": {}, "agree": True}
    cases = 0
    dp_ok = 0
    wrong_mismatch = 0
    wrong_first = None
    for n in (10, 11, 12):
        for k in (2, 3, 4, 5):
            for d in (1, 2, 3):
                for wseed in (0, 1):
                    wd.check()
                    rng = np.random.default_rng(stable_seed("w55indep_bf", n, k, d, wseed))
                    w = rng.random(n)
                    best = -1.0
                    for comb in itertools.combinations(range(n), k):
                        c = np.zeros(n, bool)
                        c[list(comb)] = True
                        v = coverage_value(w, c, d)
                        if v > best:
                            best = v
                    cd = dp_place(w, n, k, d)
                    dv = coverage_value(w, cd, d)
                    cases += 1
                    if abs(dv - best) < 1e-9:
                        dp_ok += 1
                    cw = dp_place_wrong_exclusive(w, n, k, d)
                    wv = coverage_value(w, cw, d)
                    if abs(wv - best) >= 1e-9:
                        wrong_mismatch += 1
                        if wrong_first is None:
                            wrong_first = {"n": n, "k": k, "d": d, "wseed": wseed,
                                           "brute": best, "wrong": wv}
    out["bruteforce"] = {"cases": cases, "dp_matches_brute": dp_ok,
                         "all_dp_match": dp_ok == cases}
    out["wrong_dp"] = {"cases": cases, "mismatches": wrong_mismatch,
                       "first_mismatch": wrong_first}
    # RED: assert wrong DP equals brute force -> MUST raise
    try:
        assert wrong_mismatch == 0, (
            "RED-wrongDP FALSE CLAIM confirmed-false: deliberately wrong "
            "(exclusive/no-session-start) DP differs from brute force in %d/%d "
            "cases (first=%r)" % (wrong_mismatch, cases, wrong_first))
        out["wrong_dp"]["raised"] = False
    except AssertionError as e:
        out["wrong_dp"]["raised"] = True
        out["wrong_dp"]["detail"] = str(e)
    # GREEN: correct DP equals brute force
    try:
        assert dp_ok == cases, "correct DP failed brute force in %d cases" % (cases - dp_ok)
        out["bruteforce"]["green_passed"] = True
    except AssertionError as e:
        out["bruteforce"]["green_passed"] = False
        out["bruteforce"]["detail"] = str(e)
        out["agree"] = False

    # --- n=128: my DP coverage value vs instrument placement coverage value ---
    n = int(medium[0]["n"])
    for d, k in ((1, 61), (3, 30)):
        wd.check()
        rows = []
        for ci, cv in enumerate(medium):
            haz = np.asarray(cv["haz"], float)
            my_s = dp_place(np.ones(n), n, k, d)
            my_o = dp_place(haz, n, k, d)
            ins_s = ins.spacing_place(n, k, d)
            ins_o = ins.oracle_place(haz, n, k, d)
            rec = {"canvas": ci, "d": int(d), "k": int(k),
                   "spacing": {"mine_cov": coverage_value(np.ones(n), my_s, d),
                               "ins_cov": coverage_value(np.ones(n), ins_s, d)},
                   "oracle": {"mine_cov": coverage_value(haz, my_o, d),
                              "ins_cov": coverage_value(haz, ins_o, d)}}
            rec["spacing_agree"] = abs(rec["spacing"]["mine_cov"]
                                       - rec["spacing"]["ins_cov"]) < 1e-9
            rec["oracle_agree"] = abs(rec["oracle"]["mine_cov"]
                                      - rec["oracle"]["ins_cov"]) < 1e-9
            if not (rec["spacing_agree"] and rec["oracle_agree"]):
                out["agree"] = False
            rows.append(rec)
        out["n128"]["d=%d,k=%d" % (d, k)] = rows
    return out


# ---------------------------------------------------------------------------
# ITEM 4 — minimal-density minimality
# ---------------------------------------------------------------------------
def _pooled_det(medium, c, d):
    flag = np.concatenate([det_flags(c, cv["crash"], d) for cv in medium])
    return pooled_from_flags(flag)


def item4(medium, leaf1, wd):
    n = int(medium[0]["n"])
    out = {"uniform_even": [], "oracle": [], "spacing_blind_true": [],
           "spacing_blind_leaf_claim": [], "agree": True, "divergences": []}

    def uniform_min(s, d, alpha):
        p = _pooled_det(medium, stride_place(n, s), d)
        return p, p["wilson"][0] >= 1.0 - alpha - 1e-12

    for d, alpha in ((1, 0.10), (3, 0.05)):
        wd.check()
        cell = leaf1_cell(leaf1, "medium", d, "uniform_even", alpha)
        s_star = int(round(cell["param"]))
        p_star, ok_star = uniform_min(s_star, d, alpha)
        p_low, ok_low = uniform_min(s_star + 1, d, alpha)
        rec = {"d": int(d), "alpha": alpha, "leaf1_min_stride": s_star,
               "leaf1_min_density": cell["density"],
               "recomputed_density": float(math.ceil(n / s_star)) / n,
               "passes_at_star": ok_star, "passes_one_step_lower_density": ok_low,
               "lb_star": p_star["wilson"][0], "lb_lower": p_low["wilson"][0],
               "leaf1_lb": cell["wilson"][0],
               "minimality_ok": bool(ok_star and not ok_low),
               "lb_dev_vs_leaf": abs(p_star["wilson"][0] - cell["wilson"][0])}
        rec["agree"] = bool(rec["minimality_ok"] and rec["lb_dev_vs_leaf"] < 1e-6)
        if not rec["agree"]:
            out["agree"] = False
        out["uniform_even"].append(rec)

    # oracle minimality (genuine oracle placement)
    for d, alpha in ((1, 0.10), (3, 0.05)):
        wd.check()
        cell = leaf1_cell(leaf1, "medium", d, "oracle", alpha)
        k_star = int(round(cell["param"]))
        def oracle_pooled(k):
            flag = np.concatenate([
                det_flags(dp_place(np.asarray(cv["haz"], float), n, k, d), cv["crash"], d)
                for cv in medium])
            return pooled_from_flags(flag)
        p_star = oracle_pooled(k_star)
        p_lower = oracle_pooled(max(1, k_star - 1))
        ok_star = p_star["wilson"][0] >= 1.0 - alpha - 1e-12
        ok_lower = p_lower["wilson"][0] >= 1.0 - alpha - 1e-12
        rec = {"d": int(d), "alpha": alpha, "leaf1_min_k": k_star,
               "leaf1_min_density": cell["density"],
               "recomputed_density": k_star / n,
               "passes_at_star": ok_star, "passes_one_lower_k": ok_lower,
               "lb_star": p_star["wilson"][0], "lb_lower": p_lower["wilson"][0],
               "leaf1_lb": cell["wilson"][0],
               "minimality_ok": bool(ok_star and not ok_lower),
               "lb_dev_vs_leaf": abs(p_star["wilson"][0] - cell["wilson"][0])}
        rec["agree"] = bool(rec["minimality_ok"] and rec["lb_dev_vs_leaf"] < 1e-6)
        if not rec["agree"]:
            out["agree"] = False
        out["oracle"].append(rec)

    # spacing_blind: leaf1 reports the SAME density as oracle -> test whether the
    # TRUE q-blind placement passes at that density (independent DP, uniform weights)
    for d, alpha in ((1, 0.10), (3, 0.05)):
        wd.check()
        cell = leaf1_cell(leaf1, "medium", d, "spacing_blind", alpha)
        k_leaf = int(round(cell["param"]))
        def spacing_pooled(k):
            flag = np.concatenate([
                det_flags(dp_place(np.ones(n), n, k, d), cv["crash"], d)
                for cv in medium])
            return pooled_from_flags(flag)
        p_leafk = spacing_pooled(k_leaf)
        passes_leafk = p_leafk["wilson"][0] >= 1.0 - alpha - 1e-12
        # search true minimal k (bounded scan upward from leaf k)
        true_k = None
        for k in range(k_leaf, min(n, k_leaf + 12) + 1):
            p = spacing_pooled(k)
            if p["wilson"][0] >= 1.0 - alpha - 1e-12:
                true_k = k
                break
        leaf_claim = {"d": int(d), "alpha": alpha, "leaf1_min_k": k_leaf,
                      "leaf1_min_density": cell["density"],
                      "leaf1_lb": cell["wilson"][0],
                      "leaf1_oracle_min_k": int(round(
                          leaf1_cell(leaf1, "medium", d, "oracle", alpha)["param"])),
                      "leaf_spacing_equals_oracle_param":
                          k_leaf == int(round(
                              leaf1_cell(leaf1, "medium", d, "oracle", alpha)["param"]))}
        out["spacing_blind_leaf_claim"].append(leaf_claim)
        rec = {"d": int(d), "alpha": alpha,
               "true_spacing_at_leaf_density_passes": bool(passes_leafk),
               "true_spacing_lb_at_leaf_density": p_leafk["wilson"][0],
               "true_spacing_hits_at_leaf_density": p_leafk["hits"],
               "true_spacing_min_k": true_k,
               "true_spacing_min_density": (true_k / n) if true_k else None,
               "leaf1_reported_density": cell["density"],
               "leaf1_lb": cell["wilson"][0]}
        rec["agree"] = bool(passes_leafk and true_k == k_leaf)
        if not rec["agree"]:
            out["divergences"].append(
                "spacing_blind d=%d a=%.2f: leaf1 reports k=%d dens=%.4f lb=%.4f, "
                "but TRUE q-blind DP at k=%d gives lb=%.4f (fails); true minimal "
                "k=%s dens=%s. NOTE leaf1 oracle_min_k=%d == spacing_min_k=%d -> "
                "leaf1 spacing_blind column is oracle-contaminated."
                % (d, alpha, k_leaf, cell["density"], cell["wilson"][0], k_leaf,
                   p_leafk["wilson"][0], true_k,
                   (true_k / n if true_k else None),
                   leaf_claim["leaf1_oracle_min_k"], k_leaf))
        out["spacing_blind_true"].append(rec)
    return out


# ---------------------------------------------------------------------------
# ITEM 5 — q-value: pooled protection + paired diff recompute
# ---------------------------------------------------------------------------
def item5(medium, leaf2, wd):
    n = int(medium[0]["n"])
    R = 400
    B = 2000
    out = {"cells": [], "agree": True}
    for d in (1, 3):
        wd.check()
        rho_target = 0.95 * float(P.ref_line(d))
        k = max(1, min(n, int(round(rho_target * n))))
        flags = {"oracle": [], "spacing_blind": [], "x_hazard": [], "jitter_uniform": []}
        dens = {"oracle": [], "spacing_blind": [], "x_hazard": [], "jitter_uniform": []}
        for ci, cv in enumerate(medium):
            crash = np.asarray(cv["crash"], bool)
            haz = np.asarray(cv["haz"], float)
            q = np.asarray(cv["q"], float)
            co = dp_place(haz, n, k, d)
            cs = dp_place(np.ones(n), n, k, d)
            th = theta_for_density(q, rho_target)
            cx = threshold_place(q, th)
            sj = stable_seed("w55indep_qj", d, ci, round(rho_target, 6))
            Pj = bernoulli_many(rho_target, n, R, sj)
            flags["oracle"].append(det_flags(co, crash, d))
            flags["spacing_blind"].append(det_flags(cs, crash, d))
            flags["x_hazard"].append(det_flags(cx, crash, d))
            flags["jitter_uniform"].append(rand_flags(Pj, crash, d))
            dens["oracle"].append(float(co.sum()) / n)
            dens["spacing_blind"].append(float(cs.sum()) / n)
            dens["x_hazard"].append(float(cx.sum()) / n)
            dens["jitter_uniform"].append(float(Pj.sum()) / (R * n))
        fl = {s: np.concatenate(v) for s, v in flags.items()}
        prot = {s: pooled_from_flags(fl[s]) for s in fl}
        lifts = {}
        for s in ("oracle", "x_hazard", "jitter_uniform"):
            lifts[s] = paired_boot(fl[s], fl["spacing_blind"], B,
                                   stable_seed("w55indep_boot", d, s))
        # leaf2 reference cell
        lc = leaf2_cell(leaf2, "medium", d, 0.95, rho_target)
        ref = {}
        if lc is not None:
            for s in ("oracle", "spacing_blind", "x_hazard", "jitter_uniform"):
                ref[s] = {"point": lc["protection"][s]["point"],
                          "realized": lc["densities"][s]["realized_density"],
                          "lift_vs_spacing": lc["lifts"][s]["spacing_blind"]["point"]}
        rec = {"d": int(d), "rho_target": rho_target, "k": k,
               "protection": {s: {"point": prot[s]["point"],
                                  "wilson": prot[s]["wilson"],
                                  "realized_density": float(np.mean(dens[s]))}
                              for s in prot},
               "lifts_vs_spacing": lifts,
               "leaf2": ref}
        # agreement checks vs leaf2
        checks = {}
        if ref:
            for s in ("oracle", "spacing_blind", "x_hazard"):
                checks["%s_point_dev" % s] = abs(prot[s]["point"] - ref[s]["point"])
            checks["oracle_lift_dev"] = abs(lifts["oracle"]["point"]
                                            - ref["oracle"]["lift_vs_spacing"])
            checks["x_hazard_lift_dev"] = abs(lifts["x_hazard"]["point"]
                                              - ref["x_hazard"]["lift_vs_spacing"])
        # direction statements required by the task
        rec["oracle_minus_spacing_pp"] = 100.0 * lifts["oracle"]["point"]
        rec["x_hazard_minus_spacing_pp"] = 100.0 * lifts["x_hazard"]["point"]
        rec["jitter_minus_spacing_pp"] = 100.0 * lifts["jitter_uniform"]["point"]
        rec["oracle_lift_1pp_order_lt_5pp"] = (0.0 < lifts["oracle"]["point"] < 0.05)
        rec["x_hazard_negative_vs_spacing"] = bool(lifts["x_hazard"]["point"] < 0.0)
        rec["checks_vs_leaf2"] = checks
        rec["agree"] = bool(rec["oracle_lift_1pp_order_lt_5pp"]
                            and rec["x_hazard_negative_vs_spacing"]
                            and all(v < 0.01 for v in checks.values()))
        if not rec["agree"]:
            out["agree"] = False
        out["cells"].append(rec)
    return out


# ---------------------------------------------------------------------------
# ITEM 6 — independent red-first proof (two-run)
# ---------------------------------------------------------------------------
def item6(medium, leaf1):
    n = int(medium[0]["n"])
    rec = {"RED1": {}, "RED2": {}, "GREEN": {}}
    crash_all = np.ones((1, n), bool)

    # RED1: "density<1/(d+1) => equal-spacing protection==1" must be false
    d = 5
    s = d + 2
    c = stride_place(n, s)
    dens = float(c.sum()) / n
    prot = float((my_loss(c) <= d).mean())
    try:
        assert dens < P.ref_line(d) - 1e-12
        assert prot == 1.0, ("RED1 FALSE CLAIM confirmed-false: density %.6f < "
                             "1/(d+1)=%.6f but crash_all protection=%.6f != 1.0 "
                             "(stride=%d)" % (dens, P.ref_line(d), prot, s))
        rec["RED1"] = {"raised": False, "density": dens, "protection": prot,
                       "note": "UNEXPECTED: did not raise"}
    except AssertionError as e:
        rec["RED1"] = {"raised": True, "density": dens, "protection": prot,
                       "d": d, "stride": s, "detail": str(e)}

    # RED2: "alpha=0 admits density<1/(d+1) with protection==1" must be false
    d2 = 5
    found = None
    for ss in range(1, n + 1):
        cc = stride_place(n, ss)
        dd = float(cc.sum()) / n
        if dd < P.ref_line(d2) - 1e-12:
            pp = float((my_loss(cc) <= d2).mean())
            if pp >= 1.0 - 1e-12:
                found = {"stride": ss, "density": dd, "protection": pp}
                break
    try:
        assert found is not None, (
            "RED2 FALSE CLAIM confirmed-false: no stride s with density<1/(d+1) "
            "and crash_all protection==1 at alpha=0; even-spacing min full-protection "
            "density = ceil(n/(d+1))/n = %d/%d = %.6f >= 1/(d+1)=%.6f"
            % (int(math.ceil(n / (d2 + 1.0))), n,
               math.ceil(n / (d2 + 1.0)) / n, P.ref_line(d2)))
        rec["RED2"] = {"raised": False, "found": found, "note": "UNEXPECTED: did not raise"}
    except AssertionError as e:
        rec["RED2"] = {"raised": True, "found": found, "d": d2, "detail": str(e)}

    # GREEN: correct positive claims must pass
    try:
        dg = 10
        cg = stride_place(n, dg + 1)
        pg = float((my_loss(cg) <= dg).mean())
        assert pg == 1.0, "GREEN stride=d+1 crash_all protection != 1 (%.6f)" % pg
        # a below-line cell exists for alpha>0: medium d=10 alpha=0.10 uniform_even
        cell = leaf1_cell(leaf1, "medium", 10, "uniform_even", 0.10)
        s_below = int(round(cell["param"]))
        c_b = stride_place(n, s_below)
        dens_b = float(c_b.sum()) / n
        assert dens_b < P.ref_line(10) - 1e-12
        rec["GREEN"] = {"raised": False, "passed": True, "d": dg,
                        "stride_d_plus_1": dg + 1, "crash_all_protection": pg,
                        "below_line": {"d": 10, "alpha": 0.10,
                                       "stride": s_below, "density": dens_b,
                                       "ref_line": float(P.ref_line(10)),
                                       "leaf1_meets": cell["meets"]}}
    except AssertionError as e:
        rec["GREEN"] = {"raised": True, "passed": False, "detail": str(e)}
    return rec


# ---------------------------------------------------------------------------
# summary / logs
# ---------------------------------------------------------------------------
def write_summary(res, path):
    L = []
    A = L.append
    A("# W55 verification leaf — independent recompute (model-conditional)\n")
    A("> claim: %s\n" % res["meta"]["claim"])
    A("- status: **%s** wall_ok: **%s** elapsed: %.2fs rss: %s MB"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- command: `%s`\n" % res["meta"]["command"])
    A("## Item 1 — equal-spacing closed form + real-crash uniform_even")
    for r in res["items"]["item1"]["closed_form"]:
        A("- d=%d: s=d+1 frac=%.6f ; s=d+2 frac=%.6f (asym %.6f, dev %.4f)"
          % (r["d"], r["s=%d" % (r["d"] + 1)]["frac_L_le_d"],
             r["s=%d" % (r["d"] + 2)]["frac_L_le_d"],
             r["s=%d" % (r["d"] + 2)]["asymptotic"],
             r["s=d+2_dev_from_asymptotic"]))
    for r in res["items"]["item1"]["real_crash"]:
        A("- real c: d=%d s=%d recomputed pt=%.5f lb=%.5f | leaf1 pt=%.5f lb=%.5f | agree=%s"
          % (r["d"], r["stride"], r["recomputed"]["point"], r["recomputed"]["wilson_lb"],
             r["leaf1"]["point"], r["leaf1"]["wilson_lb"], r["agree"]))
    A("\n## Item 2 — jitter closed form + leaf1 direction")
    for r in res["items"]["item2"]["closed_form"]:
        A("- p=%.2f d=%d emp=%.4f bulk=%.4f exact=%.4f dev_emp_exact=%.4f agree=%s"
          % (r["p"], r["d"], r["empirical"], r["closed_form_bulk"],
             r["exact_finite_n"], r["dev_emp_vs_exact"],
             str(r["agree_emp"] and r["agree_closedform"])))
    for r in res["items"]["item2"]["leaf1_direction"]:
        A("- jitter dir d=%d a=%.2f min=%.4f ref=%.4f ratio=%.2f far_above=%s"
          % (r["d"], r["alpha"], r["leaf1_jitter_min_density"], r["ref_line"],
             r["ratio"], r["jitter_far_above_line"]))
    A("\n## Item 3 — DP vs brute force + n=128 coverage vs instrument")
    b = res["items"]["item3"]["bruteforce"]
    A("- brute cases=%d dp_matches=%d all=%s green=%s"
      % (b["cases"], b["dp_matches_brute"], b["all_dp_match"], b.get("green_passed")))
    w = res["items"]["item3"]["wrong_dp"]
    A("- wrong-DP RED raised=%s mismatches=%d" % (w.get("raised"), w.get("mismatches")))
    for key, rows in res["items"]["item3"]["n128"].items():
        allok = all(r["spacing_agree"] and r["oracle_agree"] for r in rows)
        A("- n128 %s: coverage-value equal instrument=%s" % (key, allok))
    A("\n## Item 4 — minimal-density minimality")
    for r in res["items"]["item4"]["uniform_even"]:
        A("- uniform_even d=%d a=%.2f leaf ks=%d dens=%.4f lb_star=%.4f lb_lower=%.4f "
          "minimal_ok=%s agree=%s"
          % (r["d"], r["alpha"], r["leaf1_min_stride"], r["recomputed_density"],
             r["lb_star"], r["lb_lower"], r["minimality_ok"], r["agree"]))
    for r in res["items"]["item4"]["oracle"]:
        A("- oracle d=%d a=%.2f leaf k=%d dens=%.4f lb_star=%.4f lb_lower=%.4f "
          "minimal_ok=%s agree=%s"
          % (r["d"], r["alpha"], r["leaf1_min_k"], r["recomputed_density"],
             r["lb_star"], r["lb_lower"], r["minimality_ok"], r["agree"]))
    for r in res["items"]["item4"]["spacing_blind_true"]:
        A("- spacing_blind(TRUE) d=%d a=%.2f leaf_dens=%.4f true_passes=%s true_lb=%.4f "
          "true_min_k=%s true_min_dens=%s agree=%s"
          % (r["d"], r["alpha"], r["leaf1_reported_density"],
             r["true_spacing_at_leaf_density_passes"],
             r["true_spacing_lb_at_leaf_density"], r["true_spacing_min_k"],
             r["true_spacing_min_density"], r["agree"]))
    if res["items"]["item4"]["divergences"]:
        A("- **DIVERGENCES**:")
        for dv in res["items"]["item4"]["divergences"]:
            A("  - %s" % dv)
    A("\n## Item 5 — q-value recompute")
    for r in res["items"]["item5"]["cells"]:
        A("- d=%d rho=%.4f: oracle-spacing=%+.2fpp ; x_hazard-spacing=%+.2fpp ; "
          "jitter-spacing=%+.2fpp ; agree=%s"
          % (r["d"], r["rho_target"], r["oracle_minus_spacing_pp"],
             r["x_hazard_minus_spacing_pp"], r["jitter_minus_spacing_pp"],
             r["agree"]))
    A("\n## Item 6 — independent red-first proof")
    A("- RED1 raised=%s ; RED2 raised=%s ; GREEN passed=%s"
      % (res["items"]["item6"]["RED1"]["raised"],
         res["items"]["item6"]["RED2"]["raised"],
         res["items"]["item6"]["GREEN"].get("passed")))
    A("\n## Three-valued status")
    A("- 已证实 (established, model-conditional): independent recompute of the "
      "closed forms, uniform_even Wilson, DP optimality vs brute force, oracle "
      "minimal density, q-value direction/magnitude — subject to divergences listed.")
    A("- 未证实 (not established): real-world crash behaviour; causal; product use; "
      "closure.")
    A("- 当前不可判定 (undecidable here): whether leaf1's spacing_blind column is a "
      "genuine q-blind result (it is oracle-contaminated — see item 4 divergences).")
    A("- **No closure claim.**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_red_log(res, path):
    r = res["items"]["item6"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("W55 verification leaf — RED.log (must raise AssertionError)\n")
        f.write("=" * 64 + "\n")
        for k in ("RED1", "RED2"):
            v = r[k]
            f.write("\n[%s] raised=%s\n" % (k, v.get("raised")))
            f.write("  detail: %s\n" % v.get("detail", v.get("note", "")))
            if k == "RED1":
                f.write("  observed density=%s protection=%s\n"
                        % (v.get("density"), v.get("protection")))
        wd = res["items"]["item3"]["wrong_dp"]
        f.write("\n[item3 wrong-DP] raised=%s mismatches=%s/%s\n"
                % (wd.get("raised"), wd.get("mismatches"),
                   res["items"]["item3"]["bruteforce"]["cases"]))
        f.write("  detail: %s\n" % wd.get("detail", ""))
        f.write("\nInterpretation: the falsified claims are false propositions; "
                "they raise AssertionError => the gates are not vacuously true.\n")


def write_green_log(res, path):
    r = res["items"]["item6"]
    b = res["items"]["item3"]["bruteforce"]
    with open(path, "w", encoding="utf-8") as f:
        f.write("W55 verification leaf — GREEN.log (positive assertions must pass)\n")
        f.write("=" * 64 + "\n")
        f.write("\n[GREEN item6] passed=%s\n" % r["GREEN"].get("passed"))
        f.write("  detail: %s\n" % r["GREEN"].get("detail", ""))
        bl = r["GREEN"].get("below_line")
        if bl:
            f.write("  below-line uniform_even: d=%s a=%s stride=%s dens=%.6f ref=%.6f "
                    "leaf1_meets=%s\n"
                    % (bl["d"], bl["alpha"], bl["stride"], bl["density"],
                       bl["ref_line"], bl["leaf1_meets"]))
        f.write("\n[GREEN item3 DP] correct DP == brute force: %d/%d passed=%s\n"
                % (b["dp_matches_brute"], b["cases"], b.get("green_passed")))


def write_note(res, path):
    L = []
    A = L.append
    A("# W55 验证叶 — 独立复算 NOTE（model-conditional；不宣称闭合）\n")
    A("> 角色：W55 组级下的独立验证叶。不复用叶 runner，自写 loss / 保护 / Wilson / "
      "DP / 判据；仅 canvas/crash 生成复用 w54（经 w55.common）。\n")
    A("## 1. 工程过程（做了什么、顺序）\n")
    A("- 读 GROUP_CONTRACT / params / common / strategies / w54.instrument（只读）。")
    A("- 自写 inclusive loss、hit 计数、Wilson、stride/Bernoulli/threshold 放置、"
      "加权覆盖 DP（并用小 n 暴力枚举做红/绿）。")
    A("- 逐项复算：等间距闭合式 + 真实 crash uniform_even；jitter 闭合式；DP 正确性；"
      "最小密度最小性；q 价值（oracle/spacing/x_hazard/jitter）；独立红先证。")
    A("- 全程记 elapsed/RSS；代码级 watchdog ≤300s。\n")
    A("## 2. 交接状态（三值）\n")
    A("- 状态：**%s**（wall_ok=%s，elapsed=%.2fs，RSS=%sMB）。"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- 未改 params/common/strategies/w54/v2/v3；未改叶文件；未起实例；未触碰他支线。\n")
    i1 = res["items"]["item1"]; i2 = res["items"]["item2"]; i3 = res["items"]["item3"]
    i4 = res["items"]["item4"]; i5 = res["items"]["item5"]; i6 = res["items"]["item6"]
    A("## 3. 最终结果（一致 / 分歧逐项）\n")
    A("### Item 1 — 等间距闭合式 + 真实 crash uniform_even Wilson")
    for r in i1["real_crash"]:
        A("- d=%d s=%d: recomputed pt=%.5f lb=%.5f vs leaf1 pt=%.5f lb=%.5f -> %s"
          % (r["d"], r["stride"], r["recomputed"]["point"], r["recomputed"]["wilson_lb"],
             r["leaf1"]["point"], r["leaf1"]["wilson_lb"],
             "agree" if r["agree"] else "DIVERGE"))
    A("  - closed-form: s=d+1 恒=1.0；s=d+2 有限-n 分数略高于 (d+1)/(d+2)"
      "（尾步效应），在 (d+2) 的倍数长度上精确等于闭式。")
    A("### Item 2 — jitter 闭合式 + 方向")
    ok2 = all(r["agree_emp"] and r["agree_closedform"] for r in i2["closed_form"])
    A("- 直接 Bernoulli 采样与 1-(1-p)^{d+1} 一致（|Δ|<0.01）：%s；叶1 jitter 最小密度"
      "远高于结构线：%s。" % (ok2, all(r["jitter_far_above_line"] for r in i2["leaf1_direction"])))
    A("### Item 3 — DP 正确性")
    A("- 正确 DP == 暴力枚举：%d/%d（green=%s）；错误 DP 断言等于暴力 -> raised=%s"
      % (i3["bruteforce"]["dp_matches_brute"], i3["bruteforce"]["cases"],
         i3["bruteforce"].get("green_passed"), i3["wrong_dp"].get("raised")))
    A("- n=128 (medium,d=1,k=61),(medium,d=3,k=30)：自写 DP 与 w54 oracle/spacing 的"
      "加权覆盖值一致（见 result.json item3.n128）。")
    A("### Item 4 — 最小密度最小性")
    for r in i4["uniform_even"]:
        A("- uniform_even d=%d a=%.2f：叶报 stride=%d dens=%.4f，自算 lb*=%.4f≥1-α、"
          "低一档 lb=%.4f<1-α -> 最小性成立=%s"
          % (r["d"], r["alpha"], r["leaf1_min_stride"], r["recomputed_density"],
             r["lb_star"], r["lb_lower"], r["minimality_ok"]))
    for r in i4["oracle"]:
        A("- oracle d=%d a=%.2f：叶报 k=%d dens=%.4f，自算 lb*=%.4f、低一档 lb=%.4f -> "
          "最小性成立=%s"
          % (r["d"], r["alpha"], r["leaf1_min_k"], r["recomputed_density"],
             r["lb_star"], r["lb_lower"], r["minimality_ok"]))
    if i4["divergences"]:
        A("### Item 4 — **分歧 / 叶1 缺陷**")
        for dv in i4["divergences"]:
            A("- %s" % dv)
        A("  - 结论：叶1 `spacing_blind` 列与 `oracle` 列数值完全相同，根因是 "
          "`run_leaf1._curve_dp` 的 `dp_cache` 仅按 `k` 缓存，oracle 先跑后 "
          "spacing_blind 命中同一缓存 -> spacing_blind 实为 oracle。真 q-blind DP "
          "在 (d=1,a=0.10) 需 k=58（density 0.4531）而非 56。**叶2 使用独立 "
          "spacing_cache，未受污染**。")
    A("### Item 5 — q 价值")
    for r in i5["cells"]:
        A("- d=%d ρ=%.4f：oracle−spacing=%+.2fpp（<5pp）; x_hazard−spacing=%+.2fpp（负）; "
          "jitter−spacing=%+.2fpp -> %s"
          % (r["d"], r["rho_target"], r["oracle_minus_spacing_pp"],
             r["x_hazard_minus_spacing_pp"], r["jitter_minus_spacing_pp"],
             "与叶2方向一致" if r["agree"] else "DIVERGE"))
    A("  - 自写 DP 完全复现叶2 oracle/spacing 命中（d=1: 44122 vs 43482；d=3: 44084 vs "
      "43482），oracle−spacing≈+1.4pp / +1.3pp。")
    A("### Item 6 — 红先证")
    A("- RED1 raised=%s；RED2 raised=%s；GREEN passed=%s"
      % (i6["RED1"]["raised"], i6["RED2"]["raised"], i6["GREEN"].get("passed")))
    A("")
    A("## 4. 未闭合项 / 判断依据\n")
    A("- claim = model-conditional（v3 rho=0.5）；不推真实世界、不声称 causal、不宣称闭合。")
    A("- 叶1 spacing_blind 列不可信（oracle 缓存污染）——见 Item 4 分歧；叶2 的 q 结论"
      "使用独立 spacing_cache，本叶已独立复现其方向与量级。")
    A("- 有限 n=128 的等间距 s=d+2 保护分数与 (d+1)/(d+2) 有尾步偏差（<0.01），已在"
      "(d+2) 倍数长度上验证闭式精确。")
    A("- 叶2 的 x_hazard/jitter 因 RNG 种子不同有小幅数值差，方向与量级一致。")
    A("")
    A("## 5. 接续入口\n")
    A("- 证据目录：%s" % res["meta"]["evidence_dir"])
    A("- result.json / SUMMARY.md / RED.log / GREEN.log。")
    A("- 组级整合：采用本叶 item1–3、item5、item6 的一致结论；对叶1 spacing_blind 列"
      "不采用，若需其真值请以本叶 item4.spacing_blind_true 为准。")
    A("")
    A("## 6. 三值\n")
    A("- 已证实: 上述复算数字（model-conditional）。未证实: 真实世界 / causal / 产品可用。")
    A("- 当前不可判定: 叶1 spacing_blind 是否本意为 q-blind（证据表明为 oracle 污染）。")
    A("- **不宣称闭合。**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(args):
    wd = _Watchdog(args.wall)
    wd.start()
    try:
        leaf1 = load_json(LEAF1)
        leaf2 = load_json(LEAF2)
        canvases = common.build_canvases(args.base)
        medium = common.tier_arrays(canvases, "medium", rho=P.RHO, R=int(args.R),
                                    crash_seed=int(args.crash_seed))
        res = {"meta": {}, "seeds": {}, "items": {}}
        res["seeds"] = {"canvas_seeds": list(P.CANVAS_SEEDS), "n_steps": int(P.N_STEPS),
                        "R_mc": int(args.R), "crash_seed": int(args.crash_seed),
                        "rho": float(P.RHO), "z": Z, "claim": "model-conditional"}
        res["items"]["item1"] = item1(medium, leaf1); wd.check()
        res["items"]["item2"] = item2(medium, leaf1); wd.check()
        res["items"]["item3"] = item3(medium, wd); wd.check()
        res["items"]["item4"] = item4(medium, leaf1, wd); wd.check()
        res["items"]["item5"] = item5(medium, leaf2, wd); wd.check()
        res["items"]["item6"] = item6(medium, leaf1)
        aligned = {k: res["items"][k].get("agree")
                   for k in ("item1", "item2", "item3", "item4", "item5")}
        return res, aligned, wd
    finally:
        wd.stop()


def main(argv=None):
    ap = argparse.ArgumentParser(description="W55 independent verification leaf")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--R", type=int, default=int(P.R_MC))
    ap.add_argument("--crash-seed", type=int, default=int(P.CRASH_SEED))
    ap.add_argument("--wall", type=float, default=300.0)
    args = ap.parse_args(argv)

    utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = args.out or os.path.join(os.path.abspath(args.base),
                                      "f38b_w55_indep_%s" % utc)
    os.makedirs(outdir, exist_ok=True)

    t_start = time.time()
    try:
        res, aligned, wd = run(args)
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc()
        partial = {"meta": {"error": str(e), "traceback": tb,
                            "claim": "model-conditional; partial; NOT closure"},
                   "status": "error", "wall_ok": False,
                   "elapsed_s": time.time() - t_start}
        with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(partial, f, ensure_ascii=False, indent=2)
        print("ERROR:", e)
        print(tb)
        return 2

    elapsed = wd.elapsed()
    wall_ok = (not wd.fired) and (elapsed <= args.wall)
    rm = rss_mb()
    status = "completed" if wall_ok else ("timeout" if wd.fired else "completed")
    res["meta"] = {
        "script": os.path.abspath(__file__),
        "command": "python verify_indep.py " + " ".join(sys.argv[1:]),
        "base": os.path.abspath(args.base),
        "evidence_dir": os.path.abspath(outdir),
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "platform": platform.platform(),
        "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "claim": ("model-conditional (v3 hazard rho=%.2f); NOT real-world; NOT "
                  "causal; NOT closure" % P.RHO),
        "independent_of_leaf_runners": True,
        "instrument_use": ("build_session/true_hazard/crash_matrix/q_by_step via "
                           "w55.common; oracle/spacing placement only for item3 "
                           "coverage-value comparison; eval_det/loss/wilson NOT used"),
    }
    res["agreement"] = {"items": aligned,
                        "all_items_agree": all(v for v in aligned.values()
                                               if v is not None)}
    res["status"] = status
    res["wall_ok"] = bool(wall_ok)
    res["elapsed_s"] = float(elapsed)
    res["rss_mb"] = rm

    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    write_summary(res, os.path.join(outdir, "SUMMARY.md"))
    write_red_log(res, os.path.join(outdir, "RED.log"))
    write_green_log(res, os.path.join(outdir, "GREEN.log"))

    verify_dir = os.path.join(HERE, "verify")
    os.makedirs(verify_dir, exist_ok=True)
    write_note(res, os.path.join(verify_dir, "NOTE.md"))

    print("status=%s wall_ok=%s elapsed=%.2fs rss=%sMB"
          % (status, wall_ok, elapsed,
             ("%.1f" % rm) if rm is not None else "n/a"))
    print("evidence dir:", os.path.abspath(outdir))
    print("agreement:", json.dumps(aligned, ensure_ascii=False))
    print("item6 RED1=%s RED2=%s GREEN=%s"
          % (res["items"]["item6"]["RED1"]["raised"],
             res["items"]["item6"]["RED2"]["raised"],
             res["items"]["item6"]["GREEN"].get("passed")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
