# -*- coding: utf-8 -*-
"""W55 leaf1 — 最小密度表 (minimal-density table), model-conditional.

For every (tier, d) build a protection-vs-parameter curve (alpha only moves the
threshold, never the placement), then for each alpha in (0.01, 0.05, 0.10) take
the **minimal density** that still meets the pooled Wilson-LB target
``wilson_lb(hits, events) >= 1 - alpha``.

Strategies (GROUP_CONTRACT §2):
  uniform_even, jitter_uniform, q_tilt, x_hazard, oracle  (+ spacing_blind ref)

Frozen group baseline is imported read-only (params / common / strategies, and
the W54 instrument).  Nothing here modifies w54 / v2 / v3 / params / common /
strategies / GROUP_*.

Red-first proof (two-run, GROUP_CONTRACT §4):
  RED1  断言 "density<1/(d+1) 时等间距保护=1" -> MUST raise AssertionError
        (crash_all + stride d+2, protection=(d+1)/(d+2) < 1).
  RED2  断言 "alpha=0 时能低于 1/(d+1)" -> MUST raise AssertionError
        (alpha=0 needs protection=1; even-spacing min density
         ceil(n/(d+1))/n >= 1/(d+1)).
  GREEN stride=d+1 protection=1 ; and a below-line cell exists for alpha>0
        (expected d=10, alpha=0.10) -> MUST pass.

Code-level _Watchdog (<=300 s).  Records elapsed / RSS / command / seeds.
Writes result.json / SUMMARY.md / RED.log / GREEN.log into a run-scoped
evidence dir.  Three-valued labels; claim = model-conditional; NO closure claim.
"""
from __future__ import annotations

import argparse
import datetime as _dt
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

from modules.模块14_崔判官系统.bench.f38b.v2.w55 import common, params as P, strategies as S  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402

BASE_DEFAULT = os.path.join(WORKSPACE, "evidence", "tasks", "f38")

STRATEGY_ORDER = ("uniform_even", "jitter_uniform", "q_tilt", "x_hazard",
                  "oracle", "spacing_blind")
PARAM_KIND = {
    "uniform_even": "stride_s",
    "jitter_uniform": "p",
    "q_tilt": "mean_density",
    "x_hazard": "theta",
    "oracle": "k",
    "spacing_blind": "k",
}
EPS = 1e-12


# ---------------------------------------------------------------------------
# infrastructure: watchdog / rss / helpers
# ---------------------------------------------------------------------------
class _Watchdog:
    """Code-level wall-clock watchdog (cooperative + monitor thread)."""

    def __init__(self, limit_s: float):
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

    def elapsed(self) -> float:
        return time.monotonic() - self.t0


def rss_mb():
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / 1e6
    except Exception:
        return None


def classify(pooled: dict, alpha: float) -> str:
    """Three-valued meets label from a pooled Wilson interval."""
    ev = int(pooled.get("events", 0))
    if ev <= 0:
        return "不可判定"
    lb = float(pooled["wilson"][0])
    ub = float(pooled["wilson"][1])
    tgt = 1.0 - float(alpha)
    if lb >= tgt - EPS:
        return "达标"
    if ub < tgt - EPS:
        return "未达标"
    return "不可判定"


# ---------------------------------------------------------------------------
# per-canvas evaluation with count verification
# ---------------------------------------------------------------------------
def _eval_det_canvases(placements, tier_cv, d):
    """Deterministic placements (one per canvas) -> pooled + per-canvas counts."""
    cells = []
    per_canvas = []
    per_ck = []
    per_dens = []
    count_ok = True
    details = []
    for pl, cv in zip(placements, tier_cv):
        c = np.asarray(pl, dtype=bool)
        cell = common.evaluate_det(c, cv["crash"], d)
        ck = int(c.sum())
        pw = ins.per_window_counts(c, cv["sess"])
        pw_sum = int(sum(pw))
        dens = float(cell["density"])
        ok_pw = (pw_sum == ck)
        ok_dens = abs(dens - ck / float(cv["n"])) <= EPS
        if not (ok_pw and ok_dens):
            count_ok = False
            details.append({"seed": int(cv["seed"]), "ckpts": ck,
                            "per_window_sum": pw_sum, "density": dens,
                            "ckpts_over_n": ck / float(cv["n"]),
                            "ok_pw": ok_pw, "ok_dens": ok_dens})
        per_canvas.append({"seed": int(cv["seed"]), "ckpts": ck,
                           "density": dens, "hits": int(cell["hits"]),
                           "events": int(cell["events"]),
                           "point": float(cell["hits"]) / float(cell["events"])
                           if cell["events"] else 0.0,
                           "wilson": [float(x) for x in
                                      ins.wilson_ci(cell["hits"], cell["events"])]})
        per_ck.append(ck)
        per_dens.append(dens)
        cells.append(cell)
    pooled = common.pool(cells)
    return {"pooled": pooled, "per_canvas": per_canvas, "per_ck": per_ck,
            "per_dens": per_dens, "count_ok": count_ok, "details": details}


def _eval_many_canvases(placements, tier_cv, d):
    """Random placements (R x n per canvas) -> pooled + per-canvas counts."""
    cells = []
    per_canvas = []
    per_ck = []
    per_dens = []
    count_ok = True
    details = []
    for Pm, cv in zip(placements, tier_cv):
        P_ = np.asarray(Pm, dtype=bool)
        em = common.evaluate_many(P_, cv["crash"], d)
        ck_total = int(P_.sum())
        r, nc = P_.shape
        dens = float(em["density"])
        checked = ck_total / float(r * nc)
        ok = abs(dens - checked) <= EPS
        if not ok:
            count_ok = False
            details.append({"seed": int(cv["seed"]), "ckpts_total": ck_total,
                            "R": int(r), "n": int(nc), "density": dens,
                            "ckpts_total_over_Rn": checked, "ok": ok})
        per_canvas.append({"seed": int(cv["seed"]), "ckpts_total": ck_total,
                           "density": dens, "hits": int(em["hits"]),
                           "events": int(em["events"]),
                           "point": float(em["hits"]) / float(em["events"])
                           if em["events"] else 0.0,
                           "wilson": [float(x) for x in
                                      ins.wilson_ci(em["hits"], em["events"])]})
        per_ck.append(ck_total)
        per_dens.append(dens)
        cells.append(em)
    pooled = common.pool(cells)
    return {"pooled": pooled, "per_canvas": per_canvas, "per_ck": per_ck,
            "per_dens": per_dens, "count_ok": count_ok, "details": details}


def _entry(param, ev, kind):
    return {"param": float(param), "param_kind": kind,
            "pooled": ev["pooled"], "per_canvas": ev["per_canvas"],
            "per_ck": ev["per_ck"], "per_dens": ev["per_dens"],
            "count_ok": ev["count_ok"], "details": ev["details"]}


# ---------------------------------------------------------------------------
# minimal-density selection + per-cell record
# ---------------------------------------------------------------------------
def _select(curve, alpha):
    """Return (entry, achieved) for the minimal-density passing point."""
    passing = [e for e in curve
               if common.passes(e["pooled"]["hits"], e["pooled"]["events"], alpha)]
    if passing:
        best = min(passing, key=lambda e: (e["pooled"]["density"], -e["param"]))
        return best, True
    # nothing meets: report the strongest-protection point (for 未达标/不可判定)
    best = max(curve, key=lambda e: (e["pooled"]["wilson"][0],
                                     -e["pooled"]["density"]))
    return best, False


def _make_cell(strategy, tier, d, alpha, entry, achieved):
    ref = float(P.ref_line(d))
    band = float(P.alpha_band_lo(d, alpha))
    pooled = entry["pooled"]
    cls = classify(pooled, alpha)
    dens = float(pooled["density"])
    return {
        "strategy": strategy, "tier": tier, "d": int(d), "alpha": float(alpha),
        "ref_line": ref, "alpha_band_lo": band,
        "meets": cls, "achieved": bool(achieved),
        "param": (entry["param"] if achieved else None),
        "param_kind": entry["param_kind"],
        "param_for_best": entry["param"],
        "density": (dens if achieved else None),
        "best_density": dens,
        "below_ref_line": ((dens < ref - EPS) if achieved else None),
        "below_alpha_band": ((dens < band - EPS) if achieved else None),
        "per_canvas": entry["per_canvas"],
        "per_canvas_ckpts": entry["per_ck"],
        "per_canvas_density": entry["per_dens"],
        "protection_point": float(pooled["point"]),
        "wilson": [float(x) for x in pooled["wilson"]],
        "pooled_hits": int(pooled["hits"]),
        "pooled_events": int(pooled["events"]),
        "count_check_ok": bool(entry["count_ok"]),
        "count_check_details": entry["details"],
    }


# ---------------------------------------------------------------------------
# red-first proof (two-run, GROUP_CONTRACT §4)
# ---------------------------------------------------------------------------
def red_first_proof(n: int) -> dict:
    rec = {}
    crash_all = np.ones((1, n), dtype=bool)

    # --- RED1: "density < 1/(d+1) => equal-spacing protection == 1" MUST be false.
    d1 = 5
    s1 = d1 + 2                                  # stride below the structural line
    c1 = S.uniform_stride_place(n, s1)
    dens1 = float(c1.sum()) / n
    prot1 = float(ins.eval_det(c1, crash_all, (d1,))[d1]["point"])
    assert_text_1 = (
        "CLAIM: uniform_even stride=%d (density=%.6f < 1/(d+1)=%.6f) has "
        "protection==1.0 at d=%d on crash_all" % (s1, dens1, P.ref_line(d1), d1))
    try:
        assert dens1 < P.ref_line(d1) - EPS, "RED1 precond: stride d+2 not below line"
        assert prot1 == 1.0, (
            "RED1 FALSE CLAIM confirmed-false: density %.6f < 1/(d+1)=%.6f but "
            "protection=%.6f != 1.0 (stride=%d). Detail: protected fraction "
            "(d+1)/s=(d1+1)/s1=%d/%d<1." % (dens1, P.ref_line(d1), prot1, s1,
                                            d1 + 1, s1))
        rec["RED1"] = {"raised": False, "assertion": assert_text_1,
                       "density": dens1, "protection": prot1,
                       "note": "UNEXPECTED: did not raise"}
    except AssertionError as e:
        rec["RED1"] = {"raised": True, "assertion": assert_text_1,
                       "density": dens1, "protection": prot1, "detail": str(e)}

    # --- RED2: "alpha=0 admits density < 1/(d+1)" MUST be false.
    d2 = 5
    alpha2 = 0.0
    target2 = 1.0 - alpha2                        # == 1.0
    found2 = None
    for s in range(1, n + 1):
        c = S.uniform_stride_place(n, s)
        dens = float(c.sum()) / n
        if dens < P.ref_line(d2) - EPS:
            prot = float(ins.eval_det(c, crash_all, (d2,))[d2]["point"])
            if prot >= target2 - EPS:
                found2 = {"stride": s, "density": dens, "protection": prot}
                break
    assert_text_2 = (
        "CLAIM: alpha=0 (needs protection=1.0) admits an equal-spacing density "
        "< 1/(d+1)=%.6f at d=%d" % (P.ref_line(d2), d2))
    try:
        assert found2 is not None, (
            "RED2 FALSE CLAIM confirmed-false: no stride s with density<1/(d+1) "
            "and protection==1 at alpha=0; even-spacing min full-protection "
            "density = ceil(n/(d+1))/n = %d/%d = %.6f >= 1/(d+1)=%.6f."
            % (int(math.ceil(n / float(d2 + 1))), n,
               math.ceil(n / float(d2 + 1)) / float(n), P.ref_line(d2)))
        rec["RED2"] = {"raised": False, "assertion": assert_text_2,
                       "found": found2, "note": "UNEXPECTED: did not raise"}
    except AssertionError as e:
        rec["RED2"] = {"raised": True, "assertion": assert_text_2,
                       "found": found2, "detail": str(e)}

    # --- GREEN: positive claims MUST pass (uses the frozen medium-tier crashes).
    try:
        dg = 10
        cg = S.uniform_stride_place(n, dg + 1)        # stride = d+1
        prot_g = float(ins.eval_det(cg, crash_all, (dg,))[dg]["point"])
        assert prot_g == 1.0, "GREEN stride=d+1 protection != 1 (got %.6f)" % prot_g
        rec["GREEN_stride_line"] = {
            "raised": False, "passed": True, "d": dg, "stride": dg + 1,
            "density": float(cg.sum()) / n, "crash_all_protection": prot_g}

        # below-line existence is verified in-experiment; record structured flag
        # is filled by the caller once medium tier is available. Here assert the
        # structural precondition that a below-line equal-spacing stride exists.
        s_below = dg + 2                              # stride 12 at d=10
        c_b = S.uniform_stride_place(n, s_below)
        dens_b = float(c_b.sum()) / n
        assert dens_b < P.ref_line(dg) - EPS, (
            "GREEN precond d=10 stride 12 should be below ref line")
        rec["GREEN_below_line_precond"] = {
            "raised": False, "passed": True, "d": dg, "stride": s_below,
            "density": dens_b, "ref_line": float(P.ref_line(dg))}
        rec["GREEN"] = {"raised": False, "passed": True,
                        "detail": "stride d+1 protection==1; below-line stride "
                                  "precondition holds (medium-tier empirical "
                                  "below-line cell recorded separately)"}
    except AssertionError as e:
        rec["GREEN"] = {"raised": True, "passed": False, "detail": str(e)}
    return rec


# ---------------------------------------------------------------------------
# per-(tier,d) strategy curves
# ---------------------------------------------------------------------------
def _curve_uniform(n, tier_cv, d, wd):
    curve = []
    for s in range(1, n + 1):
        wd.check()
        placements = [S.uniform_stride_place(n, s) for _ in tier_cv]
        ev = _eval_det_canvases(placements, tier_cv, d)
        curve.append(_entry(s, ev, PARAM_KIND["uniform_even"]))
    return curve


def _curve_xhazard(n, tier_cv, d, wd):
    # θ grid: log-spaced 1e-3..1 (fine resolution where density is high, small d
    # passing boundary) + linear 1..Σq+1 (fine where density is low, large d).
    qsum = max(float(np.sum(cv["q"])) for cv in tier_cv)
    g_small = np.logspace(math.log10(1e-3), 0.0, 110)          # 1e-3..1
    g_large = np.linspace(1.0, qsum + 1.0, 110)[1:]            # 1..Σq+1
    thetas = np.concatenate([g_small, g_large])                # ~219 points
    curve = []
    for th in thetas:
        wd.check()
        placements = [S.xhazard_place(cv["q"], float(th)) for cv in tier_cv]
        ev = _eval_det_canvases(placements, tier_cv, d)
        curve.append(_entry(float(th), ev, PARAM_KIND["x_hazard"]))
    return curve


def _bisect_curve(eval_fn, alpha, iters, lo, hi, wd):
    """Bisect a monotone-increasing parameter; return (entry_passing, curve)."""
    cache = {}

    def at(x):
        key = round(float(x), 8)
        if key not in cache:
            wd.check()
            cache[key] = eval_fn(float(x))
        return cache[key]

    e_hi = at(hi)
    pass_hi = common.passes(e_hi["pooled"]["hits"], e_hi["pooled"]["events"], alpha)
    if not pass_hi:
        return e_hi, False, [cache[k] for k in sorted(cache)]
    a, b = float(lo), float(hi)
    for _ in range(int(iters)):
        mid = 0.5 * (a + b)
        e = at(mid)
        if common.passes(e["pooled"]["hits"], e["pooled"]["events"], alpha):
            b = mid
        else:
            a = mid
    e = at(b)
    curve = [cache[k] for k in sorted(cache)]
    return e, True, curve


def _curve_jitter(n, tier_cv, R, tier, d, alpha, wd):
    def eval_fn(p):
        placements = [S.jitter_place(float(p), n, R,
                                     ins.stable_seed("w55l1_jit", tier, d,
                                                     cv["seed"], round(float(p), 8)))
                      for cv in tier_cv]
        ev = _eval_many_canvases(placements, tier_cv, d)
        return _entry(float(p), ev, PARAM_KIND["jitter_uniform"])
    return _bisect_curve(eval_fn, alpha, 25, 0.0, 1.0, wd)


def _curve_qtilt(n, tier_cv, R, tier, d, alpha, wd):
    def eval_fn(dens):
        placements = [S.qtilt_place(cv["q"], float(dens), n, R,
                                    ins.stable_seed("w55l1_qtilt", tier, d,
                                                    cv["seed"], round(float(dens), 8)))
                      for cv in tier_cv]
        ev = _eval_many_canvases(placements, tier_cv, d)
        return _entry(float(dens), ev, PARAM_KIND["q_tilt"])
    return _bisect_curve(eval_fn, alpha, 25, 0.0, 1.0, wd)


def _curve_dp(n, tier_cv, d, which, alpha, wd, dp_cache):
    """Integer-k bisection for oracle / spacing_blind.

    DP results are cached by ``(which, k)`` so oracle and spacing_blind never
    share entries (they are *different* placements at the same k budget).
    """
    def eval_k(k):
        k = int(k)
        key = (which, k)
        if key not in dp_cache:
            if which == "oracle":
                placements = [S.oracle_place(cv["haz"], n, k, d) for cv in tier_cv]
            else:
                placements = [S.spacing_blind_place(n, k, d) for cv in tier_cv]
            ev = _eval_det_canvases(placements, tier_cv, d)
            dp_cache[key] = _entry(k, ev, PARAM_KIND[which])
        return dp_cache[key]

    def curve():
        keys = sorted([key for key in dp_cache if key[0] == which],
                      key=lambda z: z[1])
        return [dp_cache[key] for key in keys]

    lo, hi = 1, n
    e_hi = eval_k(hi)
    if not common.passes(e_hi["pooled"]["hits"], e_hi["pooled"]["events"], alpha):
        return e_hi, False, curve()
    while lo < hi:
        mid = (lo + hi) // 2
        e = eval_k(mid)
        if common.passes(e["pooled"]["hits"], e["pooled"]["events"], alpha):
            hi = mid
        else:
            lo = mid + 1
    e = eval_k(hi)
    return e, True, curve()


def _run_one(tier, d, tier_cv, n, R, wd, dp_cache_all):
    ref = float(P.ref_line(d))
    out = {"tier": tier, "d": int(d), "ref_line": ref,
           "alpha_band_lo": {str(a): float(P.alpha_band_lo(d, a))
                             for a in P.ALPHAS},
           "cells": {s: {} for s in STRATEGY_ORDER},
           "curves": {}}

    # ---- uniform_even / x_hazard: single grid, shared across alphas ----
    wd.check()
    curve_u = _curve_uniform(n, tier_cv, d, wd)
    out["curves"]["uniform_even"] = _compact(curve_u)
    wd.check()
    curve_x = _curve_xhazard(n, tier_cv, d, wd)
    out["curves"]["x_hazard"] = _compact(curve_x)

    # ---- per-alpha selection for the grid strategies ----
    for a in P.ALPHAS:
        e, ok = _select(curve_u, a)
        out["cells"]["uniform_even"][str(a)] = _make_cell(
            "uniform_even", tier, d, a, e, ok)
        e, ok = _select(curve_x, a)
        out["cells"]["x_hazard"][str(a)] = _make_cell(
            "x_hazard", tier, d, a, e, ok)

    # ---- jitter / q_tilt: bisection per alpha (placement α-independent) ----
    jit_curves = []
    qt_curves = []
    for a in P.ALPHAS:
        e, ok, cur = _curve_jitter(n, tier_cv, R, tier, d, a, wd)
        out["cells"]["jitter_uniform"][str(a)] = _make_cell(
            "jitter_uniform", tier, d, a, e, ok)
        jit_curves.extend(cur)
    out["curves"]["jitter_uniform"] = _compact(jit_curves)
    for a in P.ALPHAS:
        e, ok, cur = _curve_qtilt(n, tier_cv, R, tier, d, a, wd)
        out["cells"]["q_tilt"][str(a)] = _make_cell(
            "q_tilt", tier, d, a, e, ok)
        qt_curves.extend(cur)
    out["curves"]["q_tilt"] = _compact(qt_curves)

    # ---- oracle / spacing_blind: integer-k bisection ----
    # cache keyed by (which, k) so the two strategies compute independently;
    # it is still shared across the three alphas (α only moves the threshold).
    dp_cache = dp_cache_all.setdefault((tier, int(d)), {})
    for which in ("oracle", "spacing_blind"):
        per_alpha_curve = []
        for a in P.ALPHAS:
            e, ok, cur = _curve_dp(n, tier_cv, d, which, a, wd, dp_cache)
            out["cells"][which][str(a)] = _make_cell(
                which, tier, d, a, e, ok)
            per_alpha_curve.extend(cur)
        out["curves"][which] = _compact(per_alpha_curve)

    return out


def _compact(curve):
    """Compact curve representation [param, density, point, lb, ub]."""
    rows = []
    for e in curve:
        p = e["pooled"]
        rows.append([round(float(e["param"]), 6),
                     round(float(p["density"]), 6),
                     round(float(p["point"]), 6),
                     round(float(p["wilson"][0]), 6),
                     round(float(p["wilson"][1]), 6)])
    # de-dup by param keeping last
    seen = {}
    for row in rows:
        seen[row[0]] = row
    return [seen[k] for k in sorted(seen)]


# ---------------------------------------------------------------------------
# fix record: compare against the pre-fix (buggy) run
# ---------------------------------------------------------------------------
def _grid_get(grids, d):
    if d in grids:
        return grids[d]
    if str(d) in grids:
        return grids[str(d)]
    raise KeyError(d)


def _compute_fix_record(old: dict, new: dict) -> dict:
    """Diff pre-fix (buggy) vs post-fix DP columns; check oracle vs spacing_blind.

    Bug: the DP cache was keyed by ``k`` only and shared between the
    ``for which in (oracle, spacing_blind)`` loop, so ``spacing_blind`` reused
    oracle's entries (spacing_blind == oracle).  Fix keys by ``(which, k)``.
    """
    fix = {
        "bug": "dp_cache keyed by k only, shared across oracle & spacing_blind",
        "root_cause": "_curve_dp read dp_cache[k] written by oracle before "
                      "spacing_blind ran (same (tier,d) cache dict)",
        "fix": "key changed to (which, k) so each strategy computes independently",
    }

    # 1) medium alpha=0.10: old (buggy==oracle) vs new (真) spacing_blind
    rows = []
    for d in P.DS:
        og = _grid_get(old["tiers"]["medium"]["grids"], d)
        ng = _grid_get(new["tiers"]["medium"]["grids"], d)
        oc = og["cells"]["spacing_blind"]["0.1"]
        nc = ng["cells"]["spacing_blind"]["0.1"]
        orc = ng["cells"]["oracle"]["0.1"]
        rows.append({
            "d": int(d),
            "old_spacing_density(buggy=oracle)": oc["density"],
            "new_spacing_density": nc["density"],
            "oracle_density(unchanged)": orc["density"],
            "old_spacing_param": oc.get("param"),
            "new_spacing_param": nc.get("param"),
            "old_meets": oc["meets"], "new_meets": nc["meets"],
            "changed": (None if oc["density"] is None or nc["density"] is None
                        else abs(oc["density"] - nc["density"]) > 1e-12),
        })
    fix["medium_alpha010_spacing_old_vs_new"] = rows

    # 2a) oracle vs spacing_blind @ minimal-density criterion (all cells)
    md_diffs = []
    md_compared = 0
    for tier in P.TIERS:
        for d in P.DS:
            grid = _grid_get(new["tiers"][tier]["grids"], d)
            for a in P.ALPHAS:
                oc = grid["cells"]["oracle"][str(a)]
                sc = grid["cells"]["spacing_blind"][str(a)]
                md_compared += 1
                od, sd = oc["density"], sc["density"]
                if od is None or sd is None:
                    if (od is None) != (sd is None) or oc["meets"] != sc["meets"]:
                        md_diffs.append({"tier": tier, "d": int(d),
                                         "alpha": float(a),
                                         "oracle_density": od,
                                         "spacing_density": sd,
                                         "oracle_meets": oc["meets"],
                                         "spacing_meets": sc["meets"]})
                    continue
                if abs(od - sd) > 1e-12:
                    md_diffs.append({"tier": tier, "d": int(d),
                                     "alpha": float(a),
                                     "oracle_density": od,
                                     "spacing_density": sd,
                                     "diff": od - sd})
    fix["min_density_equal"] = {
        "equal": len(md_diffs) == 0,
        "cells_compared": md_compared,
        "diff_count": len(md_diffs),
        "diffs": md_diffs,
    }

    # 2b) oracle vs spacing_blind @ same-density-protection criterion
    #     (match realised density points from the stored k-curves)
    sd_diffs = []
    sd_pairs = 0
    for tier in P.TIERS:
        for d in P.DS:
            grid = _grid_get(new["tiers"][tier]["grids"], d)
            oc = {round(r[1], 6): r for r in grid["curves"]["oracle"]}
            sc = {round(r[1], 6): r for r in grid["curves"]["spacing_blind"]}
            for key in sorted(set(oc) & set(sc)):
                sd_pairs += 1
                op = oc[key][2]
                sp = sc[key][2]
                if abs(op - sp) > 1e-9:
                    sd_diffs.append({"tier": tier, "d": int(d),
                                     "density": key,
                                     "oracle_protection": op,
                                     "spacing_protection": sp,
                                     "diff": op - sp})
    fix["same_density_protection_equal"] = {
        "equal": (sd_pairs > 0 and len(sd_diffs) == 0),
        "density_points_matched": sd_pairs,
        "diff_count": len(sd_diffs),
        "diffs": sd_diffs[:60],
        "note": ("matched on realised checkpoint density from the stored k-curves; "
                 "if density_points_matched==0 no common realised density was "
                 "sampled (not comparable at exact density)"),
    }

    # sanity: oracle columns should be unchanged by the fix (bug only polluted
    # spacing_blind).  Compare old-oracle vs new-oracle minimal densities.
    orc_diffs = []
    for tier in P.TIERS:
        for d in P.DS:
            og = _grid_get(old["tiers"][tier]["grids"], d)
            ng = _grid_get(new["tiers"][tier]["grids"], d)
            for a in P.ALPHAS:
                oo = og["cells"]["oracle"][str(a)]["density"]
                no = ng["cells"]["oracle"][str(a)]["density"]
                if (oo is None) != (no is None):
                    orc_diffs.append({"tier": tier, "d": int(d), "alpha": float(a),
                                      "old": oo, "new": no})
                elif oo is not None and abs(oo - no) > 1e-12:
                    orc_diffs.append({"tier": tier, "d": int(d), "alpha": float(a),
                                      "old": oo, "new": no})
    fix["oracle_unchanged_sanity"] = {"ok": len(orc_diffs) == 0,
                                      "diffs": orc_diffs}
    return fix


# ---------------------------------------------------------------------------
# main experiment
# ---------------------------------------------------------------------------
def run(args) -> dict:
    wd = _Watchdog(args.wall)
    wd.start()

    canvases = common.build_canvases(args.base)
    n = int(canvases[0]["n"])
    R = int(args.R)

    seeds = {
        "canvas_seeds": [int(c["seed"]) for c in canvases],
        "n_steps": n,
        "R_mc": R,
        "crash_seed": int(args.crash_seed),
        "rho": float(P.RHO),
        "q_tag": P.Q_TAG,
        "z": float(P.Z95),
        "tiers": list(P.TIERS),
        "ds": list(P.DS),
        "alphas": list(P.ALPHAS),
    }

    # red-first BEFORE the heavy loop so logs exist even on timeout
    red = red_first_proof(n)

    dp_cache_all = {}
    tiers_out = {}
    anomalies = []
    count_fail_total = 0
    for tier in P.TIERS:
        wd.check()
        tier_cv = common.tier_arrays(canvases, tier, R=R,
                                     crash_seed=int(args.crash_seed))
        # medium-tier below-line existence for GREEN (empirical)
        cells_out = {}
        for d in P.DS:
            wd.check()
            cell_out = _run_one(tier, d, tier_cv, n, R, wd, dp_cache_all)
            cells_out[int(d)] = cell_out
            for s, by_a in cell_out["cells"].items():
                for a, cell in by_a.items():
                    if not cell["count_check_ok"]:
                        count_fail_total += 1
                        anomalies.append(
                            "count_check FAIL tier=%s d=%d a=%s strategy=%s: %s"
                            % (tier, d, a, s, cell["count_check_details"]))
        tiers_out[tier] = {
            "events": [int(cv["events"]) for cv in tier_cv],
            "q_sum": [round(float(np.sum(cv["q"])), 4) for cv in tier_cv],
            "hazard_range": [common.hazard_range(cv["haz"]) for cv in tier_cv],
            "grids": cells_out,
        }

    # empirical GREEN below-line cell (medium tier, d=10, alpha=0.10)
    green_below = None
    try:
        med = tiers_out["medium"]["grids"][10]
        ucell = med["cells"]["uniform_even"]["0.1"]
        green_below = {
            "tier": "medium", "d": 10, "alpha": 0.10,
            "strategy": "uniform_even",
            "density": ucell["density"],
            "ref_line": ucell["ref_line"],
            "meets": ucell["meets"],
            "below_ref_line": ucell["below_ref_line"],
            "wilson": ucell["wilson"],
            "param_stride": ucell["param"],
        }
        if not (ucell["meets"] == "达标" and ucell["below_ref_line"]):
            anomalies.append("GREEN below-line empirical cell unexpected: %r"
                             % (green_below,))
    except Exception as e:  # noqa: BLE001
        anomalies.append("GREEN below-line extraction failed: %r" % (e,))

    wd.stop()
    elapsed = wd.elapsed()
    wall_ok = (not wd.fired) and (elapsed <= args.wall)
    status = "completed" if wall_ok else "timeout"

    result = {
        "meta": {
            "script": os.path.abspath(__file__),
            "instrument": os.path.abspath(ins.__file__),
            "instrument_sha_note": "NOT modified by leaf1",
            "argv": sys.argv,
            "command": "python run_leaf1.py " + " ".join(sys.argv[1:]),
            "base": os.path.abspath(args.base),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "platform": platform.platform(),
            "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "claim": "model-conditional (v3 hazard rho=%.2f); NOT real-world; "
                     "NOT causal; NOT closure" % P.RHO,
        },
        "seeds": seeds,
        "red_first_proof": red,
        "green_below_line_empirical": green_below,
        "tiers": tiers_out,
        "anomalies": anomalies,
        "count_check_fail_total": count_fail_total,
        "status": status,
        "wall_ok": bool(wall_ok),
        "elapsed_s": float(elapsed),
        "rss_mb": rss_mb(),
    }

    prev = getattr(args, "prev_result", None)
    if prev:
        try:
            with open(prev, "r", encoding="utf-8") as f:
                old = json.load(f)
            result["fix_record"] = _compute_fix_record(old, result)
            result["fix_record"]["prev_result_path"] = os.path.abspath(prev)
        except Exception as e:  # noqa: BLE001
            result["fix_record"] = {"error": "failed to load/compare prev: %r" % (e,),
                                    "prev_result_path": os.path.abspath(prev)}
    return result


# ---------------------------------------------------------------------------
# summary markdown
# ---------------------------------------------------------------------------
def _fmt_cell(cell):
    if cell["density"] is None:
        return "(%s)" % cell["meets"]
    mark = ""
    if cell.get("below_ref_line"):
        mark = "*"
    return "%.4f%s%s" % (cell["density"], mark,
                         "" if cell["meets"] == "达标" else "!")


def _medium_grid_table(tier_grids, d, alpha):
    lines = []
    hdr = ["d", "uniform_even", "jitter_uniform", "q_tilt", "x_hazard",
           "oracle", "spacing_blind", "ref_line", "alpha_band"]
    lines.append("| " + " | ".join(hdr) + " |")
    lines.append("|" + "|".join(["---"] * len(hdr)) + "|")
    g = tier_grids[int(d)]
    row = [str(d)]
    for s in STRATEGY_ORDER:
        row.append(_fmt_cell(g["cells"][s][str(alpha)]))
    row.append("%.4f" % P.ref_line(d))
    row.append("%.4f" % P.alpha_band_lo(d, alpha))
    lines.append("| " + " | ".join(row) + " |")
    return lines


def write_summary(res: dict, path: str):
    L = []
    A = L.append
    m = res["meta"]
    A("# W55 leaf1 — 最小密度表 (model-conditional)\n")
    A("> claim: %s\n" % m["claim"])
    A("- status: **%s**  wall_ok: **%s**  elapsed: %.2fs  rss: %s MB"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- seeds: %s" % json.dumps(res["seeds"], ensure_ascii=False))
    A("- command: `%s`\n" % m["command"])
    A("符号：`*` = 达标且 density < 1/(d+1)（低于结构临界线）；"
      "`!` = 未达标/不可判定；无标记 = 达标但未低于线。\n")

    A("## 红先证 (two-run)\n")
    r = res["red_first_proof"]
    A("| case | raised AssertionError | detail / value |")
    A("|---|---|---|")
    for k in ("RED1", "RED2"):
        v = r.get(k, {})
        A("| %s | %s | %s |" % (k, v.get("raised"),
                                 (v.get("detail") or v.get("note", ""))
                                 .replace("|", "\\|")[:220]))
    g = r.get("GREEN", {})
    A("| GREEN | raised=%s passed=%s | %s |"
      % (g.get("raised"), g.get("passed"), str(g.get("detail", ""))[:160]))
    gb = res.get("green_below_line_empirical")
    if gb:
        A("| GREEN below-line (medium d=10 a=0.10) | meets=%s below_ref=%s | "
          "density=%.4f ref=%.4f stride=%s |"
          % (gb["meets"], gb["below_ref_line"], gb["density"], gb["ref_line"],
             gb["param_stride"]))
    A("")

    for tier in P.TIERS:
        t = res["tiers"].get(tier)
        if not t:
            continue
        A("## tier = %s (pooled crash events per canvas=%s)\n"
          % (tier, t["events"]))
        grids = t["grids"]
        for a in P.ALPHAS:
            A("### 最小密度表 — tier=%s, alpha=%.2f\n" % (tier, a))
            A("| d | uniform_even | jitter_uniform | q_tilt | x_hazard | "
              "oracle | spacing_blind | ref_line | alpha_band |")
            A("|---|---|---|---|---|---|---|---|---|")
            for d in P.DS:
                g = grids[int(d)]
                row = [str(d)]
                for s in STRATEGY_ORDER:
                    row.append(_fmt_cell(g["cells"][s][str(a)]))
                row.append("%.4f" % P.ref_line(d))
                row.append("%.4f" % P.alpha_band_lo(d, a))
                A("| " + " | ".join(row) + " |")
            A("")

    A("## 修复记录 (fix_record)\n")
    fx = res.get("fix_record")
    if fx and "error" not in fx:
        A("- bug: %s" % fx.get("bug", ""))
        A("- root_cause: %s" % fx.get("root_cause", ""))
        A("- fix: %s" % fx.get("fix", ""))
        A("- min_density_equal: **%s** (cells_compared=%s, diff_count=%s)"
          % (fx["min_density_equal"]["equal"],
             fx["min_density_equal"]["cells_compared"],
             fx["min_density_equal"]["diff_count"]))
        A("- same_density_protection_equal: **%s** "
          "(density_points_matched=%s, diff_count=%s)"
          % (fx["same_density_protection_equal"]["equal"],
             fx["same_density_protection_equal"]["density_points_matched"],
             fx["same_density_protection_equal"]["diff_count"]))
        A("- oracle_unchanged_sanity (bug only polluted spacing_blind): **%s**"
          % fx["oracle_unchanged_sanity"]["ok"])
        A("- medium alpha=0.10 spacing_blind old(buggy=oracle) vs new(真):")
        A("  | d | old(buggy=oracle) | new(真) | oracle(unchanged) | changed |")
        A("  |---|---|---|---|---|")
        for row in fx["medium_alpha010_spacing_old_vs_new"]:
            A("  | %d | %s | %s | %s | %s |"
              % (row["d"], row["old_spacing_density(buggy=oracle)"],
                 row["new_spacing_density"], row["oracle_density(unchanged)"],
                 row.get("changed")))
        if fx["min_density_equal"]["diffs"]:
            A("- min-density diffs (first 20): %s"
              % json.dumps(fx["min_density_equal"]["diffs"][:20],
                           ensure_ascii=False))
        A("")
    elif fx:
        A("- fix_record error: %s" % fx.get("error"))
        A("")

    A("## 逐格核对打点数\n")
    A("- count_check failures: **%d** (each cell asserts per-canvas "
      "`sum(per_window_counts)==ckpts` and `density==ckpts/n`; random uses "
      "`ckpts_total/(R*n)`)." % res["count_check_fail_total"])
    if res["anomalies"]:
        for a in res["anomalies"][:40]:
            A("  - %s" % a)
    A("")

    A("## Anomalies\n")
    if res["anomalies"]:
        for a in res["anomalies"]:
            A("- %s" % a)
    else:
        A("- none")
    A("")

    A("## Three-valued status\n")
    A("- 已证实 (established, model-conditional): the minimal densities, "
      "Wilson intervals and below/above-line flags in `result.json`, under the "
      "declared v3 crash model (rho=%.2f) and frozen group baseline." % P.RHO)
    A("- 未证实 (not established): real-world crash behaviour; causal claims; "
      "any product-availability claim; closure.")
    A("- 当前不可判定 (undecidable here): closed-loop / q-value lift (leaf2 "
      "scope); heterogeneous-rho sweep (leaf2 scope).")
    A("- **No closure claim.**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_red_log(red: dict, path: str):
    L = []
    A = L.append
    A("W55 leaf1 — RED.log (two-run red-first proof)\n")
    A("=" * 60)
    for k in ("RED1", "RED2"):
        v = red.get(k, {})
        A("\n[%s] raised=%s" % (k, v.get("raised")))
        A("  assertion claim: %s" % v.get("assertion", ""))
        A("  detail: %s" % v.get("detail", v.get("note", "")))
        A("  observed: density=%s protection=%s"
          % (v.get("density"), v.get("protection")))
    A("\nInterpretation: RED1/RED2 断言为假命题，运行时抛 AssertionError => 判据非恒真。")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_green_log(red: dict, green_below, path: str):
    L = []
    A = L.append
    A("W55 leaf1 — GREEN.log (positive assertions must pass)\n")
    A("=" * 60)
    A("\n[GREEN] passed=%s" % red.get("GREEN", {}).get("passed"))
    A("  detail: %s" % red.get("GREEN", {}).get("detail", ""))
    sl = red.get("GREEN_stride_line")
    if sl:
        A("  stride=d+1: d=%s stride=%s density=%.6f crash_all_protection=%.6f"
          % (sl["d"], sl["stride"], sl["density"], sl["crash_all_protection"]))
    bp = red.get("GREEN_below_line_precond")
    if bp:
        A("  below-line precond: d=%s stride=%s density=%.6f ref_line=%.6f"
          % (bp["d"], bp["stride"], bp["density"], bp["ref_line"]))
    if green_below:
        A("  empirical below-line cell (medium d=10 a=0.10): density=%.6f "
          "ref=%.6f meets=%s below_ref=%s wilson=%s"
          % (green_below["density"], green_below["ref_line"],
             green_below["meets"], green_below["below_ref_line"],
             green_below["wilson"]))
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


# ---------------------------------------------------------------------------
# entry
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="W55 leaf1 minimal-density table")
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--R", type=int, default=P.R_MC)
    ap.add_argument("--crash-seed", type=int, default=P.CRASH_SEED)
    ap.add_argument("--wall", type=float, default=300.0)
    ap.add_argument("--prev-result", default=None,
                    help="path to a pre-fix result.json to build fix_record")
    args = ap.parse_args(argv)

    if args.out:
        outdir = args.out
    else:
        utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        outdir = os.path.join(os.path.abspath(args.base),
                              "f38b_w55_mind_%s" % utc)
    os.makedirs(outdir, exist_ok=True)

    try:
        res = run(args)
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc()
        partial = {
            "meta": {"argv": sys.argv, "command": " ".join(sys.argv),
                     "error": str(e), "traceback": tb,
                     "claim": "model-conditional; partial; NOT closure"},
            "status": "error", "wall_ok": False,
        }
        with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(partial, f, ensure_ascii=False, indent=2)
        print("ERROR:", e)
        print(tb)
        return 2

    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    write_summary(res, os.path.join(outdir, "SUMMARY.md"))
    write_red_log(res["red_first_proof"], os.path.join(outdir, "RED.log"))
    write_green_log(res["red_first_proof"], res.get("green_below_line_empirical"),
                    os.path.join(outdir, "GREEN.log"))

    print("status=%s wall_ok=%s elapsed=%.2fs rss=%sMB"
          % (res["status"], res["wall_ok"], res["elapsed_s"],
             ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    print("evidence dir:", os.path.abspath(outdir))
    print("count_check_fail_total:", res["count_check_fail_total"])
    print("anomalies:", len(res["anomalies"]))
    r = res["red_first_proof"]
    print("RED1 raised=%s  RED2 raised=%s  GREEN passed=%s"
          % (r["RED1"]["raised"], r["RED2"]["raised"], r["GREEN"].get("passed")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
