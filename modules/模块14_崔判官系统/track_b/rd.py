"""``R(D) = a/D + b`` fitting, sigma usage, 9.9 identity and SA helpers.

All statistics are delegates to WP1's ``cui_sigma`` (so there is exactly one
implementation of the frozen R10 rules); this module only adds the Track B
shapes and machine-checkable verdicts used by WP3 evidence.
"""

from __future__ import annotations

from typing import Any, Sequence

from cui_contract import ALPHA_RET, CuiError, NINE_NINE_H_DAYS
from cui_sigma import (
    coverage_probability,
    de_corrected_upper,
    de_false_escalation_rate,
    fit_lognormal,
    fit_RD as _fit_RD,
    fit_tail_pareto,
    identity_99,
    sa_percent,
)
from cui_sigma import choose_default_D as _choose_default_D
from cui_sigma import predict_R as _predict_R

D_UNIT = "hours"
R_UNIT = "percent"


def fit_RD(points: Sequence[tuple[float, float]], min_r2: float = 0.99) -> dict[str, Any]:
    fit = _fit_RD(points)
    fit = dict(fit)
    fit["unit"] = D_UNIT
    fit["r2_ok"] = bool(float(fit["r2"]) >= float(min_r2))
    fit["form"] = "R = a/D + b"
    return fit


def predict_R(D_hours: float, a: float, b: float) -> float:
    return _predict_R(D_hours, a, b)


def curve(points: Sequence[tuple[float, float]], D_hours: Sequence[float]) -> dict[str, Any]:
    fit = fit_RD(points)
    return {
        "fit": fit,
        "samples": [
            {"D_hours": float(d), "R_fit": predict_R(float(d), fit["a"], fit["b"])}
            for d in D_hours
        ],
    }


def nine_nine(alpha_ret: float = ALPHA_RET, H_days: float = NINE_NINE_H_DAYS) -> dict[str, Any]:
    result = identity_99(alpha_ret, H_days)
    result["identity"] = "R% * D_exp = alpha_ret * H * 100 / 2"
    result["is_fit"] = False
    return result


def fit_body(samples_seconds: Sequence[float]) -> dict[str, Any]:
    fit = fit_lognormal(samples_seconds)
    return {
        "mu_ln_s": fit.mu_ln_s,
        "sigma_ln_s": fit.sigma_ln_s,
        "n": fit.n,
        "p90_hours": fit.p90_hours,
        "p95_hours": fit.p95_hours,
        "model": "lognormal",
    }


def fit_tail(samples: Sequence[float], threshold: float | None = None) -> dict[str, Any]:
    result = fit_tail_pareto(samples, threshold)
    if str(result.get("model", "")).lower() == "normal":
        raise CuiError("CUI-E-901", "normal tail is forbidden (R10)")
    return result


def de_correction(p_hat: float, n: int, DE: float = 5.0, z: float = 1.96) -> dict[str, Any]:
    result = de_corrected_upper(p_hat, n, DE, z)
    result["direction"] = "upper_bound_widens_conservatively"
    return result


def de_false_escalation(
    p_true: float = 0.05,
    n: int = 1000,
    DE: float = 5.0,
    z: float = 1.96,
    n_sim: int = 4000,
    seed: int = 20261103,
) -> dict[str, Any]:
    return de_false_escalation_rate(p_true=p_true, n=n, DE=DE, z=z, n_sim=n_sim, seed=seed)


def coverage(D_hours: float, mu_ln_s: float = 7.20, sigma_ln_s: float = 1.90) -> float:
    return coverage_probability(D_hours, mu_ln_s, sigma_ln_s)


def default_D(q: float = 0.90, cap_hours: float = 4.0) -> dict[str, Any]:
    return _choose_default_D(q=q, cap_hours=cap_hours)


def sigma_report(samples_seconds: Sequence[float], tail_threshold: float | None = None) -> dict[str, Any]:
    body = fit_body(samples_seconds)
    try:
        tail = fit_tail(samples_seconds, tail_threshold)
    except CuiError as exc:
        tail = {"error": exc.code, "note": "tail sample too small; interval only"}
    return {"body": body, "tail": tail, "unit": "seconds"}


def rd_identifiability(
    points: Sequence[tuple[float, float]],
    min_r2_gain: float = 1e-6,
) -> dict[str, Any]:
    """H1-3 / H3-3: machine-readable identifiability of the R(D) intercept ``b``.

    ``b`` is *unidentifiable* when dropping it (``b=0``) does not raise R^2 by at
    least ``min_r2_gain``.  When unidentifiable the kept intercept is ``0.0`` (no
    spurious b is reused), the intercept is marked undecidable, and labelled
    ``residual``; otherwise it is ``provisional``.  ``b_in_acceptance_gate``
    records whether the numeric b coincides with a pre-registered ``GATE_*``
    constant (it must never be reused as one).

    This surface turns the H1-3 / H3-3 frozen clauses into machine-readable
    fields instead of prose; it does not change the numeric ``fit_RD`` contract.
    """
    from cui import constants

    fit = _fit_RD(points)
    pts = [(float(d), float(r)) for d, r in points]
    xs = [1.0 / d for d, _ in pts]
    ys = [r for _, r in pts]
    n = len(ys)
    b = float(fit["b"])
    a = float(fit["a"])
    y_mean = sum(ys) / n
    ss_tot = sum((y - y_mean) ** 2 for y in ys)
    ss_res_zero = sum((y - a * x) ** 2 for x, y in zip(xs, ys))
    r2_zero = 1.0 if ss_tot == 0 else 1.0 - ss_res_zero / ss_tot
    r2_delta = abs(float(fit["r2"]) - r2_zero)
    identifiable = r2_delta >= float(min_r2_gain)
    kept_b = abs(b) if identifiable else 0.0
    gate_values = [
        float(value) for name, value in vars(constants).items()
        if name.startswith("GATE") and isinstance(value, (int, float))
        and not isinstance(value, bool)
    ]
    b_in_gate = any(abs(value - b) <= 1e-12 for value in gate_values)
    return {
        "a": a,
        "b": b,
        "r2": float(fit["r2"]),
        "r2_zero": r2_zero,
        "r2_delta_b_zero": r2_delta,
        "exact_kept_b": kept_b,
        "b_identifiable": bool(identifiable),
        "b_marked_undecidable": bool(not identifiable),
        "b_label": "provisional" if identifiable else "residual",
        "b_in_acceptance_gate": bool(b_in_gate),
        "min_r2_gain": float(min_r2_gain),
    }


__all__ = [
    "R_UNIT",
    "D_UNIT",
    "curve",
    "coverage",
    "de_correction",
    "de_false_escalation",
    "default_D",
    "fit_RD",
    "fit_body",
    "fit_tail",
    "nine_nine",
    "predict_R",
    "rd_identifiability",
    "sa_percent",
    "sigma_report",
]
