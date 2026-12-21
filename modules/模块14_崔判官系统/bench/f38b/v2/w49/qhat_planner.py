#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W49 leaf 1b — does q-hat-as-truth feed into the SAME optimal placement DP
capture the oracle ceiling ``Δceiling``?

Only question
-------------
W49 leaf 1 measured the oracle ceiling ``Δceiling = P_A - P_C`` (``P_A`` = optimal
placement using the *true* hazard ``h_i``; ``P_C`` = uniform-k) on the real f38-b
traces: ~+18..+24pp at the ``k=1, d=1`` medium/high cells.  W48's q-hat *ranking*
heuristic only recovered ~+2pp.  Here we ask: if we feed ``q̂`` into the **same
optimal placement DP** as if it were the true hazard (``q̂ -> planner``), how much
of ``Δceiling`` does it capture?

    A = oracle DP with ``h_true``            -> P_A  (ceiling)
    B = oracle DP with ``h_qhat``            -> P_B  (evaluated with ``h_true``)
    C = uniform-k                            -> P_C  (exact placement expectation)

    Δceiling   = P_A - P_C
    captured_abs = P_B - P_C
    captured_frac = captured_abs / Δceiling   (defined only when Δceiling >= 0.02)

All ``P`` values are the *expected event-level guarantee* under the declared crash
model, ``P(L<=d) = sum_i h_i * 1[dist_i <= d] / sum_i h_i`` -- exactly the leaf-1
objective.  ``P_A`` / ``P_C`` are cross-checked against leaf-1's result JSON.

Protocol (frozen with W48 / W49 group contract)
-----------------------------------------------
* q-hat: ``fit_calibration(load_w15_pooled(base,"S2"), "W15S2")``; predict with the
  *same* canvas tags W48 used (``W40bS3`` / ``W40bS2k3``), tier-blind;
* budget ``C = budget_count(feats,k) = sum_w min(k,|w|)`` per session;
* grid: canvas in {S3,S2k3}; tier in {low,medium,high}; k in {1,2,3,4}; d in {1,3,6,12};
* placement / crash truth: ``crash_model``; ``CALIBER_SESSION_START``.

Same-strategy-class control: the W48 near-neighbour ranking heuristics
``qa_floor1`` / ``qa_global`` (via ``place_q``) are evaluated under the *same*
expected-coverage functional (plus their W48-style Monte-Carlo ``P(L<=d)`` at the
key cells) so we can separate "swap the planner" from "swap the ranking".

Red-first (two-run): RED asserts the captured fraction is >= 100% (impossible,
must raise); GREEN asserts (i) the q-hat planner is never systematically below
uniform and (ii) the oracle stays an upper bound (``P_A >= P_B``).

Offline only.  Code-level deadline <= 280 s (watchdog); seeds written to JSON.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import os
import sys
import threading
import time
import traceback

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
from modules.模块14_崔判官系统.bench.f38b.v2.w48 import equal_budget as eb  # noqa: E402

# ---------------------------------------------------------------------------
# frozen protocol constants
# ---------------------------------------------------------------------------
BASE = os.path.join(WORKSPACE, "evidence", "tasks", "f38")
LEAF1_DIR = os.path.join(BASE, "f38b_w49_ceiling_20261127T075729Z")

TIERS = ("low", "medium", "high")
KS = (1, 2, 3, 4)
DS = (1, 3, 6, 12)
CANVASES = (("S3", "S3", "W40bS3"), ("S2k3", "S2k3", "W40bS2k3"))

CALIB_ARM = "S2"
CALIB_TAG = "W15S2"

DELTA_MIN = 0.02       # below this the captured fraction is n/a (unstable)
BIG = 0.15             # >=15pp = "placement has room" band
N_BOOT = 2000
N_PERM = 40
BS_SEED = 20261127
N_CRASH_SEEDS = 60
DEADLINE_S = 280.0

# W48 main-MC reference at S3 risk_conditioned|high|k1|d1 (instrument alignment)
W48_QA_REF = {"qa_floor1": 0.6007, "qa_global": 0.5302}
W48_QA_TOL = 0.03

# RED key cell (must have captured_frac << 1)
RED_CELL = "S3|medium|k1|d1"

QA_VARIANTS = ("qa_floor1", "qa_global")


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _to_points(feats) -> list[loss_metric.Point]:
    return [loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
            for f in feats]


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


def _indicator(seqs, seq0, sel_idx, d):
    """Per-step ``1[seq_i - seq_prev(i) <= d]`` for a concrete placement."""
    n = len(seqs)
    out = [0.0] * n
    sel = sorted(set(int(i) for i in sel_idx))
    p = 0
    prev = seq0
    m = len(sel)
    for i in range(n):
        while p < m and sel[p] < i:
            s = seqs[sel[p]]
            if s > prev:
                prev = s
            p += 1
        if seqs[i] - prev <= d:
            out[i] = 1.0
    return out


def uniform_expected_step(seqs, seq0, windows, k, d):
    """Exact ``E_placement[indicator_i]`` over ``place_uniform``'s outcome law.

    Returns ``(p_step, n_placements)`` where ``p_step[i]`` is the probability that
    step ``i`` is protected by a uniformly random k-per-window placement.
    """
    n = len(seqs)
    acc = [0.0] * n
    cnt = 0
    for sel in oracle.enumerate_uniform_placements(windows, k):
        ind = _indicator(seqs, seq0, sel, d)
        for i in range(n):
            acc[i] += ind[i]
        cnt += 1
    if cnt == 0:
        return [0.0] * n, 0
    return [a / float(cnt) for a in acc], cnt


def _pearson(a, b) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.size < 2 or a.std() <= 0 or b.std() <= 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def boot_captured_step(h, iA, iB, pC, n_boot=N_BOOT, seed=BS_SEED) -> dict:
    """Step-level bootstrap CI of the captured fraction + captured_abs.

    The ratio-of-differences blows up when a resample's ``Δceiling`` is near zero,
    so we report (a) a CI conditional on the same stability domain as the point
    estimate (``Δceiling >= DELTA_MIN``) and (b) the *unconditional* CI for
    transparency, plus the stable CI of ``captured_abs = P_B - P_C`` itself.
    """
    h = np.asarray(h, dtype=float)
    iA = np.asarray(iA, dtype=float)
    iB = np.asarray(iB, dtype=float)
    pC = np.asarray(pC, dtype=float)
    n = h.size
    if n == 0:
        return {"n_steps": 0, "ci95": None, "ci95_uncond": None,
                "captured_abs_ci95": None, "frac_below_half": None}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    H = h[idx].sum(axis=1)
    PA = (h[idx] * iA[idx]).sum(axis=1) / H
    PB = (h[idx] * iB[idx]).sum(axis=1) / H
    PC = (h[idx] * pC[idx]).sum(axis=1) / H
    dc = PA - PC
    cabs = PB - PC
    with np.errstate(divide="ignore", invalid="ignore"):
        frac = cabs / dc
    stable = np.isfinite(frac) & (dc >= DELTA_MIN)
    f_st = frac[stable]
    f_all = frac[np.isfinite(frac)]
    a_ok = np.isfinite(cabs)
    return {
        "n_steps": int(n),
        "ci95": ([float(np.quantile(f_st, 0.025)), float(np.quantile(f_st, 0.975))]
                 if f_st.size else None),
        "median_stable": (float(np.median(f_st)) if f_st.size else None),
        "frac_below_half": (float(np.mean(f_st < 0.5)) if f_st.size else None),
        "n_boot_stable": int(f_st.size),
        "ci95_uncond": ([float(np.quantile(f_all, 0.025)),
                         float(np.quantile(f_all, 0.975))] if f_all.size else None),
        "captured_abs_ci95": ([float(np.quantile(cabs[a_ok], 0.025)),
                               float(np.quantile(cabs[a_ok], 0.975))]
                              if a_ok.any() else None),
    }


def boot_captured_session(sess_rows, n_boot=N_BOOT, seed=BS_SEED) -> dict:
    """Session-level bootstrap CI (coarse; only n_sessions units)."""
    m = len(sess_rows)
    if m == 0:
        return {"n_sessions": 0, "ci95": None, "distinct_values": []}
    H = np.array([r["sum_h"] for r in sess_rows], dtype=float)
    nA = np.array([r["covA"] for r in sess_rows], dtype=float)
    nB = np.array([r["covB"] for r in sess_rows], dtype=float)
    nC = np.array([r["covC"] for r in sess_rows], dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, m, size=(n_boot, m))
    Hs = H[idx].sum(axis=1)
    PA = nA[idx].sum(axis=1) / Hs
    PB = nB[idx].sum(axis=1) / Hs
    PC = nC[idx].sum(axis=1) / Hs
    dc = PA - PC
    with np.errstate(divide="ignore", invalid="ignore"):
        cp = (PB - PC) / dc
    cp = cp[np.isfinite(cp)]
    if cp.size == 0:
        return {"n_sessions": int(m), "ci95": None, "distinct_values": []}
    return {
        "n_sessions": int(m),
        "ci95": [float(np.quantile(cp, 0.025)), float(np.quantile(cp, 0.975))],
        "median": float(np.median(cp)),
        "distinct_values": sorted({round(float(v), 6) for v in cp})[:20],
    }


# ---------------------------------------------------------------------------
# Monte-Carlo P(L<=d) (W48-comparable) for a concrete deterministic placement
# ---------------------------------------------------------------------------
def mc_p_le(feats_raw, sp, placed_feats, tier, d, n_seeds=N_CRASH_SEEDS) -> dict:
    pts = _to_points(placed_feats)
    losses: list[int] = []
    for seed in range(n_seeds):
        cs = crash_model.generate_crashes(feats_raw, "risk_conditioned", tier, seed)
        for f in cs.y_phys:
            c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
            losses.append(loss_metric.loss_for_crash(
                c, pts, sp, loss_metric.CALIBER_SESSION_START))
    if not losses:
        return {"n_events": 0, "p_le": 0.0}
    return {"n_events": len(losses), "p_le": float(loss_metric.p_loss_le(losses, d))}


# ---------------------------------------------------------------------------
# main run
# ---------------------------------------------------------------------------
def run(base: str, out_dir: str, deadline_s: float = DEADLINE_S,
        verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        if time.monotonic() - t0 > deadline_s:
            raise TimeoutError("code-level deadline (%.0fs) exceeded at %s (%.1fs)"
                               % (deadline_s, stage, time.monotonic() - t0))

    report: dict = {
        "experiment": "W49 leaf1b — q-hat fed into the optimal placement DP (capture of Δceiling)",
        "status": "running",
        "claim_cap": ("model-conditional (declared crash model); no real-world / product / "
                      "causal claim; not closed"),
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "n_boot": N_BOOT, "bootstrap_seed": BS_SEED,
            "n_crash_seeds": N_CRASH_SEEDS,
            "crash_seeds": list(range(N_CRASH_SEEDS)),
            "calib_arm": CALIB_ARM, "calib_tag": CALIB_TAG,
            "predict_tags": {name: tag for name, _, tag in CANVASES},
        },
        "thresholds": {"delta_min": DELTA_MIN, "big_pp": BIG},
        "grid": {"canvases": [c[0] for c in CANVASES], "tiers": list(TIERS),
                 "ks": list(KS), "ds": list(DS)},
    }

    try:
        with _Watchdog(deadline_s):
            # ---- q-hat calibration (W15 pooled S2), tier-blind ----
            calib = trace_source.load_w15_pooled(base, arm=CALIB_ARM)
            model, calib_diag = eb.fit_calibration(calib, CALIB_TAG)
            report["qhat_calibration"] = calib_diag
            check("calibration")

            # ---- load canvases + per-session features / q-hat / placements ----
            datasets = [(name, trace_source.load_w40b(base, arm), tag)
                        for name, arm, tag in CANVASES]
            report["datasets"] = {}
            sess_store: dict[str, dict] = {}
            for name, ds, tag in datasets:
                report["datasets"][name] = {
                    "trace_name": ds.name, "n_sessions": len(ds.sessions),
                    "n_working_windows": ds.n_working_windows(),
                    "n_points": len(ds.canvas_points())}
                store = {}
                for sid in sorted(ds.sessions):
                    sess = ds.sessions[sid]
                    feats_raw = sess.features()
                    if not feats_raw:
                        continue
                    q_raw = eb.predict_session_q(model, feats_raw, tag)
                    feats_sorted = sorted(feats_raw, key=lambda f: (f.seq, f.window_index))
                    q_of = {(f.window_index, f.seq): float(q_raw[i])
                            for i, f in enumerate(feats_raw)}
                    q_sorted = [q_of[(f.window_index, f.seq)] for f in feats_sorted]
                    key2idx = {(f.window_index, f.seq): i
                               for i, f in enumerate(feats_sorted)}
                    store[sid] = {
                        "feats_raw": feats_raw, "feats_sorted": feats_sorted,
                        "q_sorted": q_sorted, "key2idx": key2idx,
                        "sp": sess.all_points(), "sess": sess,
                    }
                sess_store[name] = store
            check("load+qhat")

            # ---- same-strategy-class control: qa_floor1 / qa_global placements ----
            qa_place: dict[tuple, list] = {}   # (canvas, sid, k, variant) -> placed feats_raw
            for name, ds, tag in datasets:
                for sid, info in sess_store[name].items():
                    feats_raw = info["feats_raw"]
                    q_raw = eb.predict_session_q(model, feats_raw, tag)
                    for k in KS:
                        C = eb.budget_count(feats_raw, k)
                        for variant in QA_VARIANTS:
                            qa_place[(name, sid, k, variant)] = eb.place_q(
                                feats_raw, q_raw, C, variant.split("_")[1])
            check("qa_placements")

            # ---- uniform exact per-step expectation cache (tier independent) ----
            # Also cache the *structural* and *shuffled-q* DP selections: both are
            # tier independent (they depend only on seqs/windows + q ordering), so
            # we can isolate "free placement" from "q-hat ordering" exactly.
            pC_cache: dict[tuple, list] = {}
            struct_sel: dict[tuple, list] = {}
            shuf_sels: dict[tuple, list] = {}
            for name, ds, tag in datasets:
                for sid, info in sess_store[name].items():
                    v = oracle.build_view(info["sess"], "medium", crash_model.hazard)
                    if v is None:
                        continue
                    info["view_medium_seqs"] = v.seqs
                    n = v.n
                    vc = oracle.synthetic_view(v.session_id, v.seqs, [1.0] * n, v.windows)
                    q_arr = np.asarray(info["q_sorted"], dtype=float)
                    for k in KS:
                        C = oracle.uniform_budget(v, k)
                        for d in DS:
                            pstep, cnt = uniform_expected_step(v.seqs, v.seq0,
                                                               v.windows, k, d)
                            pC_cache[(name, sid, k, d)] = pstep
                            _, selc = oracle.oracle_p_dp(vc, C, d)
                            struct_sel[(name, sid, k, d)] = selc
                            if n > 1:
                                rng = np.random.default_rng(
                                    eb._stable_seed("shuf", name, sid, k, d) % (2 ** 32))
                                sels = []
                                for _ in range(N_PERM):
                                    qp = q_arr[rng.permutation(n)]
                                    vp = oracle.synthetic_view(v.session_id, v.seqs,
                                                               qp, v.windows)
                                    _, sp_ = oracle.oracle_p_dp(vp, C, d)
                                    sels.append(sp_)
                                shuf_sels[(name, sid, k, d)] = sels
                            else:
                                shuf_sels[(name, sid, k, d)] = []
            check("uniform_expected")

            # ---- main grid: A / B / C + captured fractions ----
            cells: list[dict] = []
            arrays_map: dict[str, dict] = {}
            views_store: dict[tuple, dict] = {}
            qcorr: dict[str, dict] = {}
            for name, ds, tag in datasets:
                store = sess_store[name]
                for tier in TIERS:
                    # build true views + q-view per session
                    vtrue: dict[str, oracle.SessionView] = {}
                    vq: dict[str, oracle.SessionView] = {}
                    hdiag = {}
                    for sid, info in store.items():
                        v = oracle.build_view(info["sess"], tier, crash_model.hazard)
                        if v is None:
                            continue
                        vtrue[sid] = v
                        vq[sid] = oracle.synthetic_view(v.session_id, v.seqs,
                                                        info["q_sorted"], v.windows)
                        hdiag[sid] = {
                            "pearson_q_h": _pearson(info["q_sorted"], v.hs),
                            "h_min": min(v.hs), "h_max": max(v.hs),
                        }
                    qcorr["%s|%s" % (name, tier)] = hdiag
                    views_store[(name, tier)] = {
                        sid: {"true": vtrue[sid], "q": vq[sid]} for sid in vtrue}

                    for k in KS:
                        for d in DS:
                            rows = []
                            h_all, iA_all, iB_all, pC_all = [], [], [], []
                            for sid, v in vtrue.items():
                                C = oracle.uniform_budget(v, k)
                                covA_dp, selA = oracle.oracle_p_dp(v, C, d)
                                indA = _indicator(v.seqs, v.seq0, selA, d)
                                covA = float(sum(a * b for a, b in zip(v.hs, indA)))
                                if abs(covA - covA_dp) > 1e-9:
                                    raise AssertionError(
                                        "covA mismatch %s %s k%d d%d hA=%.12f dp=%.12f"
                                        % (name, sid, k, d, covA, covA_dp))
                                _, selB = oracle.oracle_p_dp(vq[sid], C, d)
                                indB = _indicator(v.seqs, v.seq0, selB, d)
                                covB = float(sum(a * b for a, b in zip(v.hs, indB)))
                                pstep = pC_cache[(name, sid, k, d)]
                                # covC = sum_i h_i * p_i  (exact uniform expectation)
                                covC = float(sum(h * p for h, p in zip(v.hs, pstep)))
                                # structural control: free placement DP with a
                                # constant weight (maximises covered count, no q signal)
                                indS = _indicator(v.seqs, v.seq0,
                                                  struct_sel[(name, sid, k, d)], d)
                                covS = float(sum(a * b for a, b in zip(v.hs, indS)))
                                # ordering-null control: shuffled q-hat weights
                                sels = shuf_sels[(name, sid, k, d)]
                                if sels:
                                    covSh_list = [
                                        float(sum(a * b for a, b in zip(
                                            v.hs, _indicator(v.seqs, v.seq0, s_, d))))
                                        for s_ in sels]
                                    covSh = float(np.mean(covSh_list))
                                else:
                                    covSh = covS
                                rows.append({"sid": sid, "sum_h": v.sum_h,
                                             "covA": covA, "covB": covB, "covC": covC,
                                             "covS": covS, "covSh": covSh,
                                             "C": C})
                                h_all.extend(v.hs)
                                iA_all.extend(indA)
                                iB_all.extend(indB)
                                pC_all.extend(pstep)
                            den = float(sum(r["sum_h"] for r in rows)) if rows else 0.0
                            if den <= 0:
                                continue
                            PA = sum(r["covA"] for r in rows) / den
                            PB = sum(r["covB"] for r in rows) / den
                            PC = sum(r["covC"] for r in rows) / den
                            PS = sum(r["covS"] for r in rows) / den
                            PSh = sum(r["covSh"] for r in rows) / den
                            dceil = PA - PC
                            cabs = PB - PC
                            cfrac = (cabs / dceil) if dceil >= DELTA_MIN else None
                            struct_frac = ((PS - PC) / dceil) if dceil >= DELTA_MIN else None
                            order_frac = ((PB - PS) / dceil) if dceil >= DELTA_MIN else None
                            ckey = "%s|%s|k%d|d%d" % (name, tier, k, d)
                            cells.append({
                                "cell": ckey, "canvas": name, "tier": tier,
                                "k": k, "d": d,
                                "budget_C_per_session": {r["sid"]: r["C"] for r in rows},
                                "n_sessions": len(rows),
                                "n_steps": len(h_all),
                                "p_oracle_A": round(PA, 6),
                                "p_qhat_planner_B": round(PB, 6),
                                "p_uniform_C": round(PC, 6),
                                "p_struct_const": round(PS, 6),
                                "p_shuffled_q": round(PSh, 6),
                                "delta_ceiling": round(dceil, 6),
                                "captured_abs": round(cabs, 6),
                                "captured_frac": (None if cfrac is None else round(cfrac, 6)),
                                "structural_frac": (None if struct_frac is None
                                                    else round(struct_frac, 6)),
                                "qhat_order_frac": (None if order_frac is None
                                                    else round(order_frac, 6)),
                                "stable": bool(cfrac is not None),
                            })
                            arrays_map[ckey] = {
                                "h": h_all, "iA": iA_all, "iB": iB_all, "pC": pC_all,
                                "sess_rows": rows,
                            }
                    check("cells_%s_%s" % (name, tier))
                    if verbose:
                        print("[qplanner] %s %s done (%.1fs)"
                              % (name, tier, time.monotonic() - t0), flush=True)

            report["sigma_h_corr"] = qcorr
            report["cells"] = cells

            # ---- full-grid distribution over stable cells ----
            stable = [c for c in cells if c["stable"]]
            fracs = [c["captured_frac"] for c in stable]
            report["captured_frac_distribution"] = {
                "n_cells_total": len(cells),
                "n_cells_stable": len(stable),
                "median": float(np.median(fracs)) if fracs else None,
                "mean": float(np.mean(fracs)) if fracs else None,
                "min": float(min(fracs)) if fracs else None,
                "max": float(max(fracs)) if fracs else None,
                "per_cell": [{"cell": c["cell"], "delta_ceiling": c["delta_ceiling"],
                              "captured_frac": c["captured_frac"]} for c in stable],
            }

            # ---- key band (Δceiling >= 15pp): captured_abs / frac + bootstrap CI ----
            key = [c for c in cells if c["delta_ceiling"] >= BIG]
            key_out = []
            for c in key:
                ck = c["cell"]
                am = arrays_map[ck]
                bstep = boot_captured_step(am["h"], am["iA"], am["iB"], am["pC"])
                bses = boot_captured_session(am["sess_rows"])
                key_out.append({
                    "cell": ck,
                    "delta_ceiling": c["delta_ceiling"],
                    "captured_abs": c["captured_abs"],
                    "captured_frac": c["captured_frac"],
                    "structural_frac": c["structural_frac"],
                    "qhat_order_frac": c["qhat_order_frac"],
                    "p_oracle_A": c["p_oracle_A"],
                    "p_qhat_planner_B": c["p_qhat_planner_B"],
                    "p_uniform_C": c["p_uniform_C"],
                    "p_struct_const": c["p_struct_const"],
                    "p_shuffled_q": c["p_shuffled_q"],
                    "boot_step": bstep,
                    "boot_session": bses,
                })
            report["key_cells_delta_ge_15pp"] = key_out
            kf = [x["captured_frac"] for x in key_out if x["captured_frac"] is not None]
            ksf = [x["structural_frac"] for x in key_out
                   if x["structural_frac"] is not None]
            kof = [x["qhat_order_frac"] for x in key_out
                   if x["qhat_order_frac"] is not None]
            report["key_band_captured_frac_summary"] = {
                "n_key_cells": len(key_out),
                "median": float(np.median(kf)) if kf else None,
                "mean": float(np.mean(kf)) if kf else None,
                "min": float(min(kf)) if kf else None,
                "max": float(max(kf)) if kf else None,
                "structural_median": float(np.median(ksf)) if ksf else None,
                "qhat_order_median": float(np.median(kof)) if kof else None,
                "qhat_order_mean": float(np.mean(kof)) if kof else None,
            }
            check("key_band")

            # ---- same-strategy-class control: qa_floor1 / qa_global + MC ----
            qa_out = []
            for c in key:
                name, tier, k, d = c["canvas"], c["tier"], c["k"], c["d"]
                store = sess_store[name]
                vs = views_store[(name, tier)]
                per_variant = {}
                for variant in QA_VARIANTS:
                    covs, sums, a_covs, b_covs, c_covs = [], [], [], [], []
                    mc_losses = []
                    for sid, info in store.items():
                        v = vs[sid]["true"]
                        vq_sid = vs[sid]["q"]
                        placed = qa_place[(name, sid, k, variant)]
                        sel_idx = [info["key2idx"][(f.window_index, f.seq)] for f in placed]
                        ind = _indicator(v.seqs, v.seq0, sel_idx, d)
                        covs.append(float(sum(a * b for a, b in zip(v.hs, ind))))
                        sums.append(v.sum_h)
                        # same-harness A/B/C for this cell
                        C = oracle.uniform_budget(v, k)
                        _, selA = oracle.oracle_p_dp(v, C, d)
                        _, selB = oracle.oracle_p_dp(vq_sid, C, d)
                        a_covs.append(float(sum(h * i for h, i in
                                               zip(v.hs, _indicator(v.seqs, v.seq0, selA, d)))))
                        b_covs.append(float(sum(h * i for h, i in
                                               zip(v.hs, _indicator(v.seqs, v.seq0, selB, d)))))
                        c_covs.append(float(sum(h * p for h, p in
                                               zip(v.hs, pC_cache[(name, sid, k, d)]))))
                        mc_losses.extend(
                            _mc_losses(info["feats_raw"], info["sp"], placed, tier))
                    den = float(sum(sums))
                    P_v = sum(covs) / den if den else 0.0
                    PA = sum(a_covs) / den if den else 0.0
                    PB = sum(b_covs) / den if den else 0.0
                    PC = sum(c_covs) / den if den else 0.0
                    dceil = PA - PC
                    cfrac = ((P_v - PC) / dceil) if dceil >= DELTA_MIN else None
                    mc_p = (float(loss_metric.p_loss_le(mc_losses, d))
                            if mc_losses else 0.0)
                    per_variant[variant] = {
                        "p_expected_coverage": round(P_v, 6),
                        "captured_frac": (None if cfrac is None else round(cfrac, 6)),
                        "p_le_mc_60seeds": round(mc_p, 6),
                        "n_mc_events": len(mc_losses),
                    }
                qa_out.append({
                    "cell": c["cell"],
                    "delta_ceiling": c["delta_ceiling"],
                    "p_oracle_A": c["p_oracle_A"],
                    "p_qhat_planner_B": c["p_qhat_planner_B"],
                    "p_uniform_C": c["p_uniform_C"],
                    "qhat_planner_frac": c["captured_frac"],
                    "qa_floor1": per_variant["qa_floor1"],
                    "qa_global": per_variant["qa_global"],
                })
            report["qa_comparison_key_cells"] = qa_out
            check("qa_compare")

            # ---- W48 instrument alignment self-check (qa MC) ----
            sc_name, sc_tier, sc_k, sc_d = "S3", "high", 1, 1
            sc_store = sess_store[sc_name]
            sc_losses = {v: [] for v in QA_VARIANTS}
            for sid, info in sc_store.items():
                for variant in QA_VARIANTS:
                    placed = qa_place[(sc_name, sid, sc_k, variant)]
                    sc_losses[variant].extend(
                        _mc_losses(info["feats_raw"], info["sp"], placed, sc_tier))
            sc = {}
            for variant in QA_VARIANTS:
                p = (float(loss_metric.p_loss_le(sc_losses[variant], sc_d))
                     if sc_losses[variant] else 0.0)
                ref = W48_QA_REF[variant]
                sc[variant] = {"p_le_mc": round(p, 6), "w48_ref": ref,
                               "delta": round(p - ref, 6),
                               "within_tol": bool(abs(p - ref) <= W48_QA_TOL)}
            report["w48_instrument_selfcheck"] = sc
            selfcheck_ok = all(sc[v]["within_tol"] for v in QA_VARIANTS)

            # ---- cross-check P_A / P_C against leaf-1 result JSON ----
            leaf1 = _load_leaf1(LEAF1_DIR)
            xc = _cross_check_leaf1(cells, leaf1)
            report["leaf1_crosscheck"] = xc
            check("selfchecks")

            # ---- verdict ----
            verdict = _verdict(report, selfcheck_ok)
            report["verdict"] = verdict

            # ---- red-first (two-run) ----
            report["red_green"] = _red_green(cells, arrays_map)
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


def _mc_losses(feats_raw, sp, placed_feats, tier) -> list[int]:
    pts = _to_points(placed_feats)
    losses: list[int] = []
    for seed in range(N_CRASH_SEEDS):
        cs = crash_model.generate_crashes(feats_raw, "risk_conditioned", tier, seed)
        for f in cs.y_phys:
            c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
            losses.append(loss_metric.loss_for_crash(
                c, pts, sp, loss_metric.CALIBER_SESSION_START))
    return losses


def _load_leaf1(leaf1_dir: str) -> dict:
    path = os.path.join(leaf1_dir, "w49_ceiling_results.json")
    if not os.path.isfile(path):
        return {}
    with open(path, "r", encoding="utf-8") as fh:
        d = json.load(fh)
    out = {}
    for c in d.get("cells", []):
        out[c["cell"]] = {"p_oracle_dp": c.get("p_oracle_dp"),
                          "p_uniform_exact": c.get("p_uniform_exact"),
                          "delta_exact": c.get("delta_exact")}
    return out


def _cross_check_leaf1(cells, leaf1) -> dict:
    diffs_a, diffs_c = [], []
    n = 0
    for c in cells:
        ref = leaf1.get(c["cell"])
        if not ref:
            continue
        n += 1
        diffs_a.append(abs(c["p_oracle_A"] - float(ref["p_oracle_dp"])))
        diffs_c.append(abs(c["p_uniform_C"] - float(ref["p_uniform_exact"])))
    return {
        "n_cells_matched": n,
        "max_abs_diff_p_oracle": (max(diffs_a) if diffs_a else None),
        "max_abs_diff_p_uniform_exact": (max(diffs_c) if diffs_c else None),
        "all_match_1e_5": bool(diffs_a and max(diffs_a) < 1e-5
                               and max(diffs_c) < 1e-5),
    }


def _verdict(report, selfcheck_ok) -> dict:
    kb = report.get("key_band_captured_frac_summary") or {}
    med = kb.get("median")
    smed = kb.get("structural_median")
    omed = kb.get("qhat_order_median")
    dist = report.get("captured_frac_distribution") or {}
    if med is None:
        call = "UNDECIDABLE"
        reason = "no stable Δceiling>=15pp cells"
    elif med >= 0.50:
        call = "Q_VALUABLE_WITH_OPTIMAL_PLANNER"
        reason = ("key-band captured_frac median %.3f >= 0.50: q-hat fed into the optimal "
                  "DP recovers at least half of the oracle ceiling" % med)
    elif med < 0.50:
        call = "Q_RANKING_INSUFFICIENT"
        reason = ("key-band captured_frac median %.3f < 0.50: q-hat as truth does not "
                  "realise the ceiling even with the optimal planner" % med)
    else:
        call = "MIXED"
        reason = "see key-band table"
    # structure-adjusted read: how much of Δceiling is just free placement vs q ordering
    if smed is not None and omed is not None:
        if smed >= 0.50 and omed < 0.25:
            structure_note = ("Δceiling is dominated by free-placement structure "
                              "(structural_frac %.3f); q-hat ordering adds only %.3f of "
                              "the ceiling => the gain is mostly the PLANNER, not Q"
                              % (smed, omed))
        elif omed >= 0.50:
            structure_note = ("q-hat ordering itself recovers %.3f of the ceiling above the "
                              "structural baseline => Q carries real signal" % omed)
        else:
            structure_note = ("structural_frac %.3f vs q-hat-order increment %.3f"
                              % (smed, omed))
    else:
        structure_note = "n/a"
    return {
        "call": call, "reason": reason,
        "structure_note": structure_note,
        "key_band_median": med,
        "key_band_mean": kb.get("mean"),
        "key_band_structural_median": smed,
        "key_band_qhat_order_median": omed,
        "full_grid_median": dist.get("median"),
        "full_grid_mean": dist.get("mean"),
        "w48_instrument_selfcheck_ok": bool(selfcheck_ok),
        "model_conditional": True,
        "not_closed": True,
    }


def _red_green(cells, arrays_map) -> dict:
    out: dict = {}

    def attempt(fn):
        try:
            fn()
            return {"raised": False, "trace": "assertion held -> no raise"}
        except AssertionError:
            return {"raised": True, "trace": traceback.format_exc()}

    cell_by_key = {c["cell"]: c for c in cells}

    def red():
        c = cell_by_key.get(RED_CELL)
        assert c is not None, "RED cell %r missing" % (RED_CELL,)
        cf = c.get("captured_frac")
        assert cf is not None and cf >= 1.0, (
            "RED: expected captured_frac >= 1.0 (impossible; oracle is an upper bound) "
            "to be FALSE at %s; observed captured_frac=%r (P_A=%.6f P_B=%.6f P_C=%.6f)"
            % (RED_CELL, cf, c["p_oracle_A"], c["p_qhat_planner_B"], c["p_uniform_C"]))

    def green_dominates():
        bad = [c["cell"] for c in cells
               if c["p_qhat_planner_B"] < c["p_uniform_C"] - 1e-9]
        assert not bad, (
            "GREEN: q-hat planner fell systematically below uniform at %r" % (bad,))

    def green_upper_bound():
        bad = [c["cell"] for c in cells
               if c["p_oracle_A"] < c["p_qhat_planner_B"] - 1e-9]
        assert not bad, (
            "GREEN: oracle P_A below q-hat planner P_B (upper bound violated) at %r"
            % (bad,))

    out["RED_captured_ge_100pct"] = attempt(red)
    out["GREEN_qhat_ge_uniform"] = attempt(green_dominates)
    out["GREEN_oracle_upper_bound"] = attempt(green_upper_bound)
    out["pairs_ok"] = bool(out["RED_captured_ge_100pct"]["raised"]
                           and not out["GREEN_qhat_ge_uniform"]["raised"]
                           and not out["GREEN_oracle_upper_bound"]["raised"])
    out["green_dominates_violations"] = [
        c["cell"] for c in cells if c["p_qhat_planner_B"] < c["p_uniform_C"] - 1e-9]
    return out


def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w49_qplanner_results.json"), report)

    v = report.get("verdict") or {}
    kb = report.get("key_band_captured_frac_summary") or {}
    dist = report.get("captured_frac_distribution") or {}
    sc = report.get("w48_instrument_selfcheck") or {}
    xc = report.get("leaf1_crosscheck") or {}
    rg = report.get("red_green") or {}

    L: list[str] = []
    L.append("# W49 leaf1b — q̂ → 最优规划器 捕获率（captured_frac of Δceiling）— summary")
    L.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
             % (report.get("status"), report.get("elapsed_s"),
                report.get("wall_ok"), report.get("claim_cap")))
    L.append("")
    L.append("## 判决（写死）")
    L.append("- call=**%s**" % v.get("call"))
    L.append("- %s" % v.get("reason"))
    L.append("- 结构解耦注记：%s" % v.get("structure_note"))
    L.append("- key-band (Δceiling≥15pp) captured_frac median=%s mean=%s | "
             "structural_frac median=%s | qhat-order increment median=%s"
             % (_fmt(kb.get("median")), _fmt(kb.get("mean")),
                _fmt(kb.get("structural_median")), _fmt(kb.get("qhat_order_median"))))
    L.append("- full-grid (Δceiling≥0.02) median=%s mean=%s range=[%s, %s]"
             % (_fmt(dist.get("median")), _fmt(dist.get("mean")),
                _fmt(dist.get("min")), _fmt(dist.get("max"))))
    L.append("")
    L.append("## 器械自检（W48 qa MC, S3 rc|high k1 d1, 60 seeds; tol ±%.2f）" % W48_QA_TOL)
    for var in QA_VARIANTS:
        s = sc.get(var) or {}
        L.append("- %s p_le_mc=%s ref=%s delta=%s within=%s"
                 % (var, s.get("p_le_mc"), s.get("w48_ref"), s.get("delta"),
                    s.get("within_tol")))
    L.append("- leaf1 cross-check: n=%s max|ΔP_A|=%.2e max|ΔP_C|=%.2e all<1e-5=**%s**"
             % (xc.get("n_cells_matched"), _safe(xc.get("max_abs_diff_p_oracle")),
                _safe(xc.get("max_abs_diff_p_uniform_exact")), xc.get("all_match_1e_5")))
    L.append("")
    L.append("## Δceiling≥15pp 关键格：captured_abs / captured_frac + CI + 结构解耦")
    for kc in report.get("key_cells_delta_ge_15pp", []):
        bs = kc.get("boot_step") or {}
        ci = bs.get("ci95")
        aci = bs.get("captured_abs_ci95")
        cistr = ("[%.3f, %.3f]" % (ci[0], ci[1])) if ci else "n/a"
        acistr = ("[%.3f, %.3f]" % (aci[0], aci[1])) if aci else "n/a"
        L.append("- **%s** Δ=%.4f captured_abs=%.4f frac=**%s** frac95CI=%s "
                 "abs95CI=%s | structural_frac=%s qhat_order_frac=%s"
                 % (kc["cell"], kc["delta_ceiling"], kc["captured_abs"],
                    _fmt(kc["captured_frac"]), cistr, acistr,
                    _fmt(kc.get("structural_frac")), _fmt(kc.get("qhat_order_frac"))))
    L.append("")
    L.append("## q̂ 规划器 vs qa_floor1 / qa_global（关键格，同 harness）")
    for q in report.get("qa_comparison_key_cells", []):
        f1 = q.get("qa_floor1") or {}
        gl = q.get("qa_global") or {}
        L.append("- %s: q̂planner frac=%s | qa_floor1 frac=%s (MC p_le=%s) | "
                 "qa_global frac=%s (MC p_le=%s)"
                 % (q["cell"], _fmt(q.get("qhat_planner_frac")),
                    _fmt(f1.get("captured_frac")), f1.get("p_le_mc_60seeds"),
                    _fmt(gl.get("captured_frac")), gl.get("p_le_mc_60seeds")))
    L.append("")
    L.append("## 红先证（两跑制）")
    L.append("- RED(captured≥100%% at %s) raised=**%s**"
             % (RED_CELL, (rg.get("RED_captured_ge_100pct") or {}).get("raised")))
    L.append("- GREEN(q̂planner≥uniform) passed=**%s**; GREEN(oracle≥q̂planner) passed=**%s**; "
             "pairs_ok=**%s**"
             % (not (rg.get("GREEN_qhat_ge_uniform") or {}).get("raised"),
                not (rg.get("GREEN_oracle_upper_bound") or {}).get("raised"),
                rg.get("pairs_ok")))
    if rg.get("green_dominates_violations"):
        L.append("- GREEN(q̂planner≥uniform) violations: %r"
                 % (rg["green_dominates_violations"],))
    L.append("")
    L.append("## 诚实边界")
    L.append("- model-conditional：受声明崩溃模型（risk_conditioned hazard）约束；"
             "不推真实世界/不宣称因果/不宣称产品可用/不宣称闭合。")
    L.append("- P_A/P_B/P_C 均为声明模型下的**期望事件级保证** P(L≤d)=Σh·1[dist≤d]/Σh；"
             "P_C 用 uniform 放置的**精确**期望（非 MC）。")
    L.append("- 真实画布极小（S3≈2 会话/19 点；S2k3≈2 会话/11 点），key-band CI 用"
             "步/事件级 bootstrap 为主，会话级 bootstrap 太粗仅列参考。")
    L.append("- q̂ 为 tier-blind 排序器/代理（W15 pooled S2 校准，W40bS3/W40bS2k3 标签）；"
             "oracle 是上界，q̂ 规划器 ≤ P_A 恒成立。")
    L.append("- **结构混淆解耦**：`structural_frac` = 同 DP 用常数权重（无 q 信号、只靠自由放置"
             "最大化覆盖数）占 Δceiling 的比例；`qhat_order_frac` = q̂ 权重在结构基线之上额外"
             "贡献的比例。两者相加 ≈ captured_frac。正是任务背景所指的'自由放置 vs 每窗 uniform'"
             "结构基线。")
    L.append("- captured_frac 的 bootstrap CI 为比值型统计量，分母(Δceiling)在重采样中可趋近 0，"
             "故主 CI 按与点估计同稳定域(Δ≥0.02)条件化；另给 captured_abs 的 CI（稳定）与无条件 CI。")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")

    # RED.log / GREEN.log
    with open(os.path.join(out_dir, "RED.log"), "w", encoding="utf-8") as fh:
        fh.write("=== RED: captured_frac >= 1.0 at %s (MUST raise) ===\n" % RED_CELL)
        fh.write((rg.get("RED_captured_ge_100pct") or {}).get("trace", "") + "\n")
        fh.write("recompute: python "
                 "\"D:/eureka_agent/modules/模块14_崔判官系统/bench/f38b/v2/w49/qhat_planner.py\" "
                 "--out <dir>\n")
    with open(os.path.join(out_dir, "GREEN.log"), "w", encoding="utf-8") as fh:
        fh.write("=== GREEN(1): all cells P_B >= P_C - 1e-9 (MUST pass) ===\n")
        fh.write((rg.get("GREEN_qhat_ge_uniform") or {}).get("trace", "") + "\n")
        fh.write("=== GREEN(2): all cells P_A >= P_B - 1e-9 (oracle upper bound; MUST pass) ===\n")
        fh.write((rg.get("GREEN_oracle_upper_bound") or {}).get("trace", "") + "\n")
        fh.write("\nrecompute: python "
                 "\"D:/eureka_agent/modules/模块14_崔判官系统/bench/f38b/v2/w49/qhat_planner.py\" "
                 "--out <dir>\n")


def _fmt(x) -> str:
    return "n/a" if x is None else ("%.4f" % float(x))


def _safe(x) -> float:
    return 0.0 if x is None else float(x)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    out_dir = None
    base = BASE
    if "--out" in argv:
        out_dir = argv[argv.index("--out") + 1]
    if "--base" in argv:
        base = argv[argv.index("--base") + 1]
    if out_dir is None:
        tag = _dt.datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        out_dir = os.path.join(base, "f38b_w49_qplanner_%s" % tag)
    rep = run(base, out_dir)
    print("[qplanner] status=%s verdict=%s out=%s"
          % (rep.get("status"), (rep.get("verdict") or {}).get("call"), out_dir))
    return 0 if rep.get("status") == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
