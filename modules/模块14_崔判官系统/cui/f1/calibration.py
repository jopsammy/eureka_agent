# -*- coding: utf-8 -*-
"""Offline calibration utilities for ``F1(q)`` (W63).

The first-generation *product* map is the identity ``p = q`` (F1_SPEC §5.2); the
calibration helpers here exist to **diagnose** how far the raw probability is from
calibrated on held-out sessions and to report a *forward slope*.  They are pure
offline functions — never on the kernel-step path.

* :func:`fit_isotonic` / :func:`isotonic_predict` — pool-adjacent-violators (PAV)
  non-decreasing step map; monotonicity is a structural guarantee, not a fitted
  hope.
* :func:`fit_platt` / :func:`platt_predict` — Platt scaling ``sigmoid(A * logit(p)
  + B)`` via IRLS/Newton.
* :func:`forward_slope` — the OLS calibration slope ``Cov(p, y) / Var(p)``; a
  well-calibrated forecaster scores ~1, an over-confident one < 1, an inverted
  one < 0 (so the metric *can* go red).

All functions are stdlib-only and operate on plain Python lists.
"""

from __future__ import annotations

import math
from typing import Sequence

_EPS = 1e-9


def _logit(p: float) -> float:
    p = min(max(float(p), _EPS), 1.0 - _EPS)
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


# ---------------------------------------------------------------------------
# Isotonic regression (PAV)
# ---------------------------------------------------------------------------
def fit_isotonic(x: Sequence[float], y: Sequence[int]) -> dict:
    """Fit a non-decreasing isotonic map; returns ``{x, fitted}`` knots."""

    if len(x) != len(y):
        raise ValueError("x and y length mismatch")
    if not x:
        raise ValueError("empty input")

    # group identical x (mean y, weight = count), keep ascending order.
    grouped: dict[float, list[float]] = {}
    for xi, yi in zip(x, y):
        acc = grouped.setdefault(float(xi), [0.0, 0.0])
        acc[0] += float(yi)
        acc[1] += 1.0
    xs = sorted(grouped)
    ys = [grouped[xi][0] / grouped[xi][1] for xi in xs]
    ws = [grouped[xi][1] for xi in xs]

    # pool-adjacent-violators on a stack of blocks
    block_val: list[float] = []
    block_w: list[float] = []
    block_end: list[int] = []
    for idx, (val, weight) in enumerate(zip(ys, ws)):
        block_val.append(val)
        block_w.append(weight)
        block_end.append(idx)
        while len(block_val) >= 2 and block_val[-2] > block_val[-1]:
            w = block_w[-2] + block_w[-1]
            merged = (block_val[-2] * block_w[-2] + block_val[-1] * block_w[-1]) / w
            block_val[-2] = merged
            block_w[-2] = w
            block_end[-2] = block_end[-1]
            block_val.pop()
            block_w.pop()
            block_end.pop()

    fitted: list[float] = [0.0] * len(xs)
    start = 0
    for val, end in zip(block_val, block_end):
        for k in range(start, end + 1):
            fitted[k] = val
        start = end + 1
    return {"x": xs, "fitted": fitted}


def isotonic_predict(knots: dict, x_new: Sequence[float]) -> list[float]:
    """Monotone step prediction from :func:`fit_isotonic` knots."""

    xs = knots["x"]
    fitted = knots["fitted"]
    if not xs:
        raise ValueError("empty knots")
    out: list[float] = []
    for value in x_new:
        v = float(value)
        # rightmost knot with xs <= v; below min -> first, above max -> last
        lo, hi = 0, len(xs) - 1
        if v <= xs[0]:
            out.append(fitted[0])
            continue
        if v >= xs[-1]:
            out.append(fitted[-1])
            continue
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if xs[mid] <= v:
                lo = mid
            else:
                hi = mid - 1
        out.append(fitted[lo])
    return out


# ---------------------------------------------------------------------------
# Platt scaling
# ---------------------------------------------------------------------------
def fit_platt(
    p: Sequence[float], y: Sequence[int], *, iters: int = 100, tol: float = 1e-8
) -> dict:
    """Fit ``A, B`` in ``sigmoid(A * logit(p) + B)`` via Newton/IRLS."""

    if len(p) != len(y):
        raise ValueError("p and y length mismatch")
    if not p:
        raise ValueError("empty input")

    xs = [_logit(v) for v in p]
    ys = [float(v) for v in y]
    a, b = 1.0, 0.0
    for _ in range(int(iters)):
        g_a = g_b = 0.0
        h_aa = h_ab = h_bb = 0.0
        for x, t in zip(xs, ys):
            z = a * x + b
            q = _sigmoid(z)
            diff = q - t
            w = q * (1.0 - q)
            g_a += diff * x
            g_b += diff
            h_aa += w * x * x
            h_ab += w * x
            h_bb += w
        # small ridge to keep the Hessian invertible on degenerate data
        h_aa += 1e-9
        h_bb += 1e-9
        det = h_aa * h_bb - h_ab * h_ab
        if abs(det) < 1e-15:
            break
        da = (h_bb * g_a - h_ab * g_b) / det
        db = (h_aa * g_b - h_ab * g_a) / det
        a -= da
        b -= db
        if abs(da) + abs(db) < tol:
            break
    return {"A": a, "B": b}


def platt_predict(model: dict, p: Sequence[float]) -> list[float]:
    a, b = float(model["A"]), float(model["B"])
    return [_sigmoid(a * _logit(v) + b) for v in p]


# ---------------------------------------------------------------------------
# Metrics
# ---------------------------------------------------------------------------
def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def brier(p: Sequence[float], y: Sequence[int]) -> float:
    if len(p) != len(y):
        raise ValueError("p and y length mismatch")
    if not p:
        return 0.0
    return _mean([(float(pi) - float(yi)) ** 2 for pi, yi in zip(p, y)])


def forward_slope(p: Sequence[float], y: Sequence[int]) -> float:
    """OLS calibration slope ``Cov(p, y) / Var(p)`` (1 = calibrated).

    Returns ``0.0`` when ``p`` is constant (undefined slope).  A negative value
    flags an inverted / anti-calibrated forecaster (the red-first counterfactual).
    """

    if len(p) != len(y):
        raise ValueError("p and y length mismatch")
    if len(p) < 2:
        return 0.0
    mp = _mean([float(v) for v in p])
    my = _mean([float(v) for v in y])
    cov = sum((float(pi) - mp) * (float(yi) - my) for pi, yi in zip(p, y))
    var = sum((float(pi) - mp) ** 2 for pi in p)
    if var <= 1e-15:
        return 0.0
    return cov / var


def ece(p: Sequence[float], y: Sequence[int], n_bins: int = 10) -> float:
    """Expected calibration error over equal-width probability bins."""

    if len(p) != len(y):
        raise ValueError("p and y length mismatch")
    if not p:
        return 0.0
    bins: list[list[tuple[float, float]]] = [[] for _ in range(int(n_bins))]
    for pi, yi in zip(p, y):
        idx = min(int(float(pi) * n_bins), int(n_bins) - 1)
        bins[idx].append((float(pi), float(yi)))
    total = len(p)
    out = 0.0
    for bucket in bins:
        if not bucket:
            continue
        avg_p = sum(v for v, _ in bucket) / len(bucket)
        avg_y = sum(v for _, v in bucket) / len(bucket)
        out += abs(avg_p - avg_y) * len(bucket) / total
    return out


__all__ = [
    "fit_isotonic",
    "isotonic_predict",
    "fit_platt",
    "platt_predict",
    "brier",
    "forward_slope",
    "ece",
]
