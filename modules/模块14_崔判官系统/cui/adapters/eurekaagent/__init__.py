"""eurekaagent CUI adapters (``cui.adapters.eurekaagent/1.0.0``)."""

from __future__ import annotations

from typing import Any, Callable, Iterable, Mapping, Optional

from .events import EurekaAgentEventSource
from .governance import EurekaGovernance
from .host import EXCLUDES, PROTECTED, EurekaAgentHost
from .settings import (
    FIVE_TIMEPOINTS,
    P5_RETENTION,
    PRESET_D_HOURS,
    THETA_PERSISTED_KEYS,
    EurekaSettings,
)


def create_source(
    *,
    events_path: Optional[str] = None,
    submission_path: Optional[str] = None,
    lines: Optional[Iterable[str]] = None,
    submission_lines: Optional[Iterable[str]] = None,
    workspace_id: str = "",
    project_id: str = "",
    source: str = "eurekaagent",
) -> EurekaAgentEventSource:
    return EurekaAgentEventSource(
        events_path=events_path,
        submission_path=submission_path,
        lines=lines,
        submission_lines=submission_lines,
        workspace_id=workspace_id,
        project_id=project_id,
        source=source,
    )


def create_host(
    *,
    workspace_root: str,
    workspace_id: Optional[str] = None,
    project_id: str = "",
    session_workspaces: Optional[Mapping[str, str]] = None,
    includes: tuple[str, ...] = ("",),
    excludes: Optional[tuple[str, ...]] = None,
    protected: Optional[tuple[str, ...]] = None,
    product_protected: Optional[tuple[str, ...]] = None,
    max_entries: int = 1_000_000,
    capability_overrides: Optional[Mapping[str, str]] = None,
) -> EurekaAgentHost:
    return EurekaAgentHost(
        workspace_root=workspace_root,
        workspace_id=workspace_id,
        project_id=project_id,
        session_workspaces=session_workspaces,
        includes=includes,
        excludes=excludes,
        protected=protected,
        product_protected=product_protected,
        max_entries=max_entries,
        capability_overrides=capability_overrides,
    )


def create_settings(
    *,
    store_path: Optional[str] = None,
    mandatory_checkpoints: Optional[tuple[str, ...]] = None,
    retention_policy: Optional[Mapping[str, Any]] = None,
    audit_sink: Optional[Callable[[Mapping[str, Any]], None]] = None,
    initial_theta: Optional[Mapping[str, Any]] = None,
) -> EurekaSettings:
    return EurekaSettings(
        store_path=store_path,
        mandatory_checkpoints=mandatory_checkpoints,
        retention_policy=retention_policy,
        audit_sink=audit_sink,
        initial_theta=initial_theta,
    )


def create_governance(
    *,
    u6: Optional[Any] = None,
    rollback_verdict: str = "ABSTAIN",
    unauthorized_verdict: str = "DENY",
    audit_sink: Optional[Callable[[Mapping[str, Any]], None]] = None,
) -> EurekaGovernance:
    return EurekaGovernance(
        u6=u6,
        rollback_verdict=rollback_verdict,
        unauthorized_verdict=unauthorized_verdict,
        audit_sink=audit_sink,
    )


__all__ = [
    "EurekaAgentEventSource",
    "EurekaAgentHost",
    "EurekaSettings",
    "EurekaGovernance",
    "create_source",
    "create_host",
    "create_settings",
    "create_governance",
    "EXCLUDES",
    "PROTECTED",
    "FIVE_TIMEPOINTS",
    "PRESET_D_HOURS",
    "THETA_PERSISTED_KEYS",
    "P5_RETENTION",
]
