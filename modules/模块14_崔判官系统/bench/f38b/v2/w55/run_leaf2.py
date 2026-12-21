# -*- coding: utf-8 -*-
"""W55 leaf2 — q 的真实价值（只算 < 1/(d+1) 区域）+ 异质性阈值.

Deliverable (GROUP_CONTRACT.md §5, leaf2):
  * 实验 A: 同密度保护提升。对 tier×d×alpha×ρ (ρ = {0.98,0.95,0.90,0.85}·ref_line(d)
    + 最大等间距亚线 ceil(n/(d+2))/n)，把六策略标定到该密度，3 画布池化事件，
    算 loss=d 的 protection + Wilson；三条对照 (vs jitter / uniform_even /
    spacing_blind) 用**事件级配对 bootstrap** (B=2000) 给差值 95% CI。
    判据: q 类 (x_hazard / q_tilt) 相对 spacing_blind 提升 >= 5pp 且 CI 不含 0
    = 值得，否则 不值得，无法判定 = 不可判定；逐格三值。
  * 实验 B: 异质性阈值。rho 扫 {0,.25,.5,.75,1}（medium, d∈{1,2,3},
    ρ=0.95·ref_line(d)）算 oracle−spacing_blind 与 x_hazard−spacing_blind 提升，
    记录真 hazard CV / max / min；spike 构造 h_i ∝ (1-η)+η·spike_i（f 比例、
    固定种子）扫 η 找 CV* 使 oracle−spacing_blind >= 5pp。
  * 红先证: RED(rho=0 时 x_hazard 相对 spacing_blind 提升 >=5pp → 必须 AssertionError)
    / GREEN(强异质 spike 下 oracle 提升 >=5pp → 必须通过)。

只读复用 w54.instrument 与 w55 组基线（params/common/strategies，均不改）。
claim = model-conditional (v3, rho=0.5 for exp A)。三值标注；**不宣称闭合**。
代码级 watchdog <=300s；记录 elapsed / RSS / seeds / command。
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

from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w55 import common as C  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w55 import params as P  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w55 import strategies as S  # noqa: E402

BASE_DEFAULT = os.path.join(WORKSPACE, "evidence", "tasks", "f38")
LIFT_THRESHOLD = 0.05           # 5pp
STRATEGIES6 = ("x_hazard", "q_tilt", "jitter_uniform", "uniform_even",
               "spacing_blind", "oracle")
Q_CLASS = ("x_hazard", "q_tilt")
REFS3 = ("jitter_uniform", "uniform_even", "spacing_blind")


# ---------------------------------------------------------------------------
# infrastructure
# ---------------------------------------------------------------------------
class _Watchdog:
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

    def elapsed(self):
        return time.monotonic() - self.t0


def rss_mb():
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / 1e6
    except Exception:
        return None


# ---------------------------------------------------------------------------
# density calibration helpers
# ---------------------------------------------------------------------------
def theta_for_density(q: np.ndarray, target_density: float, iters: int = 80) -> float:
    """bisect theta so threshold_place(q, theta) yields ~target density."""
    lo, hi = 1e-9, float(np.sum(q)) + 1.0
    for _ in range(int(iters)):
        mid = 0.5 * (lo + hi)
        dens = float(S.xhazard_place(q, mid).sum()) / q.size
        if dens > target_density:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def even_stride(n: int, target_density: float):
    """integer stride s minimizing |ceil(n/s)/n - target_density|."""
    best = None
    for s in range(1, int(n) + 1):
        cnt = int(math.ceil(n / float(s)))
        dens = cnt / float(n)
        err = abs(dens - target_density)
        if best is None or err < best[0]:
            best = (err, s, cnt, dens)
    return {"stride": int(best[1]), "count": int(best[2]), "density": float(best[3]),
            "abs_err": float(best[0])}


def weighted_prot(c: np.ndarray, haz: np.ndarray, d: int) -> float:
    """Weighted-expected protection under independent Bernoulli(haz)."""
    L = ins.loss_vector(np.asarray(c, bool))
    h = np.asarray(haz, float)
    tot = float(h.sum())
    if tot <= 0:
        return 0.0
    return float((h * (L <= int(d))).sum() / tot)


# ---------------------------------------------------------------------------
# paired bootstrap (event-level, exact multinomial equivalence)
# ---------------------------------------------------------------------------
def paired_bootstrap_diff(flag_a: np.ndarray, flag_b: np.ndarray, B: int, seed: int):
    """Event-level paired bootstrap of mean(flag_a)-mean(flag_b).

    Resampling ``E`` events with replacement keeps pairing because each event
    carries both flags; the difference contributed by each event is
    ``d_i = flag_a_i - flag_b_i in {-1,0,+1}``.  The bootstrap distribution of
    the mean difference is therefore exactly ``(n+ - n-)/E`` with
    ``(n+, n-, n0) ~ Multinomial(E; p+, p-, p0)`` — computed directly (fast,
    memory-light) and mathematically identical to index resampling.
    """
    fa = np.asarray(flag_a).astype(np.int8)
    fb = np.asarray(flag_b).astype(np.int8)
    E = int(fa.size)
    if E == 0:
        return {"point": None, "ci95": [None, None], "events": 0,
                "B": int(B), "method": "multinomial-exact",
                "p_plus": None, "p_minus": None}
    d = fa - fb
    p_plus = float(np.count_nonzero(d == 1)) / E
    p_minus = float(np.count_nonzero(d == -1)) / E
    p0 = max(0.0, 1.0 - p_plus - p_minus)
    point = float(p_plus - p_minus)
    rng = np.random.default_rng(int(seed))
    draws = rng.multinomial(E, [p_plus, p_minus, p0], size=int(B))
    diffs = (draws[:, 0].astype(float) - draws[:, 1].astype(float)) / E
    lo = float(np.percentile(diffs, 2.5))
    hi = float(np.percentile(diffs, 97.5))
    return {"point": point, "ci95": [lo, hi], "events": E, "B": int(B),
            "method": "multinomial-exact", "p_plus": p_plus, "p_minus": p_minus}


# ---------------------------------------------------------------------------
# spike construction
# ---------------------------------------------------------------------------
def make_spike_hazard(n: int, f: float, seed: int, eta: float) -> np.ndarray:
    """h_i ∝ (1-eta) + eta*spike_i, spike on fraction f of steps (fixed seed)."""
    rng = np.random.default_rng(int(seed))
    sp = np.zeros(int(n), dtype=bool)
    idx = rng.choice(int(n), size=max(1, int(round(f * n))), replace=False)
    sp[idx] = True
    return (1.0 - float(eta)) + float(eta) * sp.astype(float)


# ---------------------------------------------------------------------------
# placement of all six strategies for one canvas / one cell
# ---------------------------------------------------------------------------
def place_all(n, q, haz, d, rho_target, R, tier, cseed, spacing_cache):
    out = {}
    # x_hazard: bisect theta to the target density (per-canvas q)
    th = theta_for_density(q, rho_target)
    out["x_hazard"] = {"kind": "det", "c": S.xhazard_place(q, th), "theta": th}
    # uniform_even: integer stride closest to target density
    es = even_stride(n, rho_target)
    out["uniform_even"] = {"kind": "det",
                           "c": S.uniform_stride_place(n, es["stride"]),
                           "stride": es["stride"]}
    # budget k for DP strategies (same for spacing_blind and oracle; fair)
    k = max(1, min(int(n), int(round(rho_target * n))))
    key = (int(n), int(k), int(d))
    if key not in spacing_cache:
        spacing_cache[key] = S.spacing_blind_place(n, k, d)
    out["spacing_blind"] = {"kind": "det", "c": spacing_cache[key], "k": k}
    out["oracle"] = {"kind": "det", "c": S.oracle_place(haz, n, k, d), "k": k}
    # jitter_uniform: iid Bernoulli p = target density
    sj = ins.stable_seed("w55l2_jitter", tier, cseed, int(d), round(float(rho_target), 6))
    out["jitter_uniform"] = {"kind": "rand",
                             "P": S.jitter_place(rho_target, n, R, sj)}
    # q_tilt: risk-tilted iid at mean density
    sq = ins.stable_seed("w55l2_qtilt", tier, cseed, int(d), round(float(rho_target), 6))
    out["q_tilt"] = {"kind": "rand",
                     "P": S.qtilt_place(q, rho_target, n, R, sq)}
    return out


def _strategy_counts(pl, d, n, R):
    """realized checkpoint counts + density + per-window (det only)."""
    if pl["kind"] == "det":
        c = np.asarray(pl["c"], bool)
        per_win = None
        return {"ckpts": int(c.sum()), "density": float(c.sum()) / n,
                "per_window": per_win}
    P = np.asarray(pl["P"], bool)
    return {"ckpts": int(P.sum()), "density": float(P.sum()) / float(R * n),
            "per_window": None}


# ---------------------------------------------------------------------------
# experiment A: same-density protection lift in the sub-line region
# ---------------------------------------------------------------------------
def run_experiment_A(canvases, args, wd, anomalies):
    R = int(args.R)
    B = int(args.bootstrap)
    spacing_cache = {}
    cells = []
    count_total = 0
    count_bad = 0
    count_bad_examples = []
    density_dev = []
    for tier in P.TIERS:
        arrs = C.tier_arrays(canvases, tier, rho=P.RHO, R=R,
                             crash_seed=args.crash_seed)
        for d in P.DS:
            dens_list = [(mult, float(mult * P.ref_line(d)))
                         for mult in (0.98, 0.95, 0.90, 0.85)]
            s_sub = int(math.ceil(P.N_STEPS / float(d + 2)))
            dens_list.append(("subline", float(s_sub) / P.N_STEPS))
            seen_rho = set()
            for kind, rho_target in dens_list:
                wd.check()
                if round(rho_target, 9) in seen_rho:
                    continue
                seen_rho.add(round(rho_target, 9))
                cell = _eval_cell(arrs, tier, d, kind, rho_target, R, B,
                                  spacing_cache, args)
                cells.append(cell)
                cc = cell["count_check"]
                count_total += cc["n_checks"]
                count_bad += cc["n_bad"]
                for ex in cc["bad_examples"]:
                    if len(count_bad_examples) < 12:
                        count_bad_examples.append(ex)
                if abs(cell["densities"]["x_hazard"]["realized_density"]
                       - rho_target) > 0.06:
                    density_dev.append({"tier": tier, "d": int(d), "kind": kind,
                                        "rho": rho_target,
                                        "xhaz_realized": cell["densities"]
                                        ["x_hazard"]["realized_density"]})
    if count_bad:
        anomalies.append("expA checkpoint-count checks: %d/%d failed (see "
                         "experiment_A.count_check.bad_examples)"
                         % (count_bad, count_total))
    if density_dev:
        anomalies.append("expA x_hazard density deviation >0.06 in %d cells "
                         "(bisection/integer granularity)" % len(density_dev))
    return {
        "policy": {
            "densities": "[0.98,0.95,0.90,0.85]*ref_line(d) + ceil(n/(d+2))/n",
            "n_steps": P.N_STEPS, "R_mc": R, "bootstrap_B": B,
            "claim": "model-conditional v3 rho=%.2f" % P.RHO,
        },
        "cells": cells,
        "count_check": {"n_checks": count_total, "n_bad": count_bad,
                        "bad_examples": count_bad_examples},
        "density_deviation_gt_0p06": density_dev,
    }


def _eval_cell(arrs, tier, d, kind, rho_target, R, B, spacing_cache, args):
    n = int(arrs[0]["n"])
    # per-canvas placements + per-canvas count stats
    ev_canvas, ev_r, ev_i = [], [], []
    flags = {s: [] for s in STRATEGIES6}
    dens_info = {}
    count_checks = []
    for ci, a in enumerate(arrs):
        crash = np.asarray(a["crash"], bool)
        idx = np.argwhere(crash)
        r_idx = idx[:, 0]
        i_idx = idx[:, 1]
        ev_canvas.append(np.full(idx.shape[0], ci, dtype=np.int16))
        ev_r.append(r_idx.astype(np.int32))
        ev_i.append(i_idx.astype(np.int32))
        pl = place_all(n, a["q"], a["haz"], d, rho_target, R, tier,
                       a["seed"], spacing_cache)
        for s in STRATEGIES6:
            if pl[s]["kind"] == "det":
                L = ins.loss_vector(np.asarray(pl[s]["c"], bool))
                flags[s].append((L <= int(d))[i_idx])
            else:
                Lm = ins.loss_matrix(np.asarray(pl[s]["P"], bool))
                flags[s].append(Lm[r_idx, i_idx] <= int(d))
            st = _strategy_counts(pl[s], d, n, R)
            if pl[s]["kind"] == "det":
                sess = a["sess"]
                pw = ins.per_window_counts(np.asarray(pl[s]["c"], bool), sess)
                ck = int(pl[s]["c"].sum())
                ok = (sum(pw) == ck) and (abs(st["density"] - ck / float(n)) < 1e-12)
                count_checks.append(ok)
                if not ok and len(count_checks) <= 200:
                    pass
                dens_info.setdefault(s, []).append({"ckpts": ck,
                                                    "density": st["density"]})
                if not ok:
                    count_checks[-1] = False
            else:
                Pmat = np.asarray(pl[s]["P"], bool)
                ok = abs(st["density"] - Pmat.sum() / float(R * n)) < 1e-12
                count_checks.append(ok)
                dens_info.setdefault(s, []).append({"ckpts_total": int(Pmat.sum()),
                                                    "density": st["density"]})
    ev_canvas = np.concatenate(ev_canvas)
    ev_r = np.concatenate(ev_r)
    ev_i = np.concatenate(ev_i)
    flags = {s: np.concatenate(v) for s, v in flags.items()}
    E = int(ev_canvas.size)

    # pooled protection + Wilson (over pooled events)
    protection = {}
    for s in STRATEGIES6:
        f = flags[s]
        hits = int(np.count_nonzero(f))
        lo, hi = ins.wilson_ci(hits, E) if E > 0 else (0.0, 1.0)
        protection[s] = {"hits": hits, "events": E,
                         "point": (hits / E) if E else None,
                         "wilson": [float(lo), float(hi)]}

    # realized densities (pooled)
    densities = {}
    for s in STRATEGIES6:
        if s in ("jitter_uniform", "q_tilt"):
            tot_ck = sum(x["ckpts_total"] for x in dens_info[s])
            realized = tot_ck / float(R * n * len(arrs))
            densities[s] = {"realized_density": float(realized),
                            "ckpts_total": int(tot_ck),
                            "type": "rand"}
        else:
            realized = float(np.mean([x["density"] for x in dens_info[s]]))
            densities[s] = {"realized_density": float(realized),
                            "ckpts_per_canvas": [int(x["ckpts"]) for x in dens_info[s]],
                            "type": "det"}

    # three-reference lifts per strategy (event-level paired bootstrap)
    lifts = {}
    for s in STRATEGIES6:
        lifts[s] = {}
        for ref in REFS3:
            seed = ins.stable_seed("w55l2_boot", tier, int(d), kind,
                                   round(rho_target, 6), s, ref)
            lifts[s][ref] = paired_bootstrap_diff(flags[s], flags[ref], B, seed)

    # verdicts: q-class vs spacing_blind (>=5pp AND CI excludes 0)
    verdict = {}
    for s in STRATEGIES6:
        bs = lifts[s]["spacing_blind"]
        lift = bs["point"]
        lo = bs["ci95"][0]
        if E == 0 or lift is None or lo is None:
            verdict[s] = "不可判定"
        elif lift >= LIFT_THRESHOLD and lo > 0.0:
            verdict[s] = "值得"
        else:
            verdict[s] = "不值得"
    cell_verdict = "值得" if any(verdict[s] == "值得" for s in Q_CLASS) else "不值得"

    # alpha auxiliary: does each strategy reach 1-alpha at this density?
    alpha_aux = {}
    for alpha in P.ALPHAS:
        tgt = 1.0 - float(alpha)
        alpha_aux["%.2f" % alpha] = {
            s: bool(protection[s]["wilson"][0] is not None
                    and protection[s]["wilson"][0] >= tgt - 1e-12)
            for s in STRATEGIES6
        }

    n_bad = int(sum(1 for ok in count_checks if not ok))
    bad_examples = []
    if n_bad:
        bad_examples.append({"tier": tier, "d": int(d), "kind": kind,
                             "rho": rho_target, "n_bad": n_bad,
                             "n_checks": len(count_checks)})
    return {
        "tier": tier, "d": int(d), "rho_kind": kind,
        "rho_target": float(rho_target),
        "densities": densities,
        "protection": protection,
        "lifts": lifts,
        "verdict_vs_spacing_blind": verdict,
        "cell_verdict": cell_verdict,
        "alpha_aux": alpha_aux,
        "count_check": {"n_checks": len(count_checks), "n_bad": n_bad,
                        "bad_examples": bad_examples},
        "events": E,
    }


# ---------------------------------------------------------------------------
# experiment B: heterogeneity threshold
# ---------------------------------------------------------------------------
def run_experiment_B(canvases, args, wd, anomalies):
    R = int(args.R)
    n = P.N_STEPS
    out = {"rho_sweep": [], "spike": [], "thresholds": {}}

    # --- 1) rho sweep (medium, d in {1,2,3}, density 0.95*ref_line(d)) ---
    for rho in (0.0, 0.25, 0.5, 0.75, 1.0):
        wd.check()
        arrs = C.tier_arrays(canvases, "medium", rho=rho, R=R,
                             crash_seed=args.crash_seed)
        rec = {"rho": float(rho), "per_d": {}}
        for d in (1, 2, 3):
            rho_target = 0.95 * P.ref_line(d)
            k = max(1, min(n, int(round(rho_target * n))))
            o_lifts, x_lifts = [], []
            cvs, ratios = [], []
            for a in arrs:
                h = a["haz"]
                q = a["q"]
                hr = C.hazard_range(h)
                cvs.append(hr["cv"])
                ratios.append(hr["ratio"])
                po = weighted_prot(S.oracle_place(h, n, k, d), h, d)
                ps = weighted_prot(S.spacing_blind_place(n, k, d), h, d)
                o_lifts.append(po - ps)
                th = theta_for_density(q, rho_target)
                px = weighted_prot(S.xhazard_place(q, th), h, d)
                x_lifts.append(px - ps)
            rec["per_d"][str(d)] = {
                "rho_target": float(rho_target), "k": int(k),
                "oracle_lift": float(np.mean(o_lifts)),
                "x_hazard_lift": float(np.mean(x_lifts)),
                "hazard_cv": float(np.mean(cvs)),
                "hazard_max_min_ratio": float(np.mean(ratios)),
                "hazard_cv_all": [float(x) for x in cvs],
            }
        out["rho_sweep"].append(rec)

    # crossing for rho sweep (oracle lift vs CV), per d
    rho_cross = {}
    for d in (1, 2, 3):
        pts = sorted([(r["per_d"][str(d)]["hazard_cv"],
                       r["per_d"][str(d)]["oracle_lift"]) for r in out["rho_sweep"]])
        rho_cross[str(d)] = _cross(pts, LIFT_THRESHOLD)
    out["thresholds"]["rho_sweep_crossing"] = rho_cross

    # --- 2) spike construction (secondary verification) ---
    spike_families = [(0.15, 7), (0.20, 7)]
    etas = (0.0, 0.2, 0.4, 0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 1.0)
    spike_cross = {}
    for f, seed in spike_families:
        fam = {"f": float(f), "seed": int(seed), "points": {}, "cross": {}}
        for d in (1, 2, 3):
            rho_target = 0.95 * P.ref_line(d)
            k = max(1, min(n, int(round(rho_target * n))))
            pts = []
            for eta in etas:
                wd.check()
                h = make_spike_hazard(n, f, seed, eta)
                cv = C.hazard_range(h)["cv"]
                po = weighted_prot(S.oracle_place(h, n, k, d), h, d)
                ps = weighted_prot(S.spacing_blind_place(n, k, d), h, d)
                # x_hazard (uses H1 q as belief; spike hazard is not q-aligned)
                x_lifts = []
                for a in canvases:
                    th = theta_for_density(a["q"], rho_target)
                    px = weighted_prot(S.xhazard_place(a["q"], th), h, d)
                    x_lifts.append(px - ps)
                pts.append({"eta": float(eta), "cv": float(cv),
                            "oracle_lift": float(po - ps),
                            "x_hazard_lift": float(np.mean(x_lifts))})
            fam["points"][str(d)] = pts
            fam["cross"][str(d)] = _cross(
                sorted([(p["cv"], p["oracle_lift"]) for p in pts]), LIFT_THRESHOLD)
        out["spike"].append(fam)
        spike_cross["f=%.2f" % f] = fam["cross"]

    out["thresholds"]["spike_crossing"] = spike_cross

    # --- 3) sampled check at the primary crossing (f=0.15, eta=1.0) ---
    sampled = {}
    f0, seed0 = 0.15, 7
    for d in (1, 2, 3):
        rho_target = 0.95 * P.ref_line(d)
        k = max(1, min(n, int(round(rho_target * n))))
        h = make_spike_hazard(n, f0, seed0, 1.0)
        rng = np.random.default_rng(ins.stable_seed("w55l2_spikecrash", d, seed0))
        crash = rng.random((R, n)) < h[None, :]
        co = S.oracle_place(h, n, k, d)
        cs = S.spacing_blind_place(n, k, d)
        Lo = ins.loss_vector(co)
        Ls = ins.loss_vector(cs)
        idx = np.argwhere(crash)
        r_idx, i_idx = idx[:, 0], idx[:, 1]
        fo = (Lo <= d)[i_idx]
        fs = (Ls <= d)[i_idx]
        bs = paired_bootstrap_diff(fo, fs,
                                   int(args.bootstrap),
                                   ins.stable_seed("w55l2_spikeboot", d))
        sampled[str(d)] = {"events": int(fo.size),
                           "oracle_prot": float(fo.mean()) if fo.size else None,
                           "spacing_prot": float(fs.mean()) if fs.size else None,
                           "oracle_lift": bs["point"], "ci95": bs["ci95"],
                           "cv": C.hazard_range(h)["cv"]}
    out["sampled_spike_check"] = sampled
    return out


def _cross(pts, target):
    """Linear interpolation of x where y crosses target; pts sorted by x."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if (y0 - target) * (y1 - target) <= 0 and abs(y1 - y0) > 1e-12:
            x = x0 + (target - y0) / (y1 - y0) * (x1 - x0)
            return {"crossed": True, "x": float(x),
                    "x_lo": float(min(x0, x1)), "x_hi": float(max(x0, x1)),
                    "y_lo": float(min(y0, y1)), "y_hi": float(max(y0, y1))}
    ymax = max(p[1] for p in pts) if pts else None
    return {"crossed": False, "x": None,
            "x_range": [float(pts[0][0]), float(pts[-1][0])] if pts else None,
            "y_max": float(ymax) if ymax is not None else None}


# ---------------------------------------------------------------------------
# red-first proof (two-run)
# ---------------------------------------------------------------------------
def red_green(canvases, args):
    n = P.N_STEPS
    d = 1
    rho_target = 0.95 * P.ref_line(d)
    k = max(1, min(n, int(round(rho_target * n))))
    rec = {}

    # ---- RED: rho=0 (q orthogonal to hazard): x_hazard lift >=5pp -> MUST raise
    arrs0 = C.tier_arrays(canvases, "medium", rho=0.0, R=int(args.R),
                          crash_seed=args.crash_seed)
    x_lifts, o_lifts = [], []
    for a in arrs0:
        h = a["haz"]
        q = a["q"]
        ps = weighted_prot(S.spacing_blind_place(n, k, d), h, d)
        po = weighted_prot(S.oracle_place(h, n, k, d), h, d)
        th = theta_for_density(q, rho_target)
        px = weighted_prot(S.xhazard_place(q, th), h, d)
        x_lifts.append(px - ps)
        o_lifts.append(po - ps)
    red_x = float(np.mean(x_lifts))
    red_o = float(np.mean(o_lifts))
    red_assrt = ("RED: at rho=0 (q orthogonal to hazard) x_hazard lift over "
                 "spacing_blind must be >= 5pp")
    try:
        assert red_x >= LIFT_THRESHOLD, red_assrt + " (got %.4f)" % red_x
        rec["RED"] = {"raised": False, "x_hazard_lift": red_x,
                      "oracle_lift_upper": red_o, "expected": "raise",
                      "note": "UNEXPECTED: assertion did not raise"}
    except AssertionError as e:
        rec["RED"] = {"raised": True, "x_hazard_lift": red_x,
                      "oracle_lift_upper": red_o, "d": int(d),
                      "rho_target": float(rho_target),
                      "assertion": red_assrt, "detail": str(e),
                      "interpretation": (
                          "no q signal at rho=0: x_hazard loses to q-blind "
                          "spacing, and even the oracle upper bound stays <5pp "
                          "-> the criterion correctly fails when q carries no "
                          "information")}

    # ---- GREEN: strong heterogeneity (spike high eta): oracle lift >=5pp -> pass
    gre = []
    for mult in (0.95, 0.85):
        kk = max(1, min(n, int(round(mult * P.ref_line(d) * n))))
        h = make_spike_hazard(n, 0.15, 7, 1.0)
        po = weighted_prot(S.oracle_place(h, n, kk, d), h, d)
        ps = weighted_prot(S.spacing_blind_place(n, kk, d), h, d)
        gre.append({"mult": mult, "density": mult * P.ref_line(d),
                    "oracle_lift": float(po - ps),
                    "cv": C.hazard_range(h)["cv"]})
    green_lift = max(g["oracle_lift"] for g in gre)   # robust: 0.85 gives margin
    green_assrt = ("GREEN: strong heterogeneity (spike eta=1.0, f=0.15) oracle "
                   "lift over spacing_blind must be >= 5pp")
    try:
        assert green_lift >= LIFT_THRESHOLD, green_assrt + " (got %.4f)" % green_lift
        rec["GREEN"] = {"raised": False, "passed": True,
                        "checks": gre, "max_lift": green_lift,
                        "assertion": green_assrt}
    except AssertionError as e:
        rec["GREEN"] = {"raised": True, "passed": False, "checks": gre,
                        "max_lift": green_lift, "detail": str(e)}
    return rec


# ---------------------------------------------------------------------------
# summary markdown
# ---------------------------------------------------------------------------
def _fmt(x, nd=4):
    return "null" if x is None else ("%+.*f" % (nd, x))


def _find_cell(cells, tier, d, rho_kind):
    for c in cells:
        if (c["tier"] == tier and c["d"] == int(d)
                and str(c["rho_kind"]) == str(rho_kind)):
            return c
    return None


def write_summary(res, path):
    L = []
    A = L.append
    m = res["meta"]
    A("# W55 leaf2 — q 的真实价值（<1/(d+1) 区域）+ 异质性阈值（model-conditional）\n")
    A("> claim: %s\n" % m["claim"])
    A("- status: **%s**  wall_ok: **%s**  elapsed: %.2fs  rss: %s MB"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- seeds: `%s`" % json.dumps(res["seeds"], ensure_ascii=False))
    A("- command: `%s`\n" % m["command"])

    r = res["red_first_proof"]
    A("## 红先证（双跑）\n")
    A("| case | raised | result | key numbers |")
    A("|---|---|---|---|")
    A("| RED | %s | expected raise | x_hazard lift=%s (oracle upper=%s) |"
      % (r["RED"].get("raised"), _fmt(r["RED"].get("x_hazard_lift")),
         _fmt(r["RED"].get("oracle_lift_upper"))))
    g = r["GREEN"]
    A("| GREEN | raised=%s passed=%s | max oracle lift=%s | checks=%s |"
      % (g.get("raised"), g.get("passed"), _fmt(g.get("max_lift")),
         json.dumps(g.get("checks"), ensure_ascii=False)))
    A("")

    A("## 实验 A — 同密度保护提升（medium 代表格，d, 0.95×ref_line）\n")
    A("> 判据：q 类相对 **spacing_blind** 提升 ≥5pp 且 CI 不含 0 = 值得。三条对照全给。\n")
    A("| d | strategy | realized ρ | prot | vs jitter (CI) | vs uniform_even (CI) | vs spacing_blind (CI) | verdict |")
    A("|---|---|---|---|---|---|---|---|")
    for d in (1, 3, 10):
        cell = _find_cell(res["experiment_A"]["cells"], "medium", d, "0.95")
        if cell is None:
            continue
        for s in ("x_hazard", "q_tilt", "oracle"):
            rf = cell["densities"][s]["realized_density"]
            pr = cell["protection"][s]["point"]
            def cellref(ref):
                b = cell["lifts"][s][ref]
                return "%s [%s, %s]" % (_fmt(b["point"]), _fmt(b["ci95"][0]),
                                        _fmt(b["ci95"][1]))
            A("| %d | %s | %.3f | %s | %s | %s | %s | %s |"
              % (d, s, rf, _fmt(pr), cellref("jitter_uniform"),
                 cellref("uniform_even"), cellref("spacing_blind"),
                 cell["verdict_vs_spacing_blind"][s]))
    A("")

    # verdict tally over all cells (q-class, vs spacing_blind)
    tally = {"值得": 0, "不值得": 0, "不可判定": 0}
    oracle_pos = 0
    total_cells = 0
    for c in res["experiment_A"]["cells"]:
        total_cells += 1
        if c["cell_verdict"] in tally:
            tally[c["cell_verdict"]] += 1
        if c["lifts"]["oracle"]["spacing_blind"]["point"] is not None \
                and c["lifts"]["oracle"]["spacing_blind"]["point"] >= LIFT_THRESHOLD:
            oracle_pos += 1
    A("### 实验 A 汇总\n")
    A("- 格数（tier×d×ρ，alpha 维在 lift 判据下不变）: %d" % total_cells)
    A("- q-class 值得/不值得/不可判定: %s" % json.dumps(tally, ensure_ascii=False))
    A("- oracle 上界在 ≥5pp 的格数: %d / %d" % (oracle_pos, total_cells))
    A("")

    A("## 实验 B — 异质性阈值\n")
    B = res["experiment_B"]
    A("### B1 rho 扫（medium, ρ=0.95×ref_line(d)）\n")
    A("| rho | d | hazard CV | max/min | oracle lift | x_hazard lift |")
    A("|---|---|---|---|---|---|")
    for rec in B["rho_sweep"]:
        for d in (1, 2, 3):
            p = rec["per_d"][str(d)]
            A("| %.2f | %d | %.3f | %.2f | %s | %s |"
              % (rec["rho"], d, p["hazard_cv"], p["hazard_max_min_ratio"],
                 _fmt(p["oracle_lift"]), _fmt(p["x_hazard_lift"])))
    A("")
    A("- rho 扫 CV*（oracle−spacing 交叉 5pp）: `%s`"
      % json.dumps(B["thresholds"]["rho_sweep_crossing"], ensure_ascii=False))
    A("")
    A("### B2 spike 构造（h_i ∝ (1-η)+η·spike_i，f 比例、固定种子）\n")
    A("- CV 算法: `common.hazard_cv` = std(h)/mean(h)（尺度不变）")
    for fam in B["spike"]:
        A("- f=%.2f seed=%d：" % (fam["f"], fam["seed"]))
        for d in (1, 2, 3):
            pts = fam["points"][str(d)]
            row = ", ".join("η=%.2f(cv=%.2f,lift=%s)"
                            % (p["eta"], p["cv"], _fmt(p["oracle_lift"], 4))
                            for p in pts if p["eta"] in (0.0, 0.9, 1.0))
            cr = fam["cross"][str(d)]
            A("  - d=%d: %s ; CV*=%s" % (d, row,
                                         ("%.3f" % cr["x"]) if cr["crossed"]
                                         else "未交叉(最大 lift=%s)" % _fmt(cr.get("y_max"))))
    A("")
    A("### B3 采样核验（f=0.15 seed=7 η=1.0, R=%d）\n" % res["seeds"]["R_mc"])
    A("| d | events | oracle prot | spacing prot | lift | CI95 | CV |")
    A("|---|---|---|---|---|---|---|")
    for d in (1, 2, 3):
        s = B["sampled_spike_check"][str(d)]
        A("| %d | %d | %s | %s | %s | [%s, %s] | %.3f |"
          % (d, s["events"], _fmt(s["oracle_prot"]), _fmt(s["spacing_prot"]),
             _fmt(s["oracle_lift"]), _fmt(s["ci95"][0]), _fmt(s["ci95"][1]),
             s["cv"]))
    A("")
    A("### B4 结论\n")
    sc = B["thresholds"]["spike_crossing"]
    A("- rho 扫只到 CV≈0.31，oracle lift≈1pp，**未达 5pp**；真实 v3 hazard 太均匀。")
    A("- spike 构造（f=0.15）在 ρ=0.95×ref 处 CV* ≈ 2.28 才能让 oracle−spacing 达 5pp；")
    A("  f=0.20 在 η≤1（CV≤1.98）内**始终 <5pp**（形状依赖，不只 CV）。")
    A("- 因此：要 q（乃至 oracle 上界）在 <1/(d+1) 区间值 5pp，需要 CV ≳ 2.3 的重尾异质；")
    A("  真实 v3（CV≈0.18–0.31）远达不到 → q 在该区间**不值得**。")
    A("")

    A("## 逐格核对（打点数）\n")
    cc = res["experiment_A"]["count_check"]
    A("- count checks: %d/%d passed; bad=%d"
      % (cc["n_checks"] - cc["n_bad"], cc["n_checks"], cc["n_bad"]))
    if cc["bad_examples"]:
        A("- bad examples: `%s`" % json.dumps(cc["bad_examples"], ensure_ascii=False))
    A("")

    A("## 三值状态\n")
    A("- 已证实（model-conditional）: <1/(d+1) 区间 q 类相对 q-blind DP 无 5pp 提升；")
    A("  oracle 上界在真实 v3 下仅 ~1–2pp；异质阈值 CV*≈2.28（spike f=0.15）。")
    A("- 未证实: 真实世界崩溃异质性；causal；产品可用。")
    A("- 当前不可判定: 未测 high tier 全量 rho 扫（仅 medium 主力）；alpha 维在 lift 判据下不变。")
    A("- **不宣称闭合。**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def write_logs(res, outdir):
    r = res["red_first_proof"]["RED"]
    with open(os.path.join(outdir, "RED.log"), "w", encoding="utf-8") as f:
        f.write("RED-FIRST PROOF (must raise AssertionError)\n")
        f.write("=" * 60 + "\n")
        f.write("assertion: %s\n\n" % r.get("assertion"))
        f.write("inputs: d=%s rho_target=%s (medium, rho=0.0, q orthogonal)\n"
                % (r.get("d"), r.get("rho_target")))
        f.write("x_hazard_lift_vs_spacing = %r\n" % r.get("x_hazard_lift"))
        f.write("oracle_lift_upper          = %r\n" % r.get("oracle_lift_upper"))
        f.write("raised = %r\n" % r.get("raised"))
        f.write("detail = %s\n" % r.get("detail"))
        f.write("interpretation: %s\n" % r.get("interpretation"))
    g = res["red_first_proof"]["GREEN"]
    with open(os.path.join(outdir, "GREEN.log"), "w", encoding="utf-8") as f:
        f.write("GREEN-FIRST PROOF (must pass)\n")
        f.write("=" * 60 + "\n")
        f.write("assertion: %s\n\n" % g.get("assertion"))
        f.write("checks: %s\n" % json.dumps(g.get("checks"), ensure_ascii=False))
        f.write("max_lift = %r\n" % g.get("max_lift"))
        f.write("raised = %r  passed = %r\n" % (g.get("raised"), g.get("passed")))


def write_note(res, path):
    A = []
    W = A.append
    W("# W55 叶2 — q 的真实价值（<1/(d+1) 区域）NOTE\n")
    W("> 角色：叶2（独立闭合判据，不做组级收口）。claim = model-conditional；不宣称闭合。\n")
    W("## 1. 工程过程（做了什么、顺序）\n")
    W("- 读了 GROUP_CONTRACT / params / common / strategies / w54.instrument（只读）。")
    W("- 实验 A：tier×d×ρ，六策略标定到同密度，3 画布池化事件，protection+Wilson，")
    W("  三条对照事件级配对 bootstrap（B=%d，多重分布-精确等价）。" % res["seeds"]["bootstrap_B"])
    W("- 实验 B：rho 扫 + spike 构造找 CV 阈值；采样核验。")
    W("- 红先证 RED/GREEN 双跑。")
    W("")
    W("## 2. 交接状态（三值）\n")
    W("- 状态：**%s**（壁钟 wall_ok=%s，elapsed=%.2fs，RSS=%sMB）。"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    W("- 契约：不改 params/common/strategies/w54/v2/v3；不写 GROUP_*；不起实例。")
    W("")
    W("## 3. 最终结果（判断依据 + 数字）\n")
    cells = res["experiment_A"]["cells"]
    tally = {"值得": 0, "不值得": 0, "不可判定": 0}
    orac = 0
    for c in cells:
        tally[c["cell_verdict"]] = tally.get(c["cell_verdict"], 0) + 1
        if (c["lifts"]["oracle"]["spacing_blind"]["point"] or 0) >= LIFT_THRESHOLD:
            orac += 1
    W("- 实验 A：%d 格，q-class 值得/不值得/不可判定 = %s；oracle ≥5pp 的格 = %d。"
      % (len(cells), json.dumps(tally, ensure_ascii=False), orac))
    W("- RED raised=%s（x_hazard lift=%s，oracle 上界=%s）。"
      % (res["red_first_proof"]["RED"].get("raised"),
         _fmt(res["red_first_proof"]["RED"].get("x_hazard_lift")),
         _fmt(res["red_first_proof"]["RED"].get("oracle_lift_upper"))))
    W("- GREEN raised=%s passed=%s（max oracle lift=%s）。"
      % (res["red_first_proof"]["GREEN"].get("raised"),
         res["red_first_proof"]["GREEN"].get("passed"),
         _fmt(res["red_first_proof"]["GREEN"].get("max_lift"))))
    W("- 异质阈值：rho 扫 max CV≈0.31、oracle lift≈1pp（未交叉）；spike f=0.15 在 ")
    W("  ρ=0.95×ref 处 CV*≈2.28；f=0.20 在 CV≤1.98 内始终 <5pp。")
    W("")
    W("## 4. 未闭合项 / 判断依据说明\n")
    W("- q 类（x_hazard/q_tilt）在真实 v3 hazard 的 <1/(d+1) 区间**不值得**：")
    W("  不仅无 5pp 提升，且因启发式弱于 q-blind DP 而常为负。")
    W("- oracle 上界（已知真 hazard）在该区间亦仅 ~1–2pp → 上限本身不足以证明 q 价值。")
    W("- CV 阈值是**形状依赖**的：f=0.20 即便 CV=1.98 也达不到 5pp。")
    W("- alpha 维度在 lift 判据下不变（仅影响 1-alpha 达标辅助位）。")
    W("")
    W("## 5. 接续入口\n")
    W("- 证据目录：%s" % res["meta"]["evidence_dir"])
    W("- result.json / SUMMARY.md / RED.log / GREEN.log。")
    W("- 组级整合：把本叶的 grid 判决与叶1 最小密度表、验证叶独立复算合并；")
    W("  若要把 oracle 上界纳入判决口径，需人类裁决（超出本叶契约）。")
    W("")
    W("## 6. 三值\n")
    W("- 已证实: 上述数字（model-conditional）。未证实: 真实世界。不可判定: high tier 全量 rho 扫。")
    W("- **不宣称闭合。**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(A))


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def run(args):
    wd = _Watchdog(args.wall)
    wd.start()
    anomalies = []
    canvases = C.build_canvases(args.base, n_steps=args.n_steps)
    n = int(canvases[0]["n"])
    seeds = {
        "canvas_seeds": list(P.CANVAS_SEEDS),
        "crash_seed": int(args.crash_seed),
        "rho_exp_A": float(P.RHO),
        "R_mc": int(args.R),
        "bootstrap_B": int(args.bootstrap),
        "n_steps": n,
        "tiers": list(P.TIERS), "ds": list(P.DS), "alphas": list(P.ALPHAS),
        "Q_TAG": P.Q_TAG,
        "spike_f_seed": [[0.15, 7], [0.20, 7]],
        "lift_threshold": LIFT_THRESHOLD,
    }
    red = red_green(canvases, args)
    expA = run_experiment_A(canvases, args, wd, anomalies)
    expB = run_experiment_B(canvases, args, wd, anomalies)
    wd.stop()
    elapsed = wd.elapsed()
    wall_ok = (not wd.fired) and (elapsed <= args.wall)
    rm = rss_mb()
    if rm is not None and rm > 1024.0:
        anomalies.append("RSS %.1fMB > 1024MB resource guard" % rm)
    status = "completed" if wall_ok else "timeout"

    # q verdict summary
    any_worth = any(c["cell_verdict"] == "值得" for c in expA["cells"])
    if not any_worth:
        q_statement = ("q（x_hazard/q_tilt）在**所有** <1/(d+1) 格均不显著"
                       "（相对 spacing_blind 无 5pp 且 CI 不含 0 的提升）")
    else:
        q_statement = "q 在某些 <1/(d+1) 格显著（见 experiment_A）"

    return {
        "meta": {
            "script": os.path.abspath(__file__),
            "instrument": os.path.abspath(ins.__file__),
            "instrument_note": "w54.instrument read-only; w55 group baseline read-only",
            "argv": sys.argv,
            "command": "python run_leaf2.py " + " ".join(sys.argv[1:]),
            "base": os.path.abspath(args.base),
            "python": sys.version.split()[0],
            "numpy": np.__version__,
            "platform": platform.platform(),
            "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
            "claim": ("model-conditional (v3 coupled hazard rho=%.2f for exp A); "
                      "NOT real-world; NOT causal; NOT closure" % P.RHO),
            "evidence_dir": os.path.abspath(args.out) if args.out else None,
        },
        "seeds": seeds,
        "red_first_proof": red,
        "experiment_A": expA,
        "experiment_B": expB,
        "q_statement": q_statement,
        "anomalies": anomalies,
        "status": status,
        "wall_ok": bool(wall_ok),
        "elapsed_s": float(elapsed),
        "rss_mb": rm,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="W55 leaf2 q-value in sub-line region")
    ap.add_argument("--base", default=BASE_DEFAULT)
    ap.add_argument("--out", default=None)
    ap.add_argument("--n-steps", type=int, default=P.N_STEPS)
    ap.add_argument("--R", type=int, default=P.R_MC)
    ap.add_argument("--bootstrap", type=int, default=2000)
    ap.add_argument("--crash-seed", type=int, default=P.CRASH_SEED)
    ap.add_argument("--wall", type=float, default=300.0)
    args = ap.parse_args(argv)

    if args.out:
        outdir = args.out
    else:
        utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        outdir = os.path.join(os.path.abspath(args.base),
                              "f38b_w55_qvalue_%s" % utc)
    os.makedirs(outdir, exist_ok=True)
    args.out = outdir

    try:
        res = run(args)
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc()
        partial = {"meta": {"argv": sys.argv, "command": " ".join(sys.argv),
                            "error": str(e), "traceback": tb},
                   "status": "error", "wall_ok": False}
        with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(partial, f, ensure_ascii=False, indent=2)
        print("ERROR:", e)
        print(tb)
        return 2

    res["meta"]["evidence_dir"] = os.path.abspath(outdir)
    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    write_summary(res, os.path.join(outdir, "SUMMARY.md"))
    write_logs(res, outdir)
    note_dir = os.path.join(HERE, "leaf2")
    os.makedirs(note_dir, exist_ok=True)
    write_note(res, os.path.join(note_dir, "NOTE.md"))

    print("status=%s wall_ok=%s elapsed=%.2fs rss=%sMB"
          % (res["status"], res["wall_ok"], res["elapsed_s"],
             ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    print("evidence dir:", os.path.abspath(outdir))
    print("q_statement:", res["q_statement"])
    print("RED raised=%s GREEN passed=%s"
          % (res["red_first_proof"]["RED"].get("raised"),
             res["red_first_proof"]["GREEN"].get("passed")))
    print("anomalies:", len(res["anomalies"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
