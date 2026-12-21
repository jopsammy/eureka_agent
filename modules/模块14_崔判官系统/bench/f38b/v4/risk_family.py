#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v4 risk-family generators (W58-A leaf A2 groundwork).

Three hazard shapes over a length-``n`` step axis. Each returns a *positive*,
length-``n``, seed-reproducible ``numpy`` array whose step-level coefficient of
variation

    CV(x) = std(x, ddof=0) / mean(x)

spans the target spectrum ``CV in [0.1, 6]`` when the shape parameters are swept.

Normalisation convention
------------------------
The non-risk ("bulk") portion carries hazard ``1`` (baseline). This makes the
two-point closed form in ``cv_map.cv_two_point`` apply verbatim to ``spike`` and
(equal-size-window) ``cluster`` shapes.

Shapes
------
* ``spike_hazard(n, f, r, seed)``      fraction ``f`` of steps at hazard ``r``,
                                       the rest at ``1``. Deterministic given
                                       ``seed`` (fixed positions).
* ``pareto_tail_hazard(n, alpha, bulk_frac, seed)``
                                       bulk ``= 1``, tail (``bulk_frac`` of the
                                       steps) sampled from ``Pareto(alpha)`` with
                                       scale ``xm = 1`` (support ``[1, inf)``),
                                       so the bulk baseline is already ``1``.
* ``window_cluster_hazard(n, n_windows, cluster_frac, r, seed)``
                                       ``cluster_frac`` of the (contiguous)
                                       windows at hazard ``r``, the rest at ``1``.

Instrument only: no strategy measurement, no product red/green.
Claim ceiling: ``model-conditional``.
"""

from __future__ import annotations

from typing import Any

import numpy as np

__all__ = [
    "cv",
    "spike_hazard",
    "pareto_tail_hazard",
    "window_cluster_hazard",
    "empirical_cv",
    "empirical_cv_spike",
    "empirical_cv_pareto",
    "empirical_cv_cluster",
]

_MIN_SEED = 0


def _as_seed(seed: Any) -> int:
    """Coerce a seed to a non-negative int (``None`` -> 0), so runs stay fixed."""
    if seed is None:
        return _MIN_SEED
    return int(seed)


def cv(x: Any) -> float:
    """Population coefficient of variation ``std/mean`` with ``ddof=0``.

    Raises ``ValueError`` for an empty / non-positive-mean vector (CV undefined).
    """
    arr = np.asarray(x, dtype=float)
    if arr.size == 0:
        raise ValueError("cv(): empty input")
    mean = float(arr.mean())
    if not np.isfinite(mean) or mean <= 0.0:
        raise ValueError("cv(): mean must be finite and > 0 (got %r)" % (mean,))
    std = float(arr.std(ddof=0))
    return std / mean


# --------------------------------------------------------------------------
# shape 1: spike
# --------------------------------------------------------------------------
def spike_hazard(n: int, f: float, r: float, seed: Any = 0) -> np.ndarray:
    """Return an ``n``-vector: a fraction ``f`` of steps at hazard ``r``, rest 1.

    Parameters
    ----------
    n : int           length of the step axis (>= 1).
    f : float         fraction of steps at the spike (0 < f < 1). ``k = round(f*n)``.
    r : float         spike hazard value (> 0; ``r > 1`` is a genuine spike).
    seed : int|None   RNG seed; fixed -> fixed spike positions.

    The realised vector carries exactly ``k`` entries equal to ``r`` and ``n-k``
    equal to ``1``; its CV equals ``cv_map.cv_two_point(k/n, r)`` exactly.
    """
    n = int(n)
    if n < 1:
        raise ValueError("spike_hazard: n must be >= 1 (got %r)" % (n,))
    if not (0.0 < float(f) < 1.0):
        raise ValueError("spike_hazard: f must be in (0,1) (got %r)" % (f,))
    if not (float(r) > 0.0):
        raise ValueError("spike_hazard: r must be > 0 (got %r)" % (r,))

    k = int(round(float(f) * n))
    k = max(0, min(n, k))
    out = np.ones(n, dtype=float)
    if 0 < k < n:
        rng = np.random.default_rng(_as_seed(seed))
        idx = rng.choice(n, size=k, replace=False)
        out[idx] = float(r)
    elif k >= n:
        out[:] = float(r)
    return out


# --------------------------------------------------------------------------
# shape 2: pareto tail
# --------------------------------------------------------------------------
def pareto_tail_hazard(n: int, alpha: float, bulk_frac: float, seed: Any = 0) -> np.ndarray:
    """Return an ``n``-vector: bulk ``= 1``, tail Pareto(``alpha``, xm=1).

    Parameters
    ----------
    n : int            length of the step axis (>= 2).
    alpha : float      Pareto shape (> 0). Finite CV only for ``alpha > 2``.
    bulk_frac : float  fraction of steps sampled from the Pareto tail
                       (0 < bulk_frac < 1); remainder are the ``=1`` bulk.
    seed : int|None    RNG seed; fixed -> fixed tail positions / draws.

    Tail draws use the inverse-CDF ``x = (1 - u) ** (-1/alpha)`` with
    ``u ~ Uniform(0,1)``: support ``[1, inf)``, scale ``xm = 1``, so the bulk
    baseline (``1``) is consistent with the tail's lower edge. Non-finite draws
    (heavy tail underflow) are clipped to a large finite sentinel to keep the
    array well-defined; callers using heavy tails should note this.
    """
    n = int(n)
    if n < 2:
        raise ValueError("pareto_tail_hazard: n must be >= 2 (got %r)" % (n,))
    if not (float(alpha) > 0.0):
        raise ValueError("pareto_tail_hazard: alpha must be > 0 (got %r)" % (alpha,))
    if not (0.0 < float(bulk_frac) < 1.0):
        raise ValueError("pareto_tail_hazard: bulk_frac must be in (0,1) (got %r)" % (bulk_frac,))

    m = int(round(float(bulk_frac) * n))
    m = max(1, min(n - 1, m))
    rng = np.random.default_rng(_as_seed(seed))
    u = rng.random(m)
    # guard the endpoints so the inverse-CDF stays finite
    tiny = np.finfo(float).eps
    u = np.clip(u, tiny, 1.0 - tiny)
    tail = (1.0 - u) ** (-1.0 / float(alpha))
    # clip any accidental inf to a large finite sentinel (keeps arrays well-defined)
    big = 1.0e12
    tail = np.where(np.isfinite(tail), tail, big)
    out = np.ones(n, dtype=float)
    idx = rng.choice(n, size=m, replace=False)
    out[idx] = tail
    return out


# --------------------------------------------------------------------------
# shape 3: window cluster
# --------------------------------------------------------------------------
def window_cluster_hazard(n: int, n_windows: int, cluster_frac: float,
                          r: float, seed: Any = 0) -> np.ndarray:
    """Return an ``n``-vector with ``cluster_frac`` of contiguous windows at ``r``.

    Parameters
    ----------
    n : int            length of the step axis (>= 1).
    n_windows : int    number of contiguous windows (1 <= n_windows <= n).
    cluster_frac : float  fraction of windows set to hazard ``r`` (0 < c < 1).
    r : float          hazard value inside clustered windows (> 0).
    seed : int|None    RNG seed; fixed -> fixed clustered windows.

    Window sizes are as even as possible (first ``n % n_windows`` windows get one
    extra step). ``c = round(cluster_frac * n_windows)`` windows are high.
    """
    n = int(n)
    n_windows = int(n_windows)
    if n_windows < 1 or n_windows > n:
        raise ValueError("window_cluster_hazard: require 1 <= n_windows <= n "
                         "(got n=%r, n_windows=%r)" % (n, n_windows))
    if not (0.0 < float(cluster_frac) < 1.0):
        raise ValueError("window_cluster_hazard: cluster_frac must be in (0,1) "
                         "(got %r)" % (cluster_frac,))
    if not (float(r) > 0.0):
        raise ValueError("window_cluster_hazard: r must be > 0 (got %r)" % (r,))

    base = n // n_windows
    rem = n % n_windows
    sizes = [base + 1 if i < rem else base for i in range(n_windows)]
    c = int(round(float(cluster_frac) * n_windows))
    c = max(0, min(n_windows, c))

    out = np.ones(n, dtype=float)
    if c > 0:
        rng = np.random.default_rng(_as_seed(seed))
        high = set(int(i) for i in rng.choice(n_windows, size=c, replace=False).tolist())
    else:
        high = set()
    pos = 0
    for i, size in enumerate(sizes):
        if i in high:
            out[pos:pos + size] = float(r)
        pos += size
    return out


# --------------------------------------------------------------------------
# empirical convenience wrappers
# --------------------------------------------------------------------------
def empirical_cv(x: Any) -> float:
    """Alias of :func:`cv` (kept for explicit naming at call sites)."""
    return cv(x)


def empirical_cv_spike(n: int, f: float, r: float, seed: Any = 0) -> float:
    return cv(spike_hazard(n, f, r, seed))


def empirical_cv_pareto(n: int, alpha: float, bulk_frac: float, seed: Any = 0) -> float:
    return cv(pareto_tail_hazard(n, alpha, bulk_frac, seed))


def empirical_cv_cluster(n: int, n_windows: int, cluster_frac: float,
                         r: float, seed: Any = 0) -> float:
    return cv(window_cluster_hazard(n, n_windows, cluster_frac, r, seed))
