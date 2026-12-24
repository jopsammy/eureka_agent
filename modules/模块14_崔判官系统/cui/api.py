"""Composition root: assembles ``cui.core`` + ``cui.root`` + adapters.

Only composition roots (``cui.api`` / ``cui.cli`` / ``cui.compat``) may import
both core and adapters.  Core never imports this module and adapters never
import core.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import uuid
from contextlib import nullcontext
from datetime import datetime, timezone
from typing import Any, Mapping, Sequence

from .adapters.fs.cas import FsCas
from .adapters.fs.storage import FsStorage
from .adapters.memory.cas import MemoryCas
from .adapters.memory.storage import MemoryStorage
from .adapters.sqlite.storage import SqliteStorage
from .adapters.test.governance import NullGovernance
from .adapters.test.telemetry import NullTelemetry
from .clock import SystemClock
from .constants import CONTROL_VERSION, CONTROL_VERSION_1_1, UNDO_VERSION
from .lock import WriteLock
from .core.runtime import WorkspaceRuntime
from .errors import CuiError
from .session_leg import UnwiredSessionLegExecutor
from .root import RootTree
from .timeline import MemoryTimelineStore, TimelineService, create_timeline
from .types import HostEvent, RootRef, ScopePolicy, SettingsView

FIVE_TIMEPOINTS = ("tp1", "tp2", "tp3", "tp4", "tp5")
DEFAULT_THETA = {"density": 0.0625, "explore_budget": 0.0, "risk_gain": 1.0}
UNDO_PLAN_VERSION = "eureka.undo.plan/1"
UNDO_RECEIPT_VERSION = "eureka.undo.receipt/1"
RECOVERY_PLAN_VERSION = "eureka.recovery.plan/1"
EXECUTION_REQUEST_VERSION = "cui.undo.request/1"
EXECUTION_RESULT_VERSION = "cui.undo.execution/1"
BLOCKED_VERSION = "eureka.undo.blocked/1"
RESTORE_INTENT_VERSION = "eureka.restore.intent/1"
RESTORE_RECEIPT_VERSION = "eureka.restore.receipt/1"
DEFAULT_RETENTION = {
    "emission_interval_s": 60,
    "horizon_days": 90,
    "keep_last_n_roots": 256,
    "keep_versions_per_path": 7,
    "compression_codec": "zstd-9",
}


def _project_hash(workspace: str) -> str:
    return hashlib.sha256(os.path.realpath(workspace).encode("utf-8")).hexdigest()[:16]


def _default_data_dir(workspace: str) -> str:
    override = os.environ.get("EUREKA_CUI_DATA_DIR")
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if override:
        base = override
    elif user_data:
        base = os.path.join(os.path.abspath(os.path.expanduser(user_data)), "cui")
    elif os.name == "nt":
        base = os.path.join(
            os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "eureka", "cui"
        )
    else:
        # posix：$XDG_DATA_HOME > ~/.local/share（XDG 基础目录规范回退）
        xdg_data = (os.environ.get("XDG_DATA_HOME") or "").strip()
        data_root = xdg_data or os.path.join(os.path.expanduser("~"), ".local", "share")
        base = os.path.join(data_root, "eureka", "cui")
    return os.path.join(base, _project_hash(workspace))


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


class LocalHost:
    """Minimal generic HostPort for local/CLI composition."""

    def __init__(self, workspace: str, *, workspace_id: str | None = None) -> None:
        self._workspace = os.path.abspath(workspace)
        self._workspace_id = workspace_id or _project_hash(self._workspace)

    def workspace_id(self) -> str:
        return self._workspace_id

    def workspace_root(self) -> str:
        return self._workspace

    def scope_policy(self) -> ScopePolicy:
        return ScopePolicy()

    def capabilities(self, event: HostEvent | None = None) -> Mapping[str, str]:
        return {}

    def trigger_id(self, event: HostEvent) -> str | None:
        payload = event.payload if isinstance(event.payload, Mapping) else {}
        value = payload.get("trigger_id") or payload.get("trigger")
        if value:
            return str(value)
        return event.event_type or None

    def attribution(self, event: HostEvent) -> str:
        return str(event.attribution or "unknown")

    def session_workspace(self, session_id: str) -> str | None:
        return self._workspace


class LocalSettings:
    """Persistent ``SettingsPort`` backed by ``<data-dir>/settings.json``."""

    _KNOWN = {
        "schema_version",
        "rpo_preset",
        "D_hours",
        "theta",
        "five_timepoints",
        "coverage_display",
        "clamp_log",
        "updated_ts",
        "retention_policy",
    }

    def __init__(self, data_dir: str | None = None) -> None:
        self._path = os.path.join(os.path.abspath(data_dir), "settings.json") if data_dir else None
        self._state: dict[str, Any] = {
            "schema_version": CONTROL_VERSION,
            "rpo_preset": "standard",
            "D_hours": 4.0,
            "theta": dict(DEFAULT_THETA),
            "five_timepoints": list(FIVE_TIMEPOINTS),
            "coverage_display": "partial",
            "clamp_log": [],
            "updated_ts": _now_iso(),
            "retention_policy": dict(DEFAULT_RETENTION),
        }
        self._load()

    def _load(self) -> None:
        if not self._path or not os.path.isfile(self._path):
            return
        try:
            with open(self._path, "r", encoding="utf-8") as handle:
                loaded = json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            raise CuiError("CUI-E-200", f"settings read failed: {exc}", field="settings") from exc
        if not isinstance(loaded, Mapping):
            raise CuiError("CUI-E-108", "settings file must be an object", field="settings")
        for key, value in loaded.items():
            if key in self._KNOWN:
                self._state[key] = value

    def _persist(self) -> None:
        if not self._path:
            return
        directory = os.path.dirname(self._path)
        os.makedirs(directory, exist_ok=True)
        temp = os.path.join(directory, "settings.tmp." + uuid.uuid4().hex)
        body = json.dumps(self._state, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        try:
            with open(temp, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(body)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self._path)
        except OSError as exc:
            raise CuiError("CUI-E-205", f"settings write failed: {exc}", field="settings") from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass

    def get_settings(self) -> SettingsView:
        theta = self._state.get("theta") or dict(DEFAULT_THETA)
        return SettingsView(
            schema_version=str(self._state.get("schema_version", CONTROL_VERSION)),
            rpo_preset=str(self._state.get("rpo_preset", "standard")),
            D_hours=float(self._state.get("D_hours", 4.0)),
            theta={str(key): float(value) for key, value in dict(theta).items()},
            five_timepoints=tuple(str(item) for item in self._state.get("five_timepoints", FIVE_TIMEPOINTS)),
            coverage_display=str(self._state.get("coverage_display", "partial")),
            clamp_log=tuple(
                dict(item) for item in self._state.get("clamp_log", ()) if isinstance(item, Mapping)
            ),
            updated_ts=str(self._state.get("updated_ts", _now_iso())),
            retention_policy=dict(self._state.get("retention_policy", DEFAULT_RETENTION)),
        )

    def put_settings(self, request: Mapping[str, Any]) -> SettingsView:
        unknown = sorted(set(request) - self._KNOWN)
        if unknown:
            raise CuiError(
                "CUI-E-100",
                "unknown settings keys",
                field="settings",
                details={"unknown": unknown},
            )
        for key, value in request.items():
            if key == "theta":
                theta = dict(self._state.get("theta") or {})
                theta.update({str(k): float(v) for k, v in dict(value).items()})
                self._state["theta"] = theta
            elif key == "five_timepoints":
                self._state[key] = [str(item) for item in value]
            elif key == "retention_policy":
                policy = dict(self._state.get("retention_policy") or {})
                policy.update(dict(value))
                self._state[key] = policy
            elif key == "clamp_log":
                self._state[key] = [dict(item) for item in value if isinstance(item, Mapping)]
            else:
                self._state[key] = value
        self._state["updated_ts"] = _now_iso()
        self._persist()
        return self.get_settings()

    def mandatory_checkpoints(self) -> frozenset[str]:
        return frozenset(str(item) for item in self._state.get("five_timepoints", FIVE_TIMEPOINTS))


class LocalFs:
    """Minimal ``FsPort`` confined to the workspace root."""

    def __init__(self, workspace: str) -> None:
        self._workspace = os.path.realpath(os.path.abspath(workspace))

    def _resolve(self, path: str) -> tuple[str, str]:
        text = str(path).replace("\\", "/")
        while text.startswith("./"):
            text = text[2:]
        if not text or text.startswith("/") or re.match(r"^[A-Za-z]:", text):
            raise CuiError("CUI-E-101", "path is outside the worktree", field="path")
        parts = [item for item in text.split("/") if item not in ("", ".")]
        if any(item == ".." for item in parts):
            raise CuiError("CUI-E-102", "path traversal is rejected", field="path")
        if any(":" in item for item in parts):
            raise CuiError("CUI-E-105", "ADS path is rejected", field="path")
        absolute = os.path.realpath(os.path.join(self._workspace, *parts))
        if absolute != self._workspace and not absolute.startswith(self._workspace + os.sep):
            raise CuiError("CUI-E-101", "path escapes the worktree", field="path")
        return absolute, "/".join(parts)

    @staticmethod
    def _hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _current_hash(self, absolute: str) -> str | None:
        if not os.path.isfile(absolute):
            return None
        with open(absolute, "rb") as handle:
            return self._hash(handle.read())

    def normalize(self, path: str, *, workspace: str) -> Any:
        del workspace
        _absolute, relative = self._resolve(path)
        return {"rel": relative, "abs": os.path.join(self._workspace, *relative.split("/")), "in_scope": True, "reason": ""}

    def stat(self, path: str) -> Any:
        absolute, relative = self._resolve(path)
        if not os.path.isfile(absolute):
            return {"path": relative, "exists": False}
        with open(absolute, "rb") as handle:
            data = handle.read()
        digest = self._hash(data)
        return {
            "path": relative,
            "exists": True,
            "content_oid": digest,
            "sha256": digest,
            "size": len(data),
        }

    def read(self, path: str, *, max_bytes: int, deadline_ms: int) -> bytes:
        del deadline_ms
        absolute, _relative = self._resolve(path)
        try:
            with open(absolute, "rb") as handle:
                data = handle.read(max_bytes + 1)
        except OSError as exc:
            raise CuiError("CUI-E-200", f"file read failed: {exc}", field="path") from exc
        if len(data) > max_bytes:
            raise CuiError("CUI-E-204", "file exceeds max_bytes", field="path")
        return data

    def write_atomic(self, path: str, data: bytes, *, expected_pre_hash: str | None) -> Any:
        absolute, relative = self._resolve(path)
        if expected_pre_hash is not None:
            current = self._current_hash(absolute)
            expected = expected_pre_hash[7:] if expected_pre_hash.startswith("sha256:") else expected_pre_hash
            if current != expected:
                raise CuiError("CUI-E-205", "pre-image hash guard mismatch", field="path")
        directory = os.path.dirname(absolute)
        os.makedirs(directory, exist_ok=True)
        temp = os.path.join(directory, ".cui.tmp." + uuid.uuid4().hex)
        try:
            with open(temp, "wb") as handle:
                handle.write(bytes(data))
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, absolute)
            self.fsync_dir(directory)
        except OSError as exc:
            raise CuiError("CUI-E-205", f"atomic write failed: {exc}", field="path") from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass
        return {"path": relative, "bytes": len(data), "fsynced": True, "dir_fsynced": True}

    def unlink(self, path: str, *, expected_pre_hash: str) -> None:
        absolute, _relative = self._resolve(path)
        if expected_pre_hash:
            current = self._current_hash(absolute)
            expected = expected_pre_hash[7:] if expected_pre_hash.startswith("sha256:") else expected_pre_hash
            if current != expected:
                raise CuiError("CUI-E-205", "pre-image hash guard mismatch", field="path")
        try:
            os.unlink(absolute)
        except OSError as exc:
            raise CuiError("CUI-E-200", f"unlink failed: {exc}", field="path") from exc

    def list_dir(self, path: str, *, max_entries: int) -> Any:
        absolute, relative = self._resolve(path)
        try:
            names = sorted(os.listdir(absolute))
        except OSError as exc:
            raise CuiError("CUI-E-200", f"list_dir failed: {exc}", field="path") from exc
        for name in names[:max_entries]:
            yield {"path": (relative + "/" + name).strip("/"), "name": name}

    def fsync_dir(self, path: str) -> bool:
        if os.name == "nt":
            return False
        try:
            handle = os.open(path, os.O_RDONLY)
        except OSError:
            return False
        try:
            os.fsync(handle)
            return True
        except OSError:
            return False
        finally:
            os.close(handle)


class _NormalizedTree:
    """Translate ``RootTree.apply``'s ``RootRef`` payload into plain values.

    ``CheckpointPublisher`` reads ``root_hash``/``root_oid`` from a mapping and
    stringifies whatever it finds under ``root``; the real ``RootTree`` returns
    a ``RootRef`` object there.  This thin composition-root adapter keeps the
    core contract intact without editing core or root.
    """

    def __init__(self, tree: Any) -> None:
        self._tree = tree

    def apply(self, base: Any, deltas: Any) -> Any:
        result = self._tree.apply(base, deltas)
        if isinstance(result, Mapping):
            root = result.get("root_ref") or result.get("root")
            if isinstance(root, RootRef):
                return {
                    "root_hash": root.root_hash,
                    "root_oid": root.root_oid,
                    "generation": root.generation,
                    "manifest_oid": root.shard_manifest_oid or root.root_oid,
                    "total_entry_count": root.total_entry_count,
                    "total_bytes": root.total_bytes,
                }
        return result

    def __getattr__(self, name: str) -> Any:
        return getattr(self._tree, name)


class CuiRuntime:
    """Bundle returned by :func:`create_runtime`."""

    def __init__(
        self,
        runtime: WorkspaceRuntime,
        *,
        tree: Any,
        cas: Any,
        storage: Any,
        settings: Any,
        timeline_store: MemoryTimelineStore,
        timeline: TimelineService,
        clock: Any,
        host: Any,
        fs: Any,
        data_dir: str | None,
        workspace: str,
        backend: str,
    ) -> None:
        self.runtime = runtime
        self.tree = tree
        self.cas = cas
        self.storage = storage
        self.settings = settings
        self.timeline_store = timeline_store
        self.timeline = timeline
        self.clock = clock
        self.host = host
        self.fs = fs
        self.data_dir = data_dir
        self.workspace = workspace
        self.backend = backend

    def __getattr__(self, name: str) -> Any:
        return getattr(self.runtime, name)

    def _restore_publisher(self) -> None:
        reader = getattr(self.storage, "read_checkpoints", None)
        if not callable(reader):
            return
        records = list(reader())
        if not records:
            self._restore_publisher_from_journal()
            return
        publisher = self.runtime.publisher
        try:
            latest = max(records, key=lambda item: int(item.get("seq", 0)))
        except (TypeError, ValueError) as exc:
            raise CuiError("CUI-E-300", f"checkpoint registry is corrupt: {exc}", field="seq") from exc
        root = latest.get("root")
        if not root:
            # G-6: the newest registry record exists but lost its root/manifest
            # identity.  Do not seed an incomplete record into the publisher.
            # Check the ROOT pointer first (fail-closed on tamper), then try to
            # rebuild the head from the journal; if that also fails while a ROOT
            # survives, fail closed as an explicit UNKNOWN.  Only a fresh
            # workspace with no ROOT stays silent.
            self._check_root_pointer(records, latest)
            self._restore_publisher_from_journal()
            if publisher.root_ref is None:
                try:
                    raw_root = self.storage.read_root()
                except Exception:
                    raw_root = b""
                if raw_root is not None:
                    self.runtime._root_pointer_stale = "checkpoint_registry_unresolved"
            return
        try:
            for record in records:
                seq = int(record.get("seq", 0))
                if seq > 0:
                    publisher._by_seq[seq] = dict(record)
        except (TypeError, ValueError) as exc:
            raise CuiError("CUI-E-300", f"checkpoint registry is corrupt: {exc}", field="seq") from exc
        publisher.load_records(records)
        try:
            publisher.load_journal(list(self.storage.replay_journal(0)))
        except Exception:
            pass
        try:
            publisher.load_journal(self.runtime.journal.records)
        except Exception:
            pass
        manifest = latest.get("manifest_oid") or root
        # PRE-F1: ROOT must be the digest of a known checkpoint; a flipped or
        # foreign pointer is fail-closed.  A pointer that only resolves to an
        # older checkpoint (ROOT.prev fallback) is recoverable data and keeps
        # the existing ready path (f38 FC27-E); it is exposed as the
        # ``_root_pointer_rollback`` diagnostic rather than a hard failure.
        self._check_root_pointer(records, latest)
        # PRE-F3: a ghost root in the registry must not be published as ready.
        self._require_root_resolvable(str(manifest), root=str(root), source="registry")
        publisher._root_ref = RootRef(root_hash=str(root), root_oid=str(manifest))
        publisher._seq = int(latest.get("seq", 0))
        publisher._generation = int(latest.get("generation", publisher._seq) or publisher._seq)
        publisher._coverage = str(latest.get("coverage", "partial"))
        publisher._manifest_oid = str(manifest)
        publisher._branch_id = str(latest.get("branch_id") or "main")

    @staticmethod
    def _checkpoint_digest(record: Mapping[str, Any]) -> bytes | None:
        digest = record.get("digest")
        if digest:
            text = str(digest)
            if text.startswith("sha256:"):
                text = text.split(":", 1)[1]
            try:
                raw = bytes.fromhex(text)
            except ValueError:
                raw = b""
            if len(raw) == 32:
                return raw
        try:
            from .core.journal import canonical_json

            payload = {key: value for key, value in record.items() if key != "digest"}
            return hashlib.sha256(canonical_json(payload)).digest()
        except Exception:
            return None

    def _check_root_pointer(
        self, records: Sequence[Mapping[str, Any]], latest: Mapping[str, Any]
    ) -> None:
        try:
            raw_root = self.storage.read_root()
        except Exception:
            return
        if raw_root is None:
            return
        raw_root = bytes(raw_root)
        if len(raw_root) != 32:
            return
        expected: set[bytes] = set()
        for record in records:
            digest = self._checkpoint_digest(record)
            if digest is not None:
                expected.add(digest)
        if not expected:
            return
        if raw_root not in expected:
            raise CuiError(
                "CUI-E-213",
                "ROOT pointer does not match any checkpoint digest",
                field="root",
                details={
                    "root_hex": raw_root.hex()[:16],
                    "records": len(records),
                },
            )
        latest_digest = self._checkpoint_digest(latest)
        if latest_digest is not None and raw_root != latest_digest:
            # ROOT fell back to an older generation (e.g. ROOT.prev after a
            # simulated crash).  The registry still carries the latest head, so
            # this is a recoverable stale pointer, not a tamper signal; keep the
            # existing ready path and only expose it as a diagnostic.
            self.runtime._root_pointer_rollback = "older_checkpoint"

    def _require_root_resolvable(self, manifest: str, *, root: str, source: str) -> None:
        """Fail-closed check that a checkpoint root is present in CAS (PRE-F3)."""

        stat = getattr(self.cas, "stat", None)
        if not callable(stat):
            return
        saw_miss = False
        for candidate in (manifest, root):
            if not candidate:
                continue
            try:
                stat(candidate)
                return
            except CuiError as exc:
                if exc.code == "CUI-E-202":
                    saw_miss = True
                    continue
                raise CuiError(
                    "CUI-E-304",
                    f"checkpoint root is not resolvable ({source}): {exc.code}",
                    field="root",
                    details={"root": str(root), "manifest_oid": str(manifest),
                             "code": exc.code, "source": source},
                ) from exc
            except Exception:
                # Unknown port error: never fake a hard failure for test doubles.
                return
        if saw_miss:
            raise CuiError(
                "CUI-E-304",
                f"checkpoint root is not resolvable in CAS ({source})",
                field="root",
                details={"root": str(root), "manifest_oid": str(manifest), "source": source},
            )

    def _restore_publisher_from_journal(self) -> None:
        """Rebuild the head from journal ``reverse_delta`` identity (PRE-F3).

        Only an explicit ``checkpoint_root``/``checkpoint_seq`` pair is trusted.
        No checkpoint identity at all means a fresh workspace (nothing to
        restore); identity present but unresolvable is an explicit UNKNOWN,
        never a silent seq=0 restart.
        """

        replay = getattr(self.storage, "replay_journal", None)
        if not callable(replay):
            return
        try:
            frames = list(replay(0))
        except Exception:
            self.runtime._root_pointer_stale = "checkpoint_registry_unresolved"
            return
        head: Mapping[str, Any] | None = None
        for frame in frames:
            if str(frame.get("kind") or "") != "reverse_delta":
                continue
            if frame.get("checkpoint_seq") is None or not frame.get("checkpoint_root"):
                continue
            try:
                seq = int(frame.get("checkpoint_seq"))
            except (TypeError, ValueError):
                continue
            if head is None or seq >= int(head.get("checkpoint_seq", 0) or 0):
                head = frame
        if head is None:
            # G-2/PRE-F3: registry and journal carry no checkpoint identity.  A
            # fresh workspace has no ROOT either; a surviving ROOT (even an
            # invalid 32-byte-adjacent pointer) is evidence that checkpoints
            # existed, so fail closed as an explicit UNKNOWN -- never a silent
            # ready with seq=0.
            try:
                raw_root = self.storage.read_root()
            except Exception:
                self.runtime._root_pointer_stale = "checkpoint_registry_unresolved"
                return
            if raw_root is not None:
                self.runtime._root_pointer_stale = "checkpoint_registry_unresolved"
            return
        root = str(head.get("checkpoint_root"))
        manifest = (
            head.get("checkpoint_manifest_oid")
            or head.get("manifest_oid")
            or root
        )
        self._require_root_resolvable(str(manifest), root=root, source="journal")
        publisher = self.runtime.publisher
        seq = int(head.get("checkpoint_seq"))
        coverage = str(head.get("checkpoint_coverage") or "partial")
        if coverage not in ("complete", "partial", "undecidable"):
            coverage = "partial"
        record = {
            "v": "cui.core/1.0.0",
            "kind": "checkpoint",
            "seq": seq,
            "root": root,
            "manifest_oid": str(manifest),
            "coverage": coverage,
            "generation": seq,
            "branch_id": "main",
            "parents": [],
            "trigger": "",
        }
        publisher._root_ref = RootRef(root_hash=root, root_oid=str(manifest))
        publisher._seq = seq
        publisher._generation = seq
        publisher._coverage = coverage
        publisher._manifest_oid = str(manifest)
        publisher._branch_id = "main"
        publisher._by_seq[seq] = dict(record)
        publisher.load_records([record])

    def attach(self) -> dict[str, Any]:
        self._restore_publisher()
        return self.runtime.attach()

    def close(self) -> None:
        self.runtime.close()


def _journal_safe(value: Any) -> Any:
    """Canonical JSON forbids floats; keep evidence as strings."""

    if isinstance(value, float):
        return str(value)
    if isinstance(value, Mapping):
        return {str(key): _journal_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_journal_safe(item) for item in value]
    return value


def _request_id(value: Mapping[str, Any]) -> str:
    return str(value.get("request_id") or f"req-{uuid.uuid4().hex}")


def _session_id(value: Mapping[str, Any]) -> str | None:
    session = value.get("session_id")
    return str(session) if session else None


def _plan_and_meta(request: Mapping[str, Any]) -> tuple[Mapping[str, Any] | None, dict[str, Any]]:
    """Extract a compiled plan + P2a-owned metadata from an execution request.

    F38 no longer parses ``UndoIntent`` fields (P0-4): it only sees a plan.
    """

    if not isinstance(request, Mapping):
        return None, {}
    profile = str(request.get("profile") or "")
    if isinstance(request.get("plan"), Mapping):
        plan = request["plan"]
        meta = {
            "request_intent_key": request.get("request_intent_key"),
            "undo_key": request.get("undo_key"),
            "capability_key": request.get("capability_key"),
            "cognitive": dict(request.get("cognitive") or {}),
            "undecidable": list(request.get("undecidable") or ()),
            "session_ops": [dict(op) for op in (request.get("session_ops") or ())],
            "receipt_id": request.get("receipt_id"),
            "priority": request.get("priority") or plan.get("priority"),
            "profile": profile,
        }
        return plan, meta
    # A bare plan carries no keys; P2a should use ``to_execution_request``.
    if request.get("v") in (UNDO_PLAN_VERSION, RECOVERY_PLAN_VERSION):
        return request, {
            "request_intent_key": request.get("request_intent_key"),
            "undo_key": request.get("undo_key"),
            "capability_key": request.get("capability_key"),
            "cognitive": dict(request.get("cognitive") or {}),
            "undecidable": list(request.get("undecidable") or ()),
            "session_ops": [dict(op) for op in (request.get("session_ops") or ())],
            "receipt_id": request.get("receipt_id"),
            "priority": request.get("priority"),
            "profile": (
                "recovery" if request.get("v") == RECOVERY_PLAN_VERSION else "undo"
            ),
        }
    return None, {}


def _plan_legs_violation(plan: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return leg violations for a compiled plan, or ``None`` when valid.

    T2-R6 P1: F38 executes only compiled plans (P0-4).  A plan whose legs do
    not exactly cover ``R ∪ D(R)`` (or whose legs intersect) is malformed; it
    must be blocked at the entry instead of silently falling back to the
    artifact leg (which would revert an undeclared session object as a file).
    """

    legs = plan.get("legs")
    if not isinstance(legs, Mapping):
        return {"reason": "plan.legs 缺失或不是对象", "missing": [], "extra": [], "overlap": []}
    raw_session = legs.get("session")
    raw_artifact = legs.get("artifact")
    if not isinstance(raw_session, (list, tuple)) or not isinstance(
        raw_artifact, (list, tuple)
    ):
        return {
            "reason": "plan.legs.session/artifact 必须是字符串列表",
            "missing": [],
            "extra": [],
            "overlap": [],
        }
    for name in ("reversible", "dependencies"):
        value = plan.get(name)
        if value is not None and not isinstance(value, (list, tuple)):
            return {
                "reason": f"plan.{name} 必须是字符串列表",
                "missing": [],
                "extra": [],
                "overlap": [],
            }
    session_set = {str(item) for item in raw_session}
    artifact_set = {str(item) for item in raw_artifact}
    required_set = {str(item) for item in (plan.get("reversible") or ())}
    required_set |= {str(item) for item in (plan.get("dependencies") or ())}
    covered = session_set | artifact_set
    overlap = sorted(session_set & artifact_set)
    missing = sorted(required_set - covered)
    extra = sorted(covered - required_set)
    if not overlap and not missing and not extra:
        return None
    return {"missing": missing, "extra": extra, "overlap": overlap}


def _plan_paths(plan: Mapping[str, Any]) -> tuple[list[str], list[str], list[str]]:
    legs = plan.get("legs") if isinstance(plan.get("legs"), Mapping) else {}
    session = [str(item) for item in (legs.get("session") or ())]
    artifact = [str(item) for item in (legs.get("artifact") or ())]
    ordered = list(dict.fromkeys([*session, *artifact]))
    return session, artifact, ordered


def _blocked(
    request_id: str,
    session_id: str | None,
    reason: str,
    evidence: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "v": BLOCKED_VERSION,
        "request_id": request_id,
        "session_id": session_id,
        "status": "blocked",
        "reason": reason,
        "evidence": dict(evidence or {}),
        "ts": _now_iso(),
    }


def _leg_status(
    requested: Sequence[str],
    applied: Sequence[str],
    conflict: Sequence[Any],
    skipped: Sequence[Any],
) -> str:
    if not requested:
        return "ok"
    if not conflict and not skipped and len(applied) == len(requested):
        return "ok"
    if not applied:
        return "failed"
    return "partial"


class ControlServer:
    """The six ``cui.control/1.0.0`` methods plus ``cui.control/1.1.0``
    undo/restore/recovery executors.  Semantic compilation lives in P2a;
    this control surface only executes compiled plans and restore intents.
    """

    def __init__(
        self,
        runtime: CuiRuntime | WorkspaceRuntime,
        *,
        session_executor: Any | None = None,
    ) -> None:
        self._runtime = runtime.runtime if isinstance(runtime, CuiRuntime) else runtime
        self._executions: dict[str, dict[str, Any]] = {}
        self._executions_loaded = False
        self._last_preempted = False
        self._session_executor = session_executor or UnwiredSessionLegExecutor()

    def _write_locked(self) -> bool:
        return bool(getattr(self._runtime, "write_locked", False))

    def _recovery_in_progress(self) -> bool:
        return bool(getattr(self._runtime, "recovery_in_progress", False))

    def _write_session(self, kind: str) -> Any:
        session = getattr(self._runtime, "write_session", None)
        if callable(session):
            return session(kind)
        return nullcontext({})

    def _cancel_probe(self, *, include_recovery: bool) -> Any:
        probe = getattr(self._runtime, "cancel_requested", None)

        def _cancelled() -> bool:
            if callable(probe) and bool(probe()):
                return True
            return bool(
                include_recovery
                and getattr(self._runtime, "recovery_in_progress", False)
            )

        return _cancelled

    def _lock_view(self) -> dict[str, Any]:
        status = getattr(self._runtime, "lock_status", None)
        if callable(status):
            try:
                return dict(status())
            except Exception:
                return {}
        return {}

    def control_version(self) -> str:
        return CONTROL_VERSION_1_1

    def checkpoint_ref(self) -> dict[str, Any]:
        return self._runtime.checkpoint_ref().full()

    def issue_capability(self, req: Mapping[str, Any] | None = None) -> dict[str, Any]:
        capability = self._runtime.issue_capability(req)
        return {
            "capability_id": capability.capability_id,
            "root": capability.root,
            "paths": list(capability.paths),
            "expires_at": capability.expires_at,
            "used": capability.used,
        }

    def verify_capability(self, capability: Any) -> dict[str, Any]:
        return self._runtime.verify_capability(capability)

    def healthz(self) -> dict[str, Any]:
        return self._runtime.healthz()

    def get_settings(self) -> Any:
        return self._runtime.get_settings()

    def put_settings(self, req: Mapping[str, Any]) -> Any:
        return self._runtime.put_settings(req)

    # ----------------------------------------------------- undo / restore
    def undo(
        self,
        request: Mapping[str, Any],
        *,
        priority: str | None = None,
    ) -> dict[str, Any]:
        """Execute a P2a-compiled ``UndoPlan`` / ``RecoveryPlan`` (P0-4).

        This method performs **no semantic compilation**: target, R, D(R),
        out-of-scope and idempotency keys all come from the plan.  F38 only
        composes the mechanism layer (DAG / reverse deltas / capability /
        rollback / marker / retention).
        """

        plan, meta = _plan_and_meta(request)
        if plan is None:
            return _blocked(
                _request_id(request),
                _session_id(request),
                "control_version_unsupported",
                {"reason": "F38 only executes compiled UndoPlan/RecoveryPlan"},
            )
        version = str(plan.get("v") or "")
        if version not in (UNDO_PLAN_VERSION, RECOVERY_PLAN_VERSION):
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "control_version_unsupported",
                {"version": version},
            )
        profile = str(
            meta.get("profile")
            or ("recovery" if version == RECOVERY_PLAN_VERSION else "undo")
        )
        if profile not in ("undo", "recovery"):
            profile = "undo"
        violation = _plan_legs_violation(plan)
        if violation is not None:
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "control_version_unsupported",
                {"reason": "plan_legs_invalid", "profile": profile, **violation},
            )
        resolved_priority = str(priority or meta.get("priority") or "normal")
        if resolved_priority not in ("normal", "preempt"):
            raise CuiError("CUI-E-100", "priority must be normal|preempt", field="priority")
        key = str(meta.get("request_intent_key") or "")
        self._load_executions()
        existing = self._executions.get(key) if key else None
        if existing is not None:
            return self._noop_execution(existing, plan, meta)
        self._last_preempted = False
        # Default blocking happens before any side effect: no receipt, no plan
        # write, no journal side effect.
        if self._write_locked():
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "write_locked",
                {"profile": profile, "priority": resolved_priority, "lock": self._lock_view()},
            )
        if profile == "recovery":
            begin = getattr(self._runtime, "begin_recovery", None)
            end = getattr(self._runtime, "end_recovery", None)
            with self._write_session("recovery") as op:
                if callable(begin):
                    begin(str((op or {}).get("op_id") or ""))
                try:
                    return self._execute_plan(
                        plan,
                        meta,
                        profile=profile,
                        cancel=self._cancel_probe(include_recovery=False),
                    )
                finally:
                    if callable(end):
                        end()
        if self._recovery_in_progress():
            if resolved_priority != "preempt":
                return _blocked(
                    _request_id(plan),
                    _session_id(plan),
                    "recovery_in_progress",
                    {"profile": profile, "priority": resolved_priority},
                )
            requester = getattr(self._runtime, "request_preempt", None)
            if callable(requester) and not bool(requester()):
                return _blocked(
                    _request_id(plan),
                    _session_id(plan),
                    "recovery_in_progress",
                    {
                        "profile": profile,
                        "priority": resolved_priority,
                        "reason": "preempt_timeout",
                    },
                )
            self._last_preempted = True
        with self._write_session("undo"):
            return self._execute_plan(
                plan,
                meta,
                profile=profile,
                cancel=self._cancel_probe(include_recovery=True),
            )

    def recovery(self, request: Mapping[str, Any]) -> dict[str, Any]:
        """CUI recovery command: execute a P2a-compiled ``RecoveryPlan``."""

        plan, meta = _plan_and_meta(request)
        if plan is None:
            return _blocked(
                _request_id(request),
                _session_id(request),
                "control_version_unsupported",
                {"reason": "recovery requires a compiled RecoveryPlan"},
            )
        if str(plan.get("v") or "") != RECOVERY_PLAN_VERSION:
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "control_version_unsupported",
                {"version": str(plan.get("v") or "")},
            )
        violation = _plan_legs_violation(plan)
        if violation is not None:
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "control_version_unsupported",
                {"reason": "plan_legs_invalid", "profile": "recovery", **violation},
            )
        key = str(meta.get("request_intent_key") or "")
        self._load_executions()
        existing = self._executions.get(key) if key else None
        if existing is not None:
            return self._noop_execution(existing, plan, meta)
        if self._write_locked():
            return _blocked(
                _request_id(plan),
                _session_id(plan),
                "write_locked",
                {"profile": "recovery", "lock": self._lock_view()},
            )
        begin = getattr(self._runtime, "begin_recovery", None)
        end = getattr(self._runtime, "end_recovery", None)
        # Recovery > Undo: publish the recovery intent before waiting for the
        # write lock so an in-flight Undo stops at its next safe point.
        if callable(begin):
            begin()
        try:
            self._last_preempted = False
            with self._write_session("recovery") as op:
                if callable(begin):
                    begin(str((op or {}).get("op_id") or ""))
                return self._execute_plan(
                    plan,
                    meta,
                    profile="recovery",
                    cancel=self._cancel_probe(include_recovery=False),
                )
        finally:
            if callable(end):
                end()

    def _is_ancestor(
        self,
        root: str,
        seq: int,
        of_root: str,
        of_seq: int,
    ) -> bool:
        """P0-5: same-branch check by DAG ancestry, not ``root != head.root``."""

        target = (str(root), int(seq))
        if target == (str(of_root), int(of_seq)):
            return True
        # Marker checkpoints reuse the tree root while advancing seq; the same
        # root with an older-or-equal seq is on the same line (P0-5).
        if str(root) == str(of_root) and int(seq) <= int(of_seq):
            return True
        publisher = self._runtime.publisher
        by_root = {str(node.get("root")): node for node in publisher.dag()}
        stack = [(str(of_root), int(of_seq))]
        seen: set[tuple[str, int]] = set()
        while stack:
            current_root, current_seq = stack.pop()
            key = (current_root, current_seq)
            if key in seen:
                continue
            seen.add(key)
            for parent_root in publisher.parents_of(current_seq, current_root):
                if str(parent_root) == str(root):
                    # The target node exists and shares the ancestor's root;
                    # marker/checkpoint nodes may reuse a root at a later seq.
                    return True
                parent = by_root.get(str(parent_root))
                if parent is not None:
                    stack.append((str(parent_root), int(parent.get("seq", 0) or 0)))
        return False

    def _run_session_leg(
        self,
        *,
        session_ops: Sequence[Mapping[str, Any]],
        session_paths: Sequence[str],
        plan: Mapping[str, Any],
        meta: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Apply declared session-leg operations through the injected port."""

        try:
            result = self._session_executor.apply(
                ops=session_ops,
                paths=session_paths,
                plan=plan,
                meta=meta,
            )
        except Exception as exc:  # noqa: BLE001 - fail closed, never fake success
            return {
                "applied": [],
                "conflict": [],
                "skipped": [
                    {"path": str(path), "reason": f"session_leg_error: {exc}"}
                    for path in session_paths
                ],
                "status": "failed",
            }
        if not isinstance(result, Mapping):
            return {
                "applied": [],
                "conflict": [],
                "skipped": [
                    {"path": str(path), "reason": "session_leg_invalid_result"}
                    for path in session_paths
                ],
                "status": "failed",
            }
        applied = [str(item) for item in (result.get("applied") or ())]
        conflict = [
            dict(item) if isinstance(item, Mapping) else {"path": str(item)}
            for item in (result.get("conflict") or ())
        ]
        skipped = [
            dict(item) if isinstance(item, Mapping) else {"path": str(item)}
            for item in (result.get("skipped") or ())
        ]
        status = str(result.get("status") or "partial")
        if status not in ("ok", "partial", "failed"):
            status = "failed"
        expected = {str(path) for path in session_paths}
        expected |= {
            str(op.get("ref"))
            for op in session_ops
            if op.get("ref") is not None
        }
        applied_set = set(applied)
        # "ok" is only credible when every declared ref is applied exactly in
        # this leg and no conflict/skipped remains.  Duplicate applied entries
        # must never mask a missing path.
        if status == "ok" and (
            conflict or skipped or not expected <= applied_set
        ):
            status = "partial"
        return {
            "applied": applied,
            "conflict": conflict,
            "skipped": skipped,
            "status": status,
        }

    def _execute_plan(
        self,
        plan: Mapping[str, Any],
        meta: Mapping[str, Any],
        *,
        profile: str,
        cancel: Any | None = None,
    ) -> dict[str, Any]:
        request_id = _request_id(plan)
        session_id = _session_id(plan)
        target = plan.get("target") if isinstance(plan.get("target"), Mapping) else {}
        target_root = str(target.get("root") or "")
        target_seq = int(target.get("seq", 0) or 0)
        if not target_root:
            return _blocked(request_id, session_id, "no_safe_checkpoint", {"target": dict(target)})
        if self._runtime.publisher.root_ref is None:
            return _blocked(
                request_id,
                session_id,
                "no_safe_checkpoint",
                {"target": dict(target), "reason": "no published checkpoint root"},
            )
        head = self._runtime.checkpoint_ref()
        target_node = self._runtime.publisher.node(target_seq, target_root)
        if target_node is None:
            return _blocked(
                request_id,
                session_id,
                "no_scope_dominance",
                {"target": dict(target), "reason": "checkpoint not found"},
            )
        same_line = self._is_ancestor(target_root, target_seq, head.root, head.seq)
        recovery = plan.get("recovery") if isinstance(plan.get("recovery"), Mapping) else {}
        mode = str(plan.get("mode") or "in_place")
        if not same_line and mode != "branch":
            return _blocked(
                request_id,
                session_id,
                "cross_branch_requires_branch",
                {
                    "target": dict(target),
                    "head": {"root": head.root, "seq": head.seq},
                    "mode": mode,
                },
            )

        session_paths, artifact_paths, _paths = _plan_paths(plan)
        applied: list[str] = []
        conflict: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        coverage = str(target.get("coverage") or "partial")
        capability_id: str | None = None
        cancelled = bool(callable(cancel) and cancel())

        # ------------------------------------------------------------------
        # Artifact leg: only file/object paths go through ``cui.core.rollback``.
        # Session-leg objects must never be treated as filesystem paths (P2b-1).
        # ------------------------------------------------------------------
        artifact_applied: list[str] = []
        artifact_conflict: list[dict[str, Any]] = []
        artifact_skipped: list[dict[str, Any]] = []
        if artifact_paths and not cancelled:
            reverse, derived_post = self._runtime.reverse_deltas_at_target(
                target_root, target_seq
            )
            expected_guard = plan.get("expected_post_image")
            if not isinstance(expected_guard, Mapping) or not expected_guard:
                expected_guard = derived_post
            capability = self._runtime.issue_capability(
                {
                    "paths": artifact_paths,
                    "root": head.root,
                    "capability_id": str(plan.get("capability_id") or "") or None,
                }
            )
            try:
                result = self._runtime.rollback(
                    capability,
                    artifact_paths,
                    dict(expected_guard),
                    reverse_deltas=reverse,
                    cancel_check=cancel,
                )
            except CuiError as exc:
                reason = (
                    "capability_used"
                    if "already_used" in str(exc)
                    else "no_capability"
                )
                return _blocked(
                    request_id,
                    session_id,
                    reason,
                    {"code": exc.code, "message": str(exc)},
                )
            capability_id = capability.capability_id
            artifact_applied = [str(item) for item in (result.get("applied") or ())]
            artifact_conflict = [dict(item) for item in (result.get("conflict") or ())]
            artifact_skipped = [dict(item) for item in (result.get("skipped") or ())]
            coverage = str(result.get("coverage") or "partial")
            cancelled = bool(result.get("cancelled", cancelled))

        artifact_leg = {
            "applied": artifact_applied,
            "conflict": artifact_conflict,
            "skipped": artifact_skipped,
            "status": (
                "partial"
                if (cancelled and artifact_paths)
                else _leg_status(
                    artifact_paths,
                    artifact_applied,
                    artifact_conflict,
                    artifact_skipped,
                )
            ),
        }

        # ------------------------------------------------------------------
        # Session leg: declared operations only (abandon / restore_tombstone /
        # reexpand / restore_message).  F38 does not compile semantics here.
        # ------------------------------------------------------------------
        session_ops = tuple(meta.get("session_ops") or ())
        if session_paths or session_ops:
            session_leg = self._run_session_leg(
                session_ops=session_ops,
                session_paths=session_paths,
                plan=plan,
                meta=meta,
            )
        else:
            session_leg = {"applied": [], "conflict": [], "skipped": [], "status": "ok"}

        legs: dict[str, Any] = {"session": session_leg, "artifact": artifact_leg}
        applied = list(
            dict.fromkeys([*session_leg["applied"], *artifact_leg["applied"]])
        )
        conflict = [*session_leg["conflict"], *artifact_leg["conflict"]]
        skipped = [*session_leg["skipped"], *artifact_leg["skipped"]]
        if session_leg["status"] != "ok" or artifact_leg["status"] != "ok":
            coverage = "partial" if coverage == "complete" else coverage
        if coverage == "complete" and not applied and (session_paths or artifact_paths):
            coverage = "partial"

        receipt_id = str(meta.get("receipt_id") or f"rcpt-{uuid.uuid4().hex}")
        branch_id = (
            str(getattr(self._runtime.publisher, "_branch_id", "main"))
            if mode == "in_place"
            else "undo"
        )
        cancelled = bool(cancelled or (callable(cancel) and cancel()))
        if cancelled:
            coverage = "partial"
        new_ref: dict[str, Any] | None = None
        if not (cancelled and not applied):
            try:
                marker = self._runtime.publish_checkpoint_marker(
                    parents=[target_root],
                    supersedes=head.root,
                    branch_id=branch_id,
                    trigger_id=profile,
                    coverage=coverage,
                    receipt_id=receipt_id,
                    open_branch=mode == "branch",
                    keep_class="receipt",
                    quarantine=bool(recovery.get("quarantine", False)),
                    undo_key=str(meta.get("undo_key") or ""),
                )
                new_ref = {"root": marker.root, "seq": marker.seq}
            except CuiError:
                new_ref = None

        residue = self._runtime.residue_ledger.summary_for(
            root=target_root,
            seq=target_seq,
            session_id=session_id,
            until_seq=head.seq,
        )
        keep_set = None
        try:
            keep_set = self._runtime.retention_plan()
        except Exception:
            keep_set = None

        execution = {
            "v": EXECUTION_RESULT_VERSION,
            "profile": profile,
            "request_id": request_id,
            "session_id": session_id,
            "target": {
                "seq": target_seq,
                "root": target_root,
                "coverage": str(target.get("coverage") or "partial"),
            },
            "applied": applied,
            "conflict": conflict,
            "skipped": skipped,
            "legs": legs,
            "coverage": coverage,
            "new_ref": new_ref,
            "redo_ref": (
                {"root": head.root, "seq": head.seq} if profile == "undo" else None
            ),
            "request_intent_key": str(meta.get("request_intent_key") or ""),
            "undo_key": str(meta.get("undo_key") or ""),
            "capability_key": meta.get("capability_key"),
            "capability_id": capability_id,
            "residuals": list(residue.get("residuals") or ()),
            "out_of_scope": list(residue.get("out_of_scope") or ()),
            "undecidable": list(meta.get("undecidable") or ()),
            "status": (
                "partial"
                if (
                    cancelled
                    or session_leg["status"] != "ok"
                    or artifact_leg["status"] != "ok"
                )
                else "applied"
            ),
            "receipt_id": receipt_id,
            "keep_set": keep_set,
            # FC27 RTO/SA are not measured yet; honesty requires null, not 0/1.0.
            "rto_ms": None,
            "sa": None,
            "quarantine_branch": branch_id,
            "preempted": bool(self._last_preempted),
            "cancelled": cancelled,
            "cancel_reason": (
                ("superseded_by_undo" if profile == "recovery" else "superseded_by_recovery")
                if cancelled
                else None
            ),
            "superseded_by_undo": bool(cancelled and profile == "recovery"),
            "ts": _now_iso(),
        }
        self._persist_execution(execution)
        key = str(execution.get("request_intent_key") or "")
        if key:
            self._executions[key] = dict(execution)
        return execution

    def restore(self, intent: Mapping[str, Any]) -> dict[str, Any]:
        """DR entry point: ``restore(checkpoint_ref)`` (not ``undo``).

        P0-5: supports a non-head safe point by using the cumulative reverse
        deltas after that checkpoint (never "the latest delta").
        """

        request_id = str(intent.get("request_id") or "") if isinstance(intent, Mapping) else ""
        if self._write_locked():
            return _blocked(
                request_id or "restore",
                None,
                "write_locked",
                {"profile": "restore", "lock": self._lock_view()},
            )
        with self._write_session("restore"):
            return self._restore_locked(intent)

    def _restore_locked(self, intent: Mapping[str, Any]) -> dict[str, Any]:
        if not isinstance(intent, Mapping):
            raise CuiError("CUI-E-100", "restore intent must be an object", field="intent")
        request_id = str(intent.get("request_id") or f"req-{uuid.uuid4().hex}")
        session_id = intent.get("session_id")
        version = str(intent.get("v") or RESTORE_INTENT_VERSION)
        if version != RESTORE_INTENT_VERSION:
            return _blocked(
                request_id,
                str(session_id) if session_id else None,
                "control_version_unsupported",
                {"expected": RESTORE_INTENT_VERSION, "actual": version},
            )
        checkpoint_ref = intent.get("checkpoint_ref")
        if not isinstance(checkpoint_ref, Mapping) or "root" not in checkpoint_ref:
            raise CuiError(
                "CUI-E-100",
                "restore intent requires checkpoint_ref {seq, root}",
                field="checkpoint_ref",
            )
        target = {
            "seq": int(checkpoint_ref.get("seq", 0) or 0),
            "root": str(checkpoint_ref.get("root")),
        }
        if self._runtime.publisher.root_ref is None:
            return _blocked(
                request_id,
                str(session_id) if session_id else None,
                "no_safe_checkpoint",
                {"checkpoint_ref": dict(target), "reason": "no published checkpoint root"},
            )
        head = self._runtime.checkpoint_ref()
        if self._runtime.publisher.node(target["seq"], target["root"]) is None:
            return _blocked(
                request_id,
                str(session_id) if session_id else None,
                "no_safe_checkpoint",
                {"checkpoint_ref": dict(target), "reason": "checkpoint not found"},
            )
        if not self._is_ancestor(target["root"], target["seq"], head.root, head.seq):
            return _blocked(
                request_id,
                str(session_id) if session_id else None,
                "cross_branch_requires_branch",
                {
                    "checkpoint_ref": dict(target),
                    "head": {"root": head.root, "seq": head.seq},
                },
            )
        reverse, derived_post = self._runtime.reverse_deltas_at_target(
            target["root"], target["seq"]
        )
        paths = sorted(reverse)
        applied: list[str] = []
        conflict: list[dict[str, Any]] = []
        skipped: list[dict[str, Any]] = []
        coverage = "complete" if not paths else "undecidable"
        status = "applied"
        if paths:
            capability = self._runtime.issue_capability(
                {"paths": paths, "root": head.root}
            )
            result = self._runtime.rollback(
                capability,
                paths,
                dict(derived_post),
                reverse_deltas=reverse,
                cancel_check=self._cancel_probe(include_recovery=True),
            )
            applied = [str(item) for item in (result.get("applied") or ())]
            conflict = [dict(item) for item in (result.get("conflict") or ())]
            skipped = [dict(item) for item in (result.get("skipped") or ())]
            coverage = str(result.get("coverage") or "partial")
            status = "applied" if not conflict else "failed"
        receipt = {
            "v": RESTORE_RECEIPT_VERSION,
            "request_id": request_id,
            "checkpoint_ref": target,
            "applied": applied,
            "conflict": conflict,
            "skipped": skipped,
            "coverage": coverage,
            "status": status,
            "ts": _now_iso(),
        }
        self._persist_receipt(receipt, kind="restore_receipt")
        return receipt

    # --------------------------------------------------------- execution log
    def _load_executions(self) -> None:
        if self._executions_loaded:
            return
        self._executions_loaded = True
        try:
            records = self._runtime.journal.records
        except Exception:
            return
        for record in records:
            if str(record.get("kind", "")) != "undo_execution":
                continue
            payload = record.get("payload")
            if not isinstance(payload, Mapping):
                continue
            # Replay every non-blocked execution (including cancelled/partial):
            # the idempotency index must not "forget" a cancelled attempt and
            # silently re-execute it after a restart.
            if str(payload.get("status")) in ("blocked", "failed"):
                continue
            key = str(payload.get("request_intent_key") or "")
            if key and key not in self._executions:
                self._executions[key] = dict(payload)

    def _noop_execution(
        self,
        original: Mapping[str, Any],
        plan: Mapping[str, Any],
        meta: Mapping[str, Any],
    ) -> dict[str, Any]:
        copy = dict(original)
        copy["status"] = "noop"
        copy["request_id"] = _request_id(plan)
        copy["receipt_id"] = str(meta.get("receipt_id") or f"rcpt-{uuid.uuid4().hex}")
        copy["original_receipt_id"] = original.get("receipt_id")
        copy["request_intent_key"] = str(meta.get("request_intent_key") or "")
        copy["preempted"] = False
        copy["ts"] = _now_iso()
        return copy

    def _persist_execution(self, execution: Mapping[str, Any]) -> None:
        target = execution.get("target") if isinstance(execution.get("target"), Mapping) else {}
        record = {
            "v": UNDO_VERSION,
            "kind": "undo_execution",
            "ts": execution.get("ts") or _now_iso(),
            "session_id": execution.get("session_id"),
            "root": target.get("root"),
            "seq": target.get("seq"),
            "paths": list(execution.get("applied") or []),
            "payload": _journal_safe(dict(execution)),
            "idempotency_key": (
                f"undo_execution:{execution.get('receipt_id') or execution.get('request_id')}"
            ),
        }
        self._runtime.journal.append(record, sync=True)

    def _persist_receipt(
        self, receipt: Mapping[str, Any], *, kind: str = "undo_receipt"
    ) -> None:
        record = {
            "v": UNDO_VERSION,
            "kind": kind,
            "ts": receipt.get("ts") or _now_iso(),
            "session_id": receipt.get("session_id"),
            "root": (receipt.get("target") or {}).get("root")
            if isinstance(receipt.get("target"), Mapping)
            else (receipt.get("checkpoint_ref") or {}).get("root")
            if isinstance(receipt.get("checkpoint_ref"), Mapping)
            else None,
            "seq": (receipt.get("target") or {}).get("seq")
            if isinstance(receipt.get("target"), Mapping)
            else (receipt.get("checkpoint_ref") or {}).get("seq")
            if isinstance(receipt.get("checkpoint_ref"), Mapping)
            else None,
            "paths": list(receipt.get("applied") or []),
            "payload": dict(receipt),
            "idempotency_key": f"{kind}:{receipt.get('receipt_id') or receipt.get('request_id')}",
        }
        self._runtime.journal.append(record, sync=True)


def create_runtime(
    *,
    workspace: str | None = None,
    data_dir: str | None = None,
    backend: str = "fs",
    workspace_id: str | None = None,
    config: Mapping[str, Any] | None = None,
    clock: Any | None = None,
    host: Any | None = None,
    settings: Any | None = None,
    fs: Any | None = None,
    event_source: Any | None = None,
    telemetry: Any | None = None,
    governance: Any | None = None,
    storage: Any | None = None,
    cas: Any | None = None,
    tree: Any | None = None,
    timeline_store: MemoryTimelineStore | None = None,
    attach: bool = True,
    protected_prefixes: Sequence[str] | None = None,
    lease_ttl_ms: int = 30000,
    enable_write_lock: bool = True,
    lock: WriteLock | None = None,
) -> CuiRuntime:
    del config  # reserved for the host adapter
    workspace_path = os.path.abspath(workspace or os.getcwd())
    chosen_backend = str(backend or "fs").lower()
    if chosen_backend not in ("fs", "sqlite", "memory"):
        raise CuiError("CUI-E-100", f"unsupported backend: {backend}", field="backend")
    resolved_data_dir = None
    if chosen_backend != "memory":
        resolved_data_dir = os.path.abspath(data_dir or _default_data_dir(workspace_path))
        try:
            os.makedirs(resolved_data_dir, exist_ok=True)
        except OSError as exc:
            raise CuiError("CUI-E-200", f"cannot create data directory: {exc}", field="data_dir") from exc

    # Per-worktree cross-process single writer.  A later joiner degrades to
    # read-only and never steals a live lease.
    read_only = False
    lock_port = lock
    if lock_port is None and enable_write_lock and storage is None and resolved_data_dir:
        lock_port = WriteLock(
            os.path.join(resolved_data_dir, "lock.json"),
            lease_ttl_ms=lease_ttl_ms,
            worktree=workspace_path,
        )
    if lock_port is not None:
        acquired = lock_port.acquire(wait_ms=0)
        read_only = not acquired.acquired

    clock_port = clock or SystemClock()
    host_port = host or LocalHost(workspace_path, workspace_id=workspace_id)
    settings_port = settings or LocalSettings(resolved_data_dir)
    fs_port = fs or LocalFs(workspace_path)

    if storage is None:
        if chosen_backend == "memory":
            storage_port = MemoryStorage()
            storage_port.open("memory")
        elif chosen_backend == "sqlite":
            storage_port = SqliteStorage()
            storage_port.open(resolved_data_dir or "cui-sqlite", read_only=read_only)
        else:
            storage_port = FsStorage()
            storage_port.open(
                resolved_data_dir or workspace_path, read_only=read_only
            )
    else:
        storage_port = storage

    if cas is None:
        if chosen_backend == "memory":
            cas_port = MemoryCas()
        elif chosen_backend == "sqlite":
            cas_port = storage_port
        else:
            cas_port = FsCas(resolved_data_dir or workspace_path)
    else:
        cas_port = cas

    raw_tree = tree or RootTree(cas_port, clock=clock_port)
    tree_port = raw_tree if isinstance(raw_tree, _NormalizedTree) else _NormalizedTree(raw_tree)
    store = timeline_store or MemoryTimelineStore()
    timeline = create_timeline(store=store, cas=cas_port, tree=tree_port, clock=clock_port)

    runtime = WorkspaceRuntime(
        tree=tree_port,
        cas=cas_port,
        storage=storage_port,
        clock=clock_port,
        host=host_port,
        settings=settings_port,
        governance=governance or NullGovernance(),
        telemetry=telemetry or NullTelemetry(),
        fs=fs_port,
        event_source=event_source,
        protected_prefixes=protected_prefixes,
        lock=lock_port,
        read_only=read_only,
    )
    bundle = CuiRuntime(
        runtime,
        tree=tree_port,
        cas=cas_port,
        storage=storage_port,
        settings=settings_port,
        timeline_store=store,
        timeline=timeline,
        clock=clock_port,
        host=host_port,
        fs=fs_port,
        data_dir=resolved_data_dir,
        workspace=workspace_path,
        backend=chosen_backend,
    )
    if attach:
        try:
            bundle.attach()
        except BaseException:
            if lock_port is not None:
                try:
                    lock_port.release()
                except Exception:
                    pass
            try:
                storage_port.close()
            except Exception:
                pass
            raise
    return bundle


def create_control(
    runtime: CuiRuntime | WorkspaceRuntime,
    *,
    session_executor: Any | None = None,
) -> ControlServer:
    return ControlServer(runtime, session_executor=session_executor)


__all__ = [
    "ControlServer",
    "CuiRuntime",
    "LocalFs",
    "LocalHost",
    "LocalSettings",
    "create_control",
    "create_runtime",
]
