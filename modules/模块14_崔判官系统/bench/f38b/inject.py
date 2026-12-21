#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""6-class must-protect fault-injection **engine** (instrument only).

This module encodes the frozen fault taxonomy of ``GROUP_CONTRACT §6`` and
applies a deterministic, reproducible fault model to a *copy* of the §4 records
produced by :mod:`bench`.  It is an **instrument**: it proves "the injection
actually happened" (hit count > 0) and that the taxonomy is wired correctly. It
runs **no outcome ablation**: it computes no ``coverage@loss``, no density /
cost verdict, no strategy-effect claim.

Frozen taxonomy (``GROUP_CONTRACT §6``)
--------------------------------------
=============== ========================= ==================================
class           bucketing                 handling rule
=============== ========================= ==================================
crash           must-protect              in coverage numerator
write_interrupt must-protect              in coverage numerator
storage_window  must-protect              in coverage numerator
silent_corruption must-protect            in coverage numerator (verify fails)
event_loss      must-protect (honest)     in coverage numerator; honest partial
total_loss      single fail-closed        **NOT** in coverage numerator;
                                          ``A_d = C_d = 0``; PASS = report failure
=============== ========================= ==================================

Pairing key = ``(fault_class, inject_seq, seed)`` (same trace / seed / fault
point).  Effects are applied on observable ``step.seq`` points only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from . import arms

FAULT_CLASSES = (
    "crash",
    "write_interrupt",
    "storage_window",
    "silent_corruption",
    "event_loss",
    "total_loss",
)

# The five must-protect classes (total_loss is single fail-closed, not counted).
MUST_PROTECT = frozenset(FAULT_CLASSES) - {"total_loss"}


class InjectionError(RuntimeError):
    """Raised when the injection engine is asked to apply an unknown class."""


class InjectionInvariantError(RuntimeError):
    """Raised when injection breaks the counted<=>persisted^verified invariant."""


@dataclass(frozen=True)
class FaultSpec:
    """A deterministic fault-point triple (the pairing key component)."""

    fault_class: str
    inject_seq: int
    seed: int = 0


def _norm_spec(spec: Any) -> FaultSpec:
    """Accept a :class:`FaultSpec` or :class:`arms.FaultPoint` (duck-typed)."""
    try:
        fault_class = str(spec.fault_class)
        inject_seq = int(spec.inject_seq)
        seed = int(getattr(spec, "seed", 0))
    except AttributeError as exc:  # pragma: no cover - defensive
        raise InjectionError("fault spec missing fields: %r" % (exc,))
    if fault_class not in FAULT_CLASSES:
        raise InjectionError(
            "unknown fault_class %r (expected one of %r)" % (fault_class, FAULT_CLASSES)
        )
    return FaultSpec(fault_class=fault_class, inject_seq=inject_seq, seed=seed)


@dataclass
class InjectionOutcome:
    """Result of one injection (instrument self-check, not an outcome)."""

    fault_class: str
    inject_seq: int
    seed: int
    hits: int
    affected_indices: list[int] = field(default_factory=list)
    target_window_keys: list[tuple[str, int]] = field(default_factory=list)
    recovered_to_seq: int | None = None
    records: list[dict[str, Any]] = field(default_factory=list)
    classification: dict[str, Any] = field(default_factory=dict)
    physical: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "fault_class": self.fault_class,
            "inject_seq": self.inject_seq,
            "seed": self.seed,
            "hits": self.hits,
            "affected_count": len(self.affected_indices),
            "affected_indices": list(self.affected_indices),
            "target_window_keys": [list(k) for k in self.target_window_keys],
            "recovered_to_seq": self.recovered_to_seq,
            "classification": dict(self.classification),
            "physical": dict(self.physical),
            "product_conclusion": "NOT_RUN",
        }


def _classification(fault_class: str) -> dict[str, Any]:
    """Frozen taxonomy flags for one fault class."""
    return {
        "must_protect": fault_class in MUST_PROTECT,
        "in_coverage_numerator": fault_class != "total_loss",
        "fail_closed": fault_class == "total_loss",
        "honest_partial": fault_class == "event_loss",
        "coverage_bucket": (
            "fail_closed"
            if fault_class == "total_loss"
            else ("partial" if fault_class == "event_loss" else "affected")
        ),
        # total_loss PASS = honestly report failure (never a recovery claim).
        "fail_reported": fault_class == "total_loss",
        # Classes where a "complete" claim could be a false protection.
        "false_protection_risk": fault_class in ("silent_corruption", "event_loss"),
    }


def _kill(
    rec: dict[str, Any],
    *,
    persisted: bool,
    verified: bool,
    emitted: bool,
    coverage: str,
    fault_class: str,
) -> None:
    rec["persisted"] = persisted
    rec["verified"] = verified
    rec["emitted"] = emitted
    rec["counted"] = bool(persisted and verified)
    rec["coverage"] = coverage
    rec["injection_class"] = fault_class
    if fault_class == "total_loss":
        rec["coverage_axis_excluded"] = True


def inject(records: Iterable[Mapping[str, Any]], spec: Any) -> InjectionOutcome:
    """Apply one deterministic fault model to a copy of ``records``.

    Returns an :class:`InjectionOutcome`; the original ``records`` are not
    mutated.  ``hits`` is the number of records physically affected by the
    injection (instrument self-check: must be > 0 for a valid inject point).
    """
    norm = _norm_spec(spec)
    fault_class = norm.fault_class
    out_records: list[dict[str, Any]] = [dict(r) for r in records]

    targets = [
        i
        for i, rec in enumerate(out_records)
        if _seq(rec) == norm.inject_seq
    ]
    if not targets:
        # Sparse arms may have no decision exactly at the fault seq.  Anchor the
        # fault to the nearest *following* observable point in that arm so the
        # injection still occurs (a crash at seq N affects the next checkpoint).
        following = [
            i for i, rec in enumerate(out_records) if _seq(rec) >= norm.inject_seq
        ]
        if following:
            min_seq = min(_seq(out_records[i]) for i in following)
            targets = [i for i in following if _seq(out_records[i]) == min_seq]
    window_keys = _window_keys(out_records, targets)
    recovered_to: int | None = None

    if not targets:
        # Fault is after every observable point of this arm -> not observed.
        return _finish(
            norm, out_records, [], window_keys, recovered_to, affected_any=False
        )

    if fault_class == "crash":
        target_sessions = {_session(out_records[i]) for i in targets}
        affected = [
            i
            for i, rec in enumerate(out_records)
            if _session(rec) in target_sessions and _seq(rec) >= norm.inject_seq
        ]
        pre = [
            _seq(rec)
            for rec in out_records
            if _seq(rec) < norm.inject_seq and bool(rec.get("counted"))
        ]
        recovered_to = max(pre) if pre else None
        for i in affected:
            _kill(
                out_records[i],
                persisted=False,
                verified=False,
                emitted=bool(out_records[i].get("emitted")),
                coverage="undecidable",
                fault_class=fault_class,
            )
    elif fault_class == "write_interrupt":
        affected = list(targets)
        for i in affected:
            _kill(
                out_records[i],
                persisted=False,
                verified=False,
                emitted=False,
                coverage="undecidable",
                fault_class=fault_class,
            )
    elif fault_class == "storage_window":
        affected = [
            i for i, rec in enumerate(out_records) if _window_key(rec) in window_keys
        ]
        for i in affected:
            _kill(
                out_records[i],
                persisted=False,
                verified=False,
                emitted=bool(out_records[i].get("emitted")),
                coverage="undecidable",
                fault_class=fault_class,
            )
    elif fault_class == "silent_corruption":
        affected = list(targets)
        for i in affected:
            rec = out_records[i]
            # Content tampered -> verify fails -> not a safe point.  The record
            # stays emitted (so a naive "complete" claim would be a false
            # protection) but is not counted.
            rec["verified"] = False
            rec["counted"] = False
            rec["coverage"] = "partial"
            rec["injection_class"] = fault_class
    elif fault_class == "event_loss":
        affected = list(targets)
        for i in affected:
            rec = out_records[i]
            # The event is completely dropped -> checkpoint invisible -> the
            # rollback can only be honestly PARTIAL (never "fully recovered").
            rec["emitted"] = False
            rec["verified"] = False
            rec["counted"] = False
            rec["coverage"] = "partial"
            rec["injection_class"] = fault_class
            rec["honest_partial"] = True
    else:  # total_loss
        affected = list(range(len(out_records)))
        for i in affected:
            _kill(
                out_records[i],
                persisted=False,
                verified=False,
                emitted=False,
                coverage="undecidable",
                fault_class=fault_class,
            )
    return _finish(
        norm, out_records, affected, window_keys, recovered_to, affected_any=True
    )


def _finish(
    norm: FaultSpec,
    out_records: list[dict[str, Any]],
    affected: list[int],
    window_keys: list[tuple[str, int]],
    recovered_to: int | None,
    *,
    affected_any: bool,
) -> InjectionOutcome:
    _assert_counted_invariant(out_records)
    physical = {
        "persisted_false": sum(1 for i in affected if not out_records[i]["persisted"]),
        "verified_false": sum(1 for i in affected if not out_records[i]["verified"]),
        "emitted_false": sum(1 for i in affected if not out_records[i]["emitted"]),
        "counted_false": sum(1 for i in affected if not out_records[i]["counted"]),
    }
    return InjectionOutcome(
        fault_class=norm.fault_class,
        inject_seq=norm.inject_seq,
        seed=norm.seed,
        hits=len(affected) if affected_any else 0,
        affected_indices=sorted(affected),
        target_window_keys=window_keys,
        recovered_to_seq=recovered_to,
        records=out_records,
        classification=_classification(norm.fault_class),
        physical=physical,
    )


def _seq(rec: Mapping[str, Any]) -> int:
    return int(rec["step.seq"])


def _window_key(rec: Mapping[str, Any]) -> tuple[str, int]:
    return (str(rec.get("session_id", "unknown")), int(rec.get("window_index", -1)))


def _session(rec: Mapping[str, Any]) -> str:
    return str(rec.get("session_id", "unknown"))


def _window_keys(
    records: list[dict[str, Any]], targets: list[int]
) -> list[tuple[str, int]]:
    keys: list[tuple[str, int]] = []
    for i in targets:
        key = _window_key(records[i])
        if key not in keys:
            keys.append(key)
    return keys


def _assert_counted_invariant(records: list[dict[str, Any]]) -> None:
    for rec in records:
        if bool(rec["counted"]) != (
            bool(rec["persisted"]) and bool(rec["verified"])
        ):
            raise InjectionInvariantError(
                "counted <=> persisted and verified violated after injection at "
                "seq=%r" % (rec.get("step.seq"),)
            )


def assert_injection_occurred(outcome: InjectionOutcome) -> None:
    """Instrument self-check: the injection must have hit >=1 record."""
    if outcome.hits <= 0:
        raise InjectionInvariantError(
            "injection at seq=%r (class=%r) hit 0 records -> observation did not "
            "occur (UNDECIDABLE, not PASS)"
            % (outcome.inject_seq, outcome.fault_class)
        )


def taxonomy() -> dict[str, Any]:
    """Return the frozen fault taxonomy flags for all six classes."""
    return {fc: _classification(fc) for fc in FAULT_CLASSES}


def assert_taxonomy() -> None:
    """Assert the frozen §6 bucketing is wired correctly (red-green-able)."""
    tax = taxonomy()
    assert tax["total_loss"]["in_coverage_numerator"] is False, (
        "total_loss must NOT enter the coverage numerator"
    )
    assert tax["total_loss"]["fail_closed"] is True, "total_loss must be fail-closed"
    assert tax["total_loss"]["must_protect"] is False, (
        "total_loss is single fail-closed, not a must-protect coverage class"
    )
    assert tax["event_loss"]["honest_partial"] is True, (
        "event_loss must be judged as honest partial"
    )
    assert tax["event_loss"]["coverage_bucket"] == "partial"
    for fc in MUST_PROTECT:
        assert tax[fc]["in_coverage_numerator"] is True, (
            "%s is a must-protect class and must enter the coverage numerator" % fc
        )
        assert tax[fc]["must_protect"] is True
        assert tax[fc]["fail_closed"] is False


def run_injection_selfcheck(
    records: Iterable[Mapping[str, Any]], inject_seq: int = 13, seed: int = 7
) -> dict[str, Any]:
    """Instrument self-check over all six fault classes (no outcome).

    Proves (a) each class actually hit >=1 record, (b) the taxonomy flags are
    correct, and (c) the counted invariant holds after injection.
    """
    records = list(records)
    cases: dict[str, Any] = {}
    all_hit = True
    for fc in FAULT_CLASSES:
        outcome = inject(records, FaultSpec(fc, inject_seq, seed))
        occurred = outcome.hits > 0
        all_hit = all_hit and occurred
        cases[fc] = {
            "hits": outcome.hits,
            "occurred": occurred,
            "recovered_to_seq": outcome.recovered_to_seq,
            "classification": outcome.classification,
            "physical": outcome.physical,
        }
    try:
        assert_taxonomy()
        taxonomy_ok = True
    except AssertionError as exc:  # pragma: no cover - defensive
        taxonomy_ok = False
        cases["_taxonomy_error"] = str(exc)
    return {
        "inject_seq": inject_seq,
        "seed": seed,
        "classes": list(FAULT_CLASSES),
        "cases": cases,
        "injection_hits_gt0_all": all_hit,
        "taxonomy_ok": taxonomy_ok,
        "ok": bool(all_hit and taxonomy_ok),
        "product_conclusion": "NOT_RUN",
    }
