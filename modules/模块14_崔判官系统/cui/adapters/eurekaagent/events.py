"""eurekaagent ``EventSourcePort`` adapter (U1 + submission ledgers, read-only).

Two append-only ledgers are read:

* ``modules/模块1_治理事件日志/data/events.jsonl`` (U1 governance events such as
  ``permission_裁决``);
* ``modules/模块3_控制面闸门/data/submission_events.jsonl`` (submit/verify/accept
  transaction chain).

Nothing is fabricated: an unrecognised raw event keeps its own name and is
reported with ``coverage="partial"``.  A missing required field (timestamp,
session/agent identity) also downgrades coverage instead of inventing values.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Iterator, Mapping, Optional

from ...errors import CuiError
from ...types import HostEvent, empty_cap

SIGNALS_VERSION = "cui.signals/1.0.0"

_COVERAGE = ("complete", "partial", "undecidable")
_ATTRIBUTIONS = ("in_band", "out_of_band", "unknown")
_SOURCES = ("host", "kernel", "watcher", "governance", "operator", "recovery")


def _is_mapping(value: Any) -> bool:
    return isinstance(value, Mapping)


def _first(mapping: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _raw_name(raw: Mapping[str, Any]) -> str:
    value = _first(
        raw,
        "event",
        "event_type",
        "type",
        "kind",
        "name",
        "submission_type",
        "phase",
    )
    return str(value).strip() if value is not None else ""


def _classify(name: str) -> Optional[str]:
    value = name.lower()
    if not value:
        return None
    if "permission" in value or "裁决" in name:
        return "action.settled"
    if "checkpoint" in value or "safe_point" in value or "safe-point" in value:
        return "checkpoint.safe_point"
    if "human" in value and any(token in value for token in ("approv", "decision", "sign", "accept")):
        return "checkpoint.safe_point"
    if any(token in value for token in ("fail", "error", "denied", "reject", "abort", "conflict")):
        return "action.failed"
    if any(token in value for token in ("settle", "complete", "success", "done", "finish", "execution")):
        return "action.settled"
    if any(token in value for token in ("start", "begin", "dispatch", "accepted", "question", "enqueue")):
        return "action.started"
    return None


def _agent_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _first(raw, "agent", "agent_name", "role")
    if value is None:
        for container in ("payload", "data", "event"):
            sub = raw.get(container)
            if _is_mapping(sub):
                value = _first(sub, "agent", "agent_name", "role")
                if value is not None:
                    break
    return str(value) if value is not None else None


def _session_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _first(raw, "session_id", "sessionID", "sessionId", "session")
    if value is None:
        for container in ("payload", "data", "event"):
            sub = raw.get(container)
            if _is_mapping(sub):
                value = _first(sub, "session_id", "sessionID", "sessionId", "session")
                if value is not None:
                    break
    return str(value) if value is not None else None


def _tool_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _first(raw, "tool", "tool_name", "toolName")
    if value is not None:
        return str(value)
    action = _first(raw, "action")
    if isinstance(action, str):
        return action
    return None


def _action_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _first(raw, "action_id", "actionId", "submission_id", "submissionId", "task_id")
    return str(value) if value is not None else None


def _cap_of(raw: Mapping[str, Any]) -> Mapping[str, str]:
    cap = raw.get("cap")
    if not _is_mapping(cap):
        return empty_cap()
    out: dict[str, str] = {}
    for key in empty_cap():
        level = cap.get(key, "none")
        out[key] = str(level) if level in ("none", "partial", "full") else "none"
    return out


class EurekaAgentEventSource:
    """Normalized read-only view of the U1 and submission ledgers."""

    def __init__(
        self,
        *,
        events_path: Optional[str] = None,
        submission_path: Optional[str] = None,
        lines: Optional[Iterable[str]] = None,
        submission_lines: Optional[Iterable[str]] = None,
        workspace_id: str = "",
        project_id: str = "",
        source: str = "eurekaagent",
    ) -> None:
        self._name = (
            source if source in ("eurekaagent", "u1", "governance") else "eurekaagent"
        )
        self._workspace_id = str(workspace_id)
        self._project_id = str(project_id)
        self._closed = False
        self._events: list[HostEvent] = []
        self._malformed = 0

        raw_u1: list[Mapping[str, Any]] = []
        if events_path is not None:
            raw_u1.extend(self._read_file(events_path))
        if lines is not None:
            raw_u1.extend(self._parse_lines(lines, "u1"))

        raw_sub: list[Mapping[str, Any]] = []
        if submission_path is not None:
            raw_sub.extend(self._read_file(submission_path))
        if submission_lines is not None:
            raw_sub.extend(self._parse_lines(submission_lines, "submission"))

        # ``submission_events.jsonl`` carries operational facts; keep both
        # producers in a single monotonic source_seq stream.
        combined = [("u1", item) for item in raw_u1] + [
            ("submission", item) for item in raw_sub
        ]
        self._events = self._normalize_all(combined)

    # -- input ----------------------------------------------------------
    def _read_file(self, path: str) -> list[Mapping[str, Any]]:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return self._parse_lines(handle, "file")
        except OSError as exc:
            raise CuiError(
                "CUI-E-200", f"cannot read ledger: {path}", field="path"
            ) from exc

    def _parse_lines(
        self, lines: Iterable[str], origin: str
    ) -> list[Mapping[str, Any]]:
        out: list[Mapping[str, Any]] = []
        for line in lines:
            stripped = str(line).strip()
            if not stripped:
                continue
            try:
                value = json.loads(stripped)
            except (TypeError, ValueError):
                self._malformed += 1
                continue
            if _is_mapping(value):
                item = dict(value)
                item.setdefault("_origin", origin)
                out.append(item)
        return out

    # -- normalization --------------------------------------------------
    def _normalize_all(
        self, raw_events: Iterable[tuple[str, Mapping[str, Any]]]
    ) -> list[HostEvent]:
        out: list[HostEvent] = []
        next_seq = 1
        for origin, raw in raw_events:
            raw = dict(raw)
            raw.setdefault("_origin", origin)
            try:
                requested = int(_first(raw, "source_seq", "seq") or 0)
            except (TypeError, ValueError):
                requested = 0
            source_seq = requested if requested >= next_seq else next_seq
            next_seq = source_seq + 1
            out.append(self._normalize(raw, source_seq))
        return out

    def _normalize(self, raw: Mapping[str, Any], source_seq: int) -> HostEvent:
        origin = str(raw.get("_origin", "u1"))
        name = _raw_name(raw)
        canonical = _classify(name)
        event_type = canonical or name or "unknown"

        session_id = _session_of(raw)
        agent = _agent_of(raw)
        tool = _tool_of(raw)
        action_id = _action_of(raw)

        ts = _first(raw, "ts", "time", "timestamp", "created_at")
        coverage = "partial"
        if canonical is not None and ts is not None and (session_id or agent or action_id):
            coverage = "complete"
        if raw.get("coverage") in _COVERAGE:
            coverage = str(raw["coverage"])

        source = _first(raw, "source")
        if source not in _SOURCES:
            source = "governance"

        attribution = raw.get("attribution")
        if attribution not in _ATTRIBUTIONS:
            if origin == "submission":
                attribution = "in_band"
            elif raw.get("outside_kernel") is True or raw.get("direct_write") is True:
                attribution = "out_of_band"
            else:
                attribution = "unknown"

        payload = dict(raw)
        payload["origin"] = origin
        if agent is not None:
            payload.setdefault("agent", agent)
        payload.setdefault("raw_event", name)
        if "raw_seq" in raw:
            payload["raw_seq"] = raw["raw_seq"]

        event_id = _first(raw, "event_id", "eventId")
        if event_id is None:
            event_id = f"{self._name}:{origin}:{source_seq:08d}"

        target_decl = raw.get("target_decl")
        if not _is_mapping(target_decl):
            resource = _first(raw, "resource", "path")
            target_decl = {"resource": str(resource)} if resource is not None else None

        return HostEvent(
            v=SIGNALS_VERSION,
            event_id=str(event_id),
            event_type=event_type,
            ts=str(ts) if ts is not None else "",
            monotonic_ns=int(_first(raw, "monotonic_ns", "monotonicNs") or 0),
            source=source,
            source_seq=int(source_seq),
            session_id=session_id,
            action_id=action_id,
            workspace_id=str(_first(raw, "workspace_id", "workspaceId") or self._workspace_id),
            project_id=str(_first(raw, "project_id", "projectId") or self._project_id),
            tool=tool,
            target_decl=target_decl,
            cap=_cap_of(raw),
            coverage=coverage,  # type: ignore[arg-type]
            completeness=1.0 if coverage == "complete" else 0.5,
            trace_id=str(_first(raw, "trace_id", "traceId") or ""),
            idempotency_key=str(_first(raw, "idempotency_key", "idempotencyKey") or ""),
            attribution=attribution,  # type: ignore[arg-type]
            payload=payload,
        )

    # -- EventSourcePort ------------------------------------------------
    def open(self, *, after: Any | None) -> dict[str, Any]:
        if self._closed:
            raise CuiError("CUI-E-506", "event source is closed")
        last = 0
        last_ts = ""
        if _is_mapping(after):
            try:
                last = int(after.get("last_source_seq", 0))
            except (TypeError, ValueError):
                last = 0
            last_ts = str(after.get("last_ts", ""))
        return {
            "source": self._name,
            "last_source_seq": last,
            "last_ts": last_ts,
        }

    def replay(
        self,
        *,
        from_seq: int,
        to_seq: Optional[int] = None,
        deadline_ms: int = 30_000,
    ) -> Iterator[HostEvent]:
        if self._closed:
            raise CuiError("CUI-E-506", "event source is closed")
        if deadline_ms <= 0:
            raise CuiError("CUI-E-504", "deadline exceeded before replay")
        for event in self._events:
            if event.source_seq < int(from_seq):
                continue
            if to_seq is not None and event.source_seq > int(to_seq):
                continue
            yield event

    def status(self) -> dict[str, Any]:
        last = self._events[-1].source_seq if self._events else 0
        partial = sum(1 for event in self._events if event.coverage != "complete")
        by_origin: dict[str, int] = {}
        for event in self._events:
            origin = str((event.payload or {}).get("origin", "unknown"))
            by_origin[origin] = by_origin.get(origin, 0) + 1
        return {
            "state": "stopped" if self._closed else "ready",
            "source": self._name,
            "last_source_seq": last,
            "count": len(self._events),
            "partial": partial,
            "malformed": self._malformed,
            "by_origin": by_origin,
        }

    def close(self) -> None:
        self._closed = True


__all__ = ["EurekaAgentEventSource"]
