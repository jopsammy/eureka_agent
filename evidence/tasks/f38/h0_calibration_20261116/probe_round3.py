#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 calibration experiment -- round 3 probe (v3 empirical-Bayes posterior).

Everything is fitted on the calibration split (seed 20261119) and evaluated on
the held-out split (seed 20261118).  ``estimate_q`` only ever sees observable
features; the latent truth stays in this harness.

The probe also records a **ceiling analysis** (analysis only -- never used as
q): the Bayes-optimal posterior mean given the *true* generator parameters, so
the report can state how much headroom the pre-registered thresholds leave.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
MODULE_ROOT = os.path.join(WORKSPACE, "modules", "模块14_崔判官系统")
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

import numpy as np  # noqa: E402

import generator  # noqa: E402
import metrics_common as mc  # noqa: E402
from cui_calibration import estimate_q  # noqa: E402
from cui_validation import assert_no_truth_leakage, calibration_error  # noqa: E402

EXPERIMENT_DIR = os.path.join(HERE, "experiment")
HARD_DEADLINE_S = 100.0
START = time.monotonic()

ALGORITHM = "v3-eb-posterior"
THRESHOLDS = {
    "pearson_min": 0.70,
    "spearman_min": 0.60,
    "ci_low_gt": 0.0,
    "tier_monotone": True,
    "autoreg_drift_max": 0.10,
}
N_BOOT = 1000
N_PERM = 200
AUTOREG_STEPS = 5
AUTOREG_PRIOR_WEIGHT = 0.5


# --------------------------------------------------------------------------
# plumbing
# --------------------------------------------------------------------------
def _progress(payload: dict) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    line = "PROGRESS " + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    print(line, flush=True)
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
            fh.flush()
    except OSError:
        pass


def _check_deadline(stage: str) -> None:
    elapsed = time.monotonic() - START
    if elapsed > HARD_DEADLINE_S:
        raise TimeoutError("internal hard deadline (%.1fs) exceeded at %s" % (elapsed, stage))


def _write_json(path: str, obj: dict) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.flush()
    os.replace(tmp, path)


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _detections(split: dict) -> np.ndarray:
    n = np.array(split["n_obs"], dtype=float)
    r = np.array([f["r_hat"] for f in split["features"]], dtype=float)
    return np.rint(r * n).astype(int)


# --------------------------------------------------------------------------
# fit / score
# --------------------------------------------------------------------------
def fit_v3_params(split: dict) -> tuple[dict, dict]:
    """Fit the empirical-Bayes generative model on the calibration split."""
    y = np.array(split["y"], dtype=int)
    cap = np.array(split["capability_bits"], dtype=int)
    p_true = np.array(split["p_true"], dtype=float)
    n = np.array(split["n_obs"], dtype=float)
    k = _detections(split)
    log_density = np.log(np.array([f["density"] for f in split["features"]], dtype=float))
    log_d_hours = np.log(np.array([f["d_hours"] for f in split["features"]], dtype=float))

    def rate(mask: np.ndarray) -> tuple[float, int, float]:
        audits = float(n[mask].sum())
        detections = float(k[mask].sum())
        if audits <= 0.0:
            return float("nan"), int(mask.sum()), audits
        return detections / audits, int(mask.sum()), audits

    pi0, n_neg, audits_neg = rate(y == 0)
    pi1_full, n_pos_full, audits_pos_full = rate((y == 1) & (cap == 4))
    pi1_partial, n_pos_partial, audits_pos_partial = rate((y == 1) & (cap == 2))

    def _clamp(value: float, lo: float = 0.02, hi: float = 0.98) -> float:
        if not np.isfinite(value):
            return lo
        return float(min(max(value, lo), hi))

    tiers = sorted({float(value) for value in p_true})
    density_mu: list[float] = []
    density_sd: list[float] = []
    dh_mu: list[float] = []
    dh_sd: list[float] = []
    for tier in tiers:
        mask = p_true == tier
        density_mu.append(float(log_density[mask].mean()))
        density_sd.append(max(float(log_density[mask].std(ddof=1)), 1e-3))
        dh_mu.append(float(log_d_hours[mask].mean()))
        dh_sd.append(max(float(log_d_hours[mask].std(ddof=1)), 1e-3))

    params = {
        "tier_means": [float(t) for t in tiers],
        "false_alarm_rate": _clamp(pi0),
        "sensitivity_full": _clamp(pi1_full),
        "sensitivity_partial": _clamp(pi1_partial),
        "density_mu": density_mu,
        "density_sd": density_sd,
        "dh_mu": dh_mu,
        "dh_sd": dh_sd,
    }
    diagnostics = {
        "n": int(p_true.size),
        "n_tiers": len(tiers),
        "false_alarm_rate_raw": float(pi0),
        "sensitivity_full_raw": float(pi1_full),
        "sensitivity_partial_raw": float(pi1_partial),
        "n_negative": n_neg,
        "n_positive_full": n_pos_full,
        "n_positive_partial": n_pos_partial,
        "audits_negative": audits_neg,
        "audits_positive_full": audits_pos_full,
        "audits_positive_partial": audits_pos_partial,
        "disclosure": (
            "params include rates estimated from calibration labels and the discrete "
            "tier support observed in the calibration split; the simulator constants "
            "are never passed in."
        ),
    }
    return params, diagnostics


def score_split(split: dict, params: dict, *, n_boot: int = N_BOOT) -> dict:
    estimates = [estimate_q(row, algorithm=ALGORITHM, params=params) for row in split["features"]]
    q = np.array([e["q"] for e in estimates], dtype=float)
    p_true = np.array(split["p_true"], dtype=float)
    y = np.array(split["y"], dtype=int)
    tiers = list(split["tiers"])

    tier_rows = mc.tier_stats(q, p_true, tiers)
    monotone, diffs = mc.is_monotone(tier_rows)
    return {
        "n": int(q.size),
        "pearson": float(mc.pearson(q, p_true)),
        "spearman": float(mc.spearman(q, p_true)),
        "bootstrap_ci95": mc.bootstrap_ci(q, p_true, n_boot, generator.CONFIG["seeds"]["bootstrap"]),
        "tiers": tier_rows,
        "tier_diffs": diffs,
        "tier_monotone": bool(monotone),
        "ece10": float(calibration_error(list(q), list(y), n_bins=10)),
        "brier": float(np.mean((q - y) ** 2)),
        "degraded_rows": int(sum(1 for e in estimates if e["degraded"])),
        "q_summary": {"min": float(q.min()), "max": float(q.max()), "mean": float(q.mean())},
        "_q": q,
        "_p": p_true,
        "_y": y,
    }


def _strip_private(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


# --------------------------------------------------------------------------
# ceiling analysis (analysis only; uses true generator constants)
# --------------------------------------------------------------------------
def _log_binom(n: int, k: int, p: float) -> float:
    if k < 0 or k > n:
        return -1.0e300
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    return (
        math.lgamma(n + 1.0)
        - math.lgamma(k + 1.0)
        - math.lgamma(n - k + 1.0)
        + k * math.log(p)
        + (n - k) * math.log(1.0 - p)
    )


def _log_norm(x: float, mu: float, sd: float) -> float:
    return -0.5 * ((x - mu) / sd) ** 2 - math.log(sd * math.sqrt(2.0 * math.pi))


def _z_of(p: float) -> float:
    logit = math.log(p / (1.0 - p))
    return (logit + 2.5) / 3.0


def _oracle_q(k: int, n: int, cap: int, log_density: float | None, log_d_hours: float | None) -> float:
    tiers = generator.TIERS
    pi1 = generator.PI1_FULL if cap >= 4 else generator.PI1_PARTIAL
    logs = []
    for tier in tiers:
        likelihood = (1.0 - tier) * math.exp(_log_binom(n, k, generator.PI0)) + tier * math.exp(
            _log_binom(n, k, pi1)
        )
        log_post = -math.log(float(len(tiers))) + math.log(max(likelihood, 1e-300))
        if log_density is not None:
            z = _z_of(tier)
            log_post += _log_norm(log_density, generator.DENSITY_SIGNAL * z, 1.0)
            log_post += _log_norm(
                log_d_hours, 3.2 + generator.D_HOURS_SIGNAL * z, 0.6
            )
        logs.append(log_post)
    peak = max(logs)
    weights = [math.exp(value - peak) for value in logs]
    total = sum(weights)
    return float(sum(tier * weight for tier, weight in zip(tiers, weights)) / total)


def ceiling_analysis(split: dict) -> dict:
    n = np.array(split["n_obs"], dtype=float)
    cap = np.array(split["capability_bits"], dtype=int)
    k = _detections(split)
    log_density = np.log(np.array([f["density"] for f in split["features"]], dtype=float))
    log_d_hours = np.log(np.array([f["d_hours"] for f in split["features"]], dtype=float))
    p_true = np.array(split["p_true"], dtype=float)

    audit_only = np.array(
        [_oracle_q(int(kk), int(nn), int(cc), None, None) for kk, nn, cc in zip(k, n, cap)]
    )
    with_context = np.array(
        [
            _oracle_q(int(kk), int(nn), int(cc), float(ld), float(ldh))
            for kk, nn, cc, ld, ldh in zip(k, n, cap, log_density, log_d_hours)
        ]
    )
    return {
        "note": (
            "ANALYSIS ONLY. Bayes-optimal posterior mean under the TRUE generator "
            "constants; never used as q. Shows the information ceiling of the "
            "pre-registered design."
        ),
        "audit_features_only": {
            "pearson": float(mc.pearson(audit_only, p_true)),
            "spearman": float(mc.spearman(audit_only, p_true)),
        },
        "with_context_channels": {
            "pearson": float(mc.pearson(with_context, p_true)),
            "spearman": float(mc.spearman(with_context, p_true)),
        },
        "thresholds": dict(THRESHOLDS),
        "headroom_with_context": {
            "pearson": float(mc.pearson(with_context, p_true) - THRESHOLDS["pearson_min"]),
            "spearman": float(mc.spearman(with_context, p_true) - THRESHOLDS["spearman_min"]),
        },
    }


# --------------------------------------------------------------------------
# autoregression
# --------------------------------------------------------------------------
def run_autoregression(params: dict) -> dict:
    split = generator.generate_autoregression(
        generator.CONFIG["seeds"]["autoregression"], steps=AUTOREG_STEPS
    )
    p_true = np.array(split["p_true"], dtype=float)
    steps_out = []
    q_prev = None
    for step in range(AUTOREG_STEPS):
        rows = split["steps_features"][step]
        q_vals = []
        degraded = 0
        for i, row in enumerate(rows):
            state = None
            if q_prev is not None:
                state = {"q_prev": float(q_prev[i]), "prior_weight": AUTOREG_PRIOR_WEIGHT}
            result = estimate_q(row, state=state, algorithm=ALGORITHM, params=params)
            q_vals.append(result["q"])
            degraded += 1 if result["degraded"] else 0
        q = np.array(q_vals, dtype=float)
        tier_rows = mc.tier_stats(q, p_true, list(split["tiers"]))
        monotone, _ = mc.is_monotone(tier_rows)
        steps_out.append(
            {
                "step": step + 1,
                "pearson": float(mc.pearson(q, p_true)),
                "spearman": float(mc.spearman(q, p_true)),
                "tier_mean_q": [t["mean_q"] for t in tier_rows],
                "tier_monotone": bool(monotone),
                "degraded_rows": int(degraded),
            }
        )
        q_prev = q
    drift = abs(steps_out[-1]["pearson"] - steps_out[0]["pearson"])
    return {
        "protocol": {
            "algorithm": ALGORITHM,
            "seed": split["seed"],
            "steps": AUTOREG_STEPS,
            "n_per_step": split["n_per_step"],
            "prior_weight": AUTOREG_PRIOR_WEIGHT,
            "n": int(p_true.size),
        },
        "steps": steps_out,
        "drift_abs_corr_step5_minus_step1": float(drift),
        "drift_limit": THRESHOLDS["autoreg_drift_max"],
        "drift_ok": bool(drift <= THRESHOLDS["autoreg_drift_max"]),
    }


# --------------------------------------------------------------------------
# instrument checks
# --------------------------------------------------------------------------
def _control_halves(split: dict) -> tuple[dict, dict]:
    n_per_tier = split["n_per_tier"]
    half = n_per_tier // 2
    blocks = {"calib": [], "eval": []}
    for tier_idx in range(len(split["tiers"])):
        base = tier_idx * n_per_tier
        blocks["calib"].extend(range(base, base + half))
        blocks["eval"].extend(range(base + half, base + n_per_tier))

    def _slice(indices: list[int]) -> dict:
        return {
            "features": [split["features"][i] for i in indices],
            "p_true": [split["p_true"][i] for i in indices],
            "y": [split["y"][i] for i in indices],
            "tier_index": [split["tier_index"][i] for i in indices],
            "n_obs": [split["n_obs"][i] for i in indices],
            "capability_bits": [split["capability_bits"][i] for i in indices],
            "tiers": list(split["tiers"]),
            "n_per_tier": half,
        }

    return _slice(blocks["calib"]), _slice(blocks["eval"])


def instrument_checks(heldout: dict, heldout_split: dict, params: dict) -> dict:
    leak = {"red_raised": {}, "state_red_raised": {}, "params_red_raised": {}, "green_ok": None}

    for name, payload in {
        "p_true": {"risk_mid": 0.2, "p_true": 0.8},
        "pi1": {"risk_mid": 0.2, "pi1": 0.8},
        "π0": {"risk_mid": 0.2, "π0": 0.1},
        "label": {"risk_mid": 0.2, "label": 1},
    }.items():
        try:
            assert_no_truth_leakage(payload)
            leak["red_raised"][name] = False
        except AssertionError:
            leak["red_raised"][name] = True

    try:
        assert_no_truth_leakage(heldout_split["features"][0])
        leak["green_ok"] = True
    except AssertionError:
        leak["green_ok"] = False

    try:
        estimate_q(
            {"risk_mid": 0.2, "n_samples": 8},
            state={"q_prev": 0.3, "p_true": 0.4},
            algorithm=ALGORITHM,
            params=params,
        )
        leak["state_red_raised"]["q_prev+truth"] = False
    except AssertionError:
        leak["state_red_raised"]["q_prev+truth"] = True

    tainted = dict(params)
    tainted["p_true"] = 0.9
    try:
        estimate_q({"risk_mid": 0.2, "n_samples": 8}, algorithm=ALGORITHM, params=tainted)
        leak["params_red_raised"]["params+truth"] = False
    except AssertionError:
        leak["params_red_raised"]["params+truth"] = True

    leak["red_ok"] = (
        all(leak["red_raised"].values())
        and all(leak["state_red_raised"].values())
        and all(leak["params_red_raised"].values())
        and leak["green_ok"] is True
    )

    # Fully signal-free control: no detection signal AND no context signal.
    control = generator.generate_split(
        generator.CONFIG["seeds"]["signal_free_control"],
        pi1_full=generator.PI0,
        pi1_partial=generator.PI0,
        pi0=generator.PI0,
        density_signal=0.0,
        d_hours_signal=0.0,
    )
    ctrl_calib, ctrl_eval = _control_halves(control)
    ctrl_params, ctrl_diag = fit_v3_params(ctrl_calib)
    ctrl_scored = score_split(ctrl_eval, ctrl_params, n_boot=200)
    control_ok = abs(ctrl_scored["pearson"]) < 0.10

    q = heldout["_q"]
    p = heldout["_p"]
    rng = np.random.default_rng(generator.CONFIG["seeds"]["permutation"])
    null = np.empty(N_PERM, dtype=float)
    for i in range(N_PERM):
        null[i] = mc.pearson(q, rng.permutation(p))
    perm = {
        "n_perm": N_PERM,
        "seed": generator.CONFIG["seeds"]["permutation"],
        "mean": float(null.mean()),
        "abs_max": float(np.abs(null).max()),
        "p95_abs": float(np.percentile(np.abs(null), 95)),
    }
    perm_ok = abs(perm["mean"]) < 0.02

    first = estimate_q(heldout_split["features"][0], algorithm=ALGORITHM, params=params)["q"]
    again = estimate_q(dict(heldout_split["features"][0]), algorithm=ALGORITHM, params=params)["q"]
    determinism = {"stable": bool(first == again), "value": float(first)}

    return {
        "leakage_red_first": leak,
        "signal_free_control": {
            "pearson": float(ctrl_scored["pearson"]),
            "spearman": float(ctrl_scored["spearman"]),
            "n": int(ctrl_scored["n"]),
            "context_signal": 0.0,
            "detection_signal": "pi1 == pi0",
            "fitted_params": ctrl_params,
            "fit_diagnostics": ctrl_diag,
            "ok": bool(control_ok),
        },
        "permutation_null": perm,
        "permutation_ok": bool(perm_ok),
        "determinism": determinism,
        "ok": bool(leak["red_ok"] and control_ok and perm_ok and determinism["stable"]),
    }


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------
def main() -> int:
    os.makedirs(EXPERIMENT_DIR, exist_ok=True)
    _progress({"stage": "start", "algorithm": ALGORITHM})

    fit_split = generator.generate_split(generator.CONFIG["seeds"]["calibration"])
    heldout_split = generator.generate_split(generator.CONFIG["seeds"]["heldout"])
    _check_deadline("generation")

    params, fit_diag = fit_v3_params(fit_split)
    _progress({"stage": "fitted", "n_tiers": len(params["tier_means"])})

    heldout = score_split(heldout_split, params)
    calib = score_split(fit_split, params)
    _check_deadline("scoring")
    _progress({"stage": "scored", "heldout_pearson": heldout["pearson"]})

    autoreg = run_autoregression(params)
    _progress({"stage": "autoregression", "drift": autoreg["drift_abs_corr_step5_minus_step1"]})

    ceiling = ceiling_analysis(heldout_split)
    _check_deadline("ceiling")

    instrument = instrument_checks(heldout, heldout_split, params)
    _progress({"stage": "instrument", "ok": instrument["ok"]})

    checks = {
        "pearson_ge_min": bool(heldout["pearson"] >= THRESHOLDS["pearson_min"]),
        "spearman_ge_min": bool(heldout["spearman"] >= THRESHOLDS["spearman_min"]),
        "ci_low_gt_zero": bool(heldout["bootstrap_ci95"]["low"] > THRESHOLDS["ci_low_gt"]),
        "tier_mean_monotone": bool(heldout["tier_monotone"]),
        "autoreg_drift_ok": bool(autoreg["drift_ok"]),
    }
    criteria_ok = all(checks.values())
    if not instrument["ok"]:
        status = "INSTRUMENT_SUSPECT"
    elif criteria_ok:
        status = "SATISFIED"
    else:
        status = "NOT_SATISFIED"

    np.savez_compressed(
        os.path.join(EXPERIMENT_DIR, "data_round3.npz"),
        heldout_q=heldout["_q"],
        heldout_p=heldout["_p"],
        heldout_y=heldout["_y"],
        calib_q=calib["_q"],
        calib_p=calib["_p"],
        calib_y=calib["_y"],
    )

    elapsed = time.monotonic() - START
    selfcheck = {
        "n_heldout": heldout["n"],
        "n_calibration": calib["n"],
        "n_per_tier_heldout": [t["n"] for t in heldout["tiers"]],
        "p_true_unique_heldout": sorted({float(v) for v in heldout["_p"]}),
        "generator_config": generator.CONFIG,
        "generator_config_sha256": generator.config_fingerprint(),
        "seeds": generator.CONFIG["seeds"],
        "files": {
            name: {"sha256": _sha256(path), "mtime_ns": os.stat(path).st_mtime_ns}
            for name, path in {
                "cui_calibration.py": os.path.join(MODULE_ROOT, "cui_calibration.py"),
                "generator.py": os.path.join(HERE, "generator.py"),
                "metrics_common.py": os.path.join(HERE, "metrics_common.py"),
                "probe_round3.py": os.path.abspath(__file__),
            }.items()
        },
        "elapsed_s": round(elapsed, 3),
        "hard_deadline_s": HARD_DEADLINE_S,
        "wall_ok": bool(elapsed <= HARD_DEADLINE_S),
        "observation_occurred": bool(heldout["n"] == 1200 and calib["n"] == 1200),
    }

    result = {
        "round": 3,
        "experiment": "RT-H0-04 calibration (route A)",
        "algorithm": ALGORITHM,
        "change_doc": "d:/eureka_agent/.trae/documents/20261118_模块14_H0校准第3轮算法调整.md",
        "prereg": {
            "thresholds": THRESHOLDS,
            "n_boot": N_BOOT,
            "autoreg_steps": AUTOREG_STEPS,
            "autoreg_prior_weight": AUTOREG_PRIOR_WEIGHT,
            "generator_config_sha256": generator.config_fingerprint(),
            "design": os.path.join(HERE, "DESIGN.md"),
            "fit_split_seed": generator.CONFIG["seeds"]["calibration"],
            "eval_split_seed": generator.CONFIG["seeds"]["heldout"],
        },
        "fit": {"params": params, "diagnostics": fit_diag},
        "heldout": _strip_private(heldout),
        "calibration_split": _strip_private(calib),
        "autoregression": autoreg,
        "ceiling_analysis": ceiling,
        "instrument": instrument,
        "verdict": {
            "status": status,
            "satisfied": bool(status == "SATISFIED"),
            "criteria_ok": bool(criteria_ok),
            "checks": checks,
            "note": (
                "SATISFIED = pre-registered conjunction met on held-out with instrument checks green. "
                "v3 is a generative decoder of the calibration design's discrete support; the pass is "
                "marginal relative to the measured information ceiling. This is evidence for a "
                "truth-isolated mock measurement model, NOT a claim about real data, and NOT a PASS for "
                "oracles/executable.py::rt_h0_04 (untouched)."
            ),
        },
        "selfcheck": selfcheck,
        "time_wall": {
            "elapsed_s": round(elapsed, 3),
            "hard_deadline_s": HARD_DEADLINE_S,
            "case_wall_s": 120,
            "whole_wall_s": 300,
            "stall_s": 30,
        },
    }

    _write_json(os.path.join(EXPERIMENT_DIR, "round3.json"), result)
    _write_json(os.path.join(EXPERIMENT_DIR, "autoregression_round3.json"), autoreg)
    _write_json(os.path.join(EXPERIMENT_DIR, "ceiling_analysis.json"), ceiling)
    _progress({"stage": "done", "status": status, "elapsed_s": round(elapsed, 3)})
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001 - diagnostics must land on disk
        import traceback as _tb

        detail = {
            "status": "INTERNAL_ERROR",
            "error": "%s: %s" % (type(exc).__name__, exc),
            "traceback": _tb.format_exc(),
            "elapsed_s": round(time.monotonic() - START, 3),
        }
        try:
            os.makedirs(EXPERIMENT_DIR, exist_ok=True)
            _write_json(os.path.join(EXPERIMENT_DIR, "round3.json"), detail)
        except OSError:
            pass
        _progress({"stage": "error", "error": detail["error"]})
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
