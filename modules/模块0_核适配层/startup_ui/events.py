"""bringup JSONL event parsing + strict incremental stream.

Contract: ``eureka-bringup-event/v0.1`` (see
``test_reports/f43/design/U0_bringup_ui_design.md`` §2).

The reader is a *consumer only*: it never writes the event file, never guesses a
missing phase and never "fills green".  Any structural anomaly (seq gap,
duplicate / out-of-order seq, run_id mismatch, unknown phase, invalid enum,
schema mismatch) freezes the stream and surfaces an ``Anomaly`` so the UI can
render ``UNDECIDABLE``.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Iterator

from . import phases

SCHEMA = "eureka-bringup-event/v0.1"
RUN_SCHEMA = "eureka-bringup-run/v0.1"
VALID_STATUSES: tuple[str, ...] = ("started", "ok", "fail", "skip")
TERMINAL_STATUSES: tuple[str, ...] = ("ok", "fail", "skip")
REQUIRED_FIELDS: tuple[str, ...] = (
    "schema",
    "run_id",
    "seq",
    "phase_id",
    "status",
    "detail",
    "evidence_ref",
    "terminal",
)


@dataclass
class Anomaly:
    code: str
    message: str
    seq: int | None = None
    raw: str | None = None

    def as_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message, "seq": self.seq}


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def validate_event(obj: Any, phase_order: list[str] | None = None) -> list[str]:
    """Return a list of human-readable validation errors (empty == valid)."""
    issues: list[str] = []
    if not isinstance(obj, dict):
        return ["event is not a JSON object"]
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
    if not isinstance(obj.get("phase_id"), str) or not obj.get("phase_id"):
        issues.append("phase_id must be a non-empty string")
    if obj.get("status") not in VALID_STATUSES:
        issues.append(f"status must be one of {VALID_STATUSES}, got {obj.get('status')!r}")
    if not isinstance(obj.get("detail"), str) or not obj.get("detail").strip():
        issues.append("detail must be a non-empty string")
    refs = obj.get("evidence_ref")
    if not isinstance(refs, list) or not refs or not all(isinstance(r, str) and r for r in refs):
        issues.append("evidence_ref must be a non-empty list of non-empty strings")
    if not isinstance(obj.get("terminal"), bool):
        issues.append("terminal must be a boolean")
    if "elapsed_ms" in obj and (not _is_int(obj["elapsed_ms"]) or int(obj["elapsed_ms"]) < 0):
        issues.append("elapsed_ms must be an integer >= 0")
    if "attempt" in obj and (not _is_int(obj["attempt"]) or int(obj["attempt"]) < 1):
        issues.append("attempt must be an integer >= 1")

    status = obj.get("status")
    if status == "fail":
        code = obj.get("error_code")
        if not isinstance(code, str) or not code:
            issues.append("status=fail requires a non-empty error_code")
    if "error_code" in obj and obj["error_code"] is not None and not isinstance(obj["error_code"], str):
        issues.append("error_code must be string or null")

    phase_id = obj.get("phase_id")
    if isinstance(phase_id, str):
        if phase_id == phases.RUN_PHASE:
            run = obj.get("run")
            if not isinstance(run, dict):
                issues.append("phase_id=run requires a run object")
            else:
                for key, typ in (
                    ("tag", str),
                    ("offset", int),
                    ("producer_kind", str),
                    ("producer_pid", int),
                ):
                    if not isinstance(run.get(key), typ):
                        issues.append(f"run.{key} must be {typ.__name__}")
                if status == "started":
                    order = run.get("phase_order")
                    if not isinstance(order, list) or not order or not all(
                        isinstance(p, str) and p for p in order
                    ):
                        issues.append("run.started requires non-empty phase_order")
        else:
            if not phases.is_known_phase(phase_id, phase_order):
                issues.append(f"unknown phase_id: {phase_id!r}")
    return issues


class EventStream:
    """Strict, incremental bringup event stream for the UI.

    Feed raw JSON objects/lines with :meth:`feed_obj` / :meth:`feed_line`.
    On the first anomaly the stream freezes (progress stops, no auto-close):
    this is the honest ``UNDECIDABLE`` behaviour, never a silent fill.
    """

    def __init__(self) -> None:
        self.run_id: str | None = None
        self.phase_order: list[str] | None = None
        self.events: list[dict[str, Any]] = []
        self.anomalies: list[Anomaly] = []
        self.last_seq: int = 0
        self.frozen: bool = False
        self._seen_seq: set[int] = set()

    # -- anomaly helpers -------------------------------------------------
    def _anomaly(self, code: str, message: str, seq: int | None = None, raw: str | None = None) -> None:
        self.anomalies.append(Anomaly(code=code, message=message, seq=seq, raw=raw))
        self.frozen = True

    # -- ingestion -------------------------------------------------------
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
        issues = validate_event(obj, self.phase_order)
        if issues:
            seq = obj.get("seq") if isinstance(obj, dict) else None
            code = "unknown_phase" if any("unknown phase_id" in i for i in issues) else "invalid_event"
            self._anomaly(code, "; ".join(issues), seq=seq if _is_int(seq) else None)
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
        expected = self.last_seq + 1
        if seq < expected:
            self._anomaly("seq_out_of_order", f"seq {seq} < expected {expected}", seq=seq)
            return None
        if seq > expected:
            self._anomaly("seq_gap", f"seq gap {expected} -> {seq}", seq=seq)
            return None

        if obj["phase_id"] == phases.RUN_PHASE and obj["status"] == "started":
            order = obj.get("run", {}).get("phase_order")
            if not isinstance(order, list) or not order:
                self._anomaly("run_missing_phase_order", "run started without phase_order", seq=seq)
                return None
            self.phase_order = list(order)

        # Contract: run started is seq=1 and declares phase_order.  Without it
        # there is no honest progress denominator.
        if not self.events and not (
            obj["phase_id"] == phases.RUN_PHASE and obj["status"] == "started"
        ):
            self._anomaly(
                "run_started_missing",
                "first event is not run started (no phase_order)",
                seq=seq,
            )
            return None

        known = phases.is_known_phase(obj["phase_id"], self.phase_order)
        if not known:
            self._anomaly("unknown_phase", f"unknown phase_id {obj['phase_id']!r}", seq=seq)
            return None

        self.last_seq = seq
        self._seen_seq.add(seq)
        self.events.append(obj)
        return obj


def read_jsonl_lines(path: str | Path) -> Iterator[tuple[int, str]]:
    """Yield ``(line_no, line)`` for a UTF-8 JSONL file, never raising on decode."""
    p = Path(path)
    with p.open("r", encoding="utf-8", errors="replace") as fh:
        for idx, line in enumerate(fh, start=1):
            yield idx, line.rstrip("\n")


def load_stream_from_objects(objects: Iterable[Any]) -> EventStream:
    stream = EventStream()
    for obj in objects:
        stream.feed_obj(obj)
    return stream


def load_stream(path: str | Path) -> EventStream:
    stream = EventStream()
    for _line_no, line in read_jsonl_lines(path):
        stream.feed_line(line)
    return stream


class TailReader:
    """Incremental byte-offset tail reader (UTF-8, partial-line safe).

    Read-only.  Detects truncation/rotation (``size < offset``) and resets so a
    new run file is followed from the beginning.
    """

    def __init__(self, path: str | Path | None = None) -> None:
        self.path: Path | None = Path(path) if path else None
        self.offset = 0
        self._partial = b""
        self._mtime_ns: int | None = None
        self._head_fp: bytes | None = None
        self.reset_count = 0

    def set_path(self, path: str | Path | None) -> None:
        new_path = Path(path) if path else None
        if new_path != self.path:
            self.path = new_path
            self.offset = 0
            self._partial = b""
            self._mtime_ns = None
            self._head_fp = None
            self.reset_count += 1

    def exists(self) -> bool:
        return self.path is not None and self.path.exists()

    def _read_head(self) -> bytes:
        if self.path is None:
            return b""
        try:
            with self.path.open("rb") as fh:
                return fh.read(64)
        except OSError:
            return b""

    def _reset(self) -> None:
        self.offset = 0
        self._partial = b""
        self._head_fp = None
        self.reset_count += 1

    def read_new(self) -> list[str]:
        if self.path is None or not self.path.exists():
            return []
        try:
            stat = self.path.stat()
        except OSError:
            return []
        size, mtime_ns = stat.st_size, stat.st_mtime_ns
        if size < self.offset:
            self._reset()
        elif size == self.offset:
            # Same size but rewritten in place (truncate + rewrite) => reset.
            rewritten = self._mtime_ns is not None and mtime_ns != self._mtime_ns
            if not rewritten and self.offset > 0 and self._head_fp is not None:
                rewritten = self._read_head() != self._head_fp
            if rewritten:
                self._reset()
            else:
                self._mtime_ns = mtime_ns
                return []
        if size == self.offset:
            self._mtime_ns = mtime_ns
            return []
        try:
            with self.path.open("rb") as fh:
                fh.seek(self.offset)
                chunk = fh.read()
        except OSError:
            return []
        self.offset += len(chunk)
        self._mtime_ns = mtime_ns
        self._head_fp = self._read_head()
        data = self._partial + chunk
        parts = data.split(b"\n")
        self._partial = parts.pop() if parts else b""
        return [p.decode("utf-8", errors="replace").rstrip("\r") for p in parts]



def parse_all_lines(lines: Iterable[str]) -> tuple[list[dict[str, Any]], list[Anomaly]]:
    """Parse *all* lines without freezing (used by the verifier).

    This is for judging a stream, not for driving the UI: it collects valid
    events plus every structural anomaly (it does not stop at the first one).
    """
    events: list[dict[str, Any]] = []
    anomalies: list[Anomaly] = []
    run_id: str | None = None
    phase_order: list[str] | None = None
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
        issues = validate_event(obj, phase_order)
        if issues:
            anomalies.append(Anomaly("invalid_event", f"line {line_no}: {'; '.join(issues)}"))
            continue
        if run_id is None:
            run_id = obj["run_id"]
        elif obj["run_id"] != run_id:
            anomalies.append(Anomaly("run_id_mismatch", f"line {line_no}: run_id changed"))
            continue
        seq = int(obj["seq"])
        if seq in seen:
            anomalies.append(Anomaly("seq_duplicate", f"line {line_no}: duplicate seq {seq}", seq=seq))
            continue
        if seq != last_seq + 1:
            anomalies.append(
                Anomaly("seq_gap", f"line {line_no}: expected seq {last_seq + 1}, got {seq}", seq=seq)
            )
            continue
        if obj["phase_id"] == phases.RUN_PHASE and obj["status"] == "started":
            order = obj.get("run", {}).get("phase_order")
            if isinstance(order, list) and order:
                phase_order = list(order)
        if not events and not (
            obj["phase_id"] == phases.RUN_PHASE and obj["status"] == "started"
        ):
            anomalies.append(
                Anomaly("run_started_missing", f"line {line_no}: first event is not run started", seq=seq)
            )
            continue
        if not phases.is_known_phase(obj["phase_id"], phase_order):
            anomalies.append(
                Anomaly("unknown_phase", f"line {line_no}: unknown phase {obj['phase_id']!r}", seq=seq)
            )
            continue
        last_seq = seq
        seen.add(seq)
        events.append(obj)
    return events, anomalies
