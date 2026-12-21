"""OpenCode ``EventSourcePort`` adapter (read-only).

Accepts the three shapes the host may hand us:

* SSE frames (``data: {...}`` blocks, optional ``event:`` / ``id:`` fields);
* one JSON object per line (JSONL);
* a single JSON document (object or array).

Only *observation* happens here: no prompt, no reply, no kernel write.  Raw
event names are mapped to the five ``cui.signals`` event types; unverified or
unknown names are surfaced with ``coverage="partial"`` instead of being
silently promoted to a complete event.
"""

from __future__ import annotations

import json
from typing import Any, Iterable, Iterator, Mapping, Optional

from ...errors import CuiError
from ...types import HostEvent, empty_cap

SIGNALS_VERSION = "cui.signals/1.0.0"

# Exact SSE names are verified against the live kernel before being treated as
# complete; everything else stays partial (12 §4.2).
_EVENT_MAP: dict[str, str] = {
    "tool.called": "action.started",
    "tool.settled": "action.settled",
    "fs.changed": "fs.changed",
    "step-start": "checkpoint.safe_point",
    "step-finish": "checkpoint.safe_point",
    "patch": "checkpoint.safe_point",
}
_COVERAGE = ("complete", "partial", "undecidable")
_ATTRIBUTIONS = ("in_band", "out_of_band", "unknown")
_SOURCES = ("host", "kernel", "watcher", "governance", "operator", "recovery")


def _is_mapping(value: Any) -> bool:
    return isinstance(value, Mapping)


def _unwrap(raw: Mapping[str, Any]) -> dict[str, Any]:
    """Handle both flat events and the v2 ``data`` envelope."""
    data = raw.get("data")
    if _is_mapping(data) and ("type" in data or "event" in data):
        merged = dict(raw)
        merged.update(dict(data))
        return merged
    return dict(raw)


def _json_objects(text: str) -> list[Mapping[str, Any]]:
    body = text.lstrip("\ufeff")
    if not body.strip():
        return []

    try:
        document = json.loads(body)
    except (TypeError, ValueError):
        document = None
    if _is_mapping(document):
        return [dict(document)]
    if isinstance(document, list):
        return [dict(item) for item in document if _is_mapping(item)]

    lines = body.splitlines()
    if any(
        line.lstrip().startswith(("data:", "event:", "id:", "retry:", ":"))
        for line in lines
        if line.strip()
    ):
        return _parse_sse(lines)
    return _parse_jsonl(lines)


def _parse_jsonl(lines: Iterable[str]) -> list[Mapping[str, Any]]:
    events: list[Mapping[str, Any]] = []
    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("//"):
            continue
        try:
            value = json.loads(stripped)
        except (TypeError, ValueError) as exc:
            raise CuiError(
                "CUI-E-108",
                "invalid JSONL event line",
                field="line",
                details={"line": stripped[:256]},
            ) from exc
        if _is_mapping(value):
            events.append(dict(value))
        elif isinstance(value, list):
            events.extend(dict(item) for item in value if _is_mapping(item))
    return events


def _parse_sse(lines: Iterable[str]) -> list[Mapping[str, Any]]:
    events: list[Mapping[str, Any]] = []
    data: list[str] = []
    frame_event: Optional[str] = None
    frame_id: Optional[str] = None

    def flush() -> None:
        nonlocal data, frame_event, frame_id
        if not data:
            frame_event = None
            frame_id = None
            return
        payload = "\n".join(data)
        try:
            value = json.loads(payload)
        except (TypeError, ValueError) as exc:
            raise CuiError(
                "CUI-E-108",
                "invalid SSE data payload",
                field="data",
                details={"data": payload[:256]},
            ) from exc
        if _is_mapping(value):
            item = dict(value)
        elif isinstance(value, list):
            item = {"events": list(value)}
        else:
            item = {"value": value}
        if frame_event is not None:
            item.setdefault("type", frame_event)
        if frame_id is not None:
            item.setdefault("id", frame_id)
        events.append(item)
        data = []
        frame_event = None
        frame_id = None

    for line in lines:
        if not line.strip():
            flush()
            continue
        if line.startswith(":"):
            continue
        field, sep, value = line.partition(":")
        if not sep:
            continue
        value = value[1:] if value.startswith(" ") else value
        if field == "data":
            data.append(value)
        elif field == "event":
            frame_event = value.strip() or None
        elif field == "id":
            frame_id = value.strip() or None
    flush()
    return events


def _first(mapping: Mapping[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping and mapping[key] is not None:
            return mapping[key]
    return None


def _nested(raw: Mapping[str, Any], *keys: str) -> Any:
    value = _first(raw, *keys)
    if value is not None:
        return value
    for container in ("properties", "session", "part", "metadata", "payload"):
        sub = raw.get(container)
        if _is_mapping(sub):
            value = _first(sub, *keys)
            if value is not None:
                return value
    return None


def _agent_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _nested(raw, "agent", "agent_name", "agentName", "role")
    return str(value) if value is not None else None


def _session_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _nested(raw, "session_id", "sessionID", "sessionId", "session")
    return str(value) if value is not None else None


def _tool_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _nested(raw, "tool", "toolName", "tool_name", "name")
    return str(value) if value is not None else None


def _action_of(raw: Mapping[str, Any]) -> Optional[str]:
    value = _nested(raw, "action_id", "callID", "callId", "call_id", "actionId")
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


class OpenCodeEventSource:
    """In-memory normalized view of an OpenCode event stream / replay file."""

    def __init__(
        self,
        *,
        lines: Optional[Iterable[str]] = None,
        path: Optional[str] = None,
        text: Optional[str] = None,
        workspace_id: str = "",
        project_id: str = "",
        source: str = "opencode",
        attribution: str = "unknown",
    ) -> None:
        if source not in ("opencode", "opencode_db_replay", "opencode_sse"):
            source = "opencode"
        self._name = source
        self._workspace_id = str(workspace_id)
        self._project_id = str(project_id)
        self._default_attribution = (
            attribution if attribution in _ATTRIBUTIONS else "unknown"
        )
        self._closed = False
        self._events: list[HostEvent] = []
        self._malformed = 0

        if lines is None and text is None and path is not None:
            try:
                with open(path, "r", encoding="utf-8") as handle:
                    text = handle.read()
            except OSError as exc:
                raise CuiError(
                    "CUI-E-200", f"cannot read event source: {path}", field="path"
                ) from exc
        if text is not None:
            raw_events = _json_objects(text)
        else:
            raw_events = _parse_jsonl(list(lines or ()))
        self._events = self._normalize_all(raw_events)

    # -- normalization --------------------------------------------------
    def _normalize_all(
        self, raw_events: Iterable[Mapping[str, Any]]
    ) -> list[HostEvent]:
        out: list[HostEvent] = []
        next_seq = 1
        for raw in raw_events:
            event = self._normalize(dict(raw), next_seq)
            next_seq = event.source_seq + 1
            out.append(event)
        out.sort(key=lambda item: item.source_seq)
        return out

    def _normalize(self, raw: Mapping[str, Any], cursor: int) -> HostEvent:
        raw = _unwrap(raw)
        raw_name = _first(raw, "type", "event", "event_type", "kind")
        raw_name = str(raw_name) if raw_name is not None else ""
        canonical = _EVENT_MAP.get(raw_name)

        session_id = _session_of(raw)
        tool = _tool_of(raw)
        action_id = _action_of(raw)
        agent = _agent_of(raw)

        seq_value = _first(raw, "source_seq", "seq", "id")
        try:
            source_seq = int(seq_value)
        except (TypeError, ValueError):
            source_seq = cursor
        if source_seq < cursor:
            source_seq = cursor

        event_type = canonical or raw_name or "unknown"
        coverage = "partial"
        if canonical is not None and self._required_ok(canonical, raw):
            coverage = "complete"
        elif raw.get("coverage") in _COVERAGE:
            coverage = str(raw["coverage"])

        source = _first(raw, "source")
        if event_type == "fs.changed":
            source = "watcher"
        elif source not in _SOURCES:
            source = "kernel"

        attribution = raw.get("attribution")
        if attribution not in _ATTRIBUTIONS:
            attribution = self._default_attribution

        payload = dict(raw)
        if agent is not None:
            payload.setdefault("agent", agent)
        payload.setdefault("raw_event", raw_name)
        if "path" not in payload and _first(raw, "path", "file", "filePath") is not None:
            payload["path"] = _first(raw, "path", "file", "filePath")

        ts = _first(raw, "ts", "time", "timestamp")
        monotonic_raw = _first(raw, "monotonic_ns", "monotonicNs")

        event_id = _first(raw, "event_id", "eventId")
        if event_id is None:
            event_id = f"{self._name}:{source_seq:08d}"

        target_decl = raw.get("target_decl")
        if not _is_mapping(target_decl):
            target_decl = None

        return HostEvent(
            v=SIGNALS_VERSION,
            event_id=str(event_id),
            event_type=event_type,
            ts=str(ts) if ts is not None else "",
            monotonic_ns=int(monotonic_raw or 0),
            source=source,
            source_seq=int(source_seq),
            session_id=session_id,
            action_id=action_id,
            workspace_id=self._workspace_id,
            project_id=self._project_id,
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

    @staticmethod
    def _required_ok(event_type: str, raw: Mapping[str, Any]) -> bool:
        if event_type == "fs.changed":
            return _first(raw, "path", "file", "filePath") is not None
        if event_type in ("action.started", "action.settled", "action.failed"):
            return (
                _tool_of(raw) is not None
                or _action_of(raw) is not None
                or _session_of(raw) is not None
            )
        if event_type == "checkpoint.safe_point":
            return True
        return False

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
        return {
            "state": "stopped" if self._closed else "ready",
            "source": self._name,
            "last_source_seq": last,
            "count": len(self._events),
            "partial": partial,
            "malformed": self._malformed,
        }

    def close(self) -> None:
        self._closed = True


__all__ = ["OpenCodeEventSource"]
