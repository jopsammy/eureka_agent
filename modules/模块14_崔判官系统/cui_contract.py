from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any, Mapping

TRACK_A_VERSION = "cui.trackA/1.0.0"
SIGNALS_VERSION = "cui.signals/1.0.0"
DJCT_VERSION = "cui.djct/1.0.0"
CONTROL_VERSION = "cui.control/1.0.0"

D_REF_HOURS = 0.25
D_DEFAULT_HOURS = 4.0
D_MIN_HOURS = 0.25
D_MAX_HOURS = 168.0
DENSITY_MIN = D_REF_HOURS / D_MAX_HOURS
D_UNITS = ("D_rpo", "D_gap", "D_q", "D_exp")
NINE_NINE = 9.912
NINE_NINE_H_DAYS = 90.0
ALPHA_RET = NINE_NINE * 2.0 / (NINE_NINE_H_DAYS * 100.0)
R_HI = 0.70

COVERAGE_VALUES = ("complete", "partial", "undecidable")
CAP_LEVELS = {"none": 0, "partial": 1, "full": 2}
CAP_BITS = (
    "watcher",
    "pre_image",
    "verify",
    "cmd_text",
    "privilege",
    "target_decl",
    "boundary",
    "cost_probe",
)
FIVE_TIMEPOINTS = (
    "geass_start",
    "geass_end",
    "homura_start",
    "homura_end",
    "gn004_start",
)
MANDATORY_CHECKPOINTS_BASELINE = frozenset(FIVE_TIMEPOINTS)

#: W87 — 人类发起新回合的起点（prompt 受理、行动前）。与上列五时点**并列**
#: （co-equal），但**只追加、不减**：它不属于强制五时点集合，永不缩减
#: ``MANDATORY_CHECKPOINTS_BASELINE``（I-G7）。
TURN_START_TIMEPOINT = "turn_start"

ERROR_CODES: dict[str, dict[str, Any]] = {
    "CUI-E-100": {"name": "invalid_argument", "status": 400, "retry": "no"},
    "CUI-E-101": {"name": "path_outside_worktree", "status": 400, "retry": "no"},
    "CUI-E-102": {"name": "path_traversal", "status": 400, "retry": "no"},
    "CUI-E-103": {"name": "symlink_or_junction", "status": 409, "retry": "no"},
    "CUI-E-104": {"name": "unc_path", "status": 400, "retry": "no"},
    "CUI-E-105": {"name": "ads_path", "status": 400, "retry": "no"},
    "CUI-E-106": {"name": "path_case_collision", "status": 409, "retry": "no"},
    "CUI-E-107": {"name": "invalid_encoding", "status": 400, "retry": "no"},
    "CUI-E-108": {"name": "invalid_schema_or_version", "status": 400, "retry": "no"},
    "CUI-E-109": {"name": "invalid_oid_length", "status": 400, "retry": "no"},
    "CUI-E-110": {"name": "clamped_warning", "status": 200, "retry": "no"},
    "CUI-E-200": {"name": "io_error", "status": 500, "retry": "backoff"},
    "CUI-E-201": {"name": "fsync_failed", "status": 500, "retry": "backoff"},
    "CUI-E-202": {"name": "cas_miss", "status": 409, "retry": "no"},
    "CUI-E-203": {"name": "oid_mismatch", "status": 409, "retry": "no"},
    "CUI-E-204": {"name": "blob_too_large", "status": 413, "retry": "no"},
    "CUI-E-205": {"name": "atomic_rename_failed", "status": 500, "retry": "backoff"},
    "CUI-E-206": {"name": "db_busy", "status": 503, "retry": "backoff"},
    "CUI-E-207": {"name": "db_corrupt", "status": 500, "retry": "no"},
    "CUI-E-208": {"name": "disk_full", "status": 507, "retry": "no"},
    "CUI-E-209": {"name": "invalid_tree_or_manifest", "status": 409, "retry": "no"},
    "CUI-E-210": {"name": "oid_collision", "status": 409, "retry": "no"},
    "CUI-E-300": {"name": "journal_corrupt", "status": 500, "retry": "no"},
    "CUI-E-301": {"name": "crc_mismatch", "status": 500, "retry": "no"},
    "CUI-E-302": {"name": "seq_gap", "status": 409, "retry": "no"},
    "CUI-E-303": {"name": "seq_diverged", "status": 409, "retry": "no"},
    "CUI-E-304": {"name": "root_unresolved", "status": 409, "retry": "no"},
    "CUI-E-305": {"name": "replay_failed", "status": 500, "retry": "backoff"},
    "CUI-E-306": {"name": "torn_tail", "status": 200, "retry": "no"},
    "CUI-E-307": {"name": "watermark_regression", "status": 409, "retry": "no"},
    "CUI-E-308": {"name": "journal_append_failed", "status": 500, "retry": "backoff"},
    "CUI-E-400": {"name": "unauthorized", "status": 403, "retry": "no"},
    "CUI-E-401": {"name": "capability_invalid", "status": 403, "retry": "no"},
    "CUI-E-402": {"name": "self_report_downgraded", "status": 200, "retry": "no"},
    "CUI-E-403": {"name": "scope_breach", "status": 409, "retry": "no"},
    "CUI-E-404": {"name": "protected_path", "status": 403, "retry": "no"},
    "CUI-E-405": {"name": "cap_illegal", "status": 400, "retry": "no"},
    "CUI-E-406": {"name": "signature_invalid", "status": 403, "retry": "no"},
    "CUI-E-407": {"name": "ig7_violation", "status": 409, "retry": "no"},
    "CUI-E-500": {"name": "budget_disk", "status": 507, "retry": "no"},
    "CUI-E-501": {"name": "budget_memory", "status": 503, "retry": "no"},
    "CUI-E-502": {"name": "fd_exhausted", "status": 503, "retry": "backoff"},
    "CUI-E-503": {"name": "rate_limited", "status": 429, "retry": "backoff"},
    "CUI-E-504": {"name": "deadline_exceeded", "status": 504, "retry": "no"},
    "CUI-E-505": {"name": "rss_guard", "status": 503, "retry": "no"},
    "CUI-E-506": {"name": "service_unavailable", "status": 503, "retry": "backoff"},
    "CUI-E-507": {"name": "queue_overflow", "status": 503, "retry": "backoff"},
    "CUI-E-508": {"name": "gc_paused", "status": 200, "retry": "no"},
    "CUI-E-900": {"name": "partial", "status": 200, "retry": "-"},
    "CUI-E-901": {"name": "undecidable", "status": 200, "retry": "-"},
    "CUI-E-902": {"name": "missing_signal", "status": 200, "retry": "-"},
    "CUI-E-903": {"name": "ambiguous_effect", "status": 200, "retry": "-"},
    "CUI-E-904": {"name": "clock_skew", "status": 200, "retry": "-"},
    "CUI-E-905": {"name": "partition_cold_only", "status": 200, "retry": "-"},
    "CUI-E-906": {"name": "platform_unsupported", "status": 501, "retry": "no"},
    "CUI-E-907": {"name": "missing_pi_interval", "status": 200, "retry": "-"},
}

PROTECTED_PREFIXES = (
    "public/",
    ".eureka/",
    "opencode/",
    "cherry-studio-v1.9/",
    "vscode/",
    ".trae/rules/",
)


class CuiError(Exception):
    def __init__(
        self,
        code: str,
        message: str = "",
        field: str | None = None,
        coverage: str | None = None,
        details: Mapping[str, Any] | None = None,
    ) -> None:
        if code not in ERROR_CODES:
            raise ValueError(f"unknown error code: {code}")
        super().__init__(message or ERROR_CODES[code]["name"])
        self.code = code
        self.status = int(ERROR_CODES[code]["status"])
        self.retry = str(ERROR_CODES[code]["retry"])
        self.field = field
        self.coverage = coverage
        self.details = dict(details or {})

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "code": self.code,
            "name": ERROR_CODES[self.code]["name"],
            "status": self.status,
            "retry": self.retry,
            "message": str(self),
        }
        if self.field is not None:
            out["field"] = self.field
        if self.coverage is not None:
            out["coverage"] = self.coverage
        if self.details:
            out["details"] = self.details
        return out


@dataclass(frozen=True)
class CheckpointRef:
    root: str
    seq: int
    manifest_oid: str | None = None
    coverage: str | None = None

    def projection(self) -> dict[str, Any]:
        return {"root": self.root, "seq": self.seq}

    def full(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "seq": self.seq,
            "manifest_oid": self.manifest_oid,
            "coverage": self.coverage,
        }


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def validate_D(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise CuiError("CUI-E-100", "D must be a finite number", field="D")
    d = float(value)
    if not math.isfinite(d) or d <= 0:
        raise CuiError("CUI-E-100", "D must be finite and > 0", field="D")
    return clamp(d, D_MIN_HOURS, D_MAX_HOURS)


def density_from_D(D_hours: float) -> float:
    d = validate_D(D_hours)
    return clamp(D_REF_HOURS / d, DENSITY_MIN, 1.0)


def D_from_density(density: float) -> float:
    if isinstance(density, bool) or not isinstance(density, (int, float)):
        raise CuiError("CUI-E-100", "density must be a finite number", field="density")
    rho = float(density)
    if not math.isfinite(rho) or rho <= 0:
        raise CuiError("CUI-E-100", "density must be finite and > 0", field="density")
    rho = clamp(rho, DENSITY_MIN, 1.0)
    return clamp(D_REF_HOURS / rho, D_MIN_HOURS, D_MAX_HOURS)


def validate_theta(theta: Mapping[str, Any], baseline: frozenset[str] = MANDATORY_CHECKPOINTS_BASELINE) -> dict[str, Any]:
    raw = dict(theta)
    density = raw.get("density", density_from_D(D_DEFAULT_HOURS))
    if isinstance(density, bool) or not isinstance(density, (int, float)):
        raise CuiError("CUI-E-100", "theta.density must be numeric", field="theta.density")
    rho = float(density)
    if not math.isfinite(rho) or rho <= 0:
        raise CuiError("CUI-E-100", "theta.density must be finite and > 0", field="theta.density")
    mandatory = raw.get("mandatory_checkpoints")
    if mandatory is None:
        mandatory_set = set(baseline)
    else:
        if not isinstance(mandatory, (list, tuple, set, frozenset)):
            raise CuiError("CUI-E-100", "mandatory_checkpoints must be a collection", field="theta.mandatory_checkpoints")
        mandatory_set = {str(x) for x in mandatory}
    missing = sorted(set(baseline) - mandatory_set)
    if missing:
        raise CuiError(
            "CUI-E-407",
            "I-G7 violation: mandatory checkpoints may not be reduced",
            field="theta.mandatory_checkpoints",
            details={"missing": missing},
        )
    extra = sorted(mandatory_set - set(baseline))
    applied_density = clamp(rho, DENSITY_MIN, 1.0)
    out = dict(raw)
    out["density"] = applied_density
    out["mandatory_checkpoints"] = tuple(sorted(mandatory_set))
    out["speculative_checkpoints"] = tuple(extra)
    if applied_density != rho:
        out["density_clamped"] = {"requested": rho, "applied": applied_density}
    return out


def mandatory_checkpoints(theta: Mapping[str, Any] | None = None) -> frozenset[str]:
    if theta is None:
        return MANDATORY_CHECKPOINTS_BASELINE
    validated = validate_theta(theta)
    return frozenset(validated["mandatory_checkpoints"])


def is_protected_path(path: str) -> bool:
    normalized = path.replace("\\", "/")
    while normalized.startswith("./"):
        normalized = normalized[2:]
    return any(normalized == p[:-1] or normalized.startswith(p) for p in PROTECTED_PREFIXES)


def check_nine_nine(alpha_ret: float = ALPHA_RET, H_days: float = NINE_NINE_H_DAYS) -> dict[str, Any]:
    rhs = float(alpha_ret) * float(H_days) * 100.0 / 2.0
    return {"rhs": rhs, "ok": abs(rhs - NINE_NINE) / NINE_NINE <= 1e-3}


def r_of_d(D_hours: float, a: float, b: float) -> float:
    if isinstance(D_hours, bool) or not isinstance(D_hours, (int, float)):
        raise CuiError("CUI-E-100", "D must be a finite number", field="D")
    d = float(D_hours)
    if not math.isfinite(d) or d <= 0:
        raise CuiError("CUI-E-100", "D must be finite and > 0", field="D")
    return float(a) / d + float(b)


def d_star(a: float, b: float) -> float:
    if b <= 0:
        return math.inf
    return float(a) / float(b)


def quantile_lognormal_seconds(q: float, mu_ln_s: float, sigma_ln_s: float) -> float:
    if not 0.0 < q < 1.0:
        raise CuiError("CUI-E-100", "quantile q must be in (0,1)", field="q")
    return math.exp(float(mu_ln_s) + NormalDist().inv_cdf(q) * float(sigma_ln_s))


def quantile_lognormal_hours(q: float, mu_ln_s: float, sigma_ln_s: float) -> float:
    return quantile_lognormal_seconds(q, mu_ln_s, sigma_ln_s) / 3600.0


def choose_D_hours(
    q: float = 0.90,
    mu_ln_s: float = 7.20,
    sigma_ln_s: float = 1.90,
    cap_hours: float = D_DEFAULT_HOURS,
) -> dict[str, Any]:
    empirical = quantile_lognormal_hours(q, mu_ln_s, sigma_ln_s)
    chosen = min(validate_D(cap_hours), empirical)
    return {
        "D_hours": chosen,
        "D_empirical_hours": empirical,
        "cap_hours": validate_D(cap_hours),
        "q": q,
        "mu_ln_s": mu_ln_s,
        "sigma_ln_s": sigma_ln_s,
    }


def _z_to_upper_tail(z: float) -> float:
    return 0.5 * (1.0 - math.erf(float(z) / math.sqrt(2.0)))


def _binom_cdf_le(k: int, n: int, p: float) -> float:
    if n <= 0:
        return 1.0
    k = max(0, min(int(k), int(n)))
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if k >= n else 0.0
    pmf = (1.0 - p) ** n
    total = pmf
    ratio = p / (1.0 - p)
    for i in range(1, k + 1):
        pmf *= ((n - i + 1) / i) * ratio
        total += pmf
    return min(1.0, total)


def clopper_pearson_upper(p_hat: float, n: int, z: float = 1.96) -> float:
    n = max(1, int(n))
    x = int(round(float(p_hat) * n))
    x = max(0, min(n, x))
    alpha = _z_to_upper_tail(z)
    if x >= n:
        return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _binom_cdf_le(x, n, mid) > alpha:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def p_upper(p_hat: float, n: int, DE: float = 1.0, z: float = 1.96) -> float:
    if not 0.0 <= float(p_hat) <= 1.0:
        raise CuiError("CUI-E-100", "p_hat must be in [0,1]", field="p_hat")
    if int(n) <= 0:
        raise CuiError("CUI-E-100", "n must be > 0", field="n")
    de = max(1.0, float(DE))
    n_eff = max(1.0, float(n) / de)
    if n_eff < 30.0:
        return clopper_pearson_upper(p_hat, int(round(n_eff)), z)
    p = float(p_hat)
    return min(1.0, p + z * math.sqrt(p * (1.0 - p) / n_eff))


def p_lower(p_hat: float, n: int, DE: float = 1.0, z: float = 1.96) -> float:
    if not 0.0 <= float(p_hat) <= 1.0:
        raise CuiError("CUI-E-100", "p_hat must be in [0,1]", field="p_hat")
    if int(n) <= 0:
        raise CuiError("CUI-E-100", "n must be > 0", field="n")
    de = max(1.0, float(DE))
    n_eff = max(1.0, float(n) / de)
    p = float(p_hat)
    return max(0.0, p - z * math.sqrt(p * (1.0 - p) / n_eff))
