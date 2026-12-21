"""eurekaagent ``SettingsPort`` adapter (three presets + manual + clamp).

Only the three theta keys are ever persisted (``density`` / ``explore_budget`` /
``risk_gain``); ``D_hours`` is derived from ``density`` and is never stored.
Five mandatory timepoints are a read-only baseline (I-G7); a request that would
drop any of them raises ``CUI-E-407`` and is not written.
"""

from __future__ import annotations

import datetime as _dt
import json
import math
import os
from typing import Any, Callable, Mapping, Optional

from ...errors import CuiError
from ...types import SettingsView

CONTROL_VERSION = "cui.control/1.0.0"
D_REF_HOURS = 0.25
D_DEFAULT_HOURS = 4.0
D_MIN_HOURS = 0.25
D_MAX_HOURS = 168.0
DENSITY_MIN = D_REF_HOURS / D_MAX_HOURS
THETA_PERSISTED_KEYS = ("density", "explore_budget", "risk_gain")

PRESET_D_HOURS = {"conservative": 1.0, "standard": 4.0, "aggressive": 24.0}
PRESETS = ("conservative", "standard", "aggressive", "manual")
FIVE_TIMEPOINTS: tuple[str, ...] = (
    "geass_start",
    "geass_end",
    "homura_start",
    "homura_end",
    "gn004_start",
)
MANDATORY_BASELINE = frozenset(FIVE_TIMEPOINTS)

# P5 product defaults live in the adapter, never in core (_contract §17.3).
P5_RETENTION: dict[str, Any] = {
    "emission_interval_s": 60,
    "horizon_days": 90,
    "keep_last_n_roots": 90,
    "keep_versions_per_path": 7,
    "compression_codec": "zstd-9",
}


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
    density = _finite(
        theta.get("density", _density_from_D(D_DEFAULT_HOURS)), "theta.density"
    )
    if density <= 0:
        raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")
    return max(D_MIN_HOURS, min(D_MAX_HOURS, D_REF_HOURS / density))


def _infer_preset(D_hours: float) -> str:
    for preset, target in PRESET_D_HOURS.items():
        if abs(D_hours - target) < 1e-6:
            return preset
    return "manual"


def _theta_only(theta: Mapping[str, Any]) -> dict[str, float]:
    return {key: float(theta[key]) for key in THETA_PERSISTED_KEYS if key in theta}


class EurekaSettings:
    """``SettingsPort`` for the product host; persistence is theta-only."""

    def __init__(
        self,
        *,
        store_path: Optional[str] = None,
        mandatory_checkpoints: Optional[tuple[str, ...]] = None,
        retention_policy: Optional[Mapping[str, Any]] = None,
        audit_sink: Optional[Callable[[Mapping[str, Any]], None]] = None,
        initial_theta: Optional[Mapping[str, Any]] = None,
    ) -> None:
        self._store_path = os.path.abspath(store_path) if store_path else None
        self._mandatory = frozenset(
            FIVE_TIMEPOINTS if mandatory_checkpoints is None else mandatory_checkpoints
        )
        self._retention = dict(P5_RETENTION)
        if retention_policy is not None:
            self._retention.update(dict(retention_policy))
        self._audit_sink = audit_sink
        self.audit: list[dict[str, Any]] = []
        self._clamp_log: list[dict[str, Any]] = []

        theta = {
            "density": _density_from_D(D_DEFAULT_HOURS),
            "explore_budget": 0.0,
            "risk_gain": 1.0,
        }
        if initial_theta:
            theta.update(_theta_only(initial_theta))
        if self._store_path is not None:
            self._load(theta)
        self._theta = self._validated_theta(theta)
        self._preset = _infer_preset(_derive_D(self._theta))
        self._updated_ts = _now()

    # -- persistence ----------------------------------------------------
    def _load(self, theta: dict[str, float]) -> None:
        if not self._store_path or not os.path.exists(self._store_path):
            return
        try:
            with open(self._store_path, "r", encoding="utf-8") as handle:
                payload = json.load(handle)
        except OSError as exc:
            raise CuiError(
                "CUI-E-200", f"cannot read settings store: {self._store_path}", field="path"
            ) from exc
        except (TypeError, ValueError) as exc:
            raise CuiError(
                "CUI-E-108", "settings store is not valid JSON", field="path"
            ) from exc
        if not isinstance(payload, Mapping):
            raise CuiError("CUI-E-108", "settings store must be an object", field="path")
        saved = payload.get("theta")
        if isinstance(saved, Mapping):
            theta.update(_theta_only(saved))
        if isinstance(payload.get("clamp_log"), list):
            self._clamp_log = [
                dict(item) for item in payload["clamp_log"] if isinstance(item, Mapping)
            ]

    def _persist(self) -> None:
        if not self._store_path:
            return
        parent = os.path.dirname(self._store_path)
        if parent:
            os.makedirs(parent, exist_ok=True)
        payload = {"theta": _theta_only(self._theta)}
        temporary = self._store_path + ".tmp"
        try:
            with open(temporary, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, ensure_ascii=False, sort_keys=True)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self._store_path)
        except OSError as exc:
            raise CuiError(
                "CUI-E-200", f"cannot persist settings: {self._store_path}", field="path"
            ) from exc

    def persisted_payload(self) -> dict[str, Any]:
        if not self._store_path or not os.path.exists(self._store_path):
            return {}
        with open(self._store_path, "r", encoding="utf-8") as handle:
            return json.load(handle)

    # -- helpers --------------------------------------------------------
    def _validated_theta(self, theta: Mapping[str, Any]) -> dict[str, float]:
        density = _finite(theta.get("density"), "theta.density")
        if density <= 0:
            raise CuiError("CUI-E-100", "theta.density must be > 0", field="theta.density")
        density = max(DENSITY_MIN, min(1.0, density))
        explore = _finite(theta.get("explore_budget", 0.0), "theta.explore_budget")
        if explore < 0:
            raise CuiError(
                "CUI-E-100", "theta.explore_budget must be >= 0", field="theta.explore_budget"
            )
        risk = _finite(theta.get("risk_gain", 1.0), "theta.risk_gain")
        return {
            "density": density,
            "explore_budget": explore,
            "risk_gain": risk,
        }

    def _emit(self, event: Mapping[str, Any]) -> None:
        record = dict(event)
        self.audit.append(record)
        if self._audit_sink is not None:
            self._audit_sink(record)

    def _record_rejection(
        self,
        *,
        field: str,
        value: Any,
        error_code: str,
        fallback_D_hours: float,
    ) -> dict[str, Any]:
        record = {
            "event": "settings.rejected",
            "field": field,
            "value": value,
            "error_code": error_code,
            "fallback_D_hours": fallback_D_hours,
        }
        self._clamp_log.append(dict(record))
        self._emit(record)
        return record

    def _record_clamp(
        self, *, requested_D_hours: float, applied_D_hours: float, reason: str
    ) -> dict[str, Any]:
        record = {
            "event": "settings.clamped",
            "requested_D_hours": requested_D_hours,
            "applied_D_hours": applied_D_hours,
            "reason": reason,
        }
        self._clamp_log.append(dict(record))
        self._emit(record)
        return record

    def _check_ig7(self, requested: Any) -> None:
        if requested is None:
            return
        if not isinstance(requested, (list, tuple, set, frozenset)):
            raise CuiError(
                "CUI-E-100",
                "mandatory_checkpoints must be a collection",
                field="theta.mandatory_checkpoints",
            )
        present = {str(item) for item in requested}
        missing = sorted(self._mandatory - present)
        if missing:
            self._record_rejection(
                field="theta.mandatory_checkpoints",
                value=list(requested),
                error_code="CUI-E-407",
                fallback_D_hours=_derive_D(self._theta),
            )
            raise CuiError(
                "CUI-E-407",
                "I-G7 violation: mandatory checkpoints may not be reduced",
                field="theta.mandatory_checkpoints",
                details={"missing": missing},
            )

    # -- SettingsPort ---------------------------------------------------
    def get_settings(self) -> SettingsView:
        return SettingsView(
            schema_version=CONTROL_VERSION,
            rpo_preset=self._preset,
            D_hours=_derive_D(self._theta),
            theta=dict(self._theta),
            five_timepoints=tuple(sorted(self._mandatory)),
            coverage_display="partial",
            clamp_log=tuple(dict(item) for item in self._clamp_log),
            updated_ts=self._updated_ts,
            retention_policy=dict(self._retention),
        )

    def put_settings(self, req: Mapping[str, Any]) -> SettingsView:
        if not isinstance(req, Mapping):
            raise CuiError("CUI-E-100", "request must be an object", field="request")
        version = req.get("schema_version", CONTROL_VERSION)
        if version != CONTROL_VERSION:
            raise CuiError(
                "CUI-E-108", "schema version mismatch", field="schema_version"
            )

        theta_req = req.get("theta") or {}
        if not isinstance(theta_req, Mapping):
            raise CuiError("CUI-E-100", "theta must be an object", field="theta")

        preset = str(req.get("rpo_preset", self._preset))
        if preset not in PRESETS:
            raise CuiError("CUI-E-100", "invalid rpo_preset", field="rpo_preset")

        self._check_ig7(theta_req.get("mandatory_checkpoints", req.get("mandatory_checkpoints")))

        from_theta = dict(self._theta)
        events: list[dict[str, Any]] = []
        rejected = False
        requested_D: Optional[float] = None

        if "density" in theta_req:
            raw = theta_req.get("density")
            if self._invalid(raw):
                self._record_rejection(
                    field="theta.density",
                    value=raw,
                    error_code="CUI-E-100",
                    fallback_D_hours=D_DEFAULT_HOURS,
                )
                rejected = True
                preset = "standard"
            else:
                requested_D = D_REF_HOURS / float(raw)
        else:
            if preset == "manual":
                if "manual_D_hours" in req:
                    requested_D = req.get("manual_D_hours")
                elif "D_hours" in req:
                    requested_D = req.get("D_hours")
                else:
                    raise CuiError(
                        "CUI-E-100",
                        "manual_D_hours required for manual preset",
                        field="manual_D_hours",
                    )
            else:
                requested_D = PRESET_D_HOURS[preset]

        if not rejected:
            assert requested_D is not None
            if self._invalid(requested_D):
                field = "manual_D_hours" if "manual_D_hours" in req else "D"
                self._record_rejection(
                    field=field,
                    value=requested_D,
                    error_code="CUI-E-100",
                    fallback_D_hours=D_DEFAULT_HOURS,
                )
                rejected = True
                preset = "standard"
            else:
                raw_D = float(requested_D)
                applied_D = max(D_MIN_HOURS, min(D_MAX_HOURS, raw_D))
                if applied_D != raw_D:
                    self._record_clamp(
                        requested_D_hours=raw_D,
                        applied_D_hours=applied_D,
                        reason="D clamped to [0.25h,168h]",
                    )
                requested_D = applied_D

        if rejected or requested_D is None:
            applied_D = D_DEFAULT_HOURS
        else:
            applied_D = requested_D
        density = _density_from_D(applied_D)

        explore_raw = theta_req.get(
            "explore_budget", req.get("explore_budget", self._theta["explore_budget"])
        )
        risk_raw = theta_req.get(
            "risk_gain", req.get("risk_gain", self._theta["risk_gain"])
        )
        explore = _finite(explore_raw, "theta.explore_budget")
        if explore < 0:
            raise CuiError(
                "CUI-E-100", "theta.explore_budget must be >= 0", field="theta.explore_budget"
            )
        risk = _finite(risk_raw, "theta.risk_gain")

        new_theta = {
            "density": density,
            "explore_budget": explore,
            "risk_gain": risk,
        }
        self._theta = new_theta
        self._preset = preset if not rejected else "standard"
        self._updated_ts = _now()
        self._persist()

        changed = {
            "event": "settings.changed",
            "from": from_theta,
            "to": dict(new_theta),
            "applied_theta": dict(new_theta),
            "derived_D_hours": _derive_D(new_theta),
            "ts": self._updated_ts,
        }
        self._emit(changed)
        events.append(changed)

        # Re-emit clamp/reject records through the returned view's clamp_log;
        # the audit stream already contains them in order.
        del events
        return self.get_settings()

    @staticmethod
    def _invalid(value: Any) -> bool:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return True
        number = float(value)
        return (not math.isfinite(number)) or number <= 0.0

    def mandatory_checkpoints(self) -> frozenset[str]:
        return frozenset(self._mandatory)

    # -- convenience ----------------------------------------------------
    def set_preset(
        self, preset: str, manual_D_hours: Optional[float] = None
    ) -> SettingsView:
        request: dict[str, Any] = {
            "schema_version": CONTROL_VERSION,
            "rpo_preset": preset,
        }
        if preset == "manual":
            request["manual_D_hours"] = manual_D_hours
        return self.put_settings(request)

    def five_timepoint_count(self) -> int:
        return len(self._mandatory)


__all__ = [
    "EurekaSettings",
    "PRESET_D_HOURS",
    "PRESETS",
    "THETA_PERSISTED_KEYS",
    "FIVE_TIMEPOINTS",
    "P5_RETENTION",
]
