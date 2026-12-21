#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 calibration experiment -- round 1 probe (F40 unique entry).

Truth-isolated protocol (see DESIGN.md, pre-registered 2026-11-18):

* held-out split  (seed 20261118) -> main criteria
* calibration split (seed 20261119) -> reported, no gate (v1 has no fit)
* autoregression   (seed 20261120) -> 5-step drift
* signal-free control (seed 20261122) + permutation null -> instrument checks

The probe never reads ``p_true`` inside ``estimate_q``: features are emitted by
``generator.py`` separately from the latent truth, and ``estimate_q`` re-checks
the leakage boundary on every call.  Exit code is 0 whenever the observation
completed; the verdict lives in ``experiment/round1.json`` (never in the exit
code).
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
from cui_calibration import estimate_q  # noqa: E402
from cui_validation import (  # noqa: E402
    calibration_error,
    assert_no_truth_leakage,
)

# Pinned to the round-1 algorithm: the product default moved to v2 in round 2,
# but replaying round 1 must keep reproducing round 1's numbers.
ROUND1_ALGORITHM = "v1-naive-risk-mid"

EXPERIMENT_DIR = os.path.join(HERE, "experiment")
HARD_DEADLINE_S = 100.0
START = time.monotonic()

THRESHOLDS = {
    "pearson_min": 0.70,
    "spearman_min": 0.60,
    "ci_low_gt": 0.0,
    "tier_monotone": True,
    "autoreg_drift_max": 0.10,
}
N_BOOT = 1000
BOOT_SEED = 20261121
N_PERM = 200
PERM_SEED = 20261123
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
# metrics
# --------------------------------------------------------------------------
def _pearson(x: np.ndarray, y: np.ndarray) -> float:
    if x.size != y.size or x.size == 0:
        return float("nan")
    xd = x - x.mean()
    yd = y - y.mean()
    denom = math.sqrt(float((xd * xd).sum()) * float((yd * yd).sum()))
    if denom <= 0.0:
        return 0.0
    return float((xd * yd).sum() / denom)


def _rank(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(values.size, dtype=float)
    i = 0
    n = values.size
    while i < n:
        j = i + 1
        while j < n and values[order[j]] == values[order[i]]:
            j += 1
        avg = (i + 1 + j) / 2.0
        ranks[order[i:j]] = avg
        i = j
    return ranks


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    return _pearson(_rank(x), _rank(y))


def _bootstrap_ci(x: np.ndarray, y: np.ndarray, n_boot: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    n = x.size
    values = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        values[b] = _pearson(x[idx], y[idx])
    lo, hi = np.percentile(values, [2.5, 97.5])
    return {
        "low": float(lo),
        "high": float(hi),
        "n_boot": int(n_boot),
        "seed": int(seed),
        "mean": float(values.mean()),
    }


def _tier_stats(q: np.ndarray, p_true: np.ndarray, tiers: list[float]) -> list[dict]:
    out = []
    for p in tiers:
        mask = p_true == p
        vals = q[mask]
        out.append(
            {
                "p_true": float(p),
                "n": int(vals.size),
                "mean_q": float(vals.mean()) if vals.size else float("nan"),
                "sd_q": float(vals.std(ddof=1)) if vals.size > 1 else 0.0,
            }
        )
    return out


def _is_monotone(tier_stats: list[dict], tol: float = 1e-9) -> tuple[bool, list[float]]:
    means = [t["mean_q"] for t in tier_stats]
    diffs = [means[i + 1] - means[i] for i in range(len(means) - 1)]
    return all(d >= -tol for d in diffs), [float(d) for d in diffs]


def _score_split(split: dict) -> dict:
    feats = split["features"]
    estimates = [estimate_q(row, algorithm=ROUND1_ALGORITHM) for row in feats]
    q = np.array([e["q"] for e in estimates], dtype=float)
    p_true = np.array(split["p_true"], dtype=float)
    y = np.array(split["y"], dtype=int)
    tiers = list(split["tiers"])

    r = _pearson(q, p_true)
    rho = _spearman(q, p_true)
    ci = _bootstrap_ci(q, p_true, N_BOOT, BOOT_SEED)
    tier_stats = _tier_stats(q, p_true, tiers)
    monotone, diffs = _is_monotone(tier_stats)
    degraded = sum(1 for e in estimates if e["degraded"])
    return {
        "n": int(q.size),
        "pearson": float(r),
        "spearman": float(rho),
        "bootstrap_ci95": ci,
        "tiers": tier_stats,
        "tier_diffs": diffs,
        "tier_monotone": bool(monotone),
        "ece10": float(calibration_error(list(q), list(y), n_bins=10)),
        "brier": float(np.mean((q - y) ** 2)),
        "degraded_rows": int(degraded),
        "q_summary": {
            "min": float(q.min()),
            "max": float(q.max()),
            "mean": float(q.mean()),
        },
        "_q": q,
        "_p": p_true,
        "_y": y,
    }


def _strip_private(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("_")}


# --------------------------------------------------------------------------
# autoregression
# --------------------------------------------------------------------------
def _run_autoregression() -> dict:
    split = generator.generate_autoregression(
        generator.CONFIG["seeds"]["autoregression"],
        steps=AUTOREG_STEPS,
    )
    p_true = np.array(split["p_true"], dtype=float)
    steps_out = []
    q_prev = None
    for step in range(AUTOREG_STEPS):
        rows = split["steps_features"][step]
        q_vals = []
        for i, row in enumerate(rows):
            state = None
            if q_prev is not None:
                state = {"q_prev": float(q_prev[i]), "prior_weight": AUTOREG_PRIOR_WEIGHT}
            q_vals.append(estimate_q(row, state=state, algorithm=ROUND1_ALGORITHM)["q"])
        q = np.array(q_vals, dtype=float)
        tier_stats = _tier_stats(q, p_true, list(split["tiers"]))
        monotone, _ = _is_monotone(tier_stats)
        steps_out.append(
            {
                "step": step + 1,
                "pearson": float(_pearson(q, p_true)),
                "spearman": float(_spearman(q, p_true)),
                "tier_mean_q": [t["mean_q"] for t in tier_stats],
                "tier_monotone": bool(monotone),
            }
        )
        q_prev = q
    drift = abs(steps_out[-1]["pearson"] - steps_out[0]["pearson"])
    _check_deadline("autoregression")
    return {
        "protocol": {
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
# instrument checks / red-first
# --------------------------------------------------------------------------
def _instrument_checks(heldout: dict, heldout_split: dict) -> dict:
    leak = {"red_raised": {}, "red_messages": [], "green_ok": None, "state_red_raised": {}}

    probes = {
        "p_true": {"risk_mid": 0.2, "p_true": 0.8},
        "pi1": {"risk_mid": 0.2, "pi1": 0.8},
        "π0": {"risk_mid": 0.2, "π0": 0.1},
        "label": {"risk_mid": 0.2, "label": 1},
    }
    for name, payload in probes.items():
        try:
            assert_no_truth_leakage(payload)
            leak["red_raised"][name] = False
        except AssertionError as exc:
            leak["red_raised"][name] = True
            leak["red_messages"].append("%s: %s" % (name, exc))

    try:
        assert_no_truth_leakage(heldout_split["features"][0])
        leak["green_ok"] = True
    except AssertionError:
        leak["green_ok"] = False

    for name, payload in {"q_prev+truth": {"q_prev": 0.3, "p_true": 0.4}}.items():
        try:
            estimate_q({"risk_mid": 0.2}, state=payload, algorithm=ROUND1_ALGORITHM)
            leak["state_red_raised"][name] = False
        except AssertionError:
            leak["state_red_raised"][name] = True

    leak["red_ok"] = all(leak["red_raised"].values()) and all(leak["state_red_raised"].values())

    # signal-free control: pi1 == pi0 -> q must carry no tier signal
    control = generator.generate_split(
        generator.CONFIG["seeds"]["signal_free_control"],
        pi1_full=generator.PI0,
        pi1_partial=generator.PI0,
        pi0=generator.PI0,
    )
    cq = np.array(
        [estimate_q(row, algorithm=ROUND1_ALGORITHM)["q"] for row in control["features"]],
        dtype=float,
    )
    cp = np.array(control["p_true"], dtype=float)
    control_r = _pearson(cq, cp)
    control_ok = abs(control_r) < 0.10

    # permutation null on held-out
    q = heldout["_q"]
    p = heldout["_p"]
    rng = np.random.default_rng(PERM_SEED)
    null = np.empty(N_PERM, dtype=float)
    for i in range(N_PERM):
        null[i] = _pearson(q, rng.permutation(p))
    perm = {
        "n_perm": N_PERM,
        "seed": PERM_SEED,
        "mean": float(null.mean()),
        "abs_max": float(np.abs(null).max()),
        "p95_abs": float(np.percentile(np.abs(null), 95)),
    }
    perm_ok = abs(perm["mean"]) < 0.02

    # determinism: same features -> identical q
    first = estimate_q(heldout_split["features"][0], algorithm=ROUND1_ALGORITHM)["q"]
    again = estimate_q(dict(heldout_split["features"][0]), algorithm=ROUND1_ALGORITHM)["q"]
    determinism = {"stable": bool(first == again), "value": float(first)}

    return {
        "leakage_red_first": leak,
        "signal_free_control": {
            "pearson": float(control_r),
            "n": int(cq.size),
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
    _progress({"stage": "start", "algorithm": ROUND1_ALGORITHM})

    heldout_split = generator.generate_split(generator.CONFIG["seeds"]["heldout"])
    calib_split = generator.generate_split(generator.CONFIG["seeds"]["calibration"])
    _check_deadline("generation")
    _progress({"stage": "generated", "heldout_n": len(heldout_split["p_true"]),
               "calib_n": len(calib_split["p_true"])})

    heldout = _score_split(heldout_split)
    calib = _score_split(calib_split)
    _check_deadline("scoring")
    _progress({"stage": "scored", "heldout_pearson": heldout["pearson"]})

    autoreg = _run_autoregression()
    _progress({"stage": "autoregression", "drift": autoreg["drift_abs_corr_step5_minus_step1"]})

    instrument = _instrument_checks(heldout, heldout_split)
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

    # evidence artefacts
    np.savez_compressed(
        os.path.join(EXPERIMENT_DIR, "data.npz"),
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
            name: {
                "sha256": _sha256(path),
                "mtime_ns": os.stat(path).st_mtime_ns,
            }
            for name, path in {
                "cui_calibration.py": os.path.join(MODULE_ROOT, "cui_calibration.py"),
                "generator.py": os.path.join(HERE, "generator.py"),
                "probe_round1.py": os.path.abspath(__file__),
            }.items()
        },
        "elapsed_s": round(elapsed, 3),
        "hard_deadline_s": HARD_DEADLINE_S,
        "wall_ok": bool(elapsed <= HARD_DEADLINE_S),
        "observation_occurred": bool(heldout["n"] == 1200 and calib["n"] == 1200),
    }

    result = {
        "round": 1,
        "experiment": "RT-H0-04 calibration (route A)",
        "algorithm": ROUND1_ALGORITHM,
        "prereg": {
            "thresholds": THRESHOLDS,
            "n_boot": N_BOOT,
            "boot_seed": BOOT_SEED,
            "n_perm": N_PERM,
            "perm_seed": PERM_SEED,
            "autoreg_steps": AUTOREG_STEPS,
            "autoreg_prior_weight": AUTOREG_PRIOR_WEIGHT,
            "generator_config_sha256": generator.config_fingerprint(),
            "design": os.path.join(HERE, "DESIGN.md"),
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
                "this is evidence for a truth-isolated mock measurement model, NOT a claim about real data, "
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

    _write_json(os.path.join(EXPERIMENT_DIR, "round1.json"), result)
    _write_json(os.path.join(EXPERIMENT_DIR, "autoregression.json"), autoreg)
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
            _write_json(os.path.join(EXPERIMENT_DIR, "round1.json"), detail)
        except OSError:
            pass
        _progress({"stage": "error", "error": detail["error"]})
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
