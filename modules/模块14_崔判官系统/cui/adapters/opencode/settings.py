"""OpenCode ``SettingsPort`` adapter: read-only, config-injected.

OpenCode has no product settings page (12 §4.1).  Configuration (including the
retention policy) is injected by the host; ``put_settings`` refuses writes with
``CUI-E-906`` rather than re-implementing core ``validate_theta`` semantics in
an adapter.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
from typing import Any, Mapping, Optional

from ...errors import CuiError
from ...types import SettingsView

CONTROL_VERSION = "cui.control/1.0.0"
DEFAULT_RETENTION: dict[str, Any] = {
    "emission_interval_s": 60,
    "horizon_days": 90,
    "keep_last_n_roots": 256,
    "keep_versions_per_path": 7,
    "compression_codec": "zstd-9",
}
D_REF_HOURS = 0.25
D_MIN_HOURS = 0.25
D_MAX_HOURS = 168.0
DEFAULT_D_HOURS = 4.0
DENSITY_MIN = D_REF_HOURS / D_MAX_HOURS
THETA_KEYS = ("density", "explore_budget", "risk_gain")
FIVE_TIMEPOINTS: tuple[str, ...] = (
    "geass_start",
    "geass_end",
    "homura_start",
    "homura_end",
    "gn004_start",
)


def _now() -> str:
    return (
        _dt.datetime.now(_dt.timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _finite(value: Any, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CuiError("CUI-E-100", f"{field} must be numeric", field=field)
    number = float(value)
    if not math.isfinite(number):
        raise CuiError("CUI-E-100", f"{field} must be finite", field=field)
    return number


def _density_from_D(D_hours: float) -> float:
    d = max(D_MIN_HOURS, min(D_MAX_HOURS, float(D_hours)))
    return max(DENSITY_MIN, min(1.0, D_REF_HOURS / d))


def _derive_D(theta: Mapping[str, Any]) -> float:
    density = _finite(theta.get("density", _density_from_D(DEFAULT_D_HOURS)), "theta.density")
    if density <= 0:
        raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")
    return max(D_MIN_HOURS, min(D_MAX_HOURS, D_REF_HOURS / density))


def _infer_preset(D_hours: float) -> str:
    for preset, target in (
        ("conservative", 1.0),
        ("standard", 4.0),
        ("aggressive", 24.0),
    ):
        if abs(D_hours - target) < 1e-6:
            return preset
    return "manual"


class OpenCodeSettings:
    """Read-only settings view derived from an injected config mapping/file."""

    def __init__(
        self,
        *,
        config: Optional[Mapping[str, Any]] = None,
        config_path: Optional[str] = None,
        mandatory_checkpoints: Optional[tuple[str, ...]] = None,
        retention_policy: Optional[Mapping[str, Any]] = None,
    ) -> None:
        self._read_only = True
        self._mandatory = frozenset(
            FIVE_TIMEPOINTS if mandatory_checkpoints is None else mandatory_checkpoints
        )
        self._retention = dict(DEFAULT_RETENTION)
        if retention_policy is not None:
            self._retention.update(dict(retention_policy))

        data: dict[str, Any] = dict(config or {})
        if config_path is not None:
            try:
                with open(config_path, "r", encoding="utf-8") as handle:
                    loaded = json.load(handle)
            except OSError as exc:
                raise CuiError(
                    "CUI-E-200", f"cannot read settings config: {config_path}", field="path"
                ) from exc
            if isinstance(loaded, Mapping):
                data = {**loaded, **data}
        if "retention_policy" in data and retention_policy is None:
            injected = data.get("retention_policy")
            if isinstance(injected, Mapping):
                self._retention.update(dict(injected))

        theta = data.get("theta")
        if not isinstance(theta, Mapping):
            theta = {}
        density = theta.get("density", _density_from_D(DEFAULT_D_HOURS))
        density_number = _finite(density, "theta.density")
        if density_number <= 0:
            raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")
        applied_density = max(DENSITY_MIN, min(1.0, density_number))
        explore = _finite(theta.get("explore_budget", 0.0), "theta.explore_budget")
        if explore < 0:
            raise CuiError(
                "CUI-E-100", "theta.explore_budget must be >= 0", field="theta.explore_budget"
            )
        risk = _finite(theta.get("risk_gain", 1.0), "theta.risk_gain")
        self._theta = {
            "density": applied_density,
            "explore_budget": explore,
            "risk_gain": risk,
        }
        self._clamp_log: list[dict[str, Any]] = []
        if applied_density != density_number:
            self._clamp_log.append(
                {
                    "field": "theta.density",
                    "requested": density_number,
                    "applied": applied_density,
                    "reason": f"density clamped to [{DENSITY_MIN},1.0]",
                }
            )
        if isinstance(data.get("clamp_log"), list):
            for item in data["clamp_log"]:
                if isinstance(item, Mapping):
                    self._clamp_log.append(dict(item))
        self._preset = str(data.get("rpo_preset") or _infer_preset(_derive_D(self._theta)))
        if self._preset not in ("conservative", "standard", "aggressive", "manual"):
            self._preset = _infer_preset(_derive_D(self._theta))
        self._updated_ts = _now()

    # -- SettingsPort ---------------------------------------------------
    def get_settings(self) -> SettingsView:
        D_hours = _derive_D(self._theta)
        return SettingsView(
            schema_version=CONTROL_VERSION,
            rpo_preset=self._preset,
            D_hours=D_hours,
            theta=dict(self._theta),
            five_timepoints=tuple(sorted(self._mandatory)),
            coverage_display="partial",
            clamp_log=tuple(dict(item) for item in self._clamp_log),
            updated_ts=self._updated_ts,
            retention_policy=dict(self._retention),
        )

    def put_settings(self, req: Mapping[str, Any]) -> SettingsView:
        del req
        raise CuiError(
            "CUI-E-906",
            "opencode settings are read-only (config-file injected)",
            field="settings",
        )

    def mandatory_checkpoints(self) -> frozenset[str]:
        return frozenset(self._mandatory)


__all__ = ["OpenCodeSettings", "THETA_KEYS", "FIVE_TIMEPOINTS"]
