"""Shared metric primitives for the RT-H0-04 calibration rounds.

Pure functions only: the probes own data generation, fitting and evidence
writing.  Formulas are identical to the frozen round-1 probe
(``probe_round1.py``), which is kept untouched so its recorded numbers stay
replayable.
"""

from __future__ import annotations

import math

import numpy as np


def pearson(x: np.ndarray, y: np.ndarray) -> float:
    if x.size != y.size or x.size == 0:
        return float("nan")
    xd = x - x.mean()
    yd = y - y.mean()
    denom = math.sqrt(float((xd * xd).sum()) * float((yd * yd).sum()))
    if denom <= 0.0:
        return 0.0
    return float((xd * yd).sum() / denom)


def rank(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(values.size, dtype=float)
    i = 0
    n = values.size
    while i < n:
        j = i + 1
        while j < n and values[order[j]] == values[order[i]]:
            j += 1
        avg = (i + 1 + j) / 2.0
        ranks[order[i:j]] = avg
        i = j
    return ranks


def spearman(x: np.ndarray, y: np.ndarray) -> float:
    return pearson(rank(x), rank(y))


def bootstrap_ci(x: np.ndarray, y: np.ndarray, n_boot: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    n = x.size
    values = np.empty(n_boot, dtype=float)
    for b in range(n_boot):
        idx = rng.integers(0, n, size=n)
        values[b] = pearson(x[idx], y[idx])
    lo, hi = np.percentile(values, [2.5, 97.5])
    return {
        "low": float(lo),
        "high": float(hi),
        "n_boot": int(n_boot),
        "seed": int(seed),
        "mean": float(values.mean()),
    }


def tier_stats(q: np.ndarray, p_true: np.ndarray, tiers: list[float]) -> list[dict]:
    out = []
    for p in tiers:
        mask = p_true == p
        vals = q[mask]
        out.append(
            {
                "p_true": float(p),
                "n": int(vals.size),
                "mean_q": float(vals.mean()) if vals.size else float("nan"),
                "sd_q": float(vals.std(ddof=1)) if vals.size > 1 else 0.0,
            }
        )
    return out


def is_monotone(tier_rows: list[dict], tol: float = 1e-9) -> tuple[bool, list[float]]:
    means = [t["mean_q"] for t in tier_rows]
    diffs = [means[i + 1] - means[i] for i in range(len(means) - 1)]
    return all(d >= -tol for d in diffs), [float(d) for d in diffs]
