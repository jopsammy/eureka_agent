"""``cui.timeline/1.0.0`` — action / round / session timeline queries.

The service is a read-only consumer of action records plus the CAS.  It never
writes IDE files, never shells out to git, and never resolves a path on behalf
of ``get_content`` (that method accepts only a content OID).

Design anchors:
  * 13 §4  — the eight read methods plus ``get_content``.
  * 13 §5  — deterministic hunk attribution with an explicit ``undecidable``.
  * 13 §6  — three-valued coverage, aggregated by ``worst``.
  * 13 §8  — the legacy matrix (``legacy`` always reports ``partial``).
"""

from __future__ import annotations

import base64
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Iterable, Mapping, Sequence

from ..constants import TIMELINE_VERSION
from ..errors import CuiError
from ..root.normalize import path_normalize
from ..types import Coverage

TIMELINE_PROTOCOL = TIMELINE_VERSION

INLINE_CONTENT_MAX_BYTES = 2 * 1024 * 1024
LARGE_FILE_THRESHOLD = 8 * 1024 * 1024
LARGE_DIFF_MAX_BYTES = 8 * 1024 * 1024
CAS_CHUNK_BYTES = 262144
CAS_CHUNK_MAX = 1048576
HUNK_PAGE_LIMIT = 200
HUNK_PAGE_MAX = 1000
SUBTREE_ENTRY_LIMIT = 100000
PROVENANCE_CHAIN_MAX = 64
PROVENANCE_MAX_CELLS = 4_000_000
DIFF_ALGO_VERSION = "lcs-deterministic/1"

COVERAGE_ORDER = {"complete": 0, "partial": 1, "undecidable": 2}
BLOCKING_SET = {
    "CUI-E-302",
    "CUI-E-306",
    "CUI-E-402",
    "CUI-E-901",
    "CUI-E-902",
    "CUI-E-903",
    "CUI-E-905",
    "CUI-E-304",
    "CUI-E-203",
}
UNDECIDABLE_CODES = {"CUI-E-901", "CUI-E-903", "CUI-E-304", "CUI-E-203"}
PARTIAL_CODES = {"CUI-E-302", "CUI-E-306", "CUI-E-402", "CUI-E-902", "CUI-E-905"}


def _worst(*values: Coverage) -> Coverage:
    result: Coverage = "complete"
    for value in values:
        if COVERAGE_ORDER[value] > COVERAGE_ORDER[result]:
            result = value
    return result


def _coerce_coverage(value: Any) -> Coverage:
    text = str(value or "undecidable")
    if text not in COVERAGE_ORDER:
        return "undecidable"
    return text  # type: ignore[return-value]


def _normalize_path(value: Any) -> str:
    return path_normalize(value).canonical


def _normalize_oid(value: Any) -> str:
    if not isinstance(value, str):
        raise CuiError("CUI-E-109", "content_oid must be a string", field="content_oid")
    text = value[7:] if value.startswith("sha256:") else value
    if len(text) != 64:
        raise CuiError("CUI-E-109", "content_oid must be 64 hex characters", field="content_oid")
    lowered = text.lower()
    if any(ch not in "0123456789abcdef" for ch in lowered):
        raise CuiError("CUI-E-109", "content_oid must be hexadecimal", field="content_oid")
    return lowered


def _encoding_of(data: bytes) -> str:
    if b"\x00" in data[:8192]:
        return "binary"
    try:
        data.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "unknown"


def _split_lines(data: bytes) -> list[str]:
    text = data.decode("utf-8")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if text == "":
        return []
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    return lines


# ---------------------------------------------------------------------------
# record types
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class FileChange:
    path: str
    change_kind: str = "unknown"
    before_oid: str | None = None
    after_oid: str | None = None
    size_before: int | None = None
    size_after: int | None = None
    binary: bool = False
    large: bool = False
    rename_of: str | None = None
    content_available: bool = True
    reason_codes: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "FileChange":
        if not isinstance(value, Mapping):
            raise CuiError("CUI-E-100", "change must be an object", field="changes")
        path = _normalize_path(value.get("path"))
        before = value.get("before_oid", value.get("before"))
        after = value.get("after_oid", value.get("after"))
        return cls(
            path=path,
            change_kind=str(value.get("change_kind", value.get("kind", "unknown"))),
            before_oid=None if before in (None, "") else _normalize_oid(before),
            after_oid=None if after in (None, "") else _normalize_oid(after),
            size_before=_maybe_int(value.get("size_before")),
            size_after=_maybe_int(value.get("size_after")),
            binary=bool(value.get("binary", False)),
            large=bool(value.get("large", False)),
            rename_of=None if value.get("rename_of") in (None, "") else _normalize_path(value["rename_of"]),
            content_available=bool(value.get("content_available", True)),
            reason_codes=tuple(str(item) for item in value.get("reason_codes", ())),
        )


@dataclass(frozen=True)
class ActionRecord:
    action_id: str
    seq: int
    session_id: str
    round_id: str
    parent_action_id: str | None = None
    started_at: str = ""
    ended_at: str | None = None
    actor: str = "unknown"
    trigger: str = "watcher"
    tool: str | None = None
    status: str = "unknown"
    checkpoint_seq: int | None = None
    root_before: str | None = None
    root_after: str | None = None
    changes: tuple[FileChange, ...] = ()
    coverage: Coverage = "undecidable"
    out_of_scope: str = "none"
    concurrent: bool = False
    reason_codes: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "ActionRecord":
        if not isinstance(value, Mapping):
            raise CuiError("CUI-E-100", "action must be an object", field="action")
        action_id = str(value.get("action_id") or value.get("id") or "")
        if not action_id:
            raise CuiError("CUI-E-100", "action_id is required", field="action_id")
        session_id = str(value.get("session_id") or "")
        if not session_id:
            raise CuiError("CUI-E-100", "session_id is required", field="session_id")
        round_id = str(value.get("round_id") or "")
        if not round_id:
            raise CuiError("CUI-E-100", "round_id is required", field="round_id")
        return cls(
            action_id=action_id,
            seq=_safe_int(value.get("seq", 0), "seq"),
            session_id=session_id,
            round_id=round_id,
            parent_action_id=value.get("parent_action_id"),
            started_at=str(value.get("started_at", "")),
            ended_at=value.get("ended_at"),
            actor=str(value.get("actor", "unknown")),
            trigger=str(value.get("trigger", "watcher")),
            tool=value.get("tool"),
            status=str(value.get("status", "unknown")),
            checkpoint_seq=_maybe_int(value.get("checkpoint_seq")),
            root_before=value.get("root_before"),
            root_after=value.get("root_after"),
            changes=tuple(FileChange.from_mapping(item) for item in value.get("changes", ())),
            coverage=_coerce_coverage(value.get("coverage")),
            out_of_scope=str(value.get("out_of_scope", "none")),
            concurrent=bool(value.get("concurrent", False)),
            reason_codes=tuple(str(item) for item in value.get("reason_codes", ())),
        )


@dataclass(frozen=True)
class RoundRecord:
    round_id: str
    session_id: str
    parent_round_id: str | None = None
    index: int = 1
    started_at: str = ""
    ended_at: str | None = None
    action_ids: tuple[str, ...] = ()
    checkpoint_seq_start: int | None = None
    checkpoint_seq_end: int | None = None
    root_start: str | None = None
    root_end: str | None = None
    coverage: Coverage = "undecidable"
    status: str = "open"
    open_action_ids: tuple[str, ...] = ()
    out_of_scope_count: int = 0
    binary_paths: tuple[str, ...] = ()
    large_paths: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "RoundRecord":
        round_id = str(value.get("round_id") or value.get("id") or "")
        if not round_id:
            raise CuiError("CUI-E-100", "round_id is required", field="round_id")
        return cls(
            round_id=round_id,
            session_id=str(value.get("session_id") or ""),
            parent_round_id=value.get("parent_round_id"),
            index=_safe_int(value.get("index", 1), "index"),
            started_at=str(value.get("started_at", "")),
            ended_at=value.get("ended_at"),
            action_ids=tuple(str(item) for item in value.get("action_ids", ())),
            checkpoint_seq_start=_maybe_int(value.get("checkpoint_seq_start")),
            checkpoint_seq_end=_maybe_int(value.get("checkpoint_seq_end")),
            root_start=value.get("root_start"),
            root_end=value.get("root_end"),
            coverage=_coerce_coverage(value.get("coverage")),
            status=str(value.get("status", "open")),
            open_action_ids=tuple(str(item) for item in value.get("open_action_ids", ())),
            out_of_scope_count=_safe_int(value.get("out_of_scope_count", 0), "out_of_scope_count"),
            binary_paths=tuple(str(item) for item in value.get("binary_paths", ())),
            large_paths=tuple(str(item) for item in value.get("large_paths", ())),
        )


@dataclass(frozen=True)
class SessionRecord:
    session_id: str
    parent_session_id: str | None = None
    worktree_id: str = ""
    adapter: str = "opencode"
    started_at: str = ""
    ended_at: str | None = None
    round_ids: tuple[str, ...] = ()
    action_count: int = 0
    checkpoint_seq_min: int | None = None
    checkpoint_seq_max: int | None = None
    root_start: str | None = None
    root_end: str | None = None
    coverage: Coverage = "undecidable"
    status: str = "open"
    reason_codes: tuple[str, ...] = ()

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "SessionRecord":
        session_id = str(value.get("session_id") or value.get("id") or "")
        if not session_id:
            raise CuiError("CUI-E-100", "session_id is required", field="session_id")
        return cls(
            session_id=session_id,
            parent_session_id=value.get("parent_session_id"),
            worktree_id=str(value.get("worktree_id", "")),
            adapter=str(value.get("adapter", "opencode")),
            started_at=str(value.get("started_at", "")),
            ended_at=value.get("ended_at"),
            round_ids=tuple(str(item) for item in value.get("round_ids", ())),
            action_count=_safe_int(value.get("action_count", 0), "action_count"),
            checkpoint_seq_min=_maybe_int(value.get("checkpoint_seq_min")),
            checkpoint_seq_max=_maybe_int(value.get("checkpoint_seq_max")),
            root_start=value.get("root_start"),
            root_end=value.get("root_end"),
            coverage=_coerce_coverage(value.get("coverage")),
            status=str(value.get("status", "open")),
            reason_codes=tuple(str(item) for item in value.get("reason_codes", ())),
        )


def _maybe_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return _safe_int(value, "value")


def _safe_int(value: Any, field: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise CuiError("CUI-E-100", f"{field} must be an integer", field=field) from exc


# ---------------------------------------------------------------------------
# in-memory store (tests, local composition, journal-backed adapters)
# ---------------------------------------------------------------------------
class MemoryTimelineStore:
    """Minimal mutable timeline store; rounds and sessions are derived lazily."""

    def __init__(self, *, legacy: bool = False) -> None:
        self.legacy = bool(legacy)
        self._actions: dict[str, ActionRecord] = {}
        self._rounds: dict[str, RoundRecord] = {}
        self._sessions: dict[str, SessionRecord] = {}

    def add_action(self, action: ActionRecord | Mapping[str, Any]) -> ActionRecord:
        record = action if isinstance(action, ActionRecord) else ActionRecord.from_mapping(action)
        self._actions[record.action_id] = record
        return record

    def add_round(self, round_record: RoundRecord | Mapping[str, Any]) -> RoundRecord:
        record = round_record if isinstance(round_record, RoundRecord) else RoundRecord.from_mapping(round_record)
        self._rounds[record.round_id] = record
        return record

    def add_session(self, session: SessionRecord | Mapping[str, Any]) -> SessionRecord:
        record = session if isinstance(session, SessionRecord) else SessionRecord.from_mapping(session)
        self._sessions[record.session_id] = record
        return record

    def action(self, action_id: str) -> ActionRecord | None:
        return self._actions.get(str(action_id))

    def actions(self, session_id: str | None = None, round_id: str | None = None) -> list[ActionRecord]:
        items = list(self._actions.values())
        if session_id is not None:
            items = [item for item in items if item.session_id == str(session_id)]
        if round_id is not None:
            items = [item for item in items if item.round_id == str(round_id)]
        return sorted(items, key=lambda item: (int(item.seq), item.action_id))

    def round(self, round_id: str) -> RoundRecord | None:
        key = str(round_id)
        if key in self._rounds:
            return self._rounds[key]
        actions = self.actions(round_id=key)
        if not actions:
            return None
        return _derive_round(key, actions)

    def session(self, session_id: str) -> SessionRecord | None:
        key = str(session_id)
        if key in self._sessions:
            return self._sessions[key]
        actions = self.actions(session_id=key)
        if not actions:
            return None
        rounds = [self.round(rid) for rid in sorted({item.round_id for item in actions})]
        return _derive_session(key, actions, [item for item in rounds if item is not None])

    def roots(self) -> set[str]:
        out: set[str] = set()
        for action in self._actions.values():
            for value in (action.root_before, action.root_after):
                if value:
                    out.add(str(value))
        for round_record in self._rounds.values():
            for value in (round_record.root_start, round_record.root_end):
                if value:
                    out.add(str(value))
        for session in self._sessions.values():
            for value in (session.root_start, session.root_end):
                if value:
                    out.add(str(value))
        return out


def _derive_round(round_id: str, actions: Sequence[ActionRecord]) -> RoundRecord:
    ordered = sorted(actions, key=lambda item: (int(item.seq), item.action_id))
    open_ids = tuple(item.action_id for item in ordered if item.status != "settled")
    return RoundRecord(
        round_id=round_id,
        session_id=ordered[0].session_id if ordered else "",
        index=1,
        started_at=ordered[0].started_at if ordered else "",
        ended_at=ordered[-1].ended_at if ordered else None,
        action_ids=tuple(item.action_id for item in ordered),
        checkpoint_seq_start=ordered[0].checkpoint_seq if ordered else None,
        checkpoint_seq_end=ordered[-1].checkpoint_seq if ordered else None,
        root_start=ordered[0].root_before if ordered else None,
        root_end=ordered[-1].root_after if ordered else None,
        coverage=_worst(*(_effective_action_coverage(item) for item in ordered)) if ordered else "complete",
        status="closed" if not open_ids else "open",
        open_action_ids=open_ids,
        out_of_scope_count=sum(1 for item in ordered if item.out_of_scope != "none"),
        binary_paths=tuple(sorted({change.path for item in ordered for change in item.changes if change.binary})),
        large_paths=tuple(sorted({change.path for item in ordered for change in item.changes if change.large})),
    )


def _derive_session(
    session_id: str, actions: Sequence[ActionRecord], rounds: Sequence[RoundRecord]
) -> SessionRecord:
    ordered = sorted(actions, key=lambda item: (int(item.seq), item.action_id))
    ordered_rounds = sorted(rounds, key=lambda item: (item.index, item.round_id))
    open_actions = [item for item in ordered if item.status != "settled"]
    return SessionRecord(
        session_id=session_id,
        worktree_id="",
        started_at=ordered[0].started_at if ordered else "",
        ended_at=ordered[-1].ended_at if ordered else None,
        round_ids=tuple(item.round_id for item in ordered_rounds),
        action_count=len(ordered),
        checkpoint_seq_min=min((item.checkpoint_seq for item in ordered if item.checkpoint_seq is not None), default=None),
        checkpoint_seq_max=max((item.checkpoint_seq for item in ordered if item.checkpoint_seq is not None), default=None),
        root_start=ordered_rounds[0].root_start if ordered_rounds else (ordered[0].root_before if ordered else None),
        root_end=ordered_rounds[-1].root_end if ordered_rounds else (ordered[-1].root_after if ordered else None),
        coverage=_worst(*(item.coverage for item in ordered_rounds)) if ordered_rounds else "complete",
        status="closed" if not open_actions else "open",
        reason_codes=tuple(sorted({code for item in ordered for code in item.reason_codes})),
    )


def _missing_for_actions(actions: Sequence[ActionRecord]) -> list[str]:
    missing: list[str] = []
    for action in actions:
        if action.status != "settled":
            missing.append(f"signal:settle:{action.action_id}")
        for change in action.changes:
            if not change.content_available:
                missing.append(f"content_oid:{action.action_id}:{change.path}")
            if change.binary:
                missing.append(f"binary_diff:{action.action_id}:{change.path}")
            if change.large:
                missing.append(f"large_diff:{action.action_id}:{change.path}")
    return missing


def _effective_action_coverage(action: ActionRecord) -> Coverage:
    coverage = _coerce_coverage(action.coverage)
    if action.status != "settled":
        coverage = _worst(coverage, "partial")
    if action.out_of_scope != "none":
        if action.out_of_scope in ("bash_opaque", "unknown"):
            coverage = _worst(coverage, "undecidable")
        else:
            coverage = _worst(coverage, "partial")
    if action.concurrent:
        coverage = _worst(coverage, "undecidable")
    for code in action.reason_codes:
        if code in UNDECIDABLE_CODES:
            coverage = _worst(coverage, "undecidable")
        elif code in PARTIAL_CODES:
            coverage = _worst(coverage, "partial")
    for change in action.changes:
        if change.binary or change.large or not change.content_available:
            coverage = _worst(coverage, "undecidable")
    return coverage


# ---------------------------------------------------------------------------
# line diff
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class _Run:
    tag: str
    old_start: int
    old_lines: int
    new_start: int
    new_lines: int


def _lcs_ops(a: Sequence[str], b: Sequence[str]) -> list[tuple[str, int | None, int | None]]:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if a[i] == b[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])
    ops: list[tuple[str, int | None, int | None]] = []
    i = j = 0
    while i < n and j < m:
        if a[i] == b[j]:
            ops.append(("equal", i, j))
            i += 1
            j += 1
        elif dp[i + 1][j] >= dp[i][j + 1]:
            ops.append(("delete", i, None))
            i += 1
        else:
            ops.append(("insert", None, j))
            j += 1
    while i < n:
        ops.append(("delete", i, None))
        i += 1
    while j < m:
        ops.append(("insert", None, j))
        j += 1
    return ops


def line_diff_runs(a: Sequence[str], b: Sequence[str]) -> list[_Run]:
    if not a and not b:
        return []
    if len(a) * len(b) > 4_000_000:
        return _difflib_runs(a, b)
    ops = _lcs_ops(a, b)
    runs: list[_Run] = []
    i = j = 0
    index = 0
    while index < len(ops):
        tag = ops[index][0]
        if tag == "equal":
            start_i, start_j = i, j
            while index < len(ops) and ops[index][0] == "equal":
                i += 1
                j += 1
                index += 1
            runs.append(_Run("equal", start_i + 1, i - start_i, start_j + 1, j - start_j))
            continue
        start_i, start_j = i, j
        deletes = inserts = 0
        while index < len(ops) and ops[index][0] != "equal":
            if ops[index][0] == "delete":
                deletes += 1
                i += 1
            else:
                inserts += 1
                j += 1
            index += 1
        if deletes and inserts:
            runs.append(_Run("replace", start_i + 1, deletes, start_j + 1, inserts))
        elif deletes:
            runs.append(_Run("delete", start_i + 1, deletes, 0, 0))
        else:
            runs.append(_Run("insert", 0, 0, start_j + 1, inserts))
    return runs


def _difflib_runs(a: Sequence[str], b: Sequence[str]) -> list[_Run]:
    import difflib

    matcher = difflib.SequenceMatcher(a=list(a), b=list(b), autojunk=False)
    runs: list[_Run] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            runs.append(_Run("equal", i1 + 1, i2 - i1, j1 + 1, j2 - j1))
        elif tag == "replace":
            runs.append(_Run("replace", i1 + 1, i2 - i1, j1 + 1, j2 - j1))
        elif tag == "delete":
            runs.append(_Run("delete", i1 + 1, i2 - i1, 0, 0))
        else:
            runs.append(_Run("insert", 0, 0, j1 + 1, j2 - j1))
    return runs


def _hunks_from_runs(runs: Sequence[_Run], context_lines: int) -> list[dict[str, Any]]:
    del context_lines  # context expands display only; attribution granularity is unchanged
    hunks: list[dict[str, Any]] = []
    for run in runs:
        if run.tag == "equal":
            continue
        old_start = run.old_start if run.old_lines > 0 else 0
        new_start = run.new_start if run.new_lines > 0 else 0
        hunks.append(
            {
                "old_start": old_start,
                "old_lines": run.old_lines,
                "new_start": new_start,
                "new_lines": run.new_lines,
                "header": f"@@ -{old_start},{run.old_lines} +{new_start},{run.new_lines} @@",
                "binary": False,
            }
        )
    return hunks


def _stats_from_runs(runs: Sequence[_Run]) -> dict[str, int]:
    insertions = deletions = hunks = 0
    for run in runs:
        if run.tag == "equal":
            continue
        deletions += run.old_lines
        insertions += run.new_lines
        hunks += 1
    return {"insertions": insertions, "deletions": deletions, "hunks": hunks}


# ---------------------------------------------------------------------------
# service
# ---------------------------------------------------------------------------
class TimelineService:
    """Read-only timeline over an injected store and CAS."""

    protocol = TIMELINE_PROTOCOL

    def __init__(
        self,
        *,
        store: MemoryTimelineStore | Any | None = None,
        cas: Any | None = None,
        tree: Any | None = None,
        clock: Any | None = None,
        legacy: bool = False,
    ) -> None:
        self._store = store if store is not None else MemoryTimelineStore()
        self._cas = cas
        self._tree = tree
        self._clock = clock
        self._legacy = bool(legacy or getattr(self._store, "legacy", False))

    @property
    def legacy(self) -> bool:
        return self._legacy

    @property
    def source(self) -> str:
        return "legacy" if self._legacy else "timeline"

    # ---------------------------------------------------------------- helper
    def _now(self) -> str:
        if self._clock is not None:
            try:
                value = self._clock.now_utc()
            except Exception:
                value = datetime.now(timezone.utc)
        else:
            value = datetime.now(timezone.utc)
        return value.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    def _legacy_payload(self, **fields: Any) -> dict[str, Any]:
        payload = {
            "source": "legacy",
            "coverage": "partial",
            "reason_codes": ["CUI-E-900"],
        }
        payload.update(fields)
        return payload

    def _resolve_bytes(self, oid: str | None) -> bytes:
        if oid is None:
            return b""
        if self._cas is None:
            raise CuiError("CUI-E-202", "CAS is unavailable", field="content_oid")
        key = _normalize_oid(oid)
        getter = getattr(self._cas, "get", None)
        if callable(getter):
            try:
                return bytes(getter(key))
            except CuiError as exc:
                if exc.code != "CUI-E-202":
                    raise
            resolver = getattr(self._cas, "object_for_content", None)
            if callable(resolver):
                object_oid = resolver(key)
                if object_oid:
                    try:
                        return bytes(getter(str(object_oid)))
                    except CuiError:
                        pass
        blob_getter = getattr(self._cas, "get_blob", None)
        if callable(blob_getter):
            try:
                return bytes(blob_getter(key))
            except CuiError as exc:
                if exc.code != "CUI-E-202":
                    raise
                resolver = getattr(self._cas, "object_for_content", None)
                if callable(resolver):
                    object_oid = resolver(key)
                    if object_oid:
                        return bytes(blob_getter(str(object_oid)))
                raise
        raise CuiError("CUI-E-202", "CAS miss", field="content_oid")

    def _content_ref(self, oid: str | None) -> dict[str, Any] | None:
        if oid is None:
            return None
        key = _normalize_oid(oid)
        try:
            data = self._resolve_bytes(key)
        except CuiError as exc:
            if exc.code in ("CUI-E-202", "CUI-E-203"):
                return {
                    "content_oid": key,
                    "size": 0,
                    "encoding": "unknown",
                    "available": False,
                    "chunked": False,
                }
            raise
        return {
            "content_oid": key,
            "size": len(data),
            "encoding": _encoding_of(data),
            "available": True,
            "chunked": len(data) > INLINE_CONTENT_MAX_BYTES,
        }

    def _actions(self, *, session_id: str | None = None, round_id: str | None = None) -> list[ActionRecord]:
        getter = getattr(self._store, "actions", None)
        if callable(getter):
            return list(getter(session_id=session_id, round_id=round_id))
        return []

    def _find_action(self, action_id: str) -> ActionRecord | None:
        getter = getattr(self._store, "action", None)
        return getter(str(action_id)) if callable(getter) else None

    def _find_round(self, round_id: str) -> RoundRecord | None:
        getter = getattr(self._store, "round", None)
        return getter(str(round_id)) if callable(getter) else None

    def _find_session(self, session_id: str) -> SessionRecord | None:
        getter = getattr(self._store, "session", None)
        return getter(str(session_id)) if callable(getter) else None

    # ------------------------------------------------------------- list_actions
    def list_actions(
        self,
        session_id: str,
        *,
        round_id: str | None = None,
        cursor: str | None = None,
        limit: int = 200,
    ) -> dict[str, Any]:
        if not session_id:
            raise CuiError("CUI-E-100", "session_id is required", field="session_id")
        if limit < 1 or limit > HUNK_PAGE_MAX:
            raise CuiError("CUI-E-100", "limit must be within 1..1000", field="limit")
        session = self._find_session(session_id)
        if session is None and not self._legacy:
            actions = self._actions(session_id=session_id, round_id=round_id)
            if not actions:
                raise CuiError("CUI-E-101", "session is not in scope", field="session_id")
        actions = self._actions(session_id=session_id, round_id=round_id)
        start = 0
        if cursor:
            try:
                last_seq = int(base64.urlsafe_b64decode(cursor.encode("ascii")).decode("ascii"))
            except Exception as exc:
                raise CuiError("CUI-E-100", "cursor is invalid", field="cursor") from exc
            actions = [item for item in actions if int(item.seq) > last_seq]
        page = actions[start : start + limit]
        next_cursor = None
        if len(actions) > start + limit:
            next_cursor = base64.urlsafe_b64encode(str(page[-1].seq).encode("ascii")).decode("ascii")
        coverage = _worst(*(_effective_action_coverage(item) for item in page)) if page else "complete"
        reason_codes = sorted({code for item in page for code in item.reason_codes})
        if self._legacy:
            coverage = "partial"
            reason_codes = sorted(set(reason_codes) | {"CUI-E-900"})
        return {
            "protocol": self.protocol,
            "source": self.source,
            "actions": [self._action_summary(item) for item in page],
            "next_cursor": next_cursor,
            "coverage": coverage,
            "reason_codes": reason_codes,
        }

    @staticmethod
    def _action_summary(action: ActionRecord) -> dict[str, Any]:
        return {
            "action_id": action.action_id,
            "seq": int(action.seq),
            "round_id": action.round_id,
            "started_at": action.started_at,
            "ended_at": action.ended_at,
            "actor": action.actor,
            "trigger": action.trigger,
            "tool": action.tool,
            "status": action.status,
            "coverage": _effective_action_coverage(action),
            "change_count": len(action.changes),
            "out_of_scope": action.out_of_scope,
            "reason_codes": list(action.reason_codes),
        }

    # ------------------------------------------------------------- diff_action
    def diff_action(
        self,
        action_id: str,
        *,
        path: str | None = None,
        mode: str = "text",
        context_lines: int = 3,
        cursor: str | None = None,
        limit: int = HUNK_PAGE_LIMIT,
    ) -> dict[str, Any]:
        action = self._find_action(action_id)
        if action is None:
            if self._legacy:
                return self._legacy_payload(
                    action_id=str(action_id),
                    session_id="",
                    round_id="",
                    base_root=None,
                    end_root=None,
                    files=[],
                )
            raise CuiError("CUI-E-100", "unknown action", field="action_id")
        wanted = _normalize_path(path) if path is not None else None
        changes = [item for item in action.changes if wanted is None or item.path == wanted]
        files = [
            self._file_diff(
                change,
                mode=mode,
                context_lines=context_lines,
                cursor=cursor,
                limit=limit,
            )
            for change in changes
        ]
        coverage = _effective_action_coverage(action)
        for item in files:
            coverage = _worst(coverage, item["coverage"])
        reason_codes = sorted(
            set(action.reason_codes) | {code for item in files for code in item["reason_codes"]}
        )
        if self._legacy:
            return self._legacy_payload(
                action_id=action.action_id,
                session_id=action.session_id,
                round_id=action.round_id,
                base_root=action.root_before,
                end_root=action.root_after,
                files=files,
            )
        return {
            "protocol": self.protocol,
            "source": self.source,
            "action_id": action.action_id,
            "session_id": action.session_id,
            "round_id": action.round_id,
            "base_root": action.root_before,
            "end_root": action.root_after,
            "files": files,
            "coverage": coverage,
            "reason_codes": reason_codes,
        }

    def _file_diff(
        self,
        change: FileChange,
        *,
        mode: str,
        context_lines: int,
        cursor: str | None,
        limit: int,
    ) -> dict[str, Any]:
        before = self._content_ref(change.before_oid)
        after = self._content_ref(change.after_oid)
        binary = bool(change.binary)
        if before is not None and before["encoding"] == "binary":
            binary = True
        if after is not None and after["encoding"] == "binary":
            binary = True
        size_max = max(
            (before["size"] if before else 0),
            (after["size"] if after else 0),
        )
        large = bool(change.large) or size_max > LARGE_DIFF_MAX_BYTES
        available = bool(change.content_available)
        if before is not None and not before["available"]:
            available = False
        if after is not None and not after["available"]:
            available = False

        hunks: list[dict[str, Any]] = []
        stats = {"insertions": 0, "deletions": 0, "hunks": 0}
        file_coverage: Coverage = "complete"
        reason_codes = list(change.reason_codes)
        next_cursor: str | None = None

        if binary or large or not available:
            if binary:
                reason_codes.append("CUI-E-901")
            if large:
                reason_codes.append("CUI-E-901")
            if not available:
                reason_codes.append("CUI-E-202")
            file_coverage = "undecidable"
        elif change.change_kind == "renamed" and change.before_oid == change.after_oid:
            file_coverage = "complete"
        else:
            before_bytes = self._resolve_bytes(change.before_oid) if change.before_oid else b""
            after_bytes = self._resolve_bytes(change.after_oid) if change.after_oid else b""
            before_lines = _split_lines(before_bytes) if before_bytes else []
            after_lines = _split_lines(after_bytes) if after_bytes else []
            runs = line_diff_runs(before_lines, after_lines)
            stats = _stats_from_runs(runs)
            if mode != "summary":
                all_hunks = _hunks_from_runs(runs, context_lines)
                offset = 0
                if cursor:
                    try:
                        offset = int(base64.urlsafe_b64decode(cursor.encode("ascii")).decode("ascii"))
                    except Exception as exc:
                        raise CuiError("CUI-E-100", "cursor is invalid", field="cursor") from exc
                page = all_hunks[offset : offset + max(1, min(limit, HUNK_PAGE_MAX))]
                next_cursor = None
                if len(all_hunks) > offset + len(page):
                    next_cursor = base64.urlsafe_b64encode(
                        str(offset + len(page)).encode("ascii")
                    ).decode("ascii")
                hunks = page
            else:
                next_cursor = None
        if mode == "summary":
            next_cursor = None
        return {
            "path": change.path,
            "change_kind": change.change_kind,
            "before": before,
            "after": after,
            "hunks": hunks,
            "next_cursor": next_cursor,
            "stats": stats,
            "binary": binary,
            "large": large,
            "coverage": file_coverage,
            "reason_codes": sorted(set(reason_codes)),
        }

    # -------------------------------------------------------------- diff_round
    def diff_round(
        self,
        round_id: str,
        *,
        path: str | None = None,
        mode: str = "text",
        context_lines: int = 3,
        cursor: str | None = None,
        limit: int = HUNK_PAGE_LIMIT,
    ) -> dict[str, Any]:
        round_record = self._find_round(round_id)
        if round_record is None:
            if self._legacy:
                return self._legacy_payload(
                    round_id=str(round_id),
                    session_id="",
                    base_root=None,
                    end_root=None,
                    files=[],
                )
            raise CuiError("CUI-E-100", "unknown round", field="round_id")
        actions = self._actions(round_id=round_record.round_id)
        files, coverage, reasons = self._diff_scope(
            actions,
            base_root=round_record.root_start,
            end_root=round_record.root_end,
            path=path,
            mode=mode,
            context_lines=context_lines,
            cursor=cursor,
            limit=limit,
            scope_coverage=round_record.coverage,
        )
        if self._legacy:
            return self._legacy_payload(
                round_id=round_record.round_id,
                session_id=round_record.session_id,
                base_root=round_record.root_start,
                end_root=round_record.root_end,
                files=files,
            )
        return {
            "protocol": self.protocol,
            "source": self.source,
            "round_id": round_record.round_id,
            "session_id": round_record.session_id,
            "base_root": round_record.root_start,
            "end_root": round_record.root_end,
            "files": files,
            "coverage": coverage,
            "reason_codes": reasons,
        }

    # ------------------------------------------------------------ diff_session
    def diff_session(
        self,
        session_id: str,
        *,
        base: str | Mapping[str, Any] = "start",
        path: str | None = None,
        mode: str = "text",
        context_lines: int = 3,
        cursor: str | None = None,
        limit: int = HUNK_PAGE_LIMIT,
    ) -> dict[str, Any]:
        session = self._find_session(session_id)
        if session is None:
            if self._legacy:
                return self._legacy_payload(
                    session_id=str(session_id),
                    base_root=None,
                    end_root=None,
                    files=[],
                )
            raise CuiError("CUI-E-100", "unknown session", field="session_id")
        base_root = session.root_start
        if isinstance(base, Mapping):
            raw = base.get("root")
            if raw is None:
                raise CuiError("CUI-E-100", "base.root is required", field="base")
            base_root = _normalize_oid(raw)
            roots = getattr(self._store, "roots", None)
            known = roots() if callable(roots) else set()
            if base_root not in {str(item) for item in known} and self._tree is None:
                return self._undecidable_diff(
                    session_id=session.session_id,
                    base_root=base_root,
                    end_root=session.root_end,
                    code="CUI-E-304",
                )
        actions = self._actions(session_id=session.session_id)
        files, coverage, reasons = self._diff_scope(
            actions,
            base_root=None if base == "start" else base_root,
            end_root=session.root_end,
            path=path,
            mode=mode,
            context_lines=context_lines,
            cursor=cursor,
            limit=limit,
            scope_coverage=session.coverage,
        )
        if self._legacy:
            return self._legacy_payload(
                session_id=session.session_id,
                base_root=base_root,
                end_root=session.root_end,
                files=files,
            )
        return {
            "protocol": self.protocol,
            "source": self.source,
            "session_id": session.session_id,
            "base_root": base_root,
            "end_root": session.root_end,
            "files": files,
            "coverage": coverage,
            "reason_codes": reasons,
        }

    def _undecidable_diff(
        self, *, session_id: str, base_root: str | None, end_root: str | None, code: str
    ) -> dict[str, Any]:
        return {
            "protocol": self.protocol,
            "source": self.source,
            "session_id": session_id,
            "base_root": base_root,
            "end_root": end_root,
            "files": [],
            "coverage": "undecidable",
            "reason_codes": [code],
        }

    def _diff_scope(
        self,
        actions: Sequence[ActionRecord],
        *,
        base_root: str | None,
        end_root: str | None,
        path: str | None,
        mode: str,
        context_lines: int,
        cursor: str | None,
        limit: int,
        scope_coverage: Coverage,
    ) -> tuple[list[dict[str, Any]], Coverage, list[str]]:
        wanted = _normalize_path(path) if path is not None else None
        tree_error: str | None = None
        if self._tree is not None and base_root is not None and end_root is not None:
            try:
                tree_diffs = self._tree.diff(base_root, end_root, [wanted] if wanted else None)
                changes = [self._change_from_tree_diff(item) for item in tree_diffs]
                if wanted is not None:
                    changes = [item for item in changes if item.path == wanted]
                files = [
                    self._file_diff(
                        change,
                        mode=mode,
                        context_lines=context_lines,
                        cursor=cursor,
                        limit=limit,
                    )
                    for change in changes
                ]
                coverage = _worst(scope_coverage, *(item["coverage"] for item in files)) if files else scope_coverage
                reasons = sorted({code for item in files for code in item["reason_codes"]})
                return files, coverage, reasons
            except CuiError as exc:
                if exc.code not in ("CUI-E-304", "CUI-E-202", "CUI-E-203"):
                    raise
                tree_error = exc.code
        changes = self._net_changes_from_actions(actions, wanted)
        files = [
            self._file_diff(
                change,
                mode=mode,
                context_lines=context_lines,
                cursor=cursor,
                limit=limit,
            )
            for change in changes
        ]
        coverage = scope_coverage
        for action in actions:
            coverage = _worst(coverage, _effective_action_coverage(action))
        for item in files:
            coverage = _worst(coverage, item["coverage"])
        reasons = sorted({code for item in files for code in item["reason_codes"]})
        if tree_error:
            reasons.append(tree_error)
            coverage = _worst(coverage, "partial") if actions else "undecidable"
        return files, coverage, sorted(set(reasons))

    @staticmethod
    def _change_from_tree_diff(item: Mapping[str, Any]) -> FileChange:
        before = item.get("before")
        after = item.get("after")
        before_oid = before.get("content_oid") if isinstance(before, Mapping) else None
        after_oid = after.get("content_oid") if isinstance(after, Mapping) else None
        op = str(item.get("op", "modify"))
        kind = {"add": "added", "delete": "deleted", "modify": "modified", "rename_hint": "renamed"}.get(op, "modified")
        return FileChange(
            path=_normalize_path(item.get("path")),
            change_kind=kind,
            before_oid=before_oid,
            after_oid=after_oid,
            size_before=before.get("size") if isinstance(before, Mapping) else None,
            size_after=after.get("size") if isinstance(after, Mapping) else None,
            rename_of=item.get("from") if op == "rename_hint" else None,
        )

    @staticmethod
    def _net_changes_from_actions(
        actions: Sequence[ActionRecord], wanted: str | None
    ) -> list[FileChange]:
        state: dict[str, dict[str, Any]] = {}
        for action in sorted(actions, key=lambda item: (int(item.seq), item.action_id)):
            for change in action.changes:
                if wanted is not None and change.path != wanted:
                    continue
                slot = state.setdefault(
                    change.path,
                    {
                        "first_before": change.before_oid,
                        "last_after": change.after_oid,
                        "size_before": change.size_before,
                        "size_after": change.size_after,
                        "binary": change.binary,
                        "large": change.large,
                        "content_available": change.content_available,
                        "rename_of": change.rename_of,
                        "reason_codes": set(change.reason_codes),
                        "first_kind": change.change_kind,
                    },
                )
                slot["last_after"] = change.after_oid
                slot["size_after"] = change.size_after
                slot["binary"] = slot["binary"] or change.binary
                slot["large"] = slot["large"] or change.large
                slot["content_available"] = slot["content_available"] and change.content_available
                slot["reason_codes"].update(change.reason_codes)
                if change.rename_of:
                    slot["rename_of"] = change.rename_of
        out: list[FileChange] = []
        for path, slot in sorted(state.items()):
            before = slot["first_before"]
            after = slot["last_after"]
            if before is None and after is not None:
                kind = "added"
            elif after is None:
                kind = "deleted"
            else:
                kind = "modified"
            out.append(
                FileChange(
                    path=path,
                    change_kind=kind,
                    before_oid=before,
                    after_oid=after,
                    size_before=slot["size_before"],
                    size_after=slot["size_after"],
                    binary=bool(slot["binary"]),
                    large=bool(slot["large"]),
                    rename_of=slot["rename_of"],
                    content_available=bool(slot["content_available"]),
                    reason_codes=tuple(sorted(slot["reason_codes"])),
                )
            )
        return out

    # ------------------------------------------------------------- blame_hunk
    def blame_hunk(
        self,
        path: str,
        line_start: int = 1,
        line_end: int = 0,
        *,
        range: Mapping[str, Any] | None = None,
        side: str = "new",
        session_id: str | None = None,
        round_id: str | None = None,
        action_id: str | None = None,
    ) -> dict[str, Any]:
        if range is not None:
            line_start = int(range.get("start_line", line_start))
            line_end = int(range.get("end_line", line_start))
        if line_end < line_start:
            line_end = line_start
        normalized = _normalize_path(path)
        if side not in ("new", "old"):
            raise CuiError("CUI-E-100", "side must be 'new' or 'old'", field="side")
        if line_start < 1 or line_end < line_start:
            raise CuiError("CUI-E-100", "invalid line range", field="range")
        if self._legacy:
            return self._legacy_payload(
                path=normalized,
                range={"start_line": int(line_start), "end_line": int(line_end)},
                side=side,
                hunks=[],
            )
        if action_id is not None:
            one = self._find_action(action_id)
            if one is None:
                raise CuiError("CUI-E-100", "unknown action", field="action_id")
            actions = [one]
        elif round_id is not None:
            actions = self._actions(round_id=round_id)
        elif session_id is not None:
            actions = self._actions(session_id=session_id)
        else:
            actions = self._actions()
        actions = [item for item in actions if any(change.path == normalized for change in item.changes)]
        actions = sorted(actions, key=lambda item: (int(item.seq), item.action_id))

        if any(
            _effective_action_coverage(item) != "complete"
            or item.out_of_scope != "none"
            or item.concurrent
            for item in actions
        ):
            return self._blame_undecidable(
                normalized, line_start, line_end, side, "CUI-E-901"
            )
        if any(
            change.rename_of is None and change.change_kind == "renamed"
            for item in actions
            for change in item.changes
            if change.path == normalized
        ):
            return self._blame_undecidable(
                normalized, line_start, line_end, side, "CUI-E-901"
            )
        if not actions:
            return self._blame_unique(normalized, line_start, line_end, side, None, [], [])
        try:
            return self._replay_blame(normalized, actions, line_start, line_end, side)
        except CuiError as exc:
            if exc.code in ("CUI-E-202", "CUI-E-203", "CUI-E-902"):
                return self._blame_undecidable(normalized, line_start, line_end, side, exc.code)
            raise

    def _replay_blame(
        self,
        path: str,
        actions: Sequence[ActionRecord],
        line_start: int,
        line_end: int,
        side: str,
    ) -> dict[str, Any]:
        first_change = next(change for change in actions[0].changes if change.path == path)
        prev_oid = first_change.before_oid
        prev_text = _split_lines(self._resolve_bytes(prev_oid)) if prev_oid else []
        provenance: list[list[str]] = [[] for _ in prev_text]
        base_line_of: list[int | None] = list(range(1, len(prev_text) + 1))
        removed_by_base: dict[int, str] = {}
        overflow = False
        cells = 0

        for action in actions:
            change = next(item for item in action.changes if item.path == path)
            if change.before_oid != prev_oid:
                raise CuiError("CUI-E-902", "missing action boundary for blame", field="path")
            after_text = _split_lines(self._resolve_bytes(change.after_oid)) if change.after_oid else []
            runs = line_diff_runs(prev_text, after_text)
            new_provenance: list[list[str]] = []
            new_base: list[int | None] = []
            for run in runs:
                if run.tag == "equal":
                    for offset in range(run.old_lines):
                        new_provenance.append(list(provenance[run.old_start - 1 + offset]))
                        new_base.append(base_line_of[run.old_start - 1 + offset])
                    continue
                for offset in range(run.old_lines):
                    base_line = base_line_of[run.old_start - 1 + offset]
                    if base_line is not None:
                        removed_by_base[base_line] = action.action_id
                for offset in range(run.new_lines):
                    if run.old_lines > 0 and offset < run.old_lines:
                        chain = list(provenance[run.old_start - 1 + offset])
                        base_line = base_line_of[run.old_start - 1 + offset]
                    else:
                        chain = []
                        base_line = None
                    chain.append(action.action_id)
                    if len(chain) > PROVENANCE_CHAIN_MAX:
                        overflow = True
                    cells += len(chain)
                    if cells > PROVENANCE_MAX_CELLS:
                        overflow = True
                    new_provenance.append(chain)
                    new_base.append(base_line)
            provenance = new_provenance
            base_line_of = new_base
            prev_text = after_text
            prev_oid = change.after_oid
            if overflow:
                break

        start = int(line_start)
        end = int(line_end)
        if side == "new":
            chains = provenance[start - 1 : end]
            base_lines: list[int | None] = [None] * len(chains)
        else:
            max_base = max(base_line_of, default=0) or 0
            max_base = max(max_base, max(removed_by_base, default=0))
            end = min(end, max_base)
            chains = [[removed_by_base[line]] if line in removed_by_base else [] for line in range(start, end + 1)]
            base_lines = list(range(start, end + 1))
        if overflow:
            return self._blame_undecidable(path, line_start, line_end, side, "CUI-E-901")

        seq_of = {item.action_id: int(item.seq) for item in self._actions()}
        touched = {chain_item for chain in chains for chain_item in chain}
        chain_heads = [chain[0] for chain in chains if chain]
        candidate = sorted(touched, key=lambda item: (seq_of.get(item, 0), item))
        reasons: list[str] = []
        if not touched:
            return self._blame_unique(path, line_start, end, side, None, candidate, chains)
        if len(touched) == 1:
            return self._blame_unique(path, line_start, end, side, next(iter(touched)), candidate, chains)

        counts: dict[str, int] = {
            action: sum(1 for chain in chains if action in chain) for action in touched
        }
        max_count = max(counts.values())
        winners = sorted(
            (action for action, count in counts.items() if count == max_count),
            key=lambda item: (seq_of.get(item, 0), item),
        )
        if len(winners) != 1:
            return self._blame_undecidable(path, line_start, end, side, "CUI-E-901")
        head_seqs: dict[int, list[str]] = {}
        for item in chain_heads:
            head_seqs.setdefault(seq_of.get(item, 0), []).append(item)
        min_head_seq = min(head_seqs) if head_seqs else 0
        if len(head_seqs.get(min_head_seq, [])) != 1:
            return self._blame_undecidable(path, line_start, end, side, "CUI-E-901")
        introduced_by = head_seqs[min_head_seq][0]
        tuned_by = sorted(
            (item for item in touched if item != introduced_by),
            key=lambda item: (seq_of.get(item, 0), item),
        )
        confidence = round(max_count / max(1, len(chains)), 4)
        primary = winners[0]
        line_prov = _line_provenance(chains, start, side)
        hunk = {
            "path": path,
            "side": side,
            "old_start": start if side == "old" else 0,
            "old_lines": len(chains) if side == "old" else 0,
            "new_start": start if side == "new" else 0,
            "new_lines": len(chains) if side == "new" else 0,
            "attribution": "multi",
            "introduced_by": introduced_by,
            "tuned_by": tuned_by,
            "candidate_action_ids": candidate,
            "primary_action_id": primary,
            "confidence": confidence,
            "line_provenance": line_prov,
            "provenance_chain": [list(chain) for chain in chains],
            "coverage": "complete",
            "reason_codes": reasons,
        }
        return {
            "protocol": self.protocol,
            "source": self.source,
            "path": path,
            "range": {"start_line": start, "end_line": end},
            "side": side,
            "hunks": [hunk],
            "coverage": "complete",
            "reason_codes": [],
        }

    def _blame_unique(
        self,
        path: str,
        line_start: int,
        line_end: int,
        side: str,
        action_id: str | None,
        candidate: Sequence[str],
        chains: Sequence[Sequence[str]],
    ) -> dict[str, Any]:
        line_prov = _line_provenance(chains, line_start, side)
        hunk = {
            "path": path,
            "side": side,
            "old_start": line_start if side == "old" else 0,
            "old_lines": len(chains) if side == "old" else 0,
            "new_start": line_start if side == "new" else 0,
            "new_lines": len(chains) if side == "new" else 0,
            "attribution": "unique",
            "introduced_by": action_id,
            "tuned_by": [],
            "candidate_action_ids": list(candidate),
            "primary_action_id": action_id,
            "confidence": 1.0,
            "line_provenance": line_prov,
            "provenance_chain": [list(chain) for chain in chains],
            "coverage": "complete",
            "reason_codes": [],
        }
        return {
            "protocol": self.protocol,
            "source": self.source,
            "path": path,
            "range": {"start_line": line_start, "end_line": line_end},
            "side": side,
            "hunks": [hunk],
            "coverage": "complete",
            "reason_codes": [],
        }

    def _blame_undecidable(
        self, path: str, line_start: int, line_end: int, side: str, code: str
    ) -> dict[str, Any]:
        hunk = {
            "path": path,
            "side": side,
            "old_start": line_start if side == "old" else 0,
            "old_lines": max(0, line_end - line_start + 1) if side == "old" else 0,
            "new_start": line_start if side == "new" else 0,
            "new_lines": max(0, line_end - line_start + 1) if side == "new" else 0,
            "attribution": "undecidable",
            "introduced_by": None,
            "tuned_by": [],
            "candidate_action_ids": [],
            "primary_action_id": None,
            "confidence": 0.0,
            "line_provenance": [],
            "provenance_chain": [],
            "coverage": "undecidable",
            "reason_codes": [code, "CUI-E-901"] if code != "CUI-E-901" else [code],
        }
        return {
            "protocol": self.protocol,
            "source": self.source,
            "path": path,
            "range": {"start_line": line_start, "end_line": line_end},
            "side": side,
            "hunks": [hunk],
            "coverage": "undecidable",
            "reason_codes": list(hunk["reason_codes"]),
        }

    # --------------------------------------------------------------- coverage
    def coverage(
        self,
        scope: str,
        identifier: str,
        *,
        path: str | None = None,
    ) -> dict[str, Any]:
        if scope not in ("action", "round", "session", "path"):
            raise CuiError("CUI-E-100", "invalid coverage scope", field="scope")
        if scope == "path":
            if path is not None and _normalize_path(path) != _normalize_path(identifier):
                raise CuiError("CUI-E-100", "path must equal id for path scope", field="path")
            target = _normalize_path(identifier)
            value = _worst(
                *(
                    _effective_action_coverage(item)
                    for item in self._actions()
                    if any(change.path == target for change in item.changes)
                )
            )
            path_actions = [
                item for item in self._actions() if any(change.path == target for change in item.changes)
            ]
            reasons = sorted({code for item in path_actions for code in item.reason_codes})
            missing = _missing_for_actions(path_actions)
            return {
                "protocol": self.protocol,
                "source": self.source,
                "scope": "path",
                "id": target,
                "coverage": "partial" if self._legacy else value,
                "reason_codes": ["CUI-E-900"] if self._legacy else reasons,
                "missing": ["timeline:action_level_attribution"] if self._legacy else missing,
                "checked_at": self._now(),
            }
        if scope == "action":
            action = self._find_action(identifier)
            if action is None:
                if self._legacy:
                    return self._legacy_coverage(scope, identifier)
                raise CuiError("CUI-E-100", "unknown action", field="action_id")
            value = _effective_action_coverage(action)
            reasons = list(action.reason_codes)
            missing = _missing_for_actions([action])
        elif scope == "round":
            round_record = self._find_round(identifier)
            if round_record is None:
                if self._legacy:
                    return self._legacy_coverage(scope, identifier)
                raise CuiError("CUI-E-100", "unknown round", field="round_id")
            round_actions = self._actions(round_id=identifier)
            value = _worst(
                round_record.coverage,
                *(_effective_action_coverage(item) for item in round_actions),
            )
            if round_record.open_action_ids:
                value = _worst(value, "partial")
            reasons = sorted({code for item in round_actions for code in item.reason_codes})
            missing = _missing_for_actions(round_actions)
        else:
            session = self._find_session(identifier)
            if session is None:
                if self._legacy:
                    return self._legacy_coverage(scope, identifier)
                raise CuiError("CUI-E-100", "unknown session", field="session_id")
            session_actions = self._actions(session_id=identifier)
            value = _worst(
                session.coverage,
                *(_effective_action_coverage(item) for item in session_actions),
            )
            reasons = sorted(
                set(session.reason_codes) | {code for item in session_actions for code in item.reason_codes}
            )
            missing = _missing_for_actions(session_actions)
        if self._legacy:
            return self._legacy_coverage(scope, identifier)
        return {
            "protocol": self.protocol,
            "source": self.source,
            "scope": scope,
            "id": str(identifier),
            "coverage": value,
            "reason_codes": sorted(set(reasons)),
            "missing": sorted(set(missing)),
            "checked_at": self._now(),
        }

    def _legacy_coverage(self, scope: str, identifier: str) -> dict[str, Any]:
        return {
            "protocol": self.protocol,
            "source": "legacy",
            "scope": scope,
            "id": str(identifier),
            "coverage": "partial",
            "reason_codes": ["CUI-E-900"],
            "missing": ["timeline:action_level_attribution"],
            "checked_at": self._now(),
        }

    # ----------------------------------------------------------- subtree_root
    def subtree_root(
        self,
        path_prefix: str = "",
        *,
        session_id: str | None = None,
        root: str | None = None,
    ) -> dict[str, Any]:
        if session_id is None and root is None:
            raise CuiError("CUI-E-100", "session_id or root is required", field="session_id")
        if root is not None:
            root = _normalize_oid(root)
        if session_id is not None:
            session = self._find_session(session_id)
            if session is None:
                if self._legacy:
                    return self._legacy_payload(path_prefix=path_prefix, root="", entry_count=0, truncated=False)
                raise CuiError("CUI-E-100", "unknown session", field="session_id")
            session_root = session.root_end or session.root_start
            if root is not None and session_root is not None and root != session_root:
                raise CuiError("CUI-E-100", "root and session disagree", field="root")
            root = root or session_root
            coverage = session.coverage
        else:
            coverage = "complete"
        if root is None:
            raise CuiError("CUI-E-304", "no root available", field="root")
        if self._tree is None:
            raise CuiError("CUI-E-304", "tree port is unavailable", field="tree")
        prefix = _normalize_path(path_prefix) if path_prefix else None
        try:
            entries = self._tree.entries(root, prefix)
        except CuiError as exc:
            if exc.code in ("CUI-E-304", "CUI-E-202", "CUI-E-203"):
                return {
                    "protocol": self.protocol,
                    "source": self.source,
                    "path_prefix": path_prefix,
                    "root": root,
                    "coverage": "undecidable",
                    "entry_count": 0,
                    "truncated": False,
                    "reason_codes": [exc.code],
                }
            raise
        count = len(entries)
        truncated = count >= SUBTREE_ENTRY_LIMIT
        digest = hashlib.sha256(
            json.dumps(
                {str(key): value for key, value in sorted(entries.items())},
                sort_keys=True,
                separators=(",", ":"),
                ensure_ascii=False,
                default=str,
            ).encode("utf-8")
        ).hexdigest()
        return {
            "protocol": self.protocol,
            "source": self.source,
            "path_prefix": path_prefix,
            "root": digest,
            "coverage": "partial" if self._legacy else coverage,
            "entry_count": count,
            "truncated": truncated,
        }

    # ------------------------------------------------------- action_before_after
    def action_before_after(
        self, action_id: str, *, path: str | None = None
    ) -> dict[str, Any]:
        action = self._find_action(action_id)
        if action is None:
            raise CuiError("CUI-E-100", "unknown action", field="action_id")
        wanted = _normalize_path(path) if path is not None else None
        changes = [item for item in action.changes if wanted is None or item.path == wanted]
        before = [self._file_content_ref(item, before=True) for item in changes]
        after = [self._file_content_ref(item, before=False) for item in changes]
        coverage = _effective_action_coverage(action)
        return {
            "protocol": self.protocol,
            "source": self.source,
            "action_id": action.action_id,
            "session_id": action.session_id,
            "round_id": action.round_id,
            "before": before,
            "after": after,
            "coverage": "partial" if self._legacy else coverage,
            "reason_codes": ["CUI-E-900"] if self._legacy else list(action.reason_codes),
        }

    @staticmethod
    def _file_content_ref(change: FileChange, *, before: bool) -> dict[str, Any]:
        oid = change.before_oid if before else change.after_oid
        size = change.size_before if before else change.size_after
        return {
            "path": change.path,
            "change_kind": change.change_kind,
            "before_oid": change.before_oid,
            "after_oid": change.after_oid,
            "size_before": change.size_before,
            "size_after": change.size_after,
            "binary": change.binary,
            "large": change.large,
            "content_available": change.content_available and (oid is not None or size is None),
        }

    # -------------------------------------------------------------- get_content
    def get_content(
        self,
        content_oid: str,
        *,
        offset: int = 0,
        length: int = CAS_CHUNK_BYTES,
    ) -> dict[str, Any]:
        key = _normalize_oid(content_oid)
        if offset < 0:
            raise CuiError("CUI-E-100", "offset must be >= 0", field="offset")
        if length < 1 or length > CAS_CHUNK_MAX:
            raise CuiError("CUI-E-100", "length must be within 1..1048576", field="length")
        data = self._resolve_bytes(key)
        total = len(data)
        start = min(offset, total)
        end = min(total, start + length)
        chunk = data[start:end]
        verified = hashlib.sha256(data).hexdigest() == key
        if not verified:
            raise CuiError("CUI-E-203", "content hash mismatch", field="content_oid")
        return {
            "protocol": self.protocol,
            "content_oid": key,
            "offset": start,
            "length": len(chunk),
            "total": total,
            "encoding": _encoding_of(data),
            "data_b64": base64.b64encode(chunk).decode("ascii"),
            "eof": end >= total,
            "hash_verified": True,
        }


def _line_provenance(
    chains: Sequence[Sequence[str]], start_line: int, side: str
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    current: str | None = None
    run_start = start_line
    for index, chain in enumerate(chains):
        latest = chain[-1] if chain else None
        line_no = start_line + index
        if latest != current:
            if index > 0:
                out.append(
                    {"start": run_start, "end": line_no - 1, "action_id": current}
                )
            current = latest
            run_start = line_no
    if chains:
        out.append({"start": run_start, "end": start_line + len(chains) - 1, "action_id": current})
    del side
    return out


# ---------------------------------------------------------------------------
# legacy matrix (13 §8.2)
# ---------------------------------------------------------------------------
def resolve_source(
    *,
    timeline_capable: bool,
    timeline_coverage: Coverage | None = None,
    content_available: bool = True,
    legacy_capable: bool = False,
    explicit_legacy: bool = False,
    zero_actions: bool = False,
) -> dict[str, Any]:
    """Return the deterministic source decision for the 12-row fallback matrix."""

    coverage: Coverage = _coerce_coverage(timeline_coverage) if timeline_coverage else "undecidable"
    if explicit_legacy and legacy_capable:
        return {"source": "legacy", "coverage": "partial", "auto": False, "reason": "explicit_legacy"}
    if not timeline_capable:
        if legacy_capable:
            return {"source": "legacy", "coverage": "partial", "auto": True, "reason": "timeline_unavailable"}
        return {"source": "none", "coverage": "undecidable", "auto": True, "reason": "no_source"}
    if zero_actions and content_available:
        return {"source": "timeline", "coverage": "complete", "auto": True, "reason": "empty_session"}
    if coverage == "complete" and content_available:
        return {"source": "timeline", "coverage": "complete", "auto": True, "reason": "timeline_complete"}
    if coverage == "partial" and content_available:
        return {"source": "timeline", "coverage": "partial", "auto": True, "reason": "timeline_partial"}
    if coverage == "undecidable":
        return {"source": "timeline", "coverage": "undecidable", "auto": True, "reason": "timeline_undecidable"}
    return {
        "source": "timeline",
        "coverage": "undecidable",
        "auto": True,
        "reason": "content_unavailable",
    }


def create_timeline(
    *,
    store: MemoryTimelineStore | Any | None = None,
    cas: Any | None = None,
    tree: Any | None = None,
    clock: Any | None = None,
    legacy: bool = False,
) -> TimelineService:
    return TimelineService(store=store, cas=cas, tree=tree, clock=clock, legacy=legacy)


__all__ = [
    "ActionRecord",
    "CAS_CHUNK_BYTES",
    "CAS_CHUNK_MAX",
    "DIFF_ALGO_VERSION",
    "FileChange",
    "INLINE_CONTENT_MAX_BYTES",
    "LARGE_DIFF_MAX_BYTES",
    "LARGE_FILE_THRESHOLD",
    "MemoryTimelineStore",
    "PROVENANCE_CHAIN_MAX",
    "RoundRecord",
    "SessionRecord",
    "TIMELINE_PROTOCOL",
    "TimelineService",
    "create_timeline",
    "line_diff_runs",
    "resolve_source",
]
