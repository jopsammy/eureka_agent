"""``eureka-runtime-event/v0.1`` JSONL parsing + strict incremental stream.

Contract authority: ``cherry-studio-v1.9/src/main/services/EurekaRuntimeManager.ts``
(schema / event types / phase_id / status / seq semantics).  The event file is
written by the main-process runtime coordinator; this module is a *consumer
only*:

* it never writes the event file, never rewrites state and never guesses a phase;
* ``seq`` must start at 1 and increase by exactly 1 (gap / duplicate /
  out-of-order / run_id mismatch / unknown schema / unknown event / invalid
  status all freeze the stream and surface an :class:`~startup_ui.events.Anomaly`);
* on the first anomaly the stream freezes so the UI can render ``UNDECIDABLE``
  and never "fill green".
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Iterator

from .events import Anomaly, read_jsonl_lines

SCHEMA = "eureka-runtime-event/v0.1"

# Frozen status vocabulary from EurekaRuntimeManager (EUREKA_RUNTIME_STATUSES).
VALID_STATUSES: tuple[str, ...] = ("started", "ok", "fail", "skip", "degraded")

# Frozen event-type vocabulary (EUREKA_RUNTIME_EVENT_TYPES).
EVENT_TYPES: tuple[str, ...] = (
    "run",
    "chatbox_ready",
    "window_visible",
    "prewarm_started",
    "prewarm_step",
    "prewarm_done",
    "prewarm_degraded",
    "prewarm_skipped",
    "eureka_engage_started",
    "eureka_step",
    "eureka_ready",
    "eureka_hydrated",
    "eureka_error",
    "eureka_cancelled",
)

# Prewarm / activation step names (phase_id of *_step events).
PREWARM_STEP_IDS: tuple[str, ...] = ("kernel", "bridge", "api", "models", "agent")
EUREKA_STEP_IDS: tuple[str, ...] = ("activation", "governance")

# phase_id values observed in the real contract (group contract §四).
KNOWN_PHASE_IDS: frozenset[str] = frozenset(
    {
        "run",
        "chatbox",
        "prewarm",
        "engage",
        "hydrate",
        "runtime",
        "governance",
        "prebuilt_build",
        *PREWARM_STEP_IDS,
        *EUREKA_STEP_IDS,
    }
)

REQUIRED_FIELDS: tuple[str, ...] = (
    "schema",
    "run_id",
    "seq",
    "ts",
    "elapsed_ms",
    "event",
    "phase_id",
    "status",
    "detail",
    "evidence_ref",
    "terminal",
)

READY_EVENT = "eureka_ready"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def is_ready_signal(ev: Any) -> bool:
    """Return True **only** for a genuine ``eureka_ready`` + ``ok`` record.

    This is the single, deterministic ready predicate: no amount of
    ``prewarm_done`` / ``chatbox_ready`` / animation / port / API-listening /
    ``phase=idle`` detail can satisfy it.
    """
    return (
        isinstance(ev, dict)
        and ev.get("event") == READY_EVENT
        and ev.get("status") == "ok"
    )


def validate_event(obj: Any) -> list[str]:
    """Return human-readable validation errors (empty == valid)."""
    if not isinstance(obj, dict):
        return ["event is not a JSON object"]

    issues: list[str] = []
    for name in REQUIRED_FIELDS:
        if name not in obj:
            issues.append(f"missing field: {name}")
    if issues:
        return issues

    if obj.get("schema") != SCHEMA:
        issues.append(f"schema mismatch: {obj.get('schema')!r} != {SCHEMA!r}")
    if not isinstance(obj.get("run_id"), str) or not obj.get("run_id"):
        issues.append("run_id must be a non-empty string")
    if not _is_int(obj.get("seq")) or int(obj["seq"]) < 1:
        issues.append("seq must be an integer >= 1")
    if not isinstance(obj.get("ts"), str) or not obj.get("ts"):
        issues.append("ts must be a non-empty string")
    if not _is_int(obj.get("elapsed_ms")) or int(obj["elapsed_ms"]) < 0:
        issues.append("elapsed_ms must be an integer >= 0")
    if obj.get("event") not in EVENT_TYPES:
        issues.append(f"unknown event: {obj.get('event')!r}")
    if not isinstance(obj.get("phase_id"), str) or not obj.get("phase_id"):
        issues.append("phase_id must be a non-empty string")
    elif obj["phase_id"] not in KNOWN_PHASE_IDS:
        issues.append(f"unknown phase_id: {obj['phase_id']!r}")
    if obj.get("status") not in VALID_STATUSES:
        issues.append(
            f"status must be one of {VALID_STATUSES}, got {obj.get('status')!r}"
        )
    if not isinstance(obj.get("detail"), str) or not obj.get("detail").strip():
        issues.append("detail must be a non-empty string")
    refs = obj.get("evidence_ref")
    if not isinstance(refs, list) or not refs or not all(
        isinstance(r, str) and r for r in refs
    ):
        issues.append("evidence_ref must be a non-empty list of non-empty strings")
    if not isinstance(obj.get("terminal"), bool):
        issues.append("terminal must be a boolean")

    if "error_code" in obj and obj["error_code"] is not None and not isinstance(
        obj["error_code"], str
    ):
        issues.append("error_code must be string or null")
    if "degraded" in obj and not isinstance(obj["degraded"], bool):
        issues.append("degraded must be a boolean")
    if "degraded_reasons" in obj:
        reasons = obj["degraded_reasons"]
        if not isinstance(reasons, list) or not all(
            isinstance(r, str) and r for r in reasons
        ):
            issues.append("degraded_reasons must be a list of non-empty strings")
    if "step" in obj and not isinstance(obj["step"], str):
        issues.append("step must be a string")
    if "duration_ms" in obj and (
        not _is_int(obj["duration_ms"]) or int(obj["duration_ms"]) < 0
    ):
        issues.append("duration_ms must be an integer >= 0")
    return issues


def _classify(issues: list[str]) -> str:
    for issue in issues:
        if issue.startswith("schema mismatch"):
            return "unknown_schema"
    for issue in issues:
        if issue.startswith("unknown event"):
            return "unknown_event"
    for issue in issues:
        if issue.startswith("unknown phase"):
            return "unknown_phase"
    for issue in issues:
        if issue.startswith("status must be"):
            return "invalid_status"
    return "invalid_event"


class RuntimeEventStream:
    """Strict, incremental ``eureka-runtime-event/v0.1`` stream (read-only).

    Feed raw JSON objects/lines with :meth:`feed_obj` / :meth:`feed_line`.
    The first structural anomaly freezes the stream (progress stops, still no
    auto-close): the honest ``UNDECIDABLE`` behaviour, never a silent fill.
    """

    def __init__(self) -> None:
        self.run_id: str | None = None
        self.events: list[dict[str, Any]] = []
        self.anomalies: list[Anomaly] = []
        self.last_seq: int = 0
        self.frozen: bool = False
        self._seen_seq: set[int] = set()

    def _anomaly(
        self, code: str, message: str, seq: int | None = None, raw: str | None = None
    ) -> None:
        self.anomalies.append(Anomaly(code=code, message=message, seq=seq, raw=raw))
        self.frozen = True

    def feed_line(self, line: str) -> dict[str, Any] | None:
        text = line.strip()
        if not text:
            return None
        if self.frozen:
            return None
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            self._anomaly("parse_error", f"invalid JSON: {exc}", raw=text[:200])
            return None
        return self.feed_obj(obj)

    def feed_obj(self, obj: Any) -> dict[str, Any] | None:
        if self.frozen:
            return None
        issues = validate_event(obj)
        if issues:
            self._anomaly(
                _classify(issues),
                "; ".join(issues),
                seq=int(obj["seq"]) if _is_int(obj.get("seq")) else None,
            )
            return None

        run_id = obj["run_id"]
        if self.run_id is None:
            self.run_id = run_id
        elif run_id != self.run_id:
            self._anomaly(
                "run_id_mismatch",
                f"run_id {run_id!r} != current {self.run_id!r}",
                seq=int(obj["seq"]),
            )
            return None

        seq = int(obj["seq"])
        if seq in self._seen_seq:
            self._anomaly("seq_duplicate", f"duplicate seq {seq}", seq=seq)
            return None
        expected = self.last_seq + 1  # starts at 1
        if seq < expected:
            self._anomaly("seq_out_of_order", f"seq {seq} < expected {expected}", seq=seq)
            return None
        if seq > expected:
            self._anomaly("seq_gap", f"seq gap {expected} -> {seq}", seq=seq)
            return None

        self.last_seq = seq
        self._seen_seq.add(seq)
        self.events.append(obj)
        return obj


def load_stream(path: str | Path) -> RuntimeEventStream:
    stream = RuntimeEventStream()
    for _line_no, line in read_jsonl_lines(path):
        stream.feed_line(line)
    return stream


def load_stream_from_objects(objects: Iterable[Any]) -> RuntimeEventStream:
    stream = RuntimeEventStream()
    for obj in objects:
        stream.feed_obj(obj)
    return stream


def parse_all_lines(lines: Iterable[str]) -> tuple[list[dict[str, Any]], list[Anomaly]]:
    """Parse all lines without freezing (used by verifiers / tests)."""
    events: list[dict[str, Any]] = []
    anomalies: list[Anomaly] = []
    run_id: str | None = None
    last_seq = 0
    seen: set[int] = set()
    for line_no, line in enumerate(lines, start=1):
        text = line.strip()
        if not text:
            continue
        try:
            obj = json.loads(text)
        except json.JSONDecodeError as exc:
            anomalies.append(Anomaly("parse_error", f"line {line_no}: invalid JSON: {exc}"))
            continue
        issues = validate_event(obj)
        if issues:
            anomalies.append(
                Anomaly(_classify(issues), f"line {line_no}: {'; '.join(issues)}")
            )
            continue
        if run_id is None:
            run_id = obj["run_id"]
        elif obj["run_id"] != run_id:
            anomalies.append(Anomaly("run_id_mismatch", f"line {line_no}: run_id changed"))
            continue
        seq = int(obj["seq"])
        if seq in seen:
            anomalies.append(
                Anomaly("seq_duplicate", f"line {line_no}: duplicate seq {seq}", seq=seq)
            )
            continue
        if seq != last_seq + 1:
            anomalies.append(
                Anomaly(
                    "seq_gap",
                    f"line {line_no}: expected seq {last_seq + 1}, got {seq}",
                    seq=seq,
                )
            )
            continue
        last_seq = seq
        seen.add(seq)
        events.append(obj)
    return events, anomalies


def read_all_lines(path: str | Path) -> Iterator[str]:
    for _line_no, line in read_jsonl_lines(path):
        yield line
