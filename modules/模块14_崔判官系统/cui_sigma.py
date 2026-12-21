from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass
from typing import Any, Sequence

from cui_contract import (
    CuiError,
    NINE_NINE,
    NINE_NINE_H_DAYS,
    ALPHA_RET,
    check_nine_nine,
    choose_D_hours,
    d_star,
    p_lower,
    p_upper,
    quantile_lognormal_hours,
    quantile_lognormal_seconds,
    r_of_d,
    validate_D,
)

MIN_TAIL = 20
LEGACY_REGRET_K2 = 0.8088


@dataclass(frozen=True)
class LogNormalFit:
    mu_ln_s: float
    sigma_ln_s: float
    n: int
    p90_hours: float
    p95_hours: float

    def coverage(self, D_hours: float) -> float:
        d = validate_D(D_hours)
        z = (math.log(d * 3600.0) - self.mu_ln_s) / self.sigma_ln_s
        return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def fit_lognormal(xs: Sequence[float]) -> LogNormalFit:
    values = [float(x) for x in xs if float(x) > 0]
    if len(values) < 2:
        raise CuiError("CUI-E-901", "need at least 2 positive samples for lognormal fit")
    ys = [math.log(x) for x in values]
    mu = statistics.fmean(ys)
    sigma = statistics.stdev(ys)
    if sigma <= 0:
        raise CuiError("CUI-E-901", "degenerate lognormal sigma")
    return LogNormalFit(
        mu_ln_s=mu,
        sigma_ln_s=sigma,
        n=len(values),
        p90_hours=quantile_lognormal_hours(0.90, mu, sigma),
        p95_hours=quantile_lognormal_hours(0.95, mu, sigma),
    )


def coverage_probability(D_hours: float, mu_ln_s: float = 7.20, sigma_ln_s: float = 1.90) -> float:
    d = validate_D(D_hours)
    z = (math.log(d * 3600.0) - float(mu_ln_s)) / float(sigma_ln_s)
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def quantile_seconds(q: float, mu_ln_s: float, sigma_ln_s: float) -> float:
    return quantile_lognormal_seconds(q, mu_ln_s, sigma_ln_s)


def quantile_hours(q: float, mu_ln_s: float, sigma_ln_s: float) -> float:
    return quantile_lognormal_hours(q, mu_ln_s, sigma_ln_s)


def _tail_threshold(values: Sequence[float], threshold: float | None) -> float:
    if threshold is not None:
        return float(threshold)
    return float(statistics.quantiles(values, n=4)[2])


def fit_tail_pareto(xs: Sequence[float], threshold: float | None = None) -> dict[str, Any]:
    values = [float(x) for x in xs if float(x) > 0]
    if len(values) < MIN_TAIL:
        raise CuiError("CUI-E-901", "tail sample too small; report interval only")
    u = _tail_threshold(values, threshold)
    excess = [x - u for x in values if x > u]
    if len(excess) < MIN_TAIL:
        raise CuiError("CUI-E-901", "tail excess sample too small")
    logs = [math.log(x / u) for x in values if x > u]
    total = sum(logs)
    if total <= 0:
        raise CuiError("CUI-E-901", "invalid tail log-sum")
    alpha = len(logs) / total
    return {"threshold": u, "alpha": alpha, "n_tail": len(excess), "model": "pareto"}


def assert_tail_not_normal(model: str) -> str:
    name = str(model).strip().lower()
    if name == "normal":
        raise AssertionError("normal tail model is forbidden; use pareto or gpd")
    return str(model)


def _pareto_e_min(T_hours: float, x_m: float, alpha: float) -> float:
    if T_hours <= x_m:
        return T_hours
    return x_m * (alpha - (x_m / T_hours) ** (alpha - 1.0)) / (alpha - 1.0)


def expected_loss(T_hours: float, lam: float, v: float, x_m: float, alpha: float, c: float) -> float:
    T = float(T_hours)
    if not math.isfinite(T) or T <= 0:
        raise CuiError("CUI-E-100", "T must be finite and > 0", field="T")
    if not 1.0 < float(alpha) < 2.0:
        raise CuiError("CUI-E-100", "alpha must be in (1,2)", field="alpha")
    if float(x_m) <= 0 or float(lam) <= 0 or float(v) <= 0 or float(c) <= 0:
        raise CuiError("CUI-E-100", "lam/v/x_m/c must be > 0")
    return float(c) / T + float(lam) * float(v) * _pareto_e_min(T, float(x_m), float(alpha))


def t_star_hours(c: float, lam: float, v: float, x_m: float, alpha: float) -> float:
    a = float(alpha)
    if not 1.0 < a < 2.0:
        raise CuiError("CUI-E-100", "alpha must be in (1,2)", field="alpha")
    if float(c) <= 0 or float(lam) <= 0 or float(v) <= 0 or float(x_m) <= 0:
        raise CuiError("CUI-E-100", "c/lam/v/x_m must be > 0")
    return (float(c) / (float(lam) * float(v) * float(x_m) ** a)) ** (1.0 / (2.0 - a))


def exact_regret_ratio(k: float, c: float, lam: float, v: float, x_m: float, alpha: float) -> float:
    kk = float(k)
    if not math.isfinite(kk) or kk <= 0:
        raise CuiError("CUI-E-100", "k must be finite and > 0", field="k")
    star = t_star_hours(c, lam, v, x_m, alpha)
    return expected_loss(kk * star, lam, v, x_m, alpha, c) / expected_loss(star, lam, v, x_m, alpha, c)


def rpo_driver(
    lam: float,
    rpo_hours: float,
    c: float = 1.0,
    v: float = 1.0,
    x_m: float = 1.0,
    alpha: float = 1.5,
) -> dict[str, Any]:
    star = t_star_hours(c, lam, v, x_m, alpha)
    return {
        "T_star_hours": star,
        "rpo_hours": float(rpo_hours),
        "driver": "risk" if star <= float(rpo_hours) else "rpo",
    }


def b_share(D_hours: float, a: float = 9.91, b: float = 1.57e-3) -> float:
    d = float(D_hours)
    if not math.isfinite(d) or d <= 0:
        raise CuiError("CUI-E-100", "D must be finite and > 0", field="D")
    denom = float(a) / d + float(b)
    return float(b) / denom


def four_D(
    gap_hours: float,
    rpo_hours: float,
    q: float = 0.90,
    mu_ln_s: float = 7.20,
    sigma_ln_s: float = 1.90,
) -> dict[str, Any]:
    gap = float(gap_hours)
    if not math.isfinite(gap) or gap <= 0:
        raise CuiError("CUI-E-100", "gap_hours must be finite and > 0", field="gap_hours")
    rpo = float(rpo_hours)
    if not math.isfinite(rpo) or rpo <= 0:
        raise CuiError("CUI-E-100", "rpo_hours must be finite and > 0", field="rpo_hours")
    return {
        "D_rpo": rpo,
        "D_gap": gap,
        "D_q": quantile_hours(q, mu_ln_s, sigma_ln_s),
        "D_exp": gap / 2.0,
        "unit": "hours",
    }


def de_corrected_upper(p_hat: float, n: int, DE: float = 5.0, z: float = 1.96) -> dict[str, Any]:
    de = max(1.0, float(DE))
    n_eff = max(1.0, float(n) / de)
    corrected = p_upper(p_hat, n, de, z)
    uncorrected = p_upper(p_hat, n, 1.0, z)
    return {
        "p_hat": float(p_hat),
        "n": int(n),
        "DE": de,
        "n_eff": n_eff,
        "upper_corrected": corrected,
        "upper_uncorrected": uncorrected,
        "inflated": uncorrected - corrected,
    }


def _binom_draw(rng: random.Random, n: int, p: float) -> int:
    fn = getattr(rng, "binomialvariate", None)
    if fn is not None:
        return int(fn(int(n), float(p)))
    return sum(1 for _ in range(int(n)) if rng.random() < float(p))


def de_false_escalation_rate(
    p_true: float = 0.05,
    n: int = 1000,
    DE: float = 5.0,
    z: float = 1.96,
    n_sim: int = 20000,
    seed: int = 20261103,
) -> dict[str, Any]:
    if not 0.0 < float(p_true) < 1.0:
        raise CuiError("CUI-E-100", "p_true must be in (0,1)", field="p_true")
    if int(n) <= 0 or int(n_sim) <= 0:
        raise CuiError("CUI-E-100", "n and n_sim must be > 0")
    de = max(1.0, float(DE))
    n_eff = int(round(int(n) / de))
    n_eff = max(1, n_eff)
    rng = random.Random(int(seed))
    corrected_hits = 0
    uncorrected_hits = 0
    for _ in range(int(n_sim)):
        draws = _binom_draw(rng, n_eff, float(p_true))
        p_hat = draws / float(n_eff)
        corrected = p_lower(p_hat, int(n), de, z)
        uncorrected = p_lower(p_hat, int(n), 1.0, z)
        if corrected > float(p_true):
            corrected_hits += 1
        if uncorrected > float(p_true):
            uncorrected_hits += 1
    corrected_rate = corrected_hits / float(n_sim)
    uncorrected_rate = uncorrected_hits / float(n_sim)
    return {
        "p_true": float(p_true),
        "n": int(n),
        "DE": de,
        "n_eff": n_eff,
        "z": float(z),
        "corrected": corrected_rate,
        "uncorrected": uncorrected_rate,
        "corrected_ok": bool(corrected_rate <= 0.05),
        "n_sim": int(n_sim),
        "seed": int(seed),
    }


def _positive_D(value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CuiError("CUI-E-901", "D must be a finite number", field="D")
    d = float(value)
    if not math.isfinite(d) or d <= 0:
        raise CuiError("CUI-E-901", "D must be finite and > 0", field="D")
    return d


def fit_RD(points: Sequence[tuple[float, float]]) -> dict[str, Any]:
    pts = [(_positive_D(d), float(r)) for d, r in points]
    if len(pts) < 3:
        raise CuiError("CUI-E-901", "need at least 3 R(D) points")
    xs = [1.0 / d for d, _ in pts]
    ys = [r for _, r in pts]
    n = len(pts)
    sx = sum(xs)
    sy = sum(ys)
    sxx = sum(x * x for x in xs)
    sxy = sum(x * y for x, y in zip(xs, ys))
    denom = n * sxx - sx * sx
    if abs(denom) < 1e-15:
        raise CuiError("CUI-E-901", "degenerate R(D) fit")
    a = (n * sxy - sx * sy) / denom
    b = (sy - a * sx) / n
    y_mean = sy / n
    ss_tot = sum((y - y_mean) ** 2 for y in ys)
    ss_res = sum((y - (a * x + b)) ** 2 for x, y in zip(xs, ys))
    r2 = 1.0 if ss_tot == 0 else 1.0 - ss_res / ss_tot
    return {
        "a": a,
        "b": b,
        "r2": r2,
        "d_star_hours": d_star(a, b),
        "points": [{"D_hours": d, "R_percent": r} for d, r in pts],
    }


def predict_R(D_hours: float, a: float, b: float) -> float:
    return r_of_d(D_hours, a, b)


def sa_percent(retained_bytes: float, working_set_bytes: float) -> float:
    if float(working_set_bytes) <= 0:
        raise CuiError("CUI-E-100", "working_set_bytes must be > 0", field="working_set_bytes")
    return 100.0 * float(retained_bytes) / float(working_set_bytes)


def identity_99(alpha_ret: float = ALPHA_RET, H_days: float = NINE_NINE_H_DAYS) -> dict[str, Any]:
    return check_nine_nine(alpha_ret, H_days)


def choose_default_D(q: float = 0.90, cap_hours: float = 4.0) -> dict[str, Any]:
    return choose_D_hours(q=q, cap_hours=cap_hours)


def t_star_conditional_report(
    c: float,
    lam: float,
    v: float,
    x_m: float,
    alpha: float,
) -> dict[str, Any]:
    """H1-5: expose T* with its machine-readable ``conditional`` label.

    T* is a magnitude-only conditional value (it depends on the assumed risk
    model c/lam/v/x_m/alpha).  Acceptance gates must use the interval, never a
    hard T* seconds gate; this surface makes that classification explicit
    instead of leaving it to prose.  ``hard_gate_on_tstar_seconds`` is always 0.
    """
    star = t_star_hours(c, lam, v, x_m, alpha)
    return {
        "tstar_hours": star,
        "tstar_label": "conditional",
        "hard_gate_on_tstar_seconds": 0,
        "acceptance_gate_uses_interval_not_tstar": True,
    }
