#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Five-round evidence REVALIDATION (current source fingerprints).

Context: the five-round baseline (v3) and adjustment A1 (v4) were recorded while
``cui_calibration.py`` was at earlier fingerprints; subsequent additive edits
(v4/v5) changed the file hash without touching v3/v4 code.  This runner re-runs
one lane per invocation with the CURRENT source and writes new artefacts +
element-wise deltas against the original record (tolerance 1e-6), leaving all
original files untouched.

Usage (one F40 case per lane):
    --script ... --script-arg --target --script-arg baseline|adj1|adj2
"""

from __future__ import annotations

import argparse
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
import probe_five_r as p5  # noqa: E402
import probe_five_r_adj as pa  # noqa: E402
import probe_round3 as r3  # noqa: E402

OUT_DIR = os.path.join(HERE, "experiment", "five_r")
TOLERANCE = 1e-6
HARD_DEADLINE_S = 100.0
START = time.monotonic()

LANES = {
    "baseline": {
        "algorithm": "v3-eb-posterior",
        "original_prefix": "",
        "fit": r3.fit_v3_params,
        "score": p5._score_split,
        "autoreg": p5._run_autoregression,
        "instrument": r3.instrument_checks,
    },
    "adj1": {
        "algorithm": "v4-eb-averaged",
        "original_prefix": "adj1_",
        "fit": pa.fit_v4,
        "score": pa._score_split,
        "autoreg": pa._run_autoregression,
        "instrument": pa._instrument_checks,
    },
    "adj2": {
        "algorithm": "v5-eb-kde",
        "original_prefix": "adj2_",
        "fit": pa.fit_v5,
        "score": pa._score_split,
        "autoreg": pa._run_autoregression,
        "instrument": pa._instrument_checks,
    },
}


def _check_deadline(stage: str) -> None:
    elapsed = time.monotonic() - START
    if elapsed > HARD_DEADLINE_S:
        raise TimeoutError("internal hard deadline (%.1fs) exceeded at %s" % (elapsed, stage))


def _load(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _compare(original: dict, result: dict) -> dict:
    items: list[tuple[str, float, float]] = []

    def add(path: str, old: float, new: float) -> None:
        items.append((path, float(old), float(new)))

    oh, nh = original["heldout"], result["heldout"]
    for key in ("pearson", "spearman", "ece10", "brier"):
        add("heldout.%s" % key, oh[key], nh[key])
    add("heldout.bootstrap_ci95.low", oh["bootstrap_ci95"]["low"], nh["bootstrap_ci95"]["low"])
    add("heldout.bootstrap_ci95.high", oh["bootstrap_ci95"]["high"], nh["bootstrap_ci95"]["high"])
    for idx, (ot, nt) in enumerate(zip(oh["tiers"], nh["tiers"])):
        add("heldout.tiers[%d].mean_q" % idx, ot["mean_q"], nt["mean_q"])
    for idx, (os_, ns) in enumerate(
        zip(original["autoregression"]["steps"], result["autoregression"]["steps"])
    ):
        add("autoregression.steps[%d].pearson" % idx, os_["pearson"], ns["pearson"])
    add(
        "autoregression.drift",
        original["autoregression"]["drift_abs_corr_step5_minus_step1"],
        result["autoregression"]["drift_abs_corr_step5_minus_step1"],
    )

    rows = []
    mismatches = []
    max_abs = 0.0
    for path, old, new in items:
        delta = new - old
        max_abs = max(max_abs, abs(delta))
        row = {"path": path, "original": old, "revalidated": new, "delta": delta}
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


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="five-round revalidation runner")
    parser.add_argument("--target", required=True, choices=sorted(LANES))
    args = parser.parse_args(argv)
    target = args.target
    lane = LANES[target]
    algorithm = lane["algorithm"]
    prefix = lane["original_prefix"]
    os.makedirs(OUT_DIR, exist_ok=True)

    r3._progress({"stage": "start", "kind": "five_r_revalidate", "target": target,
                  "algorithm": algorithm})

    calib_split = generator.generate_split(p5.CALIB_SEED)
    params, fit_diag = lane["fit"](calib_split)
    _check_deadline("calibration")

    current_source = pa._fingerprint(os.path.join(MODULE_ROOT, "cui_calibration.py"))
    dependencies = {
        name: pa._fingerprint(path)
        for name, path in {
            "generator.py": os.path.join(HERE, "generator.py"),
            "metrics_common.py": os.path.join(HERE, "metrics_common.py"),
            "probe_round3.py": os.path.join(HERE, "probe_round3.py"),
            "probe_five_r.py": os.path.join(HERE, "probe_five_r.py"),
            "probe_five_r_adj.py": os.path.join(HERE, "probe_five_r_adj.py"),
            "probe_five_r_revalidate.py": os.path.abspath(__file__),
        }.items()
    }

    round_summaries = []
    failed = []
    all_instrument_ok = True
    for idx, (seed, autoreg_seed) in enumerate(
        zip(p5.HELDOUT_SEEDS, p5.AUTOREG_SEEDS), start=1
    ):
        boot_seed = p5.BOOT_BASE + idx
        split = generator.generate_split(seed)
        if target == "baseline":
            heldout = lane["score"](split, params, boot_seed)
            autoreg = lane["autoreg"](params, autoreg_seed)
            instrument = lane["instrument"](heldout, split, params)
        else:
            heldout = lane["score"](split, params, algorithm, boot_seed)
            autoreg = lane["autoreg"](params, algorithm, autoreg_seed)
            instrument = lane["instrument"](heldout, split, params, algorithm, lane["fit"])

        checks = {
            "pearson_ge_min": bool(heldout["pearson"] >= p5.THRESHOLDS["pearson_min"]),
            "spearman_ge_min": bool(heldout["spearman"] >= p5.THRESHOLDS["spearman_min"]),
            "ci_low_gt_zero": bool(heldout["bootstrap_ci95"]["low"] > p5.THRESHOLDS["ci_low_gt"]),
            "tier_mean_monotone": bool(heldout["tier_monotone"]),
            "autoreg_drift_ok": bool(autoreg["drift_ok"]),
        }
        passed = bool(all(checks.values()) and instrument["ok"])
        all_instrument_ok = all_instrument_ok and instrument["ok"]
        status = "INSTRUMENT_SUSPECT" if not instrument["ok"] else ("PASS" if passed else "FAIL")
        if not passed:
            failed.append(
                {
                    "round": idx,
                    "heldout_seed": int(seed),
                    "failed_checks": [k for k, v in checks.items() if not v],
                    "pearson": heldout["pearson"],
                }
            )

        original_path = os.path.join(OUT_DIR, "%sround%d.json" % (prefix, idx))
        original = _load(original_path)
        comparison = _compare(original, {
            "heldout": p5._strip_private(heldout),
            "autoregression": autoreg,
        })

        payload = {
            "round": idx,
            "kind": "revalidation",
            "target": target,
            "algorithm": algorithm,
            "seeds": {
                "heldout": int(seed),
                "calibration": p5.CALIB_SEED,
                "autoregression": int(autoreg_seed),
                "bootstrap": int(boot_seed),
            },
            "original_artifact": original_path,
            "current_source": current_source,
            "dependency_sources": dependencies,
            "heldout": p5._strip_private(heldout),
            "autoregression": autoreg,
            "instrument": instrument,
            "checks": checks,
            "status": status,
            "comparison_with_original": comparison,
            "selfcheck": {
                "n_heldout": heldout["n"],
                "observation_occurred": bool(heldout["n"] == 1200),
                "generator_config_sha256": generator.config_fingerprint(),
                "elapsed_s": round(time.monotonic() - START, 3),
            },
        }
        out_path = os.path.join(OUT_DIR, "revalidated_%s_round%d.json" % (target, idx))
        r3._write_json(out_path, payload)
        round_summaries.append(
            {
                "round": idx,
                "heldout_seed": int(seed),
                "pearson": heldout["pearson"],
                "spearman": heldout["spearman"],
                "ci95": heldout["bootstrap_ci95"],
                "tier_mean_q": [t["mean_q"] for t in heldout["tiers"]],
                "tier_monotone": heldout["tier_monotone"],
                "ece10": heldout["ece10"],
                "brier": heldout["brier"],
                "drift": autoreg["drift_abs_corr_step5_minus_step1"],
                "status": status,
                "max_abs_delta": comparison["max_abs_delta"],
                "match": comparison["match"],
            }
        )
        r3._progress(
            {
                "stage": "round_done",
                "target": target,
                "round": idx,
                "pearson": heldout["pearson"],
                "match": comparison["match"],
                "max_abs_delta": comparison["max_abs_delta"],
            }
        )
        _check_deadline("round%d" % idx)

    summary = {
        "protocol": "five_r_revalidate",
        "target": target,
        "algorithm": algorithm,
        "thresholds": p5.THRESHOLDS,
        "current_source": current_source,
        "dependency_sources": dependencies,
        "rounds": round_summaries,
        "verdict": {
            "status": "UNDECIDABLE" if not all_instrument_ok else ("PASS" if not failed else "FAIL"),
            "instrument_all_ok": bool(all_instrument_ok),
            "failed_rounds": failed,
        },
        "comparison": {
            "tolerance": TOLERANCE,
            "all_rounds_match": all(r["match"] for r in round_summaries),
            "max_abs_delta_all_rounds": max((r["max_abs_delta"] for r in round_summaries), default=0.0),
        },
        "selfcheck": {
            "n_rounds": len(round_summaries),
            "elapsed_s": round(time.monotonic() - START, 3),
            "wall_ok": bool((time.monotonic() - START) <= HARD_DEADLINE_S),
        },
        "note": (
            "Revalidation only; original five_r artefacts untouched. Thresholds/criteria/oracle "
            "unchanged. Verdict must match the original lane (enforced by the delta comparison)."
        ),
    }
    r3._write_json(os.path.join(OUT_DIR, "revalidated_%s_summary.json" % target), summary)
    r3._progress({"stage": "done", "target": target, "status": summary["verdict"]["status"]})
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
            r3._write_json(os.path.join(OUT_DIR, "revalidated_error.json"), detail)
        except OSError:
            pass
        print(detail["traceback"], file=sys.stderr)
        raise SystemExit(1)
