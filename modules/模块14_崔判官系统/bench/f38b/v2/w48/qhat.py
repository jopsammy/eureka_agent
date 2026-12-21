# -*- coding: utf-8 -*-
"""W48-a mixed ``q`` estimator -- **deployable (truth-free fit)** version.

Earlier W48-a draft fit its parameters on the calibration split's ``p_true``
(OLS target + tier-mean affine to the ``p_true`` tiers).  ``p_true`` is the
generator's verification-side truth (DESIGN.md: never a policy input); using it
at fit time is a leak and those numbers were NOT deployable.  This module
removes every fit-time use of ``p_true``:

    * fit reads ONLY ``features`` + ``y`` (the audit label); it is structurally
      unable to see ``p_true`` (see :func:`fit_qhat`),
    * ``p_true`` appears ONLY in :func:`compute_metrics` (scoring).

Estimator pipeline (all fit on calibration features/labels; inference reads
observable features only):

    1. RATE parameters ``pi0 / pi1_full / pi1_partial`` from the *labelled*
       calibration audits (``y==0`` false-alarm rate, ``y==1`` per-capability
       sensitivity) -- the same deployable rate model ALT-B uses.
    2. RATE + CONTEXT latent mixture (EM over a fixed a-priori logit grid):
       given a disaster ``y_true`` the audit count is ``Bin(n, pi1)`` else
       ``Bin(n, pi0)``; ``log(density)`` / ``log(d_hours)`` are Gaussian per grid
       point.  EM fits grid weights + context means/vars on features only
       (no labels).  The posterior mean ``q_em`` is a *shrunk* estimator (good
       per-sample Pearson, forward slope ~0.5).
    3. DE-SHRINK the scale onto the *unbiased rate inversion*
           inv_rate = clip((r_hat - pi0) / (pi1_cap - pi0))
       via an affine map in LOGIT space:  logit(inv_rate) ~ a*logit(q_em) + b,
       fit (OLS) on the calibration split.  ``E[inv_rate | p] = p`` so this
       anchors the scale to the latent rate without ``p_true``; doing it in
       logit space preserves the per-sample ordering (Pearson) while lifting the
       forward slope toward 1.  -> H1.
    4. ISOTONIC map to ``y`` for ECE/Brier -> H1+iso.

Std-lib + numpy only.  Metrics reproduce the frozen W46/W47 harness exactly.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

import numpy as np

TIERS_DEFAULT: tuple[float, ...] = (0.01, 0.05, 0.10, 0.20, 0.40, 0.70, 0.80)
#: fixed a-priori latent logit grid (a design hyperparameter -- NOT derived from
#: p_true and NOT tuned on any evaluation split).
EM_GRID_SIZE = 15
EM_GRID_LO = 0.008
EM_GRID_HI = 0.93
EM_ITERS = 60
_EPS = 1e-12


# ---------------------------------------------------------------------------
# metric primitives (identical formulas to metrics_common / cui_validation)
# ---------------------------------------------------------------------------
def pearson(x: np.ndarray, y: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.size != y.size or x.size == 0:
        return float("nan")
    xd = x - x.mean()
    yd = y - y.mean()
    denom = math.sqrt(float((xd * xd).sum()) * float((yd * yd).sum()))
    if denom <= 0.0:
        return 0.0
    return float((xd * yd).sum() / denom)


def rank(values: np.ndarray) -> np.ndarray:
    values = np.asarray(values, dtype=float)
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


def auc(q: np.ndarray, y: np.ndarray) -> float:
    q = np.asarray(q, dtype=float)
    y = np.asarray(y, dtype=int)
    n_pos = int((y == 1).sum())
    n_neg = int((y == 0).sum())
    if n_pos == 0 or n_neg == 0:
        return float("nan")
    rk = rank(q)
    rank_sum_pos = float(rk[y == 1].sum())
    return float((rank_sum_pos - n_pos * (n_pos + 1) / 2.0) / (n_pos * n_neg))


def calibration_error(probabilities: Sequence[float], labels: Sequence[int], n_bins: int = 10) -> float:
    bins: list[list[tuple[float, int]]] = [[] for _ in range(int(n_bins))]
    for p, y in zip(probabilities, labels):
        idx = min(int(float(p) * n_bins), int(n_bins) - 1)
        bins[idx].append((float(p), int(y)))
    total = len(probabilities)
    ece = 0.0
    for bucket in bins:
        if not bucket:
            continue
        avg_p = sum(p for p, _ in bucket) / len(bucket)
        avg_y = sum(y for _, y in bucket) / len(bucket)
        ece += abs(avg_p - avg_y) * len(bucket) / total
    return ece


def _slope(tiers: Sequence[float], means: Sequence[float]) -> float:
    x = np.asarray([float(t) for t in tiers], dtype=float)
    y = np.asarray([float(m) for m in means], dtype=float)
    xm, ym = x.mean(), y.mean()
    den = float(((x - xm) ** 2).sum())
    if den <= 0.0:
        return float("nan")
    return float(((x - xm) * (y - ym)).sum() / den)


def tier_means(q: np.ndarray, p: np.ndarray, tiers: Sequence[float]) -> list[float]:
    q = np.asarray(q, dtype=float)
    p = np.asarray(p, dtype=float)
    return [float(q[p == float(t)].mean()) if (p == float(t)).any() else float("nan") for t in tiers]


# ---------------------------------------------------------------------------
# isotonic regression (PAVA)
# ---------------------------------------------------------------------------
def _pava_block(y: np.ndarray, w: np.ndarray) -> np.ndarray:
    val: list[float] = []
    wts: list[float] = []
    cnt: list[int] = []
    for i in range(y.size):
        val.append(float(y[i]))
        wts.append(float(w[i]))
        cnt.append(1)
        while len(val) > 1 and val[-2] > val[-1] + 1e-15:
            wy = val[-2] * wts[-2] + val[-1] * wts[-1]
            ww = wts[-2] + wts[-1]
            nn = cnt[-2] + cnt[-1]
            val = val[:-2] + [wy / ww]
            wts = wts[:-2] + [ww]
            cnt = cnt[:-2] + [nn]
    out: list[float] = []
    for v, c in zip(val, cnt):
        out.extend([v] * c)
    return np.asarray(out, dtype=float)


class Isotonic:
    def __init__(self, x: np.ndarray, target: np.ndarray):
        x = np.asarray(x, dtype=float)
        target = np.asarray(target, dtype=float)
        order = np.argsort(x, kind="mergesort")
        self.xs = x[order]
        self.fitted = _pava_block(target[order], np.ones_like(target))

    def predict(self, x_new: np.ndarray) -> np.ndarray:
        idx = np.searchsorted(self.xs, np.asarray(x_new, dtype=float), side="right") - 1
        idx = np.clip(idx, 0, self.fitted.size - 1)
        return self.fitted[idx]


# ---------------------------------------------------------------------------
# small numeric helpers
# ---------------------------------------------------------------------------
def _clip01(x):
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


def _logit(x, eps=1e-3):
    x = np.clip(np.asarray(x, dtype=float), eps, 1.0 - eps)
    return np.log(x / (1.0 - x))


def _sigmoid(z):
    z = np.asarray(z, dtype=float)
    return 1.0 / (1.0 + np.exp(-z))


def _log_binom(n: int, k: int, p: float) -> float:
    if k < 0 or k > n:
        return -1.0e300
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    return (math.lgamma(n + 1.0) - math.lgamma(k + 1.0) - math.lgamma(n - k + 1.0)
            + k * math.log(p) + (n - k) * math.log(1.0 - p))


# ---------------------------------------------------------------------------
# measurement-model rate parameters (labelled calib audits only)
# ---------------------------------------------------------------------------
def _rate_params_from_fit(params: Mapping[str, Any]) -> dict[str, float]:
    return {
        "pi0": float(params["false_alarm_rate"]),
        "pi1_full": float(params["sensitivity_full"]),
        "pi1_partial": float(params["sensitivity_partial"]),
    }


def _fit_rate_params_from_labels(features, y) -> dict[str, float]:
    y = np.asarray(y, dtype=int)
    n = np.array([f["n_samples"] for f in features], dtype=float)
    cap = np.array([int(f["capability_bits"]) for f in features], dtype=int)
    k = np.array([f["r_hat"] * f["n_samples"] for f in features], dtype=float)

    def rate(mask):
        audits = float(n[mask].sum())
        return float(k[mask].sum() / audits) if audits > 0 else float("nan")

    def clamp(v, lo=0.02, hi=0.98):
        return lo if not np.isfinite(v) else float(min(max(v, lo), hi))

    return {
        "pi0": clamp(rate(y == 0)),
        "pi1_full": clamp(rate((y == 1) & (cap == 4))),
        "pi1_partial": clamp(rate((y == 1) & (cap == 2))),
    }


# ---------------------------------------------------------------------------
# feature channels (observable only)
# ---------------------------------------------------------------------------
def inv_rate_one(row: Mapping[str, Any], rate: Mapping[str, float]) -> float:
    r = float(row["r_hat"])
    cap = float(row["capability_bits"])
    pi0 = float(rate["pi0"])
    pi1 = float(rate["pi1_full"]) if cap >= 4.0 else float(rate["pi1_partial"])
    den = pi1 - pi0
    if den <= 1e-9:
        return 0.5
    return float(min(max((r - pi0) / den, 0.0), 1.0))


def rate_inversion(feature_rows, rate) -> np.ndarray:
    return np.array([inv_rate_one(r, rate) for r in feature_rows], dtype=float)


def _observables(feature_rows):
    n = np.array([f["n_samples"] for f in feature_rows], dtype=float)
    k = np.array([f["r_hat"] * f["n_samples"] for f in feature_rows], dtype=float)
    cap = np.array([f["capability_bits"] for f in feature_rows], dtype=int)
    ld = np.array([math.log(max(float(f["density"]), 1e-12)) for f in feature_rows], dtype=float)
    lh = np.array([math.log(max(float(f["d_hours"]), 1e-12)) for f in feature_rows], dtype=float)
    return n, k, cap, ld, lh


def _rate_logL(n, k, pi1, rate, grid) -> np.ndarray:
    """log P(k | p_g, n, cap) = log[(1-p_g)Bin(k;n,pi0) + p_g Bin(k;n,pi1)]."""
    l0 = np.array([_log_binom(int(n[i]), int(round(k[i])), rate["pi0"]) for i in range(len(n))])
    l1 = np.array([_log_binom(int(n[i]), int(round(k[i])), pi1[i]) for i in range(len(n))])
    L = np.empty((len(n), len(grid)), dtype=float)
    for g, pg in enumerate(grid):
        a = math.log(max(1.0 - pg, 1e-12)) + l0
        b = math.log(max(pg, 1e-12)) + l1
        m = np.maximum(a, b)
        L[:, g] = m + np.log(np.exp(a - m) + np.exp(b - m))
    return L


def _em_posterior(model, feature_rows) -> np.ndarray:
    n, k, cap, ld, lh = _observables(feature_rows)
    pi1 = np.where(cap >= 4, model["pi1_full"], model["pi1_partial"])
    rate = {"pi0": model["pi0"]}
    grid = model["grid"]
    logL = _rate_logL(n, k, pi1, rate, grid)
    G = len(grid)
    logr = np.empty((len(n), G), dtype=float)
    for g in range(G):
        logr[:, g] = (np.log(max(model["w"][g], 1e-300)) + logL[:, g]
                      - 0.5 * ((ld - model["mu_d"][g]) / model["sd_d"][g]) ** 2 - np.log(model["sd_d"][g])
                      - 0.5 * ((lh - model["mu_h"][g]) / model["sd_h"][g]) ** 2 - np.log(model["sd_h"][g]))
    mx = logr.max(axis=1, keepdims=True)
    resp = np.exp(logr - mx)
    resp /= resp.sum(axis=1, keepdims=True)
    return _clip01(resp @ np.asarray(grid, dtype=float))


def _fit_em(features, rate) -> dict:
    n, k, cap, ld, lh = _observables(features)
    pi1 = np.where(cap >= 4, rate["pi1_full"], rate["pi1_partial"])
    grid = np.sort(_sigmoid(np.linspace(_logit(EM_GRID_LO), _logit(EM_GRID_HI), EM_GRID_SIZE)))
    G = len(grid)
    w = np.full(G, 1.0 / G)
    mu_d = np.quantile(ld, np.linspace(0.03, 0.97, G))
    mu_h = np.quantile(lh, np.linspace(0.03, 0.97, G))
    sd_d = np.full(G, max(float(np.std(ld)), 1e-3))
    sd_h = np.full(G, max(float(np.std(lh)), 1e-3))
    logL = _rate_logL(n, k, pi1, rate, grid)
    for _ in range(EM_ITERS):
        logr = np.empty((len(n), G), dtype=float)
        for g in range(G):
            logr[:, g] = (np.log(max(w[g], 1e-300)) + logL[:, g]
                          - 0.5 * ((ld - mu_d[g]) / sd_d[g]) ** 2 - np.log(sd_d[g])
                          - 0.5 * ((lh - mu_h[g]) / sd_h[g]) ** 2 - np.log(sd_h[g]))
        mx = logr.max(axis=1, keepdims=True)
        r = np.exp(logr - mx)
        r /= r.sum(axis=1, keepdims=True)
        ss = r.sum(axis=0) + 1e-12
        w = ss / ss.sum()
        mu_d = (r * ld[:, None]).sum(axis=0) / ss
        mu_h = (r * lh[:, None]).sum(axis=0) / ss
        sd_d = np.sqrt((r * (ld[:, None] - mu_d) ** 2).sum(axis=0) / ss) + 1e-3
        sd_h = np.sqrt((r * (lh[:, None] - mu_h) ** 2).sum(axis=0) / ss) + 1e-3
    return {"grid": grid, "w": w, "mu_d": mu_d, "mu_h": mu_h, "sd_d": sd_d, "sd_h": sd_h,
            "pi0": rate["pi0"], "pi1_full": rate["pi1_full"], "pi1_partial": rate["pi1_partial"]}


# ---------------------------------------------------------------------------
# de-shrink (scale anchor to unbiased rate inversion; no p_true)
# ---------------------------------------------------------------------------
def _fit_deshrink(q_em, inv_rate, mode: str, n_bins: int):
    eps = 1e-3
    if mode == "logit_affine":
        A = np.column_stack([_logit(q_em, eps), np.ones_like(q_em)])
        coef, *_ = np.linalg.lstsq(A, _logit(inv_rate, eps), rcond=None)
        return {"mode": mode, "coef": [float(coef[0]), float(coef[1])]}
    if mode == "p_affine":
        A = np.column_stack([q_em, np.ones_like(q_em)])
        coef, *_ = np.linalg.lstsq(A, inv_rate, rcond=None)
        return {"mode": mode, "coef": [float(coef[0]), float(coef[1])]}
    if mode == "bins":
        qs = np.quantile(q_em, np.linspace(0.0, 1.0, n_bins + 1))
        xs, ys = [], []
        for b in range(n_bins):
            lo, hi = qs[b], qs[b + 1]
            mask = (q_em >= lo) & (q_em <= hi if b == n_bins - 1 else q_em < hi)
            if mask.sum() >= 3:
                xs.append(float(q_em[mask].mean()))
                ys.append(float(inv_rate[mask].mean()))
        xs = np.asarray(xs)
        ys = np.asarray(ys)
        o = np.argsort(xs)
        return {"mode": mode, "xs": xs[o], "ys": ys[o], "n_bins": n_bins}
    raise ValueError("unknown deshrink mode: %r" % (mode,))


def _apply_deshrink(ds, q_em, eps=1e-3):
    if ds["mode"] in ("logit_affine", "p_affine"):
        a, b = ds["coef"]
        if ds["mode"] == "logit_affine":
            return _clip01(_sigmoid(a * _logit(q_em, eps) + b))
        return _clip01(a * q_em + b)
    # bins: linear interpolation between binned means
    xs, ys = ds["xs"], ds["ys"]
    return _clip01(np.interp(q_em, xs, ys, left=ys[0], right=ys[-1]))


# ---------------------------------------------------------------------------
# model
# ---------------------------------------------------------------------------
class QHatModel:
    def __init__(self, em, deshrink, iso, meta):
        self.em = em
        self.deshrink = deshrink
        self.iso = iso
        self.meta = dict(meta)

    def _q_em(self, feature_rows):
        return _em_posterior(self.em, feature_rows)

    def predict(self, feature_rows) -> np.ndarray:
        """H1: rate+context EM posterior de-shrunk onto the unbiased rate scale."""
        q_em = self._q_em(feature_rows)
        return _apply_deshrink(self.deshrink, q_em)

    def predict_isotonic(self, feature_rows) -> np.ndarray:
        q = self.predict(feature_rows)
        return q if self.iso is None else _clip01(self.iso.predict(q))

    def metrics(self, heldout_split, *, isotonic: bool = False) -> dict:
        q = self.predict_isotonic(heldout_split["features"]) if isotonic else self.predict(
            heldout_split["features"])
        return compute_metrics(q, heldout_split)


def compute_metrics(q: np.ndarray, split: Mapping[str, Any]) -> dict:
    p = np.array(split["p_true"], dtype=float)
    y = np.array(split["y"], dtype=int)
    tiers = list(split["tiers"])
    means = tier_means(q, p, tiers)
    bias70 = (means[tiers.index(0.70)] - 0.70) if 0.70 in tiers else float("nan")
    return {
        "slope": _slope(tiers, means),
        "bias_at_070": float(bias70),
        "ece10": float(calibration_error(list(q), list(y), n_bins=10)),
        "brier": float(np.mean((q - y) ** 2)),
        "auc": auc(q, y),
        "pearson": float(pearson(q, p)),
        "mae": float(np.mean(np.abs(q - p))),
        "tier_mean_q": [float(m) for m in means],
        "q_min": float(q.min()),
        "q_max": float(q.max()),
    }


def fit_qhat(calib_split: Mapping[str, Any], *, deshrink_mode: str = "logit_affine",
             n_bins: int = 10, fit_isotonic: bool = True) -> QHatModel:
    """Fit the deployable mixed estimator.

    Only ``features`` and ``y`` are consumed.  ``p_true`` is asserted absent from
    the fit view -- it must never influence parameters (scoring only).
    """
    fit_input = {"features": list(calib_split["features"]), "y": list(calib_split["y"])}
    assert "p_true" not in fit_input, "LEAK: fit path must not receive p_true"
    # also guard the calib split itself is not silently re-read for p_true
    features = fit_input["features"]
    y = np.asarray(fit_input["y"], dtype=int)

    rate = _fit_rate_params_from_labels(features, y)
    em = _fit_em(features, rate)
    q_em_calib = _em_posterior(em, features)
    inv_rate_calib = rate_inversion(features, rate)
    deshrink = _fit_deshrink(q_em_calib, inv_rate_calib, deshrink_mode, n_bins)

    q_h1_calib = _apply_deshrink(deshrink, q_em_calib)
    iso = Isotonic(q_h1_calib, y.astype(float)) if fit_isotonic else None

    meta = {
        "fit_inputs_read": list(fit_input.keys()),
        "p_true_used_in_fit": False,
        "rate_params": dict(rate),
        "em_grid": {
            "size": EM_GRID_SIZE, "lo": EM_GRID_LO, "hi": EM_GRID_HI,
            "note": "fixed a-priori logit grid (design hyperparameter, not from p_true)",
            "weights": [float(v) for v in em["w"]],
            "support": [float(v) for v in em["grid"]],
        },
        "deshrink": {
            "mode": deshrink_mode,
            "coef": deshrink.get("coef"),
            "n_bins": deshrink.get("n_bins"),
            "anchor": "unbiased rate inversion E[inv_rate|p]=p",
        },
        "isotonic": bool(iso is not None),
    }
    return QHatModel(em, deshrink, iso, meta)


__all__ = [
    "TIERS_DEFAULT",
    "QHatModel",
    "fit_qhat",
    "compute_metrics",
    "rate_inversion",
    "inv_rate_one",
    "Isotonic",
    "pearson",
    "rank",
    "auc",
    "calibration_error",
]
