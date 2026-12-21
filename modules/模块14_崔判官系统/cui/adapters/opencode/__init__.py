"""OpenCode CUI adapters (``cui.adapters.opencode/1.0.0``)."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Optional

from .events import OpenCodeEventSource
from .host import EXCLUDES, PROTECTED, OpenCodeHost
from .settings import OpenCodeSettings


def create_source(
    *,
    lines: Optional[Iterable[str]] = None,
    path: Optional[str] = None,
    text: Optional[str] = None,
    workspace_id: str = "",
    project_id: str = "",
    source: str = "opencode",
    attribution: str = "unknown",
) -> OpenCodeEventSource:
    return OpenCodeEventSource(
        lines=lines,
        path=path,
        text=text,
        workspace_id=workspace_id,
        project_id=project_id,
        source=source,
        attribution=attribution,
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
    max_entries: int = 1_000_000,
    capability_overrides: Optional[Mapping[str, str]] = None,
) -> OpenCodeHost:
    return OpenCodeHost(
        workspace_root=workspace_root,
        workspace_id=workspace_id,
        project_id=project_id,
        session_workspaces=session_workspaces,
        includes=includes,
        excludes=excludes,
        protected=protected,
        max_entries=max_entries,
        capability_overrides=capability_overrides,
    )


def create_settings(
    *,
    config: Optional[Mapping[str, Any]] = None,
    config_path: Optional[str] = None,
    mandatory_checkpoints: Optional[tuple[str, ...]] = None,
    retention_policy: Optional[Mapping[str, Any]] = None,
) -> OpenCodeSettings:
    return OpenCodeSettings(
        config=config,
        config_path=config_path,
        mandatory_checkpoints=mandatory_checkpoints,
        retention_policy=retention_policy,
    )


__all__ = [
    "OpenCodeEventSource",
    "OpenCodeHost",
    "OpenCodeSettings",
    "create_source",
    "create_host",
    "create_settings",
    "EXCLUDES",
    "PROTECTED",
]
