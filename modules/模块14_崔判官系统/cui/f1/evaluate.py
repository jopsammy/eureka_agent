# -*- coding: utf-8 -*-
"""Offline evaluation for ``F1(q)`` (W63).

Session-split, leakage-free evaluation of the layered Beta-Bernoulli policy on
the kernel-DB dataset:

* **split** by ``session_id`` (a session never appears in both train and val);
* **train** online per session (observe in temporal order);
* **predict** held-out sessions - ``p`` at each step;
* **metrics** — AUC, ECE, Brier, forward calibration slope;
* **contrasts** — constant marginal base rate and a uniform/stride constant
  (fixed-point density) baseline, plus position-only and single-feature
  ablation AUCs (honest decomposition of how much AUC is position-driven);
* **sparsity** — ``E[p]`` vs fixed-point density, ``total = fixed + F1``.

Reuses ``cui_validation.auroc`` (project's single-source rank-AUC) and the pure
functions in :mod:`cui.f1.calibration`.  Claim ceiling ``model-conditional``.
"""

from __future__ import annotations

import hashlib
from typing import Callable, Sequence

from cui_validation import CuiError, auroc

from .calibration import brier, ece, fit_isotonic, fit_platt, forward_slope, isotonic_predict, platt_predict
from .policy import F1Policy


def split_by_session(
    samples: list[dict], *, val_frac: float = 0.2, seed: int = 20261201
) -> tuple[list[dict], list[dict]]:
    """Deterministic session-level split (no session shared across train/val)."""

    if not (0.0 < val_frac < 1.0):
        raise ValueError("val_frac must be in (0, 1)")
    cut = int(val_frac * 10000)
    train: list[dict] = []
    val: list[dict] = []
    for sample in samples:
        key = ("%d:%s" % (int(seed), sample["session_id"])).encode("utf-8")
        h = int(hashlib.md5(key).hexdigest(), 16) % 10000
        (val if h < cut else train).append(sample)
    if not train or not val:
        raise ValueError("degenerate split (empty train or val)")
    return train, val


def train_online(policy: F1Policy, samples: Sequence[dict]) -> F1Policy:
    """Observe train samples in session order (online learning thread semantics)."""

    order: dict[str, list[dict]] = {}
    for sample in samples:
        order.setdefault(sample["session_id"], []).append(sample)
    for session_samples in order.values():
        for sample in sorted(session_samples, key=lambda s: s["step"]):
            policy.observe(sample["features"], bool(sample["y"]))
    return policy


def predict(policy: F1Policy, samples: Sequence[dict]) -> list[float]:
    return [policy.p(sample["features"]) for sample in samples]


def _safe_auc(scores: Sequence[float], labels: Sequence[int]) -> float | None:
    try:
        return float(auroc(scores, labels))
    except CuiError:
        return None


def _fixed_point_density_bounds(val: Sequence[dict]) -> dict:
    """Structural fixed-point density per core step, as a scenario range.

    Exact per-session fixed-point count is ``当前不可判定`` from this DB (no
    governance timepoint frames per kernel session).  We bound it by two explicit
    assumptions: ``low`` = 1 fixed point / session (human-turn start only),
    ``high`` = 5 fixed points / session (a full five-timepoint governance round).
    """

    steps_by_session: dict[str, int] = {}
    for sample in val:
        steps_by_session[sample["session_id"]] = steps_by_session.get(sample["session_id"], 0) + 1
    total_steps = sum(steps_by_session.values())
    n_sessions = len(steps_by_session)
    if total_steps == 0:
        return {"d_fix_low": 0.0, "d_fix_high": 0.0, "n_sessions": 0, "total_steps": 0}
    return {
        "d_fix_low": n_sessions / total_steps,
        "d_fix_high": 5.0 * n_sessions / total_steps,
        "n_sessions": n_sessions,
        "total_steps": total_steps,
        "exact_per_session_fixed_points": "当前不可判定",
    }


def evaluate(
    train: Sequence[dict],
    val: Sequence[dict],
    *,
    policy_factory: Callable[[], F1Policy] | None = None,
) -> dict:
    """Train on ``train`` and score ``val``; return the full metric bundle."""

    if policy_factory is None:
        policy_factory = F1Policy
    policy = train_online(policy_factory(), train)
    p_val = predict(policy, val)
    y_val = [int(s["y"]) for s in val]
    y_train = [int(s["y"]) for s in train]

    base_rate = (sum(y_train) / len(y_train)) if y_train else 0.0
    fpd = _fixed_point_density_bounds(val)
    d_fix_low = fpd["d_fix_low"]
    d_fix_high = fpd["d_fix_high"]

    e_p = sum(p_val) / len(p_val) if p_val else 0.0

    metrics = {
        "auc": _safe_auc(p_val, y_val),
        "ece": ece(p_val, y_val),
        "brier": brier(p_val, y_val),
        "forward_slope": forward_slope(p_val, y_val),
    }

    # constant marginal (base-rate) baseline
    const_p = [base_rate] * len(val)
    const_metrics = {
        "brier": brier(const_p, y_val),
        "ece": ece(const_p, y_val),
        "auc": _safe_auc(const_p, y_val),
    }
    # uniform / stride baseline: constant density = structural fixed-point density
    stride_p_high = [min(1.0, d_fix_high)] * len(val)
    stride_metrics = {
        "density_high": d_fix_high,
        "brier": brier(stride_p_high, y_val),
        "auc": _safe_auc(stride_p_high, y_val),
    }

    # calibration: fit isotonic / Platt on val predictions (diagnostic only)
    iso = fit_isotonic(p_val, y_val)
    p_iso = isotonic_predict(iso, p_val)
    platt = fit_platt(p_val, y_val)
    p_platt = platt_predict(platt, p_val)
    calibration = {
        "isotonic": {
            "brier": brier(p_iso, y_val),
            "ece": ece(p_iso, y_val),
            "forward_slope": forward_slope(p_iso, y_val),
        },
        "platt": {
            "A": platt["A"],
            "B": platt["B"],
            "brier": brier(p_platt, y_val),
            "ece": ece(p_platt, y_val),
            "forward_slope": forward_slope(p_platt, y_val),
        },
    }

    # honest ablation: how much AUC is position-only / single-feature?
    ablations = {
        "hist_len_position_auc": _safe_auc([float(s["features"]["hist_len"]) for s in val], y_val),
        "n_prior_tool_auc": _safe_auc([float(s["features"]["n_prior_tool"]) for s in val], y_val),
        "hist_fail_rate_auc": _safe_auc(
            [float(s["features"]["hist_fail_rate"]) for s in val], y_val
        ),
        "trailing_fail_run_auc": _safe_auc(
            [float(s["features"]["trailing_fail_run"]) for s in val], y_val
        ),
    }

    skill = None
    if const_metrics["brier"] > 0:
        skill = 1.0 - metrics["brier"] / const_metrics["brier"]

    sparsity = {
        "E_p_f1": e_p,
        "base_rate_train": base_rate,
        "pos_rate_val": (sum(y_val) / len(y_val)) if y_val else 0.0,
        "d_fix_low": d_fix_low,
        "d_fix_high": d_fix_high,
        "total_density_low": d_fix_low + e_p,
        "total_density_high": d_fix_high + e_p,
        "e_p_vs_d_fix_high_ratio": (e_p / d_fix_high) if d_fix_high > 0 else None,
        "fpd_bounds": fpd,
    }

    return {
        "n_train": len(train),
        "n_val": len(val),
        "n_train_sessions": len({s["session_id"] for s in train}),
        "n_val_sessions": len({s["session_id"] for s in val}),
        "policy": {
            "version": policy.VERSION,
            "kappa": policy.kappa,
            "lam": policy.lam,
            "n_buckets_seen": policy.n_buckets(),
        },
        "metrics": metrics,
        "baseline_const": const_metrics,
        "baseline_stride": stride_metrics,
        "skill_vs_const_brier": skill,
        "calibration": calibration,
        "ablations": ablations,
        "sparsity": sparsity,
    }


__all__ = [
    "split_by_session",
    "train_online",
    "predict",
    "evaluate",
]
