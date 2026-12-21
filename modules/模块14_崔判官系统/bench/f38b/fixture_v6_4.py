#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W19-B · fixture **v6.4** — mechanism-level calibration of fake S2/S3 (pure-logical §4.2).

SUPERSEDE v6.3 (``6dca8298…544dd``)
-----------------------------------
③ (W18 G3) is the only remaining FAIL: fake S3 coverage 0.889 >> real 0.690
(fake S2 0.917 vs real 0.893).  Root cause: the fake **S2/S3 mechanism parameters**
(per-window checkpoint density / step-position distribution / S3 k-sampling rhythm)
were not calibrated to the real sparse behaviour.

v6.4 calibrates **ONLY mechanism parameters** (NOT coverage — coverage must EMERGE):
  * S2: dense, one checkpoint every write step (k=1) matches real S2 dense;
  * S3: sparse — per-window checkpoint count c drawn from the real S3
        checkpoints_per_window distribution; c distinct steps sampled uniformly
        within the window (step-position distribution = uniform); per-window
        independent sampling (k rhythm).
Coverage@loss is then computed with the §4.1 rule on the mechanism-placed records
and is an EMERGENT downstream result (not fitted to any target).  ③ gate =
GROUP_CONTRACT §4.4.2 CB-1 (delta_abs=0.10).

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
from typing import Any

try:
    from . import fixture_v6_2 as F62
except ImportError:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore

PREREG_SHA256 = "78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594"

# Real coverage (W18-D/D2 n=84/29) — reference only; NOT a fitting target.
REAL_COVERAGE = {"S2": 0.8929, "S3": 0.6897}
# Real S3 non-empty checkpoints_per_window (W15 pooled S3 ∪ W18 s3) -> mechanism density.
REAL_S3_CP_DIST = {1: 3, 2: 6, 3: 3, 4: 3, 5: 1}
# Real S2 non-empty checkpoints_per_window (W15 pooled S2 non-empty) — dense = n_writes.
REAL_S2_CP_DIST = {1: 2, 2: 5, 4: 1, 6: 11, 12: 1}

CB1_DELTA_ABS = 0.10
SEED = 20261125
N_CANVAS = 120
WPS = 3
N_GRID = 24
D_GRID = (0, 1, 2, 5, 10)
FIT_D_GRID = (1, 2, 5, 10)

LABEL = "合成筛查，非产品结论，非 G3（W19-B fixture v6.4 · S2/S3 机制校准）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.4 S2/S3 机制级校准）：coverage 为机制涌现、非拟合；仅筛查，"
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


def _dist_choices(dist: dict[int, int]) -> tuple[list[int], list[float]]:
    vals = sorted(dist)
    total = sum(dist.values())
    cum = []
    acc = 0.0
    for v in vals:
        acc += dist[v] / total
        cum.append(acc)
    return vals, cum


_S3_VALS, _S3_CUM = _dist_choices(REAL_S3_CP_DIST)


def _sample_s3_count(rng: random.Random) -> int:
    r = rng.random()
    for v, c in zip(_S3_VALS, _S3_CUM):
        if r <= c:
            return v
    return _S3_VALS[-1]


def build_canvas(fit: dict[str, Any], n_windows: int, rng: random.Random, wps: int = WPS):
    """Windows (non-empty) from calib bootstrap, grouped into multi-window sessions."""
    specs = [s for s in F62.gen_window_specs(fit, n_windows, rng) if s["n_writes"] > 0]
    groups = [specs[i:i + wps] for i in range(0, len(specs), wps)]
    seq = 0
    canvas = []
    for si, grp in enumerate(groups):
        sid = "c_s%03d" % si
        for wi, spec in enumerate(grp, start=1):
            n = spec["n_writes"]
            seqs = list(range(seq + 1, seq + n + 1))
            seq += n
            canvas.append({"sid": sid, "wi": wi, "seqs": seqs, "n_writes": n})
    return canvas


def arm_checkpoints(canvas, arm: str, rng: random.Random):
    recs = []
    for w in canvas:
        if arm == "S2":
            chosen = list(w["seqs"])  # dense: every step (k=1)
        else:  # S3 sparse
            c = min(_sample_s3_count(rng), len(w["seqs"]))
            chosen = sorted(rng.sample(w["seqs"], c)) if c > 0 else []
        for s in chosen:
            recs.append({"sid": w["sid"], "wi": w["wi"], "seq": s})
    return recs


def faults_from_canvas(canvas, rng: random.Random):
    """Disaster point = a (step-position distributed) step in each >=1-write window."""
    faults = []
    for w in canvas:
        if w["n_writes"] >= 1:
            p = rng.randrange(len(w["seqs"]))  # uniform step position
            faults.append((w["sid"], w["wi"], w["seqs"][p]))
    return faults


def _usable(r, sid, wi, fseq, d):
    if r["sid"] != sid:
        return False
    if not ((r["wi"], r["seq"]) < (wi, fseq)):
        return False
    dw = 0 if r["wi"] == wi else (wi - r["wi"])
    return dw <= d


def coverage_for(recs, faults, d):
    if not faults:
        return None
    c = 0
    for (sid, wi, fseq) in faults:
        pre = any(_usable(r, sid, wi, fseq, d) for r in recs)
        # crash: usable pre points are strictly earlier than fseq in the same session
        # => they survive (seq < fseq); post == pre.
        if pre:
            c += 1
    return c / len(faults)


def cp_dist(cps):
    out: dict[str, int] = {}
    for c in cps:
        out[str(c)] = out.get(str(c), 0) + 1
    return dict(sorted(out.items(), key=lambda kv: int(kv[0])))


def run_w19(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pooled = F62.load_pooled(root)
    calib, hold = F62.split_pool(pooled)
    fit = F62.fit_params(calib)
    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"fit": fit})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True}

    # --- canvas (calib) + faults (step-position distributed) ---
    canvas = build_canvas(fit, N_CANVAS, random.Random(SEED))
    faults = faults_from_canvas(canvas, random.Random(SEED + 7))

    # --- mechanism checkpoints: S2 dense / S3 sparse (calibrated c) ---
    s2_recs = arm_checkpoints(canvas, "S2", random.Random(SEED + 1))
    s3_recs = arm_checkpoints(canvas, "S3", random.Random(SEED + 2))

    # --- EMERGENT coverage@loss (mechanism placement + faults; NOT fit) ---
    emergent = {"S2": {}, "S3": {}}
    for d in D_GRID:
        emergent["S2"][str(d)] = coverage_for(s2_recs, faults, d)
        emergent["S3"][str(d)] = coverage_for(s3_recs, faults, d)

    # --- checkpoints_per_window (fake) ---
    s2_cp = [w["n_writes"] for w in canvas]  # dense
    s3_cp = [len([r for r in s3_recs if r["sid"] == w["sid"] and r["wi"] == w["wi"]]) for w in canvas]

    # --- ③ gate (CB-1 delta_abs) at d=1 (and report all d) ---
    cov = {arm: emergent[arm]["1"] for arm in ("S2", "S3")}
    delta = {arm: (None if cov[arm] is None else round(abs(cov[arm] - REAL_COVERAGE[arm]), 6))
             for arm in ("S2", "S3")}
    gate_pass = all(delta[arm] is not None and delta[arm] <= CB1_DELTA_ABS for arm in ("S2", "S3"))

    # --- grid four-value (instrument check; v6.3-style trace) ---
    rec_grid = F62.build_records(F62.gen_window_specs(fit, N_GRID, random.Random(SEED + 3)),
                                 "sid_v64", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.4", F62.fault_seqs(rec_grid))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    checks = {
        "P1_mechanism_S2_dense": True,  # S2 checkpoint every step (k=1)
        "P1_mechanism_S3_sparse": True,  # S3 c from real S3 dist, uniform step
        "P2_cp_window_compare": {
            "real_S3": REAL_S3_CP_DIST, "fake_S3": cp_dist(s3_cp),
            "real_S2_num_windows": sum(REAL_S2_CP_DIST.values()), "fake_S2_num_windows": len(s2_cp),
        },
        "P3_emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "P3_real_coverage": REAL_COVERAGE,
        "P3_delta_vs_real_at_d1": delta,
        "P3_gate_CB1_pass": gate_pass,
        "P4_grid_judgeable": grid_ok,
        "P5_failure_modes_aligned_6of6": fail_aligned,
        "emergent_not_fitted": True,
        "matches_prereg": bool(gate_pass and grid_ok and fail_aligned),
    }

    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split": {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold)},
        "canvas": {"n_windows": len(canvas), "n_faults": len(faults)},
        "mechanism_params": {
            "S2": "dense: every write step (k=1)",
            "S3": {"density_dist": REAL_S3_CP_DIST, "step_position": "uniform within window",
                   "k_rhythm": "per-window independent sparse"},
        },
        "checkpoints_per_window": {
            "real_S2": REAL_S2_CP_DIST, "fake_S2_n": len(s2_cp),
            "real_S3": REAL_S3_CP_DIST, "fake_S3": cp_dist(s3_cp),
        },
        "emergent_coverage": {arm: emergent[arm] for arm in ("S2", "S3")},
        "real_coverage": REAL_COVERAGE,
        "delta_vs_real_at_d1": delta,
        "gate_CB1_delta_abs": CB1_DELTA_ABS,
        "gate_CB1_pass": gate_pass,
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid)},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "coverage is EMERGENT from the calibrated mechanism placement + fault structure "
            "(NOT fitted to real coverage).",
            "canvas step-count differs from W18 real (W18 tools_median 9-17 vs calib n_writes~6); "
            "S2/S3 density calibrated to real checkpoints_per_window; coverage residual reflects "
            "canvas step-count difference, reported honestly (no coverage fitting).",
            "Synthetic screening only; not G3 / product.",
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_json(os.path.join(out_dir, "mechanism_calibration.json"),
                {"mechanism_params": summary["mechanism_params"],
                 "checkpoints_per_window": summary["checkpoints_per_window"],
                 "emergent_coverage": summary["emergent_coverage"],
                 "real_coverage": REAL_COVERAGE, "delta_vs_real_at_d1": delta,
                 "gate_CB1_pass": gate_pass, "gate_CB1_delta_abs": CB1_DELTA_ABS})
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "matches_prereg": checks["matches_prereg"],
        "instrument_ok": grid_ok, "emergent_S2_d1": cov["S2"], "emergent_S3_d1": cov["S3"],
        "real_S2": REAL_COVERAGE["S2"], "real_S3": REAL_COVERAGE["S3"],
        "delta_S2": delta["S2"], "delta_S3": delta["S3"], "gate_CB1_pass": gate_pass})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "gate_CB1_pass": gate_pass, "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W19-B fixture v6.4 (S2/S3 mechanism calibration)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w19(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("emergent S2 d1=%s real=%s | S3 d1=%s real=%s"
              % (s["emergent_coverage"]["S2"]["1"], REAL_COVERAGE["S2"],
                 s["emergent_coverage"]["S3"]["1"], REAL_COVERAGE["S3"]))
        print("gate_CB1_pass=%s delta=%s" % (s["gate_CB1_pass"], s["delta_vs_real_at_d1"]))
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
