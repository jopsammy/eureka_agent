# -*- coding: utf-8 -*-
"""W52 — risk estimator (logistic / GBM) + calibration metrics.

A deployable risk estimator is fit on **features + crash labels only** (never on
generator truth).  Two model families are supported:

* ``logistic`` — standardised L2 logistic regression (monotone, low variance);
* ``gbm``      — histogram gradient boosting (captures non-linear structure).

The estimator predicts a per-step crash probability ``qhat``.  Metrics:
``auc`` (ranking vs pooled Bernoulli labels), ``slope`` (OLS of ``qhat`` on the
true hazard — forward slope, ~1 is calibrated), ``ece`` (10-bin), and ``pearson``
against the true hazard.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

try:  # sklearn is available in this env; fall back to a numpy logistic if not.
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    _HAVE_SKLEARN = True
except Exception:  # pragma: no cover
    _HAVE_SKLEARN = False


@dataclass
class RiskEstimator:
    name: str
    model: object

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        X = np.asarray(X, dtype=float)
        if X.size == 0:
            return np.zeros((0,), dtype=float)
        if not _HAVE_SKLEARN:
            return _numpy_logistic_predict(self.model, X)
        return np.asarray(self.model.predict_proba(X)[:, 1], dtype=float)


def _numpy_logistic_predict(params, X):
    w, b = params
    z = X @ w + b
    return 1.0 / (1.0 + np.exp(-z))


def fit_risk_model(X: np.ndarray, y: np.ndarray, kind: str = "gbm",
                   seed: int = 20261127) -> RiskEstimator:
    X = np.asarray(X, dtype=float)
    y = np.asarray(y, dtype=int)
    if X.shape[0] == 0:
        raise ValueError("empty training set")
    # guard: a degenerate single-class label cannot fit a classifier.
    y = y.copy()
    if y.min() == y.max():
        y[0] = 1 - y[0]
    if not _HAVE_SKLEARN:
        return RiskEstimator(kind + ":numpy-logistic", _numpy_logistic_fit(X, y))
    if kind == "logistic":
        model = make_pipeline(
            StandardScaler(),
            LogisticRegression(C=1.0, max_iter=1000, solver="lbfgs"),
        )
    elif kind == "gbm":
        model = HistGradientBoostingClassifier(
            max_iter=120, max_depth=3, learning_rate=0.08,
            min_samples_leaf=20, l2_regularization=1.0, random_state=seed,
        )
    else:
        raise ValueError("unknown model kind %r" % (kind,))
    model.fit(X, y)
    return RiskEstimator(kind, model)


def _numpy_logistic_fit(X, y, iters=400, lr=0.5, l2=1e-2):
    n, d = X.shape
    mu = X.mean(axis=0)
    sd = X.std(axis=0)
    sd[sd < 1e-9] = 1.0
    Z = (X - mu) / sd
    w = np.zeros(d)
    b = 0.0
    for _ in range(iters):
        p = 1.0 / (1.0 + np.exp(-(Z @ w + b)))
        g_w = Z.T @ (p - y) / n + l2 * w
        g_b = float((p - y).mean())
        w -= lr * g_w
        b -= lr * g_b
    return (w / sd, b - float((w / sd) @ mu))


# ---------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------
def auc(q: np.ndarray, y: np.ndarray) -> float:
    q = np.asarray(q, dtype=float)
    y = np.asarray(y, dtype=int)
    if y.size == 0 or y.min() == y.max():
        return float("nan")
    if _HAVE_SKLEARN:
        return float(roc_auc_score(y, q))
    return _rank_auc(q, y)


def _rank_auc(q, y):
    order = np.argsort(q, kind="mergesort")
    ranks = np.empty(q.size, dtype=float)
    ranks[order] = np.arange(1, q.size + 1)
    npos = int((y == 1).sum())
    nneg = int((y == 0).sum())
    if npos == 0 or nneg == 0:
        return float("nan")
    rsum = float(ranks[y == 1].sum())
    return (rsum - npos * (npos + 1) / 2.0) / (npos * nneg)


def slope_against_hazard(q_step: np.ndarray, h_step: np.ndarray) -> float:
    """OLS forward slope of the per-step estimate on the true hazard."""
    q = np.asarray(q_step, dtype=float)
    h = np.asarray(h_step, dtype=float)
    if q.size < 2:
        return float("nan")
    hd = h - h.mean()
    den = float((hd * hd).sum())
    if den <= 0.0:
        return float("nan")
    return float(((h - h.mean()) * (q - q.mean())).sum() / den)


def ece(q_row: np.ndarray, y_row: np.ndarray, n_bins: int = 10) -> float:
    q = np.asarray(q_row, dtype=float)
    y = np.asarray(y_row, dtype=int)
    if q.size == 0:
        return float("nan")
    bins = [[] for _ in range(n_bins)]
    for p, t in zip(q, y):
        idx = min(int(float(p) * n_bins), n_bins - 1)
        bins[idx].append((float(p), int(t)))
    total = len(q)
    out = 0.0
    for b in bins:
        if not b:
            continue
        ap = sum(p for p, _ in b) / len(b)
        ay = sum(t for _, t in b) / len(b)
        out += abs(ap - ay) * len(b) / total
    return float(out)


def pearson(a: np.ndarray, b: np.ndarray) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    if a.size == 0 or a.size != b.size:
        return float("nan")
    ad = a - a.mean()
    bd = b - b.mean()
    den = float(np.sqrt((ad * ad).sum() * (bd * bd).sum()))
    if den <= 0.0:
        return 0.0
    return float((ad * bd).sum() / den)


__all__ = [
    "RiskEstimator",
    "fit_risk_model",
    "auc",
    "slope_against_hazard",
    "ece",
    "pearson",
]
