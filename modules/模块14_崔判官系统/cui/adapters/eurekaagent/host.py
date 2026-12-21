"""eurekaagent ``HostPort`` adapter (product workspace + opaque triggers)."""

from __future__ import annotations

import os
import re
from typing import Any, Mapping, Optional

from ...errors import CuiError
from ...types import HostEvent, ScopePolicy

_DRIVE_RE = re.compile(r"^[A-Za-z]:")

# 12 §4.1: product workspace excludes (content differs from opencode).
EXCLUDES: tuple[str, ...] = (
    ".git/",
    "node_modules/",
    "dist/",
    "build/",
    "out/",
    "coverage/",
    ".tmp/",
    ".cache/",
    "target/",
    "__pycache__/",
    "logs/",
    "temp/",
    "tmp/",
)
PROTECTED: tuple[str, ...] = (
    "public/",
    ".eureka/",
    "opencode/",
    "cherry-studio-v1.9/",
    "vscode/",
    ".trae/rules/",
)
PRODUCT_PROTECTED: tuple[str, ...] = (
    "resources/",
    "install/",
    "app-data/",
)

_OPAQUE = {
    ("geass", "start"): "host:tp:1",
    ("geass", "end"): "host:tp:2",
    ("homura", "start"): "host:tp:3",
    ("homura", "end"): "host:tp:4",
    ("gn004", "start"): "host:tp:5",
}
_AGENT_ALIASES = {
    "geass": "geass",
    "homura": "homura",
    "gn004": "gn004",
    "gn-004": "gn004",
    "gn_004": "gn004",
    "gn 004": "gn004",
}
_CAP_BASE: dict[str, str] = {
    "watcher": "full",
    "pre_image": "full",
    "verify": "full",
    "cmd_text": "full",
    "privilege": "partial",
    "target_decl": "partial",
    "boundary": "full",
    "cost_probe": "partial",
}
_ATTRIBUTIONS = ("in_band", "out_of_band", "unknown")


def normalize_rel_path(path: str) -> str:
    text = str(path)
    for ch in text:
        if ch == "\x00" or ord(ch) < 0x20:
            raise CuiError(
                "CUI-E-116", "path contains NUL or control characters", field="path"
            )
    value = text.replace("\\", "/")
    if value.startswith("//"):
        raise CuiError("CUI-E-104", "UNC path is not allowed", field="path")
    if _DRIVE_RE.match(value):
        if len(value) >= 3 and value[2] == "/":
            raise CuiError("CUI-E-101", "absolute drive path is not allowed", field="path")
        raise CuiError("CUI-E-115", "drive-relative path is not allowed", field="path")
    if value.startswith("/"):
        raise CuiError("CUI-E-101", "absolute path is outside the workspace", field="path")
    if value.endswith("/"):
        raise CuiError("CUI-E-114", "trailing slash is not allowed", field="path")
    for segment in value.split("/"):
        if ":" in segment:
            raise CuiError("CUI-E-105", "NTFS ADS path is not allowed", field="path")

    parts: list[str] = []
    for segment in value.split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if not parts:
                raise CuiError("CUI-E-102", "path traversal escapes the workspace", field="path")
            parts.pop()
            continue
        if len(segment.encode("utf-8")) > 255:
            raise CuiError("CUI-E-112", "path segment exceeds 255 bytes", field="path")
        parts.append(segment)
    rel = "/".join(parts)
    if len(rel.encode("utf-8")) > 4096:
        raise CuiError("CUI-E-111", "path exceeds 4096 bytes", field="path")
    return rel


def _prefix_match(rel: str, prefix: str) -> bool:
    prefix = prefix.replace("\\", "/").rstrip("/")
    if prefix == "":
        return True
    return rel == prefix or rel.startswith(prefix + "/")


def _agent_of(event: HostEvent) -> Optional[str]:
    payload = event.payload or {}
    value = payload.get("agent") or payload.get("role") or payload.get("agent_name")
    if value is None:
        data = payload.get("event")
        if isinstance(data, Mapping):
            value = data.get("agent") or data.get("role")
    if value is None:
        return None
    key = str(value).strip().lower().replace(" ", "")
    return _AGENT_ALIASES.get(key)


def _phase_of(event: HostEvent) -> Optional[str]:
    payload = event.payload or {}
    value = payload.get("phase") or payload.get("boundary")
    if value is not None:
        value = str(value).lower()
        if value in ("start", "begin", "open"):
            return "start"
        if value in ("end", "finish", "settle", "close"):
            return "end"
    raw = str(payload.get("raw_event", "")).lower()
    if any(token in raw for token in ("_end", "-end", "end_", "settle", "finish")):
        return "end"
    if any(token in raw for token in ("_start", "-start", "start_", "begin")):
        return "start"
    if event.event_type == "action.started":
        return "start"
    if event.event_type in ("action.settled", "action.failed"):
        return "end"
    if event.event_type == "checkpoint.safe_point":
        return "start"
    return None


class EurekaAgentHost:
    def __init__(
        self,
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
    ) -> None:
        self._root = os.path.abspath(workspace_root)
        self._workspace_id = (
            str(workspace_id)
            if workspace_id
            else os.path.basename(os.path.normpath(self._root)) or "eurekaagent"
        )
        self._project_id = str(project_id)
        self._sessions = dict(session_workspaces or {})
        self._includes = tuple(includes) or ("",)
        self._excludes = tuple(EXCLUDES if excludes is None else excludes)
        base_protected = tuple(PROTECTED if protected is None else protected)
        extra = tuple(PRODUCT_PROTECTED if product_protected is None else product_protected)
        self._protected = tuple(dict.fromkeys(base_protected + extra))
        self._max_entries = int(max_entries)
        self._cap_base = dict(_CAP_BASE)
        for key, value in dict(capability_overrides or {}).items():
            if key in self._cap_base and value in ("none", "partial", "full"):
                self._cap_base[key] = value

    # -- scope ----------------------------------------------------------
    def workspace_id(self) -> str:
        return self._workspace_id

    def workspace_root(self) -> str:
        return self._root

    def project_id(self) -> str:
        return self._project_id

    def scope_policy(self) -> ScopePolicy:
        return ScopePolicy(
            includes=self._includes,
            excludes=self._excludes,
            protected=self._protected,
            max_entries=self._max_entries,
        )

    def normalize(self, path: str) -> str:
        return normalize_rel_path(path)

    def check_scope(self, path: str) -> str:
        rel = normalize_rel_path(path)
        for prefix in self._protected:
            if _prefix_match(rel, prefix):
                raise CuiError(
                    "CUI-E-404",
                    f"protected path: {rel}",
                    field="path",
                    details={"path": rel, "protected": prefix},
                )
        for prefix in self._excludes:
            if _prefix_match(rel, prefix):
                raise CuiError(
                    "CUI-E-403",
                    f"path is excluded from the write set: {rel}",
                    field="path",
                    details={"path": rel, "excluded": prefix},
                )
        if not any(_prefix_match(rel, prefix) for prefix in self._includes):
            raise CuiError(
                "CUI-E-403",
                f"path is outside the configured scope: {rel}",
                field="path",
                details={"path": rel, "includes": list(self._includes)},
            )
        return rel

    # -- HostPort -------------------------------------------------------
    def capabilities(self, event: Optional[HostEvent] = None) -> Mapping[str, str]:
        cap = dict(self._cap_base)
        if event is not None:
            declared = (event.payload or {}).get("cap")
            if isinstance(declared, Mapping):
                for key in cap:
                    level = declared.get(key)
                    if level in ("none", "partial", "full"):
                        cap[key] = str(level)
        return cap

    def trigger_id(self, event: HostEvent) -> Optional[str]:
        payload = event.payload or {}
        passthrough = payload.get("trigger_id") or payload.get("trigger")
        if passthrough:
            return str(passthrough)
        agent = _agent_of(event)
        phase = _phase_of(event)
        if agent is None or phase is None:
            return None
        return _OPAQUE.get((agent, phase))

    def attribution(self, event: HostEvent) -> str:
        payload = event.payload or {}
        declared = payload.get("attribution")
        if declared in _ATTRIBUTIONS:
            return str(declared)
        if payload.get("outside_kernel") is True or payload.get("direct_write") is True:
            return "out_of_band"
        if payload.get("origin") in ("submission", "u1", "governance"):
            return "in_band"
        if payload.get("human") is True or payload.get("human_verdict") is True:
            return "in_band"
        raw = str(payload.get("raw_event", "")).lower()
        if "human" in raw or "permission" in raw:
            return "in_band"
        if event.source in ("governance", "operator"):
            return "in_band"
        if event.attribution in ("in_band", "out_of_band"):
            return event.attribution
        return "unknown"

    def session_workspace(self, session_id: str) -> Optional[str]:
        value = self._sessions.get(str(session_id))
        if value is None:
            return None
        return os.path.abspath(value)


__all__ = ["EurekaAgentHost", "normalize_rel_path", "EXCLUDES", "PROTECTED"]
