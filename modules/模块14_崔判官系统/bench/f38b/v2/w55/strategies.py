# -*- coding: utf-8 -*-
"""W55 shared placement primitives (group baseline, read-only for leaves).

Only the pieces *not* already in the W54 instrument live here:
  * ``uniform_even_place`` — deterministic equal spacing (the "等间距" variant);
  * thin wrappers named for the four W55 candidates.

Everything else (jitter = iid Bernoulli, q_tilt = risk-proportional iid,
X_hazard = cumulative-risk trigger, oracle = hazard-weighted DP) is reused from
``w54.instrument`` unchanged.
"""

from __future__ import annotations

import numpy as np

from ..w54 import instrument as ins


def uniform_stride_place(n: int, s: int) -> np.ndarray:
    """Deterministic equal spacing with integer stride ``s`` ("等间距").

    Checkpoints at ``0, s, 2s, ...``; max loss under the inclusive convention is
    ``s-1``.  Hence ``s = d+1`` is the 100%-protection line, whose finite-``n``
    density is ``ceil(n/(d+1))/n`` (equals ``1/(d+1)`` when ``d+1 | n``).
    Below the line (``s > d+1``) the protected fraction is ``(d+1)/s`` on a flat
    hazard, and the only slack is the integer stride step.
    """
    n = int(n)
    s = int(s)
    c = np.zeros(n, dtype=bool)
    if s <= 1:
        c[:] = True
        return c
    c[::s] = True
    return c


def jitter_place(p: float, n: int, R: int, seed: int) -> np.ndarray:
    """iid Bernoulli placement at per-step probability ``p`` ("抖动均匀")."""
    return ins.bernoulli_place_many(np.full(int(n), float(p)), int(n), int(R), int(seed))


def qtilt_place(q: np.ndarray, density: float, n: int, R: int, seed: int,
                gamma: float = 1.0) -> np.ndarray:
    """Risk-tilted iid placement ``p_t ∝ q_t`` at mean density."""
    pv = ins.qtilt_p(q, float(density), float(gamma))
    return ins.bernoulli_place_many(pv, int(n), int(R), int(seed))


def xhazard_place(q: np.ndarray, theta: float) -> np.ndarray:
    """Deterministic cumulative-risk trigger (X_hazard)."""
    return ins.threshold_place(np.asarray(q, dtype=float), float(theta))


def oracle_place(haz: np.ndarray, n: int, k: int, d: int) -> np.ndarray:
    """Hazard-aware DP placement (knows the true hazard); uses <= k points."""
    return ins.oracle_place(np.asarray(haz, dtype=float), int(n), int(k), int(d))


def spacing_blind_place(n: int, k: int, d: int) -> np.ndarray:
    """q-blind structural DP placement (uniform weights); uses <= k points."""
    return ins.spacing_place(int(n), int(k), int(d))


__all__ = [
    "uniform_stride_place", "jitter_place", "qtilt_place", "xhazard_place",
    "oracle_place", "spacing_blind_place",
]
