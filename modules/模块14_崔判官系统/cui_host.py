from __future__ import annotations

import datetime as _dt
import math
from dataclasses import dataclass, field
from typing import Any, Mapping

from cui_contract import (
    CAP_BITS,
    CAP_LEVELS,
    CONTROL_VERSION,
    D_DEFAULT_HOURS,
    D_MAX_HOURS,
    D_MIN_HOURS,
    D_REF_HOURS,
    DENSITY_MIN,
    FIVE_TIMEPOINTS,
    MANDATORY_CHECKPOINTS_BASELINE,
    R_HI,
    CheckpointRef,
    CuiError,
    D_from_density,
    density_from_D,
    mandatory_checkpoints,
    validate_D,
    validate_theta,
)

PRESET_D = {"conservative": 1.0, "standard": 4.0, "aggressive": 24.0}
PRESETS = frozenset({"conservative", "standard", "aggressive", "manual"})
COVERAGE_STATUSES = ("complete", "partial", "undecidable")


def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _all_none() -> dict[str, str]:
    return {k: "none" for k in CAP_BITS}


def normalize_cap(cap: Any) -> dict[str, str]:
    if not isinstance(cap, Mapping) or len(cap) != len(CAP_BITS) or set(cap.keys()) != set(CAP_BITS):
        return _all_none()
    out: dict[str, str] = {}
    for k in CAP_BITS:
        v = cap.get(k)
        if v not in CAP_LEVELS:
            return _all_none()
        out[k] = str(v)
    return out


def cap_illegal(cap: Any) -> bool:
    if not isinstance(cap, Mapping):
        return True
    if len(cap) != len(CAP_BITS) or set(cap.keys()) != set(CAP_BITS):
        return True
    return any(cap.get(k) not in CAP_LEVELS for k in CAP_BITS)


def cap_eff(declared: Any, measured: Any) -> dict[str, str]:
    if cap_illegal(declared) or cap_illegal(measured):
        return _all_none()
    d = normalize_cap(declared)
    m = normalize_cap(measured)
    out = {k: (d[k] if CAP_LEVELS[d[k]] <= CAP_LEVELS[m[k]] else m[k]) for k in CAP_BITS}
    if out["target_decl"] == "full":
        out["target_decl"] = "partial"
    return out


def cap_eff_with_code(declared: Any, measured: Any) -> dict[str, Any]:
    illegal = cap_illegal(declared) or cap_illegal(measured)
    return {
        "cap_eff": _all_none() if illegal else cap_eff(declared, measured),
        "illegal": illegal,
        "error_code": "CUI-E-405" if illegal else None,
    }


def self_report_downgrade(self_report: Mapping[str, Any] | None) -> dict[str, Any]:
    report = dict(self_report or {})
    present = bool(report)
    return {
        "target_decl": "partial" if report.get("target_decl") is not None else "none",
        "workspace_scope": "partial" if report.get("workspace_scope") is not None else "none",
        "action_profile": "partial" if report.get("action_profile") is not None else "none",
        "trusted": False,
        "participates_in_safety_decision": False,
        "error_code": "CUI-E-402" if present else None,
    }


def safety_verdict(
    cap: Mapping[str, str],
    risk_lower: float = 0.0,
    risk_upper: float = 0.0,
    self_report: Mapping[str, Any] | None = None,
) -> str:
    del self_report
    c = normalize_cap(cap)
    if c["verify"] == "none" and c["watcher"] == "full":
        return "PROTECT"
    if c["pre_image"] == "none":
        return "PROTECT"
    if float(risk_upper) >= R_HI:
        return "PROTECT"
    if float(risk_lower) >= R_HI:
        return "PROTECT"
    if all(v == "full" for v in c.values()):
        return "ALLOW"
    return "PROTECT"


def self_report_participation_count(
    cap: Mapping[str, str],
    risk_lower: float = 0.0,
    risk_upper: float = 0.0,
    self_report: Mapping[str, Any] | None = None,
) -> int:
    if self_report is None:
        return 0
    with_report = safety_verdict(cap, risk_lower, risk_upper, self_report=self_report)
    without_report = safety_verdict(cap, risk_lower, risk_upper)
    return 0 if with_report == without_report else 1


def checkpoint_ref(seq: int, root: str, manifest_oid: str | None = None, coverage: str | None = None) -> CheckpointRef:
    if int(seq) < 0:
        raise CuiError("CUI-E-100", "seq must be >= 0", field="seq")
    return CheckpointRef(root=str(root), seq=int(seq), manifest_oid=manifest_oid, coverage=coverage)


def five_timepoint(
    seq: int,
    trigger: str,
    agent: str | None,
    coverage: str = "complete",
) -> dict[str, Any]:
    if trigger not in FIVE_TIMEPOINTS:
        raise CuiError("CUI-E-407", "trigger is not a mandatory five-timepoint", field="trigger")
    if coverage not in COVERAGE_STATUSES:
        raise CuiError("CUI-E-100", "invalid coverage", field="coverage")
    if int(seq) < 0:
        raise CuiError("CUI-E-100", "seq must be >= 0", field="seq")
    if agent is None:
        coverage = "partial" if coverage == "complete" else coverage
    return {
        "schema_version": CONTROL_VERSION,
        "seq": int(seq),
        "trigger": trigger,
        "agent": agent,
        "mandatory": True,
        "coverage": coverage,
        "ts": _now(),
    }


def _density_invalid(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return True
    v = float(value)
    return (not math.isfinite(v)) or v <= 0.0


@dataclass
class SettingsStore:
    theta: dict[str, Any] = field(
        default_factory=lambda: {
            "density": density_from_D(D_DEFAULT_HOURS),
            "explore_budget": 0,
            "risk_gain": 1.0,
            "mandatory_checkpoints": tuple(sorted(FIVE_TIMEPOINTS)),
        }
    )
    rpo_preset: str = "standard"
    clamp_log: list[dict[str, Any]] = field(default_factory=list)
    updated_ts: str = field(default_factory=_now)

    def _derive_D(self) -> float:
        rho = float(self.theta.get("density", density_from_D(D_DEFAULT_HOURS)))
        return D_from_density(rho)

    def coverage_probability(self, D_hours: float, mu_ln_s: float = 7.20, sigma_ln_s: float = 1.90) -> float:
        from statistics import NormalDist

        d = validate_D(D_hours)
        z = (math.log(d * 3600.0) - float(mu_ln_s)) / float(sigma_ln_s)
        return float(NormalDist().cdf(z))

    def get_settings(self) -> dict[str, Any]:
        rho = float(self.theta.get("density", density_from_D(D_DEFAULT_HOURS)))
        rho = max(DENSITY_MIN, min(1.0, rho))
        d = validate_D(D_REF_HOURS / rho)
        theta_view = dict(self.theta)
        theta_view["density"] = rho
        five = {k: True for k in FIVE_TIMEPOINTS}
        five["mandatory_digest"] = ",".join(sorted(mandatory_checkpoints(theta_view)))
        return {
            "schema_version": CONTROL_VERSION,
            "rpo_preset": self.rpo_preset,
            "D_hours": d,
            "theta": theta_view,
            "five_timepoints": five,
            "coverage_display": {
                "D_hours": d,
                "probability": self.coverage_probability(d),
                "sample_n": 764,
                "basis": "LogNormal(mu=7.20,sigma=1.90) ln(seconds)",
                "status": "partial",
            },
            "clamp_log": list(self.clamp_log),
            "updated_ts": self.updated_ts,
        }

    def put_settings(self, request: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(request, Mapping):
            raise CuiError("CUI-E-100", "request must be an object")
        version = request.get("schema_version", CONTROL_VERSION)
        if version != CONTROL_VERSION:
            raise CuiError("CUI-E-108", "schema version mismatch", field="schema_version")
        preset = str(request.get("rpo_preset", self.rpo_preset))
        if preset not in PRESETS:
            raise CuiError("CUI-E-100", "invalid rpo_preset", field="rpo_preset")

        theta_req = request.get("theta") or {}
        if not isinstance(theta_req, Mapping):
            raise CuiError("CUI-E-100", "theta must be an object", field="theta")

        events: list[dict[str, Any]] = []
        clamp_records: list[dict[str, Any]] = []
        requested_density: float | None = None

        if "density" in theta_req:
            raw_density = theta_req.get("density")
            if _density_invalid(raw_density):
                requested_density = density_from_D(D_DEFAULT_HOURS)
                preset = "standard"
                events.append(
                    {
                        "event": "settings.rejected",
                        "field": "theta.density",
                        "value": raw_density,
                        "error_code": "CUI-E-100",
                        "fallback_density": requested_density,
                        "fallback_D_hours": D_DEFAULT_HOURS,
                    }
                )
            else:
                requested_density = float(raw_density)
        else:
            requested_field = "manual_D_hours" if preset == "manual" else "D"
            if preset == "manual":
                requested_D = request.get("manual_D_hours")
                if requested_D is None:
                    raise CuiError("CUI-E-100", "manual_D_hours required for manual", field="manual_D_hours")
            else:
                requested_D = PRESET_D[preset]
            try:
                applied_D = validate_D(requested_D)
            except CuiError as exc:
                if exc.code != "CUI-E-100":
                    raise
                applied_D = D_DEFAULT_HOURS
                preset = "standard"
                events.append(
                    {
                        "event": "settings.rejected",
                        "field": requested_field,
                        "value": requested_D,
                        "error_code": exc.code,
                        "fallback_D_hours": applied_D,
                    }
                )
            else:
                try:
                    raw_D = float(requested_D)
                except (TypeError, ValueError):
                    raw_D = applied_D
                if math.isfinite(raw_D) and raw_D != applied_D:
                    record = {
                        "requested_D_hours": raw_D,
                        "applied_D_hours": applied_D,
                        "reason": "D clamped to [0.25,168]",
                    }
                    clamp_records.append(record)
                    events.append({"event": "settings.clamped", **record})
            requested_density = density_from_D(applied_D)

        requested_theta = dict(self.theta)
        requested_theta.pop("density_clamped", None)
        for key in ("explore_budget", "risk_gain", "mandatory_checkpoints"):
            if key in theta_req:
                requested_theta[key] = theta_req[key]
            elif key in request:
                requested_theta[key] = request[key]
        requested_theta["density"] = requested_density
        validated = validate_theta(requested_theta)

        marker = validated.get("density_clamped")
        if isinstance(marker, Mapping):
            record = {
                "requested_density": marker.get("requested"),
                "applied_density": marker.get("applied"),
                "reason": f"density clamped to [{DENSITY_MIN},1.0]",
            }
            clamp_records.append(record)
            events.append({"event": "settings.clamped", **record})

        from_value = dict(self.theta)
        self.theta = validated
        self.rpo_preset = preset
        self.updated_ts = _now()
        self.clamp_log.extend(clamp_records)
        events.append(
            {
                "event": "settings.changed",
                "from": from_value,
                "to": dict(self.theta),
                "applied_theta": dict(self.theta),
                "derived_D_hours": self._derive_D(),
                "ts": self.updated_ts,
            }
        )
        return {"view": self.get_settings(), "events": events}


def reject_mandatory_reduction(
    requested: Mapping[str, Any] | Any,
    baseline: frozenset[str] = MANDATORY_CHECKPOINTS_BASELINE,
) -> dict[str, Any]:
    if isinstance(requested, Mapping):
        mandatory = requested.get("mandatory_checkpoints", baseline)
    else:
        mandatory = requested
    if not isinstance(mandatory, (list, tuple, set, frozenset)):
        raise CuiError("CUI-E-100", "mandatory_checkpoints must be a collection", field="mandatory_checkpoints")
    present = {str(x) for x in mandatory}
    missing = sorted(set(baseline) - present)
    if missing:
        raise CuiError("CUI-E-407", "I-G7 violation", field="mandatory_checkpoints", details={"missing": missing})
    extra = sorted(present - set(baseline))
    return {"pass": True, "count": len(present & set(baseline)), "mandatory_count": len(present & set(baseline)), "extra": extra}
