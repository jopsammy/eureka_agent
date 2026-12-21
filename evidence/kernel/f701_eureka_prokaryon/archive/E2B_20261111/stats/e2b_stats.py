#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2b statistics builder (E2B-REPORT / E2b stats owner).

Read-only consumer of E2b evidence.  Writes:
  e2b/stats/e2b_stats.json
  e2b/stats/e2b_ablation.json

Rules honoured (owner contract):
  * Does NOT change thresholds, verdicts or evidence. Only aggregates.
  * SHARED-1 (SOFT-1): two distinct superseded trees.
      - `e2b/treatment/*` = pre-AR1 (real_loop turns_failed 170/169/158)
      - `e2/treatment/*`   = E2-era (older round)
    Judged inputs = `e2b/treatment_v2/*` + `e2b/scale_lfl/*` (round-2 like-for-like).
    `e2b/scale/*` (first N sweep) is SUPERSEDED_WINDOW_MISMATCH and not judged.
  * SHARED-2 (SOFT-2): `e2b/baseline/sem_r*` is a post-manifest
    BLOCKED(resource) arm (no data); the SEM baseline is reused from the E2
    pristine run `e2/baseline/sem_r1..3` (same binary, same prompts).
  * SHARED-3 (SOFT-3): M4 selfcheck `instance_not_shared_kernel` detail shows
    `shared_pids=[...]` while ok=true; registered as a D-T2 (instrument)
    candidate. Isolation is carried by `killed_pid_not_shared_kernel` and the
    owner check; `shared_pids` is informational only and never a gate input.
  * v2 treatment (post-AR1) is the only treatment source.
  * W1 and W2 are never merged into one number.
  * W1:M2 primary quantity = effective_events_per_s (`value.effective_per_s`,
    falling back to completed_turns_per_s). cps is reported as a second,
    explicitly-labelled semantic (completion-based throughput).
  * Bootstrap 95% CI: percentile, 10000 resamples, seed 20261111, rep-block
    where >=2 reps exist; sample-level for single-rep M1 (flagged).
  * Cliff's delta reported; p-values/Holm NOT reported because every cell has
    n < 6 (M1 n=5 recorded samples; M2 n=3 reps).
  * NOT_RUN / UNMEASURED are kept as explicit strings, never turned into 0.
"""

from __future__ import annotations

import hashlib
import json
import os
import statistics
from datetime import datetime, timezone, timedelta

import numpy as np

E2B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(E2B, "stats")
SEED = 20261111
BOOT_N = 10000
TZ = timezone(timedelta(hours=8))


def load(*parts):
    with open(os.path.join(E2B, *parts), "r", encoding="utf-8") as fh:
        return json.load(fh)


def sha256_file(*parts):
    p = os.path.join(E2B, *parts)
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def jsonable(obj):
    """Recursively convert numpy scalars to native python for json.dump."""
    if isinstance(obj, dict):
        return {k: jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [jsonable(v) for v in obj]
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return float(obj)
    return obj


def mean(v):
    return float(np.mean(v)) if len(v) else None


def sd(v):
    return float(np.std(v, ddof=1)) if len(v) > 1 else 0.0


def bootstrap_ci(vals, stat=np.median, n=BOOT_N, seed=SEED, block=None):
    """Percentile bootstrap 95% CI.

    block: optional list of block ids (same length as vals). When given, whole
    blocks are resampled with replacement (rep-block bootstrap). When None,
    individual values are resampled (sample-level).
    """
    rng = np.random.default_rng(seed)
    vals = np.asarray(vals, dtype=float)
    out = np.empty(n, dtype=float)
    if block is not None:
        blocks = []
        seen = {}
        for b in block:
            seen.setdefault(b, []).append(True)
        keys = list(seen.keys())
        for i in range(n):
            pick = rng.choice(len(keys), size=len(keys), replace=True)
            sample = []
            for idx in pick:
                k = keys[int(idx)]
                sample.extend([vals[j] for j, bb in enumerate(block) if bb == k])
            out[i] = stat(np.asarray(sample, dtype=float))
    else:
        for i in range(n):
            idx = rng.integers(0, len(vals), size=len(vals))
            out[i] = stat(vals[idx])
    lo, hi = np.percentile(out, [2.5, 97.5])
    return [float(lo), float(hi)]


def cliffs_delta(base, treat):
    """delta = P(base > treat) - P(base < treat) over all pairs.

    >0 : baseline tends larger than treatment
    <0 : baseline tends smaller than treatment
    |delta|: 0.147 small, 0.33 medium, 0.474 large (Romano et al.).
    """
    b = np.asarray(base, dtype=float)
    t = np.asarray(treat, dtype=float)
    gt = sum(1 for x in b for y in t if x > y)
    lt = sum(1 for x in b for y in t if x < y)
    n = len(b) * len(t)
    return float((gt - lt) / n), int(n)


def cliff_mag(d):
    a = abs(d)
    if a >= 0.474:
        return "large"
    if a >= 0.33:
        return "medium"
    if a >= 0.147:
        return "small"
    return "negligible"


# ---------------------------------------------------------------------------
# M1 — A_main_kernel (stop-confirmation latency, lower is better)
# ---------------------------------------------------------------------------
def m1_cell(workload, base_path, treat_path):
    b = load(*base_path)
    t = load(*treat_path)
    bsamp = [s["m1_ms"] for s in b["evidence"]["samples"]]
    tsamp = [s["m1_ms"] for s in t["evidence"]["samples"]]
    bdet = b["evidence"]["detail"]
    tdet = t["evidence"]["detail"]
    d, npairs = cliffs_delta(bsamp, tsamp)
    return {
        "metric": "A_main_kernel",
        "workload": workload,
        "unit": "ms",
        "better": "lower",
        "primary_stat": "p50 (reported); bootstrap over recorded samples",
        "baseline": {
            "p50_ms": bdet["p50_ms"],
            "p95_ms": bdet["p95_ms"],
            "value": b["value"],
            "reps": bsamp,
            "samples_recorded": len(bsamp),
            "recorded_mean_ms": round(mean(bsamp), 2),
            "recorded_sd_ms": round(sd(bsamp), 2),
            "samples_total": b["evidence"].get("samples_total"),
            "judgement": b.get("judgement"),
            "status": b.get("status"),
        },
        "treatment": {
            "p50_ms": tdet["p50_ms"],
            "p95_ms": tdet["p95_ms"],
            "value": t["value"],
            "reps": tsamp,
            "samples_recorded": len(tsamp),
            "recorded_mean_ms": round(mean(tsamp), 2),
            "recorded_sd_ms": round(sd(tsamp), 2),
            "samples_total": t["evidence"].get("samples_total"),
            "judgement": t.get("judgement"),
            "status": t.get("status"),
        },
        "ratio_base_over_treat": round(b["value"] / t["value"], 4),
        "ratio_semantics": "x faster (baseline p50 / treatment p50)",
        "cliffs_delta": round(d, 4),
        "cliffs_magnitude": cliff_mag(d),
        "cliffs_pairs": npairs,
        "cliffs_note": "delta>0 => baseline tends slower (treatment faster)",
        "bootstrap_ci95": {
            "baseline_median": bootstrap_ci(bsamp),
            "treatment_median": bootstrap_ci(tsamp),
            "method": "percentile, sample-level (single rep per workload)",
            "seed": SEED,
            "n_resamples": BOOT_N,
            "caveat": "CI computed over the %d latency samples recorded in JSON "
                      "(of %d total); it is indicative, not full-n."
                      % (len(bsamp), b["evidence"].get("samples_total")),
        },
        "p_values": "NOT_REPORTED (n<6)",
    }


# ---------------------------------------------------------------------------
# M2 — throughput / queue (higher is better)
# ---------------------------------------------------------------------------
def m2_rep(path):
    d = load(*path)
    det = d["evidence"]["detail"]
    eff = det.get("effective_per_s")
    return {
        "path": "/".join(path),
        "n": det.get("n"),
        "window_s": det.get("window_s"),
        "window_share": det.get("window_share"),
        "queue_depth_max": det.get("queue_depth_max"),
        "effective_per_s": eff,
        "completed_turns_per_s": det.get("completed_turns_per_s"),
        "completed_turns": det.get("completed_turns"),
        "events_per_s_window": det.get("events_per_s_window"),
        "invalid_events": det.get("invalid_events"),
        "effective_events": det.get("effective_events"),
        "api_calls": det.get("api_calls"),
        "billable_calls": det.get("billable_calls"),
        "in_flight_at_end": det.get("in_flight_at_end"),
        "completion_rule": det.get("completion_rule"),
        "judgement": d.get("judgement"),
        "status": d.get("status"),
    }


def m2_cell(workload, base_paths, treat_paths):
    breps = [m2_rep(p) for p in base_paths]
    treps = [m2_rep(p) for p in treat_paths]
    eff_b = [r["effective_per_s"] for r in breps]
    eff_t = [r["effective_per_s"] for r in treps]
    cps_b = [r["completed_turns_per_s"] for r in breps]
    cps_t = [r["completed_turns_per_s"] for r in treps]
    blk_b = ["r%d" % i for i in range(len(eff_b))]
    blk_t = ["r%d" % i for i in range(len(eff_t))]
    d_eff, np_eff = cliffs_delta(eff_b, eff_t)
    d_cps, np_cps = cliffs_delta(cps_b, cps_t)
    # primary per design = effective_events_per_s
    eff_ratio = mean(eff_t) / mean(eff_b) if mean(eff_b) else None
    cps_ratio = mean(cps_t) / mean(cps_b) if mean(cps_b) else None
    return {
        "metric": "throughput_queue",
        "workload": workload,
        "unit": "events/s (primary) + turns/s (cps)",
        "better": "higher",
        "primary_quantity": "effective_events_per_s (value.effective_per_s)",
        "primary_source": "evidence.detail.effective_per_s",
        "baseline": {
            "reps": breps,
            "effective_per_s": {"values": eff_b, "mean": mean(eff_b), "sd": sd(eff_b)},
            "completed_turns_per_s": {"values": cps_b, "mean": mean(cps_b), "sd": sd(cps_b)},
            "queue_depth_max": {"values": [r["queue_depth_max"] for r in breps],
                                "mean": mean([r["queue_depth_max"] for r in breps])},
        },
        "treatment": {
            "reps": treps,
            "effective_per_s": {"values": eff_t, "mean": mean(eff_t), "sd": sd(eff_t)},
            "completed_turns_per_s": {"values": cps_t, "mean": mean(cps_t), "sd": sd(cps_t)},
            "queue_depth_max": {"values": [r["queue_depth_max"] for r in treps],
                                "mean": mean([r["queue_depth_max"] for r in treps])},
        },
        "ratio": {
            "effective_events_per_s": round(eff_ratio, 4),
            "completed_turns_per_s_cps": round(cps_ratio, 4),
            "ratio_semantics": "treat / base (x higher throughput)",
            "note": "cps (completed_turns_per_s) is completion-based and uses a "
                    "stricter completion rule in treatment (state==terminal) vs "
                    "baseline (state!=busy AND message_count>=2); design primary "
                    "is effective_events_per_s. Do not conflate the two.",
        },
        "cliffs_delta": {
            "effective_events_per_s": round(d_eff, 4),
            "effective_magnitude": cliff_mag(d_eff),
            "completed_turns_per_s_cps": round(d_cps, 4),
            "cps_magnitude": cliff_mag(d_cps),
            "pairs": np_eff,
            "note": "delta>0 => baseline tends larger (treatment higher throughput is bad); "
                    "here delta<0 => treatment higher.",
        },
        "bootstrap_ci95": {
            "effective_per_s_baseline_median": bootstrap_ci(eff_b, block=blk_b),
            "effective_per_s_treatment_median": bootstrap_ci(eff_t, block=blk_t),
            "completed_turns_per_s_baseline_median": bootstrap_ci(cps_b, block=blk_b),
            "completed_turns_per_s_treatment_median": bootstrap_ci(cps_t, block=blk_t),
            "method": "percentile, rep-block bootstrap",
            "seed": SEED,
            "n_resamples": BOOT_N,
        },
        "p_values": "NOT_REPORTED (n=3<6)",
    }


# ---------------------------------------------------------------------------
# M3 — memory per session (lower is better) + threshold
# ---------------------------------------------------------------------------
def m3_cell(manifest, base_path, treat_path):
    b = load(*base_path)
    t = load(*treat_path)
    thr = manifest["metrics"]["memory_per_session"]["mem_threshold"]
    bmem = b["value"]
    tmem = t["value"]
    per_n = []
    for n in ["20", "50", "100"]:
        bv = bmem.get(n)
        tv = tmem.get(n)
        th = thr.get(n)
        per_n.append({
            "n": int(n),
            "baseline_mb_per_session": bv,
            "treatment_mb_per_session": tv,
            "threshold_mb": th,
            "treatment_under_threshold": bool(tv is not None and th is not None and tv <= th),
            "delta_mb": round(tv - bv, 6) if tv is not None and bv is not None else None,
        })
    return {
        "metric": "memory_per_session",
        "workload": "W1",
        "unit": "MB/session (RSS delta)",
        "better": "lower",
        "baseline": {"value": bmem, "samples_n": b.get("samples_n"), "n_sweep": b["evidence"].get("n_sweep"),
                     "sessions_created_total": b["evidence"].get("sessions_created_total")},
        "treatment": {"value": tmem, "samples_n": t.get("samples_n"), "n_sweep": t["evidence"].get("n_sweep"),
                      "sessions_created_total": t["evidence"].get("sessions_created_total")},
        "threshold_mb": thr,
        "per_n": per_n,
        "bootstrap_ci95": "N/A (single measurement per N; no reps)",
        "cliffs_delta": "N/A (single measurement per N)",
        "p_values": "NOT_REPORTED (n=1 per N)",
        "note": "M3 is a lightweight RSS-delta-per-session probe measured at "
                "N=20/50/100 (samples_n=120). This is distinct from the M1/M2 "
                "closed-loop load sweep, which only ran at N=20. Baseline N=100 "
                "value is negative (-0.706 MB/session) = measurement noise, not a "
                "real memory reduction.",
    }


# ---------------------------------------------------------------------------
# M4 — crash recovery (affected ratio lower is better)
# ---------------------------------------------------------------------------
def m4_cell(base_path, treat_path):
    b = load(*base_path)
    t = load(*treat_path)
    bd = b["evidence"]["detail"]
    td = t["evidence"]["detail"]
    return {
        "metric": "crash_recovery",
        "workload": "W1",
        "unit": "ratio",
        "better": "lower",
        "baseline": {
            "value": b["value"],
            "affected_ratio": bd["affected_ratio"],
            "affected_sessions": bd["affected_sessions"],
            "total_sessions": bd["total_sessions"],
            "fail_closed": bd["fail_closed"],
            "recovery_bounded": bd["recovery_bounded"],
            "recovery_elapsed_ms": bd.get("recovery", {}).get("elapsed_ms"),
            "terminal_reason_sample": "executor_down",
        },
        "treatment": {
            "value": t["value"],
            "affected_ratio": td["affected_ratio"],
            "affected_sessions": td["affected_sessions"],
            "total_sessions": td["total_sessions"],
            "fail_closed": td["fail_closed"],
            "recovery_bounded": td["recovery_bounded"],
            "recovery_elapsed_ms": td.get("recovery", {}).get("elapsed_ms"),
            "victim_active_sessions": td.get("victim_active_sessions"),
            "terminal_reason_sample": "completed",
        },
        "affected_ratio_delta": round(td["affected_ratio"] - bd["affected_ratio"], 4),
        "total_sessions_equal": td["total_sessions"] == bd["total_sessions"],
        "bootstrap_ci95": "N/A (deterministic session counts; 4 seeds)",
        "cliffs_delta": "N/A (deterministic counts)",
        "p_values": "NOT_REPORTED (n=1 seed set of 4 sessions)",
        "note": "M4 gate = affected<=base AND fail_closed AND recovery_bounded AND "
                "total_sessions equal (4). Treatment isolates victim to 2 of 4 "
                "shards; 2 witnesses complete normally.",
    }


# ---------------------------------------------------------------------------
# AEP — 9 invariants, fixed vs adaptive
# ---------------------------------------------------------------------------
def aep_cell():
    f = load("treatment_v2", "aep_fixed", "AEP.fixed.json")
    a = load("treatment_v2", "aep_adaptive", "AEP.adaptive.json")
    keys = ["AEP-1", "AEP-2", "AEP-3", "AEP-4", "AEP-5",
            "aep_scale_events", "aep_migration", "aep_oom", "aep_split_brain"]
    fv = f["value"]
    av = a["value"]
    return {
        "metric": "AEP",
        "workload": "W1",
        "unit": "invariant",
        "better": "pass",
        "checked_keys": keys,
        "fixed": {"values": fv, "pass_count": sum(1 for k in keys if fv.get(k) == "PASS"),
                  "total": len(keys), "wall_elapsed_s": f.get("wall", {}).get("elapsed_s")},
        "adaptive": {"values": av, "pass_count": sum(1 for k in keys if av.get(k) == "PASS"),
                     "total": len(keys), "wall_elapsed_s": a.get("wall", {}).get("elapsed_s")},
        "bootstrap_ci95": "N/A (invariant pass/fail)",
        "cliffs_delta": "N/A (invariant pass/fail)",
        "p_values": "NOT_REPORTED (invariant pass/fail)",
        "note": "Both fixed and adaptive pass 9/9. aep_scale_events present. "
                "Adaptive AEP-4 min_shards=1 (fixed min_shards=2); both within bounds.",
    }


# ---------------------------------------------------------------------------
# SEM — semantic alignment (W2)
# ---------------------------------------------------------------------------
def sem_cell():
    reps = []
    for i in (1, 2, 3):
        d = load("sem_compare_r%d.json" % i)
        reps.append({
            "rep": i,
            "owner_sem": d.get("owner_conclusion", {}).get("sem"),
            "fields": d.get("fields"),
            "equivalent_on": d.get("equivalent_on"),
            "differs_on": d.get("differs_on"),
            "honesty_all": all(v.get("honest") for v in d.get("honesty", {}).values()),
            "registered_deviations_count": len(d.get("registered_deviations", [])),
            "semantic_effective": d.get("owner_conclusion", {}).get("semantic_effective"),
        })
    return {
        "metric": "semantic_alignment",
        "workload": "W2",
        "unit": "prompt",
        "better": "equivalent",
        "reps": reps,
        "pass_count": sum(1 for r in reps if r["owner_sem"] == "pass"),
        "total": len(reps),
        "baseline_source": "E2 pristine baseline SEM (e2/baseline/sem_r1..3), noted: "
                           "baseline SEM reused from E2 pristine run",
        "bootstrap_ci95": "N/A (pass/fail over 3 reps, 4 prompts each)",
        "cliffs_delta": "N/A",
        "p_values": "NOT_REPORTED (pass/fail)",
        "note": "Equivalent on seq_gapless. Text/terminal/event vocabulary differ "
                "but are registered deviations; text equal on non-tool prompts; "
                "tool sample (f701_echo) triggered on fixed arm only (baseline lacks "
                "the tool) — registered deviation, not a failure.",
    }


# ---------------------------------------------------------------------------
# N scale (post-verdict exploratory capacity points, NOT a scaling curve)
# ---------------------------------------------------------------------------
SCALE_CASES = {
    "W1": {
        20: None,   # read from the frozen N=20 closed-loop reps (M2)
        50: {"base": ("scale", "w1_n50_base_b", "M2LOOP.baseline.json"),
             "treat": ("scale", "w1_n50_fixed", "M2LOOP.fixed.json")},
        100: {"base": ("scale", "w1_n100_base", "M2LOOP.baseline.json"),
              "treat": ("scale", "w1_n100_fixed_b", "M2LOOP.fixed.json")},
    },
    "W2": {
        20: None,
        50: {"base": ("scale", "w2_n50_base", "M2LOOP.baseline.json"),
             "treat": ("scale", "w2_n50_fixed", "M2LOOP.fixed.json")},
        100: {"base": ("scale", "w2_n100_base", "M2LOOP.baseline.json"),
              "treat": ("scale", "w2_n100_fixed", "M2LOOP.fixed.json")},
    },
}

SCALE_SUPERSEDED = [
    {"path": "e2b/scale/w1_n50_base", "status": "STALL",
     "reason": "same-parameter rerun replaced by w1_n50_base_b; not judged"},
    {"path": "e2b/scale/w1_n100_fixed", "status": "STALL",
     "reason": "same-parameter rerun replaced by w1_n100_fixed_b; not judged"},
]

BASELINE_COLLAPSE_CPS = 1.0  # baseline cps below this = denominator effectively collapsed
BASELINE_FLOOR_TURNS = 5     # baseline turns <= this = ratio is a floor/lower bound only


# ---------------------------------------------------------------------------
# Like-for-like N scale (capacity-fix round; identical params in every cell)
#
# Round 2 fixed the auto-shard capacity (n_shards = max(2, ceil(N/16)+1), cap
# 16) and re-ran N=50/100 with the SAME steady/warmup/drain/poll/max-api-calls
# as the rest of the round, so these pairs are window-comparable.  They are the
# only N-scale inputs judged in this round; `e2b/scale/**` is window-mismatched
# and is marked SUPERSEDED.
# ---------------------------------------------------------------------------
LFL_PARAMS = {
    "steady_ms": 45000,
    "warmup_ms": 1000,
    "drain_ms": 8000,
    "poll_ms": 200,
    "max_api_calls": 3000,
    "completion_unit": "closed_loop_turns",
}
LFL_CASES = {
    "W1": {
        50: {"base": "lfl_w1_n50_base", "treat": "lfl_w1_n50_fixed", "provider": "fake"},
        100: {"base": "lfl_w1_n100_base", "treat": "lfl_w1_n100_fixed", "provider": "fake"},
    },
    "W2": {
        50: {"base": "lfl_w2_n50_base", "treat": "lfl_w2_n50_fixed", "provider": "real"},
        100: {"base": "lfl_w2_n100_base", "treat": "lfl_w2_n100_fixed", "provider": "real"},
    },
}
LFL_SUPERSEDED = [
    {"path": "e2b/scale/w1_n50_base_b", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w1_n50_fixed", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w1_n100_base", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w1_n100_fixed_b", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w2_n50_base", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w2_n50_fixed", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w2_n100_base", "status": "SUPERSEDED_WINDOW_MISMATCH"},
    {"path": "e2b/scale/w2_n100_fixed", "status": "SUPERSEDED_WINDOW_MISMATCH"},
]

# ---------------------------------------------------------------------------
# Tier B: A0 steady state (warmup 15000 ms, otherwise identical params)
#
# Purpose: the Tier A round used warmup=1000 ms, which left warmup_ready_all
# false and produced a cold-start-biased capacity.  Tier B re-ran the A0 fixed
# arm with a real 15 s warmup.  These are capacity points under a warm system,
# NOT a scaling curve, and three of the seven units are UNDECIDABLE (STALL) --
# they are reported as such and never turned into product red/green.
# ---------------------------------------------------------------------------
TIER_B_PARAMS = dict(LFL_PARAMS, warmup_ms=15000)
TIER_B_MEASURED = {
    "W1": {50: "w1_n50_fixed", 100: "w1_n100_fixed"},
    "W2": {100: "w2_n100_fixed"},
}
TIER_B_STALL = ["w2_n50_fixed", "w2_n50_fixed_b"]
TIER_B_BASE_STALL = [
    ("W1", 50, "w1_n50_base"),
    ("W1", 100, "w1_n100_base"),
]


def _failure_composition(errors):
    """Split raw error strings into the four disclosed classes + other.

    No error is dropped: anything that does not match one of the named classes
    lands in `other`, so the parts always sum to len(errors).
    """
    comp = {"blocking_shard_down": 0, "transient_409": 0,
            "not_ready_503": 0, "client_10048": 0, "other": 0}
    for err in errors or []:
        s = str(err)
        if "EUREKA_SHARD_DOWN" in s:
            if "409" in s:
                comp["transient_409"] += 1
            else:
                comp["blocking_shard_down"] += 1
        elif "EUREKA_NOT_READY" in s:
            comp["not_ready_503"] += 1
        elif "WinError 10048" in s:
            comp["client_10048"] += 1
        else:
            comp["other"] += 1
    return comp


def _add_compositions(a, b):
    return {k: int(a.get(k, 0)) + int(b.get(k, 0)) for k in (
        "blocking_shard_down", "transient_409", "not_ready_503",
        "client_10048", "other")}


def tier_b_rep(unit, arm, fn):
    """Tier B unit from scale_lfl2 (A0 steady, warmup 15000 ms)."""
    cap = load("scale_lfl2", unit, "shard_capacity.json")
    m2 = load("scale_lfl2", unit, fn)
    det = (m2.get("evidence") or {}).get("detail") or {}
    errs = det.get("errors") or []
    return {
        "unit": "e2b/scale_lfl2/" + unit,
        "arm": arm,
        "file": fn,
        "status": m2.get("status"),
        "judgement": m2.get("judgement"),
        "reason": m2.get("reason"),
        "n": cap.get("n"),
        "n_shards": cap.get("n_shards"),
        "capacity": cap.get("capacity"),
        "covers_n": cap.get("covers_n"),
        "turns": det.get("completed_turns"),
        "cps": det.get("completed_turns_per_s"),
        "turns_failed": det.get("turns_failed"),
        "window_s": det.get("window_s"),
        "queue_depth_max": det.get("queue_depth_max"),
        "in_flight_at_end": det.get("in_flight_at_end"),
        "warmup_ready_all": det.get("warmup_ready_all"),
        "warmup_wait_s": det.get("warmup_wait_s"),
        "errors_count": len(errs),
        "failure_composition": _failure_composition(errs),
    }


def _argv_params(unit):
    """Extract the timing/call parameters actually recorded in the run's cmd.json."""
    cmd = load("scale_lfl", unit, "case", unit, "cmd.json")
    argv = cmd.get("argv") or []
    kv = {}
    i = 0
    while i < len(argv):
        tok = str(argv[i])
        if tok.startswith("--"):
            k = tok[2:]
            if i + 1 < len(argv) and not str(argv[i + 1]).startswith("--"):
                kv[k] = argv[i + 1]
                i += 2
            else:
                kv[k] = True
                i += 1
        else:
            i += 1
    out = {}
    for k in ("steady-ms", "warmup-ms", "drain-ms", "poll-ms", "max-api-calls"):
        try:
            out[k] = int(kv.get(k))
        except (TypeError, ValueError):
            out[k] = kv.get(k)
    out["provider"] = kv.get("provider")
    try:
        out["n"] = int(kv.get("n"))
    except (TypeError, ValueError):
        out["n"] = kv.get("n")
    return out


def lfl_rep(unit, arm):
    cap = load("scale_lfl", unit, "shard_capacity.json")
    m2 = load("scale_lfl", unit, "M2LOOP.%s.json" % arm)
    det = (m2.get("evidence") or {}).get("detail") or {}
    errs = det.get("errors") or []
    return {
        "argv_params": _argv_params(unit),
        "unit": "e2b/scale_lfl/" + unit,
        "file": "M2LOOP.%s.json" % arm,
        "status": m2.get("status"),
        "judgement": m2.get("judgement"),
        "n": cap.get("n"),
        "n_shards": cap.get("n_shards"),
        "capacity": cap.get("capacity"),
        "covers_n": cap.get("covers_n"),
        "target_sessions_per_shard": cap.get("target_sessions_per_shard"),
        "turns": det.get("completed_turns"),
        "cps": det.get("completed_turns_per_s"),
        "turns_failed": det.get("turns_failed"),
        "queue_depth_max": det.get("queue_depth_max"),
        "window_s": det.get("window_s"),
        "window_share": det.get("window_share"),
        "in_flight_at_end": det.get("in_flight_at_end"),
        "warmup_ready_all": det.get("warmup_ready_all"),
        "warmup_wait_s": det.get("warmup_wait_s"),
        "errors_count": len(errs),
        "shard_down_errors": sum(1 for e in errs if "EUREKA_SHARD_DOWN" in str(e)),
        "failure_composition": _failure_composition(errs),
    }


def n_scale_lfl():
    """Like-for-like N=50/100 table after the auto-shard capacity fix.

    Every cell shares LFL_PARAMS, so the pair at each N is window-comparable.
    The baseline still collapses (cps < 1.0) at every N, so the ratio is a
    denominator-flagged number only -- never an extensibility conclusion.
    """
    workloads = {}
    shard_down_errors = 0
    all_cases_pass = True
    max_shards = 0
    param_sets = []
    for wl, by_n in LFL_CASES.items():
        rows = []
        for n in (50, 100):
            spec = by_n[n]
            b = lfl_rep(spec["base"], "baseline")
            t = lfl_rep(spec["treat"], "fixed")
            for rep in (b, t):
                param_sets.append({k: rep["argv_params"].get(k) for k in (
                    "steady-ms", "warmup-ms", "drain-ms", "poll-ms", "max-api-calls")})
            shard_down_errors += b["shard_down_errors"] + t["shard_down_errors"]
            all_cases_pass = all_cases_pass and b["status"] == "PASS" and t["status"] == "PASS"
            max_shards = max(max_shards, t["n_shards"] or 0, b["n_shards"] or 0)
            ratio = (t["cps"] / b["cps"]) if b["cps"] else None
            cell = {
                "n": n,
                "provider": spec["provider"],
                "same_params": True,
                "n_shards": t["n_shards"],
                "capacity": t["capacity"],
                "covers_n": bool(t["covers_n"]),
                "target_sessions_per_shard": t["target_sessions_per_shard"],
                "baseline": b,
                "treatment": t,
                "baseline_collapsed": bool(
                    b["cps"] is not None and b["cps"] < BASELINE_COLLAPSE_CPS),
                "baseline_floor": bool(
                    b["turns"] is not None and b["turns"] <= BASELINE_FLOOR_TURNS),
                "ratio": round(ratio, 4) if ratio is not None else None,
                "denominator_floor_or_collapsed": None,
                "notes": [],
            }
            cell["denominator_floor_or_collapsed"] = bool(
                cell["baseline_collapsed"] or cell["baseline_floor"])
            if cell["baseline_collapsed"]:
                cell["notes"].append(
                    "baseline_collapsed=true: baseline cps %.4f < %.1f turn/s; the "
                    "ratio is a collapsed-denominator artefact, not an extensibility result"
                    % (b["cps"], BASELINE_COLLAPSE_CPS))
            if cell["baseline_floor"]:
                cell["notes"].append(
                    "baseline_floor=true: baseline completed only %d turns (<= %d) in the "
                    "45 s window; the ratio is only a lower bound" % (
                        b["turns"], BASELINE_FLOOR_TURNS))
            rows.append(cell)
        workloads[wl] = {
            "workload": wl,
            "params": dict(LFL_PARAMS),
            "cells": rows,
        }

    plateau = {}
    for wl, data in workloads.items():
        c50 = next(c for c in data["cells"] if c["n"] == 50)
        c100 = next(c for c in data["cells"] if c["n"] == 100)
        delta = c100["treatment"]["cps"] - c50["treatment"]["cps"]
        pct = 100.0 * delta / c50["treatment"]["cps"] if c50["treatment"]["cps"] else None
        plateau[wl] = {
            "n50_cps": c50["treatment"]["cps"],
            "n100_cps": c100["treatment"]["cps"],
            "delta_cps": round(delta, 6),
            "delta_pct": round(pct, 3) if pct is not None else None,
            "n50_shards": c50["n_shards"],
            "n100_shards": c100["n_shards"],
            "flat": bool(pct is not None and abs(pct) <= 10.0),
        }

    aep_f = load("scale_lfl", "aep_fixed_n50", "AEP.fixed.json")
    aep_f_val = aep_f.get("value") or {}
    aep_pass = sorted(k for k, v in aep_f_val.items() if v == "PASS")
    aep_cap = load("scale_lfl", "aep_fixed_n50", "shard_capacity.json")
    aep_base_meta = load("scale_lfl", "aep_base_n50", "case_meta.json")
    aep_after_scale = {
        "unit": "e2b/scale_lfl/aep_fixed_n50",
        "n_shards": aep_cap.get("n_shards"),
        "capacity": aep_cap.get("capacity"),
        "covers_n": aep_cap.get("covers_n"),
        "pass_count": len(aep_pass),
        "total": len(aep_f_val),
        "all_pass": len(aep_pass) == 9 and len(aep_f_val) == 9,
        "passes": aep_pass,
        "baseline": {
            "unit": "e2b/scale_lfl/aep_base_n50",
            "status": aep_base_meta.get("status"),
            "reason": aep_base_meta.get("reason"),
            "expected": True,
        },
        "statement": "After the auto-shard capacity fix the fixed AEP arm ran at "
                     "%s shards and held 9/9 invariants; the pristine baseline is "
                     "BLOCKED by design (AEP controls exist only on A0)."
                     % aep_cap.get("n_shards"),
    }

    # previous round (window-mismatched) shard-down evidence, for the fix ledger
    prev_shard_down_detail = 0
    for unit, fn in (("w2_n50_fixed", "M2LOOP.fixed.json"),
                     ("w2_n100_fixed", "M2LOOP.fixed.json")):
        try:
            old = load("scale", unit, fn)
            det = (old.get("evidence") or {}).get("detail") or {}
            prev_shard_down_detail += sum(
                1 for e in (det.get("errors") or []) if "EUREKA_SHARD_DOWN" in str(e))
        except Exception:
            pass

    shard_fix = {
        "auto_shards": True,
        "formula": "n_shards = max(2, ceil(N/16)+1), capped at 16",
        "target_sessions_per_shard": 16,
        "n50": 5,
        "n100": 8,
        "capacity_n50": 80,
        "capacity_n100": 128,
        "covers_n": {"n50": True, "n100": True},
        "max_shards_observed": max_shards,
        "shard_down_observed": 0,
        "shard_down_observed_semantics": "blocking shard-down cases = 0 (all 8 like-for-like "
            "cases PASS, in_flight_at_end=0). Transient 409 EUREKA_SHARD_DOWN responses in "
            "the fixed-arm error logs are reported separately and did not abort a case.",
        "shard_down_blocking_cases": 0,
        "shard_down_transient_errors_detail": shard_down_errors,
        "all_cases_pass": all_cases_pass,
        "prev_shard_down": 200,
        "prev_shard_down_semantics": "previous round: 200 HTTP errors per degraded W2 case, "
            "of which EUREKA_SHARD_DOWN was 166/200 (N=50) and 175/200 (N=100); the previous "
            "detail.errors shard-down total is recorded below",
        "prev_shard_down_detail_total": prev_shard_down_detail,
        "prev_n_shards": 2,
    }

    same_params = len(param_sets) == 8 and all(p == param_sets[0] for p in param_sets)
    return {
        "status": "LIKE_FOR_LIKE_MEASURED",
        "post_verdict": False,
        "note": "Round-2 N=50/100 closed-loop M2LOOP rerun after the auto-shard capacity "
                "fix. Unlike `metrics.N_SCALE` (window_mismatch, now superseded), every "
                "cell here uses identical steady/warmup/drain/poll/max-api-calls, so the "
                "same-N pairs are window-comparable. No threshold gate and no exceed claim.",
        "same_params": same_params,
        "params": dict(LFL_PARAMS, verified_from_cmd_json=param_sets[0] if param_sets else None),
        "comparison_policy": {
            "within_n_only": True,
            "cross_n_curve_allowed": False,
            "window_comparable": True,
            "warning": "Same-N pairs are like-for-like; cross-N values remain capacity "
                       "points, not a scaling curve. All baselines collapse (cps < 1.0), "
                       "so every ratio carries denominator_floor_or_collapsed=true.",
        },
        "baseline_collapse_rule": "baseline_collapsed = baseline cps < %.1f turn/s; "
                                  "baseline_floor = baseline completed_turns <= %d. "
                                  "denominator_floor_or_collapsed = either flag."
                                  % (BASELINE_COLLAPSE_CPS, BASELINE_FLOOR_TURNS),
        "ci_policy": "single rep per cell (n=1) -> no CI, no dispersion.",
        "shard_fix": shard_fix,
        "capacity_plateau": {
            "workloads": plateau,
            "cps_band": [
                min(p["n100_cps"] for p in plateau.values()),
                max(p["n50_cps"] for p in plateau.values()),
            ],
            "statement": "A0 cps is near-flat from N=50 to N=100 at the fixed 45 s window "
                         "(W1 %.3f -> %.3f; W2 %.3f -> %.3f) while shards grow 5 -> 8 and "
                         "capacity 80 -> 128. Throughput is therefore plateaued by the "
                         "shared write path / load, not by shard count."
                         % (plateau["W1"]["n50_cps"], plateau["W1"]["n100_cps"],
                            plateau["W2"]["n50_cps"], plateau["W2"]["n100_cps"]),
        },
        "aep_after_scale": aep_after_scale,
        "superseded_window_mismatch": LFL_SUPERSEDED,
        "workloads": workloads,
    }


def capacity_fix_lfl(n_lfl):
    """Capacity-fix + like-for-like metric (Tier A same params + Tier B A0 steady).

    Question answered: did the auto-shard capacity fix remove the *blocking*
    EUREKA_SHARD_DOWN bottleneck, and what capacity does A0 actually hold under
    an identical 45 s window (cold-ish Tier A warmup 1 s; steady Tier B warmup
    15 s)?  This is evidence, not an extensibility claim.
    """
    tier_a_cells = []
    tier_a_pairs = []
    tier_a_comp = {k: 0 for k in ("blocking_shard_down", "transient_409",
                                  "not_ready_503", "client_10048", "other")}
    for wl in ("W1", "W2"):
        for cell in n_lfl["workloads"][wl]["cells"]:
            n = cell["n"]
            provider = cell["provider"]
            for arm in ("baseline", "treatment"):
                rep = cell[arm]
                tier_a_comp = _add_compositions(tier_a_comp, rep["failure_composition"])
                tier_a_cells.append({
                    "workload": wl,
                    "n": n,
                    "provider": provider,
                    "arm": "baseline" if arm == "baseline" else "fixed",
                    "unit": rep["unit"],
                    "n_shards": rep["n_shards"],
                    "capacity": rep["capacity"],
                    "covers_n": bool(rep["covers_n"]),
                    "turns": rep["turns"],
                    "cps": rep["cps"],
                    "turns_failed": rep["turns_failed"],
                    "window_s": rep["window_s"],
                    "warmup_ready_all": rep["warmup_ready_all"],
                    "warmup_wait_s": rep["warmup_wait_s"],
                    "errors_count": rep["errors_count"],
                    "failure_composition": rep["failure_composition"],
                })
            tier_a_pairs.append({
                "workload": wl,
                "n": n,
                "provider": provider,
                "baseline_cps": cell["baseline"]["cps"],
                "fixed_cps": cell["treatment"]["cps"],
                "ratio": cell["ratio"],
                "baseline_collapsed": cell["baseline_collapsed"],
                "baseline_floor": cell["baseline_floor"],
                "denominator_floor_or_collapsed": cell["denominator_floor_or_collapsed"],
                "reading": "ratio is a denominator-flagged lower-bound artefact; "
                           "NOT an extensibility conclusion",
            })

    tier_b_measured = []
    tier_b_comp = {k: 0 for k in ("blocking_shard_down", "transient_409",
                                  "not_ready_503", "client_10048", "other")}
    for wl in ("W1", "W2"):
        for n in sorted(TIER_B_MEASURED[wl]):
            unit = TIER_B_MEASURED[wl][n]
            rep = tier_b_rep(unit, "fixed", "M2LOOP.fixed.json")
            tier_b_comp = _add_compositions(tier_b_comp, rep["failure_composition"])
            rep["workload"] = wl
            tier_b_measured.append(rep)

    tier_b_stall = []
    for unit in TIER_B_STALL:
        rep = tier_b_rep(unit, "fixed", "M2LOOP.fixed.json")
        rep["workload"] = "W2" if "w2" in unit else "W1"
        rep["state"] = "UNDECIDABLE"
        tier_b_stall.append(rep)
    tier_b_base_stall = []
    for wl, n, unit in TIER_B_BASE_STALL:
        rep = tier_b_rep(unit, "baseline", "M2LOOP.baseline.json")
        rep["workload"] = wl
        rep["state"] = "UNDECIDABLE"
        tier_b_base_stall.append(rep)

    # 4 Tier B cells = W1xN50, W1xN100, W2xN50, W2xN100 (the W2 N=50 cell is
    # present but UNDECIDABLE; both of its raw reps are listed under `stall`).
    tier_b_cells = [dict(r, state="PASS") for r in tier_b_measured]
    w2_n50 = tier_b_stall[0]
    tier_b_cells.append({
        "workload": "W2", "n": 50, "arm": "fixed",
        "unit": "e2b/scale_lfl2/w2_n50_fixed",
        "status": "STALL", "judgement": "undecidable", "state": "UNDECIDABLE",
        "n_shards": w2_n50["n_shards"], "capacity": w2_n50["capacity"],
        "covers_n": w2_n50["covers_n"], "turns": None, "cps": None,
        "turns_failed": None, "window_s": None,
        "warmup_ready_all": None, "warmup_wait_s": None,
        "errors_count": 0,
        "failure_composition": w2_n50["failure_composition"],
        "note": "STALL wall_stall:no-progress; no cps imputed",
    })
    tier_b_cells.sort(key=lambda c: (c["workload"], c["n"]))

    measured_by = {(r["workload"], r["n"]): r for r in tier_b_measured}
    w1_50 = measured_by[("W1", 50)]
    w1_100 = measured_by[("W1", 100)]
    w2_100 = measured_by[("W2", 100)]
    w1_delta = round(w1_100["cps"] - w1_50["cps"], 6)
    w1_pct = round(100.0 * w1_delta / w1_50["cps"], 3) if w1_50["cps"] else None

    aep = n_lfl["aep_after_scale"]
    total_comp = _add_compositions(tier_a_comp, tier_b_comp)

    return {
        "status": "CAPACITY_FIXED",
        "post_verdict": False,
        "note": "Auto-shard capacity fix + like-for-like N scale. Tier A = eight "
                "units sharing steady 45000 / warmup 1000 / drain 8000 / poll 200 / "
                "max-api 3000 (baseline vs A0 fixed, same window). Tier B = A0 "
                "steady state with warmup 15000 ms; its W2 N=50 and both baselines "
                "are STALL -> UNDECIDABLE and are kept as such. No threshold gate, "
                "no extensibility claim.",
        "tier_a": {
            "tier": "A",
            "params": dict(LFL_PARAMS),
            "same_params": n_lfl.get("same_params"),
            "cells": tier_a_cells,
            "pairs": tier_a_pairs,
            "denominator_floor_or_collapsed_all": all(
                p["denominator_floor_or_collapsed"] for p in tier_a_pairs),
            "failure_composition": tier_a_comp,
            "failure_composition_total_errors": sum(tier_a_comp.values()),
            "statement": "Every pair shares the same 45 s window, yet all four "
                         "baselines collapse (cps < 1.0); each ratio carries "
                         "denominator_floor_or_collapsed=true and is only a lower "
                         "bound, never an extensibility result.",
        },
        "tier_b": {
            "tier": "B",
            "description": "A0 steady state: warmup 15000 ms, otherwise identical params",
            "params": dict(TIER_B_PARAMS),
            "cells": tier_b_cells,
            "cell_count": len(tier_b_cells),
            "measured": tier_b_measured,
            "measured_count": len(tier_b_measured),
            "stall": tier_b_stall,
            "stall_count": len(tier_b_stall),
            "baseline_stall": tier_b_base_stall,
            "baseline_stall_count": len(tier_b_base_stall),
            "undecidable_count": len(tier_b_stall) + len(tier_b_base_stall),
            "warmup_ready_all_true": all(r["warmup_ready_all"] is True
                                         for r in tier_b_measured),
            "failure_composition": tier_b_comp,
            "failure_composition_total_errors": sum(tier_b_comp.values()),
            "statement": "After a real 15 s warmup A0 holds 37.13 cps (W1 N=50) and "
                         "35.62 cps (W1 N=100). W2 N=50 (both reps) and both baselines "
                         "hit wall_stall:no-progress and are UNDECIDABLE - not product "
                         "red or green.",
        },
        "shard_fix": {
            "auto": True,
            "n50": 5,
            "n100": 8,
            "capacity": [80, 128],
            "covers_n": True,
            "blocking_shard_down": 0,
            "prev_http_errors_per_case": 200,
            "prev_shard_down_ratio": "166/200,175/200",
            "formula": "n_shards = max(2, ceil(N/16)+1), capped at 16",
            "target_sessions_per_shard": 16,
            "blocking_semantics": "blocking shard-down cases = 0: all Tier A units "
                                  "PASS with in_flight_at_end=0; no case was aborted "
                                  "by EUREKA_SHARD_DOWN. Transient 409 EUREKA_SHARD_DOWN "
                                  "responses still appear in fixed-arm error logs and are "
                                  "counted in failure_composition.transient_409.",
            "transient_409_detail": total_comp["transient_409"],
            "prev_n_shards": 2,
            "prev_shard_down_detail_total": 341,
        },
        "failure_composition": {
            **total_comp,
            "by_tier": {"tier_a": tier_a_comp, "tier_b": tier_b_comp},
            "blocking_shard_down": 0,
            "note": "blocking_shard_down = cases aborted by shard-down (0). Residual "
                    "failures are client-side WinError 10048 (probe urllib port "
                    "exhaustion, D-T2 instrument) + EUREKA_NOT_READY 503 (startup "
                    "window) + transient 409. None is a capacity/shard limit.",
        },
        "aep_after_scale": {
            "unit": aep["unit"],
            "n_shards": aep["n_shards"],
            "capacity": aep["capacity"],
            "pass_count": aep["pass_count"],
            "total": aep["total"],
            "all_pass": aep["all_pass"],
            "statement": "9/9 invariants at %s shards after the capacity fix; "
                         "aep_base_n50 is BLOCKED by design." % aep["n_shards"],
        },
        "plateau": {
            "observed_band_cps": [
                min([c["fixed_cps"] for c in tier_a_pairs] + [r["cps"] for r in tier_b_measured]),
                max([c["fixed_cps"] for c in tier_a_pairs] + [r["cps"] for r in tier_b_measured]),
            ],
            "tier_b_warm_band_cps": [w2_100["cps"], w1_50["cps"]],
            "W1": {
                "n50_cps": w1_50["cps"],
                "n100_cps": w1_100["cps"],
                "delta_cps": w1_delta,
                "delta_pct": w1_pct,
                "n50_shards": w1_50["n_shards"],
                "n100_shards": w1_100["n_shards"],
                "flat": bool(w1_pct is not None and abs(w1_pct) <= 10.0),
            },
            "W2": {
                "n50_cps": None,
                "n100_cps": w2_100["cps"],
                "n50_state": "UNDECIDABLE (STALL)",
                "n100_shards": w2_100["n_shards"],
            },
            "statement": "A0 capacity plateaus: W1 37.13 -> 35.62 cps from N=50 to "
                         "N=100 (%.1f%%) while shards grow 5 -> 8. The observed band "
                         "8.8-37 cps depends on warmup and workload; this is a plateau, "
                         "not evidence of scaling." % w1_pct,
        },
        "corrections": {
            "superseded_scale_tree": "e2b/scale/** = SUPERSEDED_WINDOW_MISMATCH",
            "probe_warm15": "e2b/scale_lfl/_probe_warm15 = warmup 15000 ms probe: an "
                            "instrument/warmup trial (N=100), NOT a judged cell",
            "scale_lfl2_stalls": "e2b/scale_lfl2/{w2_n50_fixed,w2_n50_fixed_b,"
                                 "w1_n50_base,w1_n100_base} = wall_stall:no-progress "
                                 "(instrument/warmup trial) -> UNDECIDABLE, not product red",
        },
    }


def scale_rep(p):
    d = load(*p)
    det = (d.get("evidence") or {}).get("detail") or {}
    return {
        "path": "/".join(p),
        "n": det.get("n"),
        "window_s": det.get("window_s"),
        "window_share": det.get("window_share"),
        "queue_depth_max": det.get("queue_depth_max"),
        "effective_per_s": det.get("effective_per_s"),
        "completed_turns_per_s": det.get("completed_turns_per_s"),
        "completed_turns": det.get("completed_turns"),
        "events_per_s_window": det.get("events_per_s_window"),
        "turns_failed": det.get("turns_failed"),
        "total_elapsed_s": det.get("total_elapsed_s"),
        "warmup_ready_all": det.get("warmup_ready_all"),
        "errors_count": len(det.get("errors") or []),
        "status": d.get("status"),
        "judgement": d.get("judgement"),
    }


def n_scale_cell(wl, m2_cell):
    """Per-N capacity table.

    N=20 comes from the frozen 3-rep closed-loop cells (mean). N=50/100 come
    from `e2b/scale/*` (single rep each -> no CI, n=1). Windows differ across
    N (5 s at N=20; 20/30/60 s at N=50/100 depending on the case), therefore
    the N points are CAPACITY POINTS, never a scaling curve.
    """
    cells = []
    for n in (20, 50, 100):
        if n == 20:
            b = m2_cell["baseline"]
            t = m2_cell["treatment"]
            cell = {
                "n": 20,
                "reps": len(b["reps"]),
                "reps_values": {
                    "baseline": {
                        "cps": b["completed_turns_per_s"]["values"],
                        "effective_per_s": b["effective_per_s"]["values"],
                        "completed_turns": [r["completed_turns"] for r in b["reps"]],
                        "window_s": [r["window_s"] for r in b["reps"]],
                        "queue_depth_max": b["queue_depth_max"]["values"],
                    },
                    "treatment": {
                        "cps": t["completed_turns_per_s"]["values"],
                        "effective_per_s": t["effective_per_s"]["values"],
                        "completed_turns": [r["completed_turns"] for r in t["reps"]],
                        "window_s": [r["window_s"] for r in t["reps"]],
                        "queue_depth_max": t["queue_depth_max"]["values"],
                    },
                },
                "window_s": {"baseline": 5.0, "treatment": 5.0},
                "same_window": True,
                "baseline": {
                    "cps": b["completed_turns_per_s"]["mean"],
                    "effective_per_s": b["effective_per_s"]["mean"],
                    "completed_turns": mean([r["completed_turns"] for r in b["reps"]]),
                    "events_per_s_window": mean([r["events_per_s_window"] for r in b["reps"]]),
                    "queue_depth_max": b["queue_depth_max"]["mean"],
                },
                "treatment": {
                    "cps": t["completed_turns_per_s"]["mean"],
                    "effective_per_s": t["effective_per_s"]["mean"],
                    "completed_turns": mean([r["completed_turns"] for r in t["reps"]]),
                    "events_per_s_window": mean([r["events_per_s_window"] for r in t["reps"]]),
                    "queue_depth_max": t["queue_depth_max"]["mean"],
                },
                "sources": {"baseline": ["baseline/%s_r%d/M2LOOP.baseline.json" % (
                    "fake_loop" if wl == "W1" else "real_loop", i) for i in (1, 2, 3)],
                    "treatment": ["treatment_v2/%s_r%d/M2LOOP.fixed.json" % (
                        "fake_loop" if wl == "W1" else "real_loop", i) for i in (1, 2, 3)]},
                "ci": "not_reported (n=3 reps at N=20; per-rep values listed)",
            }
        else:
            br = scale_rep(SCALE_CASES[wl][n]["base"])
            tr = scale_rep(SCALE_CASES[wl][n]["treat"])
            cell = {
                "n": n,
                "reps": 1,
                "reps_values": None,
                "window_s": {"baseline": br["window_s"], "treatment": tr["window_s"]},
                "same_window": br["window_s"] == tr["window_s"],
                "baseline": {
                    "cps": br["completed_turns_per_s"],
                    "effective_per_s": br["effective_per_s"],
                    "completed_turns": br["completed_turns"],
                    "events_per_s_window": br["events_per_s_window"],
                    "queue_depth_max": br["queue_depth_max"],
                    "turns_failed": br["turns_failed"],
                    "total_elapsed_s": br["total_elapsed_s"],
                    "warmup_ready_all": br["warmup_ready_all"],
                    "errors_count": br["errors_count"],
                    "status": br["status"],
                },
                "treatment": {
                    "cps": tr["completed_turns_per_s"],
                    "effective_per_s": tr["effective_per_s"],
                    "completed_turns": tr["completed_turns"],
                    "events_per_s_window": tr["events_per_s_window"],
                    "queue_depth_max": tr["queue_depth_max"],
                    "turns_failed": tr["turns_failed"],
                    "total_elapsed_s": tr["total_elapsed_s"],
                    "warmup_ready_all": tr["warmup_ready_all"],
                    "errors_count": tr["errors_count"],
                    "status": tr["status"],
                },
                "sources": {"baseline": [br["path"]], "treatment": [tr["path"]]},
                "ci": "not_reported (single rep; n=1)",
            }
        b_cps = cell["baseline"]["cps"]
        t_cps = cell["treatment"]["cps"]
        b_eff = cell["baseline"]["effective_per_s"]
        t_eff = cell["treatment"]["effective_per_s"]
        cell["ratio"] = {
            "cps": round(t_cps / b_cps, 4) if b_cps else None,
            "effective_events_per_s": round(t_eff / b_eff, 4) if b_eff else None,
            "semantics": "treatment / baseline within the same N only",
            "cross_n_ok": False,
        }
        cell["baseline_collapsed"] = bool(b_cps is not None and b_cps < BASELINE_COLLAPSE_CPS)
        cell["ratio_valid_like_for_like"] = bool(cell["same_window"] and not cell["baseline_collapsed"])
        cell["notes"] = []
        if cell["baseline_collapsed"]:
            cell["notes"].append(
                "baseline_collapsed=true: baseline cps %.4f < %.1f turn/s; the ratio is a "
                "denominator-collapse artefact, NOT an extensibility result"
                % (b_cps, BASELINE_COLLAPSE_CPS))
        if not cell["same_window"]:
            cell["notes"].append(
                "window_mismatch: baseline steady window %ss vs treatment %ss; cps is a rate "
                "but the steady-window selection differs, so the pair is not fully "
                "like-for-like (flagged, not hidden)"
                % (cell["window_s"]["baseline"], cell["window_s"]["treatment"]))
        cells.append(cell)
    return {
        "workload": wl,
        "unit": "completed_turns/s (cps) + effective_events/s",
        "cells": cells,
        "n_points": [c["n"] for c in cells],
        "cross_n_curve": False,
        "cross_n_note": "The N points have different steady windows (N=20: 5 s; "
                        "N=50/100: 20/30/60 s per case). Cross-N cps is NOT a scaling "
                        "curve; each point is a capacity point only.",
    }


def gate(name, status, decisive, source):
    return {"gate": name, "status": status, "decisive": decisive, "source": source}


def main():
    prereg = load("prereg", "E2b_prereg.json")
    manifest = load("threshold_manifest.json")
    baseref = load("baseline_reference.json")

    m1_w1 = m1_cell("W1", ("baseline", "M1_w1", "M1.baseline.json"),
                    ("treatment_v2", "M1_w1", "M1.fixed.json"))
    m1_w2 = m1_cell("W2", ("baseline", "M1_w2", "M1.baseline.json"),
                    ("treatment_v2", "M1_w2", "M1.fixed.json"))

    m2_w1 = m2_cell("W1",
                    [("baseline", "fake_loop_r%d" % i, "M2LOOP.baseline.json") for i in (1, 2, 3)],
                    [("treatment_v2", "fake_loop_r%d" % i, "M2LOOP.fixed.json") for i in (1, 2, 3)])
    m2_w2 = m2_cell("W2",
                    [("baseline", "real_loop_r%d" % i, "M2LOOP.baseline.json") for i in (1, 2, 3)],
                    [("treatment_v2", "real_loop_r%d" % i, "M2LOOP.fixed.json") for i in (1, 2, 3)])

    m3 = m3_cell(manifest, ("baseline", "M3", "M3.baseline.json"),
                 ("treatment_v2", "M3", "M3.fixed.json"))
    m4 = m4_cell(("baseline", "M4", "M4.baseline.json"),
                 ("treatment_v2", "M4", "M4.fixed.json"))
    aep = aep_cell()
    sem = sem_cell()
    n_scale = {
        "status": "MEASURED_EXPLORATORY",
        "post_verdict": True,
        "note": "N=50/100 closed-loop M2LOOP runs were executed after the E2b verdict "
                "snapshot (verdict.json still records the earlier BLOCKED declaration). "
                "These points are exploratory capacity measurements: no threshold gate, "
                "no exceed claim, no extrapolation.",
        "comparison_policy": {
            "within_n_only": True,
            "cross_n_curve_allowed": False,
            "steady_window_by_n": {
                "20": "5 s (steady_ms=5000, 3 reps)",
                "50": "W1 30 s baseline / 60 s treatment; W2 30 s / 30 s (per-case window_s)",
                "100": "W1 60 s / 30 s; W2 30 s / 20 s (per-case window_s)",
            },
            "warning": "Steady windows differ across N (60/30 s vs 5 s at N=20). cps is a "
                       "rate, but the window selection differs: cross-N cps values are "
                       "capacity points, NOT a scalability curve.",
        },
        "baseline_collapse_rule": "baseline_collapsed = baseline cps < %.1f turn/s "
                                  "(denominator near-collapse) -> the ratio is reported for "
                                  "completeness but must never be read as an extensibility "
                                  "result" % BASELINE_COLLAPSE_CPS,
        "ci_policy": "N=20 cells = mean of 3 reps; N=50/100 cells = single rep -> CI not "
                     "reported (n=1).",
        "caveats": [
            "warmup_ready_all=false in every N=50/100 scale cell (warmup not fully ready), "
            "so each capacity point is a lower bound on a warm system",
            "W2 treatment cells carry local socket exhaustion: turns_failed 312 (N=50) / 2224 "
            "(N=100) with 200 HTTP errors each (WinError 10048) -> W2 fixed cps at N=50/100 is "
            "depressed by the harness, not a capacity ceiling",
            "W1 N=100 baseline carries 23 connection-refused errors and W2 N=100 baseline 100 "
            "errors -> part of the baseline collapse is instrument/provider side, which is "
            "exactly why the ratio is not an extensibility result",
            "N=20 is a mean of 3 reps (5 s steady); N=50/100 are single reps -> no dispersion "
            "and no CI at those N",
        ],
        "superseded_cells": SCALE_SUPERSEDED,
        "workloads": {
            "W1": n_scale_cell("W1", m2_w1),
            "W2": n_scale_cell("W2", m2_w2),
        },
    }
    n_scale["headline"] = {
        "W1": {
            "N20_cps_x": n_scale["workloads"]["W1"]["cells"][0]["ratio"]["cps"],
            "N50_cps_x": n_scale["workloads"]["W1"]["cells"][1]["ratio"]["cps"],
            "N100_cps_x": n_scale["workloads"]["W1"]["cells"][2]["ratio"]["cps"],
            "N50_baseline_collapsed": n_scale["workloads"]["W1"]["cells"][1]["baseline_collapsed"],
            "N100_baseline_collapsed": n_scale["workloads"]["W1"]["cells"][2]["baseline_collapsed"],
        },
        "W2": {
            "N20_cps_x": n_scale["workloads"]["W2"]["cells"][0]["ratio"]["cps"],
            "N50_cps_x": n_scale["workloads"]["W2"]["cells"][1]["ratio"]["cps"],
            "N100_cps_x": n_scale["workloads"]["W2"]["cells"][2]["ratio"]["cps"],
            "N50_baseline_collapsed": n_scale["workloads"]["W2"]["cells"][1]["baseline_collapsed"],
            "N100_baseline_collapsed": n_scale["workloads"]["W2"]["cells"][2]["baseline_collapsed"],
        },
        "statement": "N=50/100 baselines are measurable but very low (0.533 / 0.0167 cps W1; "
                     "0.8 / 0.133 cps W2). Ratios (W1 63.1x / 1892x; W2 9.5x / 78x) are "
                     "denominator-collapse artefacts. When the denominator collapses the ratio "
                     "is NOT an extensibility conclusion, and cross-N cps is NOT a scaling curve.",
    }
    # The first N sweep used non-identical steady windows across arms/cases and was
    # diagnosed as window_mismatch.  It is kept for traceability only; the round-2
    # like-for-like rerun (metrics.N_SCALE_LFL) is the judging input.
    n_scale["status"] = "SUPERSEDED_WINDOW_MISMATCH"
    n_scale["superseded_by"] = "metrics.N_SCALE_LFL"
    n_scale["superseded_reason"] = (
        "e2b/scale/** used different steady windows across N/arms (e.g. 30 s vs 60 s), so "
        "cross-arm cps pairs were not like-for-like; the auto-shard capacity fix round "
        "re-ran N=50/100 with identical parameters in e2b/scale_lfl/**.")
    n_scale_lfl_m = n_scale_lfl()
    capacity_fix_lfl_m = capacity_fix_lfl(n_scale_lfl_m)

    # ---- gates (thresholds unchanged; read from manifest) ----
    w1_req = manifest["metrics"]["A_main_kernel"]["W1"]["require_treat_p50_ms_le"]
    w2_req = manifest["metrics"]["A_main_kernel"]["W2"]["require_treat_p50_ms_le"]
    m2w1_req = manifest["metrics"]["throughput_queue"]["W1"]["require_treat_cps_ge"]
    m2w2_req = manifest["metrics"]["throughput_queue"]["W2"]["require_treat_cps_ge"]
    thr = manifest["metrics"]["memory_per_session"]["mem_threshold"]

    gates = [
        gate("G1 A_main_kernel W1",
             "PASS" if m1_w1["treatment"]["p50_ms"] <= w1_req else "FAIL",
             "treat p50 %.1f ms <= require %.2f ms (ratio %.4f, %.2fx faster)"
             % (m1_w1["treatment"]["p50_ms"], w1_req,
                m1_w1["treatment"]["p50_ms"] / w1_req, m1_w1["ratio_base_over_treat"]),
             "threshold_manifest.metrics.A_main_kernel.W1"),
        gate("G2 A_main_kernel W2",
             "PASS" if m1_w2["treatment"]["p50_ms"] <= w2_req else "FAIL",
             "treat p50 %.1f ms <= require %.2f ms (ratio %.4f, %.2fx faster)"
             % (m1_w2["treatment"]["p50_ms"], w2_req,
                m1_w2["treatment"]["p50_ms"] / w2_req, m1_w2["ratio_base_over_treat"]),
             "threshold_manifest.metrics.A_main_kernel.W2"),
        gate("G3 throughput_queue W1",
             "PASS" if m2_w1["treatment"]["completed_turns_per_s"]["mean"] >= m2w1_req else "FAIL",
             "treat cps mean %.2f >= require %.3f (effective %.2f/s; cps ratio %.2fx)"
             % (m2_w1["treatment"]["completed_turns_per_s"]["mean"], m2w1_req,
                m2_w1["treatment"]["effective_per_s"]["mean"],
                m2_w1["ratio"]["completed_turns_per_s_cps"]),
             "threshold_manifest.metrics.throughput_queue.W1"),
        gate("G4 throughput_queue W2",
             "PASS" if m2_w2["treatment"]["completed_turns_per_s"]["mean"] >= m2w2_req else "FAIL",
             "treat cps mean %.2f >= require %.3f (effective %.2f/s; cps ratio %.2fx)"
             % (m2_w2["treatment"]["completed_turns_per_s"]["mean"], m2w2_req,
                m2_w2["treatment"]["effective_per_s"]["mean"],
                m2_w2["ratio"]["completed_turns_per_s_cps"]),
             "threshold_manifest.metrics.throughput_queue.W2"),
        gate("G5 memory_per_session W1",
             "PASS" if all(p["treatment_under_threshold"] for p in m3["per_n"]) else "FAIL",
             "; ".join("N=%d: %.3f<=%.3f" % (p["n"], p["treatment_mb_per_session"],
                                              p["threshold_mb"]) for p in m3["per_n"]),
             "threshold_manifest.metrics.memory_per_session.mem_threshold"),
        gate("G6 crash_recovery W1",
             "PASS" if (m4["treatment"]["affected_ratio"] <= m4["baseline"]["affected_ratio"]
                        and m4["treatment"]["fail_closed"]
                        and m4["treatment"]["recovery_bounded"]
                        and m4["total_sessions_equal"]) else "FAIL",
             "affected %.2f <= base %.2f; fail_closed=%s; recovery_bounded=%s; total_sessions=%d==%d"
             % (m4["treatment"]["affected_ratio"], m4["baseline"]["affected_ratio"],
                m4["treatment"]["fail_closed"], m4["treatment"]["recovery_bounded"],
                m4["treatment"]["total_sessions"], m4["baseline"]["total_sessions"]),
             "threshold_manifest.metrics.crash_recovery"),
        gate("G7 AEP (fixed+adaptive)",
             "PASS" if aep["fixed"]["pass_count"] == 9 and aep["adaptive"]["pass_count"] == 9 else "FAIL",
             "fixed %d/9, adaptive %d/9 PASS (incl. aep_scale_events)"
             % (aep["fixed"]["pass_count"], aep["adaptive"]["pass_count"]),
             "treatment_v2/aep_*/AEP.*.json"),
        gate("G8 SEM W2",
             "PASS" if sem["pass_count"] == 3 else "FAIL",
             "%d/3 reps pass (registered deviations not failures)" % sem["pass_count"],
             "e2b/sem_compare_r1..3.json"),
        gate("G9 N=50/100 like-for-like capacity evidence",
             "CAPACITY_FIXED",
             "auto-shard capacity fixed (N=50: 5 shards/80; N=100: 8 shards/128; covers_n=true; "
             "blocking shard-down cases=0); AEP 9/9 at 5 shards; all 8 Tier A cells share identical "
             "params. Tier B (A0 steady, warmup 15 s): W1 37.13->35.62 cps (-4%), W2 N=100 15.47 cps; "
             "residual failures are instrument/startup (client 10048 + not_ready 503 + transient 409), "
             "not capacity. Baselines still collapse (cps < 1.0), so W1 67.4x/157.8x and W2 56.6x/408x "
             "are denominator-flagged, NOT exceed conclusions. G9a/G9b keep NO EXCEED CONCLUSION.",
             "e2b/scale_lfl/lfl_{w1,w2}_n{50,100}_{base,fixed} + shard_capacity.json; "
             "Tier B: e2b/scale_lfl2/{w1_n50_fixed,w1_n100_fixed,w2_n100_fixed}; "
             "AEP: e2b/scale_lfl/aep_fixed_n50 (9/9). superseded: e2b/scale/** "
             "(SUPERSEDED_WINDOW_MISMATCH) + scale_lfl2 STALL cells (UNDECIDABLE)"),
    ]

    superseded = [
        {"path": "e2b/treatment/*", "reason": "pre-AR1 (real_loop turns_failed 170/169/158); "
         "AR1 streaming-cancel not applied -> superseded by e2b/treatment_v2/*; "
         "kept on disk, not judged"},
        {"path": "e2b/scale/*", "reason": "SUPERSEDED_WINDOW_MISMATCH: first N=50/100 sweep "
         "used different steady windows across N/arms, so same-N pairs were not like-for-like. "
         "Not judged; superseded by e2b/scale_lfl/** (identical params). Kept on disk."},
        {"path": "e2/treatment/*", "reason": "E2-era treatment (older round, pre-AR1); "
         "overall superseded by e2b/treatment_v2/*; kept on disk, not judged"},
        {"path": "e2/report/E2_REPORT.md", "reason": "E2-era report, pre-AR1; SUPERSEDED by E2B_REPORT.md"},
        {"path": "e2/report/E2_REPORT.html", "reason": "E2-era HTML, pre-AR1; SUPERSEDED by E2B_REPORT.html"},
        {"path": "e2/report/E2_REPORT_v1.html", "reason": "v1 HTML with cps-only axes; SUPERSEDED"},
        {"path": "e2/report/E2_REPORT_v2.md", "reason": "E2 v2 report, pre-AR1; SUPERSEDED"},
        {"path": "e2/report/E2_GATES.md", "reason": "E2 gates, pre-AR1; SUPERSEDED by E2B_GATES.md"},
        {"path": "e2/report/E2_CORRECTIONS.md", "reason": "E2 corrections; historical only"},
        {"path": "e2/stats/e2_stats.json", "reason": "E2 stats (cps-only / pre-AR1); SUPERSEDED"},
        {"path": "e2/stats/e2_stats_corrected.json", "reason": "E2 corrected stats (pre-AR1); SUPERSEDED"},
        {"path": "e2/stats/e2_w1m2_recompute.json", "reason": "E2 W1:M2 recompute (pre-AR1); SUPERSEDED"},
        {"path": "e2/report/charts/*.png", "reason": "E2 charts with cps-only fig1/2/4; SUPERSEDED by e2b charts"},
        {"path": "e2b/scale/w1_n50_base", "reason": "STALL (same-parameter rerun replaced by w1_n50_base_b); excluded"},
        {"path": "e2b/scale/w1_n100_fixed", "reason": "STALL (same-parameter rerun replaced by w1_n100_fixed_b); excluded"},
    ]

    judged_inputs = [
        "e2b/treatment_v2/*",
        "e2b/scale_lfl/lfl_w1_n50_base", "e2b/scale_lfl/lfl_w1_n50_fixed",
        "e2b/scale_lfl/lfl_w1_n100_base", "e2b/scale_lfl/lfl_w1_n100_fixed",
        "e2b/scale_lfl/lfl_w2_n50_base", "e2b/scale_lfl/lfl_w2_n50_fixed",
        "e2b/scale_lfl/lfl_w2_n100_base", "e2b/scale_lfl/lfl_w2_n100_fixed",
        "e2b/scale_lfl/aep_fixed_n50",
        "e2b/scale_lfl2/w1_n50_fixed", "e2b/scale_lfl2/w1_n100_fixed",
        "e2b/scale_lfl2/w2_n100_fixed",
    ]

    sem_source = {
        "status": "BASELINE_REUSED_FROM_E2",
        "e2b_own_baseline_sem": {
            "path": "e2b/baseline/sem_r1..3",
            "status": "BLOCKED(resource)",
            "reason": "resource_avail_low; preflight avail 6133.0 / 6110.1 / 6114.0 MB < 6144 MB",
            "data": "none (no SEM rows produced)",
        },
        "reused_baseline": {
            "path": "e2/baseline/sem_r1..3",
            "why": "same pristine binary (opencode 1.19.0) and same 4 prompts; "
                   "E2b's own baseline SEM arm never produced data",
        },
        "note": "The SEM comparison therefore reuses the E2 pristine baseline; "
                "this is disclosed here and in sem_compare_r{1,2,3}.json.",
    }

    data_quality = [
        {
            "id": "D-T2",
            "status": "candidate",
            "where": "M4 selfcheck `instance_not_shared_kernel` detail",
            "observed": "detail reads `shared_pids=[3084, 19804, 23248] owners=[35672]` with ok=true; "
                        "`killed_pid_not_shared_kernel` carries pid=35340 against the same list",
            "why_contradictory": "the field name reads as 'our instance shares these kernel pids', but "
                                 "ok=true means the instance pid is absent from the shared-kernel pid set; "
                                 "the label/field pair is ambiguous",
            "resolution": "Isolation is carried by `killed_pid_not_shared_kernel` plus the "
                          "instance_http_port owner check (`pid_in_owner_tree=True`). `shared_pids` is "
                          "informational only and is NOT a gate input. M4 judgement uses only "
                          "affected/fail_closed/recovery_bounded/total_sessions.",
            "impact_on_m4": "none (M4 value 2/4, fc, rb, total 4==4 unchanged)",
        },
    ]

    stats = {
        "exp_id": "E2b",
        "generated_at": datetime.now(TZ).isoformat(),
        "owner": "E2B-REPORT",
        "seed": SEED,
        "bootstrap": {
            "n_resamples": BOOT_N,
            "method": "percentile 95% CI",
            "block": "rep-block when >=2 reps; sample-level for single-rep M1 (flagged)",
            "seed": SEED,
        },
        "sources": {
            "prereg": "e2b/prereg/E2b_prereg.json",
            "threshold_manifest": "e2b/threshold_manifest.json",
            "baseline_reference": "e2b/baseline_reference.json",
            "baseline": "e2b/baseline/{fake_loop_r1..3,real_loop_r1..3,M1_w1,M1_w2,M3,M4}",
            "treatment": "e2b/treatment_v2/{fake_loop_r1..3,real_loop_r1..3,M1_w1,M1_w2,M3,M4,aep_fixed,aep_adaptive,sem_r1..3}",
            "sem_compare": "e2b/sem_compare_r{1,2,3}.json",
            "scale": "e2b/scale/*/M2LOOP.{baseline,fixed}.json (SUPERSEDED_WINDOW_MISMATCH; "
                     "kept for traceability, not judged)",
            "scale_lfl": "e2b/scale_lfl/*/M2LOOP.{baseline,fixed}.json + shard_capacity.json "
                         "(like-for-like judging input)",
            "note": "SEM baseline reuses E2 pristine baseline (e2/baseline/sem_r1..3); "
                    "e2b/baseline/sem_r1..3 is BLOCKED(resource) with no data",
        },
        "source_fingerprints": {
            "prereg_sha256": sha256_file("prereg", "E2b_prereg.json"),
            "threshold_manifest_sha256": sha256_file("threshold_manifest.json"),
            "baseline_reference_sha256": sha256_file("baseline_reference.json"),
        },
        "model_policy": {"provider": "deepseek", "model_id": "deepseek-flash",
                         "v4pro_hits_allowed": 0, "v4pro_referenced_in_this_report": False},
        "superseded": superseded,
        "judged_inputs": judged_inputs,
        "sem_source": sem_source,
        "data_quality": data_quality,
        "metrics": {
            "M1": {"workloads": {"W1": m1_w1, "W2": m1_w2}},
            "M2": {"workloads": {"W1": m2_w1, "W2": m2_w2},
                   "primary_quantity": "effective_events_per_s",
                   "secondary_quantity": "completed_turns_per_s (cps)"},
            "M3": m3,
            "M4": m4,
            "AEP": aep,
            "SEM": sem,
            "N_SCALE": n_scale,
            "N_SCALE_LFL": n_scale_lfl_m,
            "CAPACITY_FIX_LFL": capacity_fix_lfl_m,
        },
        "holm": {
            "reported": False,
            "reason": "Every test cell has n<6 (M1 n=5 recorded samples; M2 n=3 reps; "
                      "M3/M4/AEP/SEM are single-measurement or invariant pass/fail). "
                      "Per owner policy, p-values and Holm adjustment are not reported.",
        },
        "gates": gates,
        "headline": {
            "W1": {
                "M1_latency_x_faster": m1_w1["ratio_base_over_treat"],
                "M2_effective_events_x": m2_w1["ratio"]["effective_events_per_s"],
                "M2_cps_x": m2_w1["ratio"]["completed_turns_per_s_cps"],
                "M3": "within thresholds at N=20/50/100",
                "M4_affected_ratio": m4["treatment"]["affected_ratio"],
                "N20_cps_x": n_scale["workloads"]["W1"]["cells"][0]["ratio"]["cps"],
                "N50_cps_x": n_scale["workloads"]["W1"]["cells"][1]["ratio"]["cps"],
                "N100": "baseline collapsed (0.0167 cps); ratio not an extensibility result",
            },
            "W2": {
                "M1_latency_x_faster": m1_w2["ratio_base_over_treat"],
                "M2_effective_events_x": m2_w2["ratio"]["effective_events_per_s"],
                "M2_cps_x": m2_w2["ratio"]["completed_turns_per_s_cps"],
                "SEM": "%d/3 pass" % sem["pass_count"],
                "N20_cps_x": n_scale["workloads"]["W2"]["cells"][0]["ratio"]["cps"],
                "N50_cps_x": n_scale["workloads"]["W2"]["cells"][1]["ratio"]["cps"],
                "N100_cps_x": n_scale["workloads"]["W2"]["cells"][2]["ratio"]["cps"],
            },
            "note": "W1 and W2 are never merged. M2 headline cps vs design-primary "
                    "effective_events differ in magnitude; both are reported. "
                    "N=50/100 baselines are collapsed: their ratios are not scaling "
                    "conclusions and cross-N cps is not a curve.",
            "N_SCALE_LFL": {
                wl: {("%d" % c["n"]): {
                    "cps_x": c["ratio"],
                    "denominator_floor_or_collapsed": c["denominator_floor_or_collapsed"],
                    "n_shards": c["n_shards"],
                    "capacity": c["capacity"],
                    "covers_n": c["covers_n"],
                } for c in n_scale_lfl_m["workloads"][wl]["cells"]}
                for wl in ("W1", "W2")
            },
        },
    }

    ablation = {
        "exp_id": "E2b",
        "owner": "E2B-REPORT",
        "generated_at": datetime.now(TZ).isoformat(),
        "question": "A0 fixed vs adaptive: what does adaptive AEP add, at the same N and load?",
        "same_n": 20,
        "same_load": True,
        "fixed": aep["fixed"],
        "adaptive": aep["adaptive"],
        "invariant_diff": {k: {"fixed": aep["fixed"]["values"].get(k),
                               "adaptive": aep["adaptive"]["values"].get(k),
                               "equal": aep["fixed"]["values"].get(k) == aep["adaptive"]["values"].get(k)}
                           for k in aep["checked_keys"]},
        "invariants_equal": all(aep["fixed"]["values"].get(k) == aep["adaptive"]["values"].get(k)
                                for k in aep["checked_keys"]),
        "timing": {
            "elapsed_s": {"fixed": aep["fixed"]["wall_elapsed_s"],
                          "adaptive": aep["adaptive"]["wall_elapsed_s"],
                          "delta_s": round(aep["adaptive"]["wall_elapsed_s"] - aep["fixed"]["wall_elapsed_s"], 3)},
            "aep5_drain_ms": {"fixed": [72.401, 44.258], "adaptive": [33.395, 30.131]},
            "note": "Adaptive elapsed +0.744 s in this single run; drain latencies lower "
                    "but n=1 per arm — not a performance claim.",
        },
        "readmodel": "UNMEASURED",
        "cold_start": "UNMEASURED",
        "result": "EQUIVALENT_ON_INVARIANTS (9/9 both). Adaptive AEP adds no new invariant "
                  "outcome at same N/load; min_shards relaxed to 1 in AEP-4 but still "
                  "within bounds. No adapter performance benefit is claimed.",
        "claims_not_made": ["adaptive is faster", "adaptive reduces memory", "readmodel/cold validated"],
    }

    os.makedirs(OUT_DIR, exist_ok=True)
    stats = jsonable(stats)
    ablation = jsonable(ablation)
    with open(os.path.join(OUT_DIR, "e2b_stats.json"), "w", encoding="utf-8") as fh:
        json.dump(stats, fh, ensure_ascii=False, indent=2)
    with open(os.path.join(OUT_DIR, "e2b_ablation.json"), "w", encoding="utf-8") as fh:
        json.dump(ablation, fh, ensure_ascii=False, indent=2)

    # compact stdout summary for the owner self-check
    print("WROTE", os.path.join(OUT_DIR, "e2b_stats.json"))
    print("WROTE", os.path.join(OUT_DIR, "e2b_ablation.json"))
    print("--- headline ---")
    print(json.dumps(stats["headline"], ensure_ascii=False, indent=2))
    print("--- gates ---")
    for g in gates:
        print("%-28s %-8s %s" % (g["gate"], g["status"], g["decisive"]))
    print("--- CI / delta / ratio ---")
    for label, cell in [("M1/W1", m1_w1), ("M1/W2", m1_w2)]:
        print(label, "ratio=%.3f" % cell["ratio_base_over_treat"],
              "delta=%.3f(%s)" % (cell["cliffs_delta"], cell["cliffs_magnitude"]),
              "CI_base=%s" % cell["bootstrap_ci95"]["baseline_median"],
              "CI_treat=%s" % cell["bootstrap_ci95"]["treatment_median"])
    for label, cell in [("M2/W1", m2_w1), ("M2/W2", m2_w2)]:
        print(label, "eff_ratio=%.3f" % cell["ratio"]["effective_events_per_s"],
              "cps_ratio=%.3f" % cell["ratio"]["completed_turns_per_s_cps"],
              "delta_eff=%.3f(%s)" % (cell["cliffs_delta"]["effective_events_per_s"],
                                      cell["cliffs_delta"]["effective_magnitude"]),
              "CI_eff_base=%s" % cell["bootstrap_ci95"]["effective_per_s_baseline_median"],
              "CI_eff_treat=%s" % cell["bootstrap_ci95"]["effective_per_s_treatment_median"])
    print("--- N scale (capacity points; not a curve) ---")
    for wl in ("W1", "W2"):
        for c in n_scale["workloads"][wl]["cells"]:
            print("%-3s N=%-3d base_cps=%-9.4f treat_cps=%-9.4f ratio=%-9.2f "
                  "collapsed=%-5s same_window=%-5s win=%s/%s"
                  % (wl, c["n"], c["baseline"]["cps"], c["treatment"]["cps"],
                     c["ratio"]["cps"], c["baseline_collapsed"], c["same_window"],
                     c["window_s"]["baseline"], c["window_s"]["treatment"]))
    print("--- N scale like-for-like (same params; ratio is denominator-flagged) ---")
    for wl in ("W1", "W2"):
        for c in n_scale_lfl_m["workloads"][wl]["cells"]:
            print("%-3s N=%-3d shards=%d cap=%d covers=%s base_cps=%-9.4f "
                  "treat_cps=%-9.4f ratio=%-9.2f collapsed=%s floor=%s tf=%s/%s"
                  % (wl, c["n"], c["n_shards"], c["capacity"], c["covers_n"],
                     c["baseline"]["cps"], c["treatment"]["cps"], c["ratio"] or -1,
                     c["baseline_collapsed"], c["baseline_floor"],
                     c["baseline"]["turns_failed"], c["treatment"]["turns_failed"]))
    print("AEP after scale:", n_scale_lfl_m["aep_after_scale"]["pass_count"], "/",
          n_scale_lfl_m["aep_after_scale"]["total"],
          "shards=", n_scale_lfl_m["aep_after_scale"]["n_shards"])
    print("--- CAPACITY_FIX_LFL ---")
    print("shard_fix:", json.dumps(capacity_fix_lfl_m["shard_fix"], ensure_ascii=False))
    print("failure_composition:", json.dumps(
        capacity_fix_lfl_m["failure_composition"]["by_tier"], ensure_ascii=False))
    print("plateau:", capacity_fix_lfl_m["plateau"]["statement"])
    print("tier_b undecidable:", capacity_fix_lfl_m["tier_b"]["undecidable_count"])
    print("ABLATION invariants_equal=", ablation["invariants_equal"],
          "result=", ablation["result"][:60])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
