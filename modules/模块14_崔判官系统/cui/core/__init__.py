"""Unified CUI core (``cui.core/1.0.0``)."""

from __future__ import annotations

from .checkpoint import CheckpointPublisher, PublishOutcome
from .coverage import (
    CoverageRecord,
    WatermarkState,
    classify_coverage,
    combine_coverage,
)
from .journal import Journal, JournalRecovery, crc32c, decode_frames, encode_frame, scan_frames
from .policy import (
    RiskPolicyParams,
    ThetaValidation,
    assert_not_reduced,
    derive_D_hours,
    r_of_d,
    validate_theta,
    validate_theta_ex,
)
from .retention import KeepSetPlan, RetentionPolicy, RetentionScheduler, plan_retention
from .rollback import RollbackExecutor, RollbackResult, check_capability
from .runtime import RuntimeStatus, WorkspaceRuntime

__all__ = [
    "WorkspaceRuntime",
    "RuntimeStatus",
    "CheckpointPublisher",
    "PublishOutcome",
    "RetentionPolicy",
    "RetentionScheduler",
    "KeepSetPlan",
    "plan_retention",
    "validate_theta",
    "validate_theta_ex",
    "ThetaValidation",
    "derive_D_hours",
    "RiskPolicyParams",
    "r_of_d",
    "classify_coverage",
    "CoverageRecord",
    "WatermarkState",
    "combine_coverage",
    "Journal",
    "JournalRecovery",
    "encode_frame",
    "decode_frames",
    "scan_frames",
    "crc32c",
    "RollbackExecutor",
    "RollbackResult",
    "check_capability",
    "assert_not_reduced",
]
