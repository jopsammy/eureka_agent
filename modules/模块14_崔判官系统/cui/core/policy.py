"""Policy helpers for ``cui.core/1.0.0``.

Product policy (P5/risk/five timepoints) is injected by adapters.  Core only
validates and derives values; it never hardcodes a product threshold.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from ..errors import CuiError

THETA_PERSISTED_KEYS = ("density", "explore_budget", "risk_gain")

D_REF_HOURS = 0.25
D_MIN_HOURS = 0.25
D_MAX_HOURS = 168.0
DEFAULT_D_HOURS = 4.0
DENSITY_MIN = D_REF_HOURS / D_MAX_HOURS
DENSITY_MAX = 1.0

DEFAULT_EXPLORE_BUDGET = 0.0
DEFAULT_RISK_GAIN = 1.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _finite_number(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CuiError("CUI-E-100", f"{field} must be numeric", field=field)
    number = float(value)
    if not math.isfinite(number):
        raise CuiError("CUI-E-100", f"{field} must be finite", field=field)
    return number


def density_from_D(D_hours: float) -> float:
    value = _finite_number(D_hours, "D_hours")
    if value <= 0:
        raise CuiError("CUI-E-100", "D_hours must be > 0", field="D_hours")
    return clamp(D_REF_HOURS / value, DENSITY_MIN, DENSITY_MAX)


def D_from_density(density: float) -> float:
    value = _finite_number(density, "density")
    if value <= 0:
        raise CuiError("CUI-E-100", "density must be > 0", field="density")
    return clamp(D_REF_HOURS / value, D_MIN_HOURS, D_MAX_HOURS)


@dataclass(frozen=True)
class ThetaValidation:
    theta: dict[str, float]
    D_hours: float
    clamp_log: tuple[dict[str, Any], ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "theta": dict(self.theta),
            "D_hours": self.D_hours,
            "clamp_log": [dict(item) for item in self.clamp_log],
        }


def _requested_mandatory(theta: Mapping[str, Any]) -> Iterable[str] | None:
    for key in ("mandatory_checkpoints", "mandatory"):
        if key in theta and theta[key] is not None:
            value = theta[key]
            if not isinstance(value, (list, tuple, set, frozenset)):
                raise CuiError(
                    "CUI-E-100",
                    "mandatory_checkpoints must be a collection",
                    field="theta.mandatory_checkpoints",
                )
            return [str(item) for item in value]
    return None


def _check_ig7(
    theta: Mapping[str, Any],
    mandatory_checkpoints: Iterable[str] | None,
) -> None:
    if mandatory_checkpoints is None:
        return
    baseline = {str(item) for item in mandatory_checkpoints}
    requested = _requested_mandatory(theta)
    if requested is None:
        return
    missing = sorted(baseline - set(requested))
    if missing:
        raise CuiError(
            "CUI-E-407",
            "I-G7 violation: mandatory checkpoints may not be reduced",
            field="theta.mandatory_checkpoints",
            details={"missing": missing},
        )


def validate_theta_ex(
    theta: Mapping[str, Any],
    *,
    mandatory_checkpoints: Iterable[str] | None = None,
    base: Mapping[str, Any] | None = None,
) -> ThetaValidation:
    if not isinstance(theta, Mapping):
        raise CuiError("CUI-E-100", "theta must be an object", field="theta")
    _check_ig7(theta, mandatory_checkpoints)

    base_map = dict(base or {})
    raw_density = theta.get("density", base_map.get("density", density_from_D(DEFAULT_D_HOURS)))
    requested_density = _finite_number(raw_density, "theta.density")
    if requested_density <= 0:
        raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")

    requested_D = D_REF_HOURS / requested_density
    applied_D = clamp(requested_D, D_MIN_HOURS, D_MAX_HOURS)
    applied_density = D_REF_HOURS / applied_D

    explore_raw = theta.get("explore_budget", base_map.get("explore_budget", DEFAULT_EXPLORE_BUDGET))
    risk_raw = theta.get("risk_gain", base_map.get("risk_gain", DEFAULT_RISK_GAIN))
    explore_budget = _finite_number(explore_raw, "theta.explore_budget")
    risk_gain = _finite_number(risk_raw, "theta.risk_gain")
    if explore_budget < 0:
        raise CuiError("CUI-E-100", "theta.explore_budget must be >= 0", field="theta.explore_budget")

    clamp_log: list[dict[str, Any]] = []
    if applied_D != requested_D:
        clamp_log.append(
            {
                "field": "theta.density",
                "requested": requested_density,
                "applied": applied_density,
                "requested_D_hours": requested_D,
                "applied_D_hours": applied_D,
                "range_hours": [D_MIN_HOURS, D_MAX_HOURS],
            }
        )

    return ThetaValidation(
        theta={
            "density": applied_density,
            "explore_budget": explore_budget,
            "risk_gain": risk_gain,
        },
        D_hours=applied_D,
        clamp_log=tuple(clamp_log),
    )


def validate_theta(
    theta: Mapping[str, Any],
    *,
    mandatory_checkpoints: Iterable[str] | None = None,
    base: Mapping[str, Any] | None = None,
) -> dict[str, float]:
    """Return exactly ``{density, explore_budget, risk_gain}``."""

    return dict(
        validate_theta_ex(
            theta,
            mandatory_checkpoints=mandatory_checkpoints,
            base=base,
        ).theta
    )


def derive_D_hours(theta: Mapping[str, Any]) -> float:
    density = _finite_number(theta.get("density", density_from_D(DEFAULT_D_HOURS)), "theta.density")
    if density <= 0:
        raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")
    return clamp(D_REF_HOURS / density, D_MIN_HOURS, D_MAX_HOURS)


def assert_not_reduced(
    requested_mandatory: Iterable[str], baseline: Iterable[str]
) -> None:
    baseline_set = {str(item) for item in baseline}
    requested_set = {str(item) for item in requested_mandatory}
    missing = sorted(baseline_set - requested_set)
    if missing:
        raise CuiError(
            "CUI-E-407",
            "I-G7 violation: mandatory checkpoints may not be reduced",
            field="mandatory_checkpoints",
            details={"missing": missing},
        )


@dataclass(frozen=True)
class RiskPolicyParams:
    """Parameterized risk model (no product constants live in core)."""

    a: float
    b: float
    r_hi: float = 0.70


def r_of_d(D_hours: float, params: RiskPolicyParams) -> float:
    value = _finite_number(D_hours, "D_hours")
    if value <= 0:
        raise CuiError("CUI-E-100", "D_hours must be > 0", field="D_hours")
    return float(params.a) / value + float(params.b)
