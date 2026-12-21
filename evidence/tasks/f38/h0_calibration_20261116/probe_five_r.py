#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 five-round sampling benchmark (pre-registered 2026-11-18).

Protocol (`.trae/specs/f38-cui-panguan-system/note.md` §H0-CALIB-5R):

* baseline algorithm = the current default ``v3-eb-posterior``;
* calibration is fitted ONCE (seed 20261119) and reused for all five rounds;
* five disjoint held-out seeds ``20261118 / 20261201 / 20261202 / 20261203 / 20261204``;
* per-round autoregression seeds ``20261120 / 20261211..20261214`` (5 steps, w=0.5);
* per-round bootstrap seed ``20261121 + round_index`` (1000 draws);
* main verdict is strict per-round: EVERY round must satisfy
  ``Pearson>=0.70 and Spearman>=0.60 and CI_low>0 and tier means monotone and drift<=0.10``;
  the pooled (6000) conjunction is reported as a secondary, non-decisive check.

Writes only under ``experiment/five_r/`` (new files; previous rounds untouched).
"""

from __future__ import annotations

import hashlib
import json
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
import probe_round3 as r3  # noqa: E402
from cui_validation import calibration_error  # noqa: E402

OUT_DIR = os.path.join(HERE, "experiment", "five_r")
HARD_DEADLINE_S = 100.0
START = time.monotonic()

ALGORITHM = "v3-eb-posterior"
CALIB_SEED = 20261119
HELDOUT_SEEDS = (20261118, 20261201, 20261202, 20261203, 20261204)
AUTOREG_SEEDS = (20261120, 20261211, 20261212, 20261213, 20261214)
BOOT_BASE = 20261121
POOLED_BOOT_SEED = BOOT_BASE + len(HELDOUT_SEEDS)
N_BOOT = 1000
AUTOREG_STEPS = 5
AUTOREG_PRIOR_WEIGHT = 0.5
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
    return {
        "sha256": _sha256(path),
        "size": int(stat.st_size),
        "mtime_ns": int(stat.st_mtime_ns),
    }


def _score_split(split: dict, params: dict, boot_seed: int, n_boot: int = N_BOOT) -> dict:
    """Same metric code path as ``probe_round3.score_split`` but per-round boot seed."""
    estimates = [r3.estimate_q(row, algorithm=ALGORITHM, params=params) for row in split["features"]]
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
        "bootstrap_ci95": mc.bootstrap_ci(q, p_true, n_boot, boot_seed),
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


def _run_autoregression(params: dict, seed: int) -> dict:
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
            result = r3.estimate_q(row, state=state, algorithm=ALGORITHM, params=params)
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


def _pooled(round_results: list[dict]) -> dict:
    q = np.concatenate([r["_heldout"]["_q"] for r in round_results])
    p = np.concatenate([r["_heldout"]["_p"] for r in round_results])
    y = np.concatenate([r["_heldout"]["_y"] for r in round_results])
    tiers = list(generator.TIERS)
    tier_rows = mc.tier_stats(q, p, tiers)
    monotone, diffs = mc.is_monotone(tier_rows)
    pearson = float(mc.pearson(q, p))
    return {
        "note": "secondary only; never overrides the strict per-round verdict",
        "n": int(q.size),
        "pearson": pearson,
        "spearman": float(mc.spearman(q, p)),
        "bootstrap_ci95": mc.bootstrap_ci(q, p, N_BOOT, POOLED_BOOT_SEED),
        "tiers": tier_rows,
        "tier_diffs": diffs,
        "tier_monotone": bool(monotone),
        "ece10": float(calibration_error(list(q), list(y), n_bins=10)),
        "brier": float(np.mean((q - y) ** 2)),
        "checks": {
            "pearson_ge_min": bool(pearson >= THRESHOLDS["pearson_min"]),
            "spearman_ge_min": bool(float(mc.spearman(q, p)) >= THRESHOLDS["spearman_min"]),
            "ci_low_gt_zero": bool(
                mc.bootstrap_ci(q, p, N_BOOT, POOLED_BOOT_SEED)["low"] > THRESHOLDS["ci_low_gt"]
            ),
            "tier_mean_monotone": bool(monotone),
        },
    }


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    _progress({"stage": "start", "protocol": "five_r", "algorithm": ALGORITHM})

    calib_split = generator.generate_split(CALIB_SEED)
    params, fit_diag = r3.fit_v3_params(calib_split)
    calib_scored = _score_split(calib_split, params, BOOT_BASE - 1)
    _progress(
        {
            "stage": "calibration_fitted",
            "n_tiers": len(params["tier_means"]),
            "calib_pearson": calib_scored["pearson"],
        }
    )
    _check_deadline("calibration")

    source_fingerprints = {
        "cui_calibration.py": _fingerprint(os.path.join(MODULE_ROOT, "cui_calibration.py")),
        "generator.py": _fingerprint(os.path.join(HERE, "generator.py")),
        "metrics_common.py": _fingerprint(os.path.join(HERE, "metrics_common.py")),
        "probe_round3.py": _fingerprint(os.path.join(HERE, "probe_round3.py")),
        "probe_five_r.py": _fingerprint(os.path.abspath(__file__)),
    }

    rounds: list[dict] = []
    for idx, (seed, autoreg_seed) in enumerate(zip(HELDOUT_SEEDS, AUTOREG_SEEDS), start=1):
        round_start = time.monotonic()
        boot_seed = BOOT_BASE + idx

        split = generator.generate_split(seed)
        heldout = _score_split(split, params, boot_seed)
        autoreg = _run_autoregression(params, autoreg_seed)
        instrument = r3.instrument_checks(heldout, split, params)
        checks = _round_checks(heldout, autoreg)
        passed = bool(all(checks.values()) and instrument["ok"])
        if not instrument["ok"]:
            status = "INSTRUMENT_SUSPECT"
        elif all(checks.values()):
            status = "PASS"
        else:
            status = "FAIL"
        elapsed = round(time.monotonic() - round_start, 3)

        round_payload = {
            "round": idx,
            "protocol": "five_r",
            "algorithm": ALGORITHM,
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
                "p_true_unique_heldout": sorted({float(v) for v in heldout["_p"]}),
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
                "payload": round_payload,
                "_heldout": heldout,
            }
        )

        np.savez_compressed(
            os.path.join(OUT_DIR, "data_round%d.npz" % idx),
            heldout_q=heldout["_q"],
            heldout_p=heldout["_p"],
            heldout_y=heldout["_y"],
        )
        r3._write_json(os.path.join(OUT_DIR, "round%d.json" % idx), round_payload)
        _progress(
            {
                "stage": "round_done",
                "round": idx,
                "pearson": heldout["pearson"],
                "status": status,
                "elapsed_s": elapsed,
            }
        )
        _check_deadline("round%d" % idx)

    pooled = _pooled(rounds)
    failed = [
        {
            "round": r["index"],
            "heldout_seed": r["seed"],
            "failed_checks": [k for k, v in r["payload"]["checks"].items() if not v],
            "instrument_ok": r["payload"]["instrument"]["ok"],
            "pearson": r["payload"]["heldout"]["pearson"],
            "spearman": r["payload"]["heldout"]["spearman"],
            "ci_low": r["payload"]["heldout"]["bootstrap_ci95"]["low"],
            "drift": r["payload"]["autoregression"]["drift_abs_corr_step5_minus_step1"],
        }
        for r in rounds
        if not r["payload"]["passed"]
    ]
    five_round_pass = not failed
    instrument_all_ok = all(r["payload"]["instrument"]["ok"] for r in rounds)
    if not instrument_all_ok:
        five_round_status = "UNDECIDABLE"
    elif five_round_pass:
        five_round_status = "PASS"
    else:
        five_round_status = "FAIL"

    summary = {
        "protocol": "five_r",
        "algorithm": ALGORITHM,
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
                "autoregression_seed": r["autoreg_seed"],
                "bootstrap_seed": r["boot_seed"],
                "pearson": r["payload"]["heldout"]["pearson"],
                "spearman": r["payload"]["heldout"]["spearman"],
                "ci95": r["payload"]["heldout"]["bootstrap_ci95"],
                "tier_mean_q": [t["mean_q"] for t in r["payload"]["heldout"]["tiers"]],
                "tier_monotone": r["payload"]["heldout"]["tier_monotone"],
                "ece10": r["payload"]["heldout"]["ece10"],
                "brier": r["payload"]["heldout"]["brier"],
                "autoreg_step_pearson": [
                    step["pearson"] for step in r["payload"]["autoregression"]["steps"]
                ],
                "drift": r["payload"]["autoregression"]["drift_abs_corr_step5_minus_step1"],
                "instrument_ok": r["payload"]["instrument"]["ok"],
                "checks": r["payload"]["checks"],
                "status": r["payload"]["status"],
            }
            for r in rounds
        ],
        "five_round_verdict": {
            "status": five_round_status,
            "pass": bool(five_round_pass and instrument_all_ok),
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
            "hard_deadline_s": HARD_DEADLINE_S,
            "wall_ok": bool((time.monotonic() - START) <= HARD_DEADLINE_S),
            "observation_occurred": bool(len(rounds) == 5),
            "leakage_red_first_ok": all(
                r["payload"]["instrument"]["leakage_red_first"]["red_ok"] for r in rounds
            ),
            "permutation_ok": all(
                r["payload"]["instrument"]["permutation_ok"] for r in rounds
            ),
            "control_ok": all(
                r["payload"]["instrument"]["signal_free_control"]["ok"] for r in rounds
            ),
            "determinism_ok": all(
                r["payload"]["instrument"]["determinism"]["stable"] for r in rounds
            ),
        },
        "verdict_note": (
            "Baseline benchmark only. Thresholds/criteria/oracle untouched. A PASS here still does "
            "NOT close RT-H0-04: oracles/executable.py::rt_h0_04 remains FAIL and no corr_q_p_true "
            "was added to cui_validation; human adjudication is required to adopt this as evidence."
        ),
    }

    r3._write_json(os.path.join(OUT_DIR, "summary.json"), summary)
    _progress(
        {
            "stage": "done",
            "five_round_status": five_round_status,
            "failed_rounds": [f["round"] for f in failed],
            "elapsed_s": summary["selfcheck"]["elapsed_s"],
        }
    )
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
            r3._write_json(os.path.join(OUT_DIR, "summary.json"), detail)
        except OSError:
            pass
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
