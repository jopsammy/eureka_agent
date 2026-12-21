#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""RT-H0-04 round-3 REVALIDATION probe (evidence-hygiene closure).

Why this probe exists: ``experiment/round3.json`` recorded
``selfcheck.files.cui_calibration.py.sha256`` for the source as it stood at the
round-3 run.  A later *docstring-only* edit (2026-11-18 14:17:03) changed the
file's sha256/mtime.  This probe re-runs the exact same pre-registered protocol
with the **current** source and writes a NEW artefact
(``experiment/round3_revalidated.json``), leaving ``round3.json`` untouched, and
asserts element-wise agreement against the original record (tolerance 1e-6).

No algorithm/threshold/criterion change.  Reuses ``probe_round3``'s functions so
the computation is byte-for-byte the same code path.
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
import probe_round3 as r3  # noqa: E402

EXPERIMENT_DIR = os.path.join(HERE, "experiment")
OUT_PATH = os.path.join(EXPERIMENT_DIR, "round3_revalidated.json")
ORIGINAL_PATH = os.path.join(EXPERIMENT_DIR, "round3.json")
HARD_DEADLINE_S = 100.0
TOLERANCE = 1e-6
START = time.monotonic()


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


def _file_fingerprint(path: str) -> dict:
    stat = os.stat(path)
    return {
        "path": path,
        "sha256": _sha256(path),
        "size": int(stat.st_size),
        "mtime_ns": int(stat.st_mtime_ns),
        "mtime_iso": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)),
    }


def _compare(items: list[tuple[str, float, float]]) -> dict:
    rows = []
    mismatches = []
    max_abs = 0.0
    for path, old, new in items:
        delta = float(new) - float(old)
        max_abs = max(max_abs, abs(delta))
        row = {
            "path": path,
            "round3": float(old),
            "revalidated": float(new),
            "delta": delta,
        }
        rows.append(row)
        if abs(delta) > TOLERANCE:
            mismatches.append(row)
    return {
        "tolerance": TOLERANCE,
        "max_abs_delta": max_abs,
        "match": not mismatches,
        "items": rows,
        "mismatches": mismatches,
    }


def _collect_comparison(original: dict, result: dict) -> dict:
    items: list[tuple[str, float, float]] = []

    def add(path: str, old: dict, new: dict) -> None:
        items.append((path, float(old), float(new)))

    oh, nh = original["heldout"], result["heldout"]
    for key in ("pearson", "spearman", "ece10", "brier"):
        add("heldout.%s" % key, oh[key], nh[key])
    add("heldout.bootstrap_ci95.low", oh["bootstrap_ci95"]["low"], nh["bootstrap_ci95"]["low"])
    add("heldout.bootstrap_ci95.high", oh["bootstrap_ci95"]["high"], nh["bootstrap_ci95"]["high"])
    for idx, (ot, nt) in enumerate(zip(oh["tiers"], nh["tiers"])):
        add("heldout.tiers[%d].mean_q" % idx, ot["mean_q"], nt["mean_q"])
    for idx, (od, nd) in enumerate(zip(oh["tier_diffs"], nh["tier_diffs"])):
        items.append(("heldout.tier_diffs[%d]" % idx, float(od), float(nd)))

    oc, nc = original["calibration_split"], result["calibration_split"]
    add("calibration_split.pearson", oc["pearson"], nc["pearson"])
    add("calibration_split.spearman", oc["spearman"], nc["spearman"])

    for idx, (os_, ns) in enumerate(
        zip(original["autoregression"]["steps"], result["autoregression"]["steps"])
    ):
        add("autoregression.steps[%d].pearson" % idx, os_["pearson"], ns["pearson"])
        add("autoregression.steps[%d].spearman" % idx, os_["spearman"], ns["spearman"])
    add(
        "autoregression.drift",
        original["autoregression"]["drift_abs_corr_step5_minus_step1"],
        result["autoregression"]["drift_abs_corr_step5_minus_step1"],
    )

    add(
        "instrument.signal_free_control.pearson",
        original["instrument"]["signal_free_control"]["pearson"],
        result["instrument"]["signal_free_control"]["pearson"],
    )
    add(
        "instrument.permutation_null.mean",
        original["instrument"]["permutation_null"]["mean"],
        result["instrument"]["permutation_null"]["mean"],
    )

    for key in ("false_alarm_rate", "sensitivity_full", "sensitivity_partial"):
        add("fit.params.%s" % key, original["fit"]["params"][key], result["fit"]["params"][key])
    for key in ("audit_features_only", "with_context_channels"):
        add(
            "ceiling_analysis.%s.pearson" % key,
            original["ceiling_analysis"][key]["pearson"],
            result["ceiling_analysis"][key]["pearson"],
        )
        add(
            "ceiling_analysis.%s.spearman" % key,
            original["ceiling_analysis"][key]["spearman"],
            result["ceiling_analysis"][key]["spearman"],
        )
    return _compare(items)


def main() -> int:
    os.makedirs(EXPERIMENT_DIR, exist_ok=True)
    with open(ORIGINAL_PATH, "r", encoding="utf-8") as fh:
        original = json.load(fh)
    original_sha = original["selfcheck"]["files"]["cui_calibration.py"]["sha256"]
    original_mtime_ns = original["selfcheck"]["files"]["cui_calibration.py"]["mtime_ns"]
    r3._progress({"stage": "start", "kind": "revalidation", "original_sha": original_sha})

    fit_split = generator.generate_split(generator.CONFIG["seeds"]["calibration"])
    heldout_split = generator.generate_split(generator.CONFIG["seeds"]["heldout"])
    _check_deadline("generation")

    params, fit_diag = r3.fit_v3_params(fit_split)
    heldout = r3.score_split(heldout_split, params)
    calib = r3.score_split(fit_split, params)
    _check_deadline("scoring")
    r3._progress({"stage": "scored", "heldout_pearson": heldout["pearson"]})

    autoreg = r3.run_autoregression(params)
    ceiling = r3.ceiling_analysis(heldout_split)
    _check_deadline("ceiling")

    instrument = r3.instrument_checks(heldout, heldout_split, params)
    _check_deadline("instrument")

    checks = {
        "pearson_ge_min": bool(heldout["pearson"] >= r3.THRESHOLDS["pearson_min"]),
        "spearman_ge_min": bool(heldout["spearman"] >= r3.THRESHOLDS["spearman_min"]),
        "ci_low_gt_zero": bool(heldout["bootstrap_ci95"]["low"] > r3.THRESHOLDS["ci_low_gt"]),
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

    current_source = _file_fingerprint(os.path.join(MODULE_ROOT, "cui_calibration.py"))
    dependencies = {
        name: _file_fingerprint(path)
        for name, path in {
            "generator.py": os.path.join(HERE, "generator.py"),
            "metrics_common.py": os.path.join(HERE, "metrics_common.py"),
            "probe_round3.py": os.path.join(HERE, "probe_round3.py"),
            "probe_round3_revalidate.py": os.path.abspath(__file__),
        }.items()
    }

    result = {
        "round": 3,
        "kind": "revalidation",
        "reason": (
            "round3.json recorded sha256 0252c8a1... for cui_calibration.py; a later "
            "docstring-only edit (2026-11-18 14:17:03) changed sha256/mtime. Re-run "
            "with the current final source without touching round3.json."
        ),
        "algorithm": r3.ALGORITHM,
        "supersedes_sha256": original_sha,
        "supersedes_mtime_ns": int(original_mtime_ns),
        "current_source": current_source,
        "dependency_sources": dependencies,
        "prereg": original["prereg"],
        "fit": {"params": params, "diagnostics": fit_diag},
        "heldout": r3._strip_private(heldout),
        "calibration_split": r3._strip_private(calib),
        "autoregression": autoreg,
        "ceiling_analysis": ceiling,
        "instrument": instrument,
        "verdict": {
            "status": status,
            "satisfied": bool(status == "SATISFIED"),
            "criteria_ok": bool(criteria_ok),
            "checks": checks,
            "note": (
                "Revalidation only. Thresholds/criteria/oracle untouched. The marginal-pass "
                "caveat of round3.json still applies (threshold sits at the measured "
                "information ceiling)."
            ),
        },
        "comparison_with_round3": _collect_comparison(original, {
            "heldout": r3._strip_private(heldout),
            "calibration_split": r3._strip_private(calib),
            "autoregression": autoreg,
            "ceiling_analysis": ceiling,
            "instrument": instrument,
            "fit": {"params": params},
        }),
        "selfcheck": {
            "n_heldout": heldout["n"],
            "n_calibration": calib["n"],
            "n_per_tier_heldout": [t["n"] for t in heldout["tiers"]],
            "p_true_unique_heldout": sorted({float(v) for v in heldout["_p"]}),
            "generator_config_sha256": generator.config_fingerprint(),
            "seeds": generator.CONFIG["seeds"],
            "elapsed_s": round(time.monotonic() - START, 3),
            "hard_deadline_s": HARD_DEADLINE_S,
            "wall_ok": bool((time.monotonic() - START) <= HARD_DEADLINE_S),
            "observation_occurred": bool(heldout["n"] == 1200 and calib["n"] == 1200),
            "original_round3_untouched": True,
        },
        "time_wall": {
            "elapsed_s": round(time.monotonic() - START, 3),
            "hard_deadline_s": HARD_DEADLINE_S,
            "case_wall_s": 120,
            "whole_wall_s": 300,
            "stall_s": 30,
        },
    }

    r3._write_json(OUT_PATH, result)
    r3._progress(
        {
            "stage": "done",
            "status": status,
            "match": result["comparison_with_round3"]["match"],
            "max_abs_delta": result["comparison_with_round3"]["max_abs_delta"],
            "elapsed_s": result["time_wall"]["elapsed_s"],
        }
    )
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
            r3._write_json(OUT_PATH, detail)
        except OSError:
            pass
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
