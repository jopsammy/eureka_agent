"""SystemClock — concrete ``ClockPort`` backed by the host clock."""

from __future__ import annotations

import time
from datetime import datetime, timezone

from .errors import CuiError


class SystemClock:
    """UTC wall clock plus a monotonic counter.

    The wall clock is for display/audit only; ordering must use ``seq`` or
    ``monotonic_ns`` (12 §3.3).  ``wait`` performs a single bounded sleep.
    """

    def now_utc(self) -> datetime:
        return datetime.now(timezone.utc)

    def monotonic_ns(self) -> int:
        return time.monotonic_ns()

    def wait(self, deadline_ns: int) -> None:
        if not isinstance(deadline_ns, int):
            raise CuiError("CUI-E-100", "deadline_ns must be an integer")
        remaining = deadline_ns - self.monotonic_ns()
        if remaining > 0:
            time.sleep(remaining / 1_000_000_000)
