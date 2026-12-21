#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W27-B · fixture **v6.9**: ONLY fault-density aligned to the real estimator.

SUPERSEDE v6.8 (``4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd``)
--------------------------------------------------------------------------------
W27 diagnosis (FAULT_DENSITY_RULE): the real coverage estimator places a disaster at
EVERY intra-window ``tool_event`` write step (consistency.py:2986/3462/5524; measured
current-protocol S2 canvas: 11 windows / 84 trials / density 7.64 per window; 11/11
windows tool_event==every step; phase==all steps).  v6.8 fake placed ONE disaster per
non-empty window.  v6.9 changes ONLY the fake fault density to PER-WRITE-STEP (all
steps, all phases).  S3 mechanism = v6.8 unchanged (contiguous block + cp dist +
propensity); S2 dense / canvas / fidelity / CB-1 / estimator formula unchanged.
Coverage stays EMERGENT (NOT fitted to coverage / holdout).

CLAIM CEILING: synthetic screening only. Not G3 / 策略 / 九成 / causal.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import random
import sys
import time
import traceback
from collections import Counter, defaultdict
from typing import Any

try:
    from . import fixture_v6_2 as F62
    from . import fixture_v6_4 as F64
    from . import fixture_v6_6 as F66
    from . import fixture_v6_8 as F68
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore
    from f38b import fixture_v6_4 as F64  # type: ignore
    from f38b import fixture_v6_6 as F66  # type: ignore
    from f38b import fixture_v6_8 as F68  # type: ignore

PREREG_SHA256 = "a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b"
SPLIT_V8_SHA256 = "eeab72d533c7e9704f984f47944349dc0eb1c27b3aaaa0688bd14ec9705dc431"
SUPERSEDE_V68 = "4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd"

CURRENT_WAVES = ("w14", "w18")
REAL_COVERAGE = F64.REAL_COVERAGE
CB1_DELTA_ABS = 0.10
SEED = 20261125
N_SESS = 60
N_GRID = 24
WPS = 3
D_GRID = (0, 1, 2, 5, 10)

# Real fault density reference (FAULT_DENSITY_RULE): per-write-step, measured on
# current-protocol S2 canvas (W14+W18): 11 windows / 84 trials / hist below.
REAL_FAULT_PER_WINDOW_HIST = {"2": 1, "4": 1, "6": 6, "12": 2, "18": 1}
REAL_FAULT_TRIALS = 84
REAL_FAULT_WINDOWS = 11

LABEL = "合成筛查，非产品结论，非 G3（W27-B fixture v6.9 · 只对齐故障密度=每写步；S3 机制 v6.8 不动）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.9：fake 故障密度由窗级→写步级，与 real 估计器每 tool_event 步一致；"
    "S3 机制 v6.8、S2 dense、canvas、fidelity、CB-1 均不变；coverage 涌现、非拟合）："
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。"
)


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _progress(payload: dict[str, Any]) -> None:
    line = "PROGRESS " + json.dumps(payload, ensure_ascii=False, sort_keys=True)
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if path:
        try:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass
    print(line, flush=True)


def _write_json(path: str, payload: Any) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def _write_jsonl(path: str, records: list[dict[str, Any]]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def _write_case_result(out_dir: str, status: str, reason: str, detail: dict[str, Any]) -> None:
    payload = {"status": status, "case_verdict": status, "reason": reason,
               "detail": dict(detail), "ts": int(time.time() * 1000),
               "script": os.path.abspath(__file__),
               "product_conclusion": PRODUCT_CONCLUSION, "label": LABEL}
    try:
        _write_json(os.path.join(out_dir, "case_result.json"), payload)
    except OSError:
        pass
    env_path = os.environ.get("TEST_WALL_CASE_RESULT_FILE")
    if env_path:
        try:
            with open(env_path, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass


def _ec(w):
    return "empty" if int(w["n_writes"]) == 0 else "nonempty"


def split_v8(pool):
    """Current-protocol corpus; stratum (arm, empty-class); hash-order balanced half-split."""
    cur = [w for w in pool if w["wave"] in CURRENT_WAVES]
    groups = defaultdict(list)
    for w in cur:
        w["window_key"] = "%s|%s|%s" % (w["arm"], w["session"], w["window"])
        w["empty_class"] = _ec(w)
        groups[(w["arm"], w["empty_class"])].append(w)
    calib, hold = [], []
    for key in sorted(groups):
        ws = sorted(groups[key], key=lambda x: hashlib.sha256(x["window_key"].encode("utf-8")).hexdigest())
        for i, w in enumerate(ws):
            w["split"] = "calibration" if i % 2 == 0 else "holdout"
            (calib if i % 2 == 0 else hold).append(w)
    return cur, calib, hold


def faults_per_step(canvas):
    """Real-estimator-aligned faults: ONE disaster per intra-window write step."""
    faults = []
    for w in canvas:
        if int(w["n_writes"]) >= 1:
            for s in w["seqs"]:
                faults.append((w["sid"], w["wi"], s))
    return faults


def _fault_hist(faults):
    by = defaultdict(int)
    for (sid, wi, _seq) in faults:
        by[(sid, wi)] += 1
    hist = Counter(by.values())
    return {str(k): v for k, v in sorted(hist.items())}


def run_w27(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pool = F66.build_pool(root)
    cur, calib, hold = split_v8(pool)
    _write_jsonl(os.path.join(out_dir, "split_v8_assignment.jsonl"),
                 [{"window_key": w["window_key"], "arm": w["arm"], "empty_class": w["empty_class"],
                   "split": w["split"]} for w in cur])
    _write_json(os.path.join(out_dir, "protocol_split_meta.json"),
                {"current_protocol_windows": len(cur), "calib": len(calib), "holdout": len(hold),
                 "per_arm": {k: v for k, v in sorted(Counter(w["arm"] for w in cur).items())},
                 "split_v8_sha256": SPLIT_V8_SHA256})
    _progress({"phase": "split", "current": len(cur), "calib": len(calib), "holdout": len(hold)})
    if len(calib) < 5:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"n_calib": len(calib)})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient", "calibration_insufficient": True}

    params = F66.estimate_params(calib)
    canvas, turns = F66.sample_canvas(params, N_SESS, random.Random(SEED))
    faults = faults_per_step(canvas)  # <-- ONLY change: per-write-step density
    s2_recs = F64.arm_checkpoints(canvas, "S2", random.Random(SEED + 1))
    s3_recs = F68.s3_checkpoints_v68(canvas, random.Random(SEED + 2))  # S3 v6.8 unchanged
    emergent = {"S2": {}, "S3": {}}
    for d in D_GRID:
        emergent["S2"][str(d)] = F64.coverage_for(s2_recs, faults, d)
        emergent["S3"][str(d)] = F64.coverage_for(s3_recs, faults, d)
    cov = {arm: emergent[arm]["1"] for arm in ("S2", "S3")}
    delta = {arm: (None if cov[arm] is None else round(abs(cov[arm] - REAL_COVERAGE[arm]), 6)) for arm in ("S2", "S3")}
    gate_pass = all(delta[arm] is not None and delta[arm] <= CB1_DELTA_ABS for arm in ("S2", "S3"))

    fake_fault_hist = _fault_hist(faults)
    gen_windows = [{"n_writes": w["n_writes"], "arm": "gen", "session": w["sid"]} for w in canvas]
    calib_stats = F66._stats([{"n_writes": w["n_writes"], "arm": w["arm"], "session": w["session"]} for w in calib])
    hold_stats = F66._stats([{"n_writes": w["n_writes"], "arm": w["arm"], "session": w["session"]} for w in hold])
    gen_stats = F66._stats(gen_windows, turns=Counter(turns))
    fit_empty = None if (calib_stats["empty_rate"] is None or gen_stats["empty_rate"] is None) else abs(gen_stats["empty_rate"] - calib_stats["empty_rate"])
    gen_empty = None if (hold_stats["empty_rate"] is None or gen_stats["empty_rate"] is None) else abs(gen_stats["empty_rate"] - hold_stats["empty_rate"])
    fit_fidelity = (fit_empty is not None and fit_empty <= 0.10)
    generalization_fidelity = (gen_empty is not None and gen_empty <= 0.10)
    calib_hold_empty = None if (calib_stats["empty_rate"] is None or hold_stats["empty_rate"] is None) else abs(calib_stats["empty_rate"] - hold_stats["empty_rate"])

    # grid four-value
    ne = [w for w in canvas if w["n_writes"] > 0][:N_GRID]
    specs = [{"n_writes": w["n_writes"], "per_write": int(round(params["per_write_median"])) or 1,
              "is_empty": False, "tools": w["n_writes"], "cost": 0, "bucket": F62.nw_bucket(w["n_writes"])} for w in ne]
    rec_grid = F62.build_records(specs, "sid_v69", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.9", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v68": SUPERSEDE_V68,
        "current_protocol_windows": len(cur), "calib_n": len(calib), "holdout_n": len(hold),
        "parameterized_not_bootstrap": True, "holdout_in_param_estimation": False,
        "canvas_params": params,
        "fault_density_aligned": {"mode": "per-write-step", "source": "real estimator (tool_event every step)",
                                   "fake_n_faults": len(faults), "fake_per_window_hist": fake_fault_hist,
                                   "real_ref_per_window_hist": REAL_FAULT_PER_WINDOW_HIST,
                                   "real_ref_trials": REAL_FAULT_TRIALS, "real_ref_windows": REAL_FAULT_WINDOWS},
        "s3_mechanism_unchanged_from_v68": True,
        "three_way": {"calib": calib_stats, "holdout": hold_stats, "gen": gen_stats},
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fit_fidelity": {"empty_abs_delta_vs_calib": fit_empty, "pass": fit_fidelity},
        "generalization_fidelity": {"empty_abs_delta_vs_holdout": gen_empty, "pass": generalization_fidelity},
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "grid_judgeable": grid_ok, "failure_modes_aligned_6of6": fail_aligned,
        "matches_prereg": bool(fit_fidelity and generalization_fidelity and gate_pass and grid_ok and fail_aligned),
    }
    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v68": SUPERSEDE_V68,
        "current_protocol": {"waves": list(CURRENT_WAVES), "windows": len(cur),
                             "per_arm": {k: v for k, v in sorted(Counter(w["arm"] for w in cur).items())}},
        "split": {"calib": len(calib), "holdout": len(hold)},
        "canvas_params": params, "three_way_canvas": checks["three_way"],
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fault_density_aligned": checks["fault_density_aligned"],
        "s3_mechanism_unchanged_from_v68": True,
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "fit_fidelity": checks["fit_fidelity"], "generalization_fidelity": checks["generalization_fidelity"],
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "v6.9 changes ONLY fake fault density: one disaster per intra-window write step (matches real estimator).",
            "S3 mechanism = v6.8 (contiguous block + cp dist + propensity) unchanged; S2 dense; canvas/fidelity/CB-1 unchanged.",
            "holdout NOT used for fitting; coverage EMERGENT, not a target.",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_json(os.path.join(out_dir, "fault_density.json"),
                {"fake": {"mode": "per-write-step", "n_faults": len(faults), "per_window_hist": fake_fault_hist},
                 "real_ref": {"per_window_hist": REAL_FAULT_PER_WINDOW_HIST, "trials": REAL_FAULT_TRIALS, "windows": REAL_FAULT_WINDOWS}})
    _write_json(os.path.join(out_dir, "protocol_three_way.json"),
                {"current_protocol": summary["current_protocol"], "three_way": checks["three_way"],
                 "calib_holdout_empty_abs_delta": calib_hold_empty,
                 "fit_fidelity": checks["fit_fidelity"], "generalization_fidelity": checks["generalization_fidelity"],
                 "fault_density_aligned": checks["fault_density_aligned"],
                 "emergent_coverage": summary["emergent_coverage"], "real_coverage": REAL_COVERAGE,
                 "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass})
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "split_v8_sha256": SPLIT_V8_SHA256,
        "matches_prereg": checks["matches_prereg"], "instrument_ok": grid_ok,
        "calib_n": len(calib), "holdout_n": len(hold), "fake_n_faults": len(faults),
        "emergent_S2_d1": cov["S2"], "emergent_S3_d1": cov["S3"],
        "real_S2": REAL_COVERAGE["S2"], "real_S3": REAL_COVERAGE["S3"],
        "delta_S2": delta["S2"], "delta_S3": delta["S3"], "gate_CB1_pass": gate_pass,
        "fit_fidelity": fit_fidelity, "generalization_fidelity": generalization_fidelity,
        "calib_holdout_empty_abs_delta": calib_hold_empty})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall, "gate_CB1_pass": gate_pass,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W27-B fixture v6.9 (fault density per-write-step; S3 v6.8)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w27(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("fake_n_faults=%s per_window_hist=%s" % (s["fault_density_aligned"]["fake_n_faults"], s["fault_density_aligned"]["fake_per_window_hist"]))
        print("emergent S2 d1=%s real=%s | S3 d1=%s real=%s"
              % (s["emergent_coverage"]["S2"]["1"], REAL_COVERAGE["S2"],
                 s["emergent_coverage"]["S3"]["1"], REAL_COVERAGE["S3"]))
        print("gate_CB1_pass=%s delta=%s fit=%s gen=%s emptyΔ=%s"
              % (s["gate_CB1_pass"], s["delta_vs_real_at_d1"],
                 s["prereg_checks"]["fit_fidelity"]["pass"],
                 s["prereg_checks"]["generalization_fidelity"]["pass"],
                 s["prereg_checks"]["calib_holdout_empty_abs_delta"]))
        print("overall_status=%s reason=%s" % (s["overall_status"], s["overall_reason"]))
        return 0 if s["overall_status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001
        out_dir = args.out_dir
        os.makedirs(out_dir, exist_ok=True)
        detail = {"error": str(exc), "traceback": traceback.format_exc()}
        try:
            _write_json(os.path.join(out_dir, "error.json"), detail)
        except OSError:
            pass
        _write_case_result(out_dir, "UNDECIDABLE", "internal_error", detail)
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
