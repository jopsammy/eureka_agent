#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Defect #1 fix: loss *magnitude* metric ``L`` (not existence).

Old metric (``consistency.py::_w16_ind`` / W31) asks only *"within d windows, is
there a strictly-earlier safe point?"* — it throws away the position inside the
window, so "lost 1 write step" and "lost 41 write steps" score identically.

This module measures the recovered loss workload:

    L = crash.seq − nearest_earlier_safe.seq        (same session, write-step units)

with two explicit calibers for the "no earlier safe point" case:

    * ``CALIBER_SESSION_START`` — roll back to session start:
          L = crash.seq − (session_start_seq − 1)   (first step -> L = 1)
    * ``CALIBER_CEILING``       — no safe point means a ceiling loss:
          L = L_CEILING (sentinel, never <= any finite d)

The reported metric is ``P(L <= d)`` — the fraction of crash events whose
recovered loss is at most ``d`` *write steps*. ``d`` is in write steps
(seq units are contiguous per write inside a session; verified on the real
traces), never window-index units.

std-lib only, pure functions, no I/O, no RNG.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Sequence

CALIBER_SESSION_START = "session_start_fallback"
CALIBER_CEILING = "no_safe_point_ceiling"
CALIBERS = (CALIBER_SESSION_START, CALIBER_CEILING)

# Sentinel used only by CALIBER_CEILING. Large enough that it never satisfies
# ``L <= d`` for the d values we evaluate (<= hundreds), and it sorts last.
L_CEILING = 10 ** 9


@dataclass(frozen=True)
class Point:
    """A write-step point: ``(session, window_index, seq)`` plus bytes."""

    session_id: str
    window_index: int
    seq: int
    bytes_logical: int = 0

    def order_key(self) -> tuple[int, int]:
        return (self.window_index, self.seq)


def _is_strictly_earlier(a: Point, b: Point) -> bool:
    """``a`` is strictly earlier than ``b`` in (window, seq) order."""
    return a.order_key() < b.order_key()


def nearest_earlier_safe(crash: Point, safe_points: Iterable[Point]) -> Point | None:
    """Return the nearest earlier safe point (max ``seq`` with seq < crash.seq).

    ``seq`` is contiguous per write inside a session (verified on real traces),
    so maximising ``seq`` == minimising the write-step distance, independent of
    which window the safe point sits in. Only same-session points count.
    """
    best: Point | None = None
    for s in safe_points:
        if s.session_id != crash.session_id:
            continue
        if s.seq >= crash.seq:
            continue
        if not _is_strictly_earlier(s, crash):
            continue
        if best is None or s.seq > best.seq:
            best = s
    return best


def session_start_seq(session_points: Iterable[Point]) -> int | None:
    """The smallest ``seq`` for the session (its first recorded write step)."""
    seqs = [p.seq for p in session_points]
    return min(seqs) if seqs else None


def loss_for_crash(
    crash: Point,
    safe_points: Sequence[Point],
    session_points: Sequence[Point],
    caliber: str = CALIBER_SESSION_START,
) -> int:
    """Compute ``L`` (write steps) for one crash under the given caliber."""
    if caliber not in CALIBERS:
        raise ValueError("unknown caliber %r (expected one of %r)" % (caliber, CALIBERS))
    safe = nearest_earlier_safe(crash, safe_points)
    if safe is not None:
        return int(crash.seq - safe.seq)
    if caliber == CALIBER_CEILING:
        return int(L_CEILING)
    # session-start fallback
    start = session_start_seq(session_points)
    if start is None:
        return int(L_CEILING)
    return int(crash.seq - (start - 1))


def losses_for_crashes(
    crashes: Sequence[Point],
    safe_points: Sequence[Point],
    session_points: Sequence[Point],
    caliber: str = CALIBER_SESSION_START,
) -> list[int]:
    """Compute ``L`` for every crash (order preserved)."""
    return [loss_for_crash(c, safe_points, session_points, caliber) for c in crashes]


def p_loss_le(losses: Sequence[int], d: int) -> float:
    """``P(L <= d)`` = fraction of crash events with loss at most ``d`` write steps."""
    if not losses:
        return 0.0
    return sum(1 for L in losses if L <= d) / float(len(losses))


def count_loss_le(losses: Sequence[int], d: int) -> int:
    return sum(1 for L in losses if L <= d)


def mean_loss(losses: Sequence[int]) -> float:
    if not losses:
        return 0.0
    return sum(losses) / float(len(losses))


def median_loss(losses: Sequence[int]) -> float:
    if not losses:
        return 0.0
    v = sorted(losses)
    n = len(v)
    mid = n // 2
    if n % 2:
        return float(v[mid])
    return (v[mid - 1] + v[mid]) / 2.0


def wilson_lb(k: int, n: int, z: float = 1.959963984540054) -> float:
    """Wilson score lower bound (one-sided 95%); mirrors the bench formula."""
    if n == 0:
        return 0.0
    phat = k / n
    den = 1.0 + z * z / n
    centre = phat + z * z / (2 * n)
    margin = z * ((phat * (1 - phat) + z * z / (4 * n)) / n) ** 0.5
    return max(0.0, (centre - margin) / den)


def summarize_losses(losses: Sequence[int], ds: Sequence[int]) -> dict:
    """Summary block: per-``d`` ``P(L<=d)`` + point/CI + mean/median."""
    return {
        "n_crashes": len(losses),
        "mean_L": round(mean_loss(losses), 4),
        "median_L": round(median_loss(losses), 4),
        "max_L": int(max(losses)) if losses else 0,
        "p_le": {
            int(d): {
                "point": round(p_loss_le(losses, d), 4),
                "k": count_loss_le(losses, d),
                "wilson_lb": round(wilson_lb(count_loss_le(losses, d), len(losses)), 4),
            }
            for d in ds
        },
    }
