#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Bench core: materialise §4 records from arm decisions, validate schema, and
assert the INV-P3 deterministic-replay invariant.

W2 (H3) schema upgrade
----------------------
The frozen §4 record now additionally carries ``arm_id`` / ``decision_rule`` /
``seed`` (``GROUP_CONTRACT §4`` W2 addendum) and supports ``propensity``
pass-through for the randomised arm ``S3`` under **INV-P4**:

  * ``S3`` must record a ``propensity`` in ``(0, 1]``;
  * every non-``S3`` arm must record ``propensity = null`` (never forged);
  * an ``S3`` record missing its propensity is **excluded from the coverage
    axis** (``in_coverage_axis = False``) and must not be used to claim causal.

The skeleton still performs **no** fault injection: ``persisted`` / ``verified``
are wired structurally to ``emitted`` here. ``inject.py`` applies the 6-class
must-protect fault model on a *copy* of these records for instrument self-check
only (never an outcome ablation).
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from . import arms, trace_loader

# The 15 fields frozen by GROUP_CONTRACT §4 (W1 12 + W2 arm_id/decision_rule/seed).
# Missing any one => schema FAIL.
REQUIRED_FIELDS = (
    "window_index",
    "step.seq",
    "decision_event",
    "arm_id",
    "decision_rule",
    "seed",
    "bytes",
    "counted",
    "verified",
    "emitted",
    "coverage",
    "trigger_id",
    "propensity",
    "consent_ref",
    "features",
)

# ``arm_id`` enum frozen by GROUP_CONTRACT §4.
ALLOWED_ARM_IDS = frozenset({"S0", "S1", "S2", "S3", "S4", "S5", "oracle", "random"})

_COVERAGE_VALUES = frozenset({"complete", "partial", "undecidable"})


class RecordSchemaError(RuntimeError):
    """Raised when a materialised record violates the §4 field contract."""


class InvariantError(RuntimeError):
    """Raised when a structural invariant (e.g. counted<=>persisted^verified) fails."""


def coverage_for(counted: bool, emitted: bool) -> str:
    """Structural per-record coverage watermark (not an aggregate product metric).

    This is a pure covering-logic helper: ``counted`` -> complete, else
    ``emitted`` but not counted -> partial, else undecidable.  It exercises all
    three enum values without running any outcome ablation.
    """
    if counted:
        return "complete"
    if emitted:
        return "partial"
    return "undecidable"


def _lookup_step(
    trace: trace_loader.Trace, session_id: str, window_index: int, seq: int
) -> tuple[trace_loader.Window, trace_loader.Step] | tuple[None, None]:
    for w in trace.windows:
        if w.session_id != session_id or w.window_index != window_index:
            continue
        for s in w.steps:
            if s.seq == seq:
                return w, s
    return None, None


def materialize(
    trace: trace_loader.Trace,
    arm: str,
    decisions: Iterable[arms.Decision],
    seed: int = 0,
) -> list[dict[str, Any]]:
    """Turn arm decisions into §4-complete records.

    ``propensity`` is read from the decision and passed through unchanged: the
    randomised arm ``S3`` carries it, every other arm leaves it ``None``.  Any
    attempt to forge a propensity on a non-S3 arm raises (INV-P4).
    """
    if arm not in ALLOWED_ARM_IDS:
        raise RecordSchemaError("unknown arm_id %r" % (arm,))
    decision_rule = arms.decision_rule_for(arm)
    records: list[dict[str, Any]] = []
    for d in decisions:
        w, step = _lookup_step(trace, d.session_id, d.window_index, d.step_seq)
        if w is None:
            # A window_close decision uses last_seq which always exists; tool
            # event decisions anchor on real steps.  A miss means the arm
            # produced an inconsistent decision -> fail closed.
            raise RecordSchemaError(
                "decision references unknown step %s/%d/%d"
                % (d.session_id, d.window_index, d.step_seq)
            )
        emitted = bool(d.emit)
        # Skeleton has no fault injection: persisted/verified mirror emitted.
        # (inject.py mutates copies; it does not re-wire this invariant.)
        persisted = emitted
        verified = emitted
        counted = persisted and verified
        if counted != (persisted and verified):  # defensive; always true here
            raise InvariantError("counted <=> persisted and verified violated")
        coverage = coverage_for(counted, emitted)
        if coverage not in _COVERAGE_VALUES:
            raise RecordSchemaError("invalid coverage %r" % (coverage,))

        # ---- INV-P4 propensity pass-through (never forged) --------------
        propensity = getattr(d, "propensity", None)
        if arm != arms.S3_ARM and propensity is not None:
            raise RecordSchemaError(
                "non-S3 arm %r must not carry propensity (forging rejected)" % (arm,)
            )
        if propensity is not None:
            if not isinstance(propensity, (int, float)) or not (
                0.0 < float(propensity) <= 1.0
            ):
                raise RecordSchemaError(
                    "propensity must be a float in (0,1] for S3, got %r"
                    % (propensity,)
                )
            propensity = float(propensity)
        in_coverage_axis = True
        if arm == arms.S3_ARM and propensity is None:
            # INV-P4: missing propensity => this S3 record is not in the
            # coverage axis and must not be used to claim causal.
            in_coverage_axis = False

        consent_ref = trace.consent_ref if trace.source != "replay-private" else None
        records.append(
            {
                "window_index": w.window_index,
                "step.seq": d.step_seq,
                "decision_event": d.decision_event,
                "arm_id": arm,
                "decision_rule": decision_rule,
                "seed": int(seed),
                "bytes": w.cumulative_bytes_upto(d.step_seq),
                "counted": counted,
                "verified": verified,
                "emitted": emitted,
                "coverage": coverage,
                "trigger_id": d.trigger_id,
                "propensity": propensity,
                "consent_ref": consent_ref,
                "features": dict(step.features),
                # additive provenance (never replaces the 15 required fields)
                "arm": arm,
                "session_id": d.session_id,
                "persisted": persisted,
                "bench_simulated": bool(d.bench_simulated),
                "idealized": bool(d.idealized),
                "sampled": bool(d.sampled),
                "in_coverage_axis": in_coverage_axis,
            }
        )
    return records


def validate_records(records: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
    """Assert every record carries all §4 fields and sane enum / INV-P4 values.

    Returns a witness dict (counts) or raises :class:`RecordSchemaError`.
    """
    count = 0
    in_axis = 0
    for rec in records:
        for field_name in REQUIRED_FIELDS:
            if field_name not in rec:
                raise RecordSchemaError(
                    "record missing required field %r" % (field_name,)
                )
        if rec["decision_event"] not in ("tool_event", "window_close"):
            raise RecordSchemaError(
                "invalid decision_event %r" % (rec["decision_event"],)
            )
        if rec["coverage"] not in _COVERAGE_VALUES:
            raise RecordSchemaError("invalid coverage %r" % (rec["coverage"],))

        arm_id = rec["arm_id"]
        if arm_id not in ALLOWED_ARM_IDS:
            raise RecordSchemaError("invalid arm_id %r" % (arm_id,))
        if not isinstance(rec["decision_rule"], str) or not rec["decision_rule"]:
            raise RecordSchemaError("decision_rule must be a non-empty string")

        propensity = rec["propensity"]
        if arm_id == arms.S3_ARM:
            if propensity is None:
                if rec.get("in_coverage_axis", True) is not False:
                    raise RecordSchemaError(
                        "INV-P4: S3 missing propensity must be excluded from "
                        "the coverage axis (in_coverage_axis=False)"
                    )
            else:
                if not isinstance(propensity, (int, float)) or not (
                    0.0 < float(propensity) <= 1.0
                ):
                    raise RecordSchemaError(
                        "INV-P4: S3 propensity must be in (0,1], got %r"
                        % (propensity,)
                    )
                if rec.get("in_coverage_axis", True) is False:
                    raise RecordSchemaError(
                        "S3 record with a valid propensity must be in the "
                        "coverage axis"
                    )
        else:
            if propensity is not None:
                raise RecordSchemaError(
                    "propensity must be null for non-S3 arm %r (forging rejected)"
                    % (arm_id,)
                )

        count += 1
        if rec.get("in_coverage_axis", True):
            in_axis += 1
    return {
        "records": count,
        "required_fields": list(REQUIRED_FIELDS),
        "in_coverage_axis": in_axis,
    }


def decision_sequence(decisions: Iterable[arms.Decision]) -> list[tuple[Any, ...]]:
    """Canonical, comparable decision sequence (INV-P3)."""
    return [d.key() for d in decisions]


def assert_inv_p3(
    seq_a: list[tuple[Any, ...]], seq_b: list[tuple[Any, ...]], arm: str
) -> None:
    """INV-P3: two runs of the same deterministic arm must be byte-identical."""
    if seq_a != seq_b:
        raise InvariantError(
            "INV-P3 violated for arm %r: decision sequences differ" % (arm,)
        )
