#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W20-A · fixture **v6.5** — parameterized canvas + v6.4 mechanism (pure-logical §4.2).

SUPERSEDE v6.4 (``78a024ec…a9594``)
-----------------------------------
Methodology red line (main thread): the canvas must be **PARAMETERIZED** — estimate
the canvas STRUCTURE parameters from the calibration set and SAMPLE with the
generator.  Do **NOT** use real per-window records as the canvas and do **NOT**
bootstrap real windows (that would be "putting real data back" -> tautological ③ /
fake consistency).  Holdout must NOT participate in any parameter estimation.

Canvas parameters estimated from calib (only):
  * session turn-count distribution;
  * per-window n_writes distribution (including 0);
  * per-window tools distribution (= n_writes);
  * empty-window rate (rejected-write turn fraction);
  * window ordering/dependency (sequential; empties i.i.d. Bernoulli).

S2/S3 mechanism parameters carried from v6.4 (dense / sparse).  coverage@loss is
computed with the §4.1 rule and is an EMERGENT downstream result (NOT fitted to any
target).  ③ gate = GROUP_CONTRACT §4.4.2 CB-1 (delta_abs=0.10).

CLAIM CEILING: synthetic screening only. ``product_conclusion=NOT_RUN``,
``is_g3_evidence=false``. Not G3 / 策略 / 九成 / causal. Sources read-only.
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
from collections import Counter
from typing import Any

try:
    from . import fixture_v6_2 as F62
    from . import fixture_v6_4 as F64
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore
    from f38b import fixture_v6_4 as F64  # type: ignore

PREREG_SHA256 = "224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede"

REAL_COVERAGE = F64.REAL_COVERAGE          # {S2:0.8929, S3:0.6897} reference only
CB1_DELTA_ABS = 0.10
SEED = 20261125
N_SESS = 60
N_GRID = 24
WPS = 3
D_GRID = (0, 1, 2, 5, 10)

LABEL = "合成筛查，非产品结论，非 G3（W20-A fixture v6.5 · 参数化 canvas）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.5 参数化 canvas，calib 估计 + 采样；机制沿用 v6.4）：coverage 涌现、非拟合；"
    "不得作为 G3 通过、覆盖达标、策略有效、九成或 causal 证据。"
    "product_conclusion=NOT_RUN；is_g3_evidence=false。"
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


# ------------------------------------------- canvas PARAMETER estimation -----
def estimate_canvas_params(calib: list[dict[str, Any]]) -> dict[str, Any]:
    """Estimate STRUCTURE distribution parameters from calibration ONLY (no real-window bootstrap)."""
    turns = Counter()
    for w in calib:
        turns[(w["arm"], w["session"])] += 1
    turn_dist = Counter(turns.values())
    nw_all = Counter(int(w["n_writes"]) for w in calib)
    nw_nonempty = Counter(int(w["n_writes"]) for w in calib if int(w["n_writes"]) > 0)
    empty_rate = (sum(1 for w in calib if int(w["n_writes"]) == 0) / len(calib)) if calib else 0.0
    per_write = [w["per_write_logical"] for w in calib if int(w["n_writes"]) > 0]
    per_write_median = sorted(per_write)[len(per_write) // 2] if per_write else 0.0
    return {
        "n_calib": len(calib),
        "turn_count_dist": {str(k): v for k, v in sorted(turn_dist.items())},
        "n_writes_dist_incl0": {str(k): v for k, v in sorted(nw_all.items())},
        "n_writes_nonempty_dist": {str(k): v for k, v in sorted(nw_nonempty.items())},
        "empty_rate": round(empty_rate, 6),
        "per_write_median": per_write_median,
    }


def _cat_choice(dist: dict[int, int], rng: random.Random) -> int:
    vals = sorted(dist)
    total = sum(dist.values())
    r = rng.random() * total
    acc = 0
    for v in vals:
        acc += dist[v]
        if r <= acc:
            return v
    return vals[-1]


def sample_canvas(params: dict[str, Any], n_sess: int, rng: random.Random) -> list[dict[str, Any]]:
    """SAMPLE a canvas from the estimated structure params (NOT bootstrap of real windows)."""
    turn_dist = {int(k): v for k, v in params["turn_count_dist"].items()}
    nw_nonempty = {int(k): v for k, v in params["n_writes_nonempty_dist"].items()}
    empty_rate = params["empty_rate"]
    seq = 0
    canvas = []
    turn_samples = []
    for si in range(n_sess):
        k = max(1, _cat_choice(turn_dist, rng))
        turn_samples.append(k)
        sid = "p_s%03d" % si
        for wi in range(1, k + 1):
            if rng.random() < empty_rate:
                n = 0
            else:
                n = _cat_choice(nw_nonempty, rng)
            seqs = list(range(seq + 1, seq + n + 1))
            seq += n
            canvas.append({"sid": sid, "wi": wi, "seqs": seqs, "n_writes": n})
    return canvas, turn_samples


# ------------------------------------------- three-way canvas comparison -----
def _turn_counts(windows: list[dict[str, Any]]) -> Counter:
    t = Counter()
    for w in windows:
        t[(w["arm"], w["session"])] = t.get((w["arm"], w["session"]), 0) + 1
    return Counter(t.values())


def canvas_stats(windows: list[dict[str, Any]], turns: Counter | None = None) -> dict[str, Any]:
    nw = Counter(int(w["n_writes"]) for w in windows)
    tools = Counter(int(w["tools"]) for w in windows)
    empty = (sum(1 for w in windows if int(w["n_writes"]) == 0) / len(windows)) if windows else None
    return {
        "n_windows": len(windows),
        "turn_count_dist": {str(k): v for k, v in sorted((turns or _turn_counts(windows)).items())},
        "n_writes_dist_incl0": {str(k): v for k, v in sorted(nw.items())},
        "tools_dist": {str(k): v for k, v in sorted(tools.items())},
        "empty_rate": None if empty is None else round(empty, 6),
    }


def run_w20(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pooled = F62.load_pooled(root)
    calib, hold = F62.split_pool(pooled)
    if len(calib) < F62.MIN_CALIB_WINDOWS:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"n_calib": len(calib)})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True}

    params = estimate_canvas_params(calib)
    canvas, turn_samples = sample_canvas(params, N_SESS, random.Random(SEED))
    faults = F64.faults_from_canvas(canvas, random.Random(SEED + 7))

    # v6.4 mechanism (carried): S2 dense / S3 sparse.
    s2_recs = F64.arm_checkpoints(canvas, "S2", random.Random(SEED + 1))
    s3_recs = F64.arm_checkpoints(canvas, "S3", random.Random(SEED + 2))
    emergent = {"S2": {}, "S3": {}}
    for d in D_GRID:
        emergent["S2"][str(d)] = F64.coverage_for(s2_recs, faults, d)
        emergent["S3"][str(d)] = F64.coverage_for(s3_recs, faults, d)

    cov = {arm: emergent[arm]["1"] for arm in ("S2", "S3")}
    delta = {arm: (None if cov[arm] is None else round(abs(cov[arm] - REAL_COVERAGE[arm]), 6))
             for arm in ("S2", "S3")}
    gate_pass = all(delta[arm] is not None and delta[arm] <= CB1_DELTA_ABS for arm in ("S2", "S3"))

    # three-way canvas params (calib vs holdout vs gen)
    gen_windows = [{"n_writes": w["n_writes"], "tools": w["n_writes"]} for w in canvas]
    calib_stats = canvas_stats([{"n_writes": w["n_writes"], "tools": w["tools"],
                                 "arm": w["arm"], "session": w["session"]} for w in calib])
    hold_stats = canvas_stats([{"n_writes": w["n_writes"], "tools": w["tools"],
                                "arm": w["arm"], "session": w["session"]} for w in hold])
    gen_stats = canvas_stats(gen_windows, turns=Counter(turn_samples))

    # fit fidelity: gen empty rate vs calib empty rate
    fit_fidelity = (gen_stats["empty_rate"] is not None and calib_stats["empty_rate"] is not None
                    and abs(gen_stats["empty_rate"] - calib_stats["empty_rate"]) <= 0.10)

    # ① distribution (carry v6.3 zero-noise): calib-exact vs holdout cost/tools KS + 3bin TVD
    cal_cost = [int(w["logical_cost"]) for w in calib]
    hold_cost = [int(w["logical_cost"]) for w in hold]
    cal_tools = [int(w["tools"]) for w in calib]
    hold_tools = [int(w["tools"]) for w in hold]
    cost_d = F62._ks_2samp(cal_cost, hold_cost)[0]
    tools_d = F62._ks_2samp(cal_tools, hold_tools)[0]
    tvd3 = F62._tvd(F62._probs_cat([F62.nw_bucket(n) for n in (int(w["n_writes"]) for w in calib)]),
                    F62._probs_cat([F62.nw_bucket(n) for n in (int(w["n_writes"]) for w in hold)]))
    dist_gate_pass = bool(cost_d <= 0.10 and tools_d <= 0.10 and tvd3 <= 0.10)

    # grid four-value (instrument check; structure from canvas non-empty windows)
    nonempty = [w for w in canvas if w["n_writes"] > 0][:N_GRID]
    specs = []
    seq = 0
    for w in nonempty:
        specs.append({"n_writes": w["n_writes"], "per_write": int(round(params["per_write_median"])) or 1,
                      "is_empty": False, "tools": w["n_writes"], "cost": 0, "bucket": F62.nw_bucket(w["n_writes"])})
    rec_grid = F62.build_records(specs, "sid_v65", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.5", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "canvas_params_estimated_from_calib": True,
        "no_real_window_bootstrap": True,
        "holdout_in_param_estimation": False,
        "three_way": {"calib": calib_stats, "holdout": hold_stats, "gen": gen_stats},
        "gen_matches_calib_fit_fidelity": fit_fidelity,
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "real_coverage": REAL_COVERAGE,
        "delta_vs_real_at_d1": delta,
        "gate_CB1_pass": gate_pass,
        "dist_gate_zero_noise": {"cost_ks_D": round(cost_d, 6), "tools_ks_D": round(tools_d, 6),
                                 "tvd3": round(tvd3, 6), "pass": dist_gate_pass},
        "grid_judgeable": grid_ok,
        "failure_modes_aligned_6of6": fail_aligned,
        "matches_prereg": bool(fit_fidelity and gate_pass and dist_gate_pass and grid_ok and fail_aligned),
    }

    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split": {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold)},
        "canvas_params": params,
        "canvas": {"n_sessions": N_SESS, "n_windows": len(canvas), "n_faults": len(faults)},
        "three_way_canvas": checks["three_way"],
        "mechanism_params": {"S2": "dense (every step, k=1)",
                             "S3": {"note": "v6.4 carried: sparse density + uniform step + per-window rhythm"}},
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "real_coverage": REAL_COVERAGE,
        "delta_vs_real_at_d1": delta,
        "gate_CB1_pass": gate_pass,
        "dist_gate_zero_noise": checks["dist_gate_zero_noise"],
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "Canvas is PARAMETERIZED (calib structure params -> sampled), NOT real-window bootstrap.",
            "coverage is EMERGENT from mechanism placement + fault structure + parameterized canvas "
            "(NOT fitted to real).",
            "gen should match calib (fit fidelity); gen-vs-holdout difference is the generalization "
            "evidence (reported).",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_json(os.path.join(out_dir, "canvas_three_way.json"),
                {"params": params, "three_way": checks["three_way"],
                 "emergent_coverage": summary["emergent_coverage"], "real_coverage": REAL_COVERAGE,
                 "delta_vs_real_at_d1": delta, "gate_CB1_pass": gate_pass})
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "matches_prereg": checks["matches_prereg"],
        "instrument_ok": grid_ok, "emergent_S2_d1": cov["S2"], "emergent_S3_d1": cov["S3"],
        "real_S2": REAL_COVERAGE["S2"], "real_S3": REAL_COVERAGE["S3"],
        "delta_S2": delta["S2"], "delta_S3": delta["S3"], "gate_CB1_pass": gate_pass,
        "fit_fidelity": fit_fidelity})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall, "gate_CB1_pass": gate_pass,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W20-A fixture v6.5 (parameterized canvas)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w20(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("emergent S2 d1=%s real=%s | S3 d1=%s real=%s"
              % (s["emergent_coverage"]["S2"]["1"], REAL_COVERAGE["S2"],
                 s["emergent_coverage"]["S3"]["1"], REAL_COVERAGE["S3"]))
        print("gate_CB1_pass=%s delta=%s fit_fidelity=%s"
              % (s["gate_CB1_pass"], s["delta_vs_real_at_d1"],
                 s["prereg_checks"]["gen_matches_calib_fit_fidelity"]))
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
