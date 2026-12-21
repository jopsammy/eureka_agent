"""Five mandatory timepoints (Geass start/end, Homura start/end, GN-004 start).

I-G7: the mandatory set may never be reduced (CUI-E-407).  Missing a timepoint
degrades the aggregate coverage to ``partial`` but never removes it.
"""

from __future__ import annotations

from typing import Any, Mapping

from cui_contract import (
    FIVE_TIMEPOINTS,
    MANDATORY_CHECKPOINTS_BASELINE,
    TURN_START_TIMEPOINT,
    CuiError,
    validate_theta,
)
from cui_host import reject_mandatory_reduction

from .util import now_iso

COVERAGE_ORDER = {"complete": 0, "partial": 1, "undecidable": 2}


def _worse(left: str, right: str) -> str:
    return left if COVERAGE_ORDER.get(left, 2) >= COVERAGE_ORDER.get(right, 2) else right


class FiveTimepointRegistry:
    def __init__(self, baseline: frozenset[str] = MANDATORY_CHECKPOINTS_BASELINE) -> None:
        self.baseline = frozenset(baseline)
        self._records: dict[str, list[dict[str, Any]]] = {tp: [] for tp in FIVE_TIMEPOINTS}
        #: W87: human turn-start fixed points — co-equal with the five, but additive
        #: and explicitly NOT part of the mandatory baseline (never reduces it).
        self._turn_starts: list[dict[str, Any]] = []

    @property
    def mandatory(self) -> frozenset[str]:
        return frozenset(self.baseline)

    def record(
        self,
        timepoint: str,
        agent: str | None = None,
        coverage: str = "complete",
        seq: int | None = None,
        trigger: str | None = None,
    ) -> dict[str, Any]:
        if timepoint not in FIVE_TIMEPOINTS:
            raise CuiError("CUI-E-100", "unknown five-timepoint", field="timepoint", details={"timepoint": timepoint})
        if coverage not in COVERAGE_ORDER:
            raise CuiError("CUI-E-100", "invalid coverage", field="coverage")
        effective = coverage
        if agent is None and coverage == "complete":
            effective = "partial"
        rec = {
            "timepoint": timepoint,
            "agent": agent,
            "coverage": effective,
            "seq": seq,
            "trigger": trigger,
            "ts": now_iso(),
            "mandatory": True,
        }
        self._records[timepoint].append(rec)
        return rec

    def count(self, timepoint: str | None = None) -> int:
        if timepoint is None:
            return sum(len(v) for v in self._records.values())
        return len(self._records.get(timepoint, []))

    def record_turn_start(
        self,
        agent: str | None = None,
        coverage: str = "complete",
        seq: int | None = None,
        trigger: str | None = None,
        message_id: str | None = None,
    ) -> dict[str, Any]:
        """Record a human-initiated turn-start fixed point (W87, append-only).

        Co-equal with the five timepoints but deliberately *not* one of them: it
        never appears in :data:`FIVE_TIMEPOINTS` nor in the mandatory baseline, so
        the mandatory set is never reduced (I-G7). ``pre_exec=True`` conveys that
        the point is taken at prompt admission (before the turn's work).
        """

        if coverage not in COVERAGE_ORDER:
            raise CuiError("CUI-E-100", "invalid coverage", field="coverage")
        rec = {
            "timepoint": TURN_START_TIMEPOINT,
            "agent": agent,
            "coverage": coverage,
            "seq": seq,
            "trigger": trigger,
            "message_id": message_id,
            "pre_exec": True,
            "ts": now_iso(),
            "mandatory": False,
        }
        self._turn_starts.append(rec)
        return rec

    def turn_start_count(self) -> int:
        return len(self._turn_starts)

    def turn_starts(self) -> list[dict[str, Any]]:
        return [dict(rec) for rec in self._turn_starts]

    def distinct_seen(self) -> frozenset[str]:
        return frozenset(tp for tp, recs in self._records.items() if recs)

    def missing(self) -> list[str]:
        return [tp for tp in FIVE_TIMEPOINTS if not self._records.get(tp)]

    def assert_not_reduced(self, requested: Mapping[str, Any] | Any) -> dict[str, Any]:
        return reject_mandatory_reduction(requested, self.baseline)

    def validate_theta(self, theta: Mapping[str, Any]) -> dict[str, Any]:
        return validate_theta(theta, self.baseline)

    def status(self) -> dict[str, Any]:
        entries: dict[str, Any] = {}
        overall = "complete"
        for tp in FIVE_TIMEPOINTS:
            recs = self._records.get(tp, [])
            if not recs:
                entries[tp] = {"seen": False, "count": 0, "last_ts": None, "coverage": "partial"}
                overall = _worse(overall, "partial")
                continue
            last = recs[-1]
            coverage = last["coverage"]
            for rec in recs:
                coverage = _worse(coverage, rec["coverage"])
            entries[tp] = {
                "seen": True,
                "count": len(recs),
                "last_ts": last["ts"],
                "last_agent": last["agent"],
                "coverage": coverage,
            }
            overall = _worse(overall, coverage)
        return {
            "mandatory": list(FIVE_TIMEPOINTS),
            "mandatory_count": len(FIVE_TIMEPOINTS),
            "seen_count": len(self.distinct_seen()),
            "missing": self.missing(),
            "coverage": overall,
            "timepoints": entries,
            # W87: additive, co-equal turn-start fixed points (not mandatory).
            "turn_start": {
                "seen": bool(self._turn_starts),
                "count": len(self._turn_starts),
                "last_ts": self._turn_starts[-1]["ts"] if self._turn_starts else None,
                "mandatory": False,
            },
        }

    def summary(self) -> dict[str, Any]:
        status = self.status()
        return {
            "mandatory": status["mandatory"],
            "mandatory_count": status["mandatory_count"],
            "seen_count": status["seen_count"],
            "missing": status["missing"],
            "coverage": status["coverage"],
            "turn_start_count": self.turn_start_count(),
        }
