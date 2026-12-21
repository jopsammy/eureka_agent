#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shape-parameter -> CV mapping table for the v4 risk family (W58-A leaf A2).

All formulas are recomputable in closed form; the target-CV feasibility table is
built by *solving* the closed form and then re-checking the empirical CV of the
materialised generator array (so the table proves the spectrum, not just a
formula).

Closed forms
------------
Two-point model (fraction ``f`` of steps at hazard ``r``, rest at baseline ``1``):

    m   = 1 + f * (r - 1)
    CV  = sqrt( ((1 - f) + f * r**2 - m**2) / m**2 )
        = sqrt( f * (1 - f) * (r - 1)**2 / m**2 )

For a fixed ``r`` the CV is unimodal in ``f`` with its maximum at ``f* = 1/(r+1)``.

Pareto tail (scale ``xm = 1``, shape ``alpha``), finite only for ``alpha > 2``:

    CV = 1 / sqrt( alpha * (alpha - 2) )

Window cluster (equal-size windows, ``cluster_frac`` of windows at ``r``):
the step-level CV is the same two-point model with ``f = cluster_frac``.

Instrument only: no strategy measurement, no product red/green.
Claim ceiling: ``model-conditional``.
"""

from __future__ import annotations

import math
from typing import Any

try:  # package import (``from ...v4 import cv_map``)
    from . import risk_family
except ImportError:  # direct execution / sibling import
    import risk_family  # type: ignore

__all__ = [
    "cv_two_point",
    "cv_max_over_f",
    "cv_pareto",
    "cv_cluster",
    "solve_spike_f_for_cv",
    "build_cv_target_table",
]

_EPS = 1.0e-12


def cv_two_point(f: float, r: float) -> float:
    """Closed-form CV of the two-point model (fraction ``f`` at ``r``, rest 1)."""
    f = float(f)
    r = float(r)
    if not (0.0 < f < 1.0):
        raise ValueError("cv_two_point: f must be in (0,1) (got %r)" % (f,))
    if not (r > 0.0):
        raise ValueError("cv_two_point: r must be > 0 (got %r)" % (r,))
    m = 1.0 + f * (r - 1.0)
    var = (1.0 - f) + f * r * r - m * m
    if var < 0.0 and var > -1.0e-12:  # clamp tiny negative round-off
        var = 0.0
    return math.sqrt(max(var, 0.0)) / m


def cv_max_over_f(r: float, lo: float = 1.0e-9, hi: float = 1.0 - 1.0e-9,
                  iters: int = 300) -> tuple[float, float]:
    """Numerically maximise ``cv_two_point(f, r)`` over ``f in (0, 1)``.

    The function is unimodal in ``f`` (peak at ``f* = 1/(r+1)``), so a
    golden-section search returns the global maximum.

    Returns
    -------
    (max_cv, f_at_max)
    """
    r = float(r)
    if not (r > 0.0):
        raise ValueError("cv_max_over_f: r must be > 0 (got %r)" % (r,))
    gr = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = lo, hi
    c = b - gr * (b - a)
    d = a + gr * (b - a)
    for _ in range(int(iters)):
        if cv_two_point(c, r) < cv_two_point(d, r):
            a = c
        else:
            b = d
        c = b - gr * (b - a)
        d = a + gr * (b - a)
    f_star = 0.5 * (a + b)
    return cv_two_point(f_star, r), f_star


def cv_pareto(alpha: float) -> float:
    """Closed-form CV of a ``Pareto(alpha, xm=1)`` tail (finite only for alpha>2)."""
    alpha = float(alpha)
    if alpha <= 2.0:
        raise ValueError(
            "cv_pareto: finite CV requires alpha > 2 (got %r); "
            "for alpha <= 2 variance is infinite" % (alpha,)
        )
    return 1.0 / math.sqrt(alpha * (alpha - 2.0))


def cv_cluster(cluster_frac: float, r: float, n_windows: int | None = None) -> float:
    """Window-cluster step-level CV (equal-size windows).

    ``n_windows`` is accepted for API symmetry; the closed form only needs the
    step-level fraction ``cluster_frac``. When ``n`` is divisible by
    ``n_windows`` the materialised generator matches this exactly.
    """
    _ = n_windows
    return cv_two_point(cluster_frac, r)


def solve_spike_f_for_cv(r: float, target: float) -> float | None:
    """Solve ``cv_two_point(f, r) = target`` on the *rising* branch ``f < 1/(r+1)``.

    Returns the fraction ``f`` or ``None`` when ``target`` exceeds the maximum
    CV attainable for this ``r``.
    """
    r = float(r)
    target = float(target)
    if target <= 0.0:
        return None
    f_star = 1.0 / (r + 1.0)
    mx, _ = cv_max_over_f(r)
    if target > mx + 1.0e-9:
        return None
    if target <= cv_two_point(1.0e-9, r):
        return 1.0e-9
    # bisection on the strictly increasing branch (0, f_star]
    lo, hi = 1.0e-9, f_star
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if cv_two_point(mid, r) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def build_cv_target_table(targets: Any, n: int = 1600, seed: Any = 0,
                          r_ladder: Any = (1.5, 2.0, 3.0, 5.0, 10.0, 20.0,
                                           30.0, 50.0, 100.0, 200.0)) -> list[dict[str, Any]]:
    """Build a "target CV -> feasible spike params" table and verify empirically.

    For each target the smallest ``r`` whose closed-form maximum reaches the
    target is used; ``f`` is solved on the rising branch, snapped to the integer
    spike count ``k = round(f*n)``, and the *materialised* generator CV is
    recorded. This makes the table a proof of coverage rather than a formula
    restatement.
    """
    rows: list[dict[str, Any]] = []
    for target in targets:
        target = float(target)
        chosen: dict[str, Any] | None = None
        for r in r_ladder:
            mx, _f_at = cv_max_over_f(r)
            if mx < target - 1.0e-9:
                continue
            f_solved = solve_spike_f_for_cv(r, target)
            if f_solved is None:
                continue
            k = int(round(f_solved * n))
            if k < 1:
                continue
            f_used = k / float(n)
            arr = risk_family.spike_hazard(n, f_used, r, seed=seed)
            emp = risk_family.cv(arr)
            err = abs(emp - target)
            chosen = {
                "target_cv": round(target, 6),
                "shape": "spike",
                "r": float(r),
                "f": round(f_used, 8),
                "k": k,
                "n": int(n),
                "empirical_cv": round(emp, 6),
                "abs_err": round(err, 6),
                "rel_err": round(err / target, 6) if target else None,
            }
            # stop at the first r that lands within a generous band; keeps the
            # chosen parameters minimal (smallest r that reaches the target).
            if err <= max(0.15, 0.10 * target):
                break
        if chosen is None:
            chosen = {"target_cv": round(target, 6), "shape": None,
                      "feasible": False}
        else:
            chosen["feasible"] = True
        rows.append(chosen)
    return rows
