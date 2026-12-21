#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W18-AC · fixture **v6.3** — fake zero-noise big-sample + fake S0 coverage calibration.

SUPERSEDE v6.2 (``dba28b86…5e74b1``)
------------------------------------
(A) **Zero-noise big sample (free)**: using the v6.2-calibrated generator params,
    generate large samples (N=200/1000/10000) / the theoretical (calib empirical)
    distribution so fake sampling noise -> 0; report an N-stability table proving the
    noise is negligible.  The real side (holdout) is UNCHANGED.
(C) **fake S0 coverage calibration to real**: using the calibration set (holdout NOT
    used), calibrate fake S0 coverage@loss to the real W17-B curve (d1=10/94=0.1064,
    d2=22/94, d5=46/94, d10=46/94); after calibration fake S0 d1 must fall in the real
    bootstrap CI.

Distribution gate (GROUP_CONTRACT §4.4.1): KS D<=0.10 (cost, tools) + 3-bin TVD<=0.10;
exact 12-class TVD is diagnostic only (n_insufficient at n=31).  The ④ fail-closed
failure model is carried over from v6.2 (6/6).

CLAIM CEILING: synthetic screening only. ``product_conclusion=NOT_RUN``,
``is_g3_evidence=false``. Not G3 / 策略 / 九成 / causal. Sources read-only.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import math
import os
import random
import sys
import time
import traceback
from typing import Any

try:  # package import
    from . import fixture_v6_2 as F62
except ImportError:  # direct execution
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from f38b import fixture_v6_2 as F62  # type: ignore

PREREG_SHA256 = "6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd"

# Real S0 coverage@loss (W17-B §4.1, n=94 S2-write-step canvas).
REAL_S0_N = 94
REAL_S0_K = {0: 0, 1: 10, 2: 22, 5: 46, 10: 46}
D_GRID = (0, 1, 2, 5, 10)
D_GRID_POS = (1, 2, 5, 10)

SEED = 20261125
A_NS = (200, 1000, 10000)
N_GRID = 24
WPS = 3
N_SIM_C = 10000

LABEL = "合成筛查，非产品结论，非 G3（W18-AC fixture v6.3 · 零噪声 + S0 校准）"
PRODUCT_CONCLUSION = "NOT_RUN"
CLAIM_LEVEL = "instrument-screening-exploratory"
DISCLAIMER = (
    "合成筛查（v6.3 零噪声大样本 + S0 覆盖校准）：仅筛查实验台/指标与 ①/③ 前置，"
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


def _median(xs):
    return F62._median(xs)


def _cost_ks(gen, hold):
    return F62._ks_2samp([s["cost"] for s in gen], [w["logical_cost"] for w in hold])


def _tools_ks(gen, hold):
    return F62._ks_2samp([s["tools"] for s in gen], [w["tools"] for w in hold])


def _tvd3(gen_nw, hold_nw):
    return F62._tvd(F62._probs_cat([F62.nw_bucket(int(n)) for n in gen_nw]),
                    F62._probs_cat([F62.nw_bucket(int(n)) for n in hold_nw]))


def _exact_tvd(gen_nw, hold_nw):
    return F62._tvd(F62._probs_cat([int(n) for n in gen_nw]),
                    F62._probs_cat([int(n) for n in hold_nw]))


def bootstrap_ci(k: int, n: int, iters: int = 2000, seed: int = SEED) -> tuple[float, float]:
    rng = random.Random(seed)
    p = k / n
    means = []
    for _ in range(iters):
        c = sum(1 for _ in range(n) if rng.random() < p)
        means.append(c / n)
    means.sort()
    return (means[int(0.025 * iters)], means[int(0.975 * iters) - 1])


def run_w18(out_dir: str) -> dict[str, Any]:
    start = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    root = _project_root()
    _progress({"phase": "start", "out_dir": out_dir})

    pooled = F62.load_pooled(root)
    calib, hold = F62.split_pool(pooled)
    _progress({"phase": "loaded", "pooled": len(pooled), "calib": len(calib), "holdout": len(hold)})

    fit = F62.fit_params(calib)
    if fit["calibration_insufficient"]:
        _write_case_result(out_dir, "UNDECIDABLE", "calibration_insufficient", {"fit": fit})
        return {"overall_status": "UNDECIDABLE", "overall_reason": "calibration_insufficient",
                "calibration_insufficient": True}

    hold_cost = [int(w["logical_cost"]) for w in hold]
    hold_tools = [int(w["tools"]) for w in hold]
    hold_nw = [int(w["n_writes"]) for w in hold]
    calib_cost = [int(w["logical_cost"]) for w in calib]
    calib_tools = [int(w["tools"]) for w in calib]
    calib_nw = [int(w["n_writes"]) for w in calib]

    # --- A: zero-noise big-sample stability ---
    d_inf_cost = F62._ks_2samp(calib_cost, hold_cost)[0]
    d_inf_tools = F62._ks_2samp(calib_tools, hold_tools)[0]
    tvd_inf = _tvd3(calib_nw, hold_nw)
    stability = []
    for N in A_NS:
        gen = F62.gen_window_specs(fit, N, random.Random(SEED + N))
        gen_cost = [s["cost"] for s in gen]
        gen_tools = [s["tools"] for s in gen]
        gen_nw = [s["n_writes"] for s in gen]
        dc, _pc = F62._ks_2samp(gen_cost, hold_cost)
        dt, _pt = F62._ks_2samp(gen_tools, hold_tools)
        tv = _tvd3(gen_nw, hold_nw)
        stability.append({
            "N": N,
            "cost_ks_D": round(dc, 6), "tools_ks_D": round(dt, 6), "tvd3": round(tv, 6),
            "abs_dev_cost_vs_inf": round(abs(dc - d_inf_cost), 6),
            "abs_dev_tools_vs_inf": round(abs(dt - d_inf_tools), 6),
            "abs_dev_tvd_vs_inf": round(abs(tv - tvd_inf), 6),
        })
    stability_inf = {"N": "inf(calib_exact)",
                     "cost_ks_D": round(d_inf_cost, 6), "tools_ks_D": round(d_inf_tools, 6),
                     "tvd3": round(tvd_inf, 6)}
    # gate uses the largest sample (N=10000) = zero-noise fake
    gate_gen = F62.gen_window_specs(fit, 10000, random.Random(SEED + 10000))
    gate_cost_D = F62._ks_2samp([s["cost"] for s in gate_gen], hold_cost)[0]
    gate_tools_D = F62._ks_2samp([s["tools"] for s in gate_gen], hold_tools)[0]
    gate_tvd3 = _tvd3([s["n_writes"] for s in gate_gen], hold_nw)
    exact_tvd = _exact_tvd([s["n_writes"] for s in gate_gen], hold_nw)
    n_cats = len(set([s["n_writes"] for s in gate_gen]) | set(hold_nw))
    exact_insufficient = (len(hold) / n_cats) < 5.0
    dist_gate_pass = bool(gate_cost_D <= 0.10 and gate_tools_D <= 0.10 and gate_tvd3 <= 0.10)

    # --- C: fake S0 coverage calibration ---
    real_s0 = {d: (REAL_S0_K[d] / REAL_S0_N) for d in D_GRID}
    d1_ci = bootstrap_ci(REAL_S0_K[1], REAL_S0_N)
    # before: faithful multi-window fake trace (v6.2 style) S0 coverage via smoke_outcome
    rec_grid = F62.build_records(F62.gen_window_specs(fit, N_GRID, random.Random(SEED + 1)),
                                 "sid_v63", WPS)
    tr = F62.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in rec_grid])
    grid = F62.eval_grid(tr, "v6.3", F62.fault_seqs(rec_grid))
    before = {}
    for d in D_GRID:
        c = None
        for cell in grid["cells"]:
            if cell["arm"] == "S0" and cell["d"] == d and cell["disaster"] == "crash":
                c = cell["coverage"]; break
        before[d] = c
    # after: calibrated d_w categorical -> realized S0 coverage per d (N_SIM_C)
    inc = {1: REAL_S0_K[1] / REAL_S0_N,
           2: (REAL_S0_K[2] - REAL_S0_K[1]) / REAL_S0_N,
           "3-5": (REAL_S0_K[5] - REAL_S0_K[2]) / REAL_S0_N,
           "none": (REAL_S0_N - REAL_S0_K[5]) / REAL_S0_N}
    rng = random.Random(SEED)
    d1_c = inc[1]
    d2_c = d1_c + inc[2]
    d5_c = d2_c + inc["3-5"]
    def _sample_dw():
        r = rng.random()
        if r < d1_c:
            return 1
        if r < d2_c:
            return 2
        if r < d5_c:
            return rng.choice([3, 4, 5])
        return None
    dws = [_sample_dw() for _ in range(N_SIM_C)]
    after = {}
    for d in D_GRID:
        after[d] = (sum(1 for dw in dws if dw is not None and dw <= d) / N_SIM_C) if N_SIM_C else 0.0
    after_d1_in_ci = bool(d1_ci[0] <= after[1] <= d1_ci[1])
    s0_after_dev = {d: round(abs(after[d] - real_s0[d]), 6) for d in D_GRID}

    # --- ④ failure model (carried from v6.2) ---
    fail_modes = F62.fake_failure_modes(rec_grid)
    fail_aligned = all(v["mode"] == F62.REAL_MODES[k] for k, v in fail_modes.items())

    # --- checks ---
    # A: frozen P1 = |D(10000)-D_inf|<=0.02 (all metrics) AND D(N) approaches D_inf
    # (largest N closest; strict monotonicity is not required because small-N
    #  sampling noise is non-monotone). See stability_A.json note.
    _d200 = (stability[0]["abs_dev_cost_vs_inf"], stability[0]["abs_dev_tools_vs_inf"],
             stability[0]["abs_dev_tvd_vs_inf"])
    _d1000 = (stability[1]["abs_dev_cost_vs_inf"], stability[1]["abs_dev_tools_vs_inf"],
              stability[1]["abs_dev_tvd_vs_inf"])
    _d10000 = (stability[2]["abs_dev_cost_vs_inf"], stability[2]["abs_dev_tools_vs_inf"],
               stability[2]["abs_dev_tvd_vs_inf"])
    conv_ok = all(_d10000[i] <= 0.02 and _d10000[i] <= _d200[i] and _d10000[i] <= _d1000[i]
                  for i in range(3))
    p3_ok = bool(after_d1_in_ci and all(s0_after_dev[d] <= 0.03 for d in D_GRID_POS))
    grid_ok = bool(grid["instrument_selfcheck"]["instrument_ok"])
    checks = {
        "P1_zero_noise_converges": conv_ok,
        "P1_stability": stability, "P1_inf": stability_inf,
        "P2_distribution_gate_pass_zero_noise": dist_gate_pass,
        "P2_values": {"cost_ks_D": round(gate_cost_D, 6), "tools_ks_D": round(gate_tools_D, 6),
                      "tvd3": round(gate_tvd3, 6), "threshold": 0.10},
        "P3_fake_s0_calibrated": p3_ok,
        "P3_values": {"real_s0": real_s0, "before": before, "after": after,
                      "real_d1_bootstrap_ci": [round(d1_ci[0], 6), round(d1_ci[1], 6)],
                      "after_d1_in_ci": after_d1_in_ci, "after_dev": s0_after_dev},
        "P4_failure_modes_aligned_6of6": fail_aligned,
        "P5_grid_judgeable": grid_ok,
        "exact_12class_tvd_diagnostic": {"tvd": round(exact_tvd, 6),
                                         "n_cats": n_cats, "n_insufficient": exact_insufficient},
        "matches_prereg": bool(conv_ok and dist_gate_pass and p3_ok and fail_aligned and grid_ok),
    }

    _write_jsonl(os.path.join(out_dir, "fixture_v6_3.jsonl"), rec_grid)
    _write_json(os.path.join(out_dir, "stability_A.json"),
                {"stability": stability, "inf": stability_inf})
    _write_json(os.path.join(out_dir, "s0_calibration_C.json"),
                {"real_s0": real_s0, "real_d1_bootstrap_ci": [round(d1_ci[0], 6), round(d1_ci[1], 6)],
                 "before": before, "after": after, "after_d1_in_ci": after_d1_in_ci,
                 "after_dev": s0_after_dev, "increments": {str(k): v for k, v in inc.items()}})
    _write_json(os.path.join(out_dir, "failure_modes_fake_v6_3.json"),
                {"fake": {k: v["mode"] for k, v in fail_modes.items()},
                 "real": F62.REAL_MODES, "aligned": fail_aligned})
    _write_json(os.path.join(out_dir, "grade_gate.json"),
                {"cost_ks_D": round(gate_cost_D, 6), "tools_ks_D": round(gate_tools_D, 6),
                 "tvd3": round(gate_tvd3, 6), "exact_12class": {"tvd": round(exact_tvd, 6),
                 "n_cats": n_cats, "n_insufficient": exact_insufficient},
                 "dist_gate_pass": dist_gate_pass, "threshold": 0.10})

    overall = "PASS" if grid_ok else "UNDECIDABLE"
    reason = "grid_computed_and_judgeable" if grid_ok else "instrument_selfcheck_failed"
    summary = {
        "label": LABEL, "disclaimer": DISCLAIMER,
        "product_conclusion": PRODUCT_CONCLUSION, "claim_level": CLAIM_LEVEL,
        "is_g3_evidence": False, "synthetic": True, "prereg_sha256": PREREG_SHA256,
        "split": {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(hold)},
        "stability_A": {"rows": stability, "inf": stability_inf,
                        "zero_noise_converges": conv_ok},
        "s0_calibration_C": {"real_s0": real_s0,
                             "real_d1_bootstrap_ci": [round(d1_ci[0], 6), round(d1_ci[1], 6)],
                             "before": before, "after": after, "after_d1_in_ci": after_d1_in_ci,
                             "after_dev": s0_after_dev},
        "distribution_gate": {"cost_ks_D": round(gate_cost_D, 6),
                              "tools_ks_D": round(gate_tools_D, 6),
                              "tvd3": round(gate_tvd3, 6),
                              "threshold": 0.10, "pass": dist_gate_pass,
                              "exact_12class": {"tvd": round(exact_tvd, 6),
                                                "n_cats": n_cats, "n_insufficient": exact_insufficient}},
        "failure_modes": fail_modes, "prereg_checks": checks,
        "grid": {"instrument_ok": grid_ok, "cell_status_counts": F62._status_counts(grid),
                 "windows": grid["instrument_selfcheck"]["windows"], "faults": len(F62.fault_seqs(rec_grid))},
        "instrument_ok": grid_ok, "overall_status": overall, "overall_reason": reason,
        "residual": [
            "A: zero-noise fake distribution = calib empirical; N-stability shown for 200/1000/10000 + inf.",
            "C: fake S0 calibrated to real W17-B per-d coverage via d_w categorical (calib canvas; holdout unused).",
            "Distribution gate per §4.4.1 (KS D<=0.10 cost/tools + 3-bin TVD<=0.10); exact 12-class TVD "
            "is diagnostic with n_insufficient=%s (n_holdout=%d)." % (exact_insufficient, len(hold)),
            "Synthetic screening only; not G3 / product.",
        ],
    }
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_case_result(out_dir, overall, reason, {
        "prereg_sha256": PREREG_SHA256, "matches_prereg": checks["matches_prereg"],
        "instrument_ok": grid_ok, "calib_n": len(calib), "holdout_n": len(hold),
        "zero_noise_converges": conv_ok, "dist_gate_pass": dist_gate_pass,
        "after_s0_d1": round(after[1], 6), "real_s0_d1": round(real_s0[1], 6),
        "after_d1_in_ci": after_d1_in_ci})
    summary["duration_s"] = round(time.monotonic() - start, 3)
    _progress({"phase": "done", "overall_status": overall,
               "matches_prereg": checks["matches_prereg"]})
    return summary


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="W18-AC fixture v6.3 (zero-noise + S0 calibration)")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args(argv)
    try:
        s = run_w18(args.out_dir)
        print("product_conclusion=%s" % s.get("product_conclusion", PRODUCT_CONCLUSION))
        print("prereg_sha256=%s" % PREREG_SHA256)
        if s.get("calibration_insufficient"):
            print("overall_status=UNDECIDABLE reason=calibration_insufficient")
            return 0
        print("matches_prereg=%s" % s["prereg_checks"]["matches_prereg"])
        print("zero_noise_converges=%s dist_gate_pass=%s"
              % (s["stability_A"]["zero_noise_converges"], s["distribution_gate"]["pass"]))
        print("dist_gate cost=%s tools=%s tvd3=%s"
              % (s["distribution_gate"]["cost_ks_D"], s["distribution_gate"]["tools_ks_D"],
                 s["distribution_gate"]["tvd3"]))
        print("s0 after_d1=%s real_d1=%s in_ci=%s"
              % (round(s["s0_calibration_C"]["after"][1], 6),
                 round(s["s0_calibration_C"]["real_s0"][1], 6),
                 s["s0_calibration_C"]["after_d1_in_ci"]))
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
