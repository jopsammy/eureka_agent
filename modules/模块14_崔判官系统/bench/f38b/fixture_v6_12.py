#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W42-A · fixture **v6.12**: fix ONLY the fake S2@k=3 short-window emit.

SUPERSEDE v6.11 (``8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018``)
--------------------------------------------------------------------------------
W41 same-canvas |Δ| = .6471 (real V9-holdout cov .7059 vs fake v6.11 S2@k3 every-3rd
cov .0588: 1-2 write-step windows emit ZERO points).  v6.12 changes ONLY the S2@k3
emit rule: per window, emit m = max(1, ceil(n_writes/3)) checkpoints at equal-chunk
centres (local ordinal round((j-0.5)*n/m)) — guaranteeing >=1 point per non-empty
window AND a first-step checkpoint (aligning real short-window behaviour: real has a
cp at every write step).  S2 dense / S3(v6.8) / fault(v6.9) / canvas-window-length
(v6.11) / estimator / CB-1 / CB-2 are UNCHANGED.  Coverage stays EMERGENT (not fitted).

CLAIM CEILING: synthetic screening only. Not G3 / 策略 / 九成 / causal.
"""

from __future__ import annotations

import argparse
import json
import math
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
    from . import fixture_v6_11 as F611
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore
    from f38b import fixture_v6_4 as F64  # type: ignore
    from f38b import fixture_v6_6 as F66  # type: ignore
    from f38b import fixture_v6_8 as F68  # type: ignore
    from f38b import fixture_v6_9 as F69  # type: ignore
    from f38b import fixture_v6_11 as F611  # type: ignore

PREREG_SHA256 = "96513427eb31022603abffe9188ed129697bec1a7989968ff67d89658c72310b"
SPLIT_V8_SHA256 = F69.SPLIT_V8_SHA256
SUPERSEDE_V611 = "8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018"

CURRENT_WAVES = F69.CURRENT_WAVES
REAL_COVERAGE = F64.REAL_COVERAGE
REAL_S2K3_REF = F611.REAL_S2K3_REF
CB1_DELTA_ABS = 0.10
SEED = 20261125
N_SESS = 60
N_GRID = 24
WPS = 3
D_GRID = (0, 1, 2, 5, 10)
S2K3_K = 3

LABEL = "合成筛查，非产品结论，非 G3（W42-A fixture v6.12 · 只改 S2@k3 短窗 emit=max(1,ceil(n/3))；其余不动）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.12：只改 fake S2@k3 每窗 emit=max(1,ceil(n/3))〔等分块中心〕，短窗也 emit≥1；"
    "S2 dense/S3(v6.8)/fault(v6.9)/canvas窗长(v6.11)/estimator/CB-1 不变；coverage 涌现、非拟合）："
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。product_conclusion=NOT_RUN；is_g3_evidence=false。"
)


def s2_k3_checkpoints_v612(canvas, k: int = S2K3_K):
    """S2@k=3 (v6.12): per window emit m=max(1,ceil(n/k)) points at equal-chunk centres.

    Local ordinal o_j = round((j-0.5)*n/m), j=1..m; clamp [1,n]; dedup.  For the observed
    short windows this yields a checkpoint at the FIRST write step (n=1->[1], n=2->[1],
    n=4->[1,3]), aligning real short-window behaviour (real has a cp at every write step).
    """
    recs = []
    for w in canvas:
        seqs = w["seqs"]
        n = len(seqs)
        if n == 0:
            continue
        m = max(1, math.ceil(n / k))
        ords = sorted({max(1, min(n, int(round((j - 0.5) * n / m)))) for j in range(1, m + 1)})
        for o in ords:
            recs.append({"sid": w["sid"], "wi": w["wi"], "seq": seqs[o - 1]})
    return recs


def run_w42(out_dir: str) -> dict[str, Any]:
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

    canvas, turns, params, s2_dist = F611.build_canvas_v611(calib)
    faults = F69.faults_per_step(canvas)                         # v6.9 unchanged
    s2_recs = F64.arm_checkpoints(canvas, "S2", random.Random(SEED + 1))   # dense unchanged
    s3_recs = F68.s3_checkpoints_v68(canvas, random.Random(SEED + 2))      # v6.8 unchanged
    s2k3_recs = s2_k3_checkpoints_v612(canvas)                             # <-- ONLY change
    emergent = {"S2": {}, "S3": {}, "S2k3": {}}
    for d in D_GRID:
        emergent["S2"][str(d)] = F64.coverage_for(s2_recs, faults, d)
        emergent["S3"][str(d)] = F64.coverage_for(s3_recs, faults, d)
        emergent["S2k3"][str(d)] = F64.coverage_for(s2k3_recs, faults, d)
    cov = {arm: emergent[arm]["1"] for arm in ("S2", "S3")}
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
    s2k3_ne_windows = len(fake_ne)
    s2k3_emitting_windows = len(_by)

    gen_windows = [{"n_writes": w["n_writes"], "arm": "gen", "session": w["sid"]} for w in canvas]
    calib_stats = F66._stats([{"n_writes": w["n_writes"], "arm": w["arm"], "session": w["session"]} for w in calib])
    hold_stats = F66._stats([{"n_writes": w["n_writes"], "arm": w["arm"], "session": w["session"]} for w in hold])
    gen_stats = F66._stats(gen_windows, turns=Counter(turns))
    fit_empty = None if (calib_stats["empty_rate"] is None or gen_stats["empty_rate"] is None) else abs(gen_stats["empty_rate"] - calib_stats["empty_rate"])
    gen_empty = None if (hold_stats["empty_rate"] is None or gen_stats["empty_rate"] is None) else abs(gen_stats["empty_rate"] - hold_stats["empty_rate"])
    fit_fidelity = (fit_empty is not None and fit_empty <= 0.10)
    generalization_fidelity = (gen_empty is not None and gen_empty <= 0.10)
    calib_hold_empty = None if (calib_stats["empty_rate"] is None or hold_stats["empty_rate"] is None) else abs(calib_stats["empty_rate"] - hold_stats["empty_rate"])

    ne = [w for w in canvas if w["n_writes"] > 0][:N_GRID]
    specs = [{"n_writes": w["n_writes"], "per_write": int(round(params["per_write_median"])) or 1,
              "is_empty": False, "tools": w["n_writes"], "cost": 0, "bucket": F62.nw_bucket(w["n_writes"])} for w in ne]
    rec_grid = F62.build_records(specs, "sid_v612", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.12", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v611": SUPERSEDE_V611,
        "current_protocol_windows": len(cur), "calib_n": len(calib), "holdout_n": len(hold),
        "parameterized_not_bootstrap": True, "holdout_in_param_estimation": False,
        "canvas_params": params,
        "s2k3_emit_rule": {"rule": "max(1,ceil(n_writes/3)) at equal-chunk centres",
                            "n_nonempty_windows": s2k3_ne_windows,
                            "n_windows_emitting": s2k3_emitting_windows,
                            "n_windows_emit_zero": s2k3_ne_windows - s2k3_emitting_windows,
                            "cp_per_window_hist": {str(k): v for k, v in sorted(s2k3_cp.items())},
                            "n_checkpoints": len(s2k3_recs),
                            "fake_lt3_fraction": round(fake_lt3 / len(fake_ne), 4) if fake_ne else None},
        "fault_density_mode": "per-write-step (v6.9 unchanged)", "fake_n_faults": len(faults),
        "s2_dense_unchanged": True, "s3_mechanism_unchanged_from_v68": True,
        "three_way": {"calib": calib_stats, "holdout": hold_stats, "gen": gen_stats},
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "fit_fidelity": {"empty_abs_delta_vs_calib": fit_empty, "pass": fit_fidelity},
        "generalization_fidelity": {"empty_abs_delta_vs_holdout": gen_empty, "pass": generalization_fidelity},
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "emergent_s2k3_cp_per_window_hist": {str(k): v for k, v in sorted(s2k3_cp.items())},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "s2k3_emergent_d1_gen_canvas": s2k3_d1, "real_s2k3_ref": REAL_S2K3_REF, "s2k3_delta_vs_ref_gen_canvas": s2k3_delta_ref,
        "grid_judgeable": grid_ok, "failure_modes_aligned_6of6": fail_aligned,
        "matches_prereg": bool(fit_fidelity and generalization_fidelity and gate_pass and grid_ok and fail_aligned),
    }
    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split_v8_sha256": SPLIT_V8_SHA256, "supersede_v611": SUPERSEDE_V611,
        "current_protocol": {"waves": list(CURRENT_WAVES), "windows": len(cur),
                             "per_arm": {k: v for k, v in sorted(Counter(w["arm"] for w in cur).items())}},
        "split": {"calib": len(calib), "holdout": len(hold)},
        "canvas_params": params, "three_way_canvas": checks["three_way"],
        "calib_holdout_empty_abs_delta": calib_hold_empty,
        "s2k3_emit_rule": checks["s2k3_emit_rule"],
        "fault_density_mode": checks["fault_density_mode"], "fake_n_faults": len(faults),
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3", "S2k3")},
        "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass,
        "s2k3_emergent_d1_gen_canvas": s2k3_d1, "real_s2k3_ref": REAL_S2K3_REF, "s2k3_delta_vs_ref_gen_canvas": s2k3_delta_ref,
        "fit_fidelity": checks["fit_fidelity"], "generalization_fidelity": checks["generalization_fidelity"],
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "v6.12 changes ONLY fake S2@k3 emit rule -> max(1,ceil(n/3)) at equal-chunk centres (short windows emit >=1, first-step cp present).",
            "S2 dense / S3(v6.8) / fault(v6.9) / canvas-window-length(v6.11) / estimator / CB-1 / CB-2 unchanged.",
            "GEN-canvas S2k3 reported here; SAME-canvas |Δ| vs real V9-holdout computed by separate evidence script.",
            "holdout NOT used for fitting; coverage EMERGENT.",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    F69._write_json(os.path.join(out_dir, "summary.json"), summary)
    F69._write_json(os.path.join(out_dir, "arms_emergent.json"),
                    {"fault_density_mode": checks["fault_density_mode"], "fake_n_faults": len(faults),
                     "s2k3_emit_rule": checks["s2k3_emit_rule"],
                     "emergent_coverage_gen_canvas": summary["emergent_coverage"],
                     "real_coverage": REAL_COVERAGE, "real_s2k3_ref": REAL_S2K3_REF,
                     "s2k3_delta_vs_ref_gen_canvas": s2k3_delta_ref, "delta_vs_real_at_d1": delta,
                     "gate_CB1_pass": gate_pass})
    F69._write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "split_v8_sha256": SPLIT_V8_SHA256,
        "matches_prereg": checks["matches_prereg"], "instrument_ok": grid_ok,
        "calib_n": len(calib), "holdout_n": len(hold), "fake_n_faults": len(faults),
        "emergent_S2_d1": cov["S2"], "emergent_S3_d1": cov["S3"], "emergent_S2k3_d1_gen": s2k3_d1,
        "real_S2": REAL_COVERAGE["S2"], "real_S3": REAL_COVERAGE["S3"], "real_s2k3_ref": REAL_S2K3_REF,
        "s2k3_emitting_windows": s2k3_emitting_windows, "s2k3_emit_zero_windows": s2k3_ne_windows - s2k3_emitting_windows,
        "gate_CB1_pass": gate_pass})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    F69._progress({"phase": "done", "overall_status": overall, "gate_CB1_pass": gate_pass})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W42-A fixture v6.12 (S2@k3 short-window emit fix)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w42(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("s2k3 emit: windows=%s zero=%s cps=%s hist=%s"
              % (s["s2k3_emit_rule"]["n_windows_emitting"], s["s2k3_emit_rule"]["n_windows_emit_zero"],
                 s["s2k3_emit_rule"]["n_checkpoints"], s["s2k3_emit_rule"]["cp_per_window_hist"]))
        print("emergent(gen) S2=%s S3=%s S2k3=%s (ref %s)"
              % (s["emergent_coverage"]["S2"]["1"], s["emergent_coverage"]["S3"]["1"],
                 s["s2k3_emergent_d1_gen_canvas"], REAL_S2K3_REF))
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
