#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 calibration experiment -- round 2 probe (v2 calibrated logit map).

Split discipline (DESIGN.md, pre-registered):

* parameters are fitted on the **calibration split** (seed 20261119) only;
* the main criteria are evaluated on the **held-out split** (seed 20261118);
* the signal-free control (seed 20261122, pi1 == pi0) is split per tier into
  first-100 (fit) / last-100 (eval) so the *whole pipeline including fitting*
  is exercised on a signal-free world.

``estimate_q`` never receives ``p_true``: the fit lives here (verification
side), and the algorithm only receives the fitted ``params``.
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

ALGORITHM = "v2-calibrated-logit"
PARAM_KEYS = (
    "intercept",
    "w_logit_risk",
    "w_log_n",
    "w_interaction",
    "w_partial",
    "w_log_density",
)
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


# --------------------------------------------------------------------------
# fit / score
# --------------------------------------------------------------------------
def _design_matrix(split: dict, *, include_density: bool = True) -> np.ndarray:
    """Observable-only design matrix: [1, logit(risk), log n, interaction, partial, log density]."""
    rows: list[list[float]] = []
    for feat in split["features"]:
        risk = float(feat.get("risk_mid", feat.get("risk_hat", feat.get("r_hat", 0.5))))
        risk = min(max(risk, 1e-6), 1.0 - 1e-6)
        logit_risk = math.log(risk / (1.0 - risk))
        n_obs = max(float(feat.get("n_samples", 1.0)), 1.0)
        log_n = math.log(n_obs)
        partial = 1.0 if float(feat.get("capability_bits", 4.0)) < 4.0 else 0.0
        row = [1.0, logit_risk, log_n, logit_risk * log_n, partial]
        if include_density:
            density = max(float(feat.get("density", 1e-6)), 1e-6)
            row.append(math.log(density))
        rows.append(row)
    return np.array(rows, dtype=float)


def _fit_calibration_map(
    split: dict, *, include_density: bool = True
) -> tuple[dict, dict]:
    """Least-squares calibration map on the logit scale (fitted on calibration only).

    The target is the latent ``logit(p_true)``; the design matrix is strictly
    observable (no forbidden keys).  Returns the parameter dict plus diagnostics
    (in-sample R², condition number, sample size).
    """
    x = _design_matrix(split, include_density=include_density)
    p_true = np.array(split["p_true"], dtype=float)
    p_true = np.clip(p_true, 1e-6, 1.0 - 1e-6)
    target = np.log(p_true / (1.0 - p_true))

    coef, residuals, rank, singular = np.linalg.lstsq(x, target, rcond=None)
    pred = x @ coef
    resid = target - pred
    ss_res = float((resid * resid).sum())
    ss_tot = float(((target - target.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0.0 else float("nan")

    keys = list(PARAM_KEYS) if include_density else [k for k in PARAM_KEYS if k != "w_log_density"]
    params = {key: float(value) for key, value in zip(keys, coef)}
    diagnostics = {
        "n": int(p_true.size),
        "rank": int(rank),
        "r2_in_sample": float(r2),
        "rmse_logit": float(math.sqrt(ss_res / max(p_true.size, 1))),
        "condition_number": float(singular.max() / singular.min()) if singular.size else float("nan"),
        "include_density": bool(include_density),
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
    """First 100 per tier -> fit half; last 100 per tier -> eval half."""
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
        estimate_q({"r_hat": 0.2, "n_samples": 8}, state={"q_prev": 0.3, "p_true": 0.4},
                   algorithm=ALGORITHM, params=params)
        leak["state_red_raised"]["q_prev+truth"] = False
    except AssertionError:
        leak["state_red_raised"]["q_prev+truth"] = True

    tainted = dict(params)
    tainted["p_true"] = 0.9
    try:
        estimate_q({"r_hat": 0.2, "n_samples": 8}, algorithm=ALGORITHM, params=tainted)
        leak["params_red_raised"]["params+truth"] = False
    except AssertionError:
        leak["params_red_raised"]["params+truth"] = True

    leak["red_ok"] = (
        all(leak["red_raised"].values())
        and all(leak["state_red_raised"].values())
        and all(leak["params_red_raised"].values())
        and leak["green_ok"] is True
    )

    # signal-free control: pi1 == pi0 -> fit + estimate must carry no tier signal
    control = generator.generate_split(
        generator.CONFIG["seeds"]["signal_free_control"],
        pi1_full=generator.PI0,
        pi1_partial=generator.PI0,
        pi0=generator.PI0,
    )
    ctrl_calib, ctrl_eval = _control_halves(control)
    ctrl_fit, ctrl_diag = _fit_calibration_map(ctrl_calib, include_density=False)
    ctrl_fit["w_log_density"] = 0.0
    ctrl_scored = score_split(ctrl_eval, ctrl_fit, n_boot=200)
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
            "fitted_params": ctrl_fit,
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

    # Primary model = audit evidence only (risk / n / capability).  The density
    # context channel is reported as a secondary variant: it is a legal
    # observable, but letting it carry the criterion would make the test partly
    # tautological (density is generated from the latent tier).
    params, fit_diag = _fit_calibration_map(fit_split, include_density=False)
    params["w_log_density"] = 0.0
    density_params, density_diag = _fit_calibration_map(fit_split, include_density=True)
    _progress({"stage": "fitted", "model": "audit_evidence_only", "params": params})

    heldout = score_split(heldout_split, params)
    calib = score_split(fit_split, params)
    heldout_with_density = score_split(heldout_split, density_params)
    _check_deadline("scoring")
    _progress({"stage": "scored", "heldout_pearson": heldout["pearson"]})

    autoreg = run_autoregression(params)
    _progress({"stage": "autoregression", "drift": autoreg["drift_abs_corr_step5_minus_step1"]})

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
        os.path.join(EXPERIMENT_DIR, "data_round2.npz"),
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
                "probe_round2.py": os.path.abspath(__file__),
            }.items()
        },
        "elapsed_s": round(elapsed, 3),
        "hard_deadline_s": HARD_DEADLINE_S,
        "wall_ok": bool(elapsed <= HARD_DEADLINE_S),
        "observation_occurred": bool(heldout["n"] == 1200 and calib["n"] == 1200),
    }

    result = {
        "round": 2,
        "experiment": "RT-H0-04 calibration (route A)",
        "algorithm": ALGORITHM,
        "change_doc": "d:/eureka_agent/.trae/documents/20261118_模块14_H0校准第2轮算法调整.md",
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
        "fit": {
            "params": params,
            "diagnostics": fit_diag,
            "variant_with_density_prior": {
                "params": density_params,
                "diagnostics": density_diag,
                "heldout_pearson": float(heldout_with_density["pearson"]),
                "heldout_spearman": float(heldout_with_density["spearman"]),
            },
        },
        "heldout": _strip_private(heldout),
        "calibration_split": _strip_private(calib),
        "autoregression": autoreg,
        "instrument": instrument,
        "verdict": {
            "status": status,
            "satisfied": bool(status == "SATISFIED"),
            "criteria_ok": bool(criteria_ok),
            "checks": checks,
            "note": (
                "SATISFIED = pre-registered conjunction met on held-out with instrument checks green; "
                "evidence for a truth-isolated mock measurement model, NOT a claim about real data, "
                "and NOT a PASS for oracles/executable.py::rt_h0_04 (untouched)."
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

    _write_json(os.path.join(EXPERIMENT_DIR, "round2.json"), result)
    _write_json(os.path.join(EXPERIMENT_DIR, "autoregression_round2.json"), autoreg)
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
            _write_json(os.path.join(EXPERIMENT_DIR, "round2.json"), detail)
        except OSError:
            pass
        _progress({"stage": "error", "error": detail["error"]})
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
