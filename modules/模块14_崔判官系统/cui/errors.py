"""CUI unified error model (cui.core/1.0.0 + cui.root/1.0.0).

The legacy ``cui_contract.CuiError`` remains for WP1-WP3; this module is the
single error surface for the unified ``cui`` package.  Codes that are not in
the table raise ``ValueError`` at construction time, so a typo cannot silently
produce an unclassified failure.
"""

from __future__ import annotations

from typing import Any, Mapping

COVERAGE_VALUES = ("complete", "partial", "undecidable")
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
CAP_LEVELS = {"none": 0, "partial": 1, "full": 2}

_BASE: dict[str, tuple[str, int, str]] = {
    "CUI-E-100": ("invalid_argument", 400, "no"),
    "CUI-E-101": ("path_outside_worktree", 400, "no"),
    "CUI-E-102": ("path_traversal", 400, "no"),
    "CUI-E-103": ("symlink_or_junction", 409, "no"),
    "CUI-E-104": ("unc_path", 400, "no"),
    "CUI-E-105": ("ads_path", 400, "no"),
    "CUI-E-106": ("path_case_collision", 409, "no"),
    "CUI-E-107": ("invalid_encoding", 400, "no"),
    "CUI-E-108": ("invalid_schema_or_version", 400, "no"),
    "CUI-E-109": ("invalid_oid_length", 400, "no"),
    "CUI-E-110": ("clamped_warning", 200, "no"),
    "CUI-E-111": ("path_too_long", 400, "no"),
    "CUI-E-112": ("segment_too_long", 400, "no"),
    "CUI-E-113": ("invalid_unicode", 400, "no"),
    "CUI-E-114": ("trailing_slash", 400, "no"),
    "CUI-E-115": ("drive_relative", 400, "no"),
    "CUI-E-116": ("nul_or_control", 400, "no"),
    "CUI-E-117": ("normalization_version_unsupported", 400, "no"),
    "CUI-E-200": ("io_error", 500, "backoff"),
    "CUI-E-201": ("fsync_failed", 500, "backoff"),
    "CUI-E-202": ("cas_miss", 409, "no"),
    "CUI-E-203": ("oid_mismatch", 409, "no"),
    "CUI-E-204": ("blob_too_large", 413, "no"),
    "CUI-E-205": ("atomic_rename_failed", 500, "backoff"),
    "CUI-E-206": ("db_busy", 503, "backoff"),
    "CUI-E-207": ("db_corrupt", 500, "no"),
    "CUI-E-208": ("disk_full", 507, "no"),
    "CUI-E-209": ("invalid_tree_or_manifest", 409, "no"),
    "CUI-E-210": ("oid_collision", 409, "no"),
    "CUI-E-211": ("shard_not_found", 409, "no"),
    "CUI-E-212": ("shard_root_mismatch", 409, "no"),
    "CUI-E-213": ("root_hash_mismatch", 409, "backoff"),
    "CUI-E-214": ("collision_bucket_overflow", 409, "no"),
    "CUI-E-215": ("proof_size_or_verify", 409, "no"),
    "CUI-E-216": ("lock_timeout", 503, "backoff"),
    "CUI-E-217": ("lock_stale_takeover", 200, "-"),
    "CUI-E-218": ("root_struct_version_unsupported", 409, "no"),
    "CUI-E-219": ("serialization_unsupported", 409, "no"),
    "CUI-E-220": ("node_decode_error", 409, "no"),
    "CUI-E-221": ("unknown_field", 409, "no"),
    "CUI-E-222": ("canonicalization_failed", 409, "no"),
    "CUI-E-223": ("path_hash_collision", 409, "no"),
    "CUI-E-224": ("shard_merge_conflict", 409, "no"),
    "CUI-E-225": ("shard_split_conflict", 409, "no"),
    "CUI-E-226": ("gc_aborted", 409, "no"),
    "CUI-E-227": ("keep_set_unresolved", 409, "no"),
    "CUI-E-228": ("refcount_underflow", 200, "-"),
    "CUI-E-229": ("fsync_root_failed", 500, "backoff"),
    "CUI-E-230": ("immutable_overwrite", 409, "no"),
    "CUI-E-231": ("generation_regression", 409, "no"),
    "CUI-E-232": ("shard_ownership_conflict", 409, "backoff"),
    "CUI-E-233": ("proof_path_mismatch", 409, "no"),
    "CUI-E-234": ("bucket_membership_mismatch", 409, "no"),
    "CUI-E-300": ("journal_corrupt", 500, "no"),
    "CUI-E-301": ("crc_mismatch", 500, "no"),
    "CUI-E-302": ("seq_gap", 409, "no"),
    "CUI-E-303": ("seq_diverged", 409, "no"),
    "CUI-E-304": ("root_unresolved", 409, "no"),
    "CUI-E-305": ("replay_failed", 500, "backoff"),
    "CUI-E-306": ("torn_tail", 200, "no"),
    "CUI-E-307": ("watermark_regression", 409, "no"),
    "CUI-E-308": ("journal_append_failed", 500, "backoff"),
    "CUI-E-400": ("unauthorized", 403, "no"),
    "CUI-E-401": ("capability_invalid", 403, "no"),
    "CUI-E-402": ("self_report_downgraded", 200, "no"),
    "CUI-E-403": ("scope_breach", 409, "no"),
    "CUI-E-404": ("protected_path", 403, "no"),
    "CUI-E-405": ("cap_illegal", 400, "no"),
    "CUI-E-406": ("signature_invalid", 403, "no"),
    "CUI-E-407": ("ig7_violation", 409, "no"),
    "CUI-E-500": ("budget_disk", 507, "no"),
    "CUI-E-501": ("budget_memory", 503, "no"),
    "CUI-E-502": ("fd_exhausted", 503, "backoff"),
    "CUI-E-503": ("rate_limited", 429, "backoff"),
    "CUI-E-504": ("deadline_exceeded", 504, "no"),
    "CUI-E-505": ("rss_guard", 503, "no"),
    "CUI-E-506": ("service_unavailable", 503, "backoff"),
    "CUI-E-507": ("queue_overflow", 503, "backoff"),
    "CUI-E-508": ("gc_paused", 200, "no"),
    "CUI-E-900": ("partial", 200, "-"),
    "CUI-E-901": ("undecidable", 200, "-"),
    "CUI-E-902": ("missing_signal", 200, "-"),
    "CUI-E-903": ("ambiguous_effect", 200, "-"),
    "CUI-E-904": ("clock_skew", 200, "-"),
    "CUI-E-905": ("partition_cold_only", 200, "-"),
    "CUI-E-906": ("platform_unsupported", 501, "no"),
    "CUI-E-907": ("missing_pi_interval", 200, "-"),
    "CUI-E-908": ("root_undecidable_shard", 200, "-"),
    "CUI-E-909": ("proof_undecidable_serialization", 200, "-"),
    "CUI-E-910": ("gc_undecidable_keep_set", 200, "-"),
    "CUI-E-911": ("migration_undecidable_flat_root", 200, "-"),
    "CUI-E-912": ("schema_version_unknown", 409, "no"),
    "CUI-E-913": ("hash_alg_unavailable", 501, "no"),
    "CUI-E-914": ("git_export_unsupported", 501, "no"),
    "CUI-E-915": ("git_tree_root_undecidable", 200, "-"),
    "CUI-E-916": ("git_export_hardening_abort", 403, "no"),
}

ERROR_CODES: dict[str, dict[str, Any]] = {
    code: {"name": name, "status": status, "retry": retry}
    for code, (name, status, retry) in _BASE.items()
}


class CuiError(Exception):
    """Typed failure crossing a port boundary."""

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
        super().__init__(message or str(ERROR_CODES[code]["name"]))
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


def is_cui_error(exc: BaseException) -> bool:
    return isinstance(exc, CuiError)
