#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W49 leaf 1 — theoretical placement ceiling ``Δceiling`` on real traces.

Runs the exact oracle DP (:mod:`oracle`) against a Monte-Carlo uniform-k
baseline on the *real* f38-b canvases (S3 main, S2k3 aux), reconstructs the W48
instrument self-check, verifies DP == brute force, and produces RED/GREEN
evidence.

Protocol (frozen with W48 / W49 group contract)
-----------------------------------------------
* budget ``C = sum_w min(k, |w|)`` per session (same as uniform-k);
* uniform-k: ``crash_model.place_uniform(feats, k, seed*1000+17)``;
* crash truth: ``crash_model.generate_crashes(feats, "risk_conditioned", tier,
  seed)`` -> ``y_phys``;
* ``L = crash.seq - nearest_earlier_safe.seq`` (``CALIBER_SESSION_START``);
* ``P(L <= d)`` = event-level fraction over all ``y_phys`` events (cross-session
  pooled).  Oracle DP maximises the exact expected numerator
  ``sum_i h_i * 1[dist_i <= d]``; uniform baseline averaged over >= 1000
  placement draws paired with crash seeds ``p % 60``.

Grid: canvas in {S3, S2k3}; tier in {low, medium, high}; k in {1,2,3,4};
d in {1,3,6,12}.

Instrument self-check: replicate the W48 protocol (60 crash seeds, placement
``seed*1000+17``) at S3·risk_conditioned·high·k=1·d=1 and require
``P(L<=1) = 0.3960 ± 0.02``; otherwise every cell is marked ``UNDECIDABLE``.

Offline only.  Code-level deadline <= 280 s (watchdog); seeds are written into
the result JSON.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import random
import sys
import threading
import time
import traceback
from typing import Any, Mapping, Sequence

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import (  # noqa: E402
    crash_model,
    loss_metric,
    trace_source,
)
from modules.模块14_崔判官系统.bench.f38b.v2.w49 import oracle  # noqa: E402

# ---------------------------------------------------------------------------
# protocol constants (all frozen, written into the result JSON)
# ---------------------------------------------------------------------------
N_PLACE = 1000
N_CRASH_SEEDS = 60
BOOTSTRAP_N = 1000
BS_SEED = 20261127
DEADLINE_S = 280.0

CANVASES = (("S3", "S3"), ("S2k3", "S2k3"))
TIERS = ("low", "medium", "high")
KS = (1, 2, 3, 4)
DS = (1, 3, 6, 12)

# W48 uniform-k reference (S3 risk_conditioned high k=1 d=1, 60 crash seeds).
SELFCHECK_REF = 0.3960
SELFCHECK_TOL = 0.02

SIG_PP = 0.05          # <5pp decision band
BIG_PP = 0.15          # >=15pp "placement has room" band


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _to_points(feats: Sequence[crash_model.StepFeature]) -> list[loss_metric.Point]:
    return [loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
            for f in feats]


def _ordered_feats(sess) -> list[crash_model.StepFeature]:
    return sorted(sess.features(), key=lambda f: (f.seq, f.window_index))


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    raise TypeError("not JSON serializable: %r" % (type(o),))


def _write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
        fh.flush()
    os.replace(tmp, path)


class _Watchdog:
    """Code-level deadline: interrupt the main thread if we overrun."""

    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.timer: threading.Timer | None = None
        self.fired = False

    def _fire(self):
        self.fired = True
        try:
            import _thread
            _thread.interrupt_main()
        except Exception:
            pass

    def __enter__(self):
        self.timer = threading.Timer(self.seconds, self._fire)
        self.timer.daemon = True
        self.timer.start()
        return self

    def __exit__(self, *exc):
        if self.timer is not None:
            self.timer.cancel()
        return False


def boot_delta_ci(u_L: Sequence[int], o_L: Sequence[int], d: int,
                  n_boot: int = BOOTSTRAP_N, seed: int = BS_SEED) -> dict:
    """Paired event bootstrap 95% CI of ``P_oracle(L<=d) - P_uniform(L<=d)``.

    Resampling the pooled crash events with replacement is equivalent (for the
    2x2 ``(u<=d, o<=d)`` indicator table) to drawing category counts from
    ``Multinomial(n, empirical p)``; we use that exact form to stay O(B) cheap.
    """
    u = np.asarray(u_L, dtype=np.int64)
    o = np.asarray(o_L, dtype=np.int64)
    n = int(u.size)
    if n == 0:
        return {"n": 0, "ci95": [0.0, 0.0], "mean": 0.0, "point_mc": 0.0}
    a = int(np.count_nonzero((u <= d) & (o <= d)))
    b = int(np.count_nonzero((u <= d) & (o > d)))
    c = int(np.count_nonzero((u > d) & (o <= d)))
    e = n - a - b - c
    rng = np.random.default_rng(seed)
    draws = rng.multinomial(n, [a / n, b / n, c / n, e / n], size=n_boot)
    delta = (draws[:, 2] - draws[:, 1]) / float(n)
    lo = float(np.quantile(delta, 0.025))
    hi = float(np.quantile(delta, 0.975))
    return {
        "n": n,
        "table": {"both": a, "u_only": b, "o_only": c, "neither": e},
        "point_mc": (c - b) / float(n),
        "mean": float(delta.mean()),
        "ci95": [lo, hi],
    }


# ---------------------------------------------------------------------------
# W48 instrument self-check (S3 · rc · high · k=1 · d=1)
# ---------------------------------------------------------------------------
def instrument_selfcheck(ds: trace_source.Dataset, n_crash_seeds: int = N_CRASH_SEEDS) -> dict:
    losses: list[int] = []
    for sid in sorted(ds.sessions):
        sess = ds.sessions[sid]
        feats = _ordered_feats(sess)
        if not feats:
            continue
        sp = sess.all_points()
        for seed in range(n_crash_seeds):
            cs = crash_model.generate_crashes(feats, "risk_conditioned", "high", seed)
            up = _to_points(crash_model.place_uniform(feats, 1, seed * 1000 + 17))
            for f in cs.y_phys:
                c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
                losses.append(loss_metric.loss_for_crash(
                    c, up, sp, loss_metric.CALIBER_SESSION_START))
    p = loss_metric.p_loss_le(losses, 1) if losses else 0.0
    delta = p - SELFCHECK_REF
    return {
        "cell": {"canvas": "S3", "mode": "risk_conditioned", "tier": "high", "k": 1, "d": 1},
        "protocol": "60 crash seeds; placement seed = seed*1000+17 (W48)",
        "n_events": len(losses),
        "p_uniform_measured": round(p, 5),
        "ref": SELFCHECK_REF,
        "delta": round(delta, 5),
        "tolerance": SELFCHECK_TOL,
        "ok": bool(abs(delta) <= SELFCHECK_TOL),
    }


# ---------------------------------------------------------------------------
# synthetic cross-check instances (DP vs brute force)
# ---------------------------------------------------------------------------
def synthetic_crosscheck_views(n: int = 24, seed: int = 20261127) -> list[oracle.SessionView]:
    rng = random.Random(seed)
    views = []
    for t in range(n):
        N = rng.randint(3, 12)
        # random strictly-increasing seqs with occasional gaps
        seqs = []
        cur = 0
        for _ in range(N):
            cur += rng.choice([1, 1, 1, 2, 3])
            seqs.append(cur)
        hs = [round(rng.uniform(0.05, 0.95), 4) for _ in range(N)]
        # split into 1..3 contiguous windows over the index axis
        n_windows = rng.randint(1, 3)
        cuts = sorted(rng.sample(range(1, N), min(n_windows - 1, N - 1))) if N > 1 else []
        bounds = [0] + cuts + [N]
        windows = [list(range(bounds[i], bounds[i + 1])) for i in range(len(bounds) - 1)]
        windows = [w for w in windows if w]
        views.append(oracle.synthetic_view("synth_%02d" % t, seqs, hs, windows))
    return views


# ---------------------------------------------------------------------------
# full-grid DP optimality hardening (N<=11 => full powerset enumeration is cheap)
# ---------------------------------------------------------------------------
def _full_grid_check(views: Sequence[oracle.SessionView]) -> dict:
    """DP vs brute force at the *actual* grid budgets for every real view."""
    max_diff_p = 0.0
    max_diff_el = 0.0
    all_match = True
    n_cases = 0
    max_c = 0
    for view in views:
        if view is None or view.n > 12:
            continue
        for k in KS:
            C = oracle.uniform_budget(view, k)
            max_c = max(max_c, C)
            for d in DS:
                dp_v, dp_sel = oracle.oracle_p_dp(view, C, d)
                bf_v, bf_sel = oracle.brute_best_p(view, C, d)
                diff_p = abs(dp_v - bf_v)
                max_diff_p = max(max_diff_p, diff_p)
                ok_p = (round(dp_v, 12) == round(bf_v, 12))
                el_v, el_sel = oracle.oracle_el_dp(view, C)
                bfe_v, bfe_sel = oracle.brute_best_el(view, C)
                diff_el = abs(el_v - bfe_v)
                max_diff_el = max(max_diff_el, diff_el)
                ok_el = (round(el_v, 12) == round(bfe_v, 12))
                all_match = all_match and ok_p and ok_el
                n_cases += 1
    return {
        "scope": "all real views x k in {1,2,3,4} x d in {1,3,6,12}; C up to %d" % max_c,
        "n_cases": n_cases,
        "max_C": max_c,
        "max_abs_diff_p": max_diff_p,
        "max_abs_diff_el": max_diff_el,
        "tolerance": oracle.MATCH_EPS,
        "all_match": bool(all_match),
    }


# ---------------------------------------------------------------------------
# RED / GREEN (flat-hazard negative control + global monotonicity)
# ---------------------------------------------------------------------------
def red_green(cells: Sequence[Mapping[str, Any]]) -> dict:
    out: dict[str, Any] = {}

    def attempt(fn):
        try:
            fn()
            return {"raised": False, "trace": "assertion held -> no raise"}
        except AssertionError:
            return {"raised": True, "trace": traceback.format_exc()}

    flat = oracle.flat_instance(n_per_window=6, n_windows=3, h=0.3)
    C = oracle.uniform_budget(flat, 1)              # == 3
    dp_val, dp_sel = oracle.oracle_p_dp(flat, C, 1)
    p_oracle = dp_val / flat.sum_h
    p_uniform = oracle.uniform_p_exact(flat, 1, 1)
    delta = p_oracle - p_uniform
    out["flat_instance"] = {
        "n_steps": flat.n, "windows": [len(w) for w in flat.windows], "h": flat.hs[0],
        "budget_C_k1": C, "d": 1,
        "p_oracle": round(p_oracle, 6), "p_uniform_exact": round(p_uniform, 6),
        "delta": round(delta, 6),
        "oracle_selection_idx": dp_sel,
    }

    def red():
        assert delta >= 0.10, (
            "RED(flat): expected Δceiling >= 0.10 on an iid flat-hazard instance to be "
            "FALSE; observed Δ=%.4f (p_oracle=%.4f, p_uniform=%.4f)"
            % (delta, p_oracle, p_uniform))

    def green_flat():
        assert delta < 0.02, (
            "GREEN(flat): Δceiling must be < 0.02 on the flat instance; observed %.4f"
            % (delta,))

    def green_mono():
        bad = [c["cell"] for c in cells
               if c["p_oracle_dp"] < c["p_uniform_exact"] - 1e-9]
        assert not bad, "GREEN(monotonicity): oracle below exact-uniform at %r" % (bad,)

    r = attempt(red)
    g1 = attempt(green_flat)
    g2 = attempt(green_mono)
    out["RED"] = r
    out["GREEN_flat"] = g1
    out["GREEN_monotonicity"] = g2
    out["pairs_ok"] = bool(r["raised"] and not g1["raised"] and not g2["raised"])
    out["mc_monotonicity_violations"] = [
        c["cell"] for c in cells if c["p_oracle_dp"] < c["p_uniform_mc"] - 1e-9]
    return out


# ---------------------------------------------------------------------------
# main run
# ---------------------------------------------------------------------------
def run(base: str, out_dir: str,
        n_place: int = N_PLACE, n_crash_seeds: int = N_CRASH_SEEDS,
        bootstrap_n: int = BOOTSTRAP_N, deadline_s: float = DEADLINE_S,
        verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("code-level deadline (%.0fs) exceeded at %s (%.1fs)"
                               % (deadline_s, stage, el))

    report: dict = {
        "experiment": "W49 leaf1 — theoretical oracle placement ceiling (v2 instrument, real traces)",
        "status": "running",
        "claim_cap": "model-conditional (declared crash model); no real-world / product / causal claim; not closed",
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "n_place": n_place,
            "placement_seeds": list(range(n_place)),
            "placement_seed_formula": "p*1000+17",
            "n_crash_seeds": n_crash_seeds,
            "crash_seeds": list(range(n_crash_seeds)),
            "crash_seed_for_place_p": "p % n_crash_seeds",
            "bootstrap_n": bootstrap_n,
            "bootstrap_seed": BS_SEED,
            "crosscheck_synth_seed": 20261127,
        },
        "grid": {"canvases": [c[0] for c in CANVASES], "tiers": list(TIERS),
                 "ks": list(KS), "ds": list(DS)},
        "bands": {"below_5pp": SIG_PP, "at_least_15pp": BIG_PP},
        "selftest_ref": SELFCHECK_REF,
        "selftest_tol": SELFCHECK_TOL,
    }

    try:
        with _Watchdog(deadline_s):
            datasets = [(name, trace_source.load_w40b(base, arm)) for name, arm in CANVASES]
            report["datasets"] = {
                name: {"trace_name": ds.name, "n_sessions": len(ds.sessions),
                       "n_working_windows": ds.n_working_windows(),
                       "n_points": len(ds.canvas_points())}
                for name, ds in datasets
            }
            check("load")

            # ---- instrument self-check (before any new conclusion) ----
            selfcheck = instrument_selfcheck(datasets[0][1], n_crash_seeds)
            report["instrument_selfcheck"] = selfcheck
            selfcheck_ok = bool(selfcheck["ok"])
            check("selfcheck")

            # ---- DP vs brute force on real + synthetic small views ----
            real_views = []
            for name, ds in datasets:
                for sid in sorted(ds.sessions):
                    for tier in ("medium", "high"):
                        v = oracle.build_view(ds.sessions[sid], tier, crash_model.hazard)
                        if v is not None:
                            real_views.append(v)
            synth_views = synthetic_crosscheck_views(24, 20261127)
            xc = oracle.crosscheck(real_views + synth_views, C_choices=(1, 2, 3),
                                   ds=(1, 3, 6, 12), max_n=12)
            report["dp_vs_bruteforce"] = xc
            # extra hardening: real views have N<=11, so full subset enumeration is
            # cheap even at the *actual* grid budgets (C up to 8).  Validate those.
            full_grid = _full_grid_check(real_views)
            report["dp_vs_bruteforce_full_grid"] = full_grid
            check("crosscheck")

            cells: list[dict] = []
            budget_table: dict[str, dict] = {}
            oracle_selection: dict[str, dict] = {}

            for name, ds in datasets:
                # features / uniform placement cache are tier-independent
                feats_cache: dict[str, list] = {}
                sp_cache: dict[str, list] = {}
                place_cache: dict[tuple, list] = {}
                for sid in sorted(ds.sessions):
                    feats = _ordered_feats(ds.sessions[sid])
                    if not feats:
                        continue
                    feats_cache[sid] = feats
                    sp_cache[sid] = ds.sessions[sid].all_points()
                    for k in KS:
                        for p in range(n_place):
                            place_cache[(sid, k, p)] = _to_points(
                                crash_model.place_uniform(feats, k, p * 1000 + 17))

                budget_table[name] = {}
                win_sizes: dict[str, list[int]] = {}
                for sid, feats in feats_cache.items():
                    sizes: dict[int, int] = {}
                    for f in feats:
                        sizes[f.window_index] = sizes.get(f.window_index, 0) + 1
                    win_sizes[sid] = list(sizes.values())
                for k in KS:
                    budget_table[name][str(k)] = {
                        "uniform_total": int(sum(min(k, sz) for sizes in win_sizes.values()
                                                 for sz in sizes)),
                    }
                check("place_cache_%s" % name)

                for tier in TIERS:
                    # per-tier views + crash truth cache
                    views: dict[str, oracle.SessionView] = {}
                    crash_cache: dict[str, dict[int, list]] = {}
                    for sid in feats_cache:
                        v = oracle.build_view(ds.sessions[sid], tier, crash_model.hazard)
                        views[sid] = v
                        crash_cache[sid] = {}
                        for seed in range(n_crash_seeds):
                            cs = crash_model.generate_crashes(
                                feats_cache[sid], "risk_conditioned", tier, seed)
                            crash_cache[sid][seed] = [
                                loss_metric.Point(f.session_id, f.window_index, f.seq,
                                                  f.bytes_logical)
                                for f in cs.y_phys]

                    for k in KS:
                        # oracle placements per (sid, d) + E[L] per sid
                        oracle_pts: dict[tuple, list] = {}
                        cov_val: dict[tuple, float] = {}
                        el_val: dict[str, float] = {}
                        el_pts: dict[str, list] = {}
                        for sid, v in views.items():
                            C = oracle.uniform_budget(v, k)
                            for d in DS:
                                val, sel = oracle.oracle_p_dp(v, C, d)
                                cov_val[(sid, d)] = val
                                oracle_pts[(sid, d)] = _to_points([v.feats[i] for i in sel])
                                oracle_selection["%s|%s|k%d|d%d"
                                                 % (name, tier, k, d)] = {
                                    sid: [v.feats[i].seq for i in sel]}
                            elv, elsel = oracle.oracle_el_dp(v, C)
                            el_val[sid] = elv
                            el_pts[sid] = _to_points([v.feats[i] for i in elsel])

                        uLs: list[int] = []
                        oLs: dict[int, list[int]] = {d: [] for d in DS}
                        for p in range(n_place):
                            cseed = p % n_crash_seeds
                            for sid, v in views.items():
                                uni = place_cache[(sid, k, p)]
                                sp = sp_cache[sid]
                                for c in crash_cache[sid][cseed]:
                                    uLs.append(loss_metric.loss_for_crash(
                                        c, uni, sp, loss_metric.CALIBER_SESSION_START))
                                    for d in DS:
                                        oLs[d].append(loss_metric.loss_for_crash(
                                            c, oracle_pts[(sid, d)], sp,
                                            loss_metric.CALIBER_SESSION_START))

                        sums_h = [v.sum_h for v in views.values()]
                        den = float(sum(sums_h))
                        el_oracle = float(sum(el_val.values())) / den if den > 0 else 0.0
                        el_uniform = float(np.mean(uLs)) if uLs else 0.0

                        for d in DS:
                            p_oracle_dp = (sum(cov_val[(sid, d)] for sid in views) / den
                                           if den > 0 else 0.0)
                            p_uniform_exact = 0.0
                            if den > 0:
                                p_uniform_exact = sum(
                                    oracle.uniform_p_exact(v, k, d) * v.sum_h
                                    for v in views.values()) / den
                            u_arr = np.asarray(uLs, dtype=np.int64)
                            o_arr = np.asarray(oLs[d], dtype=np.int64)
                            p_uniform_mc = (float(np.count_nonzero(u_arr <= d)) / u_arr.size
                                            if u_arr.size else 0.0)
                            p_oracle_mc = (float(np.count_nonzero(o_arr <= d)) / o_arr.size
                                           if o_arr.size else 0.0)
                            boot = boot_delta_ci(uLs, oLs[d], d, bootstrap_n, BS_SEED)
                            cell_key = "%s|%s|k%d|d%d" % (name, tier, k, d)
                            cell = {
                                "cell": cell_key,
                                "canvas": name, "tier": tier, "k": k, "d": d,
                                "budget_C_per_session": {
                                    sid: oracle.uniform_budget(v, k) for sid, v in views.items()},
                                "n_events": int(u_arr.size),
                                "p_oracle_dp": round(p_oracle_dp, 6),
                                "p_uniform_exact": round(p_uniform_exact, 6),
                                "p_uniform_mc": round(p_uniform_mc, 6),
                                "p_oracle_mc": round(p_oracle_mc, 6),
                                "delta_point": round(p_oracle_dp - p_uniform_mc, 6),
                                "delta_exact": round(p_oracle_dp - p_uniform_exact, 6),
                                "delta_mc": round(p_oracle_mc - p_uniform_mc, 6),
                                "bootstrap": boot,
                                "el_oracle": round(el_oracle, 6),
                                "el_uniform_mc": round(el_uniform, 6),
                                "el_gap_uniform_minus_oracle": round(el_uniform - el_oracle, 6),
                            }
                            if not selfcheck_ok:
                                cell["status"] = "UNDECIDABLE"
                                cell["reason"] = "instrument_selfcheck_failed"
                            else:
                                cell["status"] = "OK"
                            cells.append(cell)
                    check("cells_%s_%s" % (name, tier))
                    if verbose:
                        print("[w49] cells done %s %s (%.1fs)"
                              % (name, tier, time.monotonic() - t0), flush=True)

            report["cells"] = cells
            report["oracle_selection_seq_by_cell"] = oracle_selection

            by_point = sorted(cells, key=lambda c: c["delta_point"], reverse=True)
            by_exact = sorted(cells, key=lambda c: c["delta_exact"], reverse=True)
            top_point = by_point[0] if by_point else None
            top_exact = by_exact[0] if by_exact else None
            ge15 = [c for c in cells if c["delta_point"] >= BIG_PP]
            report["overall"] = {
                "max_delta_point": ({
                    "delta": top_point["delta_point"], "cell": top_point["cell"],
                    "p_oracle_dp": top_point["p_oracle_dp"],
                    "p_uniform_mc": top_point["p_uniform_mc"],
                    "p_uniform_exact": top_point["p_uniform_exact"],
                } if top_point else None),
                "max_delta_exact": ({
                    "delta": top_exact["delta_exact"], "cell": top_exact["cell"],
                    "p_oracle_dp": top_exact["p_oracle_dp"],
                    "p_uniform_exact": top_exact["p_uniform_exact"],
                } if top_exact else None),
                "all_cells_below_5pp": all(c["delta_point"] < SIG_PP for c in cells),
                "cells_at_least_15pp": [
                    {"cell": c["cell"], "delta_point": c["delta_point"],
                     "delta_exact": c["delta_exact"], "ci95": c["bootstrap"]["ci95"]}
                    for c in ge15],
                "n_cells": len(cells),
                "n_cells_at_least_5pp": sum(1 for c in cells if c["delta_point"] >= SIG_PP),
                "max_el_gap": max(
                    ({"cell": c["cell"],
                      "el_uniform_minus_oracle": c["el_gap_uniform_minus_oracle"],
                      "el_oracle": c["el_oracle"], "el_uniform": c["el_uniform_mc"]}
                     for c in cells), key=lambda x: x["el_uniform_minus_oracle"],
                    default=None),
            }

            report["red_green"] = red_green(cells)
            check("red_green")

            report["status"] = "completed"

    except (TimeoutError, KeyboardInterrupt) as e:
        report["status"] = "BLOCKED_OR_TIMEOUT"
        report["error"] = "%s: %s" % (type(e).__name__, e)
    except Exception as e:  # noqa: BLE001
        report["status"] = "ERROR"
        report["error"] = "%s: %s" % (type(e).__name__, e)
        report["traceback"] = traceback.format_exc()
    finally:
        report["elapsed_s"] = round(time.monotonic() - t0, 3)
        report["deadline_s"] = deadline_s
        report["wall_ok"] = bool(time.monotonic() - t0 <= deadline_s)
        _finalize(report, out_dir)
    return report


# ---------------------------------------------------------------------------
# finalize: JSON + SUMMARY.md + RED.log / GREEN.log
# ---------------------------------------------------------------------------
def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w49_ceiling_results.json"), report)

    ov = report.get("overall") or {}
    sc = report.get("instrument_selfcheck") or {}
    xc = report.get("dp_vs_bruteforce") or {}
    rg = report.get("red_green") or {}

    lines: list[str] = []
    lines.append("# W49 leaf1 — 等密度 oracle 放置上限 Δceiling — summary")
    lines.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
                 % (report.get("status"), report.get("elapsed_s"),
                    report.get("wall_ok"), report.get("claim_cap")))
    lines.append("")
    lines.append("## 器械自检（W48 口径 S3·rc·high·k1·d1）")
    lines.append("- measured=%s ref=%.4f delta=%s tol=±%.2f ok=**%s** (n=%s)"
                 % (sc.get("p_uniform_measured"), SELFCHECK_REF, sc.get("delta"),
                    SELFCHECK_TOL, sc.get("ok"), sc.get("n_events")))
    lines.append("")
    lines.append("## DP = 暴力（最优性自证）")
    lines.append("- cases=%s max|ΔP|=%.3e max|ΔE[L]|=%.3e all_match=**%s** (tol=%.0e)"
                 % (xc.get("n_cases"), xc.get("max_abs_diff_p", -1),
                    xc.get("max_abs_diff_el", -1), xc.get("all_match"),
                    xc.get("tolerance", oracle.MATCH_EPS)))
    fg = report.get("dp_vs_bruteforce_full_grid") or {}
    if fg:
        lines.append("- 全网格（%s）：cases=%s max|ΔP|=%.3e max|ΔE[L]|=%.3e all_match=**%s**"
                     % (fg.get("scope"), fg.get("n_cases"), fg.get("max_abs_diff_p", -1),
                        fg.get("max_abs_diff_el", -1), fg.get("all_match")))
    lines.append("")
    md = ov.get("max_delta_point")
    if md:
        lines.append("## 最大 Δceiling（点估计 = P_oracle_dp − P_uniform_mc）")
        lines.append("- **%+.4f** @ %s  (P_oracle=%.4f, P_uniform_mc=%.4f, P_uniform_exact=%.4f)"
                     % (md["delta"], md["cell"], md["p_oracle_dp"],
                        md["p_uniform_mc"], md["p_uniform_exact"]))
    me = ov.get("max_delta_exact")
    if me:
        lines.append("- (exact uniform 版) **%+.4f** @ %s (P_oracle=%.4f, P_uniform_exact=%.4f)"
                     % (me["delta"], me["cell"], me["p_oracle_dp"], me["p_uniform_exact"]))
    lines.append("- 全档全格均 <5pp：**%s**" % ov.get("all_cells_below_5pp"))
    lines.append("- ≥5pp 格数：%s / %s" % (ov.get("n_cells_at_least_5pp"), ov.get("n_cells")))
    ge15 = ov.get("cells_at_least_15pp") or []
    if ge15:
        lines.append("- ≥15pp 格：")
        for c in ge15:
            lines.append("  - %s Δpoint=%+.4f Δexact=%+.4f CI=[%+.4f,%+.4f]"
                         % (c["cell"], c["delta_point"], c["delta_exact"],
                            c["ci95"][0], c["ci95"][1]))
    else:
        lines.append("- ≥15pp 格：无")
    mg = ov.get("max_el_gap")
    if mg:
        lines.append("")
        lines.append("## E[L] oracle 下界 vs uniform（差距最大格）")
        lines.append("- %s : E[L]_uniform − E[L]_oracle = %.4f (uniform=%.4f, oracle=%.4f)"
                     % (mg["cell"], mg["el_uniform_minus_oracle"],
                        mg["el_uniform"], mg["el_oracle"]))
    lines.append("")
    lines.append("## 红先证（RED 必抛 / GREEN 必过）")
    fi = rg.get("flat_instance") or {}
    lines.append("- flat 实例：n=%s windows=%s h=%s C=%s d=%s → P_oracle=%.4f P_uniform=%.4f Δ=%.4f"
                 % (fi.get("n_steps"), fi.get("windows"), fi.get("h"),
                    fi.get("budget_C_k1"), fi.get("d"), fi.get("p_oracle", 0),
                    fi.get("p_uniform_exact", 0), fi.get("delta", 0)))
    lines.append("- RED(Δ≥0.10) raised=**%s**；GREEN(Δ<0.02) passed=**%s**；"
                 "GREEN(全格 oracle≥uniform_exact) passed=**%s**；pairs_ok=**%s**"
                 % (rg.get("RED", {}).get("raised"), not rg.get("GREEN_flat", {}).get("raised"),
                    not rg.get("GREEN_monotonicity", {}).get("raised"), rg.get("pairs_ok")))
    mc_bad = rg.get("mc_monotonicity_violations") or []
    if mc_bad:
        lines.append("- 备注：MC uniform 抽样噪声使下列格 p_oracle_dp 略低于 p_uniform_mc（<1e-9 级校验以 exact 为准）：%s"
                     % (mc_bad,))
    lines.append("")
    lines.append("## 诚实边界")
    lines.append("- model-conditional：受声明崩溃模型（risk_conditioned hazard）约束；不推真实世界/不宣称因果/不宣称产品可用/不宣称闭合。")
    lines.append("- 真实画布极小（S3：3 会话/10 工作窗/19 点；S2k3：2 会话/7 工作窗/11 点），统计分辨率有限；S2k3 为辅助画布。")
    lines.append("- P_uniform 点估计用 MC（%d placement × 崩溃种子 p%%%d）；另给 exact 放置期望作对照；Δ 的 bootstrap CI 为事件级配对重采样。"
                 % (report.get("seeds_fixed", {}).get("n_place"),
                    report.get("seeds_fixed", {}).get("n_crash_seeds")))
    lines.append("- oracle 是上界：任何 observable-only 放置（含 q-hat）的 P(L≤d) 不会系统性超过 P_oracle。")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8") as fh:
        fh.write("=== RED: flat iid hazard instance, assert Δceiling >= 0.10 (MUST raise) ===\n")
        fh.write((rg.get("RED") or {}).get("trace", "n/a") + "\n")
    with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8") as fh:
        fh.write("=== GREEN(flat): assert Δceiling < 0.02 (MUST pass) ===\n")
        fh.write((rg.get("GREEN_flat") or {}).get("trace", "n/a") + "\n")
        fh.write("\n=== GREEN(monotonicity): all cells P_oracle >= P_uniform_exact - 1e-9 ===\n")
        fh.write((rg.get("GREEN_monotonicity") or {}).get("trace", "n/a") + "\n")


# ---------------------------------------------------------------------------
# standalone entry
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    import argparse

    ap = argparse.ArgumentParser(description="W49 leaf1 placement-ceiling run")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--place", type=int, default=N_PLACE)
    ap.add_argument("--crash-seeds", type=int, default=N_CRASH_SEEDS)
    ap.add_argument("--boot", type=int, default=BOOTSTRAP_N)
    ap.add_argument("--deadline-s", type=float, default=DEADLINE_S)
    args = ap.parse_args(argv)

    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38",
                                "f38b_w49_ceiling_%s" % tag)

    rep = run(args.base, args.out, n_place=args.place,
              n_crash_seeds=args.crash_seeds, bootstrap_n=args.boot,
              deadline_s=args.deadline_s)
    ov = rep.get("overall") or {}
    md = ov.get("max_delta_point") or {}
    print("[w49] status=%s elapsed=%.1fs selfcheck_ok=%s dp==brute=%s maxΔ=%s @ %s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1),
             (rep.get("instrument_selfcheck") or {}).get("ok"),
             (rep.get("dp_vs_bruteforce") or {}).get("all_match"),
             md.get("delta"), md.get("cell"), args.out))
    return 0 if rep.get("status") == "completed" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        print("INTERNAL_ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
