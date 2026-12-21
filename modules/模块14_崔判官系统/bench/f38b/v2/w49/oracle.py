#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W49 leaf 1 — exact ``oracle`` placement ceilings (pure math, no I/O).

Question
--------
At the *same* checkpoint budget ``C = sum_w min(k, |w|)`` as uniform-k, how much
can a placement that knows the true per-step hazard ``h_i`` improve
``P(L <= d)``?  The answer is an *upper bound* on what any q-hat (or any other
observable-only placement) can achieve.

Model (identical to W48 / W49 group contract)
---------------------------------------------
Per session, steps are ordered by real ``seq`` (not assumed contiguous).  A
checkpoint placed on step ``i`` does **not** protect step ``i``; a crash on step
``i`` is recovered from the nearest *strictly earlier* checkpoint
``seq_prev``; if none exists, from the virtual session start
``seq_0 = min(seq) - 1``.  Loss ``L = seq_i - seq_prev`` (write-step units).

The expected event-level guarantee is

    P(L <= d) = sum_i h_i * 1[seq_i - seq_prev(i) <= d] / sum_i h_i

and the oracle maximises the numerator over all placements of ``<= C`` points.
Segments ``(c_{t-1}, c_t]`` are governed by ``c_{t-1}`` (``c_0 = 0`` = virtual
start), which makes the objective exactly separable and solvable by DP.

DP
--
``f[1][b]      = cov(0, b)``
``f[m][b]      = max_{a<b} ( f[m-1][a] + cov(a, b) )``
``exactly(m)   = max_b ( f[m][b] + tail_cov(b) )``
``oracle       = max_{m=0..min(C,N)} exactly(m)``

``cov(a, b) = sum_{i=a+1..b} h_i * 1[seq_i - seq_a <= d]`` (``seq_0 = start-1``).

``E[L]`` ceiling uses the same DP with ``cov(a,b) = sum h_i * (seq_i - seq_a)``
and minimisation over exactly ``min(C, N)`` points.

Optimality self-證
------------------
:func:`brute_best_p` / :func:`brute_best_el` enumerate every subset of size
``<= C`` (small ``N``) and compute coverage directly (nearest-earlier, no DP).
:func:`crosscheck` runs DP vs brute force on real and synthetic small instances
and records the max absolute difference.

std-lib only.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Iterable, Sequence

NEG_INF = -1e18
MATCH_EPS = 1e-12


# ---------------------------------------------------------------------------
# Session view
# ---------------------------------------------------------------------------


@dataclass
class SessionView:
    """Ordered per-session arrays used by every oracle routine."""

    session_id: str
    feats: list
    seqs: list[int]
    hs: list[float]
    seq0: int
    windows: list[list[int]]  # 0-based indices per working window, seq-ordered

    @property
    def n(self) -> int:
        return len(self.seqs)

    @property
    def sum_h(self) -> float:
        return float(sum(self.hs))


def build_view(sess, tier: str, hazard_fn) -> SessionView | None:
    """Build a :class:`SessionView` from a ``trace_source.Session``."""
    feats = sorted(sess.features(), key=lambda f: (f.seq, f.window_index))
    if not feats:
        return None
    seqs = [int(f.seq) for f in feats]
    hs = [float(hazard_fn(f, tier)) for f in feats]
    seq0 = min(seqs) - 1
    by_win: dict[int, list[int]] = {}
    for i, f in enumerate(feats):
        by_win.setdefault(f.window_index, []).append(i)
    windows = [sorted(v) for _, v in sorted(by_win.items())]
    return SessionView(sess.session_id, feats, seqs, hs, seq0, windows)


def uniform_budget(view: SessionView, k: int) -> int:
    """Exact checkpoint count emitted by ``place_uniform(feats, k, *)``."""
    return sum(min(k, len(w)) for w in view.windows)


# ---------------------------------------------------------------------------
# direct coverage (nearest-earlier, no DP)
# ---------------------------------------------------------------------------


def _nearest_earlier_seq(seqs: Sequence[int], seq0: int, selected: Sequence[int], i: int) -> int:
    prev = seq0
    for j in selected:
        if j < i and seqs[j] > prev:
            prev = seqs[j]
    return prev


def coverage_value(seqs: Sequence[int], hs: Sequence[float], seq0: int,
                   selected: Iterable[int], d: int) -> float:
    """``sum_i h_i * 1[seq_i - seq_prev(i) <= d]`` for a concrete index set."""
    sel = sorted(set(int(x) for x in selected))
    total = 0.0
    for i in range(len(seqs)):
        if seqs[i] - _nearest_earlier_seq(seqs, seq0, sel, i) <= d:
            total += hs[i]
    return total


def loss_value(seqs: Sequence[int], hs: Sequence[float], seq0: int,
               selected: Iterable[int]) -> float:
    """``sum_i h_i * (seq_i - seq_prev(i))`` for a concrete index set."""
    sel = sorted(set(int(x) for x in selected))
    total = 0.0
    for i in range(len(seqs)):
        total += hs[i] * (seqs[i] - _nearest_earlier_seq(seqs, seq0, sel, i))
    return total


# ---------------------------------------------------------------------------
# DP — P(L <= d) ceiling
# ---------------------------------------------------------------------------


def _cov_p(seqs, hs, seq0, a: int, b: int, d: int) -> float:
    sa = seq0 if a == 0 else seqs[a - 1]
    s = 0.0
    for i in range(a + 1, b + 1):
        if seqs[i - 1] - sa <= d:
            s += hs[i - 1]
    return s


def oracle_p_dp(view: SessionView, C: int, d: int) -> tuple[float, list[int]]:
    """Exact max coverage value and one optimal index set (``<= C`` points)."""
    seqs, hs, seq0, N = view.seqs, view.hs, view.seq0, view.n
    if N == 0:
        return 0.0, []
    ceff = min(int(C), N)
    cov0 = [0.0] * (N + 1)
    for b in range(1, N + 1):
        cov0[b] = _cov_p(seqs, hs, seq0, 0, b, d)
    tail = [0.0] * (N + 1)
    for a in range(0, N + 1):
        tail[a] = _cov_p(seqs, hs, seq0, a, N, d)

    best = cov0[N]
    best_sel: list[int] = []
    if ceff >= 1:
        f: list = [None] * (ceff + 1)
        par: list = [None] * (ceff + 1)
        f[1] = [None] + cov0[1:]
        par[1] = [None] * (N + 1)
        for m in range(2, ceff + 1):
            fm = [None] * (N + 1)
            pm = [None] * (N + 1)
            for b in range(m, N + 1):
                bv = NEG_INF
                ba = None
                for a in range(m - 1, b):
                    v = f[m - 1][a] + _cov_p(seqs, hs, seq0, a, b, d)
                    if v > bv:
                        bv = v
                        ba = a
                fm[b] = bv
                pm[b] = ba
            f[m] = fm
            par[m] = pm
        for m in range(1, ceff + 1):
            for b in range(m, N + 1):
                v = f[m][b] + tail[b]
                if v > best:
                    best = v
                    sel: list[int] = []
                    mm, bb = m, b
                    while mm >= 1:
                        sel.append(bb - 1)
                        if mm == 1:
                            break
                        bb = par[mm][bb]
                        mm -= 1
                    best_sel = sorted(sel)
    return float(best), best_sel


# ---------------------------------------------------------------------------
# DP — E[L] ceiling (lower bound on expected loss)
# ---------------------------------------------------------------------------


def _cov_l(seqs, hs, seq0, a: int, b: int) -> float:
    sa = seq0 if a == 0 else seqs[a - 1]
    s = 0.0
    for i in range(a + 1, b + 1):
        s += hs[i - 1] * (seqs[i - 1] - sa)
    return s


def oracle_el_dp(view: SessionView, C: int) -> tuple[float, list[int]]:
    """Exact minimum expected loss with exactly ``min(C, N)`` points."""
    seqs, hs, seq0, N = view.seqs, view.hs, view.seq0, view.n
    if N == 0:
        return 0.0, []
    ceff = min(int(C), N)
    cov0 = [0.0] * (N + 1)
    for b in range(1, N + 1):
        cov0[b] = _cov_l(seqs, hs, seq0, 0, b)
    tail = [0.0] * (N + 1)
    for a in range(0, N + 1):
        tail[a] = _cov_l(seqs, hs, seq0, a, N)

    if ceff == 0:
        return float(cov0[N]), []

    f: list = [None] * (ceff + 1)
    par: list = [None] * (ceff + 1)
    f[1] = [None] + cov0[1:]
    par[1] = [None] * (N + 1)
    for m in range(2, ceff + 1):
        fm = [None] * (N + 1)
        pm = [None] * (N + 1)
        for b in range(m, N + 1):
            bv = float("inf")
            ba = None
            for a in range(m - 1, b):
                v = f[m - 1][a] + _cov_l(seqs, hs, seq0, a, b)
                if v < bv:
                    bv = v
                    ba = a
            fm[b] = bv
            pm[b] = ba
        f[m] = fm
        par[m] = pm

    best = float("inf")
    best_sel: list[int] = []
    m = ceff
    for b in range(m, N + 1):
        v = f[m][b] + tail[b]
        if v < best:
            best = v
            sel: list[int] = []
            mm, bb = m, b
            while mm >= 1:
                sel.append(bb - 1)
                if mm == 1:
                    break
                bb = par[mm][bb]
                mm -= 1
            best_sel = sorted(sel)
    return float(best), best_sel


# ---------------------------------------------------------------------------
# brute force (independent optimality cross-check)
# ---------------------------------------------------------------------------


def brute_best_p(view: SessionView, C: int, d: int) -> tuple[float, list[int]]:
    """Enumerate every subset of size ``<= C`` and take the best coverage."""
    ceff = min(int(C), view.n)
    best = -1.0
    best_sel: list[int] = []
    for r in range(0, ceff + 1):
        for comb in itertools.combinations(range(view.n), r):
            v = coverage_value(view.seqs, view.hs, view.seq0, comb, d)
            if v > best or (v == best and len(comb) < len(best_sel)):
                best = v
                best_sel = list(comb)
    return float(best), best_sel


def brute_best_el(view: SessionView, C: int) -> tuple[float, list[int]]:
    """Enumerate every subset of size ``<= C`` and take the minimum loss sum."""
    ceff = min(int(C), view.n)
    best = float("inf")
    best_sel: list[int] = []
    for r in range(0, ceff + 1):
        for comb in itertools.combinations(range(view.n), r):
            v = loss_value(view.seqs, view.hs, view.seq0, comb)
            if v < best:
                best = v
                best_sel = list(comb)
    return float(best), best_sel


# ---------------------------------------------------------------------------
# exact uniform-placement expectation (all k-subsets per window, equally likely)
# ---------------------------------------------------------------------------


def enumerate_uniform_placements(windows: Sequence[Sequence[int]], k: int):
    """Yield every index set ``place_uniform`` can emit (equally likely)."""
    choices = [list(itertools.combinations(w, min(int(k), len(w)))) for w in windows]
    for combo in itertools.product(*choices):
        yield [i for c in combo for i in c]


def uniform_p_exact(view: SessionView, k: int, d: int) -> float:
    """Exact ``E_placement[P(L<=d)]`` over ``place_uniform``'s outcome law."""
    tot = 0.0
    cnt = 0
    for sel in enumerate_uniform_placements(view.windows, k):
        tot += coverage_value(view.seqs, view.hs, view.seq0, sel, d)
        cnt += 1
    if cnt == 0 or view.sum_h <= 0.0:
        return 0.0
    return (tot / float(cnt)) / view.sum_h


def uniform_el_exact(view: SessionView, k: int) -> float:
    """Exact ``E_placement[E[L]]`` over ``place_uniform``'s outcome law."""
    tot = 0.0
    cnt = 0
    for sel in enumerate_uniform_placements(view.windows, k):
        tot += loss_value(view.seqs, view.hs, view.seq0, sel)
        cnt += 1
    if cnt == 0 or view.sum_h <= 0.0:
        return 0.0
    return (tot / float(cnt)) / view.sum_h


# ---------------------------------------------------------------------------
# aggregate helpers
# ---------------------------------------------------------------------------


def aggregate_p(cov_values: Sequence[float], sums_h: Sequence[float]) -> float:
    den = float(sum(sums_h))
    return (float(sum(cov_values)) / den) if den > 0 else 0.0


def crosscheck(views: Sequence[SessionView], C_choices: Sequence[int],
               ds: Sequence[int], max_n: int = 12) -> dict:
    """DP vs brute force on the provided (small) views; per-case max diff."""
    cases = []
    max_diff_p = 0.0
    max_diff_el = 0.0
    all_match = True
    for view in views:
        if view is None or view.n > max_n:
            continue
        for C in C_choices:
            if C > 3:
                continue
            for d in ds:
                dp_v, dp_sel = oracle_p_dp(view, C, d)
                bf_v, bf_sel = brute_best_p(view, C, d)
                diff_p = abs(dp_v - bf_v)
                max_diff_p = max(max_diff_p, diff_p)
                ok_p = (round(dp_v, 12) == round(bf_v, 12)) and (
                    round(coverage_value(view.seqs, view.hs, view.seq0, dp_sel, d), 12)
                    == round(dp_v, 12)
                )
                el_v, el_sel = oracle_el_dp(view, C)
                bfe_v, bfe_sel = brute_best_el(view, C)
                diff_el = abs(el_v - bfe_v)
                max_diff_el = max(max_diff_el, diff_el)
                ok_el = (round(el_v, 12) == round(bfe_v, 12)) and (
                    round(loss_value(view.seqs, view.hs, view.seq0, el_sel), 12)
                    == round(el_v, 12)
                )
                all_match = all_match and ok_p and ok_el
                cases.append({
                    "session": view.session_id, "n": view.n, "C": int(C), "d": int(d),
                    "dp_p": dp_v, "brute_p": bf_v, "diff_p": diff_p,
                    "dp_sel": dp_sel, "brute_sel": bf_sel, "ok_p": ok_p,
                    "dp_el": el_v, "brute_el": bfe_v, "diff_el": diff_el,
                    "dp_el_sel": el_sel, "brute_el_sel": bfe_sel, "ok_el": ok_el,
                })
    return {
        "n_cases": len(cases),
        "max_abs_diff_p": max_diff_p,
        "max_abs_diff_el": max_diff_el,
        "tolerance": MATCH_EPS,
        "all_match": bool(all_match),
        "cases": cases,
    }


def synthetic_view(session_id: str, seqs: Sequence[int], hs: Sequence[float],
                   windows: Sequence[Sequence[int]]) -> SessionView:
    """Build a :class:`SessionView` without a real trace (for RED/GREEN)."""
    fs = list(seqs)
    return SessionView(session_id, [], [int(s) for s in fs], [float(h) for h in hs],
                       min(fs) - 1 if fs else 0, [list(w) for w in windows])


def flat_instance(n_per_window: int = 5, n_windows: int = 2, h: float = 0.3) -> SessionView:
    """A noiseless iid flat-hazard session (the RED/GREEN negative control)."""
    n = n_per_window * n_windows
    seqs = list(range(1, n + 1))
    hs = [float(h)] * n
    windows = [list(range(w * n_per_window, (w + 1) * n_per_window))
               for w in range(n_windows)]
    return synthetic_view("flat", seqs, hs, windows)
