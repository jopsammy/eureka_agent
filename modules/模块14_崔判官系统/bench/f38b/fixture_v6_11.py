#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W30-A · fixture **v6.11**: align ONLY the fake canvas window-length carry.

SUPERSEDE v6.10 (``4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605``)
--------------------------------------------------------------------------------
W30 diagnosis (CANVAS_WINDOWLEN_DIAG_W30): the fake canvas window-length distribution
was the ALL-ARM pooled calib (short: 50% windows <3 steps -> deterministic k=3 emits
ZERO S2k3 points), whereas the real coverage canvas is the S2-arm windows (long:
{2,4,6,12,18}, none <2).  v6.11 changes ONLY the per-window write-step sampling
distribution to the calib S2-arm window length ({2:1,4:1,6:3,18:1}); turn structure /
empty_rate / S2 dense / S3 (v6.8) / S2@k=3 (v6.10) / fault density (v6.9) / estimator /
CB-1 / CB-2 are all UNCHANGED.  Coverage stays EMERGENT (not fitted).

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
    from . import fixture_v6_10 as F610
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore
    from f38b import fixture_v6_4 as F64  # type: ignore
    from f38b import fixture_v6_6 as F66  # type: ignore
    from f38b import fixture_v6_8 as F68  # type: ignore
    from f38b import fixture_v6_9 as F69  # type: ignore
    from f38b import fixture_v6_10 as F610  # type: ignore

PREREG_SHA256 = "8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018"
SPLIT_V8_SHA256 = F69.SPLIT_V8_SHA256
SUPERSEDE_V610 = "4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605"

CURRENT_WAVES = F69.CURRENT_WAVES
REAL_COVERAGE = F64.REAL_COVERAGE
REAL_S2K3_REF = F610.REAL_S2K3_REF
CB1_DELTA_ABS = 0.10
SEED = 20261125
N_SESS = 60
N_GRID = 24
WPS = 3
D_GRID = (0, 1, 2, 5, 10)

LABEL = "合成筛查，非产品结论，非 G3（W30-A fixture v6.11 · 只改画布窗长承载→calib S2 臂；其余不动）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.11：只把 fake 画布每窗写步数采样分布对齐到 calib S2 臂窗长〔real coverage 画布口径〕；"
    "S2 dense/S3(v6.8)/S2@k3(v6.10)/fault(v6.9 per-write-step)/estimator/CB-1 不变；coverage 涌现、非拟合）："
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


def calib_s2_window_dist(calib):
    """Per-window write-step distribution of the calib S2 arm (the real coverage canvas arm)."""
    s2 = [w for w in calib if w["arm"] == "S2"]
    nw = Counter(int(w["n_writes"]) for w in s2 if int(w["n_writes"]) > 0)
    return {int(k): v for k, v in sorted(nw.items())}, len(s2), sum(nw.values())


def build_canvas_v611(calib):
    """Canvas: SAME as v6.10 EXCEPT per-window write-step dist = calib S2-arm window length."""
    params = F66.estimate_params(calib)
    s2_dist, n_s2, n_s2_ne = calib_s2_window_dist(calib)
    params = dict(params)
    params["n_writes_nonempty_dist"] = {str(k): v for k, v in sorted(s2_dist.items())}
    canvas, turns = F66.sample_canvas(params, N_SESS, random.Random(SEED))
    return canvas, turns, params, s2_dist


def run_w30(out_dir: str) -> dict[str, Any]:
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

    canvas, turns, params, s2_dist = build_canvas_v611(calib)
    faults = F69.faults_per_step(canvas)                      # v6.9 unchanged: per-write-step
    s2_recs = F64.arm_checkpoints(canvas, "S2", random.Random(SEED + 1))   # dense unchanged
    s3_recs = F68.s3_checkpoints_v68(canvas, random.Random(SEED + 2))      # v6.8 unchanged
    s2k3_recs = F610.s2_k3_checkpoints(canvas)                             # v6.10 unchanged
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

    fake_ne = [w for w in canvas if int(w["n_writes"]) > 0]
    fake_nw_hist = {str(k): v for k, v in sorted(Counter(int(w["n_writes"]) for w in fake_ne).items())}
    s2k3_cp = {}
    _by = {}
    for r in s2k3_recs:
        _by[(r["sid"], r["wi"])] = _by.get((r["sid"], r["wi"]), 0) + 1
    for c in _by.values():
        s2k3_cp[c] = s2k3_cp.get(c, 0) + 1
    fake_lt3 = sum(1 for w in fake_ne if int(w["n_writes"]) < 3)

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
    rec_grid = F62.build_records(specs, "sid_v611", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.11", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v610": SUPERSEDE_V610,
        "current_protocol_windows": len(cur), "calib_n": len(calib), "holdout_n": len(hold),
        "parameterized_not_bootstrap": True, "holdout_in_param_estimation": False,
        "canvas_params": params,
        "window_len_aligned": {"mode": "calib S2-arm window length",
                                "calib_s2_dist": {str(k): v for k, v in sorted(s2_dist.items())},
                                "fake_canvas_nonempty_nw_hist": fake_nw_hist,
                                "fake_nonempty_windows": len(fake_ne),
                                "fake_windows_lt3": fake_lt3,
                                "fake_lt3_fraction": round(fake_lt3 / len(fake_ne), 4) if fake_ne else None},
        "fault_density_mode": "per-write-step (v6.9 unchanged)", "fake_n_faults": len(faults),
        "s2_dense_unchanged": True, "s3_mechanism_unchanged_from_v68": True, "s2k3_rule_unchanged_from_v610": True,
        "three_way": {"calib": calib_stats, "holdout": hold_stats, "gen": gen_stats},
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fit_fidelity": {"empty_abs_delta_vs_calib": fit_empty, "pass": fit_fidelity},
        "generalization_fidelity": {"empty_abs_delta_vs_holdout": gen_empty, "pass": generalization_fidelity},
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "emergent_s2k3_cp_per_window_hist": {str(k): v for k, v in sorted(s2k3_cp.items())},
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
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v610": SUPERSEDE_V610,
        "current_protocol": {"waves": list(CURRENT_WAVES), "windows": len(cur),
                             "per_arm": {k: v for k, v in sorted(Counter(w["arm"] for w in cur).items())}},
        "split": {"calib": len(calib), "holdout": len(hold)},
        "canvas_params": params, "window_len_aligned": checks["window_len_aligned"],
        "three_way_canvas": checks["three_way"], "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fault_density_mode": checks["fault_density_mode"], "fake_n_faults": len(faults),
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "emergent_s2k3_cp_per_window_hist": checks["emergent_s2k3_cp_per_window_hist"],
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "s2k3_emergent_d1": s2k3_d1, "real_s2k3_ref": REAL_S2K3_REF, "s2k3_delta_vs_ref": s2k3_delta_ref,
        "fit_fidelity": checks["fit_fidelity"], "generalization_fidelity": checks["generalization_fidelity"],
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "v6.11 changes ONLY fake canvas per-window write-step sampling -> calib S2-arm window length (real coverage canvas口径).",
            "S2 dense / S3(v6.8) / S2@k3(v6.10) / fault(v6.9 per-write-step) / estimator / CB-1 / CB-2 unchanged.",
            "holdout NOT used for fitting; coverage EMERGENT.",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    F69._write_json(os.path.join(out_dir, "summary.json"), summary)
    F69._write_json(os.path.join(out_dir, "windowlen_and_arms.json"),
                    {"window_len_aligned": checks["window_len_aligned"], "fake_n_faults": len(faults),
                     "emergent_coverage": summary["emergent_coverage"],
                     "emergent_s2k3_cp_per_window_hist": checks["emergent_s2k3_cp_per_window_hist"],
                     "real_coverage": REAL_COVERAGE, "real_s2k3_ref": REAL_S2K3_REF,
                     "s2k3_delta_vs_ref": s2k3_delta_ref, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass})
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
    parser = argparse.ArgumentParser(description="W30-A fixture v6.11 (align canvas window length to calib S2-arm)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w30(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("emergent S2 d1=%s real=%s | S3 d1=%s real=%s | S2k3 d1=%s ref=%s"
              % (s["emergent_coverage"]["S2"]["1"], REAL_COVERAGE["S2"],
                 s["emergent_coverage"]["S3"]["1"], REAL_COVERAGE["S3"],
                 s["s2k3_emergent_d1"], REAL_S2K3_REF))
        print("delta S2=%s S3=%s | s2k3Δref=%s | gate_CB1=%s"
              % (s["delta_vs_real_at_d1"]["S2"], s["delta_vs_real_at_d1"]["S3"],
                 s["s2k3_delta_vs_ref"], s["gate_CB1_pass"]))
        print("canvas nonempty nw hist=%s lt3_frac=%s fake_faults=%s"
              % (s["window_len_aligned"]["fake_canvas_nonempty_nw_hist"],
                 s["window_len_aligned"]["fake_lt3_fraction"], s["fake_n_faults"]))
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
