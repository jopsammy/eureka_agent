# -*- coding: utf-8 -*-
"""Lightweight built-in signal audit (W84, closes W78 A2 residual).

Why this exists
---------------
The v2 producer records one ``S2_exit_nonzero`` per non-zero exit and one
``S6_public_deny`` per public deny, but historically had **no independent
auditor** checking "error frames observed" vs "error signals recorded".  A2 of
the W78 red-team therefore relied on harness-level comparison: had an internal
path silently dropped an error frame, the product would not notice.

This module adds a small, dependency-free auditor that the producer feeds on
every tool frame.  It is intentionally *narrow* about what it can prove.

Honesty boundary (must stay explicit)
-------------------------------------
* ``received_error_frames`` counts only frames the producer **actually saw**
  and that require an error signal (non-zero exit or public deny).
* ``recorded_error_signals`` counts the ``S2`` / ``S6`` signals emitted from
  those frames.
* ``suppressed = received - recorded`` is therefore an **internal accounting**
  gap.  It can only surface a frame that the producer observed but failed to
  convert into a signal.
* A frame silently dropped **before** it reached the producer is unobservable
  here.  That upstream loss remains an external residual (W78 A2); this audit
  does not and cannot claim otherwise.

The sequence audit is likewise internal: signal ``seq`` values are assigned
monotonically per session by the producer, so a non-contiguous / duplicate
sequence indicates an emission bug (not an upstream drop).

Claim ceiling ``model-conditional`` (f38-b W84).
"""

from __future__ import annotations

SIGNAL_AUDIT_VERSION = "cui.signal-audit/1.0.0"

#: Signals that are bound 1:1 to an error frame (``S2`` / ``S6``).  ``dur_anom``
#: and ``deny_retry`` are derived signals and are deliberately excluded from the
#: suppression accounting.
ERROR_SIGNALS = frozenset({"S2_exit_nonzero", "S6_public_deny"})


class SignalAudit:
    """Per-session counter/sequence auditor for the v2 signal emitters."""

    __slots__ = (
        "received_error_frames",
        "recorded_error_signals",
        "by_type",
        "signal_seq_gaps",
        "duplicate_signal_ids",
        "_last_seq",
        "_seen_ids",
    )

    def __init__(self) -> None:
        self.received_error_frames = 0
        self.recorded_error_signals = 0
        self.by_type: dict[str, int] = {}
        self.signal_seq_gaps = 0
        self.duplicate_signal_ids = 0
        self._last_seq: int | None = None
        self._seen_ids: set[str] = set()

    # -- observation side ------------------------------------------------
    def observe_error_frame(self) -> None:
        """Call once per tool frame that *requires* an error signal."""

        self.received_error_frames += 1

    # -- emission side ---------------------------------------------------
    def record(self, signal_type: str, *, seq: int | None = None,
               signal_id: str | None = None) -> None:
        """Call once per emitted ``f1_v2_signal`` note."""

        self.by_type[signal_type] = self.by_type.get(signal_type, 0) + 1
        if signal_type in ERROR_SIGNALS:
            self.recorded_error_signals += 1
        if seq is not None:
            value = int(seq)
            if self._last_seq is not None and value != self._last_seq + 1:
                self.signal_seq_gaps += 1
            if self._last_seq is None or value > self._last_seq:
                self._last_seq = value
        if signal_id is not None:
            text = str(signal_id)
            if text in self._seen_ids:
                self.duplicate_signal_ids += 1
            else:
                self._seen_ids.add(text)

    # -- verdict ---------------------------------------------------------
    @property
    def suppressed(self) -> int:
        gap = self.received_error_frames - self.recorded_error_signals
        return gap if gap > 0 else 0

    def clean(self) -> bool:
        return (
            self.suppressed == 0
            and self.signal_seq_gaps == 0
            and self.duplicate_signal_ids == 0
        )

    def snapshot(self) -> dict:
        return {
            "version": SIGNAL_AUDIT_VERSION,
            "received_error_frames": self.received_error_frames,
            "recorded_error_signals": self.recorded_error_signals,
            "suppressed": self.suppressed,
            "signal_seq_gaps": self.signal_seq_gaps,
            "duplicate_signal_ids": self.duplicate_signal_ids,
            "by_type": dict(self.by_type),
            "clean": self.clean(),
        }


__all__ = ["SIGNAL_AUDIT_VERSION", "ERROR_SIGNALS", "SignalAudit"]
