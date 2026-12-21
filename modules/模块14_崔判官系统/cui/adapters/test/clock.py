"""Deterministic ClockPort for tests."""

from __future__ import annotations

from datetime import datetime, timezone

from ...errors import CuiError


class FixedClock:
    def __init__(self, *, now: datetime | None = None, monotonic_ns: int = 0) -> None:
        self._now = now or datetime(2026, 1, 1, tzinfo=timezone.utc)
        self._monotonic = int(monotonic_ns)

    def now_utc(self) -> datetime:
        return self._now

    def monotonic_ns(self) -> int:
        return self._monotonic

    def wait(self, deadline_ns: int) -> None:
        if not isinstance(deadline_ns, int):
            raise CuiError("CUI-E-100", "deadline_ns must be an integer")
        if deadline_ns > self._monotonic:
            self._monotonic = int(deadline_ns)

    def advance(self, ns: int) -> None:
        if ns < 0:
            raise CuiError("CUI-E-100", "cannot move the fixed clock backwards")
        self._monotonic += int(ns)

    def set_utc(self, value: datetime) -> None:
        self._now = value
