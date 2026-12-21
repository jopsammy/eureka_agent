#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-D core: objectives, placement strategies, hazard/q builders, regret frontier.

This module is a *thin scientific layer* over the frozen W54 instrument. It does
NOT redefine loss/DP; it imports them verbatim so the comparison runs on the same
apparatus:

  * DP placement + inclusive loss  -> ``v2.w54.instrument`` (frozen)
  * hazard shape generators        -> ``v4.risk_family`` (frozen)

What THIS module adds (the object of study):

Six candidate objective functions over a placement ``C`` (checkpoint boolean
vector of length ``n``) and a crash-step distribution ``p`` (true hazard,
normalised) / belief ``q`` (signal-probability estimate):

  O1 cov   : P(L <= d)              = sum_i p_i * 1[L_i <= d]      (higher better)
  O2 exp   : E[L]                   = sum_i p_i * L_i              (lower  better)
  O3 cvar  : CVaR_0.9(L)            = mean of worst 10% loss draws (lower  better)
  O4 sigw  : sum_i q_i * 1[L_i<=d] / sum_i q_i                     (higher better)
  O5 regret: inf_g [a*(V(g)-V(X))_+ + b*(C(X)-C(g))_+]             (lower  better)
             with V(X)=O1 (true-hazard covered mass), C(X)=density,
                  g in G (oracle Pareto frontier in (V,C))
  O6 efi   : V(X) / C(X)            (coverage per unit density)    (higher better)

Strategies (equal-ish budget k, only *location* differs):
  S-stride : deterministic equal spacing
  S-DP     : q-blind uniform-weight DP            (structure)
  qhat-DP  : DP with noisy estimate qhat           (q-informed)
  oracle   : DP with the true hazard               (upper bound)

Instrument only: no product red/green, no closure. Claim ceiling: model-conditional.
"""

from __future__ import annotations

import hashlib
import os
import sys

import numpy as np

# ---------------------------------------------------------------------------
# path bootstrap (mirror selftest_v4): WORKSPACE = up 6 levels = repo root
# ---------------------------------------------------------------------------
def _bootstrap_workspace() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    ws = os.path.abspath(os.path.join(here, "..", "..", "..", "..", ".."))
    if ws not in sys.path:
        sys.path.insert(0, ws)
    return ws


WORKSPACE = _bootstrap_workspace()

try:  # package import (expected)
    from modules.模块14_崔判官系统.bench.f38b.v2.w54 import instrument as ins  # type: ignore
    from modules.模块14_崔判官系统.bench.f38b.v4 import risk_family  # type: ignore
    IMPORT_MODE = "package"
except Exception:  # noqa: BLE001 - direct-execution fallback
    _b = os.path.dirname(os.path.abspath(__file__))
    _bench = os.path.abspath(os.path.join(_b, ".."))
    for p in (_bench, os.path.join(_bench, "v4"), os.path.join(_bench, "v2")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import instrument as ins  # type: ignore
    import risk_family  # type: ignore
    IMPORT_MODE = "sibling"


# ---------------------------------------------------------------------------
# hazard / belief builders
# ---------------------------------------------------------------------------
def uniform_hazard(n: int) -> np.ndarray:
    """Flat hazard (the 'structure circularity' control regime)."""
    return np.ones(int(n), dtype=float)


def build_hazard(regime: str, n: int, seed: int = 0) -> np.ndarray:
    """Return a positive length-``n`` hazard vector for a named regime.

    regimes:
      * ``uniform`` : all ones (structure is provably optimal under O1).
      * ``spike``   : a random 20% of steps at hazard 5x, rest 1x (CV ~= 0.89).
      * ``cluster`` : 20% of 50 contiguous windows at 5x (contiguous high-risk).
    """
    n = int(n)
    regime = str(regime)
    if regime == "uniform":
        return uniform_hazard(n)
    if regime == "spike":
        return risk_family.spike_hazard(n, f=0.20, r=5.0, seed=seed)
    if regime == "cluster":
        return risk_family.window_cluster_hazard(n, n_windows=50,
                                                 cluster_frac=0.20, r=5.0, seed=seed)
    raise ValueError("unknown hazard regime %r" % (regime,))


def crash_distribution(h: np.ndarray) -> np.ndarray:
    """Normalise a hazard vector to a crash-step probability ``p`` (sums to 1)."""
    h = np.asarray(h, dtype=float)
    s = float(h.sum())
    if s <= 0:
        raise ValueError("hazard sum must be > 0")
    return h / s


def noisy_belief(h: np.ndarray, sigma: float, seed: int = 0) -> np.ndarray:
    """A *miscalibrated* estimate ``qhat`` of the hazard (multiplicative lognormal).

    ``qhat_i = h_i * exp(sigma * z_i)`` with ``z ~ N(0,1)`` (per-step, seeded),
    renormalised so ``sum(qhat) == sum(h)`` (an estimate preserves total mass but
    not the per-step profile). ``sigma`` controls miscalibration; 0 -> perfect.
    """
    h = np.asarray(h, dtype=float)
    n = h.size
    if float(sigma) <= 0.0:
        return h.copy()
    rng = np.random.default_rng(_stable_seed("w72d_belief", n, float(sigma), seed))
    z = rng.standard_normal(n)
    q = h * np.exp(float(sigma) * z)
    # renormalise to the same total mass
    q = q * (float(h.sum()) / float(q.sum()))
    return q


def belief_diagnostics(h: np.ndarray, q: np.ndarray) -> dict:
    """Summarise how far ``q`` is from ``h`` (rank corr + total-variation)."""
    h = np.asarray(h, dtype=float)
    q = np.asarray(q, dtype=float)
    ph = crash_distribution(h)
    pq = crash_distribution(q)
    tvd = 0.5 * float(np.abs(ph - pq).sum())
    # Spearman via rank of the vectors (no scipy): pearson of ranks
    rh = _rankdata(h)
    rq = _rankdata(q)
    if rh.std() > 0 and rq.std() > 0:
        spear = float(np.corrcoef(rh, rq)[0, 1])
    else:
        spear = 1.0
    return {"tvd": tvd, "spearman": spear}


def _rankdata(x: np.ndarray) -> np.ndarray:
    """Average-rank transform (ties share the mean rank)."""
    x = np.asarray(x, dtype=float)
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty(x.size, dtype=float)
    sx = x[order]
    i = 0
    n = x.size
    while i < n:
        j = i
        while j + 1 < n and sx[j + 1] == sx[i]:
            j += 1
        avg = 0.5 * (i + j) + 1.0
        ranks[order[i:j + 1]] = avg
        i = j + 1
    return ranks


def _stable_seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 63)


# ---------------------------------------------------------------------------
# placement strategies (all return a boolean vector of length n)
# ---------------------------------------------------------------------------
def stride_place(n: int, k: int) -> np.ndarray:
    """Deterministic equal spacing using *at most* ``k`` checkpoints.

    stride ``s = ceil(n/k)`` so ``ceil(n/s) <= k`` (never more budget than the
    DP strategies); checkpoints at ``0, s, 2s, ...`` (inclusive convention: a
    checkpoint at ``i`` protects ``i`` itself).
    """
    import math
    n = int(n)
    k = max(1, int(k))
    s = max(1, int(math.ceil(n / float(k))))
    c = np.zeros(n, dtype=bool)
    c[::s] = True
    # guard: never exceed the shared budget
    if int(c.sum()) > k:
        c[:] = False
        c[::max(1, s)] = True
        s2 = s
        while int(c.sum()) > k and s2 < n:
            s2 += 1
            c[:] = False
            c[::s2] = True
    return c


def place(strategy: str, budget: int, d: int, h: np.ndarray, q: np.ndarray) -> np.ndarray:
    """Dispatch a placement strategy. ``h``=true hazard, ``q``=belief (DP uses them)."""
    n = int(np.asarray(h).size)
    budget = max(1, int(budget))
    d = int(d)
    if strategy == "S-stride":
        return stride_place(n, budget)
    if strategy == "S-DP":
        return ins.spacing_place(n, budget, d)
    if strategy == "qhat-DP":
        return ins.dp_place(np.asarray(q, dtype=float), n, budget, d)
    if strategy == "oracle":
        return ins.oracle_place(np.asarray(h, dtype=float), n, budget, d)
    raise ValueError("unknown strategy %r" % (strategy,))


# ---------------------------------------------------------------------------
# E[L]-optimal placement (segment DP) -- supplementary fairness reference
# ---------------------------------------------------------------------------
def elexp_place(weights: np.ndarray, n: int, budget: int) -> np.ndarray:
    """Place <= ``budget`` checkpoints to minimise weighted expected loss ``E[L]``.

    ``E[L] = sum_i w_i * L_i`` (inclusive loss). This is a *different* optimum
    than coverage (O1): coverage saturates at ``d`` and is tail-blind, whereas
    E[L] penalises gap magnitude. Hence the "oracle" for O2 is NOT the coverage
    DP -- this function supplies an O2-appropriate reference so q can be judged
    on its own objective rather than on the coverage-optimal placement.

    Segment DP: sort checkpoints ``c_1<...<c_m``; virtual start ``c_0=-1``.
    Steps ``0..c_1-1`` lose ``i+1``; steps ``c_j..c_{j+1}-1`` lose ``i-c_j``;
    tail ``c_m..n-1`` loses ``i-c_m``. Transition ``dp[j][a]=min_{a'<a}
    dp[j-1][a'] + seg(a',a)`` with ``seg(a,b)=sum_{i=a}^{b-1} w_i(i-a)``.
    """
    w = np.asarray(weights, dtype=float)
    n = int(n)
    budget = max(1, min(int(budget), n))
    if n <= 0:
        return np.zeros(0, dtype=bool)
    # cumulative sums for O(1) segment cost
    S0 = np.concatenate(([0.0], np.cumsum(w)))            # sum w on [0,t)
    S1 = np.concatenate(([0.0], np.cumsum(w * np.arange(n))))  # sum w*i on [0,t)
    idx = np.arange(n, dtype=float)

    def seg(a: int, b: int) -> float:
        # sum_{i=a}^{b-1} w_i (i-a)
        if b <= a:
            return 0.0
        return float((S1[b] - S1[a]) - a * (S0[b] - S0[a]))

    def cov_virtual(b: int) -> float:
        # sum_{i=0}^{b-1} w_i (i+1)
        if b <= 0:
            return 0.0
        return float((S1[b] - S1[0]) + (S0[b] - S0[0]))

    NEG = float("inf")
    # dp_prev[a] = min cost to cover [0..a] with j checkpoints, last at a
    dp_prev = np.full(n, NEG)
    for a in range(n):
        dp_prev[a] = cov_virtual(a)
    par = np.full((min(budget, n) + 1, n), -1, dtype=int)
    # best total for each m (tail added)
    best_total = float("inf")
    best_m, best_a = 1, -1
    for a in range(n):
        t = dp_prev[a] + seg(a, n)
        if t < best_total:
            best_total, best_m, best_a = t, 1, a
    for m in range(2, budget + 1):
        cur = np.full(n, NEG)
        for a in range(m - 1, n):
            # min over a' < a of dp_prev[a'] + seg(a', a)
            if a == 0:
                continue
            ap = np.arange(0, a)
            # seg(ap, a) vectorised
            seg_vals = (S1[a] - S1[ap]) - ap * (S0[a] - S0[ap])
            cand = dp_prev[ap] + seg_vals
            j = int(np.argmin(cand))
            v = float(cand[j])
            if np.isfinite(v):
                cur[a] = v
                par[m][a] = int(ap[j])
        dp_prev = cur
        for a in range(m - 1, n):
            if not np.isfinite(dp_prev[a]):
                continue
            t = dp_prev[a] + seg(a, n)
            if t < best_total:
                best_total, best_m, best_a = t, m, a
    # backtrack
    c = np.zeros(n, dtype=bool)
    m, a = best_m, best_a
    while m >= 1 and a >= 0:
        c[int(a)] = True
        if m == 1:
            break
        a = int(par[m][a])
        m -= 1
    return c



def cvar_worst_tail(losses: np.ndarray, beta: float = 0.9) -> float:
    """CVaR_beta of the loss sample = mean of the worst ``1-beta`` fraction.

    Worst = *largest* loss (more dropped work). Higher = worse tail.
    """
    x = np.asarray(losses, dtype=float)
    if x.size == 0:
        return 0.0
    k = int(np.ceil((1.0 - float(beta)) * x.size))
    k = max(1, min(x.size, k))
    top = np.partition(x, x.size - k)[x.size - k:]
    return float(top.mean())


def frontier_regret(v_x: float, c_x: float, frontier, alpha: float = 1.0,
                    beta: float = 1.0) -> float:
    """O5: inf over oracle frontier ``g=(V,C)`` of the two-sided one-sided penalty."""
    best = float("inf")
    for (v_g, c_g) in frontier:
        pen = alpha * max(0.0, float(v_g) - float(v_x)) + beta * max(0.0, float(c_x) - float(c_g))
        if pen < best:
            best = pen
    return best if np.isfinite(best) else 0.0


def evaluate(c: np.ndarray, h: np.ndarray, q: np.ndarray, d: int,
             crash_idx: np.ndarray, frontier, alpha: float = 1.0,
             beta: float = 1.0) -> dict:
    """Compute all six objectives for one placement ``c``.

    ``crash_idx`` are pre-sampled crash-step indices from ``p`` (true hazard) so
    every strategy is judged on the *same* crash sample (paired comparison).
    """
    c = np.asarray(c, dtype=bool)
    h = np.asarray(h, dtype=float)
    q = np.asarray(q, dtype=float)
    n = h.size
    p = crash_distribution(h)
    d = int(d)

    L = ins.loss_vector(c)                       # inclusive per-step loss
    L_crash = L[crash_idx]                        # loss at the sampled crash steps

    cover_step = (L <= d).astype(float)           # 1[L_i<=d]

    # O1 cov: true-hazard coverage. Empirical (crash sample) + analytic (p-weighted)
    o1_sample = float(np.mean(L_crash <= d)) if L_crash.size else 0.0
    o1_analytic = float((p * cover_step).sum())

    # O2 exp: expected loss under true hazard
    o2 = float(np.mean(L_crash)) if L_crash.size else 0.0

    # O3 cvar: worst-tail average loss
    o3 = cvar_worst_tail(L_crash, beta=0.9)

    # O4 sigw: belief-weighted coverage
    qsum = float(q.sum())
    o4 = float((q * cover_step).sum() / qsum) if qsum > 0 else 0.0

    density = float(c.sum()) / float(n)

    # O5 regret: distance to the oracle (V,C) frontier. V==O1(analytic), C=density
    o5 = frontier_regret(o1_analytic, density, frontier, alpha=alpha, beta=beta)

    # O6 efi: coverage per unit density
    o6 = float(o1_analytic / density) if density > 0 else 0.0

    return {
        "O1_cov": o1_analytic,
        "O1_cov_sample": o1_sample,
        "O2_exp": o2,
        "O3_cvar": o3,
        "O4_sigw": o4,
        "O5_regret": o5,
        "O6_efi": o6,
        "density": density,
        "n_ckpt": int(c.sum()),
        "loss_mean_step": float(L.mean()),
        "loss_max_step": int(L.max()),
    }


# Which direction is "better" for each objective (for ranking).
BETTER = {
    "O1_cov": "higher",
    "O2_exp": "lower",
    "O3_cvar": "lower",
    "O4_sigw": "higher",
    "O5_regret": "lower",
    "O6_efi": "higher",
}


def rank_value(objective: str, row: dict) -> float:
    """Signed value such that *larger is better* (for ranking)."""
    v = float(row[objective])
    return v if BETTER[objective] == "higher" else -v


# ---------------------------------------------------------------------------
# oracle frontier in (V, C): the simulated "God" set used by O5
# ---------------------------------------------------------------------------
def build_frontier(h: np.ndarray, d: int, densities, cache: dict | None = None,
                   cache_key: str = "") -> list:
    """Return oracle (V,C) points across a density sweep (simulated God frontier).

    For each target density ``rho`` an oracle (true-hazard) DP placement is built
    at budget ``round(rho*n)``; its covered probability mass ``V`` (O1 analytic)
    and realised density ``C`` form one frontier point. ``cache`` avoids repeated
    DP work shared with the main run.
    """
    h = np.asarray(h, dtype=float)
    n = h.size
    p = crash_distribution(h)
    pts = []
    for rho in densities:
        k = max(1, int(round(float(rho) * n)))
        key = "oracle:%s:k=%d:d=%d" % (cache_key, k, int(d))
        if cache is not None and key in cache:
            c = cache[key]
        else:
            c = ins.oracle_place(h, n, k, int(d))
            if cache is not None:
                cache[key] = c
        L = ins.loss_vector(c)
        V = float((p * (L <= int(d))).sum())
        C = float(c.sum()) / float(n)
        pts.append((V, C))
    # de-duplicate identical (V,C) and keep as list of tuples
    uniq = sorted(set((round(v, 12), round(c, 12)) for v, c in pts))
    return uniq


__all__ = [
    "WORKSPACE", "IMPORT_MODE",
    "uniform_hazard", "build_hazard", "crash_distribution", "noisy_belief",
    "belief_diagnostics", "stride_place", "place", "elexp_place",
    "cvar_worst_tail", "frontier_regret", "evaluate", "BETTER", "rank_value",
    "build_frontier", "ins", "risk_family",
]
