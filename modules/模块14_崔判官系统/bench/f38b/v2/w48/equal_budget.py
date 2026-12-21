# -*- coding: utf-8 -*-
"""W48-b: equal-打点-budget comparison of q-adaptive vs uniform-k checkpoint
placement, on the *real* trace canvases and the frozen v2 instrument.

Question answered
-----------------
At the *same* aggregate checkpoint budget (``|C_q - C_uni| / C_uni <= 5%``), how
much more protection does a q-adaptive placement buy over uniform-k, where
"protection" = ``P(L <= d)`` from :mod:`loss_metric` (``CALIBER_SESSION_START``)?

Strategy space
--------------
* ``uniform-k`` (k in 1..4): ``crash_model.place_uniform(feats, k, seed*1000+17)``
  -- placement seed independent of the crash seed.
* ``qa_global`` (k in 1..4): rank all steps by q-hat; for each dangerous step put
  a checkpoint on its *pre-step* ``max(0, idx-1)`` (a checkpoint on the dangerous
  step itself does not protect that step), de-dupe; top up at the same q-hat
  order (pre-steps first, then the step itself) until ``C = N_uniform(k)``.
* ``qa_floor1`` (k in 1..4): first secure one point per working window (the
  pre-step of that window's highest-q-hat step); the remaining budget is then
  allocated globally by q-hat (same top-up rule).

q-hat protocol (tier-blind, hard constraint)
--------------------------------------------
Per step, build a qhat-compatible row from *observable features only*
(``crash_model.risk_score(feat, "medium")`` = neutral prior ``h``):
audit channel ``n_obs=4`` with per-audit hit probability
``pi0 + (pi1_partial-pi0)*h`` (pi0=0.10, pi1_partial=0.55); ``r_hat = hits/4``;
context terms generator-isomorphic ``z=((logit(h)+2.5)/3)``,
``density=exp(0.90z + N(0,1))``, ``d_hours=exp(N(3.2,0.6)+0.20z)``;
``capability_bits=2`` (partial, constant).  Audit/context noise seeds are derived
from a stable SHA-256 hash of ``(tag, session, window, seq)`` so results are
reproducible across processes.  Fit on the **W15 pooled S2** calibration canvas
with per-step label ``y_true ~ Bernoulli(h)`` (declared neutral calibration
prior, NOT evaluation-tier truth); evaluate on **W40b S3 (main) / S2k3 (aux)**
without refitting.  No tier and no ``Y_phys`` ever enter the q-hat path.

Instrument self-check
---------------------
Reproduce the frozen W47 v2 danger-front core effect on S3
(``place_danger_front`` vs ``place_uniform`` at d=1) at the W47 seed count
(40); the main MC uses 60 seeds.  If the six gaps drift beyond +/-0.02 the
conclusions are marked ``UNDECIDABLE``.

Offline only: reads JSONL traces; spawns no instance, touches no port / kernel /
bridge / Cherry.  Code-level deadline <= 110 s; seeds are written into the JSON.

Run::

    python -m modules.模块14_崔判官系统.bench.f38b.v2.w48.run_w48b
    # or
    python modules\\模块14_崔判官系统\\bench\\f38b\\v2\\w48\\run_w48b.py
"""

from __future__ import annotations

import hashlib
import math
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
from modules.模块14_崔判官系统.bench.f38b.v2.w48.qhat import fit_qhat  # noqa: E402

# ---------------------------------------------------------------------------
# Protocol constants
# ---------------------------------------------------------------------------
PI0 = 0.10
PI1_PARTIAL = 0.55
N_OBS = 4
CAP_BITS = 2
NEUTRAL_TIER = "medium"

Z_ONE = 1.6448536269514722   # one-sided 95%
Z_TWO = 1.959963984540054    # two-sided 95%

KS = (1, 2, 3, 4)
MODES = ("risk_conditioned", "uniform_crash")
TIERS = ("low", "medium", "high")
DS_GRID = (1, 3, 6, 12)
CURVE_DS = tuple(range(1, 13))
BS_BOOT = 500
BUDGET_TOL = 0.05
SIG_PP = 0.05
MIN_N = 30

# W47 v2 S3 danger_front - uniform P(L<=1) references (instrument-only).
SELFCHECK_REF = {
    "risk_conditioned|low": 0.0437,
    "risk_conditioned|medium": 0.1307,
    "risk_conditioned|high": 0.1784,
    "uniform_crash|low": -0.0160,
    "uniform_crash|medium": -0.0648,
    "uniform_crash|high": -0.0476,
}
SELFCHECK_TOL = 0.02
# The four the task pins as the hard gate; the other two are reported too.
SELFCHECK_GATE = (
    "risk_conditioned|low",
    "risk_conditioned|medium",
    "risk_conditioned|high",
    "uniform_crash|high",
)


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def _stable_seed(*parts: Any) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")


def _rng32(*parts: Any) -> int:
    return _stable_seed(*parts) % (2 ** 32)


def _logit(x: float) -> float:
    x = min(max(float(x), 1e-4), 1.0 - 1e-4)
    return math.log(x / (1.0 - x))


def _to_points(feats: Sequence[crash_model.StepFeature]) -> list[loss_metric.Point]:
    return [
        loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
        for f in feats
    ]


def wilson_lb_one(k: int, n: int, z: float = Z_ONE) -> float:
    if n <= 0:
        return 0.0
    p = k / n
    den = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / den)


def wilson_ci_two(k: int, n: int, z: float = Z_TWO) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    den = 1.0 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return (max(0.0, (centre - margin) / den), min(1.0, (centre + margin) / den))


def bootstrap_lbs(arr: np.ndarray, ds: Sequence[int], seed: int,
                  n_boot: int = BS_BOOT) -> dict[int, float]:
    """Event-level bootstrap percentile 5% LB of P(L<=d), one index draw per cell."""
    if arr.size == 0:
        return {int(d): 0.0 for d in ds}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_boot, arr.size))
    sampled = arr[idx]
    out = {}
    for d in ds:
        hits = (sampled <= int(d)).mean(axis=1)
        out[int(d)] = float(np.quantile(hits, 0.05))
    return out


# ---------------------------------------------------------------------------
# q-hat feature-row construction (tier-blind)
# ---------------------------------------------------------------------------
def build_step_rows(feats: Sequence[crash_model.StepFeature], canvas_tag: str,
                    with_labels: bool):
    """Build qhat-compatible feature rows from observable features only."""
    rows: list[dict] = []
    hs: list[float] = []
    ys: list[int] = []
    for f in feats:
        h = float(crash_model.risk_score(f, NEUTRAL_TIER))
        key = (canvas_tag, f.session_id, f.window_index, f.seq)

        rng_a = random.Random(_stable_seed("audit", *key))
        p_hit = PI0 + (PI1_PARTIAL - PI0) * h
        hits = sum(1 for _ in range(N_OBS) if rng_a.random() < p_hit)

        rng_c = random.Random(_stable_seed("ctx", *key))
        z = (_logit(h) + 2.5) / 3.0
        density = math.exp(0.90 * z + rng_c.gauss(0.0, 1.0))
        d_hours = math.exp(rng_c.gauss(3.2, 0.6) + 0.20 * z)

        rows.append({
            "r_hat": hits / float(N_OBS),
            "n_samples": N_OBS,
            "density": density,
            "d_hours": d_hours,
            "capability_bits": CAP_BITS,
            "risk_mid": h,
        })
        hs.append(h)
        if with_labels:
            rng_y = random.Random(_stable_seed("ylab", *key))
            ys.append(1 if rng_y.random() < h else 0)
    return rows, hs, ys


def fit_calibration(calib_ds: trace_source.Dataset, canvas_tag: str = "W15S2"):
    feats: list[crash_model.StepFeature] = []
    for sid in sorted(calib_ds.sessions):
        feats.extend(calib_ds.sessions[sid].features())
    rows, hs, ys = build_step_rows(feats, canvas_tag, with_labels=True)
    model = fit_qhat({"features": rows, "y": ys}, deshrink_mode="logit_affine")
    diag = {
        "canvas": canvas_tag,
        "n_rows": len(rows),
        "n_points": len(feats),
        "y1_rate": (sum(ys) / len(ys)) if ys else 0.0,
        "h_min": min(hs) if hs else 0.0,
        "h_max": max(hs) if hs else 0.0,
        "rate_params": {k: float(v) for k, v in model.meta["rate_params"].items()},
        "deshrink": model.meta.get("deshrink"),
        "n_sessions": len(calib_ds.sessions),
    }
    return model, diag


def predict_session_q(model, feats: Sequence[crash_model.StepFeature],
                      canvas_tag: str) -> np.ndarray:
    rows, _, _ = build_step_rows(feats, canvas_tag, with_labels=False)
    return np.asarray(model.predict(rows), dtype=float)


# ---------------------------------------------------------------------------
# budget + placement
# ---------------------------------------------------------------------------
def _window_sizes(feats: Sequence[crash_model.StepFeature]) -> dict[int, int]:
    sizes: dict[int, int] = {}
    for f in feats:
        sizes[f.window_index] = sizes.get(f.window_index, 0) + 1
    return sizes


def budget_count(feats: Sequence[crash_model.StepFeature], k: int) -> int:
    """Exact number of checkpoints ``place_uniform(feats, k, ...)`` emits."""
    return sum(min(k, sz) for sz in _window_sizes(feats).values())


def place_q(feats: Sequence[crash_model.StepFeature], qvals: np.ndarray, C: int,
            variant: str, reverse: bool = False, at_step: bool = False
            ) -> list[crash_model.StepFeature]:
    """q-adaptive placement at aggregate budget ``C``.

    ``variant`` in {"global", "floor1"}; ``reverse=True`` ranks lowest q-hat
    first; ``at_step=True`` places on the ranked step itself instead of its
    pre-step (the *no-protection* counterfactual used by the red-first proof).
    """
    by_win: dict[int, list[int]] = {}
    for i, f in enumerate(feats):
        by_win.setdefault(f.window_index, []).append(i)
    for wi in by_win:
        by_win[wi].sort(key=lambda i: feats[i].seq)

    def _rank_key(i: int):
        q = float(qvals[i])
        return ((q if not reverse else -q), -feats[i].window_index, -feats[i].seq)

    ranked = sorted(range(len(feats)), key=_rank_key, reverse=True)

    def _pre_of(i: int) -> crash_model.StepFeature:
        f = feats[i]
        if at_step:
            return f
        win = by_win[f.window_index]
        pos = win.index(i)
        return feats[win[max(0, pos - 1)]]

    chosen: dict[tuple[int, int], crash_model.StepFeature] = {}
    if variant == "global":
        for i in ranked:
            tgt = _pre_of(i)
            chosen.setdefault((tgt.window_index, tgt.seq), tgt)
            if len(chosen) >= C:
                return list(chosen.values())
        for i in ranked:  # top-up: the step itself if pre-steps exhausted
            f = feats[i]
            chosen.setdefault((f.window_index, f.seq), f)
            if len(chosen) >= C:
                return list(chosen.values())
        return list(chosen.values())

    if variant == "floor1":
        for wi in sorted(by_win):
            win = by_win[wi]
            best = max(win, key=lambda i: ((float(qvals[i]) if not reverse else -float(qvals[i])), feats[i].seq))
            tgt = _pre_of(best)
            chosen.setdefault((tgt.window_index, tgt.seq), tgt)
            if len(chosen) >= C:
                return list(chosen.values())
        for i in ranked:  # remaining budget globally
            tgt = _pre_of(i)
            chosen.setdefault((tgt.window_index, tgt.seq), tgt)
            if len(chosen) >= C:
                break
        if len(chosen) < C:
            for i in ranked:
                f = feats[i]
                chosen.setdefault((f.window_index, f.seq), f)
                if len(chosen) >= C:
                    break
        return list(chosen.values())

    raise ValueError("unknown q variant %r" % (variant,))


# ---------------------------------------------------------------------------
# instrument self-check (W47 danger-front effect @ d=1, 40 seeds)
# ---------------------------------------------------------------------------
def instrument_selfcheck(ds: trace_source.Dataset, n_seeds: int) -> dict:
    pairs = [(m, t) for m in MODES for t in TIERS]
    acc = {key: ([], []) for key in pairs}  # (uniform_losses, danger_losses)
    for sid in sorted(ds.sessions):
        sess = ds.sessions[sid]
        feats = sess.features()
        if not feats:
            continue
        sp = sess.all_points()
        for mode, tier in pairs:
            for seed in range(n_seeds):
                cs = crash_model.generate_crashes(feats, mode, tier, seed)
                if not cs.y_phys:
                    continue
                uni = _to_points(crash_model.place_uniform(feats, 1, seed))
                dng = _to_points(crash_model.place_danger_front(feats, tier, 1))
                for f in cs.y_phys:
                    c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
                    acc[(mode, tier)][0].append(
                        loss_metric.loss_for_crash(c, uni, sp, loss_metric.CALIBER_SESSION_START))
                    acc[(mode, tier)][1].append(
                        loss_metric.loss_for_crash(c, dng, sp, loss_metric.CALIBER_SESSION_START))
    gaps = {}
    gate_ok = True
    for mode, tier in pairs:
        u, d = acc[(mode, tier)]
        key = "%s|%s" % (mode, tier)
        if not u:
            gaps[key] = {"measured": None, "ref": SELFCHECK_REF.get(key), "delta": None,
                         "within_tol": False, "n": 0}
            gate_ok = False
            continue
        pu = loss_metric.p_loss_le(u, 1)
        pd = loss_metric.p_loss_le(d, 1)
        measured = pd - pu
        ref = SELFCHECK_REF.get(key)
        delta = (measured - ref) if ref is not None else None
        within = (delta is not None and abs(delta) <= SELFCHECK_TOL)
        gaps[key] = {
            "measured": round(measured, 4),
            "uniform_P_L_le_1": round(pu, 4),
            "danger_P_L_le_1": round(pd, 4),
            "ref": ref,
            "delta": None if delta is None else round(delta, 4),
            "within_tol": bool(within),
            "n": len(u),
        }
        if key in SELFCHECK_GATE and not within:
            gate_ok = False
    return {
        "dataset": ds.name,
        "n_seeds": n_seeds,
        "direction": "danger_front - uniform  P(L<=1)",
        "gaps": gaps,
        "gate_keys": list(SELFCHECK_GATE),
        "tolerance": SELFCHECK_TOL,
        "ok": bool(gate_ok),
    }


# ---------------------------------------------------------------------------
# watchdog
# ---------------------------------------------------------------------------
class _Watchdog:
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


# ---------------------------------------------------------------------------
# statistics helpers
# ---------------------------------------------------------------------------
def _cell_stats(arr: np.ndarray, ds: Sequence[int]) -> dict:
    n = int(arr.size)
    out = {}
    for d in ds:
        k = int(np.count_nonzero(arr <= int(d)))
        lo, hi = wilson_ci_two(k, n)
        out[int(d)] = {
            "n": n,
            "k": k,
            "point": round(k / n, 5) if n else 0.0,
            "wilson_lb_one": round(wilson_lb_one(k, n), 5),
            "wilson_ci": [round(lo, 5), round(hi, 5)],
        }
    return out


def _significance(uni: Mapping[str, Any], qa: Mapping[str, Any]) -> dict:
    """Is qa significantly better than uniform? LB-diff >= 5pp AND 95% CI separated."""
    d_point = float(qa["point"]) - float(uni["point"])
    d_lb = float(qa["wilson_lb_one"]) - float(uni["wilson_lb_one"])
    qa_lo, qa_hi = qa["wilson_ci"]
    u_lo, u_hi = uni["wilson_ci"]
    ci_sep_qa_above = qa_lo > u_hi
    ci_sep_uni_above = u_lo > qa_hi
    better = bool(d_lb >= SIG_PP and ci_sep_qa_above)
    worse = bool((-d_lb) >= SIG_PP and ci_sep_uni_above)
    return {
        "delta_point": round(d_point, 5),
        "delta_wilson_lb": round(d_lb, 5),
        "ci_sep": bool(ci_sep_qa_above),
        "ci_sep_uni_above": bool(ci_sep_uni_above),
        "better": better,
        "worse": worse,
    }


# ---------------------------------------------------------------------------
# main experiment
# ---------------------------------------------------------------------------
STRATEGIES = tuple((name, k) for k in KS for name in ("uniform", "qa_global", "qa_floor1"))


def _write_json(path: str, obj) -> None:
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        import json
        json.dump(obj, fh, ensure_ascii=False, indent=2, default=_json_default)
        fh.flush()
    os.replace(tmp, path)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.ndarray,)):
        return o.tolist()
    raise TypeError("not JSON serializable: %r" % (type(o),))


def run(base: str, out_dir: str, n_seeds: int = 60, n_seeds_selfcheck: int = 40,
        deadline_s: float = 110.0, verbose: bool = True) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)

    def check(stage: str) -> None:
        el = time.monotonic() - t0
        if el > deadline_s:
            raise TimeoutError("code-level deadline (%.0fs) exceeded at %s (%.1fs)"
                               % (deadline_s, stage, el))

    report: dict = {
        "experiment": "W48-b equal-budget q-adaptive vs uniform-k (v2 instrument, real traces)",
        "status": "running",
        "claim_cap": "model-conditional / instrument-only (declared crash model; no real-world claim; not closed)",
        "base": base,
        "out": out_dir,
        "seeds_fixed": {
            "main_n_seeds": n_seeds,
            "main_seeds": list(range(n_seeds)),
            "selfcheck_n_seeds": n_seeds_selfcheck,
            "selfcheck_seeds": list(range(n_seeds_selfcheck)),
            "placement_seed_formula": "seed*1000+17",
            "crash_seed": "seed (0..n-1)",
            "bootstrap_n": BS_BOOT,
        },
        "qhat_protocol": {
            "neutral_tier": NEUTRAL_TIER,
            "audit": {"n_obs": N_OBS, "pi0": PI0, "pi1_partial": PI1_PARTIAL,
                      "hit_prob": "pi0 + (pi1_partial-pi0)*h", "r_hat": "hits/n_obs"},
            "context": {"z": "((logit(h)+2.5)/3)",
                        "density": "exp(0.90*z + N(0,1))",
                        "d_hours": "exp(N(3.2,0.6) + 0.20*z)"},
            "capability_bits": CAP_BITS,
            "calibration_canvas": "W15 pooled S2; label y_true ~ Bernoulli(h) (neutral prior, NOT eval-tier truth)",
            "eval_canvases": "W40b S3 (main) / S2k3 (aux); no refit",
            "leak_guard": "no tier and no Y_phys enter the q-hat path",
        },
        "selfcheck_tol": SELFCHECK_TOL,
        "budget_tol": BUDGET_TOL,
        "sig_pp": SIG_PP,
    }

    try:
        with _Watchdog(deadline_s):
            # ---------------- load + calibrate ----------------
            calib = trace_source.load_w15_pooled(base, arm="S2")
            model, calib_diag = fit_calibration(calib, "W15S2")
            report["calibration"] = calib_diag
            check("calibrate")

            eval_datasets = [
                ("S3", trace_source.load_w40b(base, "S3"), "W40bS3"),
                ("S2k3", trace_source.load_w40b(base, "S2k3"), "W40bS2k3"),
            ]
            report["datasets"] = {
                name: {
                    "trace_name": ds.name,
                    "n_sessions": len(ds.sessions),
                    "n_working_windows": ds.n_working_windows(),
                    "n_points": len(ds.canvas_points()),
                }
                for name, ds, _ in eval_datasets
            }

            # ---------------- instrument self-check (before new conclusions) ----------------
            ds3 = eval_datasets[0][1]
            selfcheck = instrument_selfcheck(ds3, n_seeds_selfcheck)
            report["instrument_selfcheck"] = selfcheck
            selfcheck_ok = bool(selfcheck["ok"])
            check("selfcheck")

            # ---------------- per-session q-hat + qa placements + budget ----------------
            sess_data: dict[str, dict] = {}
            budget_table: dict[str, dict] = {}
            for dsname, ds, tag in eval_datasets:
                sdata = {}
                for sid in sorted(ds.sessions):
                    sess = ds.sessions[sid]
                    feats = sess.features()
                    if not feats:
                        continue
                    q = predict_session_q(model, feats, tag)
                    sdata[sid] = {"feats": feats, "sp": sess.all_points(), "q": q}

                bt = {}
                for k in KS:
                    uni_total = qa_g_total = qa_f_total = 0
                    for sid, info in sdata.items():
                        C = budget_count(info["feats"], k)
                        uni_total += C
                        qg = place_q(info["feats"], info["q"], C, "global")
                        qf = place_q(info["feats"], info["q"], C, "floor1")
                        info.setdefault("qa", {})[k] = {
                            "global": qg,
                            "floor1": qf,
                            "global_pts": _to_points(qg),
                            "floor1_pts": _to_points(qf),
                        }
                        qa_g_total += len(qg)
                        qa_f_total += len(qf)
                    bt[k] = {
                        "uniform_total": uni_total,
                        "qa_global_total": qa_g_total,
                        "qa_floor1_total": qa_f_total,
                        "rel_err_global": round(abs(qa_g_total - uni_total) / uni_total, 5) if uni_total else 0.0,
                        "rel_err_floor1": round(abs(qa_f_total - uni_total) / uni_total, 5) if uni_total else 0.0,
                        "budget_ok_global": bool(uni_total and abs(qa_g_total - uni_total) / uni_total <= BUDGET_TOL),
                        "budget_ok_floor1": bool(uni_total and abs(qa_f_total - uni_total) / uni_total <= BUDGET_TOL),
                    }
                budget_table[dsname] = bt
                sess_data[dsname] = sdata
            report["budget_table"] = budget_table
            check("placements")

            # ---------------- Monte-Carlo loss accumulation (paired crashes) ----------------
            # losses[(dsname, mode, tier, k, strategy)] -> list[int]
            losses: dict[tuple, list[int]] = {}
            for dsname, ds, tag in eval_datasets:
                sdata = sess_data[dsname]
                for mode in MODES:
                    for tier in TIERS:
                        for k in KS:
                            for st in ("uniform", "qa_global", "qa_floor1"):
                                losses[(dsname, mode, tier, k, st)] = []
                        for sid, info in sdata.items():
                            feats = info["feats"]
                            sp = info["sp"]
                            qa = info["qa"]
                            for seed in range(n_seeds):
                                cs = crash_model.generate_crashes(feats, mode, tier, seed)
                                if not cs.y_phys:
                                    continue
                                up_pts = {k: _to_points(crash_model.place_uniform(feats, k, seed * 1000 + 17))
                                          for k in KS}
                                crash_pts = [
                                    loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
                                    for f in cs.y_phys
                                ]
                                for k in KS:
                                    uni = up_pts[k]
                                    qgp = qa[k]["global_pts"]
                                    qfp = qa[k]["floor1_pts"]
                                    acc_u = losses[(dsname, mode, tier, k, "uniform")]
                                    acc_g = losses[(dsname, mode, tier, k, "qa_global")]
                                    acc_f = losses[(dsname, mode, tier, k, "qa_floor1")]
                                    for c in crash_pts:
                                        acc_u.append(loss_metric.loss_for_crash(
                                            c, uni, sp, loss_metric.CALIBER_SESSION_START))
                                        acc_g.append(loss_metric.loss_for_crash(
                                            c, qgp, sp, loss_metric.CALIBER_SESSION_START))
                                        acc_f.append(loss_metric.loss_for_crash(
                                            c, qfp, sp, loss_metric.CALIBER_SESSION_START))
                    check("mc_%s_%s_%s" % (dsname, mode, tier))
                    if verbose:
                        print("[w48b] mc done %s %s %s (%.1fs)" % (dsname, mode, tier,
                                                                   time.monotonic() - t0))

            # ---------------- per-cell table + bootstrap ----------------
            cells = {}
            for key, v in losses.items():
                dsname, mode, tier, k, st = key
                arr = np.asarray(v, dtype=np.int64)
                stats = _cell_stats(arr, DS_GRID)
                bl = bootstrap_lbs(arr, DS_GRID, _rng32("boot", dsname, mode, tier, k, st))
                for d in DS_GRID:
                    stats[int(d)]["bootstrap_lb"] = round(bl[int(d)], 5)
                cells["%s|%s|%s|k%d|%s" % (dsname, mode, tier, k, st)] = stats
            report["cells"] = cells
            check("cells")

            # ---------------- guarantee curves (S3, d=1..12) ----------------
            curves = {}
            for (dsname, mode, tier, k, st), v in losses.items():
                if dsname != "S3":
                    continue
                arr = np.asarray(v, dtype=np.int64)
                if arr.size == 0:
                    continue
                cur = {int(d): round(float(np.count_nonzero(arr <= int(d)) / arr.size), 5)
                       for d in CURVE_DS}
                curves["%s|%s|k%d|%s" % (mode, tier, k, st)] = cur
            report["guarantee_curves_S3"] = curves
            check("curves")

            # ---------------- verdicts ----------------
            verdicts = []
            for dsname, ds, tag in eval_datasets:
                for mode in MODES:
                    for tier in TIERS:
                        for k in KS:
                            uni = cells["%s|%s|%s|k%d|uniform" % (dsname, mode, tier, k)]
                            bt = budget_table[dsname][k]
                            for variant in ("qa_global", "qa_floor1"):
                                qa = cells["%s|%s|%s|k%d|%s" % (dsname, mode, tier, k, variant)]
                                budget_ok = bt["budget_ok_global"] if variant == "qa_global" else bt["budget_ok_floor1"]
                                for d in DS_GRID:
                                    sig = _significance(uni[d], qa[d])
                                    n = qa[d]["n"]
                                    if not budget_ok:
                                        status = "UNDECIDABLE"
                                        reason = "budget_mismatch"
                                    elif n < MIN_N:
                                        status = "UNDECIDABLE"
                                        reason = "insufficient_n"
                                    elif not selfcheck_ok:
                                        status = "UNDECIDABLE"
                                        reason = "instrument_selfcheck_failed"
                                    elif sig["better"]:
                                        status = "PASS"
                                        reason = "qa_significantly_better"
                                    else:
                                        status = "FAIL"
                                        reason = "qa_not_significantly_better"
                                    verdicts.append({
                                        "dataset": dsname, "mode": mode, "tier": tier,
                                        "k": k, "variant": variant, "d": int(d),
                                        "uniform_point": uni[d]["point"],
                                        "qa_point": qa[d]["point"],
                                        "delta_pp": sig["delta_point"],
                                        "delta_wilson_lb": sig["delta_wilson_lb"],
                                        "ci_sep": sig["ci_sep"],
                                        "qa_worse_significant": sig["worse"],
                                        "status": status,
                                        "reason": reason,
                                        "n": n,
                                    })
            report["verdicts"] = verdicts
            check("verdicts")

            # best significant advantage / worst significant disadvantage
            adv = [v for v in verdicts if v["status"] == "PASS"]
            dis = [v for v in verdicts if v["qa_worse_significant"]]
            report["overall"] = {
                "max_advantage": ({
                    "max_pp": max(v["delta_pp"] for v in adv),
                    "cells": [v for v in adv if v["delta_pp"] == max(x["delta_pp"] for x in adv)],
                } if adv else None),
                "max_disadvantage": ({
                    "max_neg_pp": min(v["delta_pp"] for v in dis),
                    "cells": [v for v in dis if v["delta_pp"] == min(x["delta_pp"] for x in dis)],
                } if dis else None),
                "n_pass": len(adv),
                "n_fail": sum(1 for v in verdicts if v["status"] == "FAIL"),
                "n_undecidable": sum(1 for v in verdicts if v["status"] == "UNDECIDABLE"),
            }

            # ---------------- Pareto (S3) ----------------
            pareto = {}
            for mode in MODES:
                for tier in TIERS:
                    block = {}
                    for pd in (6, 1):
                        pts = []
                        # uniform byte cost: mean over placement seeds
                        for k in KS:
                            ubytes = 0
                            for sid, info in sess_data["S3"].items():
                                feats = info["feats"]
                                for seed in range(n_seeds):
                                    chosen = crash_model.place_uniform(feats, k, seed * 1000 + 17)
                                    ubytes += sum(f.bytes_logical for f in chosen)
                            ubytes_mean = ubytes / float(n_seeds) if n_seeds else 0.0
                            uni_cell = cells["S3|%s|%s|k%d|uniform" % (mode, tier, k)]
                            pts.append({
                                "strategy": "uniform", "k": k,
                                "cost_cp": budget_table["S3"][k]["uniform_total"],
                                "cost_bytes": round(ubytes_mean, 2),
                                "guarantee_lb": uni_cell[pd]["wilson_lb_one"],
                            })
                            for variant in ("qa_global", "qa_floor1"):
                                qbytes = sum(
                                    p.bytes_logical
                                    for sid, info in sess_data["S3"].items()
                                    for p in info["qa"][k]["%s_pts" % ("global" if variant == "qa_global" else "floor1")]
                                )
                                qa_cell = cells["S3|%s|%s|k%d|%s" % (mode, tier, k, variant)]
                                pts.append({
                                    "strategy": variant, "k": k,
                                    "cost_cp": budget_table["S3"][k]["%s_total" % ("qa_global" if variant == "qa_global" else "qa_floor1")],
                                    "cost_bytes": round(float(qbytes), 2),
                                    "guarantee_lb": qa_cell[pd]["wilson_lb_one"],
                                })
                        # 3-objective dominance: min cp, min bytes, max guarantee
                        for a in pts:
                            dominated = False
                            for b in pts:
                                if a is b:
                                    continue
                                if (b["cost_cp"] <= a["cost_cp"] and b["cost_bytes"] <= a["cost_bytes"]
                                        and b["guarantee_lb"] >= a["guarantee_lb"]
                                        and (b["cost_cp"] < a["cost_cp"]
                                             or b["cost_bytes"] < a["cost_bytes"]
                                             or b["guarantee_lb"] > a["guarantee_lb"])):
                                    dominated = True
                                    break
                            a["dominated"] = dominated
                        block["d%d" % pd] = pts
                    pareto["%s|%s" % (mode, tier)] = block
            report["pareto_S3"] = pareto
            check("pareto")

            # ---------------- red-first (P1 / P2) ----------------
            report["red_green"] = _red_green(report, sess_data, losses, cells, n_seeds)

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
# red-first proofs
# ---------------------------------------------------------------------------
def _red_green(report, sess_data, losses, cells, n_seeds) -> dict:
    out = {}

    def attempt(fn):
        try:
            fn()
            return {"raised": False, "trace": "assertion held -> no raise"}
        except AssertionError:
            return {"raised": True, "trace": traceback.format_exc()}

    # ---- P1: risk_conditioned|high, k=1, d=1 ----
    # The judgment criterion "q-adaptive significantly better than uniform" must be
    # able to go RED.  We use the *no-protection* q-adaptive as the genuine negative
    # control (place checkpoints ON the ranked dangerous step instead of its
    # pre-step), which must NOT beat uniform.  The *literal* "lowest q-hat
    # priority" permutation is computed too and reported: it does NOT provide a
    # null here, because the pre-step placement structure alone already lifts
    # P(L<=1) (a documented confound, see out["P1"]["literal_reverse_q"]).
    dsname, mode, tier, k, d = "S3", "risk_conditioned", "high", 1, 1
    sdata = sess_data[dsname]

    def _losses_for(place_fn):
        acc: list[int] = []
        for sid, info in sdata.items():
            feats, sp = info["feats"], info["sp"]
            q = info["q"]
            C = budget_count(feats, k)
            safe_pts = _to_points(place_fn(feats, q, C))
            for seed in range(n_seeds):
                cs = crash_model.generate_crashes(feats, mode, tier, seed)
                if not cs.y_phys:
                    continue
                for f in cs.y_phys:
                    c = loss_metric.Point(f.session_id, f.window_index, f.seq, f.bytes_logical)
                    acc.append(loss_metric.loss_for_crash(
                        c, safe_pts, sp, loss_metric.CALIBER_SESSION_START))
        return np.asarray(acc, dtype=np.int64)

    at_arr = _losses_for(lambda fe, fq, C: place_q(fe, fq, C, "global", at_step=True))
    rev_arr = _losses_for(lambda fe, fq, C: place_q(fe, fq, C, "global", reverse=True))
    at_stats = _cell_stats(at_arr, (d,))[d]
    rev_stats = _cell_stats(rev_arr, (d,))[d]
    uni_stats = cells["%s|%s|%s|k%d|uniform" % (dsname, mode, tier, k)][d]
    fwd_stats = cells["%s|%s|%s|k%d|qa_global" % (dsname, mode, tier, k)][d]
    at_sig = _significance(uni_stats, at_stats)
    rev_sig = _significance(uni_stats, rev_stats)
    fwd_sig = _significance(uni_stats, fwd_stats)

    def p1_red():
        # claim: no-protection q-adaptive significantly better -> must NOT hold
        assert at_sig["better"], (
            "RED(P1) must raise: no-protection q-adaptive not significantly better "
            "(delta_wilson_lb=%.4f, ci_sep=%s)" % (at_sig["delta_wilson_lb"], at_sig["ci_sep"]))

    def p1_green():
        assert fwd_sig["better"], (
            "GREEN(P1): forward q-adaptive must be significantly better "
            "(delta_wilson_lb=%.4f, ci_sep=%s)" % (fwd_sig["delta_wilson_lb"], fwd_sig["ci_sep"]))

    r1, g1 = attempt(p1_red), attempt(p1_green)
    out["P1"] = {
        "cell": {"dataset": dsname, "mode": mode, "tier": tier, "k": k, "d": d},
        "negative_control": "q-adaptive WITHOUT pre-step protection (place on the dangerous step itself)",
        "uniform": uni_stats,
        "forward_qa": fwd_stats,
        "no_protection_qa": at_stats,
        "forward_sig": fwd_sig,
        "no_protection_sig": at_sig,
        "literal_reverse_q": {
            "label": "lowest q-hat priority, pre-step rule (literal spec reading)",
            "stats": rev_stats,
            "sig": rev_sig,
            "note": "does NOT raise: pre-step structure alone lifts P(L<=1); kept as a documented confound",
        },
        "red_raised": r1["raised"], "red_trace": r1["trace"],
        "green_passed": not g1["raised"], "green_trace": g1["trace"],
        "pair_ok": bool(r1["raised"] and not g1["raised"]),
    }

    # ---- P2: uniform_crash|high, k=1, d=1; q-adaptive must NOT be better ----
    mode2 = "uniform_crash"
    uni2 = cells["%s|%s|%s|k%d|uniform" % (dsname, mode2, tier, k)][d]
    qa2 = cells["%s|%s|%s|k%d|qa_global" % (dsname, mode2, tier, k)][d]
    sig2 = _significance(uni2, qa2)
    no_adv = bool(abs(sig2["delta_point"]) < SIG_PP or not sig2["ci_sep"])

    def p2_red():
        assert sig2["better"], (
            "RED(P2) must raise: q-adaptive not significantly better under uniform_crash "
            "(delta_point=%.4f, delta_lb=%.4f, ci_sep=%s)"
            % (sig2["delta_point"], sig2["delta_wilson_lb"], sig2["ci_sep"]))

    def p2_green():
        assert no_adv, (
            "GREEN(P2): no significant advantage expected under uniform_crash "
            "(delta_point=%.4f, ci_sep=%s)" % (sig2["delta_point"], sig2["ci_sep"]))

    r2, g2 = attempt(p2_red), attempt(p2_green)
    out["P2"] = {
        "cell": {"dataset": dsname, "mode": mode2, "tier": tier, "k": k, "d": d},
        "uniform": uni2, "qa_global": qa2, "sig": sig2,
        "red_raised": r2["raised"], "red_trace": r2["trace"],
        "green_passed": not g2["raised"], "green_trace": g2["trace"],
        "pair_ok": bool(r2["raised"] and not g2["raised"]),
    }
    out["all_pairs_ok"] = bool(out["P1"]["pair_ok"] and out["P2"]["pair_ok"])

    os.makedirs(report["out"], exist_ok=True)
    with open(os.path.join(report["out"], "RED.log"), "w", encoding="utf-8") as fh:
        fh.write("=== RED(P1): assert no-protection q-adaptive significantly better than uniform "
                 "(risk_conditioned|high, k=1, d=1) ===\n")
        fh.write(out["P1"]["red_trace"] + "\n\n")
        fh.write("--- P1 literal reverse-q (documented confound) ---\n")
        fh.write("significantly better than uniform? %s (delta_lb=%.4f, ci_sep=%s)\n"
                 % (rev_sig["better"], rev_sig["delta_wilson_lb"], rev_sig["ci_sep"]))
        fh.write(out["P1"]["literal_reverse_q"]["note"] + "\n\n")
        fh.write("=== RED(P2): assert q-adaptive significantly better than uniform "
                 "(uniform_crash|high, k=1, d=1) ===\n")
        fh.write(out["P2"]["red_trace"] + "\n\n")
    with open(os.path.join(report["out"], "GREEN.log"), "w", encoding="utf-8") as fh:
        fh.write("GREEN(P1) forward q-adaptive better: %s\n" % out["P1"]["green_passed"])
        fh.write("  delta_point=%.4f delta_wilson_lb=%.4f ci_sep=%s\n" % (
            fwd_sig["delta_point"], fwd_sig["delta_wilson_lb"], fwd_sig["ci_sep"]))
        fh.write("GREEN(P2) no significant advantage under uniform_crash: %s\n" % out["P2"]["green_passed"])
        fh.write("  delta_point=%.4f ci_sep=%s\n" % (sig2["delta_point"], sig2["ci_sep"]))
    return out


# ---------------------------------------------------------------------------
# finalize: JSON + SUMMARY.md
# ---------------------------------------------------------------------------
def _fmt_keycell(v: Mapping[str, Any]) -> str:
    return "point=%.4f LB=%.4f CI=[%.4f,%.4f]" % (
        v["point"], v["wilson_lb_one"], v["wilson_ci"][0], v["wilson_ci"][1])


def _find_verdict(report, dataset, mode, tier, k, variant, d):
    for v in report.get("verdicts", []):
        if (v["dataset"] == dataset and v["mode"] == mode and v["tier"] == tier
                and v["k"] == k and v["variant"] == variant and v["d"] == d):
            return v
    return None


def _finalize(report: dict, out_dir: str) -> None:
    os.makedirs(out_dir, exist_ok=True)
    _write_json(os.path.join(out_dir, "w48b_results.json"), report)

    lines: list[str] = []
    lines.append("# W48-b 等打点预算对照（q-adaptive vs uniform-k）— summary")
    lines.append("status=**%s** elapsed_s=%s wall_ok=%s | cap: %s"
                 % (report.get("status"), report.get("elapsed_s"),
                    report.get("wall_ok"), report.get("claim_cap")))
    sc = report.get("instrument_selfcheck")
    if sc:
        lines.append("")
        lines.append("## 器械自检（S3 danger_front - uniform P(L<=1), %d seeds, ±%.2f）"
                     % (sc["n_seeds"], SELFCHECK_TOL))
        for key, g in sc["gaps"].items():
            m = "n/a" if g["measured"] is None else "%.4f" % g["measured"]
            dl = "n/a" if g["delta"] is None else "%+.4f" % g["delta"]
            lines.append("- %s: measured=%s ref=%s delta=%s within=%s (n=%s)"
                         % (key, m, g["ref"], dl, g["within_tol"], g["n"]))
        lines.append("selfcheck_ok=**%s**" % sc["ok"])
    bt = report.get("budget_table")
    if bt:
        lines.append("")
        lines.append("## 预算表（uniform / qa_global / qa_floor1 实际数；括号=相对误差）")
        for dsname, ks in bt.items():
            parts = []
            for k in sorted(ks, key=lambda x: int(x)):
                b = ks[k]
                parts.append("k%s:%s/%s(%.3f)/%s(%.3f)"
                             % (k, b["uniform_total"], b["qa_global_total"],
                                b["rel_err_global"], b["qa_floor1_total"], b["rel_err_floor1"]))
            lines.append("- %s: %s" % (dsname, " ".join(parts)))
    cells = report.get("cells", {})
    def getcell(ds, mode, tier, k, st, d):
        c = cells.get("%s|%s|%s|k%d|%s" % (ds, mode, tier, k, st))
        return c.get(str(d), c.get(d)) if c else None
    if cells:
        lines.append("")
        lines.append("## 关键格 S3 risk_conditioned|high k=1（点估计 / Wilson 单侧 LB）")
        for d in (6, 1):
            u = getcell("S3", "risk_conditioned", "high", 1, "uniform", d)
            g = getcell("S3", "risk_conditioned", "high", 1, "qa_global", d)
            f = getcell("S3", "risk_conditioned", "high", 1, "qa_floor1", d)
            if u and g and f:
                lines.append("- d=%d uniform %.4f/%.4f | qa_global %.4f/%.4f (Δ%+.4f) | qa_floor1 %.4f/%.4f (Δ%+.4f)"
                             % (d, u["point"], u["wilson_lb_one"], g["point"], g["wilson_lb_one"],
                                g["point"] - u["point"], f["point"], f["wilson_lb_one"], f["point"] - u["point"]))
        u = getcell("S3", "uniform_crash", "high", 1, "uniform", 1)
        g = getcell("S3", "uniform_crash", "high", 1, "qa_global", 1)
        f = getcell("S3", "uniform_crash", "high", 1, "qa_floor1", 1)
        if u and g and f:
            lines.append("- 阴性对照 uniform_crash|high d=1: uniform %.4f | qa_global %.4f (Δ%+.4f) | qa_floor1 %.4f (Δ%+.4f)"
                         % (u["point"], g["point"], g["point"] - u["point"], f["point"], f["point"] - u["point"]))
    ov = report.get("overall")
    if ov:
        lines.append("")
        lines.append("## 判决概览")
        ma, md = ov.get("max_advantage"), ov.get("max_disadvantage")
        if ma:
            c = ma["cells"][0]
            lines.append("- 最大显著优势 **%+.4f** @ %s|%s|%s k=%d %s d=%d"
                         % (ma["max_pp"], c["dataset"], c["mode"], c["tier"], c["k"], c["variant"], c["d"]))
        else:
            lines.append("- 最大显著优势: 无 PASS 格")
        if md:
            c = md["cells"][0]
            lines.append("- 最大显著劣势 **%+.4f** @ %s|%s|%s k=%d %s d=%d"
                         % (md["max_neg_pp"], c["dataset"], c["mode"], c["tier"], c["k"], c["variant"], c["d"]))
        else:
            lines.append("- 最大显著劣势: 无")
        lines.append("- PASS %d / FAIL %d / UNDECIDABLE %d"
                     % (ov["n_pass"], ov["n_fail"], ov["n_undecidable"]))
    rg = report.get("red_green")
    if rg:
        lines.append("")
        lines.append("## 红先证（RED 必抛 / GREEN 必过）")
        lines.append("- P1 rc|high d=1: RED raised=%s GREEN passed=%s pair_ok=%s（负控=无保护语义·打在危险步本身）"
                     % (rg["P1"]["red_raised"], rg["P1"]["green_passed"], rg["P1"]["pair_ok"]))
        lr = rg["P1"].get("literal_reverse_q")
        if lr:
            lines.append("  字面 reverse-q（最低 q 优先）significantly_better=%s（结构性 confound，如实登记）"
                         % lr["sig"]["better"])
        lines.append("- P2 uc|high d=1: RED raised=%s GREEN passed=%s pair_ok=%s"
                     % (rg["P2"]["red_raised"], rg["P2"]["green_passed"], rg["P2"]["pair_ok"]))
        lines.append("- all_pairs_ok=**%s**" % rg.get("all_pairs_ok"))
    par = report.get("pareto_S3")
    if par:
        lines.append("")
        lines.append("## Pareto S3（d=6 主 / d=1 辅；3-目标支配 cp↓/bytes↓/LB↑）")
        for key in ("risk_conditioned|high", "uniform_crash|high"):
            for pd in ("d6", "d1"):
                pts = par.get(key, {}).get(pd)
                if not pts:
                    continue
                dom = sum(1 for p in pts if p["dominated"])
                short = {"uniform": "uni", "qa_global": "qag", "qa_floor1": "qaf"}
                front = ["%s-k%d(cp%s,B%s,%.4f)" % (short.get(p["strategy"], p["strategy"][:3]),
                                                    p["k"], p["cost_cp"], p["cost_bytes"], p["guarantee_lb"])
                         for p in pts if not p["dominated"]]
                lines.append("- %s %s dominated=%d/%d frontier=[%s]"
                             % (key, pd, dom, len(pts), "; ".join(front)))
    lines.append("")
    lines.append("## 诚实边界")
    lines.append("- model-conditional：受声明崩溃模型约束；不推真实世界/不宣称产品可用/不宣称因果。")
    lines.append("- q̂ tier-blind（中性先验 risk_score medium；审计 tied to h，rate 分离弱→仅排序器用）；"
                 "主 MC=%d seeds / 自检=%d seeds。"
                 % (report.get("seeds_fixed", {}).get("main_n_seeds"),
                    report.get("seeds_fixed", {}).get("selfcheck_n_seeds")))
    lines.append("- 短 horizon（d=1）q 买保护；长 horizon（d=6）集中打点可能反损（如实登记显著劣势）。")
    lines.append("- 三值：[已证实]=脚本直算（本器械内）；未做独立第三方复算。")

    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


# ---------------------------------------------------------------------------
# standalone entry
# ---------------------------------------------------------------------------
def main(argv=None) -> int:
    import argparse
    import datetime as _dt

    ap = argparse.ArgumentParser(description="W48-b equal-budget experiment")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--seeds", type=int, default=60)
    ap.add_argument("--selfcheck-seeds", type=int, default=40)
    ap.add_argument("--deadline-s", type=float, default=110.0)
    args = ap.parse_args(argv)

    if args.out is None:
        tag = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        args.out = os.path.join(WORKSPACE, "evidence", "tasks", "f38", "f38b_w48_b_%s" % tag)

    rep = run(args.base, args.out, n_seeds=args.seeds,
              n_seeds_selfcheck=args.selfcheck_seeds, deadline_s=args.deadline_s)
    print("[w48b] status=%s elapsed=%.1fs selfcheck_ok=%s red_green_ok=%s out=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1),
             (rep.get("instrument_selfcheck") or {}).get("ok"),
             (rep.get("red_green") or {}).get("all_pairs_ok"), args.out))
    ok = rep.get("status") == "completed"
    return 0 if ok else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        print("INTERNAL_ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
