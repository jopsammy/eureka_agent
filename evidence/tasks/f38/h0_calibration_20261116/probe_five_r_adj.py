#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 five-round ADJUSTMENT runner (A1 = v4-eb-averaged, A2 = v5-eb-kde).

Same protocol/seeds/thresholds as ``probe_five_r.py``; only the algorithm and its
calibration fit differ.  Writes ``five_r/<tag>_roundN.json`` / ``<tag>_summary.json``
/ ``<tag>_data_roundN.npz`` and never touches the baseline files.

Usage (through the F40 adapter):
    --script ... --script-arg --algorithm --script-arg v4-eb-averaged --script-arg --tag --script-arg adj1
"""

from __future__ import annotations

import argparse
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
from scipy import stats  # noqa: E402

import generator  # noqa: E402
import metrics_common as mc  # noqa: E402
import probe_round3 as r3  # noqa: E402
from cui_calibration import estimate_q  # noqa: E402
from cui_validation import calibration_error  # noqa: E402

OUT_DIR = os.path.join(HERE, "experiment", "five_r")
HARD_DEADLINE_S = 100.0
START = time.monotonic()

CALIB_SEED = 20261119
HELDOUT_SEEDS = (20261118, 20261201, 20261202, 20261203, 20261204)
AUTOREG_SEEDS = (20261120, 20261211, 20261212, 20261213, 20261214)
BOOT_BASE = 20261121
N_BOOT = 1000
AUTOREG_STEPS = 5
AUTOREG_PRIOR_WEIGHT = 0.5
GRID_QUANTILES = (0.1, 0.5, 0.9)
GRID_WEIGHTS = (0.25, 0.5, 0.25)
THRESHOLDS = dict(r3.THRESHOLDS)


def _progress(payload: dict) -> None:
    r3._progress(payload)


def _check_deadline(stage: str) -> None:
    elapsed = time.monotonic() - START
    if elapsed > HARD_DEADLINE_S:
        raise TimeoutError("internal hard deadline (%.1fs) exceeded at %s" % (elapsed, stage))


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _fingerprint(path: str) -> dict:
    stat = os.stat(path)
    return {"sha256": _sha256(path), "size": int(stat.st_size), "mtime_ns": int(stat.st_mtime_ns)}


# --------------------------------------------------------------------------
# fits
# --------------------------------------------------------------------------
def _detections(split: dict) -> tuple[np.ndarray, np.ndarray]:
    n = np.array(split["n_obs"], dtype=float)
    r = np.array([f["r_hat"] for f in split["features"]], dtype=float)
    return np.rint(r * n).astype(int), n


def _beta_grid(k: int, n: int) -> list[float]:
    a = float(k) + 0.5
    b = float(n - k) + 0.5
    values = [float(stats.beta.ppf(q, a, b)) for q in GRID_QUANTILES]
    return [min(max(v, 1e-4), 1.0 - 1e-4) for v in values]


def _pooled_sd(values: np.ndarray, groups: np.ndarray) -> float:
    num = 0.0
    den = 0
    for group in np.unique(groups):
        vals = values[groups == group]
        if vals.size > 1:
            num += float(((vals - vals.mean()) ** 2).sum())
            den += vals.size - 1
    if den <= 0:
        return float(values.std(ddof=1)) if values.size > 1 else 1.0
    return float(math.sqrt(num / den))


def fit_v4(calib: dict) -> tuple[dict, dict]:
    params, diag = r3.fit_v3_params(calib)
    k, n = _detections(calib)
    y = np.array(calib["y"], dtype=int)
    cap = np.array(calib["capability_bits"], dtype=int)
    p_true = np.array(calib["p_true"], dtype=float)
    log_density = np.log([f["density"] for f in calib["features"]])
    log_d_hours = np.log([f["d_hours"] for f in calib["features"]])

    counts = {
        "false_alarm": (int(k[y == 0].sum()), int(n[y == 0].sum())),
        "sensitivity_full": (int(k[(y == 1) & (cap == 4)].sum()), int(n[(y == 1) & (cap == 4)].sum())),
        "sensitivity_partial": (int(k[(y == 1) & (cap == 2)].sum()), int(n[(y == 1) & (cap == 2)].sum())),
    }
    params["false_alarm_grid"] = _beta_grid(*counts["false_alarm"])
    params["sensitivity_full_grid"] = _beta_grid(*counts["sensitivity_full"])
    params["sensitivity_partial_grid"] = _beta_grid(*counts["sensitivity_partial"])
    params["grid_weights"] = list(GRID_WEIGHTS)
    params["false_alarm_rate"] = params["false_alarm_grid"][1]
    params["sensitivity_full"] = params["sensitivity_full_grid"][1]
    params["sensitivity_partial"] = params["sensitivity_partial_grid"][1]

    pooled_density_sd = _pooled_sd(np.array(log_density), p_true)
    pooled_dh_sd = _pooled_sd(np.array(log_d_hours), p_true)
    params["density_sd"] = [pooled_density_sd] * len(params["tier_means"])
    params["dh_sd"] = [pooled_dh_sd] * len(params["tier_means"])

    diag.update(
        {
            "fit": "v4-eb-averaged",
            "beta_counts": {key: {"detections": v[0], "audits": v[1]} for key, v in counts.items()},
            "grid_quantiles": list(GRID_QUANTILES),
            "grid_weights": list(GRID_WEIGHTS),
            "density_sd_pooled": pooled_density_sd,
            "dh_sd_pooled": pooled_dh_sd,
        }
    )
    return params, diag


def fit_v5(calib: dict) -> tuple[dict, dict]:
    """A2: continuous support via a Gaussian KDE over logit(p) on calibration."""
    params, diag = r3.fit_v3_params(calib)
    p_true = np.clip(np.array(calib["p_true"], dtype=float), 1e-6, 1.0 - 1e-6)
    logit_p = np.log(p_true / (1.0 - p_true))
    log_density = np.log([f["density"] for f in calib["features"]])
    log_d_hours = np.log([f["d_hours"] for f in calib["features"]])

    sd = float(logit_p.std(ddof=1))
    bandwidth = max(0.9 * sd * (logit_p.size ** (-0.2)), 0.15)
    lo = float(logit_p.min() - 2.0 * bandwidth)
    hi = float(logit_p.max() + 2.0 * bandwidth)
    grid = np.linspace(lo, hi, 25)
    kernel = np.exp(-0.5 * ((grid[:, None] - logit_p[None, :]) / bandwidth) ** 2)
    prior = kernel.mean(axis=1)
    prior = prior / prior.sum()

    density_mu = (kernel @ log_density) / kernel.sum(axis=1)
    dh_mu = (kernel @ log_d_hours) / kernel.sum(axis=1)
    density_sd = []
    dh_sd = []
    for row_idx in range(grid.size):
        w = kernel[row_idx]
        w = w / w.sum()
        density_sd.append(float(np.sqrt(((log_density - density_mu[row_idx]) ** 2 * w).sum())))
        dh_sd.append(float(np.sqrt(((log_d_hours - dh_mu[row_idx]) ** 2 * w).sum())))

    params.update(
        {
            "support_logit": [float(v) for v in grid],
            "support_p": [float(1.0 / (1.0 + math.exp(-v))) for v in grid],
            "support_prior": [float(v) for v in prior],
            "density_mu": [float(v) for v in density_mu],
            "density_sd": [max(v, 1e-3) for v in density_sd],
            "dh_mu": [float(v) for v in dh_mu],
            "dh_sd": [max(v, 1e-3) for v in dh_sd],
            "tier_means": [float(1.0 / (1.0 + math.exp(-v))) for v in grid],
            "tier_prior": [float(v) for v in prior],
        }
    )
    diag.update(
        {
            "fit": "v5-eb-kde",
            "bandwidth_logit": bandwidth,
            "grid_size": int(grid.size),
            "support_logit_range": [lo, hi],
        }
    )
    return params, diag


# --------------------------------------------------------------------------
# scoring
# --------------------------------------------------------------------------
def _score_split(split: dict, params: dict, algorithm: str, boot_seed: int) -> dict:
    estimates = [estimate_q(row, algorithm=algorithm, params=params) for row in split["features"]]
    q = np.array([e["q"] for e in estimates], dtype=float)
    p_true = np.array(split["p_true"], dtype=float)
    y = np.array(split["y"], dtype=int)
    tiers = list(split["tiers"])

    tier_rows = mc.tier_stats(q, p_true, tiers)
    monotone, diffs = mc.is_monotone(tier_rows)
    pearson = float(mc.pearson(q, p_true))
    numpy_crosscheck = float(np.corrcoef(q, p_true)[0, 1])
    return {
        "n": int(q.size),
        "pearson": pearson,
        "pearson_numpy_crosscheck": numpy_crosscheck,
        "pearson_crosscheck_delta": float(abs(pearson - numpy_crosscheck)),
        "spearman": float(mc.spearman(q, p_true)),
        "bootstrap_ci95": mc.bootstrap_ci(q, p_true, N_BOOT, boot_seed),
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


def _run_autoregression(params: dict, algorithm: str, seed: int) -> dict:
    split = generator.generate_autoregression(seed, steps=AUTOREG_STEPS)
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
            result = estimate_q(row, state=state, algorithm=algorithm, params=params)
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
            "algorithm": algorithm,
            "seed": int(seed),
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


def _round_checks(heldout: dict, autoreg: dict) -> dict:
    return {
        "pearson_ge_min": bool(heldout["pearson"] >= THRESHOLDS["pearson_min"]),
        "spearman_ge_min": bool(heldout["spearman"] >= THRESHOLDS["spearman_min"]),
        "ci_low_gt_zero": bool(heldout["bootstrap_ci95"]["low"] > THRESHOLDS["ci_low_gt"]),
        "tier_mean_monotone": bool(heldout["tier_monotone"]),
        "autoreg_drift_ok": bool(autoreg["drift_ok"]),
    }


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


def _instrument_checks(
    heldout: dict, heldout_split: dict, params: dict, algorithm: str, fit_fn
) -> dict:
    """Same instrument batteries as probe_round3, parameterized by algorithm."""
    from cui_validation import assert_no_truth_leakage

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
            algorithm=algorithm,
            params=params,
        )
        leak["state_red_raised"]["q_prev+truth"] = False
    except AssertionError:
        leak["state_red_raised"]["q_prev+truth"] = True

    tainted = dict(params)
    tainted["p_true"] = 0.9
    try:
        estimate_q({"risk_mid": 0.2, "n_samples": 8}, algorithm=algorithm, params=tainted)
        leak["params_red_raised"]["params+truth"] = False
    except AssertionError:
        leak["params_red_raised"]["params+truth"] = True

    leak["red_ok"] = (
        all(leak["red_raised"].values())
        and all(leak["state_red_raised"].values())
        and all(leak["params_red_raised"].values())
        and leak["green_ok"] is True
    )

    control = generator.generate_split(
        generator.CONFIG["seeds"]["signal_free_control"],
        pi1_full=generator.PI0,
        pi1_partial=generator.PI0,
        pi0=generator.PI0,
        density_signal=0.0,
        d_hours_signal=0.0,
    )
    ctrl_calib, ctrl_eval = _control_halves(control)
    ctrl_params, ctrl_diag = fit_fn(ctrl_calib)
    ctrl_scored = _score_split(ctrl_eval, ctrl_params, algorithm, BOOT_BASE - 2)
    control_ok = abs(ctrl_scored["pearson"]) < 0.10

    q = heldout["_q"]
    p = heldout["_p"]
    rng = np.random.default_rng(generator.CONFIG["seeds"]["permutation"])
    null = np.empty(200, dtype=float)
    for i in range(200):
        null[i] = mc.pearson(q, rng.permutation(p))
    perm = {
        "n_perm": 200,
        "seed": generator.CONFIG["seeds"]["permutation"],
        "mean": float(null.mean()),
        "abs_max": float(np.abs(null).max()),
        "p95_abs": float(np.percentile(np.abs(null), 95)),
    }
    perm_ok = abs(perm["mean"]) < 0.02

    first = estimate_q(heldout_split["features"][0], algorithm=algorithm, params=params)["q"]
    again = estimate_q(dict(heldout_split["features"][0]), algorithm=algorithm, params=params)["q"]
    determinism = {"stable": bool(first == again), "value": float(first)}

    return {
        "leakage_red_first": leak,
        "signal_free_control": {
            "pearson": float(ctrl_scored["pearson"]),
            "spearman": float(ctrl_scored["spearman"]),
            "n": int(ctrl_scored["n"]),
            "fitted": ctrl_diag.get("fit", "n/a"),
            "ok": bool(control_ok),
        },
        "permutation_null": perm,
        "permutation_ok": bool(perm_ok),
        "determinism": determinism,
        "ok": bool(leak["red_ok"] and control_ok and perm_ok and determinism["stable"]),
    }


def _pooled(round_results: list[dict]) -> dict:
    q = np.concatenate([r["_heldout"]["_q"] for r in round_results])
    p = np.concatenate([r["_heldout"]["_p"] for r in round_results])
    y = np.concatenate([r["_heldout"]["_y"] for r in round_results])
    tier_rows = mc.tier_stats(q, p, list(generator.TIERS))
    monotone, diffs = mc.is_monotone(tier_rows)
    pearson = float(mc.pearson(q, p))
    ci = mc.bootstrap_ci(q, p, N_BOOT, BOOT_BASE + len(HELDOUT_SEEDS))
    spearman = float(mc.spearman(q, p))
    return {
        "note": "secondary only; never overrides the strict per-round verdict",
        "n": int(q.size),
        "pearson": pearson,
        "spearman": spearman,
        "bootstrap_ci95": ci,
        "tiers": tier_rows,
        "tier_diffs": diffs,
        "tier_monotone": bool(monotone),
        "ece10": float(calibration_error(list(q), list(y), n_bins=10)),
        "brier": float(np.mean((q - y) ** 2)),
        "checks": {
            "pearson_ge_min": bool(pearson >= THRESHOLDS["pearson_min"]),
            "spearman_ge_min": bool(spearman >= THRESHOLDS["spearman_min"]),
            "ci_low_gt_zero": bool(ci["low"] > THRESHOLDS["ci_low_gt"]),
            "tier_mean_monotone": bool(monotone),
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="RT-H0-04 five-round adjustment runner")
    parser.add_argument("--algorithm", default="v4-eb-averaged")
    parser.add_argument("--tag", default="adj1")
    args = parser.parse_args(argv)

    algorithm = args.algorithm
    tag = args.tag
    if algorithm not in ("v4-eb-averaged", "v5-eb-kde"):
        raise SystemExit("unsupported adjustment algorithm: %s" % algorithm)
    os.makedirs(OUT_DIR, exist_ok=True)
    _progress({"stage": "start", "protocol": "five_r_adjust", "algorithm": algorithm, "tag": tag})

    calib_split = generator.generate_split(CALIB_SEED)
    fit_fn = fit_v4 if algorithm == "v4-eb-averaged" else fit_v5
    params, fit_diag = fit_fn(calib_split)
    calib_scored = _score_split(calib_split, params, algorithm, BOOT_BASE - 1)
    _progress({"stage": "fitted", "algorithm": algorithm, "calib_pearson": calib_scored["pearson"]})
    _check_deadline("calibration")

    source_fingerprints = {
        "cui_calibration.py": _fingerprint(os.path.join(MODULE_ROOT, "cui_calibration.py")),
        "generator.py": _fingerprint(os.path.join(HERE, "generator.py")),
        "metrics_common.py": _fingerprint(os.path.join(HERE, "metrics_common.py")),
        "probe_round3.py": _fingerprint(os.path.join(HERE, "probe_round3.py")),
        "probe_five_r_adj.py": _fingerprint(os.path.abspath(__file__)),
    }

    rounds: list[dict] = []
    for idx, (seed, autoreg_seed) in enumerate(zip(HELDOUT_SEEDS, AUTOREG_SEEDS), start=1):
        round_start = time.monotonic()
        boot_seed = BOOT_BASE + idx
        split = generator.generate_split(seed)
        heldout = _score_split(split, params, algorithm, boot_seed)
        autoreg = _run_autoregression(params, algorithm, autoreg_seed)
        instrument = _instrument_checks(heldout, split, params, algorithm, fit_fn)
        checks = _round_checks(heldout, autoreg)
        passed = bool(all(checks.values()) and instrument["ok"])
        if not instrument["ok"]:
            status = "INSTRUMENT_SUSPECT"
        elif all(checks.values()):
            status = "PASS"
        else:
            status = "FAIL"
        elapsed = round(time.monotonic() - round_start, 3)

        payload = {
            "round": idx,
            "protocol": "five_r_adjust",
            "tag": tag,
            "algorithm": algorithm,
            "seeds": {
                "heldout": int(seed),
                "calibration": CALIB_SEED,
                "autoregression": int(autoreg_seed),
                "bootstrap": int(boot_seed),
            },
            "thresholds": THRESHOLDS,
            "heldout": _strip_private(heldout),
            "calibration_split": _strip_private(calib_scored),
            "autoregression": autoreg,
            "instrument": instrument,
            "checks": checks,
            "status": status,
            "passed": passed,
            "selfcheck": {
                "n_heldout": heldout["n"],
                "n_per_tier_heldout": [t["n"] for t in heldout["tiers"]],
                "generator_config_sha256": generator.config_fingerprint(),
                "source_fingerprints": source_fingerprints,
                "elapsed_s": elapsed,
                "observation_occurred": bool(heldout["n"] == 1200),
                "pearson_numpy_crosscheck_delta": heldout["pearson_crosscheck_delta"],
            },
            "time_wall": {"round_elapsed_s": elapsed, "hard_deadline_s": HARD_DEADLINE_S},
        }
        rounds.append(
            {
                "index": idx,
                "seed": int(seed),
                "autoreg_seed": int(autoreg_seed),
                "boot_seed": int(boot_seed),
                "payload": payload,
                "_heldout": heldout,
            }
        )
        np.savez_compressed(
            os.path.join(OUT_DIR, "%s_data_round%d.npz" % (tag, idx)),
            heldout_q=heldout["_q"],
            heldout_p=heldout["_p"],
            heldout_y=heldout["_y"],
        )
        r3._write_json(os.path.join(OUT_DIR, "%s_round%d.json" % (tag, idx)), payload)
        _progress({"stage": "round_done", "round": idx, "pearson": heldout["pearson"], "status": status})
        _check_deadline("round%d" % idx)

    pooled = _pooled(rounds)
    failed = [
        {
            "round": r["index"],
            "heldout_seed": r["seed"],
            "failed_checks": [k for k, v in r["payload"]["checks"].items() if not v],
            "pearson": r["payload"]["heldout"]["pearson"],
            "spearman": r["payload"]["heldout"]["spearman"],
        }
        for r in rounds
        if not r["payload"]["passed"]
    ]
    instrument_all_ok = all(r["payload"]["instrument"]["ok"] for r in rounds)
    if not instrument_all_ok:
        status = "UNDECIDABLE"
    elif not failed:
        status = "PASS"
    else:
        status = "FAIL"

    summary = {
        "protocol": "five_r_adjust",
        "tag": tag,
        "algorithm": algorithm,
        "thresholds": THRESHOLDS,
        "seeds": {
            "calibration": CALIB_SEED,
            "heldout": list(HELDOUT_SEEDS),
            "autoregression": list(AUTOREG_SEEDS),
            "bootstrap": [BOOT_BASE + i for i in range(1, 6)],
        },
        "fit": {"params": params, "diagnostics": fit_diag},
        "calibration_split": _strip_private(calib_scored),
        "rounds": [
            {
                "round": r["index"],
                "heldout_seed": r["seed"],
                "pearson": r["payload"]["heldout"]["pearson"],
                "spearman": r["payload"]["heldout"]["spearman"],
                "ci95": r["payload"]["heldout"]["bootstrap_ci95"],
                "tier_mean_q": [t["mean_q"] for t in r["payload"]["heldout"]["tiers"]],
                "tier_monotone": r["payload"]["heldout"]["tier_monotone"],
                "ece10": r["payload"]["heldout"]["ece10"],
                "brier": r["payload"]["heldout"]["brier"],
                "autoreg_step_pearson": [s["pearson"] for s in r["payload"]["autoregression"]["steps"]],
                "drift": r["payload"]["autoregression"]["drift_abs_corr_step5_minus_step1"],
                "instrument_ok": r["payload"]["instrument"]["ok"],
                "checks": r["payload"]["checks"],
                "status": r["payload"]["status"],
            }
            for r in rounds
        ],
        "verdict": {
            "status": status,
            "pass": bool(status == "PASS"),
            "rule": "EVERY round must satisfy the full conjunction; no majority/pooled substitution",
            "failed_rounds": failed,
            "instrument_all_ok": bool(instrument_all_ok),
        },
        "pooled_secondary": pooled,
        "source_fingerprints": source_fingerprints,
        "selfcheck": {
            "n_rounds": len(rounds),
            "total_samples": int(sum(r["payload"]["heldout"]["n"] for r in rounds)),
            "elapsed_s": round(time.monotonic() - START, 3),
            "wall_ok": bool((time.monotonic() - START) <= HARD_DEADLINE_S),
            "observation_occurred": bool(len(rounds) == 5),
        },
        "verdict_note": (
            "Adjustment benchmark only; thresholds/criteria/oracle untouched. A PASS would still "
            "require human adjudication before any RT-H0-04 closure claim."
        ),
    }
    r3._write_json(os.path.join(OUT_DIR, "%s_summary.json" % tag), summary)
    _progress({"stage": "done", "status": status, "failed_rounds": [f["round"] for f in failed]})
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        import traceback as _tb

        os.makedirs(OUT_DIR, exist_ok=True)
        detail = {
            "status": "INTERNAL_ERROR",
            "error": "%s: %s" % (type(exc).__name__, exc),
            "traceback": _tb.format_exc(),
            "elapsed_s": round(time.monotonic() - START, 3),
        }
        try:
            r3._write_json(os.path.join(OUT_DIR, "adj_error.json"), detail)
        except OSError:
            pass
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
