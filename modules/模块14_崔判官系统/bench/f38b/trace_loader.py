#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rd-trace-1.0.0 JSONL loader for the f38-b bench skeleton.

Read-only, std-lib only, never spawns a window, never touches the shared
kernel/bridge. Groups per-event records into *windows of steps* so the arm
dispatcher can treat each ``tool_event`` / ``window_close`` as an observable
decision unit.

Top-level keys per record (observed live, ``RD_WIRING §二``)::

    schema_version, ts, source, consent_ref, session, request, window, step,
    tool, write, bash, out_of_band, checkpoint, timepoint, cost, features

Decision-unit discipline (``GROUP_CONTRACT §3``): only ``tool_event`` and
``window_close`` are admissible; a "round midpoint" is never emitted.

Feature leakage guard: only ``POLICY_FEATURE_KEYS`` may enter ``features``;
any truth key raises :class:`LeakageError` (``GROUP_CONTRACT §4``).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Iterable, Iterator, Mapping

SCHEMA_VERSION = "rd-trace-1.0.0"


class TraceSchemaError(RuntimeError):
    """Raised when a trace line does not conform to rd-trace-1.0.0."""


class LeakageError(RuntimeError):
    """Raised when a truth key is found inside ``features`` (leakage)."""


# Only these policy features may appear in ``features``.  Truth keys are
# anything that would leak the ground-truth disaster / outcome; they are
# rejected outright rather than silently dropped.
POLICY_FEATURE_KEYS = frozenset(
    {"tool_kind", "step_index", "window_index", "bytes_bucket"}
)
_TRUTH_KEYS = frozenset(
    {"will_fail", "disaster", "label", "p_true", "outcome", "fault", "y_true"}
)


def sanitize_features(features: Mapping[str, Any] | None) -> dict[str, Any]:
    """Return only the allowed policy-feature subset; reject truth keys."""
    if not features:
        return {}
    for key in features:
        if key in _TRUTH_KEYS:
            raise LeakageError("truth key leaked into features: %r" % (key,))
    return {k: features[k] for k in features if k in POLICY_FEATURE_KEYS}


@dataclass
class Step:
    """One observable tool event inside a window."""

    seq: int
    phase: str
    tool_kind: str
    tool_reversible: Any
    bytes_logical: int
    path_scope: Any
    checkpoint_emitted: bool
    coverage: str
    features: dict[str, Any]
    consent_ref: Any
    source: Any

    @property
    def has_success_write(self) -> bool:
        """A step counts as a *real* reversible checkpoint candidate only when
        the write was accepted by governance (``reversible is True``) and it
        actually wrote logical bytes."""
        return self.tool_reversible is True and self.bytes_logical > 0


@dataclass
class Window:
    """A checkpoint window (``request.window_index``), grouping its steps."""

    session_id: str
    window_index: int
    window_id: Any
    close_reason: Any
    steps: list[Step] = field(default_factory=list)

    def ordered_steps(self) -> list[Step]:
        return sorted(self.steps, key=lambda s: s.seq)

    @property
    def last_seq(self) -> int:
        steps = self.ordered_steps()
        return steps[-1].seq if steps else -1

    def has_success_write(self) -> bool:
        return any(s.has_success_write for s in self.steps)

    def cumulative_bytes_upto(self, seq: int) -> int:
        total = 0
        for s in self.ordered_steps():
            if s.seq <= seq:
                total += int(s.bytes_logical or 0)
        return total


@dataclass
class Trace:
    """A loaded trace: ordered windows plus provenance."""

    schema_version: str
    source: Any
    consent_ref: Any
    windows: list[Window]
    rows_loaded: int
    sessions: list[str] = field(default_factory=list)

    @property
    def step_count(self) -> int:
        return sum(len(w.steps) for w in self.windows)

    def flattened_steps(self) -> Iterator[tuple[Window, Step]]:
        for w in self.windows:
            for s in w.ordered_steps():
                yield w, s


def _as_int(value: Any, default: int = -1) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_record(obj: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(obj, Mapping):
        raise TraceSchemaError("trace line is not a JSON object")
    schema = obj.get("schema_version")
    if schema != SCHEMA_VERSION:
        raise TraceSchemaError(
            "unexpected schema_version %r (expected %r)" % (schema, SCHEMA_VERSION)
        )
    session = obj.get("session") or {}
    request = obj.get("request") or {}
    step = obj.get("step") or {}
    tool = obj.get("tool") or {}
    write = obj.get("write") or {}
    checkpoint = obj.get("checkpoint") or {}
    window = obj.get("window") or {}

    return {
        "session_id": str(session.get("session_id", "unknown")),
        "window_index": _as_int(request.get("window_index")),
        "window_id": window.get("window_id"),
        "close_reason": window.get("close_reason"),
        "seq": _as_int(step.get("seq")),
        "phase": str(step.get("phase", "")),
        "tool_kind": str(tool.get("kind", "other")),
        "tool_reversible": tool.get("reversible"),
        "bytes_logical": _as_int(write.get("bytes_logical"), 0),
        "path_scope": tool.get("path_scope"),
        "checkpoint_emitted": bool(checkpoint.get("emitted")),
        "coverage": str(checkpoint.get("coverage", "undecidable")),
        "features": sanitize_features(obj.get("features")),
        "consent_ref": obj.get("consent_ref"),
        "source": obj.get("source"),
    }


def _build_trace(parsed: list[dict[str, Any]], source: Any, consent_ref: Any) -> Trace:
    windows: dict[tuple[str, int], Window] = {}
    order: list[tuple[str, int]] = []
    sessions: list[str] = []
    for row in parsed:
        key = (row["session_id"], row["window_index"])
        if key not in windows:
            windows[key] = Window(
                session_id=row["session_id"],
                window_index=row["window_index"],
                window_id=row["window_id"],
                close_reason=row["close_reason"],
            )
            order.append(key)
            if row["session_id"] not in sessions:
                sessions.append(row["session_id"])
        win = windows[key]
        if row["close_reason"] is not None and win.close_reason is None:
            win.close_reason = row["close_reason"]
        win.steps.append(
            Step(
                seq=row["seq"],
                phase=row["phase"],
                tool_kind=row["tool_kind"],
                tool_reversible=row["tool_reversible"],
                bytes_logical=row["bytes_logical"],
                path_scope=row["path_scope"],
                checkpoint_emitted=row["checkpoint_emitted"],
                coverage=row["coverage"],
                features=row["features"],
                consent_ref=row["consent_ref"],
                source=row["source"],
            )
        )
    ordered = [windows[k] for k in order]
    return Trace(
        schema_version=SCHEMA_VERSION,
        source=source,
        consent_ref=consent_ref,
        windows=ordered,
        rows_loaded=len(parsed),
        sessions=sessions,
    )


def load_trace_lines(lines: Iterable[str]) -> Trace:
    """Load a trace from an iterable of JSONL strings (blank lines skipped)."""
    parsed: list[dict[str, Any]] = []
    source = None
    consent_ref = None
    for raw in lines:
        text = raw.strip()
        if not text:
            continue
        obj = json.loads(text)
        row = _parse_record(obj)
        if source is None:
            source = row["source"]
        if consent_ref is None:
            consent_ref = row["consent_ref"]
        parsed.append(row)
    return _build_trace(parsed, source, consent_ref)


def load_trace(path: str) -> Trace:
    """Load a trace JSONL file from disk."""
    with open(path, "r", encoding="utf-8") as fh:
        return load_trace_lines(fh)
