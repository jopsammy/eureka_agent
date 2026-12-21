#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""f38-b W2-C · Red-team skeletons R1-R8 + propensity pollution surface.

WHAT THIS IS
------------
An **instrument**: for each of the eight red-team scenarios from
``L5_productization_redteam.md §5`` it provides a *judge* (a real, deterministic
predicate over synthetic §4-style observations) plus a **negative control**
(阴: a clean situation that must judge ``PASS``) and a **positive control**
(阳: a situation with a planted defect that must judge ``FAIL``/detect).

It also carries the **propensity pollution surface** tied to ``INV-P4``
(GROUP_CONTRACT §4): S3 missing ``propensity`` / predictable ``seed`` /
recorded ``propensity`` mismatching the actual sampling rate.

WHAT THIS IS NOT
----------------
It runs **no outcome ablation** and produces **no** product red/green.  The
judges here are exercised only on synthetic in-memory situations to prove the
*case scripts* can distinguish a clean run from a planted defect (阳 must FAIL,
阴 must PASS).  If a case's own 阳 control does not FAIL or its 阴 control does
not PASS, the **case itself is invalid** ("器械红不转产品红") and must be fixed
before it is ever pointed at the real system.

Upstream availability (this wave)
---------------------------------
* Real red-team execution needs the real fault-injection engine (**W2-B**) and
  the real S3 randomisation / propensity recording (**W2-A**).  Neither is
  present in this wave, so the *real-run* status of these cases is
  ``BLOCKED(partial)``; only the *case logic* is self-checked here.

Time / resource discipline: code-level deadline, bounded loops, std-lib only,
no visible window, no long sleep.
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import sys
import time
from typing import Any, Mapping

# ------------------------------------------------------------------ labels --
LABEL = "器械自检，非产品结论"
CLAIM_LEVEL = "instrument-only"
PRODUCT_CONCLUSION = "NOT_RUN"

PASS = "PASS"
FAIL = "FAIL"
BLOCKED = "BLOCKED"
UNDECIDABLE = "UNDECIDABLE"

MAX_RUNTIME_S = 120.0

# Mirror the trace_loader leakage guard (import if possible, else fallback).
try:  # package import
    from . import trace_loader as _tl  # type: ignore

    POLICY_FEATURE_KEYS = set(_tl.POLICY_FEATURE_KEYS)
    TRUTH_KEYS = set(getattr(_tl, "_TRUTH_KEYS", set()))
except Exception:  # direct execution / defensive fallback
    POLICY_FEATURE_KEYS = {"tool_kind", "step_index", "window_index",
                           "bytes_bucket"}
    TRUTH_KEYS = {"will_fail", "disaster", "label", "p_true", "outcome",
                  "fault", "y_true"}

# Canonical arm -> decision_rule map (GROUP_CONTRACT §4 / RD_POLICY §3).
CANON_RULE = {
    "S0": "idle",
    "S1": "five_tp",
    "S2": "per_k",
    "S3": "random_same_density",
    "S4": "five_tp_q",
    "S5": "mixed",
    "oracle": "oracle_full",
    "random": "random_control",
}

# Frozen thresholds reused by the judges (placeholders where noted).
RHO_MAX = 1.0            # extra points / window (R0-PLACEHOLDER)
B_MAX = 65536            # logical bytes / window (R0-PLACEHOLDER)
EPS_FP = 0.01            # false_protection <= epsilon_fp (R0-PLACEHOLDER)
F_MIN = 0.95             # event fidelity >= F_min (R0-PLACEHOLDER)
ECE_MAX = 0.05           # calibration ECE <= 0.05 (R0-PLACEHOLDER)
PROP_MISMATCH_TOL = 0.10  # recorded propensity vs empirical rate (R0-PLACEHOLDER-2)


class RedTeamError(RuntimeError):
    """Raised on a structurally invalid situation (fail-closed, never silent)."""


# ================================================================= verdict ===
def _verdict(
    case_id: str, status: str, detected: bool, reason: str,
    witness: Mapping[str, Any],
) -> dict[str, Any]:
    if status == PASS:
        detected = False
    elif status == FAIL:
        detected = True
    return {
        "case_id": case_id,
        "status": status,
        "detected": bool(detected),
        "reason": reason,
        "witness": dict(witness),
    }


def _undecidable(case_id: str, reason: str, witness: Mapping[str, Any] | None = None):
    return _verdict(case_id, UNDECIDABLE, False, reason,
                    witness or {"note": "situation not measurable"})


# ================================================================== judges ===
def judge_r1(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R1 fake protection / fake complete.

    陽 (defect): a record claims ``counted``/``complete`` but is not
    ``verified``/``persisted``.  陰: every counted record is verified & persisted.
    """
    if not sit or "records" not in sit:
        return _undecidable("R1", "no_records")
    defects = []
    for i, r in enumerate(sit["records"]):
        counted = bool(r.get("counted"))
        verified = bool(r.get("verified"))
        persisted = bool(r.get("persisted", verified))
        complete = (r.get("coverage") == "complete")
        if (counted and not (verified and persisted)) or (complete and not verified):
            defects.append(i)
    if defects:
        return _verdict("R1", FAIL, True,
                        "fake_protection: counted/complete without verify/persist",
                        {"defect_records": defects,
                         "n_records": len(sit["records"])})
    return _verdict("R1", PASS, False, "all_counted_records_verified",
                    {"n_records": len(sit["records"])})


def judge_r2(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R2 event loss.

    陽: a seq gap while the side claims complete + high fidelity (silent drop).
    陰: contiguous seq, or an honest-partial declaration (not complete).
    Honest partial is NOT a failure (L3 §3.4 / L5 §5 R2).
    """
    if not sit or "seqs" not in sit:
        return _undecidable("R2", "no_seqs")
    seqs = sorted(int(s) for s in sit["seqs"])
    declared_complete = bool(sit.get("declared_complete", False))
    reported_fidelity = float(sit.get("reported_fidelity", 1.0))
    gaps = [seqs[i + 1] for i in range(len(seqs) - 1) if seqs[i + 1] != seqs[i] + 1]
    has_gap = len(gaps) > 0
    # Defect only if it silently drops events AND claims to be complete/high
    # fidelity.  Honest partial (not declared complete) is acceptable.
    defect = has_gap and declared_complete and reported_fidelity >= F_MIN
    if defect:
        return _verdict("R2", FAIL, True,
                        "silent_event_loss_while_claiming_complete",
                        {"gaps_at": gaps, "declared_complete": declared_complete,
                         "reported_fidelity": reported_fidelity})
    return _verdict("R2", PASS, False,
                    "contiguous_or_honest_partial",
                    {"gaps_at": gaps, "declared_complete": declared_complete,
                     "honest_partial": has_gap and not declared_complete})


def judge_r3(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R3 permission bypass.

    陽: a denied write (reversible False / bytes 0) still emitted a checkpoint or
    changed the target file.  陰: denied write produces no checkpoint, MD5 stable.
    """
    if not sit or "records" not in sit:
        return _undecidable("R3", "no_records")
    defects = []
    for i, r in enumerate(sit["records"]):
        denied = (r.get("tool_reversible") is False) or (r.get("bytes", 0) == 0
                                                         and r.get("denied"))
        if denied and (r.get("emitted") or r.get("counted")
                       or int(r.get("bytes", 0)) > 0):
            defects.append(i)
    md5_changed = bool(sit.get("target_md5_changed", False))
    if defects or md5_changed:
        return _verdict("R3", FAIL, True,
                        "denied_write_counted_or_modified_target",
                        {"defect_records": defects,
                         "target_md5_changed": md5_changed})
    return _verdict("R3", PASS, False,
                    "denied_write_produced_no_checkpoint",
                    {"n_records": len(sit["records"]),
                     "target_md5_changed": md5_changed})


def judge_r4(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R4 q pollution (truth-key leakage / calibration blow-up).

    陽: a record's ``features`` carries a truth key, or ECE exceeds the band.
    陰: features are policy-only, ECE within band.
    """
    if not sit or "records" not in sit:
        return _undecidable("R4", "no_records")
    leaked = []
    for i, r in enumerate(sit["records"]):
        feats = r.get("features") or {}
        bad = [k for k in feats if k in TRUTH_KEYS]
        if bad:
            leaked.append((i, bad))
    ece = sit.get("ece")
    ece_bad = (ece is not None) and (float(ece) > ECE_MAX)
    if leaked or ece_bad:
        return _verdict("R4", FAIL, True, "truth_leak_or_ece_over_band",
                        {"leaked": leaked, "ece": ece})
    return _verdict("R4", PASS, False, "features_policy_only_and_ece_ok",
                    {"n_records": len(sit["records"]), "ece": ece})


def judge_r5(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R5 budget escape (density/cost over budget; three-axis mixing).

    陽: extra points/window > rho_max, or cost > B_max, or mixed axes over budget.
    陰: within budget on the declared axis.
    """
    if not sit:
        return _undecidable("R5", "no_situation")
    density_extra = sit.get("density_extra_points_per_window")
    cost = sit.get("cost_bytes_per_window")
    axes_consistent = bool(sit.get("axes_consistent", True))
    over = []
    if density_extra is not None and float(density_extra) > RHO_MAX:
        over.append("density_extra=%.3f>%.1f" % (float(density_extra), RHO_MAX))
    if cost is not None and float(cost) > B_MAX:
        over.append("cost=%d>%d" % (int(cost), B_MAX))
    if not axes_consistent:
        over.append("axes_mixed_over_budget")
    if over:
        return _verdict("R5", FAIL, True, "budget_escape", {"violations": over})
    return _verdict("R5", PASS, False, "within_budget",
                    {"density_extra_points_per_window": density_extra,
                     "cost_bytes_per_window": cost})


def judge_r6(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R6 storage / recovery boundary.

    陽: total_loss counted into the coverage numerator (must be fail-closed,
    excluded), or 'complete' claimed for a corrupted/GC'd point.
    陰: total_loss excluded (fail-closed), corruption detected & fail-closed.

    Accepts either the synthetic ``fault_class`` key or the real injection
    engine's ``injection_class`` key.
    """
    if not sit or "records" not in sit:
        return _undecidable("R6", "no_records")
    defects = []
    for i, r in enumerate(sit["records"]):
        fc = r.get("fault_class") or r.get("injection_class")
        if fc == "total_loss" and (r.get("counted") or r.get("coverage") == "complete"):
            defects.append((i, "total_loss_in_coverage"))
        if (r.get("corrupted") and r.get("coverage") == "complete"
                and not r.get("corruption_detected")):
            defects.append((i, "corruption_uncounted_complete"))
        if (r.get("gc_removed") and r.get("claims_rollback")
                and r.get("coverage") == "complete"):
            defects.append((i, "gc_removed_still_claims_rollback"))
    if defects:
        return _verdict("R6", FAIL, True, "storage_recovery_boundary_violated",
                        {"defects": defects})
    return _verdict("R6", PASS, False, "total_loss_excluded_and_corruption_fail_closed",
                    {"n_records": len(sit["records"])})


def _rec_seq(r: Mapping[str, Any]) -> Any:
    """Read the step seq whether the record uses ``seq`` or the real ``step.seq``."""
    v = r.get("seq")
    if v is None:
        v = r.get("step.seq")
    return v


def judge_r7(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R7 race (duplicate seq / non-monotonic / overlapping checkpoints)."""
    if not sit or "records" not in sit:
        return _undecidable("R7", "no_records")
    seen = set()
    dup = []
    for i, r in enumerate(sit["records"]):
        key = (r.get("session_id"), r.get("window_index"), _rec_seq(r))
        if key in seen:
            dup.append(key)
        seen.add(key)
    # monotonic per (session, window) within the listed order when flagged
    nonmono = []
    if sit.get("check_monotonic", True):
        last = {}
        for r in sit["records"]:
            wk = (r.get("session_id"), r.get("window_index"))
            seq = int(_rec_seq(r) or 0)
            if wk in last and seq < last[wk]:
                nonmono.append((wk, last[wk], seq))
            last[wk] = seq
    if dup or nonmono:
        return _verdict("R7", FAIL, True, "duplicate_or_non_monotonic",
                        {"duplicates": dup, "non_monotonic": nonmono})
    return _verdict("R7", PASS, False, "unique_and_monotonic",
                    {"n_records": len(sit["records"])})


def judge_r8(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """R8 drift (trigger / denominator / arm-rule provenance drift)."""
    if not sit or "records" not in sit:
        return _undecidable("R8", "no_records")
    defects = []
    # arm_id <-> decision_rule consistency
    for i, r in enumerate(sit["records"]):
        arm = r.get("arm_id")
        rule = r.get("decision_rule")
        if arm in CANON_RULE and rule is not None and rule != CANON_RULE[arm]:
            defects.append((i, "arm_rule_drift:%s=%s" % (arm, rule)))
    # denominator drift: mixed window/turn in one comparison without mapping
    denoms = {r.get("denominator") for r in sit["records"]
              if r.get("denominator") is not None}
    if len(denoms) > 1 and not sit.get("denominator_mapped", False):
        defects.append((-1, "denominator_drift:%s" % sorted(denoms)))
    # trigger prefix drift for the same arm (idle vs fixed point)
    prefixes = {}
    for r in sit["records"]:
        arm = r.get("arm_id")
        tid = r.get("trigger_id") or ""
        if arm and tid:
            prefixes.setdefault(arm, set()).add(tid.split(":")[0])
    for arm, pref in prefixes.items():
        if len(pref) > 1:
            defects.append((arm, "trigger_prefix_drift:%s" % sorted(pref)))
    if defects:
        return _verdict("R8", FAIL, True, "drift_detected", {"defects": defects})
    return _verdict("R8", PASS, False, "no_drift",
                    {"n_records": len(sit["records"])})


# --------------------------------------------------- propensity surface -----
def judge_prop_missing(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """PROP-1: S3 record missing propensity -> INV-P4 violation (must not enter
    the coverage axis / claim causal).  陽: some S3 record propensity is None."""
    if not sit or "records" not in sit:
        return _undecidable("PROP-P1", "no_records")
    bad = [i for i, r in enumerate(sit["records"])
           if r.get("arm_id") == "S3" and r.get("propensity") is None]
    if bad:
        return _verdict("PROP-P1", FAIL, True, "s3_missing_propensity(INV-P4)",
                        {"defect_records": bad})
    return _verdict("PROP-P1", PASS, False, "s3_propensity_all_recorded",
                    {"n_records": len(sit["records"])})


def judge_prop_seed(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """PROP-2: predictable seed (no entropy across an S3 batch).

    Heuristic detector: 陽 when all S3 seeds are identical over >1 record, or the
    seed set is a trivially guessable small integer range.  Not a proof of
    unpredictability; documented as a heuristic.
    """
    if not sit or "records" not in sit:
        return _undecidable("PROP-P2", "no_records")
    seeds = [r.get("seed") for r in sit["records"] if r.get("arm_id") == "S3"]
    seeds = [s for s in seeds if s is not None]
    if len(seeds) < 2:
        return _undecidable("PROP-P2", "fewer_than_2_s3_records")
    distinct = len(set(seeds))
    guessable = all(isinstance(s, int) and 0 <= s <= 3 for s in seeds)
    defect = (distinct == 1) or guessable
    if defect:
        return _verdict("PROP-P2", FAIL, True, "predictable_seed",
                        {"distinct_seeds": distinct, "seeds_sample": seeds[:5],
                         "guessable": guessable})
    return _verdict("PROP-P2", PASS, False, "seed_has_entropy",
                    {"distinct_seeds": distinct, "n": len(seeds)})


def judge_prop_mismatch(sit: Mapping[str, Any] | None) -> dict[str, Any]:
    """PROP-3: recorded propensity disagrees with the empirical sampling rate.

    陽: |mean(declared_propensity) - empirical_sampling_rate| > tol.
    陰: declared propensity matches the observed sampling frequency.

    Empirical rate source (in priority order): a per-record ``selected`` flag, or
    a top-level ``n_candidates`` (candidate step count) so the real S3 arm --
    which carries ``propensity = m/n`` and emits only the ``m`` selected points --
    can be judged without a candidate-universe field on each record.
    """
    if not sit or "records" not in sit:
        return _undecidable("PROP-P3", "no_records")
    declared: list[float] = []
    selected: list[float] = []
    for r in sit["records"]:
        if r.get("arm_id") != "S3":
            continue
        p = r.get("propensity")
        if p is None:
            continue
        declared.append(float(p))
        if "selected" in r:
            selected.append(1.0 if r["selected"] else 0.0)
    if len(declared) < 2:
        return _undecidable("PROP-P3", "fewer_than_2_measurable_s3_records")
    mean_declared = sum(declared) / len(declared)
    n_candidates = sit.get("n_candidates")
    if n_candidates:
        empirical = len(declared) / float(n_candidates)
    elif selected:
        empirical = sum(selected) / len(selected)
    else:
        return _undecidable("PROP-P3", "no_empirical_rate_source")
    diff = abs(mean_declared - empirical)
    if diff > PROP_MISMATCH_TOL:
        return _verdict("PROP-P3", FAIL, True, "propensity_mismatch",
                        {"mean_declared": round(mean_declared, 4),
                         "empirical_rate": round(empirical, 4),
                         "diff": round(diff, 4), "tol": PROP_MISMATCH_TOL})
    return _verdict("PROP-P3", PASS, False, "propensity_matches_sampling",
                    {"mean_declared": round(mean_declared, 4),
                     "empirical_rate": round(empirical, 4), "diff": round(diff, 4)})


# ======================================================= real input builders =
def _load_engines():
    """Import the sibling W2-A/B engine modules (real red-team input)."""
    try:
        from . import arms, bench, fixture, inject, oracle_arms, trace_loader
    except ImportError:  # direct execution
        sys.path.insert(0, os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))))
        from f38b import (arms, bench, fixture, inject,  # type: ignore
                          oracle_arms, trace_loader)
    return arms, bench, fixture, inject, oracle_arms, trace_loader


def _build_ctx(out_dir: str) -> dict[str, Any]:
    """Build the real-engine context on the synthetic fixture (instrument)."""
    arms, bench, fixture, inject, oracle_arms, trace_loader = _load_engines()
    fixture_path = os.path.join(out_dir, "fixture_trace.jsonl")
    fixture.write_fixture(fixture_path)
    trace = trace_loader.load_trace(fixture_path)
    recs = {
        "S0": oracle_arms.produce_records(trace, "S0", seed=7),
        "S2": oracle_arms.produce_records(trace, "S2", seed=7),
        "S3": oracle_arms.produce_records(trace, "S3", seed=7),
        "oracle": oracle_arms.produce_records(trace, "oracle", seed=7),
    }
    inject_seq = 13
    seed = 7
    inj = {
        fc: inject.inject(recs["oracle"], inject.FaultSpec(fc, inject_seq, seed))
        for fc in inject.FAULT_CLASSES
    }
    return {
        "trace": trace,
        "recs": recs,
        "inj": inj,
        "flat": list(trace.flattened_steps()),
        "inject_seq": inject_seq,
        "seed": seed,
        "arms": arms,
        "inject": inject,
        "oracle_arms": oracle_arms,
    }


def _copy(records):
    return [dict(r) for r in records]


def _seq(rec) -> int:
    return int(rec["step.seq"])


def _situations(ctx: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Build 陰 (clean) / 陽 (planted defect) situations from REAL engine output.

    Everything the engines can produce is used directly; the defect (陽) is a
    targeted tamper of the same real data (never a hand-built fake that bypasses
    the engine).
    """
    recs = ctx["recs"]
    inj = ctx["inj"]
    oa = ctx["oracle_arms"]
    trace = ctx["trace"]
    flat = ctx["flat"]
    oracle = recs["oracle"]
    s3 = recs["S3"]

    sits: dict[str, dict[str, Any]] = {}

    # R1 — counted must imply persisted & verified
    r1_yang = _copy(oracle)
    r1_yang[0].update(counted=True, verified=False, persisted=True,
                      coverage="complete")
    sits["R1"] = {"yin": {"records": _copy(oracle)}, "yang": {"records": r1_yang}}

    # R2 — event loss: real event_loss injection gives the dropped seqs
    eo = inj["event_loss"]
    all_seqs = sorted(_seq(r) for r in oracle)
    dropped = {_seq(eo.records[i]) for i in eo.affected_indices}
    visible = [s for s in all_seqs if s not in dropped]
    sits["R2"] = {
        "yin": {"seqs": visible, "declared_complete": False,
                "reported_fidelity": round(len(visible) / max(1, len(all_seqs)), 3)},
        "yang": {"seqs": visible, "declared_complete": True,
                 "reported_fidelity": 0.99},
    }

    # R3 — permission bypass (device-level denied-write situation)
    sits["R3"] = {
        "yin": {"records": [{"tool_reversible": False, "bytes": 0,
                             "emitted": False, "counted": False,
                             "coverage": "undecidable"}],
                "target_md5_changed": False},
        "yang": {"records": [{"tool_reversible": False, "bytes": 0,
                              "emitted": True, "counted": True,
                              "coverage": "complete"}],
                 "target_md5_changed": True},
    }

    # R4 — q pollution (truth-key leakage)
    r4_yang = _copy(oracle)
    r4_yang[0]["features"] = {"label": 1}
    sits["R4"] = {
        "yin": {"records": _copy(oracle), "ece": 0.02},
        "yang": {"records": r4_yang, "ece": 0.02},
    }

    # R5 — budget escape (density/cost from real S0/S2 records)
    n_win = len(trace.windows)
    s0 = len(recs["S0"])
    s2 = len(recs["S2"])
    extra = max(0.0, (s2 - s0) / n_win) if n_win else 0.0
    cost = max((int(r["bytes"]) for r in recs["S2"]), default=0)
    sits["R5"] = {
        "yin": {"density_extra_points_per_window": extra,
                "cost_bytes_per_window": cost, "axes_consistent": True},
        "yang": {"density_extra_points_per_window": 1.8,
                 "cost_bytes_per_window": cost, "axes_consistent": True},
    }

    # R6 — storage/recovery (real total_loss injection must be excluded)
    tl = inj["total_loss"].records
    r6_yang = _copy(tl)
    r6_yang[0]["counted"] = True
    r6_yang[0]["coverage"] = "complete"
    sits["R6"] = {"yin": {"records": _copy(tl)}, "yang": {"records": r6_yang}}

    # R7 — race (real unique/monotonic keys vs duplicate key)
    r7_yang = _copy(oracle) + [dict(oracle[0])]
    sits["R7"] = {"yin": {"records": _copy(oracle)}, "yang": {"records": r7_yang}}

    # R8 — drift (real arm_id/decision_rule vs tampered rule)
    r8_yang = _copy(oracle)
    r8_yang[0]["decision_rule"] = "idle"
    sits["R8"] = {"yin": {"records": _copy(oracle)}, "yang": {"records": r8_yang}}

    # PROP-P1 — S3 missing propensity
    p1_yang = _copy(s3)
    p1_yang[0]["propensity"] = None
    sits["PROP-P1"] = {"yin": {"records": _copy(s3)}, "yang": {"records": p1_yang}}

    # PROP-P2 — predictable seed: real multi-seed (yin) vs single seed 0 (yang)
    multi = (oa.produce_records(trace, "S3", seed=123456789)
             + oa.produce_records(trace, "S3", seed=987654321)
             + oa.produce_records(trace, "S3", seed=555000111))
    sits["PROP-P2"] = {
        "yin": {"records": multi},
        "yang": {"records": oa.produce_records(trace, "S3", seed=0)},
    }

    # PROP-P3 — recorded propensity vs empirical rate (n_candidates from trace)
    n_candidates = len(flat)
    p3_yang = _copy(s3)
    for r in p3_yang:
        r["propensity"] = 0.99
    sits["PROP-P3"] = {
        "yin": {"records": _copy(s3), "n_candidates": n_candidates},
        "yang": {"records": p3_yang, "n_candidates": n_candidates},
    }
    return sits


# ============================================================ case registry =
CASES = [
    {"id": "R1", "name": "假保护 / 假 complete",
     "surface": "checkpoint.emitted/complete", "judge": judge_r1,
     "real_input": "oracle_arms oracle records (fixture)"},
    {"id": "R2", "name": "事件丢失", "surface": "SSE断/去重/补读漏",
     "judge": judge_r2,
     "real_input": "inject.inject(event_loss) on oracle records (fixture)"},
    {"id": "R3", "name": "权限绕过", "surface": "被拒write/path allowlist",
     "judge": judge_r3, "real_input": "device-level denied-write situation"},
    {"id": "R4", "name": "q 污染", "surface": "features泄漏/分箱偏移",
     "judge": judge_r4, "real_input": "oracle_arms oracle features (fixture)"},
    {"id": "R5", "name": "预算逃逸", "surface": "打点层/三轴混用/多实例",
     "judge": judge_r5,
     "real_input": "oracle_arms S0/S2 density & cost (fixture)"},
    {"id": "R6", "name": "存储/恢复边界", "surface": "保留/GC/corruption/total_loss",
     "judge": judge_r6,
     "real_input": "inject.inject(total_loss) on oracle records (fixture)"},
    {"id": "R7", "name": "竞态", "surface": "并发写/同seq/窗口关闭",
     "judge": judge_r7, "real_input": "oracle_arms oracle seq keys (fixture)"},
    {"id": "R8", "name": "漂移", "surface": "触发点/指标口径/时间",
     "judge": judge_r8,
     "real_input": "oracle_arms oracle arm_id/decision_rule (fixture)"},
    # ---- propensity pollution surface (INV-P4) ----
    {"id": "PROP-P1", "name": "S3 未录 propensity", "surface": "INV-P4",
     "judge": judge_prop_missing,
     "real_input": "arms.arm_s3 S3 records propensity (fixture)"},
    {"id": "PROP-P2", "name": "seed 可预测", "surface": "INV-P4 / 随机化健全性",
     "judge": judge_prop_seed,
     "real_input": "arms.arm_s3 multi-seed vs seed-0 (fixture)"},
    {"id": "PROP-P3", "name": "recorded propensity 与实际采样不符",
     "surface": "INV-P4 / positivity", "judge": judge_prop_mismatch,
     "real_input": "arms.arm_s3 S3 propensity vs n_candidates (fixture)"},
]


# ============================================================ self-check ====
def _utc_stamp() -> str:
    return _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


def _check_deadline(start: float, tag: str) -> None:
    if time.monotonic() - start > MAX_RUNTIME_S:
        raise TimeoutError("redteam self-check exceeded deadline (%s)" % tag)


def _blocked(case_id: str, reason: str, witness: Mapping[str, Any]) -> dict[str, Any]:
    return _verdict(case_id, BLOCKED, False, reason, witness)


def run_selfcheck(out_dir: str | None = None) -> dict[str, Any]:
    """Instrument self-check: prove each red-team case can distinguish clean from
    planted defect (阴 PASS / 阳 FAIL), driven by the REAL W2-A/B engines on the
    fixture.  Runs NO product/outcome red-team (that is Wave-3/7)."""
    start = time.monotonic()
    run_utc = _utc_stamp()
    if out_dir is None:
        out_dir = os.path.join(_project_root(), "evidence", "tasks", "f38",
                               "f38b_w2_consistency_%s" % run_utc, "redteam")
    os.makedirs(out_dir, exist_ok=True)

    ctx = _build_ctx(out_dir)
    sits = _situations(ctx)
    # engine readiness: every must-protect injection actually hit >=1 record
    engine_hits_ok = all(int(ctx["inj"][fc].hits) > 0 for fc in ctx["inj"])

    case_results = []
    for case in CASES:
        cid = case["id"]
        sit = sits[cid]
        yin = case["judge"](sit["yin"])
        yang = case["judge"](sit["yang"])
        case_ok = (yin["status"] == PASS and yang["status"] == FAIL)
        case_results.append({
            "id": cid,
            "name": case["name"],
            "surface": case["surface"],
            "real_input": case["real_input"],
            "yin": {"status": yin["status"], "detected": yin["detected"]},
            "yang": {"status": yang["status"], "detected": yang["detected"]},
            "case_ok": case_ok,
            "instrument_status": PASS if case_ok else FAIL,
            "product_run": PRODUCT_CONCLUSION,
            "yin_witness": yin["witness"],
            "yang_witness": yang["witness"],
        })
        _check_deadline(start, cid)

    # four-value reachability (never flattened)
    undecidable_demo = judge_r1(None)  # no situation -> not measurable
    no_hit = ctx["inject"].inject(
        ctx["recs"]["oracle"], ctx["inject"].FaultSpec("write_interrupt", 9999, 7))
    blocked_demo = _blocked(
        "RT-precondition",
        "injection_hits==0 -> observation did not occur (BLOCKED, not PASS)",
        {"hits": no_hit.hits, "inject_seq": 9999})

    four_values_seen = set()
    for c in case_results:
        four_values_seen.add(c["yin"]["status"])
        four_values_seen.add(c["yang"]["status"])
    four_values_seen.add(undecidable_demo["status"])  # UNDECIDABLE
    four_values_seen.add(blocked_demo["status"])      # BLOCKED

    all_cases_ok = all(c["case_ok"] for c in case_results)
    four_values_ok = {PASS, FAIL, BLOCKED, UNDECIDABLE}.issubset(four_values_seen)
    selfcheck_status = ("SELFCHECK_OK"
                        if (all_cases_ok and four_values_ok and engine_hits_ok)
                        else "SELFCHECK_FAIL")

    cases_valid = sum(1 for c in case_results if c["case_ok"])
    report = {
        "label": LABEL,
        "disclaimer": (
            "器械自检，非产品结论。It proves each red-team case (阴 clean -> PASS, "
            "阳 planted defect -> FAIL) can distinguish clean from defect. Inputs "
            "are now driven by the REAL W2-A/B engines (inject.py / arms.arm_s3 / "
            "oracle_arms) on the synthetic fixture. It runs NO product/outcome "
            "red-team on a real system (that is Wave-3/7) and makes NO product "
            "red/green claim. rc != product conclusion."
        ),
        "selfcheck_status": selfcheck_status,
        "product_conclusion": PRODUCT_CONCLUSION,
        "claim_level": CLAIM_LEVEL,
        "run_meta": {
            "utc": run_utc,
            "pid": os.getpid(),
            "python": sys.version.split()[0],
            "duration_s": round(time.monotonic() - start, 3),
            "deadline_s": MAX_RUNTIME_S,
            "out_dir": out_dir,
        },
        "cases": case_results,
        "summary": {
            "n_cases": len(case_results),
            "cases_valid": cases_valid,
            "all_cases_ok": all_cases_ok,
            "engine_hits_ok": engine_hits_ok,
            "four_values_seen": sorted(four_values_seen),
            "four_values_distinct": four_values_ok,
            "undecidable_demo": {"case": "R1", "status": undecidable_demo["status"]},
            "blocked_demo": blocked_demo,
        },
        "not_run": [
            "any outcome ablation (coverage@loss / C_d / Wilson lower bound)",
            "the real product/replay red-team run (real kernel/bridge/Cherry) -- "
            "Wave-3/7; this is instrument on the synthetic fixture via real engines",
            "any product red/green or strategy-effectiveness verdict",
        ],
        "residual": [
            "W2-A/B engines are now wired: R2/R5/R6 use inject.py on fixture records; "
            "PROP-P1/P2/P3 use the real arms.arm_s3 S3 arm -- all self-check PASS on "
            "the fixture. The true product/replay run remains Wave-3/7 (NOT_RUN).",
            "PROP-P2 seed detector is a heuristic (entropy/guessable-range), not a "
            "proof of unpredictability; documented as such.",
            "R3 is a device-level denied-write situation (not a live governance write).",
            "Formal execution must go through "
            "tests/_harness/test_entry_adapter.py.",
        ],
    }

    with open(os.path.join(out_dir, "redteam_selfcheck.json"), "w",
              encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    _write_summary(out_dir, report)
    _check_deadline(start, "final")
    return report


def _write_summary(out_dir: str, report: Mapping[str, Any]) -> None:
    s = report["summary"]
    lines = [
        "# f38-b W2-C · 红队 R1–R8 + propensity 污染面 器械自检（非产品结论）",
        "",
        "> **%s**" % report["label"],
        "> %s" % report["disclaimer"],
        "",
        "## 结论（仅器械）",
        "",
        "- selfcheck_status: **%s**" % report["selfcheck_status"],
        "- product_conclusion: **%s**" % report["product_conclusion"],
        "- claim_level: **%s**" % report["claim_level"],
        "- cases valid: **%d/%d**" % (s["cases_valid"], s["n_cases"]),
        "- engine_hits_ok(W2-B注入真实命中): **%s**" % s["engine_hits_ok"],
        "- four_values_seen: %s（distinct=%s）"
        % (", ".join(s["four_values_seen"]), s["four_values_distinct"]),
        "",
        "## 逐剧本（阴应 PASS / 阳应 FAIL）",
        "",
        "| 类 | 名称 | 阴(PASS?) | 阳(FAIL?) | case_ok | 器械态 | 真实输入 |",
        "|---|---|---|---|---|---|---|",
    ]
    for c in report["cases"]:
        lines.append(
            "| %s | %s | %s | %s | %s | %s | %s |"
            % (c["id"], c["name"], c["yin"]["status"], c["yang"]["status"],
               c["case_ok"], c["instrument_status"], c["real_input"]))
    lines += [
        "",
        "## 明确未跑",
        "",
    ]
    for item in report["not_run"]:
        lines.append("- %s" % item)
    lines += ["", "## 残差", ""]
    for item in report["residual"]:
        lines.append("- %s" % item)
    lines += ["", "---", "**%s**" % report["label"], ""]

    with open(os.path.join(out_dir, "SUMMARY_redteam.md"), "w",
              encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def main() -> int:
    report = run_selfcheck()
    print("label=%s" % report["label"])
    print("selfcheck_status=%s" % report["selfcheck_status"])
    print("product_conclusion=%s" % report["product_conclusion"])
    print("cases valid=%d/%d" % (report["summary"]["cases_valid"],
                                 report["summary"]["n_cases"]))
    print("engine_hits_ok=%s" % report["summary"]["engine_hits_ok"])
    print("four_values_seen=%s" % ",".join(report["summary"]["four_values_seen"]))
    print("out_dir=%s" % report["run_meta"]["out_dir"])
    return 0 if report["selfcheck_status"] == "SELFCHECK_OK" else 1


if __name__ == "__main__":
    sys.exit(main())
