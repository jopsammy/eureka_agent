"""Workspace runtime for ``cui.core/1.0.0``.

One runtime per workspace.  Host-specific behaviour (event source, path scope,
five timepoints, settings page, governance) is injected through the 13 ports;
core only implements the shared state machine, journal/checkpoint/rollback
semantics and coverage watermarks.
"""

from __future__ import annotations

import hashlib
import math
import os
import re
import threading
import time
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Iterator, Mapping, Sequence

from ..constants import CORE_VERSION, SIGNALS_VERSION
from ..errors import CuiError
from ..ports import (
    CasPort,
    ClockPort,
    CompressionPort,
    DiffPort,
    EventSourcePort,
    FsPort,
    GovernancePort,
    HashPort,
    HostPort,
    SettingsPort,
    StoragePort,
    TelemetryPort,
    TreePort,
)
from ..types import Capability, CheckpointRef, HostEvent
from .checkpoint import CheckpointPublisher
from .coverage import WatermarkState, classify_coverage
from .freshness import FreshnessTracker
from .journal import (
    DEFAULT_MAX_FRAME_BYTES,
    Journal,
    canonical_json,
    sha256_hex,
)
from .policy import validate_theta
from .residue import Residual, ResidualLedger
from .retention import RetentionPolicy, RetentionScheduler
from .rollback import RollbackExecutor, check_capability, normalize_hash
from .sharding import (
    MANIFEST_NAME,
    MANIFEST_PREV_NAME,
    ShardReader,
    ShardedBaseline,
)

DEFAULT_G8_FAIL_THRESHOLD = 3
g8_fail_threshold = DEFAULT_G8_FAIL_THRESHOLD
DEFAULT_CAPABILITY_TTL_MS = 30_000

# WP-02 durable reverse segmentation (GROUP_CONTRACT §3.1/§3.3).  Core reads the
# environment directly; it must never import an adapter.
DURABLE_MODE_DEFAULT = "durable"
DURABLE_SEGMENT_BYTES_DEFAULT = 262_144
DURABLE_SEGMENT_BYTES_MIN = 4_096
DURABLE_SEGMENT_BYTES_MAX = DEFAULT_MAX_FRAME_BYTES  # exclusive upper bound
_SEGMENT_PAYLOAD_OVERHEAD = 512  # wrapper keys + digest reserve inside one frame
_SEGMENT_RECORDS_RESERVE = 256  # digest field + JSON wrapper within a segment
_MANIFEST_PATHS_MAX = 256  # capped manifest ``paths`` list (GROUP_CONTRACT §3.3)


def durable_mode() -> str:
    """``CUI_DURABLE_MODE`` -> ``durable`` | ``legacy`` (invalid -> durable)."""

    raw = str(os.environ.get("CUI_DURABLE_MODE", DURABLE_MODE_DEFAULT) or "").strip().lower()
    return "legacy" if raw == "legacy" else "durable"


def durable_segment_bytes() -> int:
    """``CUI_DURABLE_SEGMENT_BYTES`` clamped to ``[4096, 1MB)``."""

    raw = os.environ.get("CUI_DURABLE_SEGMENT_BYTES")
    try:
        value = int(raw) if raw not in (None, "") else DURABLE_SEGMENT_BYTES_DEFAULT
    except (TypeError, ValueError):
        value = DURABLE_SEGMENT_BYTES_DEFAULT
    if value < DURABLE_SEGMENT_BYTES_MIN:
        value = DURABLE_SEGMENT_BYTES_MIN
    if value >= DURABLE_SEGMENT_BYTES_MAX:
        value = DURABLE_SEGMENT_BYTES_MAX - 1
    return value


def _now_epoch(clock: ClockPort) -> float:
    return float(clock.now_utc().timestamp())


_FS_RETIRED_TRUTHY = frozenset({"1", "true", "on", "yes", "retired"})


def fs_backend_retired() -> bool:
    """``CUI_FS_RETIRED`` env gate (core reads env directly; no adapter import)."""

    raw = os.environ.get("CUI_FS_RETIRED")
    if raw is None:
        return False
    return str(raw).strip().lower() in _FS_RETIRED_TRUTHY


def _op_payload_safe(value: Any) -> Any:
    """Op frames must be canonical-JSON safe (floats are forbidden)."""

    if isinstance(value, float):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _op_payload_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_op_payload_safe(item) for item in value]
    return value


def _coerce_event(event: HostEvent | Mapping[str, Any]) -> HostEvent:
    if isinstance(event, HostEvent):
        return event
    if isinstance(event, Mapping):
        fields = HostEvent.__dataclass_fields__
        payload = {key: value for key, value in event.items() if key in fields}
        try:
            return HostEvent(**payload)
        except TypeError as exc:
            raise CuiError("CUI-E-100", f"invalid HostEvent: {exc}", field="event") from exc
    raise CuiError("CUI-E-100", "event must be HostEvent or a mapping", field="event")


def _event_path(event: HostEvent) -> str | None:
    value = event.payload.get("path") if isinstance(event.payload, Mapping) else None
    if value is None:
        return None
    path = str(value).replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return path or None


# ---------------------------------------------------------- C-AD-14 reconcile
def _cancel_requested(cancel: Any) -> bool:
    """Cancel token: ``None`` / callable / ``threading.Event`` (``is_set``)."""

    if cancel is None:
        return False
    is_set = getattr(cancel, "is_set", None)
    if callable(is_set):
        try:
            return bool(is_set())
        except Exception:
            return False
    if callable(cancel):
        try:
            return bool(cancel())
        except Exception:
            return False
    return False


def _json_safe(value: Any) -> Any:
    """Make event payloads journal-safe without losing size/digest evidence."""

    if value is None or isinstance(value, (str, int, bool)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        return {
            "$bytes_sha256": hashlib.sha256(raw).hexdigest(),
            "$bytes_len": len(raw),
        }
    if isinstance(value, Mapping):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_json_safe(item) for item in value]
    return str(value)


def _idempotency_key(event: HostEvent) -> str:
    if event.idempotency_key:
        return str(event.idempotency_key)
    sid = event.session_id or "-"
    aid = event.action_id or "-"
    payload = event.payload or {}
    kind = str(event.event_type or "")
    if kind in ("action.started", "intent"):
        return f"intent:{sid}:{aid}:{payload.get('input_digest')}"
    if kind in ("action.settled", "settle"):
        return f"settle:{sid}:{aid}"
    marker = payload.get("hash") if payload.get("hash") is not None else payload.get("size")
    op = payload.get("op", "")
    path = payload.get("path", "")
    ts = event.ts or ""
    floor = ts
    try:
        floor = str(int(float(ts) / 1000.0))
    except (TypeError, ValueError):
        floor = str(ts)
    return f"obs:{event.source}:{path}:{op}:{marker}:{floor}"


def _cas_oid(stored: Any) -> str | None:
    if stored is None:
        return None
    value = getattr(stored, "oid", None)
    if value:
        return str(value)
    if isinstance(stored, Mapping):
        for key in ("oid", "content_oid", "root_oid"):
            if stored.get(key):
                return str(stored[key])
    for attr in ("oid", "content_oid", "root_oid"):
        value = getattr(stored, attr, None)
        if value:
            return str(value)
    return None


def _entry_hash(entry: Any) -> str | None:
    if entry is None:
        return None
    if isinstance(entry, str):
        return entry
    if isinstance(entry, Mapping):
        for key in ("content_oid", "sha256", "hash", "oid"):
            value = entry.get(key)
            if value:
                return str(value)
    for attr in ("content_oid", "sha256", "hash", "oid"):
        value = getattr(entry, attr, None)
        if value:
            return str(value)
    return None


_SHARD_ANCHOR_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/-]*$")


def _entry_field(entry: Any, name: str) -> Any:
    if entry is None:
        return None
    if isinstance(entry, Mapping):
        return entry.get(name)
    return getattr(entry, name, None)


def _stat_hash(fs: FsPort | None, path: str) -> str | None:
    if fs is None:
        return None
    stat = fs.stat(path)
    if stat is None:
        return None
    if isinstance(stat, str):
        return stat
    if isinstance(stat, Mapping):
        if stat.get("exists") is False:
            return None
        for key in ("content_oid", "sha256", "hash", "md5"):
            value = stat.get(key)
            if value:
                if key in ("sha256", "hash") and isinstance(value, str) and len(value) == 64:
                    return "sha256:" + value
                return str(value)
    return None


@dataclass(frozen=True)
class RuntimeStatus:
    state: str
    last_seq: int
    last_root: str | None
    q_event: int
    q_write: int
    q_effect: int
    last_coverage: str | None
    revert_enabled: bool
    reasons: tuple[str, ...]

    def to_dict(self) -> dict[str, Any]:
        return {
            "state": self.state,
            "last_seq": self.last_seq,
            "last_root": self.last_root,
            "q_event": self.q_event,
            "q_write": self.q_write,
            "q_effect": self.q_effect,
            "last_coverage": self.last_coverage,
            "revert_enabled": self.revert_enabled,
            "reasons": list(self.reasons),
        }


class WorkspaceRuntime:
    """Shared runtime state machine over injected ports."""

    def __init__(
        self,
        *,
        tree: TreePort,
        cas: CasPort,
        storage: StoragePort,
        clock: ClockPort,
        host: HostPort,
        settings: SettingsPort | None = None,
        governance: GovernancePort | None = None,
        telemetry: TelemetryPort | None = None,
        fs: FsPort | None = None,
        event_source: EventSourcePort | None = None,
        hash_port: HashPort | None = None,
        compression: CompressionPort | None = None,
        diff: DiffPort | None = None,
        retention_policy: RetentionPolicy | None = None,
        g8_fail_threshold: int = DEFAULT_G8_FAIL_THRESHOLD,
        protected_prefixes: Sequence[str] | None = None,
        lock: Any | None = None,
        read_only: bool = False,
    ) -> None:
        self._tree = tree
        self._cas = cas
        self._storage = storage
        self._clock = clock
        self._host = host
        self._settings = settings
        self._governance = governance
        self._telemetry = telemetry
        self._fs = fs
        self._event_source = event_source
        self._hash_port = hash_port
        self._compression = compression
        self._diff = diff

        self._journal = Journal(storage)
        self._publisher = CheckpointPublisher(
            tree=tree,
            cas=cas,
            storage=storage,
            clock=clock,
            hash_port=hash_port,
            journal=self._journal,
        )
        self._rollback = RollbackExecutor(
            fs=fs,
            cas=cas,
            clock=clock,
            journal=self._journal,
            telemetry=telemetry,
            governance=governance,
            protected_prefixes=protected_prefixes,
        )
        self._residue = ResidualLedger(self._journal)
        self._retention = RetentionScheduler(
            retention_policy or RetentionPolicy(), clock=clock
        )

        self._g8_fail_threshold = max(1, int(g8_fail_threshold))
        self._state = "init"
        self._reasons: list[str] = []
        self._health_failures = 0
        self._health_successes = 0
        self._journal_opened = False
        self._source_connected = event_source is None
        self._source: Any | None = None
        self._wm = WatermarkState()
        # f37 WP-05: explicit change-source freshness (four-value state machine).
        # Kept out of the persistence/tree/checkpoint paths; ``ingest`` only
        # observes events and ``attach``/``close`` seed the source state.
        self._freshness = FreshnessTracker()
        # f37 B-HOM-01: optional closure policy hook.  The host layer installs a
        # callable here; core only asks it "may this closure proceed?" and never
        # embeds host-specific state.  ``checkpoint`` consults it before
        # ``_require_ready`` so a refused closure is explicit, not silent.
        self._closure_policy: Any = None
        self._dirty: set[str] = set()
        self._dirty_payloads: dict[str, dict[str, Any]] = {}
        self._reverse_deltas: dict[str, dict[str, Any]] = {}
        # G1 / P0-5: reverse deltas are per checkpoint, not just "latest".
        self._reverse_by_checkpoint: dict[tuple[str, int], dict[str, dict[str, Any]]] = {}
        # WP-02: issues seen while rebuilding reverse deltas from storage
        # (corrupt/missing segments).  Non-fatal for the checkpoint; surfaced
        # for forensics instead of silently assembling a partial mapping.
        self._reverse_recovery_issues: list[str] = []
        self._recovery_in_progress = False
        self._recovery_op_id: str | None = None
        self._last_session_id: str | None = None
        self._capabilities: dict[str, Capability] = {}
        self._used_capabilities: set[str] = set()
        self._cap_seq = 0

        # Single-writer discipline: one runtime instance holds the worktree
        # lease; all writer methods serialize on ``_write_mutex`` even inside a
        # single process.  ``write_session`` also records ``op.started`` /
        # ``op.finished`` journal frames so a crash leaves recoverable state.
        self._lock = lock
        self._read_only = bool(read_only)
        self._write_mutex = threading.RLock()
        self._op_depth = 0
        self._current_op: dict[str, Any] | None = None
        self._cancel_requests: set[str] = set()
        self._abandoned_ops: list[dict[str, Any]] = []
        self._recovered_op_ids: set[str] = set()

        # f37 WP-06 production wiring: lazily created sharded cold-start
        # baseline + reader.  Never built from ``attach`` (avoids extra load on
        # the normal f38 path); the first reader call starts it.
        self._sharding: ShardedBaseline | None = None
        self._sharding_reader: ShardReader | None = None
        self._sharding_lock = threading.RLock()
        self._sharding_rows_count = 0

    # ------------------------------------------------------------- lifecycle
    @property
    def state(self) -> str:
        return self._state

    @property
    def journal(self) -> Journal:
        return self._journal

    @property
    def publisher(self) -> CheckpointPublisher:
        return self._publisher

    @property
    def watermarks(self) -> WatermarkState:
        return self._wm

    @property
    def freshness(self) -> FreshnessTracker:
        """The workspace change-source freshness tracker (four-value state)."""
        return self._freshness

    def freshness_signal(self, kind: str, payload: Any = None) -> str:
        """Single external entry for change-source freshness signals.

        ``kind`` is one of ``overflow / reconcile / stop / rebaseline /
        source / shards`` (``close`` also accepted).  See
        :class:`cui.core.freshness.FreshnessTracker` for payload shapes.
        """

        return self._freshness.signal(kind, payload)

    # ------------------------------------------------------ closure gate
    def set_closure_policy(self, policy) -> None:
        """Register (or clear) the host-supplied closure policy hook.

        ``policy`` is a zero-argument callable returning a decision mapping with
        ``allowed`` / ``state`` / ``reason`` / ``closure_relevant`` (extra keys
        are passed through unchanged).  Passing ``None`` (or a non-callable)
        clears it, so closures are unrestricted.
        """

        self._closure_policy = policy if callable(policy) else None

    def closure_gate(self) -> dict[str, Any]:
        """Closure preflight gate consulted by :meth:`checkpoint` (B-HOM-01).

        Core stays host-agnostic: with no policy installed the closure is
        unrestricted; otherwise the host policy is asked and its decision is
        normalized and returned.  A policy that raises, returns a non-mapping,
        or omits a required key is fail-closed.  The gate only reads; it never
        mutates pending state and writes nothing to ``.anchors``.
        """

        policy = self._closure_policy
        if policy is None:
            return {
                "allowed": True,
                "state": "ALLOWED",
                "reason": "no_policy",
                "closure_relevant": False,
            }
        try:
            decision = policy()
        except Exception:
            return {
                "allowed": False,
                "state": "REJECTED",
                "reason": "policy_unavailable",
                "closure_relevant": True,
            }
        if not isinstance(decision, Mapping):
            return {
                "allowed": False,
                "state": "REJECTED",
                "reason": "policy_invalid",
                "closure_relevant": True,
            }
        gate = dict(decision)
        required = ("allowed", "state", "reason", "closure_relevant")
        if any(key not in gate for key in required):
            return {
                "allowed": False,
                "state": "REJECTED",
                "reason": "policy_invalid",
                "closure_relevant": True,
            }
        gate["allowed"] = bool(gate["allowed"])
        gate["closure_relevant"] = bool(gate["closure_relevant"])
        return gate

    # ------------------------------------------------------- single writer
    @property
    def read_only(self) -> bool:
        return self._read_only

    @property
    def write_locked(self) -> bool:
        """True when this runtime cannot write (later joiner / lost lease)."""

        if self._read_only:
            return True
        if self._lock is not None and not bool(getattr(self._lock, "held", True)):
            return True
        return False

    @property
    def current_op(self) -> dict[str, Any] | None:
        return dict(self._current_op) if self._current_op is not None else None

    @property
    def abandoned_ops(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._abandoned_ops]

    def lock_status(self) -> dict[str, Any]:
        status = (
            self._lock.status()
            if self._lock is not None and hasattr(self._lock, "status")
            else {"held": None, "path": None}
        )
        status.update(
            {
                "read_only": self._read_only,
                "write_locked": self.write_locked,
                "current_op": self.current_op,
                "abandoned_ops": [dict(item) for item in self._abandoned_ops],
            }
        )
        return status

    def _owner(self) -> dict[str, Any]:
        return {
            "pid": getattr(self._lock, "pid", None),
            "instance_id": getattr(self._lock, "instance_id", None),
        }

    def _append_op(self, kind: str, payload: Mapping[str, Any]) -> None:
        record = {
            "v": CORE_VERSION,
            "kind": kind,
            "ts": self._clock.now_utc().isoformat(),
            "session_id": self._last_session_id,
            "root": (
                self._publisher.root_ref.root_hash
                if self._publisher.root_ref is not None
                else None
            ),
            "seq": self._publisher.seq,
            "paths": [],
            "payload": _op_payload_safe(dict(payload)),
            "idempotency_key": f"{kind}:{payload.get('op_id')}",
        }
        try:
            self._journal.append(record, sync=True)
        except CuiError:
            raise
        except Exception:
            return

    def _finish_op(
        self, op: Mapping[str, Any], status: str, error: str | None = None
    ) -> None:
        payload = dict(op)
        payload["status"] = status
        payload["finished_at"] = self._clock.now_utc().isoformat()
        if error:
            payload["error"] = str(error)[:500]
        try:
            self._append_op("op.finished", payload)
        except Exception:
            pass

    @contextmanager
    def write_session(self, kind: str, *, owner: Mapping[str, Any] | None = None):
        """Serialize one writer operation and journal its start/finish.

        Nested calls share the outermost operation (so F38 helpers can be
        composed without emitting duplicate frames).  The worktree lease is
        renewed at each outermost start; crash recovery reads the frames.
        """

        self._require_writable(kind)
        with self._write_mutex:
            if self._op_depth > 0:
                self._op_depth += 1
                try:
                    yield dict(self._current_op or {})
                finally:
                    self._op_depth -= 1
                return
            op_id = f"{kind}-{uuid.uuid4().hex[:16]}"
            info = {
                "op_id": op_id,
                "kind": kind,
                "owner": dict(owner or self._owner()),
                "started_at": self._clock.now_utc().isoformat(),
                "lease": self._lease_snapshot(),
            }
            self._op_depth = 1
            self._current_op = info
            try:
                self._renew_lease()
                self._append_op("op.started", info)
                if self._lock is not None and hasattr(self._lock, "set_op"):
                    try:
                        self._lock.set_op(info)
                    except Exception:
                        pass
                try:
                    yield dict(info)
                except BaseException as exc:
                    self._finish_op(info, "error", str(exc))
                    raise
                else:
                    self._finish_op(info, "ok")
            finally:
                self._op_depth = 0
                self._current_op = None
                if self._lock is not None and hasattr(self._lock, "clear_op"):
                    try:
                        self._lock.clear_op()
                    except Exception:
                        pass

    def _lease_snapshot(self) -> dict[str, Any] | None:
        if self._lock is None:
            return None
        return {
            "instance_id": getattr(self._lock, "instance_id", None),
            "expires_at": getattr(self._lock, "lease_expires_at", None),
        }

    def _renew_lease(self) -> None:
        renew = getattr(self._lock, "renew", None) if self._lock is not None else None
        if callable(renew):
            try:
                renew()
            except Exception:
                return

    def _recover_ops(self) -> None:
        """Replay op frames: started-without-finished = abandoned on crash."""

        started: dict[str, dict[str, Any]] = {}
        finished: set[str] = set()
        for record in self._journal.records:
            kind = str(record.get("kind") or "")
            payload = record.get("payload")
            if not isinstance(payload, Mapping):
                continue
            op_id = str(payload.get("op_id") or "")
            if not op_id:
                continue
            if kind == "op.started":
                started[op_id] = dict(payload)
            elif kind in ("op.finished", "op.recovered"):
                finished.add(op_id)
        self._abandoned_ops = [
            dict(started[op_id])
            for op_id in sorted(started)
            if op_id not in finished and op_id not in self._recovered_op_ids
        ]
        if not self._abandoned_ops or self._read_only:
            return
        for op in self._abandoned_ops:
            op_id = str(op.get("op_id") or "")
            recovered = dict(op)
            recovered["status"] = "abandoned"
            recovered["recovered_at"] = self._clock.now_utc().isoformat()
            try:
                self._append_op("op.recovered", recovered)
            except Exception:
                continue
            self._recovered_op_ids.add(op_id)

    # --------------------------------------------------- cancel / preempt
    def _preempt_target(self) -> str | None:
        if self._recovery_op_id:
            return self._recovery_op_id
        if self._lock is not None and hasattr(self._lock, "op_info"):
            op = self._lock.op_info() or {}
            if str(op.get("kind") or "") == "recovery":
                return str(op.get("op_id") or "") or None
        return None

    def request_cancel(self, op_id: str | None = None, *, reason: str = "preempted") -> str:
        target = op_id or self._preempt_target() or "*"
        self._cancel_requests.add(target)
        writer = getattr(self._lock, "write_preempt", None)
        if callable(writer):
            try:
                writer(
                    {
                        "op_id": target,
                        "reason": reason,
                        "requested_at": self._clock.now_utc().isoformat(),
                        "requested_by": self._owner(),
                    }
                )
            except Exception:
                pass
        return target

    def clear_cancel(self, op_id: str | None = None) -> None:
        if op_id is None:
            self._cancel_requests.clear()
        else:
            self._cancel_requests.discard(op_id)
        clearer = getattr(self._lock, "clear_preempt", None)
        if callable(clearer):
            try:
                clearer()
            except Exception:
                pass

    def cancel_requested(self, op_id: str | None = None) -> bool:
        target = op_id or (
            str(self._current_op.get("op_id")) if self._current_op else None
        )
        if "*" in self._cancel_requests:
            return True
        if target is not None and target in self._cancel_requests:
            return True
        reader = getattr(self._lock, "read_preempt", None)
        if callable(reader):
            try:
                payload = reader()
            except Exception:
                payload = None
            # DR-F1: an absent ``preempt.json`` is "no cancellation request",
            # not a wildcard cancel.  Only an actually written request may
            # match ``*`` / an empty op id.
            if payload is not None:
                requested = str(payload.get("op_id") or "")
                if requested in ("*", "") or (
                    target is not None and requested == target
                ):
                    return True
        return False

    def request_preempt(self, timeout_ms: int = 5000) -> bool:
        """Request the in-flight recovery to stop at its next safe point.

        Returns ``True`` once recovery is no longer in progress.  A bounded
        wait prevents an unbounded block; timeout is fail-closed (the caller
        returns ``BlockedOutcome`` and does not write).
        """

        if not self.recovery_in_progress:
            return True
        target = self._preempt_target()
        if target is None:
            # A flag without an in-flight recovery op is already at a safe
            # point (e.g. crash-left state), but a recovery thread may be
            # between ``begin_recovery`` and its first safe point.  Leave a
            # wildcard fence so that start-up aborts before any side effect.
            self.request_cancel("*", reason="preempted_by_undo")
            self._recovery_in_progress = False
            self._recovery_op_id = None
            return True
        self.request_cancel(target, reason="preempted_by_undo")
        deadline = time.monotonic() + max(0, int(timeout_ms)) / 1000.0
        while self.recovery_in_progress and time.monotonic() < deadline:
            time.sleep(0.02)
        if self.recovery_in_progress:
            return False
        try:
            self.clear_cancel(target)
        except Exception:
            pass
        return True

    def attach(self) -> dict[str, Any]:
        if self._state in ("stopped", "draining"):
            raise CuiError("CUI-E-506", "runtime is stopping/stopped", field="state")
        self._state = "attaching"
        try:
            self._journal.open()
            self._journal_opened = True
        except CuiError:
            self._degrade("journal_open_failed")
            raise

        # URSL lock: crash-left ``op.started`` without ``op.finished`` is
        # recovered from the journal, never from an in-memory boolean.
        self._recover_ops()

        # URSL G1/G8: rebuild the persisted reverse deltas and residue ledger
        # so a fresh process can undo the last checkpoint without in-memory
        # state.  Journal replay is the single source of truth.
        self._recover_reverse_deltas()
        self._residue = ResidualLedger(self._journal)
        self._residue.replay(self._journal.records)

        if self._event_source is not None:
            try:
                self._source = self._event_source.open(after=None)
                self._source_connected = True
            except CuiError as exc:
                self._source_connected = False
                self._degrade(f"source_unavailable:{exc.code}")

        # f37 WP-05: infer source_kind / armed / persistent from the adapter
        # status and seed the freshness tracker.  A failed open is unarmed.
        source_status: dict[str, Any] | None = None
        if self._event_source is not None:
            try:
                raw_status = self._event_source.status()
            except Exception:
                raw_status = None
            if isinstance(raw_status, Mapping):
                source_status = dict(raw_status)
            elif raw_status is not None:
                source_status = {"source": str(raw_status)}
            else:
                source_status = {}
            if not self._source_connected:
                source_status["armed"] = False
        self._freshness.on_attach(source_status)

        if self._health_gates_ok():
            self._state = "ready"
        else:
            self._degrade(str(getattr(self, "_root_pointer_stale", None) or "attach_gates_failed"))
        return self.status()

    def recover(self) -> dict[str, Any]:
        if self._state == "stopped":
            raise CuiError("CUI-E-506", "stopped runtime cannot recover to ready", field="state")
        if self._state == "degraded":
            self._state = "attaching"
            self._state = "ready" if self._health_gates_ok() else "degraded"
        return self.status()

    def close(self) -> None:
        if self._state == "stopped":
            return
        self._state = "draining"
        try:
            self._journal.fsync()
        except CuiError:
            pass
        close_source = getattr(self._source, "close", None)
        if callable(close_source):
            try:
                close_source()
            except Exception:
                pass
        try:
            self._storage.fsync_journal()
        except Exception:
            pass
        close_storage = getattr(self._storage, "close", None)
        if callable(close_storage):
            try:
                close_storage()
            except Exception:
                pass
        release = getattr(self._lock, "release", None) if self._lock is not None else None
        if callable(release):
            try:
                release()
            except Exception:
                pass
        # f37 WP-05: shutdown drops the source; freshness is UNKNOWN / unarmed.
        try:
            self._freshness.on_close()
        except Exception:
            pass
        self._close_sharding()
        self._state = "stopped"

    # ----------------------------------------------------------------- health
    def _health_gates_ok(self) -> bool:
        if not self._journal_opened:
            return False
        # PRE-F1/G-2: ``_root_pointer_stale`` marks an unresolved checkpoint
        # identity (e.g. registry+journal both lost while ROOT survives).  An
        # older-generation ROOT.prev fallback stays ready by design and is
        # surfaced separately as ``_root_pointer_rollback`` in ``status()``.
        if getattr(self, "_root_pointer_stale", None):
            return False
        recovery_code = self._journal.recovery.code
        if recovery_code in ("CUI-E-300", "CUI-E-301", "CUI-E-302", "CUI-E-303"):
            return False
        try:
            raw_root = self._storage.read_root()
        except Exception:
            return False
        if raw_root is not None and len(raw_root) != 32:
            return False
        if self._event_source is not None and not self._source_connected:
            return False
        try:
            workspace = self._host.workspace_id()
        except Exception:
            return False
        return bool(workspace)

    def report_health(self, ok: bool, reason: str = "health") -> dict[str, Any]:
        if self._state in ("stopped", "draining"):
            return self.healthz()
        if ok:
            self._health_failures = 0
            self._health_successes += 1
            if self._state == "degraded" and self._health_successes >= self._g8_fail_threshold:
                self._state = "attaching"
                self._state = "ready" if self._health_gates_ok() else "degraded"
                if self._state == "ready":
                    self._reasons.append("health_recovered")
        else:
            self._health_successes = 0
            self._health_failures += 1
            if (
                self._health_failures >= self._g8_fail_threshold
                and self._state != "degraded"
            ):
                self._degrade(reason)
        return self._health_view()

    def healthz(self) -> dict[str, Any]:
        if self._state not in ("stopped", "draining"):
            self.report_health(self._health_gates_ok(), "health")
        return self._health_view()

    def _health_view(self) -> dict[str, Any]:
        root = self._publisher.root_ref
        return {
            "state": self._state,
            "last_seq": self._publisher.seq,
            "last_root": root.root_hash if root is not None else None,
            "revert_enabled": (
                self._state == "ready" and root is not None and not self.write_locked
            ),
            "reason": list(self._reasons),
            "read_only": self._read_only,
            "freshness_state": self._freshness.state,
            "freshness": self._freshness.snapshot(),
        }

    def _degrade(self, reason: str) -> None:
        if self._state == "degraded":
            if reason not in self._reasons:
                self._reasons.append(reason)
            return
        self._state = "degraded"
        self._reasons.append(reason)
        self._safe_governance("on_degrade", self._state, list(self._reasons))
        self._safe_telemetry("runtime_degraded", {"reason": reason}, "degrade")

    def _require_ready(self, action: str) -> None:
        if self._state == "degraded":
            raise CuiError(
                "CUI-E-506",
                f"{action} disabled while degraded",
                field=action,
                details={"reasons": list(self._reasons)},
            )
        if self._state != "ready":
            raise CuiError(
                "CUI-E-506",
                f"{action} requires ready state (state={self._state})",
                field=action,
            )

    def _require_writable(self, action: str) -> None:
        if self.write_locked:
            raise CuiError(
                "CUI-E-216",
                f"{action} requires the worktree write lock",
                field=action,
                details=self.lock_status(),
            )

    # ------------------------------------------------------ fs retirement
    def _fs_branch_retired(self) -> bool:
        """True when this runtime runs on the retired fs storage backend.

        Duck-typed from the port class (core must never import an adapter);
        ``sqlite`` / ``memory`` runtimes keep their original ``verify`` /
        ``rollback`` semantics even when ``CUI_FS_RETIRED`` is set.
        """

        if not fs_backend_retired():
            return False
        for port in (self._storage, self._cas):
            if port is None:
                continue
            module = type(port).__module__ or ""
            if module == "cui.adapters.fs" or module.startswith("cui.adapters.fs."):
                return True
            if type(port).__name__ in ("FsStorage", "FsCas"):
                return True
        return False

    def _require_fs_branch(self, operation: str) -> None:
        if self._fs_branch_retired():
            raise CuiError(
                "CUI-E-506",
                f"FS_RETIRED: filesystem storage backend is retired; "
                f"{operation} is fail-closed",
                field="fs",
            )

    # ---------------------------------------------------------------- ingest
    def ingest(self, event: HostEvent | Mapping[str, Any]) -> dict[str, Any]:
        self._require_writable("ingest")
        with self._write_mutex:
            return self._ingest_locked(event)

    def _ingest_locked(self, event: HostEvent | Mapping[str, Any]) -> dict[str, Any]:
        if self._state in ("stopped", "draining", "init"):
            raise CuiError("CUI-E-506", "runtime is not accepting events", field="ingest")
        ev = _coerce_event(event)
        if int(ev.source_seq) <= 0:
            raise CuiError("CUI-E-100", "event.source_seq must be >= 1", field="source_seq")
        attribution = str(ev.attribution or "unknown")
        if attribution not in ("in_band", "out_of_band", "unknown"):
            raise CuiError("CUI-E-100", "invalid attribution", field="attribution")
        if attribution == "unknown":
            try:
                inferred = str(self._host.attribution(ev))
            except Exception:
                inferred = ""
            if inferred in ("in_band", "out_of_band", "unknown"):
                attribution = inferred

        key = _idempotency_key(ev)
        path = _event_path(ev)
        record = {
            "v": ev.v or SIGNALS_VERSION,
            "kind": ev.event_type,
            "ts": ev.ts,
            "source": ev.source or "host",
            "source_seq": int(ev.source_seq),
            "session_id": ev.session_id,
            "action_id": ev.action_id,
            "root": None,
            "coverage": ev.coverage,
            "paths": [path] if path else [],
            "payload": _json_safe(dict(ev.payload)),
            "idempotency_key": key,
            "attribution": attribution,
        }
        # WP-02 durability boundary (GROUP_CONTRACT §3.2): ``ingest`` means
        # "accepted".  Durable mode may buffer the frame; the durability point
        # is checkpoint / fsync / close.  Legacy keeps the old per-write fsync.
        appended = self._journal.append(record, sync=durable_mode() == "legacy")
        if bool(getattr(appended, "idempotent", False)):
            return {
                "accepted": True,
                "dedup": True,
                "signal_id": key,
                "seq": int(getattr(appended, "seq", 0)),
                "q_event": self._wm.q_event,
                "q_write": self._wm.q_write,
                "q_effect": self._wm.q_effect,
                "attribution": attribution,
                "oob": attribution == "out_of_band",
                "code": None,
            }

        self._wm.advance_event(ev.source or "host", int(ev.source_seq))
        if ev.session_id:
            self._last_session_id = ev.session_id
        if path:
            self._dirty.add(path)
            self._dirty_payloads[path] = dict(ev.payload)
        if attribution == "out_of_band":
            self._safe_telemetry(
                "oob_event",
                {"attribution": "out_of_band"},
                ev.trace_id or key,
            )
        # f37 WP-05: observe the accepted event on the single ingest path.
        # Duplicate/idempotent events return above and are not re-counted.
        self._freshness.observe_event(ev)
        return {
            "accepted": True,
            "dedup": False,
            "signal_id": key,
            "seq": int(getattr(appended, "seq", 0)),
            "q_event": self._wm.q_event,
            "q_write": self._wm.q_write,
            "q_effect": self._wm.q_effect,
            "attribution": attribution,
            "oob": attribution == "out_of_band",
            "code": None,
        }

    # ------------------------------------------------------------ checkpoint
    def checkpoint(
        self,
        trigger_id: str | None = None,
        coverage: str | None = None,
        *,
        parents: Sequence[str] | None = None,
        supersedes: str | None = None,
        branch_id: str | None = None,
        trace_fields: Mapping[str, Any] | None = None,
    ) -> CheckpointRef:
        gate = self.closure_gate()
        if not gate["allowed"]:
            raise CuiError(
                "CUI-E-403",
                f"closure blocked: {gate['state']}",
                details=dict(gate),
            )
        self._require_ready("checkpoint")
        with self.write_session("checkpoint"):
            return self._checkpoint_locked(
                trigger_id,
                coverage,
                parents=parents,
                supersedes=supersedes,
                branch_id=branch_id,
                trace_fields=trace_fields,
            )

    def _checkpoint_locked(
        self,
        trigger_id: str | None = None,
        coverage: str | None = None,
        *,
        parents: Sequence[str] | None = None,
        supersedes: str | None = None,
        branch_id: str | None = None,
        trace_fields: Mapping[str, Any] | None = None,
    ) -> CheckpointRef:
        deltas: list[dict[str, Any]] = []
        bash_present = False
        for path in sorted(self._dirty):
            payload = self._dirty_payloads.get(path, {})
            delta: dict[str, Any] = {
                "path": path,
                "kind": str(payload.get("op") or "change"),
            }
            for key in ("data", "before", "before_hash", "content_oid", "target", "mode"):
                if key in payload:
                    delta[key] = payload[key]
            if payload.get("bash") or payload.get("tool") == "bash":
                bash_present = True
            deltas.append(delta)

        if coverage is None:
            coverage = classify_coverage(
                self._wm.q_event,
                self._wm.q_write,
                self._wm.q_effect,
                self._wm.q_event,
                self._dirty,
                self._dirty,
                bash_present=bash_present,
            )
        # Build (and CAS-persist) the reverse delta before publishing, so a
        # successful checkpoint can never lose its ``before`` image (G1).
        reverse = self._build_reverse(deltas)
        durable = durable_mode() == "durable"
        ref = self._publisher.publish(
            deltas,
            trigger_id=trigger_id,
            coverage=coverage,
            session_id=self._last_session_id,
            parents=parents,
            supersedes=supersedes,
            branch_id=branch_id,
            trace_fields=trace_fields,
            # WP-09 §3.2c: durable mode folds publish + reverse into one commit.
            sync=not durable,
        )
        self._wm.advance_write(ref.seq)
        self._reverse_deltas = reverse
        self._reverse_by_checkpoint[(str(ref.root), int(ref.seq))] = {
            str(path): dict(value) for path, value in reverse.items()
        }
        self._persist_reverse_delta(ref, reverse, sync=not durable)
        if durable:
            # Single commit boundary: tree nodes, checkpoint row, ROOT pointer
            # and the reverse-delta journal frame become durable together.
            self._journal.fsync()
        self._dirty.clear()
        self._dirty_payloads.clear()
        self._safe_governance("on_checkpoint", ref)
        return ref

    def publish_checkpoint_marker(
        self,
        *,
        parents: Sequence[str] | None = None,
        supersedes: str | None = None,
        branch_id: str | None = None,
        trigger_id: str = "undo",
        coverage: str | None = None,
        receipt_id: str | None = None,
        open_branch: bool = False,
        keep_class: str | None = "receipt",
        quarantine: bool = False,
        undo_key: str | None = None,
    ) -> CheckpointRef:
        """Publish a new checkpoint node without touching dirty/reverse state.

        URSL undo uses this to add ``c_new`` with ``parents=[τ]`` and
        ``supersedes=head`` while keeping the old branch (G7/U9).  It is not a
        normal workspace checkpoint: no tree delta is applied and the reverse
        delta ledger is left intact.
        """

        self._require_ready("checkpoint")
        with self.write_session("marker"):
            return self._publish_checkpoint_marker_locked(
                parents=parents,
                supersedes=supersedes,
                branch_id=branch_id,
                trigger_id=trigger_id,
                coverage=coverage,
                receipt_id=receipt_id,
                open_branch=open_branch,
                keep_class=keep_class,
                quarantine=quarantine,
                undo_key=undo_key,
            )

    def _publish_checkpoint_marker_locked(
        self,
        *,
        parents: Sequence[str] | None = None,
        supersedes: str | None = None,
        branch_id: str | None = None,
        trigger_id: str = "undo",
        coverage: str | None = None,
        receipt_id: str | None = None,
        open_branch: bool = False,
        keep_class: str | None = "receipt",
        quarantine: bool = False,
        undo_key: str | None = None,
    ) -> CheckpointRef:
        marker_fields = {
            "receipt_id": receipt_id,
            "open_branch": bool(open_branch),
            "keep_class": keep_class,
            "quarantine": bool(quarantine),
            "undo_key": undo_key,
        }
        ref = self._publisher.publish(
            [],
            trigger_id=trigger_id,
            coverage=coverage or self._publisher.coverage,
            session_id=self._last_session_id,
            parents=parents,
            supersedes=supersedes,
            branch_id=branch_id,
            marker_fields=marker_fields,
        )
        self._safe_governance("on_checkpoint", ref)
        return ref

    def _build_reverse(self, deltas: Sequence[Mapping[str, Any]]) -> dict[str, dict[str, Any]]:
        reverse: dict[str, dict[str, Any]] = {}
        for delta in deltas:
            path = str(delta.get("path"))
            kind = str(delta.get("kind", "change")).lower()
            before_hash = normalize_hash(delta.get("before_hash"))
            after = delta.get("data")
            if isinstance(after, str):
                after = after.encode("utf-8")
            elif isinstance(after, (bytes, bytearray, memoryview)):
                after = bytes(after)
            else:
                after = None
            post_hash = normalize_hash(delta.get("after_hash") or delta.get("post_hash"))
            if post_hash is None and after is not None:
                post_hash = "sha256:" + hashlib.sha256(after).hexdigest()
            if kind in ("add",):
                reverse[path] = {
                    "kind": "unlink",
                    "before_hash": before_hash,
                    "post_hash": post_hash,
                }
                continue
            before = delta.get("before")
            if before is not None:
                if isinstance(before, str):
                    before = before.encode("utf-8")
                elif isinstance(before, (bytes, bytearray, memoryview)):
                    before = bytes(before)
                else:
                    before = None
                    if "before_oid" not in delta:
                        raise CuiError(
                            "CUI-E-100",
                            "before image must be bytes or before_oid",
                            field="before",
                        )
                if before is not None:
                    stored = self._cas.put(bytes(before))
                    oid = _cas_oid(stored)
                    if not oid:
                        raise CuiError(
                            "CUI-E-202",
                            "CAS did not return an oid for the before image",
                            field="before",
                        )
                    reverse[path] = {
                        "kind": "write",
                        "content_oid": oid,
                        "before_hash": before_hash,
                        "result_hash": before_hash,
                        "post_hash": post_hash,
                    }
                    continue
            if "before_oid" in delta:
                reverse[path] = {
                    "kind": "write",
                    "content_oid": str(delta.get("before_oid")),
                    "before_hash": before_hash,
                    "result_hash": before_hash,
                    "post_hash": post_hash,
                }
        return reverse

    def _persist_reverse_delta(
        self,
        ref: CheckpointRef,
        reverse: Mapping[str, Mapping[str, Any]],
        *,
        sync: bool = True,
    ) -> None:
        """Append the reverse delta mapping to the journal (G1 replay).

        Durable mode (default) keeps the legacy single ``reverse_delta`` frame
        for small payloads (f38 compatible) and switches to
        ``reverse_delta_segment`` frames plus one ``reverse_delta`` manifest as
        soon as the whole frame would exceed ``CUI_DURABLE_SEGMENT_BYTES``.
        The manifest reuses ``kind="reverse_delta"`` and keeps the
        ``checkpoint_*`` identity fields, so ``cui/api.py`` head recovery is
        unchanged.  ``legacy`` mode always writes the old single frame.
        """

        key = f"reverse_delta:{ref.root}:{ref.seq}"
        if self._journal.has_key(key):
            return
        timestamp = self._clock.now_utc().isoformat()
        record = {
            "v": CORE_VERSION,
            "kind": "reverse_delta",
            "ts": timestamp,
            "session_id": self._last_session_id,
            "root": ref.root,
            # DR-F2: ``Journal.append`` assigns the frame sequence to ``seq``,
            # so the checkpoint sequence must live in a non-clobbered field or
            # fresh-process replay cannot rebuild the per-checkpoint ledger.
            "seq": ref.seq,
            "checkpoint_root": ref.root,
            "checkpoint_seq": int(ref.seq),
            # PRE-F3: persist the manifest oid + coverage so a process that
            # lost ``checkpoints.jsonl`` can rebuild the head identity
            # (root/seq/manifest) instead of silently resetting to seq=0.
            "checkpoint_manifest_oid": str(ref.manifest_oid) if ref.manifest_oid else None,
            "checkpoint_coverage": str(ref.coverage) if ref.coverage else None,
            "paths": sorted(str(path) for path in reverse),
            "payload": {
                "reverse": {
                    str(path): dict(value) for path, value in reverse.items()
                }
            },
            "idempotency_key": f"reverse_delta:{ref.root}:{ref.seq}",
        }
        if durable_mode() == "legacy":
            self._journal.append(record, sync=sync)
            return
        single_frame_bytes = len(canonical_json(record))
        if (
            single_frame_bytes <= durable_segment_bytes()
            and single_frame_bytes <= DEFAULT_MAX_FRAME_BYTES
        ):
            # f38 compatibility: small checkpoints keep the old single frame
            # (``payload.reverse`` present in ``journal.records``).
            self._journal.append(record, sync=sync)
            return
        segments = self._append_reverse_segments(ref, reverse, timestamp)
        manifest = dict(record)
        manifest["payload"] = {
            "segmented": True,
            "segment_count": len(segments),
            "total_records": sum(int(item["records"]) for item in segments),
            "segments": segments,
            "reverse": {},
        }
        self._cap_manifest_paths(manifest, record["paths"])
        # One commit boundary: every segment is buffered (sync=False, not
        # retained); the manifest fsyncs the batch (or the caller's single
        # checkpoint commit does when ``sync=False``).
        self._journal.append(manifest, sync=sync)

    def _cap_manifest_paths(
        self, manifest: dict[str, Any], all_paths: Sequence[str]
    ) -> None:
        """Bound the manifest ``paths`` list (GROUP_CONTRACT §3.3).

        The manifest must stay <= ``CUI_DURABLE_SEGMENT_BYTES`` and <= 1MB, so
        the sorted path list is capped at 256 entries and then shrunk further if
        the encoded manifest would still overflow.  ``paths_count`` and
        ``paths_digest`` authenticate the full set; the complete mapping is
        rebuilt from the segment records, never from this list.
        """

        ordered = [str(path) for path in all_paths]
        limit = min(
            durable_segment_bytes(),
            DEFAULT_MAX_FRAME_BYTES,
        ) - _SEGMENT_PAYLOAD_OVERHEAD
        limit = max(1, limit)
        manifest["paths_count"] = len(ordered)
        manifest["paths_digest"] = sha256_hex(canonical_json(ordered))
        keep = min(_MANIFEST_PATHS_MAX, len(ordered))
        manifest["paths"] = ordered[:keep]
        manifest["paths_truncated"] = keep < len(ordered)
        while len(canonical_json(manifest)) > limit and keep > 0:
            keep //= 2
            manifest["paths"] = ordered[:keep]
            manifest["paths_truncated"] = True
        if len(canonical_json(manifest)) > limit:
            raise CuiError(
                "CUI-E-204",
                "reverse manifest exceeds the segment budget",
                details={
                    "checkpoint_root": str(manifest.get("checkpoint_root")),
                    "checkpoint_seq": int(manifest.get("checkpoint_seq") or 0),
                    "manifest_bytes": len(canonical_json(manifest)),
                    "limit": limit,
                },
            )

    def _append_reverse_segments(
        self,
        ref: CheckpointRef,
        reverse: Mapping[str, Mapping[str, Any]],
        timestamp: str,
    ) -> list[dict[str, Any]]:
        """Write ``reverse_delta_segment`` frames; return the manifest entries."""

        segment_bytes = durable_segment_bytes()
        budget = min(
            segment_bytes,
            DURABLE_SEGMENT_BYTES_MAX - _SEGMENT_PAYLOAD_OVERHEAD,
        ) - _SEGMENT_RECORDS_RESERVE
        budget = max(1, budget)
        descriptors: list[dict[str, Any]] = []
        records: list[dict[str, Any]] = []
        list_bytes = 2  # ``[]``

        def _flush() -> None:
            nonlocal records, list_bytes
            if not records:
                return
            payload = {
                "records": records,
                "digest": sha256_hex(canonical_json(records)),
            }
            payload_bytes = canonical_json(payload)
            if len(payload_bytes) > DEFAULT_MAX_FRAME_BYTES:
                raise CuiError(
                    "CUI-E-204",
                    "reverse delta segment exceeds max_frame_bytes",
                    details={
                        "checkpoint_root": str(ref.root),
                        "checkpoint_seq": int(ref.seq),
                        "segment_id": len(descriptors),
                        "segment_bytes": len(payload_bytes),
                    },
                )
            segment_id = len(descriptors)
            self._journal.append(
                {
                    "v": CORE_VERSION,
                    "kind": "reverse_delta_segment",
                    "ts": timestamp,
                    "session_id": self._last_session_id,
                    "root": ref.root,
                    "checkpoint_root": ref.root,
                    "checkpoint_seq": int(ref.seq),
                    "segment_id": segment_id,
                    "paths": sorted(str(item["path"]) for item in records),
                    "payload": payload,
                    "idempotency_key": (
                        f"reverse_delta_seg:{ref.root}:{ref.seq}:{segment_id}"
                    ),
                },
                sync=False,
                retain=False,
            )
            descriptors.append(
                {
                    "seg_id": segment_id,
                    "records": len(records),
                    "bytes": len(payload_bytes),
                    "digest": str(payload["digest"]),
                }
            )
            records = []
            list_bytes = 2

        for path in sorted(str(path) for path in reverse):
            item = {"path": path, "value": dict(reverse[path])}
            item_bytes = len(canonical_json(item))
            extra = item_bytes + (1 if records else 0)
            if records and list_bytes + extra > budget:
                _flush()
                extra = item_bytes
            records.append(item)
            list_bytes += extra
        _flush()
        return descriptors

    @staticmethod
    def _reverse_checkpoint_identity(
        record: Mapping[str, Any],
    ) -> tuple[str, int] | None:
        """Explicit ``(checkpoint_root, checkpoint_seq)`` identity, if any."""

        root = record.get("checkpoint_root")
        if root is None:
            root = record.get("root")
        seq = record.get("checkpoint_seq")
        if seq is None:
            # Backward compatibility for pre-PRE-F3 frames that only carried
            # the journal ``seq``; new frames always carry ``checkpoint_seq``.
            seq = record.get("seq")
        if root is None or seq is None:
            return None
        try:
            return str(root), int(seq)
        except (TypeError, ValueError):
            return None

    def _recover_reverse_deltas(self) -> None:
        """Rebuild per-checkpoint reverse deltas from **storage**, not RAM.

        Supports both the legacy single frame (``payload.reverse``) and the
        durable segmented form (``reverse_delta_segment`` frames + a
        ``reverse_delta`` manifest).  Segment frames are never retained by the
        Journal, so replay is the only source; digests are verified per segment
        and a checkpoint is assembled only when every declared segment matches.
        ``latest`` is the checkpoint with the greatest ``checkpoint_seq``.
        """

        replay = getattr(self._storage, "replay_journal", None)
        if not callable(replay):
            return

        segmented: dict[tuple[str, int], dict[str, Any]] = {}
        latest_key: tuple[str, int] | None = None
        latest_seq = -1
        legacy_latest: dict[str, dict[str, Any]] | None = None

        def _remember(
            identity: tuple[str, int], mapping: dict[str, dict[str, Any]]
        ) -> None:
            nonlocal latest_key, latest_seq
            self._reverse_by_checkpoint[identity] = mapping
            if identity[1] > latest_seq:
                latest_seq = identity[1]
                latest_key = identity

        for record in replay(0):
            if str(record.get("kind") or "") != "reverse_delta":
                continue
            payload = record.get("payload")
            if not isinstance(payload, Mapping):
                continue
            identity = self._reverse_checkpoint_identity(record)
            if payload.get("segmented"):
                specs: dict[int, Mapping[str, Any]] = {}
                segments = payload.get("segments")
                if isinstance(segments, (list, tuple)):
                    for item in segments:
                        if not isinstance(item, Mapping):
                            continue
                        try:
                            specs[int(item.get("seg_id"))] = item
                        except (TypeError, ValueError):
                            continue
                if identity is None or not specs:
                    self._reverse_recovery_issue(
                        f"manifest {identity!r} has no usable segment list"
                    )
                    continue
                try:
                    segment_count = int(payload.get("segment_count") or 0)
                    total_records = int(payload.get("total_records") or 0)
                except (TypeError, ValueError):
                    segment_count = 0
                    total_records = 0
                segmented[identity] = {
                    "specs": specs,
                    "segment_count": segment_count,
                    "total_records": total_records,
                    "records": {},
                    "seen": set(),
                    "issues": [],
                }
                continue
            reverse = payload.get("reverse")
            if not isinstance(reverse, Mapping):
                continue
            normalized = {
                str(path).replace("\\", "/"): dict(value)
                for path, value in reverse.items()
                if isinstance(value, Mapping)
            }
            # DR-F2: prefer the explicit checkpoint identity.  ``seq`` on the
            # journal frame is the journal sequence, not the checkpoint seq.
            if identity is not None:
                _remember(identity, normalized)
            legacy_latest = normalized

        if segmented:
            for record in replay(0):
                if str(record.get("kind") or "") != "reverse_delta_segment":
                    continue
                identity = self._reverse_checkpoint_identity(record)
                bucket = segmented.get(identity) if identity is not None else None
                if bucket is None:
                    continue
                try:
                    seg_id = int(record.get("segment_id"))
                except (TypeError, ValueError):
                    bucket["issues"].append("segment without segment_id")
                    continue
                spec = bucket["specs"].get(seg_id)
                payload = record.get("payload")
                if spec is None or not isinstance(payload, Mapping):
                    bucket["issues"].append(f"segment {seg_id}: unexpected frame")
                    continue
                segment_records = payload.get("records")
                if not isinstance(segment_records, (list, tuple)):
                    bucket["issues"].append(f"segment {seg_id}: records missing")
                    continue
                try:
                    canonical = canonical_json(list(segment_records))
                except CuiError:
                    bucket["issues"].append(f"segment {seg_id}: not canonical JSON")
                    continue
                if str(spec.get("digest") or "") != sha256_hex(canonical):
                    bucket["issues"].append(f"segment {seg_id}: digest mismatch")
                    continue
                if seg_id in bucket["seen"]:
                    continue
                bucket["seen"].add(seg_id)
                for item in segment_records:
                    if not isinstance(item, Mapping):
                        bucket["issues"].append(f"segment {seg_id}: bad record")
                        continue
                    value = item.get("value")
                    if not isinstance(value, Mapping):
                        bucket["issues"].append(f"segment {seg_id}: bad value")
                        continue
                    bucket["records"][
                        str(item.get("path")).replace("\\", "/")
                    ] = dict(value)

            for identity, bucket in segmented.items():
                issues = bucket["issues"]
                if len(bucket["seen"]) != bucket["segment_count"]:
                    issues.append(
                        f"segments present {len(bucket['seen'])}/"
                        f"{bucket['segment_count']}"
                    )
                if len(bucket["records"]) != bucket["total_records"]:
                    issues.append(
                        f"records assembled {len(bucket['records'])}/"
                        f"{bucket['total_records']}"
                    )
                if issues:
                    for issue in issues:
                        self._reverse_recovery_issue(f"{identity}: {issue}")
                    continue
                _remember(identity, dict(bucket["records"]))

        if latest_key is not None:
            self._reverse_deltas = dict(self._reverse_by_checkpoint[latest_key])
        elif legacy_latest is not None:
            self._reverse_deltas = legacy_latest

    def _reverse_recovery_issue(self, issue: str) -> None:
        issues = getattr(self, "_reverse_recovery_issues", None)
        if issues is None:
            issues = []
            self._reverse_recovery_issues = issues
        issues.append(str(issue))

    def iter_reverse_segments(
        self, root: str, seq: int
    ) -> Iterator[dict[str, Any]]:
        """Stream the reverse delta of one checkpoint segment by segment.

        Read-only and memory-light: segments are replayed from storage and
        yielded one at a time (``{"segment_id", "records", "digest"}``), never
        materialised as one oversized frame.  Legacy single-frame checkpoints
        yield one pseudo segment.  Consumed by undo/forensics; the aggregate
        ``reverse_deltas_for`` view is unchanged.
        """

        target = (str(root), int(seq))
        replay = getattr(self._storage, "replay_journal", None)
        if not callable(replay):
            raise CuiError(
                "CUI-E-201",
                "storage cannot replay the journal",
                field="root",
            )
        manifest: Mapping[str, Any] | None = None
        legacy: Mapping[str, Any] | None = None
        for record in replay(0):
            if str(record.get("kind") or "") != "reverse_delta":
                continue
            if self._reverse_checkpoint_identity(record) != target:
                continue
            payload = record.get("payload")
            if not isinstance(payload, Mapping):
                continue
            if payload.get("segmented"):
                manifest = payload
            else:
                legacy = payload

        if manifest is None:
            if legacy is None:
                raise CuiError(
                    "CUI-E-306",
                    "reverse delta is not present for this checkpoint",
                    field="root",
                    details={"root": target[0], "checkpoint_seq": target[1]},
                )
            reverse = legacy.get("reverse")
            if not isinstance(reverse, Mapping):
                raise CuiError(
                    "CUI-E-306",
                    "reverse delta payload is malformed",
                    field="root",
                    details={"root": target[0], "checkpoint_seq": target[1]},
                )
            yield {
                "segment_id": 0,
                "records": [
                    {"path": str(path), "value": dict(value)}
                    for path, value in reverse.items()
                    if isinstance(value, Mapping)
                ],
                "digest": None,
            }
            return

        specs: dict[int, Mapping[str, Any]] = {}
        segments = manifest.get("segments")
        if isinstance(segments, (list, tuple)):
            for item in segments:
                if not isinstance(item, Mapping):
                    continue
                try:
                    specs[int(item.get("seg_id"))] = item
                except (TypeError, ValueError):
                    continue
        expected = 0
        total = len(specs)
        for record in replay(0):
            if str(record.get("kind") or "") != "reverse_delta_segment":
                continue
            if self._reverse_checkpoint_identity(record) != target:
                continue
            try:
                seg_id = int(record.get("segment_id"))
            except (TypeError, ValueError):
                continue
            if seg_id < expected:
                continue  # idempotent re-append of an already-yielded segment
            if seg_id != expected:
                raise CuiError(
                    "CUI-E-306",
                    "reverse segment sequence has a gap",
                    field="root",
                    details={
                        "root": target[0],
                        "checkpoint_seq": target[1],
                        "expected": expected,
                        "actual": seg_id,
                    },
                )
            spec = specs.get(seg_id)
            payload = record.get("payload")
            if spec is None or not isinstance(payload, Mapping):
                raise CuiError(
                    "CUI-E-306",
                    "reverse segment frame is unexpected",
                    field="root",
                    details={
                        "root": target[0],
                        "checkpoint_seq": target[1],
                        "segment_id": seg_id,
                    },
                )
            segment_records = payload.get("records")
            if not isinstance(segment_records, (list, tuple)):
                raise CuiError(
                    "CUI-E-306",
                    "reverse segment records are missing",
                    field="root",
                    details={"segment_id": seg_id},
                )
            digest = sha256_hex(canonical_json(list(segment_records)))
            if str(spec.get("digest") or "") != digest:
                raise CuiError(
                    "CUI-E-301",
                    "reverse segment digest mismatch",
                    field="root",
                    details={"segment_id": seg_id},
                )
            yield {
                "segment_id": seg_id,
                "records": [
                    {"path": str(item.get("path")), "value": dict(item.get("value"))}
                    for item in segment_records
                    if isinstance(item, Mapping)
                    and isinstance(item.get("value"), Mapping)
                ],
                "digest": digest,
            }
            expected += 1
        if expected != total:
            raise CuiError(
                "CUI-E-306",
                "reverse segments are incomplete",
                field="root",
                details={
                    "root": target[0],
                    "checkpoint_seq": target[1],
                    "expected_segments": total,
                    "present_segments": expected,
                },
            )

    @property
    def reverse_deltas(self) -> dict[str, dict[str, Any]]:
        return {path: dict(value) for path, value in self._reverse_deltas.items()}

    def reverse_deltas_for(self, root: str, seq: int) -> dict[str, dict[str, Any]]:
        """Reverse delta attached to one checkpoint (never "the latest")."""

        stored = self._reverse_by_checkpoint.get((str(root), int(seq)))
        if stored is not None:
            return {path: dict(value) for path, value in stored.items()}
        return {}

    def _branch_checkpoints_after(
        self, root: str, seq: int
    ) -> list[Mapping[str, Any]]:
        target = self._publisher.node(int(seq), str(root))
        branch = str((target or {}).get("branch_id") or "main")
        head = self._publisher.current_ref()
        head_seq = int(head.seq)
        nodes = [
            node
            for node in self._publisher.dag()
            if str(node.get("branch_id") or "main") == branch
            and int(node.get("seq", 0) or 0) > int(seq)
            and int(node.get("seq", 0) or 0) <= head_seq
        ]
        return sorted(nodes, key=lambda item: int(item.get("seq", 0) or 0))

    def reverse_deltas_after(
        self, root: str, seq: int
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        """Cumulative reverse deltas from ``τ`` to head.

        For each path the *earliest* change after τ wins (its before image is
        the τ-state).  The second return value is the current post image per
        path (guard expectation), taken from the latest change.
        """

        cumulative: dict[str, dict[str, Any]] = {}
        post: dict[str, str] = {}
        for node in self._branch_checkpoints_after(root, seq):
            delta = self.reverse_deltas_for(str(node.get("root")), int(node.get("seq")))
            for path, value in delta.items():
                if path not in cumulative:
                    cumulative[path] = dict(value)
                latest_post = value.get("post_hash")
                if latest_post:
                    post[path] = str(latest_post)
        return cumulative, post

    def reverse_deltas_at_target(
        self, root: str, seq: int
    ) -> tuple[dict[str, dict[str, Any]], dict[str, str]]:
        """Choose the reverse deltas for an explicit target checkpoint.

        - target == head: use the head checkpoint's own delta (P1 semantics:
          undo the latest checkpoint);
        - target is an older checkpoint: use the cumulative delta after it
          (P0-5: never reuse the latest delta for an old target).
        """

        head = self._publisher.current_ref()
        if str(root) == str(head.root) and int(seq) == int(head.seq):
            own = self.reverse_deltas_for(root, seq)
            post = {
                path: str(value["post_hash"])
                for path, value in own.items()
                if value.get("post_hash")
            }
            return own, post
        return self.reverse_deltas_after(root, seq)

    # ------------------------------------------------------- recovery guard
    @property
    def recovery_in_progress(self) -> bool:
        if self._recovery_in_progress:
            return True
        if self._lock is not None and hasattr(self._lock, "op_info"):
            if not bool(getattr(self._lock, "held", False)):
                op = self._lock.op_info() or {}
                if str(op.get("kind") or "") == "recovery":
                    return True
        return False

    @property
    def recovery_op_id(self) -> str | None:
        return self._preempt_target()

    def begin_recovery(self, op_id: str | None = None) -> None:
        self._recovery_in_progress = True
        self._recovery_op_id = op_id
        if op_id is not None:
            self._cancel_requests.discard(op_id)

    def end_recovery(self) -> None:
        self._recovery_in_progress = False
        self._recovery_op_id = None
        self.clear_cancel()

    # ------------------------------------------------------------ retention
    def retention_plan(self, now_epoch: float | None = None) -> dict[str, Any]:
        """Production wiring for G10: plan over the live checkpoint registry."""

        from .retention import classify_git_retention

        plan = self._retention.compute_keep_set(
            self._publisher.records(), now_epoch
        ).to_dict()
        plan["git"] = classify_git_retention(self._publisher.records())
        return plan

    def reverse_delta_paths(self) -> list[str]:
        return sorted(self._reverse_deltas)

    # -------------------------------------------------------------- residue
    @property
    def residue_ledger(self) -> ResidualLedger:
        return self._residue

    def record_residual(
        self,
        residual: Residual | Mapping[str, Any],
        *,
        session_id: str | None = None,
    ) -> dict[str, Any]:
        self._require_writable("record_residual")
        with self.write_session("residual"):
            ref = self._publisher.root_ref
            return self._residue.append(
                residual,
                session_id=session_id or self._last_session_id,
                root=ref.root_hash if ref is not None else None,
                seq=self._publisher.seq,
            )

    # ------------------------------------------------------------- rollback
    def rollback(
        self,
        capability: Any,
        paths: Sequence[str],
        expected_post_image: Any = None,
        *,
        reverse_deltas: Mapping[str, Mapping[str, Any]] | None = None,
        cancel_check: Any | None = None,
    ) -> dict[str, Any]:
        self._require_ready("rollback")
        self._require_fs_branch("rollback")
        if self._fs is None:
            raise CuiError("CUI-E-506", "filesystem port is unavailable", field="fs")
        with self.write_session("rollback"):
            ref = self._publisher.current_ref()
            result = self._rollback.execute(
                capability,
                paths,
                expected_post_image,
                reverse_deltas=(
                    self._reverse_deltas
                    if reverse_deltas is None
                    else {str(key): dict(value) for key, value in reverse_deltas.items()}
                ),
                target_root=ref.root,
                session_id=self._last_session_id,
                cancel_check=cancel_check,
            )
            cap_id = str(result.get("capability_id", ""))
            if cap_id:
                self._used_capabilities.add(cap_id)
            return result

    def verify(self, paths: Sequence[str] | None = None) -> dict[str, Any]:
        self._require_ready("verify")
        self._require_fs_branch("verify")
        root = self._publisher.root_ref
        if root is None:
            return {
                "ok": False,
                "hash_mismatch": [],
                "missing": [],
                "checked": 0,
                "code": "CUI-E-304",
            }
        try:
            entries = self._tree.entries(root, None)
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-200", f"tree entries failed: {exc}") from exc
        targets = list(paths) if paths is not None else sorted(entries)
        hash_mismatch: list[str] = []
        missing: list[str] = []
        missing_content: list[str] = []
        for path in targets:
            normalized = str(path).replace("\\", "/")
            entry = entries.get(normalized)
            expected = _entry_hash(entry)
            actual = _stat_hash(self._fs, normalized)
            if expected is None and actual is None:
                continue
            if expected is None or actual is None:
                missing.append(normalized)
            elif expected != actual:
                hash_mismatch.append(normalized)
            # PRE-F2: the entry's content blob must be reachable in CAS.  Only
            # the verify targets are stat'ed (bounded, not a hot path) so a
            # deleted ``object_oid`` can no longer hide behind a matching
            # workspace hash.
            if expected is not None and not self._content_reachable(entry):
                missing_content.append(normalized)
        if not hash_mismatch and not missing and not missing_content:
            self._wm.advance_effect(self._publisher.seq)
        return {
            "ok": not hash_mismatch and not missing and not missing_content,
            "hash_mismatch": hash_mismatch,
            "missing": missing,
            "missing_content": missing_content,
            "checked": len(targets),
            "code": None,
        }

    def _cas_is_fs(self) -> bool:
        """True when the CAS port is the fs content-addressed store.

        Duck-typed from the port class (core must never import an adapter); only
        the fs CAS guarantees ``oid == sha256(stored bytes)`` so the stored blob
        can be content-hash verified.  sqlite / memory keep their original
        existence-only reachability semantics.
        """

        cas = self._cas
        if cas is None:
            return False
        module = type(cas).__module__ or ""
        if module == "cui.adapters.fs" or module.startswith("cui.adapters.fs."):
            return True
        return type(cas).__name__ == "FsCas"

    def _content_reachable(self, entry: Any) -> bool:
        """True when ``entry``'s CAS object is present AND (fs CAS) intact.

        PRE-F2 reachability + W10-A content-hash integrity: the fs CAS ``stat``
        is existence-only and does not rehash the stored blob, so a same-size
        blob corruption would hide behind a successful ``stat`` (silent storage
        fail-open).  ``get`` validates ``sha256(stored) == oid`` (CUI-E-203) and
        the content map, so it fails closed on corruption.
        """

        if entry is None or self._cas is None:
            return True
        if isinstance(entry, Mapping):
            oid = entry.get("object_oid")
        else:
            oid = getattr(entry, "object_oid", None)
        if not oid:
            # Entries written by a fake tree may only carry ``content_oid``;
            # reachability is only enforceable for real CAS object ids.
            return True
        oid = str(oid)
        if self._cas_is_fs():
            getter = getattr(self._cas, "get", None)
            if callable(getter):
                try:
                    getter(oid)
                    return True
                except CuiError as exc:
                    if exc.code in ("CUI-E-202", "CUI-E-203", "CUI-E-226"):
                        return False
                    raise
                except Exception:  # pragma: no cover - defensive port boundary
                    return True
        stat = getattr(self._cas, "stat", None)
        if not callable(stat):
            getter = getattr(self._cas, "get", None)
            if not callable(getter):
                return True
            try:
                getter(oid)
                return True
            except CuiError as exc:
                if exc.code == "CUI-E-202":
                    return False
                raise
            except Exception:  # pragma: no cover - defensive port boundary
                return True
        try:
            stat(oid)
            return True
        except CuiError as exc:
            if exc.code == "CUI-E-202":
                return False
            raise
        except Exception:  # pragma: no cover - defensive port boundary
            return True

    # ----------------------------------------------------------- capabilities
    def issue_capability(self, req: Mapping[str, Any] | None = None) -> Capability:
        self._require_ready("issue_capability")
        request = dict(req or {})
        ref = self._publisher.current_ref()
        paths = request.get("paths", ())
        if isinstance(paths, str):
            paths = (paths,)
        expires_at = request.get("expires_at")
        if expires_at is None:
            ttl_ms = int(request.get("ttl_ms", DEFAULT_CAPABILITY_TTL_MS))
            expires_at = _now_epoch(self._clock) + max(0, ttl_ms) / 1000.0
        self._cap_seq += 1
        capability_id = str(request.get("capability_id") or f"cap-{self._cap_seq}")
        capability = Capability(
            capability_id=capability_id,
            root=str(request.get("root") or ref.root),
            paths=tuple(str(path) for path in paths),
            expires_at=float(expires_at),
            used=False,
        )
        self._capabilities[capability_id] = capability
        return capability

    def verify_capability(self, capability: Any) -> dict[str, Any]:
        ref = self._publisher.current_ref() if self._publisher.root_ref is not None else None
        target_root = ref.root if ref is not None else None
        used = set(self._used_capabilities)
        cap_id = getattr(capability, "capability_id", None)
        if cap_id is None and isinstance(capability, Mapping):
            cap_id = capability.get("capability_id")
        if cap_id is not None and str(cap_id) not in self._capabilities:
            return {"valid": False, "code": "CUI-E-401", "reason": "unknown_capability"}
        return check_capability(
            capability,
            now_epoch=_now_epoch(self._clock),
            target_root=target_root,
            used_ids=used,
        )

    # --------------------------------------------------------------- settings
    def get_settings(self) -> Any:
        if self._settings is None:
            raise CuiError("CUI-E-506", "settings port is unavailable", field="settings")
        view = self._settings.get_settings()
        return view.to_dict() if hasattr(view, "to_dict") else view

    def put_settings(self, req: Mapping[str, Any]) -> Any:
        self._require_writable("put_settings")
        with self.write_session("settings"):
            return self._put_settings_locked(req)

    def _put_settings_locked(self, req: Mapping[str, Any]) -> Any:
        self._require_ready("put_settings")
        if self._settings is None:
            raise CuiError("CUI-E-506", "settings port is unavailable", field="settings")
        if not isinstance(req, Mapping):
            raise CuiError("CUI-E-100", "settings request must be an object", field="settings")
        request = dict(req)
        baseline = self._settings.mandatory_checkpoints()
        from .policy import assert_not_reduced

        if "mandatory_checkpoints" in request:
            assert_not_reduced(request["mandatory_checkpoints"], baseline)
        theta_req = request.get("theta")
        if theta_req is not None:
            validated = validate_theta(theta_req, mandatory_checkpoints=baseline)
            request["theta"] = validated
        view = self._settings.put_settings(request)
        return view.to_dict() if hasattr(view, "to_dict") else view

    # ------------------------------------------------------------------ views
    def checkpoint_ref(self) -> CheckpointRef:
        return self._publisher.current_ref()

    def _manifest_status(self) -> str:
        """Effective reader-facing manifest status (PRE-F4).

        ``undecidable`` when no checkpoint root is published; otherwise the
        last checkpoint coverage (``complete`` / ``partial`` / ``undecidable``).
        """

        if self._publisher.root_ref is None:
            return "undecidable"
        coverage = self._publisher.coverage
        return str(coverage) if coverage in ("complete", "partial", "undecidable") else "undecidable"

    def readiness(self) -> dict[str, Any]:
        """Explicit read-side readiness contract (PRE-F4).

        ``not_ready`` is true when the runtime is not ready, has no checkpoint,
        or the manifest is not ``complete``.  Readers must consult this (or
        :meth:`read_guard`) instead of treating a partial index as complete.
        """

        coverage = self._publisher.coverage
        manifest_status = self._manifest_status()
        not_ready = (
            self._state != "ready"
            or self._publisher.root_ref is None
            or manifest_status != "complete"
        )
        return {
            "not_ready": bool(not_ready),
            "coverage": coverage,
            "manifest_status": manifest_status,
            "state": self._state,
            "ready_for_readers": not not_ready,
        }

    def read_guard(self, action: str = "read") -> dict[str, Any]:
        """Reader gate: explicit not_ready / deny instead of an empty result."""

        view = self.readiness()
        if not view["not_ready"]:
            return {**view, "ok": True, "code": None, "action": action, "reason": ""}
        if self._publisher.root_ref is None:
            reason = "no_checkpoint"
        else:
            reason = str(view["manifest_status"])
        code = "CUI-E-901" if reason in ("undecidable", "no_checkpoint") else "CUI-E-900"
        return {**view, "ok": False, "code": code, "action": action, "reason": reason}

    def read_entries(self, prefix: str | None = None) -> Mapping[str, Any]:
        """Reader-facing guarded read; legacy ``tree.entries`` stays f38-compatible.

        Callers must prefer this over ``tree.entries`` when the read feeds
        downstream judgement: a partial/undecidable manifest raises a typed
        ``CUI-E-900`` / ``CUI-E-901`` instead of returning a full-looking map.
        The raw ``tree.entries`` path is intentionally left untouched so f38
        normal reads keep working.
        """

        guard = self.read_guard("read_entries")
        if not guard.get("ok"):
            raise CuiError(
                str(guard.get("code")),
                str(guard.get("reason") or "not_ready"),
                field="read",
                details=guard,
            )
        return self._tree.entries(self._publisher.root_ref, prefix)

    # ------------------------------------------------ sharded cold-start (WP-06)
    @property
    def sharding_root(self) -> str:
        """Workspace-isolated shard directory (never public/storage/tree)."""

        try:
            base = self._host.workspace_root()
        except Exception:
            base = None
        if not base:
            base = os.getcwd()
        return os.path.join(str(base), ".cui", "shards")

    def _sharding_seq(self) -> int:
        try:
            ref = self.checkpoint_ref()
            return int(getattr(ref, "seq", 0) or 0)
        except Exception:
            return 1

    def _sharding_shards_exist(self) -> bool:
        root = self.sharding_root
        return os.path.exists(os.path.join(root, MANIFEST_NAME)) or os.path.exists(
            os.path.join(root, MANIFEST_PREV_NAME)
        )

    @staticmethod
    def _sharding_rows(entries: Mapping[str, Any]) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for raw_path, entry in entries.items():
            path = str(raw_path).replace("\\", "/")
            if _SHARD_ANCHOR_RE.match(path):
                anchor_id = path
            else:
                anchor_id = "cui:" + hashlib.sha256(path.encode("utf-8")).hexdigest()[:32]
            content_oid = _entry_hash(entry)
            body_hash = content_oid or (
                "sha256:" + hashlib.sha256(path.encode("utf-8")).hexdigest()
            )
            raw_size = _entry_field(entry, "size")
            size = (
                raw_size
                if isinstance(raw_size, (int, float, str))
                and not isinstance(raw_size, bool)
                else None
            )
            payload = {
                "path": path,
                "content_oid": content_oid,
                "size": size,
                "body_hash": body_hash,
            }
            rows.append(
                {
                    "anchor_id": anchor_id,
                    "path": path,
                    "body_hash": body_hash,
                    "payload": payload,
                }
            )
        return rows

    def start_sharded_baseline(
        self,
        rows: Any = None,
        *,
        background: bool = True,
        resume: bool = False,
        generation: int | None = None,
        input_watermark: Mapping[str, int] | None = None,
    ) -> dict[str, Any]:
        """Start (or rebuild) the sharded baseline for this workspace.

        ``rows=None`` derives the rows from the current checkpoint's tree
        entries.  Shards live under :attr:`sharding_root`; a read-only runtime
        with no existing shards refuses to write.  The previous builder is
        cancelled/closed under the sharding lock before the new one is created.
        """

        if rows is None:
            root = self._publisher.root_ref
            if root is None:
                return {"status": "not_ready", "reason": "no_checkpoint"}
            entries = self._tree.entries(root, None)
            resolved_rows = self._sharding_rows(entries)
        else:
            resolved_rows = list(rows)

        if self._read_only:
            if not self._sharding_shards_exist():
                return {"status": "not_ready", "reason": "read_only"}
            coverage = self.sharded_reader.coverage()
            return {
                "status": coverage.get("status"),
                "state": coverage.get("state"),
                "read_only": True,
                "coverage": coverage,
            }

        seq = self._sharding_seq()
        watermark = (
            dict(input_watermark)
            if input_watermark is not None
            else {"q_event": seq, "q_write": seq}
        )
        target_generation = generation if generation is not None else (seq or 1)

        with self._sharding_lock:
            previous = self._sharding
            if previous is not None:
                try:
                    previous.cancel()
                except Exception:
                    pass
                try:
                    previous.close()
                except Exception:
                    pass
            builder = ShardedBaseline(self.sharding_root)
            self._sharding = builder
            self._sharding_rows_count = len(resolved_rows)

        if background:
            return builder.start(
                resolved_rows,
                generation=target_generation,
                input_watermark=watermark,
                resume=resume,
            )
        return builder.build(
            resolved_rows,
            generation=target_generation,
            input_watermark=watermark,
            resume=resume,
        )

    @property
    def sharded_reader(self) -> ShardReader:
        with self._sharding_lock:
            if self._sharding_reader is None:
                self._sharding_reader = ShardReader(self.sharding_root)
            return self._sharding_reader

    def sharding_status(self) -> dict[str, Any]:
        with self._sharding_lock:
            builder = self._sharding
            reader = self._sharding_reader
            builder_status = builder.status() if builder is not None else None
        if reader is not None:
            coverage = reader.coverage()
        else:
            coverage = {
                "state": "not_ready",
                "missing_shards": ["manifest"],
                "not_ready_count": 0,
                "timeout_count": 0,
                "complete_shard_count": 0,
                "status": "not_ready",
                "fallback_used": False,
            }
        if builder_status is None:
            return {
                "status": "not_ready",
                "state": "not_ready",
                "reason": "not_started",
                "coverage": coverage,
            }
        out = dict(builder_status)
        out["coverage"] = coverage
        return out

    def read_sharded_entries(self, prefix: str | None = None) -> dict[str, Any]:
        """Production reader entry (HTM1 consumption point).

        Lazily starts a background ``resume=True`` build when no builder exists,
        then returns ``ShardReader.read_all()`` shaped results.  It never falls
        back to ``tree.entries``; incomplete/half/timeout/corrupt manifests are
        reported with the reader's five values.
        """

        with self._sharding_lock:
            started = self._sharding is not None
        if not started:
            status = self.start_sharded_baseline(resume=True)
            if str(status.get("status")) == "not_ready" and not status.get("coverage"):
                reason = str(status.get("reason") or "not_ready")
                return {
                    "items": [],
                    "coverage": {
                        "state": "partial",
                        "missing_shards": ["manifest"],
                        "not_ready_count": 0,
                        "timeout_count": 0,
                        "complete_shard_count": 0,
                    },
                    "status": "not_ready",
                    "reason": reason,
                    "fallback_used": False,
                }
        result = self.sharded_reader.read_all()
        if prefix is None:
            return result
        items = result.get("items")
        filtered = [
            item
            for item in (items or [])
            if isinstance(item, Mapping)
            and str(item.get("path") or "").startswith(prefix)
        ]
        filtered_result = dict(result)
        filtered_result["items"] = filtered
        return filtered_result

    def _close_sharding(self) -> None:
        with self._sharding_lock:
            builder = self._sharding
            reader = self._sharding_reader
            self._sharding = None
            self._sharding_reader = None
        if builder is not None:
            try:
                builder.cancel()
            except Exception:
                pass
            try:
                builder.close()
            except Exception:
                pass
        if reader is not None:
            try:
                reader.close()
            except Exception:
                pass

    # ------------------------------------------------------ C-AD-14 reconcile
    def reconcile_walk(
        self,
        *,
        cancel: Any = None,
        slice_files: int = 20_000,
        slice_bytes: int = 64 * 1024 * 1024,
        slice_wall_s: float = 20.0,
        preempt_files: int = 64,
        preempt_bytes: int = 4 * 1024 * 1024,
        preempt_wall_s: float = 1.0,
        round_wall_s: float = 300.0,
        cursor_path: str | None = None,
        resume: bool = True,
    ) -> dict[str, Any]:
        """Bounded, preemptible reconciliation walk over the anchor store.

        Read-only wiring for C-AD-14: it never writes state, never opens a write
        transaction and never touches freshness / lock / ``status()`` semantics.
        The source is ``storage.iter_oids_interruptible`` when the storage
        adapter exposes it, else ``storage.all_oids``, else the read-only tree
        entries.  Slices end on the first of files / bytes / wall budget; the
        cancel token is checked at every preempt point (first of
        ``preempt_files`` / ``preempt_bytes`` / ``preempt_wall_s``).

        B-REC-01 adds an optional *round* budget (``round_wall_s``) and a
        resumable cursor sidecar (``cursor_path``; never written when omitted):

        * round budget exceeded -> ``budget_exhausted=True``,
          ``stop_reason="BUDGET_EXHAUSTED"``, ``coverage="partial"``,
          ``paused=True`` and an ``undecided_ranges`` entry from the last key.
        * cancel -> same partial/paused/undecided shape (reason ``preempted``).
        * fully drained source -> ``coverage="complete"``, ``paused=False``,
          ``undecided_ranges=[]``.  Uncovered ranges never report complete.
        * with ``cursor_path`` the cursor (``cui.reconcile.cursor/1``) is written
          atomically (tmp -> flush -> fsync -> ``os.replace``) and
          ``cursor_fsynced=True``; ``resume=True`` continues strictly after the
          persisted ``last_key`` of a ``PAUSED`` cursor and reports it as
          ``resume_from``.  The data store stays read-only.
        """

        import json as _json

        slice_files = max(1, int(slice_files))
        slice_bytes = max(0, int(slice_bytes))
        slice_wall_s = max(0.0, float(slice_wall_s))
        preempt_files = max(1, int(preempt_files))
        preempt_bytes = max(1, int(preempt_bytes))
        preempt_wall_s = max(0.0, float(preempt_wall_s))
        round_wall_s = max(0.0, float(round_wall_s))

        cursor_schema = "cui.reconcile.cursor/1"

        def _load_resume_key() -> str | None:
            if not resume or not cursor_path:
                return None
            try:
                with open(os.fspath(cursor_path), "r", encoding="utf-8") as fh:
                    data = _json.load(fh)
            except Exception:
                return None
            if not isinstance(data, Mapping) or data.get("schema") != cursor_schema:
                return None
            if str(data.get("state") or "") != "PAUSED":
                return None
            key = data.get("last_key")
            if not isinstance(key, str) or not key:
                return None
            return key

        def _write_cursor(payload: Mapping[str, Any]) -> bool:
            if not cursor_path:
                return False
            target = os.path.abspath(os.fspath(cursor_path))
            directory = os.path.dirname(target) or "."
            tmp = target + ".tmp"
            try:
                os.makedirs(directory, exist_ok=True)
                with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
                    fh.write(
                        _json.dumps(
                            dict(payload), ensure_ascii=False, sort_keys=True
                        )
                    )
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(tmp, target)
            except Exception:
                try:
                    if os.path.exists(tmp):
                        os.remove(tmp)
                except Exception:
                    pass
                return False
            try:
                dir_fd: int | None = os.open(directory, os.O_RDONLY)
            except Exception:
                dir_fd = None
            if dir_fd is not None:
                try:
                    os.fsync(dir_fd)
                except Exception:
                    pass
                finally:
                    try:
                        os.close(dir_fd)
                    except Exception:
                        pass
            return True

        resume_key = _load_resume_key()

        def _size_for(oid: str) -> int:
            cas_stat = getattr(self._cas, "stat", None)
            if callable(cas_stat):
                try:
                    return int(getattr(cas_stat(oid), "size_stored", 0) or 0)
                except Exception:
                    pass
            stat_blob = getattr(self._storage, "stat_blob", None)
            if callable(stat_blob):
                try:
                    return int(getattr(stat_blob(oid), "size_stored", 0) or 0)
                except Exception:
                    return 0
            return 0

        interruptible = getattr(self._storage, "iter_oids_interruptible", None)
        if callable(interruptible):
            source = "storage.iter_oids_interruptible"
            raw = interruptible(cancel=cancel)
        else:
            all_oids = getattr(self._storage, "all_oids", None)
            if callable(all_oids):
                source = "storage.all_oids"
                raw = ((oid, _size_for(oid)) for oid in all_oids())
            else:
                source = "tree.entries"
                root = getattr(self._publisher, "root_ref", None)
                raw = (
                    (path, int(entry.get("size") or 0))
                    for path, entry in self._tree.entries(root, None).items()
                )

        def _pairs() -> Iterator[tuple[str, int]]:
            for item in raw:
                if isinstance(item, (tuple, list)) and len(item) == 2:
                    yield str(item[0]), int(item[1] or 0)
                else:
                    key = str(item)
                    yield key, _size_for(key)

        iterator: Iterator[tuple[str, int]] = _pairs()
        if resume_key is not None:
            # Source is key-ordered, so resuming strictly after ``last_key``
            # redoes zero slices (B-REC-01: same shard redo <= 1).
            iterator = (pair for pair in iterator if pair[0] > resume_key)
        started = time.monotonic()
        slices = 0
        files = 0
        total_bytes = 0
        preempt_checks = 0
        preempted = False
        exhausted = False
        budget_exhausted = False
        last_key: str | None = None
        slice_walls_ms: list[float] = []
        slice_files_seen: list[int] = []
        slice_bytes_seen: list[int] = []

        while not preempted and not exhausted and not budget_exhausted:
            slice_started = time.monotonic()
            last_check = slice_started
            s_files = 0
            s_bytes = 0
            f_since_check = 0
            b_since_check = 0

            preempt_checks += 1
            if _cancel_requested(cancel):
                preempted = True
                break
            if round_wall_s > 0 and (time.monotonic() - started) >= round_wall_s:
                budget_exhausted = True
                break

            while True:
                if round_wall_s > 0 and (time.monotonic() - started) >= round_wall_s:
                    budget_exhausted = True
                    break
                try:
                    _key, size = next(iterator)
                except StopIteration:
                    exhausted = True
                    break
                last_key = _key if isinstance(_key, str) else str(_key)
                files += 1
                total_bytes += size
                s_files += 1
                s_bytes += size
                f_since_check += 1
                b_since_check += size
                now = time.monotonic()

                if (
                    f_since_check >= preempt_files
                    or b_since_check >= preempt_bytes
                    or (now - last_check) >= preempt_wall_s
                ):
                    preempt_checks += 1
                    f_since_check = 0
                    b_since_check = 0
                    last_check = now
                    if _cancel_requested(cancel):
                        preempted = True
                        break

                if (
                    s_files >= slice_files
                    or (slice_bytes > 0 and s_bytes >= slice_bytes)
                    or (slice_wall_s > 0 and (now - slice_started) >= slice_wall_s)
                ):
                    break

            if s_files > 0:
                slices += 1
                slice_walls_ms.append(
                    round((time.monotonic() - slice_started) * 1000.0, 3)
                )
                slice_files_seen.append(s_files)
                slice_bytes_seen.append(s_bytes)

        if not preempted and not budget_exhausted and _cancel_requested(cancel):
            preempted = True
        wall_ms = round((time.monotonic() - started) * 1000.0, 3)
        complete = bool(exhausted) and not preempted and not budget_exhausted
        coverage = "complete" if complete else "partial"
        paused = not complete
        undecided_ranges: list[dict[str, Any]] = []
        if not complete:
            undecided_reason = "BUDGET_EXHAUSTED" if budget_exhausted else "preempted"
            undecided_ranges = [{"from": last_key, "reason": undecided_reason}]
        cursor = {
            "schema": cursor_schema,
            "last_key": last_key,
            "slice_index": slices,
            "files": files,
            "bytes": total_bytes,
            "coverage": coverage,
            "undecided_ranges": undecided_ranges,
            "state": "PAUSED" if paused else "IDLE",
            "ts": round(time.time(), 3),
        }
        cursor_fsynced = _write_cursor(cursor)
        stop_reason = "preempted" if preempted else "completed"
        if budget_exhausted:
            stop_reason = "BUDGET_EXHAUSTED"
        return {
            "slices": slices,
            "files": files,
            "bytes": total_bytes,
            "wall_ms": wall_ms,
            "preempted": preempted,
            "stop_reason": stop_reason,
            "slice_walls_ms": slice_walls_ms,
            "slice_files": slice_files_seen,
            "slice_bytes": slice_bytes_seen,
            "preempt_checks": preempt_checks,
            "source": source,
            "budget_exhausted": budget_exhausted,
            "coverage": coverage,
            "undecided_ranges": undecided_ranges,
            "paused": paused,
            "resume_from": resume_key,
            "cursor": cursor,
            "cursor_fsynced": cursor_fsynced,
            "round_wall_s": round_wall_s,
            "q_effect_advanced": False,
        }

    def status(self) -> dict[str, Any]:
        root = self._publisher.root_ref
        view = self.readiness()
        return {
            "v": CORE_VERSION,
            "state": self._state,
            "last_seq": self._publisher.seq,
            "last_root": root.root_hash if root is not None else None,
            "last_coverage": self._publisher.coverage,
            "manifest_status": view["manifest_status"],
            "not_ready": view["not_ready"],
            "ready_for_readers": view["ready_for_readers"],
            "root_pointer": {
                "rollback": getattr(self, "_root_pointer_rollback", None),
                "stale": getattr(self, "_root_pointer_stale", None),
            },
            "generation": self._publisher.generation,
            "q_event": self._wm.q_event,
            "q_write": self._wm.q_write,
            "q_effect": self._wm.q_effect,
            "sources": dict(self._wm.sources),
            "dirty": sorted(self._dirty),
            "capabilities": len(self._capabilities),
            "revert_enabled": (
                self._state == "ready" and root is not None and not self.write_locked
            ),
            "reasons": list(self._reasons),
            "journal": self._journal.recovery.to_dict(),
            "watermarks": self._wm.to_dict(),
            "read_only": self._read_only,
            "write_locked": self.write_locked,
            "lock": self.lock_status(),
            "in_flight": self.current_op,
            "recovery_in_progress": self.recovery_in_progress,
            "freshness_state": self._freshness.state,
            "freshness": self._freshness.snapshot(),
            "sharding_started": self._sharding is not None,
        }

    def runtime_status(self) -> RuntimeStatus:
        root = self._publisher.root_ref
        return RuntimeStatus(
            state=self._state,
            last_seq=self._publisher.seq,
            last_root=root.root_hash if root is not None else None,
            q_event=self._wm.q_event,
            q_write=self._wm.q_write,
            q_effect=self._wm.q_effect,
            last_coverage=self._publisher.coverage,
            revert_enabled=self._state == "ready" and root is not None,
            reasons=tuple(self._reasons),
        )

    # ---------------------------------------------------------------- helpers
    def _safe_governance(self, method: str, *args: Any) -> None:
        if self._governance is None:
            return
        fn = getattr(self._governance, method, None)
        if not callable(fn):
            return
        try:
            fn(*args)
        except Exception:
            return

    def _safe_telemetry(self, name: str, fields: Mapping[str, Any], trace_id: str) -> None:
        if self._telemetry is None:
            return
        try:
            self._telemetry.event(name, dict(fields), trace_id=trace_id or "")
        except Exception:
            return
