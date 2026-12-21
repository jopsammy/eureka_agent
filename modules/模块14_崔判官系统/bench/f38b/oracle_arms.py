#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Oracle-positive / random-negative control arms + S3 propensity pass-through.

This module assembles the three *control* constructions of ``GROUP_CONTRACT §5``
on top of the pure decision functions in :mod:`arms`, and materialises their §4
records via :mod:`bench`:

  * **oracle (positive control)**  — idealised full density (a decision at every
    step) plus a guaranteed pre-fault safe point. Marked ``idealized``.
  * **random (negative control)**  — same density as S2, seeded uniform sample.
    ``propensity = null`` (it is a bench negative control, **not** the
    randomised S3 arm).
  * **S3 (randomised arm)**        — same density as S2, seeded sample carrying
    ``propensity = m/n`` in (0, 1] (INV-P4, H3 authorised).

Instrument-only.  ``control_design`` checks the *construction* properties (full
density / matched density / propensity presence).  It deliberately does **not**
compute ``coverage@loss`` or any "oracle > random/S0" effect: that hard
criterion is a Wave-3 execution item run through the unique entry adapter.
"""

from __future__ import annotations

from typing import Any

from . import arms, bench, trace_loader


def fault_point(
    fault_class: str, inject_seq: int, seed: int = 0
) -> arms.FaultPoint:
    """Build the frozen pairing key component ``(fault_class, inject_seq, seed)``."""
    return arms.FaultPoint(
        fault_class=fault_class, inject_seq=int(inject_seq), seed=int(seed)
    )


def oracle_positive(
    trace: trace_loader.Trace, fp: arms.FaultPoint | None = None
) -> list[arms.Decision]:
    """Positive control decisions (idealised full density + pre-fault safe point)."""
    return arms.arm_oracle(trace, fault_point=fp)


def random_negative(
    trace: trace_loader.Trace,
    seed: int = 0,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> list[arms.Decision]:
    """Negative control decisions (S2-matched density, ``propensity=None``)."""
    return arms.arm_random(trace, k=k, b_bytes=b_bytes, seed=seed)


def s3_randomized(
    trace: trace_loader.Trace,
    seed: int = 0,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> list[arms.Decision]:
    """S3 randomised decisions (S2-matched density, real ``propensity``)."""
    return arms.arm_s3(trace, k=k, b_bytes=b_bytes, seed=seed)


def produce_records(
    trace: trace_loader.Trace,
    arm: str,
    seed: int = 0,
    fp: arms.FaultPoint | None = None,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> list[dict[str, Any]]:
    """Dispatch ``arm`` and materialise §4-complete records.

    The propensity carried by S3 decisions is passed through unchanged by
    :func:`bench.materialize`; every other arm keeps ``propensity=None``.
    """
    decisions = arms.decide(
        arm, trace, seed=seed, fault_point=fp, k=k, b_bytes=b_bytes
    )
    return bench.materialize(trace, arm, decisions, seed=seed)


def arm_structure(
    trace: trace_loader.Trace,
    arm: str,
    seed: int = 0,
    fp: arms.FaultPoint | None = None,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> dict[str, Any]:
    """Structural counts for one arm (instrument only, no effect verdict)."""
    decisions = arms.decide(
        arm, trace, seed=seed, fault_point=fp, k=k, b_bytes=b_bytes
    )
    records = bench.materialize(trace, arm, decisions, seed=seed)
    propensities = [
        r["propensity"] for r in records if r["propensity"] is not None
    ]
    return {
        "arm_id": arm,
        "decision_rule": arms.decision_rule_for(arm),
        "decisions": len(decisions),
        "records": len(records),
        "emitted": sum(1 for r in records if r["emitted"]),
        "counted": sum(1 for r in records if r["counted"]),
        "partial": sum(1 for r in records if r["coverage"] == "partial"),
        "in_coverage_axis": sum(
            1 for r in records if r.get("in_coverage_axis", True)
        ),
        "propensity_non_null": len(propensities),
        "propensity_ok": all(0.0 < float(p) <= 1.0 for p in propensities),
    }


def control_design(
    trace: trace_loader.Trace,
    inject_seq: int,
    seed: int = 0,
    k: int = arms.DEFAULT_K,
    b_bytes: int = arms.DEFAULT_B,
) -> dict[str, Any]:
    """Check the *construction* of the controls (no outcome, no effect claim).

    Properties checked:

    * ``oracle`` is full density (a decision at every step);
    * ``oracle`` includes a pre-fault safe point when a prior step exists;
    * ``random`` has the same decision count as ``S2`` and ``propensity=null``;
    * ``S3`` has the same decision count as ``S2`` and a real ``propensity``.

    This is **not** the ``oracle > random/S0`` effect test (Wave-3 only).
    """
    fp = fault_point("crash", inject_seq, seed)
    oracle_decisions = oracle_positive(trace, fp)
    oracle_records = bench.materialize(trace, "oracle", oracle_decisions, seed=seed)
    random_structure = arm_structure(
        trace, "random", seed=seed, fp=fp, k=k, b_bytes=b_bytes
    )
    s3_structure = arm_structure(
        trace, "S3", seed=seed, fp=fp, k=k, b_bytes=b_bytes
    )
    s2_structure = arm_structure(
        trace, "S2", seed=seed, fp=fp, k=k, b_bytes=b_bytes
    )

    all_steps = {(w.session_id, w.window_index, s.seq) for w, s in trace.flattened_steps()}
    oracle_steps = {
        (r["session_id"], r["window_index"], int(r["step.seq"]))
        for r in oracle_records
    }
    full_density = oracle_steps == all_steps and len(all_steps) > 0
    pre_fault_present = any(
        d.trigger_id.startswith("oracle:pre-fault:") for d in oracle_decisions
    )
    has_prior_step = any(int(s.seq) < int(inject_seq) for _, s in trace.flattened_steps())
    pre_fault_ok = pre_fault_present if has_prior_step else True

    random_matched = random_structure["decisions"] == s2_structure["decisions"]
    s3_matched = s3_structure["decisions"] == s2_structure["decisions"]
    random_prop_null = random_structure["propensity_non_null"] == 0
    s3_prop_present = (
        s3_structure["propensity_non_null"] == s3_structure["records"] > 0
        and s3_structure["propensity_ok"]
    )

    ok = bool(
        full_density
        and pre_fault_ok
        and random_matched
        and s3_matched
        and random_prop_null
        and s3_prop_present
    )
    return {
        "ok": ok,
        "oracle": {
            "decisions": len(oracle_decisions),
            "records": len(oracle_records),
            "full_density": full_density,
            "pre_fault_present": pre_fault_present,
        },
        "random": random_structure,
        "s3": s3_structure,
        "s2": s2_structure,
        "checks": {
            "full_density": full_density,
            "pre_fault_ok": pre_fault_ok,
            "random_density_matches_s2": random_matched,
            "s3_density_matches_s2": s3_matched,
            "random_propensity_null": random_prop_null,
            "s3_propensity_present": s3_prop_present,
        },
        "not_run": [
            "coverage@loss / C_d / Wilson lower bound",
            "oracle > random/S0 effect (Wave-3 execution item)",
            "density / cost / recovery thresholds",
        ],
        "product_conclusion": "NOT_RUN",
    }


def assert_control_design(*args: Any, **kwargs: Any) -> dict[str, Any]:
    """Raise when the control construction is mis-wired; return the witness."""
    witness = control_design(*args, **kwargs)
    if not witness["ok"]:
        raise AssertionError(
            "control construction mis-wired: %r" % (witness["checks"],)
        )
    return witness
