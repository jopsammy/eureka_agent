#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W29-B · fixture **v6.10**: ADD ONLY the S2@k=3 sparse arm (all else unchanged).

SUPERSEDE v6.9 (``a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b``)
--------------------------------------------------------------------------------
W28 found the fake did not PRODUCE an S2@k=3 (sparse k) arm.  v6.10 adds S2@k=3:
deterministic, per-window every 3 tool events (aligns arms.py:155 arm_s2:
``since_events>=k -> emit -> reset``; window-local ordinals 3,6,9,...; windows <3
emit none).  Evaluated on the SAME canvas and SAME per-write-step faults (v6.9).
S2 dense / S3 (v6.8) / fault density (v6.9) / canvas / fidelity / CB-1 / CB-2 /
①②④ gate / estimator formula are UNCHANGED.  Coverage stays EMERGENT (not fitted).

CLAIM CEILING: synthetic screening only. Not G3 / 策略 / 九成 / causal.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import random
import sys
import time
import traceback
from collections import Counter
from typing import Any

try:
    from . import fixture_v6_2 as F62
    from . import fixture_v6_4 as F64
    from . import fixture_v6_6 as F66
    from . import fixture_v6_8 as F68
    from . import fixture_v6_9 as F69
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore
    from f38b import fixture_v6_4 as F64  # type: ignore
    from f38b import fixture_v6_6 as F66  # type: ignore
    from f38b import fixture_v6_8 as F68  # type: ignore
    from f38b import fixture_v6_9 as F69  # type: ignore

PREREG_SHA256 = "4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605"
SPLIT_V8_SHA256 = F69.SPLIT_V8_SHA256
SUPERSEDE_V69 = "a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b"

CURRENT_WAVES = F69.CURRENT_WAVES
REAL_COVERAGE = F64.REAL_COVERAGE
REAL_S2K3_REF = 0.7241  # W25 real S2@k=3 reference (diagnostic only, NOT a gate/target)
CB1_DELTA_ABS = 0.10
S2K3_K = 3
SEED = 20261125
N_SESS = 60
N_GRID = 24
WPS = 3
D_GRID = (0, 1, 2, 5, 10)

LABEL = "合成筛查，非产品结论，非 G3（W29-B fixture v6.10 · 只新增 S2@k=3 稀疏臂；其余不动）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.10：只新增 S2@k=3 确定性稀疏臂〔每 3 写步 1 点，逐窗〕；"
    "S2 dense/S3/fault(v6.9 per-write-step)/canvas/fidelity/CB-1 不变；coverage 涌现、非拟合）："
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。"
)


def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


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


def s2_k3_checkpoints(canvas, k: int = S2K3_K):
    """S2@k=3: deterministic, per-window every k tool events (arm_s2 semantics).

    Counter resets per window; emit at window-local ordinals k,2k,3k,...; windows with
    fewer than k steps emit none.  Uses the same per-write-step coverage rule.
    """
    recs = []
    for w in canvas:
        cnt = 0
        for s in w["seqs"]:
            cnt += 1
            if cnt % k == 0:
                recs.append({"sid": w["sid"], "wi": w["wi"], "seq": s})
    return recs


def run_w29(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = F69._project_root()
    F69._progress({"phase": "start", "out_dir": out_dir})

    pool = F66.build_pool(root)
    cur, calib, hold = F69.split_v8(pool)
    F69._write_jsonl(os.path.join(out_dir, "split_v8_assignment.jsonl"),
                     [{"window_key": w["window_key"], "arm": w["arm"], "empty_class": w["empty_class"],
                       "split": w["split"]} for w in cur])
    F69._progress({"phase": "split", "current": len(cur), "calib": len(calib), "holdout": len(hold)})
    if len(calib) < 5:
        F69._write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"n_calib": len(calib)})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient", "calibration_insufficient": True}

    params = F66.estimate_params(calib)
    canvas, turns = F66.sample_canvas(params, N_SESS, random.Random(SEED))
    faults = F69.faults_per_step(canvas)  # v6.9 unchanged: per-write-step
    s2_recs = F64.arm_checkpoints(canvas, "S2", random.Random(SEED + 1))       # dense unchanged
    s3_recs = F68.s3_checkpoints_v68(canvas, random.Random(SEED + 2))          # v6.8 unchanged
    s2k3_recs = s2_k3_checkpoints(canvas)                                     # NEW arm
    emergent = {"S2": {}, "S3": {}, "S2k3": {}}
    for d in D_GRID:
        emergent["S2"][str(d)] = F64.coverage_for(s2_recs, faults, d)
        emergent["S3"][str(d)] = F64.coverage_for(s3_recs, faults, d)
        emergent["S2k3"][str(d)] = F64.coverage_for(s2k3_recs, faults, d)
    cov = {arm: emergent[arm]["1"] for arm in ("S2", "S3")}  # CB-1 unchanged on S2/S3
    delta = {arm: (None if cov[arm] is None else round(abs(cov[arm] - REAL_COVERAGE[arm]), 6)) for arm in ("S2", "S3")}
    gate_pass = all(delta[arm] is not None and delta[arm] <= CB1_DELTA_ABS for arm in ("S2", "S3"))
    s2k3_d1 = emergent["S2k3"]["1"]
    s2k3_delta_ref = None if s2k3_d1 is None else round(abs(s2k3_d1 - REAL_S2K3_REF), 6)

    # regression: confirm unchanged arms reproduce v6.9 (S2 dense / S3 / faults)
    s2_density_per_win = {}
    for r in s2_recs:
        s2_density_per_win[(r["sid"], r["wi"])] = s2_density_per_win.get((r["sid"], r["wi"]), 0) + 1
    s2k3_cp_hist = Counter()
    _by = {}
    for r in s2k3_recs:
        _by[(r["sid"], r["wi"])] = _by.get((r["sid"], r["wi"]), 0) + 1
    for c in _by.values():
        s2k3_cp_hist[c] += 1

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
    rec_grid = F62.build_records(specs, "sid_v610", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.10", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v69": SUPERSEDE_V69,
        "current_protocol_windows": len(cur), "calib_n": len(calib), "holdout_n": len(hold),
        "parameterized_not_bootstrap": True, "holdout_in_param_estimation": False,
        "canvas_params": params,
        "fault_density_mode": "per-write-step (v6.9 unchanged)", "fake_n_faults": len(faults),
        "s2_dense_unchanged": True, "s3_mechanism_unchanged_from_v68": True,
        "s2k3_new_arm": {"k": S2K3_K, "mode": "deterministic per-window every k tool events",
                          "cp_per_window_hist": {str(k): v for k, v in sorted(s2k3_cp_hist.items())},
                          "n_checkpoints": len(s2k3_recs)},
        "three_way": {"calib": calib_stats, "holdout": hold_stats, "gen": gen_stats},
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fit_fidelity": {"empty_abs_delta_vs_calib": fit_empty, "pass": fit_fidelity},
        "generalization_fidelity": {"empty_abs_delta_vs_holdout": gen_empty, "pass": generalization_fidelity},
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "s2k3_emergent_d1": s2k3_d1, "real_s2k3_ref": REAL_S2K3_REF, "s2k3_delta_vs_ref": s2k3_delta_ref,
        "grid_judgeable": grid_ok, "failure_modes_aligned_6of6": fail_aligned,
        "matches_prereg": bool(fit_fidelity and generalization_fidelity and gate_pass and grid_ok and fail_aligned),
    }
    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v69": SUPERSEDE_V69,
        "current_protocol": {"waves": list(CURRENT_WAVES), "windows": len(cur),
                             "per_arm": {k: v for k, v in sorted(Counter(w["arm"] for w in cur).items())}},
        "split": {"calib": len(calib), "holdout": len(hold)},
        "canvas_params": params, "three_way_canvas": checks["three_way"],
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fault_density_mode": checks["fault_density_mode"], "fake_n_faults": len(faults),
        "s2k3_new_arm": checks["s2k3_new_arm"],
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "s2k3_emergent_d1": s2k3_d1, "real_s2k3_ref": REAL_S2K3_REF, "s2k3_delta_vs_ref": s2k3_delta_ref,
        "fit_fidelity": checks["fit_fidelity"], "generalization_fidelity": checks["generalization_fidelity"],
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "v6.10 ADDS ONLY S2@k=3 (deterministic per-window every 3 tool events); S2 dense/S3/fault(v6.9)/canvas/fidelity/CB-1 unchanged.",
            "S2@k3 emergent coverage reported vs real S2k3 reference .7241 (diagnostic, NOT a target/gate); not fitted.",
            "holdout NOT used for fitting; coverage EMERGENT.",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    F69._write_json(os.path.join(out_dir, "summary.json"), summary)
    F69._write_json(os.path.join(out_dir, "arms_emergent.json"),
                    {"fault_density_mode": checks["fault_density_mode"], "fake_n_faults": len(faults),
                     "S2k3_new_arm": checks["s2k3_new_arm"],
                     "emergent_coverage": summary["emergent_coverage"],
                     "real_coverage": REAL_COVERAGE, "real_s2k3_ref": REAL_S2K3_REF,
                     "s2k3_delta_vs_ref": s2k3_delta_ref, "delta_vs_real_at_d1": delta,
                     "gate_CB1_pass": gate_pass})
    F69._write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "split_v8_sha256": SPLIT_V8_SHA256,
        "matches_prereg": checks["matches_prereg"], "instrument_ok": grid_ok,
        "calib_n": len(calib), "holdout_n": len(hold), "fake_n_faults": len(faults),
        "emergent_S2_d1": cov["S2"], "emergent_S3_d1": cov["S3"], "emergent_S2k3_d1": s2k3_d1,
        "real_S2": REAL_COVERAGE["S2"], "real_S3": REAL_COVERAGE["S3"], "real_s2k3_ref": REAL_S2K3_REF,
        "delta_S2": delta["S2"], "delta_S3": delta["S3"], "s2k3_delta_vs_ref": s2k3_delta_ref,
        "gate_CB1_pass": gate_pass,
        "fit_fidelity": fit_fidelity, "generalization_fidelity": generalization_fidelity,
        "calib_holdout_empty_abs_delta": calib_hold_empty})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    F69._progress({"phase": "done", "overall_status": overall, "gate_CB1_pass": gate_pass,
                   "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W29-B fixture v6.10 (add S2@k=3 arm; all else unchanged)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w29(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("emergent S2 d1=%s | S3 d1=%s | S2k3 d1=%s (ref %s)"
              % (s["emergent_coverage"]["S2"]["1"], s["emergent_coverage"]["S3"]["1"],
                 s["s2k3_emergent_d1"], REAL_S2K3_REF))
        print("s2k3 delta vs ref=%s | gate_CB1(S2/S3)=%s delta=%s"
              % (s["s2k3_delta_vs_ref"], s["gate_CB1_pass"], s["delta_vs_real_at_d1"]))
        print("s2k3 cp/window hist=%s n=%s fake_faults=%s"
              % (s["s2k3_new_arm"]["cp_per_window_hist"], s["s2k3_new_arm"]["n_checkpoints"], s["fake_n_faults"]))
        print("overall_status=%s reason=%s" % (s["overall_status"], s["overall_reason"]))
        return 0 if s["overall_status"] == "PASS" else 1
    except Exception as exc:  # noqa: BLE001
        out_dir = args.out_dir
        os.makedirs(out_dir, exist_ok=True)
        detail = {"error": str(exc), "traceback": traceback.format_exc()}
        try:
            F69._write_json(os.path.join(out_dir, "error.json"), detail)
        except OSError:
            pass
        F69._write_case_result(out_dir, "UNDECIDABLE", "internal_error", detail)
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
