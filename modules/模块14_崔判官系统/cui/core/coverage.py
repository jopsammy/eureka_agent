"""Three-watermark coverage classification (``cui.core/1.0.0``).

The classification order is fixed by the runtime design (12 §2.5): any
undecidable signal wins, then partial conditions, otherwise complete.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from ..errors import CuiError
from ..types import Coverage

_COVERAGE_ORDER = {"complete": 0, "partial": 1, "undecidable": 2}


def _as_set(value: Iterable[str] | None) -> set[str]:
    return set(value or ())


def _normalize(path: str) -> str:
    return str(path).replace("\\", "/")


def _better(left: Coverage, right: Coverage) -> Coverage:
    return left if _COVERAGE_ORDER[left] <= _COVERAGE_ORDER[right] else right


def _worse(left: Coverage, right: Coverage) -> Coverage:
    return left if _COVERAGE_ORDER[left] >= _COVERAGE_ORDER[right] else right


def classify_coverage(
    q_event: int,
    q_write: int,
    q_effect: int,
    window_end: int,
    dirty: Iterable[str] | None,
    changed: Iterable[str] | None,
    bash_present: bool = False,
    scope_breach: bool = False,
    missing_settle: bool = False,
    unattributed_write: bool = False,
    unsafe_path: bool = False,
) -> Coverage:
    """Classify a checkpoint window exactly as 12 §2.5 prescribes."""

    if scope_breach or unattributed_write or unsafe_path:
        return "undecidable"
    if int(q_event) < int(window_end) or missing_settle or bash_present:
        return "partial"
    if int(q_write) < int(q_effect):
        return "partial"
    if _as_set(dirty) - _as_set(changed):
        return "partial"
    return "complete"


@dataclass
class WatermarkState:
    """Per-runtime watermarks.

    ``q_event`` is the highest durable source sequence.  ``q_write`` and
    ``q_effect`` never move backwards (``CUI-E-307``) and are capped by the
    preceding watermark so the invariant ``q_event >= q_write >= q_effect``
    holds even on an empty workspace.
    """

    q_event: int = 0
    q_write: int = 0
    q_effect: int = 0
    sources: dict[str, int] = field(default_factory=dict)

    def advance_event(self, source: str, source_seq: int) -> int:
        seq = int(source_seq)
        if seq <= 0:
            raise CuiError("CUI-E-100", "source_seq must be >= 1", field="source_seq")
        previous = int(self.sources.get(source, 0))
        if seq < previous:
            raise CuiError(
                "CUI-E-307",
                "watermark regression",
                details={"source": source, "previous": previous, "received": seq},
            )
        self.sources[source] = seq
        self.q_event = max(self.q_event, seq)
        return self.q_event

    def advance_write(self, seq: int) -> int:
        value = int(seq)
        if value < self.q_write:
            raise CuiError(
                "CUI-E-307",
                "q_write regression",
                details={"previous": self.q_write, "received": value},
            )
        self.q_write = min(value, self.q_event)
        return self.q_write

    def advance_effect(self, seq: int) -> int:
        value = int(seq)
        if value < self.q_effect:
            raise CuiError(
                "CUI-E-307",
                "q_effect regression",
                details={"previous": self.q_effect, "received": value},
            )
        self.q_effect = min(value, self.q_write)
        return self.q_effect

    def min_event(self) -> int:
        """Worst-case q_event across sources (12 §11.4.3)."""

        if not self.sources:
            return self.q_event
        return min(self.sources.values())

    def to_dict(self) -> dict[str, Any]:
        return {
            "q_event": self.q_event,
            "q_write": self.q_write,
            "q_effect": self.q_effect,
            "sources": dict(self.sources),
        }


@dataclass(frozen=True)
class CoverageRecord:
    q_event: int
    q_write: int
    q_effect: int
    window_end: int
    dirty: frozenset[str]
    changed: frozenset[str]
    bash_present: bool = False
    scope_breach: bool = False
    missing_settle: bool = False
    unattributed_write: bool = False
    unsafe_path: bool = False
    coverage: Coverage = "undecidable"
    reasons: tuple[str, ...] = ()

    @classmethod
    def build(
        cls,
        q_event: int,
        q_write: int,
        q_effect: int,
        window_end: int,
        dirty: Iterable[str],
        changed: Iterable[str],
        **flags: bool,
    ) -> "CoverageRecord":
        coverage = classify_coverage(
            q_event,
            q_write,
            q_effect,
            window_end,
            dirty,
            changed,
            bash_present=bool(flags.get("bash_present", False)),
            scope_breach=bool(flags.get("scope_breach", False)),
            missing_settle=bool(flags.get("missing_settle", False)),
            unattributed_write=bool(flags.get("unattributed_write", False)),
            unsafe_path=bool(flags.get("unsafe_path", False)),
        )
        reasons = tuple(sorted(name for name, value in flags.items() if value))
        return cls(
            q_event=int(q_event),
            q_write=int(q_write),
            q_effect=int(q_effect),
            window_end=int(window_end),
            dirty=frozenset(_normalize(p) for p in dirty or ()),
            changed=frozenset(_normalize(p) for p in changed or ()),
            bash_present=bool(flags.get("bash_present", False)),
            scope_breach=bool(flags.get("scope_breach", False)),
            missing_settle=bool(flags.get("missing_settle", False)),
            unattributed_write=bool(flags.get("unattributed_write", False)),
            unsafe_path=bool(flags.get("unsafe_path", False)),
            coverage=coverage,
            reasons=reasons,
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "q_event": self.q_event,
            "q_write": self.q_write,
            "q_effect": self.q_effect,
            "window_end": self.window_end,
            "dirty": sorted(self.dirty),
            "changed": sorted(self.changed),
            "coverage": self.coverage,
            "reasons": list(self.reasons),
        }


def combine_coverage(values: Iterable[Coverage]) -> Coverage:
    result: Coverage = "complete"
    for value in values:
        result = _worse(result, value)
    return result


def best_coverage(values: Iterable[Coverage]) -> Coverage:
    result: Coverage = "undecidable"
    for value in values:
        result = _better(result, value)
    return result


def coverage_from_mapping(window: Mapping[str, Any]) -> CoverageRecord:
    return CoverageRecord.build(
        q_event=int(window.get("q_event", 0)),
        q_write=int(window.get("q_write", 0)),
        q_effect=int(window.get("q_effect", 0)),
        window_end=int(window.get("window_end", 0)),
        dirty=window.get("dirty") or (),
        changed=window.get("changed") or (),
        bash_present=bool(window.get("bash_present", False)),
        scope_breach=bool(window.get("scope_breach", False)),
        missing_settle=bool(window.get("missing_settle", False)),
        unattributed_write=bool(window.get("unattributed_write", False)),
        unsafe_path=bool(window.get("unsafe_path", False)),
    )
