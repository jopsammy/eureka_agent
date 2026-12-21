# -*- coding: utf-8 -*-
"""W50-b value-weighted loss engine (per GROUP_FREEZE §1 / §2 / §3).

Value functions (per-session normalised so the *mean recorded step value* = 1):
* ``const``  -- ``v(u) = 1`` for every step (reproduces W48 distance loss).
* ``bytes``  -- ``v(u) = bytes_logical(u) / mean_bytes(session)``.
* ``graded`` -- per-session rank tertiles of ``bytes_logical`` (ties broken by
  ``seq`` ascending): rank ``r`` -> grade ``1`` if ``r < n//3``, ``2`` if
  ``r < 2n//3`` else ``3``; then ``v(u) = g(u) / mean_g(session)``.

Value-loss (GROUP_FREEZE §2): a checkpoint on step ``i`` does NOT protect ``i``;
a crash at ``t`` recovers from the nearest *strictly earlier* checkpoint
``s(t)`` or, if none, the virtual session start (``min_seq - 1``)::

    V_lost(t) = sum_{u in (s(t), t]} v(u)        (same session, by seq).

Gap rule (declared modelling choice, required to reproduce W48 for ``const``)
----------------------------------------------------------------------------
The real traces have **seq gaps** (e.g. ``seq = [1, 2, 4]``): a ``seq`` unit
with no recorded ``tool_event`` still counts as one write step in W48's
``L = crash.seq - safe.seq``.  We therefore define ``v`` on **every integer seq
unit** in ``[min_seq, max_seq]``: recorded steps carry their arm value; gap
units carry the neutral value ``1.0`` (== the normalised per-step mean).  With
this rule ``const`` reduces exactly to the W48 seq-distance and ``V_lost`` is
``crash.seq - safe.seq``.  For ``bytes`` / ``graded`` gap units contribute a
neutral step (``1.0``), i.e. a write step with no recorded tool bytes is
treated as an average-value step.

Single-valued only, pure functions (only ``points`` needed -> no I/O).  The DP
forces **exactly C** points (never "<= C, pick fewer").
"""

from __future__ import annotations

from typing import Sequence

NEG = -1e18
VALUE_ARMS = ("const", "bytes", "graded")
_NEUTRAL = 1.0


def _tertile_grades(points: Sequence) -> list[int]:
    """Per-session rank tertiles by ``(bytes_logical asc, seq asc)`` -> 1/2/3."""
    n = len(points)
    order = sorted(range(n), key=lambda i: (points[i].bytes_logical, points[i].seq))
    g = [0] * n
    cut1 = n // 3
    cut2 = (2 * n) // 3
    for r, i in enumerate(order):
        g[i] = 1 if r < cut1 else (2 if r < cut2 else 3)
    return g


class SessionValue:
    """Per-session value engine for one value arm.

    ``points`` are the recorded write steps (``Session.all_points()``); they are
    sorted by ``seq`` internally.  The engine exposes ``vlost(safe_seq,
    crash_seq)`` (value loss between a recorded safe point and a recorded crash)
    and ``v_at(seq)`` (the value of a recorded step, for q-weighted ranking).
    """

    def __init__(self, points: Sequence, arm: str):
        if arm not in VALUE_ARMS:
            raise ValueError("unknown value arm %r (expected %r)" % (arm, VALUE_ARMS))
        self.arm = arm
        pts = sorted(points, key=lambda p: (p.seq, p.window_index))
        self.points = pts
        self.seqs = [int(p.seq) for p in pts]
        self.n = len(pts)
        if self.n == 0:
            self.min_seq = 0
            self.max_seq = -1
            self.units: list[float] = []
            self.cum = [0.0]
            self.step_v: list[float] = []
            self.step_cum: list[float] = []
            return

        self.min_seq = min(self.seqs)
        self.max_seq = max(self.seqs)
        n = self.n

        if arm == "const":
            vals = [1.0] * n
        elif arm == "bytes":
            raw = [float(p.bytes_logical) for p in pts]
            m = (sum(raw) / n) if n else 1.0
            m = m if m > 0 else 1.0
            vals = [b / m for b in raw]
        else:  # graded
            g = _tertile_grades(pts)
            mg = (sum(g) / n) if n else 1.0
            mg = mg if mg > 0 else 1.0
            vals = [gg / mg for gg in g]

        # v on every integer seq unit in [min_seq, max_seq]; gaps -> neutral.
        size = self.max_seq - self.min_seq + 1
        units = [_NEUTRAL] * size
        for i, p in enumerate(pts):
            units[p.seq - self.min_seq] = vals[i]
        self.units = units

        cum = [0.0]
        for u in units:
            cum.append(cum[-1] + u)
        self.cum = cum
        self.step_v = vals
        self.step_cum = [cum[s - self.min_seq + 1] for s in self.seqs]

    # -- value-loss --------------------------------------------------------
    def cum_le(self, x: int) -> float:
        """Sum of unit values for seq in ``[min_seq, x]`` (0 if ``x < min_seq``)."""
        if self.n == 0 or x < self.min_seq:
            return 0.0
        i = min(int(x), self.max_seq) - self.min_seq
        return self.cum[i + 1]

    def vlost(self, safe_seq, crash_seq: int) -> float:
        """``V_lost`` between a recorded safe seq (or ``None`` = session start)."""
        if safe_seq is None:
            return self.cum_le(crash_seq)
        return self.cum_le(crash_seq) - self.cum_le(safe_seq)

    def v_at(self, seq: int) -> float:
        """Value of a recorded step (for q-weighted ranking weights)."""
        return self.units[seq - self.min_seq]


def seq_of_nearest_earlier(sorted_safe_seqs: Sequence[int], crash_seq: int):
    """Largest safe seq strictly ``< crash_seq`` (``None`` if none)."""
    import bisect
    idx = bisect.bisect_left(sorted_safe_seqs, crash_seq) - 1
    if idx < 0:
        return None
    return int(sorted_safe_seqs[idx])


def dp_exact(step_cum: Sequence[float], ew: Sequence[float], n: int, C: int, d: int):
    """Exact-``C`` placement DP maximising ``sum_j ew[j] * 1[V_lost(j) <= d]``.

    ``step_cum[j]`` = cumulative unit value from session start through step ``j``
    (in seq order); ``ew[j]`` = per-step event weight (``1`` for uniform /
    spacing / value-oracle; ``q_j`` for full-oracle).  ``V_lost`` for step ``j``
    under a previous checkpoint at index ``a-1`` is ``step_cum[j] -
    step_cum[a-1]`` (``a == 0`` = virtual session start).  Exactly ``min(C, n)``
    points are placed; returns ``(best_value, sorted_step_indices)``.
    """
    if n == 0:
        return 0.0, []
    ceff = min(int(C), n)
    if ceff <= 0:
        val = sum(float(ew[j]) for j in range(n) if step_cum[j] <= d)
        return float(val), []

    # cov[a][b] = coverage of steps a..b-1 given the last checkpoint at a-1.
    cov = [[0.0] * (n + 1) for _ in range(n + 1)]
    for a in range(n + 1):
        base = 0.0 if a == 0 else step_cum[a - 1]
        run = 0.0
        cov[a][a] = 0.0
        ca = cov[a]
        for b in range(a + 1, n + 1):
            j = b - 1
            if step_cum[j] - base <= d:
                run += float(ew[j])
            ca[b] = run

    f = [[NEG] * (n + 1) for _ in range(ceff + 1)]
    par = [[-1] * (n + 1) for _ in range(ceff + 1)]
    for b in range(1, n + 1):
        f[1][b] = cov[0][b]
    for m in range(2, ceff + 1):
        fm = f[m]
        fmp = f[m - 1]
        pm = par[m]
        for b in range(m, n + 1):
            bv = NEG
            ba = -1
            for a in range(m - 1, b):
                v = fmp[a] + cov[a][b]
                if v > bv:
                    bv = v
                    ba = a
            fm[b] = bv
            pm[b] = ba

    best = NEG
    bestb = -1
    fC = f[ceff]
    covn = [cov[b][n] for b in range(n + 1)]
    for b in range(ceff, n + 1):
        val = fC[b] + covn[b]
        if val > best:
            best = val
            bestb = b

    sel: list[int] = []
    m = ceff
    b = bestb
    while m >= 1:
        sel.append(b - 1)
        if m == 1:
            break
        b = par[m][b]
        m -= 1
    return float(best), sorted(sel)


__all__ = [
    "VALUE_ARMS",
    "SessionValue",
    "seq_of_nearest_earlier",
    "dp_exact",
]
