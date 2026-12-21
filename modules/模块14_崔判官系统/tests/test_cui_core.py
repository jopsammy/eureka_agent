"""WP7 core tests: journal / coverage / checkpoint / rollback / policy / runtime.

Local substitutes only; no adapters, no host SDK, no shared kernel/bridge.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import os
import sys
import unittest
from typing import Any, Mapping

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.constants import CORE_VERSION  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.types import (  # noqa: E402
    BlobRef,
    BlobStat,
    Capability,
    CheckpointRef,
    HostEvent,
    JournalAppend,
    RootRef,
    ScopePolicy,
)
from cui.core.checkpoint import CheckpointPublisher  # noqa: E402
from cui.core.coverage import CoverageRecord, WatermarkState, classify_coverage  # noqa: E402
from cui.core.journal import (  # noqa: E402
    Journal,
    canonical_json,
    crc32c,
    encode_frame,
    scan_frames,
    sha256_hex,
)
from cui.core.policy import (  # noqa: E402
    RiskPolicyParams,
    r_of_d,
    validate_theta,
    validate_theta_ex,
)
from cui.core.retention import RetentionPolicy, RetentionScheduler  # noqa: E402
from cui.core.rollback import RollbackExecutor  # noqa: E402
from cui.core.runtime import WorkspaceRuntime  # noqa: E402


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------
# local port substitutes
# ---------------------------------------------------------------------------
class _MemoryStorage:
    def __init__(self) -> None:
        self._journal = bytearray()
        self._blobs: dict[str, bytes] = {}
        self._checkpoints: list[dict[str, Any]] = []
        self._root: bytes | None = None
        self.fsyncs = 0
        self.truncations: list[int] = []
        self.closed = False

    def open(self, root: str, *, read_only: bool = False) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True

    def put_blob(self, data: bytes, *, codec: str = "raw") -> BlobRef:
        oid = _oid(data)
        self._blobs[oid] = bytes(data)
        return BlobRef(oid=oid, content_oid=oid, size_stored=len(data))

    def get_blob(self, oid: str) -> bytes:
        if oid not in self._blobs:
            raise CuiError("CUI-E-202", "blob miss")
        return self._blobs[oid]

    def has_blob(self, oid: str) -> bool:
        return oid in self._blobs

    def stat_blob(self, oid: str) -> BlobStat:
        data = self.get_blob(oid)
        return BlobStat(oid=oid, content_oid=oid, size_stored=len(data))

    def iter_oids(self, prefix: str = ""):
        for oid in sorted(self._blobs):
            if oid.startswith(prefix):
                yield oid

    def append_journal(self, record: Mapping[str, Any]) -> JournalAppend:
        offset = len(self._journal)
        frame = encode_frame(canonical_json(record))
        self._journal.extend(frame)
        return JournalAppend(
            offset=offset,
            seq=int(record.get("seq", 0)),
            hash=str(record.get("hash", "")),
            idempotent=False,
        )

    def replay_journal(self, after_seq: int = 0):
        scan = scan_frames(bytes(self._journal))
        if scan.torn:
            raise CuiError(
                "CUI-E-306",
                "torn tail",
                details={
                    "valid_offset": scan.valid_offset,
                    "truncated_bytes": scan.truncated_bytes,
                },
            )
        for record in scan.records:
            if int(record.get("seq", 0)) > int(after_seq):
                yield dict(record)

    def fsync_journal(self) -> None:
        self.fsyncs += 1

    def truncate_journal(self, valid_offset: int) -> None:
        self.truncations.append(int(valid_offset))
        del self._journal[int(valid_offset) :]

    def publish_checkpoint(self, record: Mapping[str, Any]) -> Any:
        self._checkpoints.append(dict(record))
        return dict(record)

    def read_checkpoints(self, from_seq: int = 1, to_seq: int | None = None):
        return [
            dict(item)
            for item in self._checkpoints
            if int(item.get("seq", 0)) >= from_seq
            and (to_seq is None or int(item.get("seq", 0)) <= to_seq)
        ]

    def read_root(self) -> bytes | None:
        return self._root

    def write_root(self, digest32: bytes) -> None:
        if len(digest32) != 32:
            raise CuiError("CUI-E-229", "ROOT must be 32 bytes")
        self._root = bytes(digest32)

    def append_raw(self, data: bytes) -> None:
        self._journal.extend(data)

    def corrupt_last_crc(self) -> None:
        if self._journal:
            self._journal[-1] ^= 0xFF


class _MemoryCas:
    def __init__(self) -> None:
        self._objects: dict[str, bytes] = {}
        self._content: dict[str, str] = {}

    def put(self, data: bytes, *, codec: str = "raw") -> Any:
        oid = _oid(data)
        self._objects[oid] = bytes(data)
        self._content[oid] = oid
        return {"oid": oid, "content_oid": oid, "size_stored": len(data), "dedup": False}

    def put_node(self, oid: str, canonical_bytes: bytes) -> Any:
        self._objects[oid] = bytes(canonical_bytes)
        return {"oid": oid}

    def get(self, oid: str) -> bytes:
        if oid not in self._objects:
            raise CuiError("CUI-E-202", "cas miss")
        return self._objects[oid]

    def stat(self, oid: str) -> Any:
        return {"oid": oid, "content_oid": oid, "size_stored": len(self.get(oid))}

    def tombstone(self, oid: str) -> None:
        return None

    def sweep(self, oid: str) -> None:
        self._objects.pop(oid, None)

    def lease(self, oid: str, ttl_ms: int) -> Any:
        return {"oid": oid, "ttl_ms": ttl_ms}

    def all_oids(self):
        return iter(sorted(self._objects))

    def object_for_content(self, content_oid: str) -> str | None:
        return self._content.get(content_oid)


def _root_key(root: Any) -> str | None:
    if root is None:
        return None
    if isinstance(root, RootRef):
        return root.root_hash
    if isinstance(root, Mapping):
        return str(root.get("root_hash") or root.get("root") or root.get("root_oid"))
    return str(root)


def _delta_fingerprint(delta: Mapping[str, Any]) -> str:
    data = delta.get("data")
    if isinstance(data, (bytes, bytearray)):
        return "sha256:" + hashlib.sha256(bytes(data)).hexdigest()
    return str(delta.get("content_oid") or delta.get("target") or "")


class _FakeTree:
    def __init__(self) -> None:
        self._roots: dict[str, dict[str, dict[str, Any]]] = {}
        self._generation = 0
        self._empty = _oid(b"cui.empty")

    def empty_root(self) -> str:
        return self._empty

    def apply(self, base: Any, deltas):
        base_key = _root_key(base)
        if not deltas:
            root = base_key or self._empty
            self._roots.setdefault(root, dict(self._roots.get(base_key or "", {})))
            self._generation += 1
            return {
                "root_hash": root,
                "root_oid": root,
                "generation": self._generation,
                "manifest_oid": root,
                "total_entry_count": len(self._roots.get(root, {})),
            }
        entries = dict(self._roots.get(base_key or "", {}))
        parts: list[str] = []
        for delta in deltas:
            path = str(delta["path"])
            kind = str(delta.get("kind", "change")).lower()
            parts.append(f"{path}:{kind}:{_delta_fingerprint(delta)}")
            if kind in ("unlink", "delete", "remove"):
                entries.pop(path, None)
            else:
                entries[path] = {
                    "path": path,
                    "content_oid": _delta_fingerprint(delta),
                    "size": len(delta.get("data") or b""),
                }
        root = _oid((str(base_key) + "\n" + "|".join(parts)).encode("utf-8"))
        self._roots[root] = entries
        self._generation += 1
        return {
            "root_hash": root,
            "root_oid": root,
            "generation": self._generation,
            "manifest_oid": root,
            "total_entry_count": len(entries),
        }

    def get(self, root: Any, path: str) -> Any:
        return self.entries(root).get(str(path))

    def diff(self, from_root: Any, to_root: Any, paths=None):
        before = self.entries(from_root)
        after = self.entries(to_root)
        keys = sorted(set(before) | set(after)) if paths is None else list(paths)
        return [
            {"path": key, "before": before.get(key), "after": after.get(key)}
            for key in keys
            if before.get(key) != after.get(key)
        ]

    def entries(self, root: Any, prefix: str | None = None):
        items = dict(self._roots.get(_root_key(root) or "", {}))
        if prefix is None:
            return items
        return {key: value for key, value in items.items() if key.startswith(prefix)}

    def verify(self, root: Any) -> Any:
        key = _root_key(root)
        ok = key in self._roots or key == self._empty
        return {"ok": ok, "bad_oids": [], "missing": [] if ok else [key], "checked": 1}

    def children(self, oid: str):
        return []


class _FixedClock:
    def __init__(self, epoch: float = 1_700_000_000.0) -> None:
        self.epoch = float(epoch)
        self._mono = 0

    def now_utc(self) -> dt.datetime:
        return dt.datetime.fromtimestamp(self.epoch, dt.timezone.utc)

    def monotonic_ns(self) -> int:
        self._mono += 1_000_000_000
        return self._mono

    def wait(self, deadline_ns: int) -> None:
        self._mono = max(self._mono, int(deadline_ns))

    def advance(self, seconds: float) -> None:
        self.epoch += float(seconds)


class _FakeHost:
    def __init__(self) -> None:
        self.attribution_value = "in_band"
        self.triggers: dict[str, str] = {}

    def workspace_id(self) -> str:
        return "ws-test"

    def workspace_root(self) -> str:
        return "D:/workspace"

    def scope_policy(self) -> ScopePolicy:
        return ScopePolicy()

    def capabilities(self, event: HostEvent | None = None) -> Mapping[str, str]:
        return {}

    def trigger_id(self, event: HostEvent) -> str | None:
        return self.triggers.get(event.source_seq if isinstance(event.source_seq, str) else str(event.source_seq))

    def attribution(self, event: HostEvent) -> str:
        return self.attribution_value

    def session_workspace(self, session_id: str) -> str | None:
        return "ws-test"


class _FakeSettings:
    def __init__(self, baseline: frozenset[str] = frozenset({"tp_a", "tp_b"})) -> None:
        self._baseline = baseline
        self._settings: dict[str, Any] = {
            "schema_version": "cui.control/1.0.0",
            "rpo_preset": "standard",
            "D_hours": 4.0,
            "theta": {"density": 0.0625, "explore_budget": 0.0, "risk_gain": 1.0},
            "five_timepoints": ["tp_a", "tp_b"],
            "coverage_display": "partial",
            "clamp_log": [],
            "updated_ts": "2026-11-04T00:00:00Z",
            "retention_policy": {},
        }

    def get_settings(self):
        return dict(self._settings)

    def put_settings(self, req: Mapping[str, Any]):
        self._settings.update(dict(req))
        return dict(self._settings)

    def mandatory_checkpoints(self) -> frozenset[str]:
        return frozenset(self._baseline)


class _FakeFs:
    def __init__(self, files: Mapping[str, bytes] | None = None) -> None:
        self.files: dict[str, bytes] = {k: bytes(v) for k, v in (files or {}).items()}

    def _hash(self, path: str) -> str | None:
        data = self.files.get(path)
        return None if data is None else _oid(data)

    def normalize(self, path: str, *, workspace: str) -> Any:
        return {"rel": path, "abs": workspace + "/" + path, "in_scope": True, "reason": ""}

    def stat(self, path: str) -> Any:
        if path not in self.files:
            return {"path": path, "exists": False}
        data = self.files[path]
        return {
            "path": path,
            "exists": True,
            "content_oid": _oid(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "size": len(data),
        }

    def read(self, path: str, *, max_bytes: int, deadline_ms: int) -> bytes:
        return self.files[path]

    def write_atomic(self, path: str, data: bytes, *, expected_pre_hash: str | None) -> Any:
        if expected_pre_hash is not None and self._hash(path) != expected_pre_hash:
            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files[path] = bytes(data)
        return {"path": path, "bytes": len(data), "fsynced": True, "dir_fsynced": True}

    def unlink(self, path: str, *, expected_pre_hash: str) -> None:
        if expected_pre_hash and self._hash(path) != expected_pre_hash:
            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files.pop(path, None)

    def list_dir(self, path: str, *, max_entries: int):
        return iter(sorted(self.files))

    def fsync_dir(self, path: str) -> bool:
        return True


class _FakeTelemetry:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, Any], str]] = []
        self.metrics: list[tuple[str, float, dict[str, str]]] = []

    def event(self, name: str, fields: Mapping[str, Any], *, trace_id: str) -> None:
        self.events.append((name, dict(fields), trace_id))

    def metric(self, name: str, value: float, labels: Mapping[str, str]) -> None:
        self.metrics.append((name, value, dict(labels)))

    def healthz(self) -> Any:
        return {"ok": True}


class _FakeGovernance:
    def __init__(self) -> None:
        self.checkpoints: list[Any] = []
        self.degrades: list[tuple[str, list[str]]] = []

    def on_checkpoint(self, ref: Any) -> None:
        self.checkpoints.append(ref)

    def authorize_rollback(self, req: Any) -> str:
        return "ALLOW"

    def on_degrade(self, state: str, reasons) -> None:
        self.degrades.append((state, list(reasons)))


def _json_body(seq: int, prev_hash: str, source_seq: int = 1) -> dict[str, Any]:
    body = {
        "v": CORE_VERSION,
        "kind": "observed",
        "ts": "2026-11-04T00:00:00Z",
        "source": "watcher",
        "source_seq": source_seq,
        "session_id": "ses",
        "action_id": "act",
        "root": None,
        "coverage": "partial",
        "paths": ["a.txt"],
        "payload": {"path": "a.txt"},
        "idempotency_key": "",
        "seq": seq,
        "prev_hash": prev_hash,
    }
    body["hash"] = sha256_hex(canonical_json(body))
    return body


class JournalTests(unittest.TestCase):
    def test_crc32c_known_vector(self) -> None:
        self.assertEqual(crc32c(b"123456789"), 0xE3069283)

    def test_frame_roundtrip_and_crc_mismatch(self) -> None:
        frame = encode_frame(b'{"a":1}')
        scan = scan_frames(frame)
        self.assertFalse(scan.torn)
        self.assertEqual(scan.records[0], {"a": 1})

        broken = bytearray(frame)
        broken[-1] ^= 0xFF
        torn = scan_frames(bytes(broken))
        self.assertTrue(torn.torn)
        self.assertEqual(torn.code, "CUI-E-306")
        with self.assertRaises(CuiError) as ctx:
            scan_frames(bytes(broken), strict_crc=True)
        self.assertEqual(ctx.exception.code, "CUI-E-301")

    def test_recover_truncates_half_written_tail(self) -> None:
        storage = _MemoryStorage()
        journal = Journal(storage)
        journal.open()
        journal.append({"v": CORE_VERSION, "kind": "observed", "source": "watcher", "source_seq": 1, "payload": {"path": "a"}})
        journal.append({"v": CORE_VERSION, "kind": "observed", "source": "watcher", "source_seq": 2, "payload": {"path": "b"}})
        storage.append_raw(b"\x09\x00\x00\x00{}")  # header claims 9 bytes, only 2 follow
        before = len(storage._journal)

        recovered = Journal(storage).open()
        self.assertTrue(recovered.torn)
        self.assertEqual(recovered.code, "CUI-E-306")
        self.assertEqual(recovered.records, 2)
        self.assertTrue(storage.truncations)
        self.assertEqual(len(storage._journal), storage.truncations[0])
        self.assertLess(len(storage._journal), before)

        third = Journal(storage)
        third.open()
        self.assertEqual(third.last_seq, 2)
        third.append({"v": CORE_VERSION, "kind": "observed", "source": "watcher", "source_seq": 3, "payload": {"path": "c"}})
        self.assertEqual(third.last_seq, 3)

    def test_recover_truncates_crc_mismatch_tail(self) -> None:
        storage = _MemoryStorage()
        journal = Journal(storage)
        journal.open()
        journal.append({"v": CORE_VERSION, "kind": "observed", "source": "watcher", "source_seq": 1, "payload": {"path": "a"}})
        storage.corrupt_last_crc()

        recovered = Journal(storage).open()
        self.assertTrue(recovered.torn)
        self.assertEqual(recovered.code, "CUI-E-306")
        self.assertEqual(recovered.records, 0)
        self.assertEqual(len(storage._journal), 0)

    def test_idempotency_and_divergence(self) -> None:
        journal = Journal(_MemoryStorage())
        journal.open()
        record = {
            "v": CORE_VERSION,
            "kind": "observed",
            "source": "watcher",
            "source_seq": 1,
            "payload": {"path": "a"},
            "idempotency_key": "k1",
        }
        first = journal.append(record)
        second = journal.append(record)
        self.assertFalse(first.idempotent)
        self.assertTrue(second.idempotent)
        self.assertEqual(len(journal.records), 1)

        changed = dict(record)
        changed["source_seq"] = 2
        with self.assertRaises(CuiError) as ctx:
            journal.append(changed)
        self.assertEqual(ctx.exception.code, "CUI-E-303")

    def test_seq_gap_is_rejected(self) -> None:
        storage = _MemoryStorage()
        first = _json_body(1, "0" * 64, source_seq=1)
        third = _json_body(3, first["hash"], source_seq=3)
        storage.append_raw(encode_frame(canonical_json(first)))
        storage.append_raw(encode_frame(canonical_json(third)))
        with self.assertRaises(CuiError) as ctx:
            Journal(storage).open()
        self.assertEqual(ctx.exception.code, "CUI-E-302")


class CoverageTests(unittest.TestCase):
    def test_all_classifications(self) -> None:
        cases = [
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}), "complete"),
            (dict(q_event=4, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}), "partial"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}, missing_settle=True), "partial"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}, bash_present=True), "partial"),
            (dict(q_event=5, q_write=4, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}), "partial"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a", "b"}, changed={"a"}), "partial"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}, scope_breach=True), "undecidable"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}, unattributed_write=True), "undecidable"),
            (dict(q_event=5, q_write=5, q_effect=5, window_end=5, dirty={"a"}, changed={"a"}, unsafe_path=True), "undecidable"),
        ]
        for kwargs, expected in cases:
            with self.subTest(expected=expected, kwargs=kwargs):
                self.assertEqual(classify_coverage(**kwargs), expected)

    def test_coverage_record_and_watermarks(self) -> None:
        record = CoverageRecord.build(3, 3, 3, 3, {"a"}, {"a"}, bash_present=True)
        self.assertEqual(record.coverage, "partial")
        self.assertIn("bash_present", record.reasons)
        watermarks = WatermarkState()
        self.assertEqual(watermarks.advance_event("watcher", 3), 3)
        self.assertEqual(watermarks.advance_write(2), 2)
        self.assertEqual(watermarks.advance_effect(1), 1)
        with self.assertRaises(CuiError) as ctx:
            watermarks.advance_event("watcher", 2)
        self.assertEqual(ctx.exception.code, "CUI-E-307")


class CheckpointTests(unittest.TestCase):
    def _publisher(self):
        return CheckpointPublisher(
            tree=_FakeTree(),
            cas=_MemoryCas(),
            storage=_MemoryStorage(),
            clock=_FixedClock(),
        )

    def test_publish_generation_and_opaque_trigger(self) -> None:
        publisher = self._publisher()
        ref = publisher.publish(
            [{"path": "a.txt", "kind": "change", "data": b"one"}],
            trigger_id="opaque-host-trigger",
            coverage="complete",
        )
        self.assertEqual(ref.seq, 1)
        self.assertTrue(ref.root.startswith("sha256:"))
        self.assertEqual(publisher.generation, 1)
        self.assertEqual(ref.manifest_oid, ref.root)
        self.assertEqual(ref.coverage, "complete")
        self.assertEqual(publisher.last_outcome.status, "published")
        self.assertEqual(publisher.last_outcome.record["trigger"], "opaque-host-trigger")
        self.assertIsNone(publisher.five_timepoint_legacy(publisher.last_outcome.record))
        self.assertEqual(len(publisher._storage._checkpoints), 1)
        self.assertIsNotNone(publisher._storage.read_root())
        self.assertEqual(len(publisher._storage.read_root()), 32)

        second = publisher.publish([{"path": "b.txt", "kind": "add", "data": b"two"}])
        self.assertEqual(second.seq, 2)
        self.assertEqual(publisher.generation, 2)

    def test_seq_idempotent_and_diverged(self) -> None:
        publisher = self._publisher()
        first = publisher.publish([{"path": "a", "kind": "change", "data": b"one"}], seq=1)
        noop = publisher.publish([], seq=1)
        self.assertEqual(noop.root, first.root)
        self.assertEqual(publisher.last_outcome.status, "noop")
        self.assertEqual(len(publisher._storage._checkpoints), 1)

        with self.assertRaises(CuiError) as ctx:
            publisher.publish([{"path": "b", "kind": "add", "data": b"two"}], seq=1)
        self.assertEqual(ctx.exception.code, "CUI-E-303")
        self.assertTrue(publisher.diverged)


class RollbackTests(unittest.TestCase):
    def _executor(self, fs: _FakeFs, epoch: float = 1_700_000_000.0):
        return RollbackExecutor(
            fs=fs,
            cas=_MemoryCas(),
            clock=_FixedClock(epoch),
            journal=Journal(_MemoryStorage()),
        )

    def test_applied_conflict_skipped_and_capability_single_use(self) -> None:
        fs = _FakeFs({"a": b"new-a", "b": b"new-b", "c": b"new-c"})
        executor = self._executor(fs)
        now = 1_700_000_000.0
        capability = Capability(
            capability_id="cap-1",
            root="r1",
            paths=("a", "b", "c", "d"),
            expires_at=now + 60,
        )
        reverse = {
            "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")},
            "b": {"kind": "unlink", "result_hash": None},
            "c": {"kind": "write", "data": b"old-c", "result_hash": _oid(b"old-c")},
        }
        expected = {
            "a": _oid(b"new-a"),
            "b": _oid(b"new-b"),
            "c": _oid(b"wrong"),
        }
        result = executor.execute(
            capability, ["a", "b", "c", "d"], expected, reverse_deltas=reverse
        )
        self.assertEqual(result["applied"], ["a", "b"])
        self.assertEqual([item["path"] for item in result["conflict"]], ["c"])
        self.assertEqual(result["conflict"][0]["reason"], "guard_mismatch")
        self.assertEqual(result["skipped"], [{"path": "d", "reason": "no_delta"}])
        self.assertEqual(fs.files["a"], b"old-a")
        self.assertNotIn("b", fs.files)

        with self.assertRaises(CuiError) as ctx:
            executor.execute(capability, ["a"], reverse_deltas=reverse)
        self.assertEqual(ctx.exception.code, "CUI-E-401")

    def test_capability_expiry_root_and_path_binding(self) -> None:
        fs = _FakeFs({"a": b"new-a"})
        executor = self._executor(fs)
        now = 1_700_000_000.0
        reverse = {"a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")}}

        expired = Capability("cap-exp", "r1", ("a",), now - 1)
        with self.assertRaises(CuiError) as ctx:
            executor.execute(expired, ["a"], {"a": _oid(b"new-a")}, reverse_deltas=reverse)
        self.assertEqual(ctx.exception.code, "CUI-E-401")

        wrong_root = Capability("cap-root", "r2", ("a",), now + 60)
        with self.assertRaises(CuiError) as ctx:
            executor.execute(
                wrong_root,
                ["a"],
                {"a": _oid(b"new-a")},
                reverse_deltas=reverse,
                target_root="r1",
            )
        self.assertEqual(ctx.exception.code, "CUI-E-406")

        unbound = Capability("cap-path", "r1", ("a",), now + 60)
        with self.assertRaises(CuiError) as ctx:
            executor.execute(unbound, ["x"], reverse_deltas=reverse)
        self.assertEqual(ctx.exception.code, "CUI-E-406")

        protected = Capability("cap-prot", "r1", ("public/x",), now + 60)
        with self.assertRaises(CuiError) as ctx:
            executor.execute(protected, ["public/x"], reverse_deltas={"public/x": {"kind": "unlink"}})
        self.assertEqual(ctx.exception.code, "CUI-E-404")


class PolicyTests(unittest.TestCase):
    def test_theta_only_three_keys_and_derivation(self) -> None:
        theta = validate_theta({"density": 0.0625, "mandatory_checkpoints": ["tp_a", "tp_b"]})
        self.assertEqual(set(theta), {"density", "explore_budget", "risk_gain"})
        self.assertAlmostEqual(theta["density"], 0.0625)
        view = validate_theta_ex({"density": 0.0625})
        self.assertAlmostEqual(view.D_hours, 4.0)
        self.assertEqual(view.clamp_log, ())

    def test_theta_clamp_and_invalid(self) -> None:
        high = validate_theta_ex({"density": 1e9})
        self.assertAlmostEqual(high.D_hours, 0.25)
        self.assertTrue(high.clamp_log)

        low = validate_theta_ex({"density": 1e-9})
        self.assertAlmostEqual(low.D_hours, 168.0)
        self.assertTrue(low.clamp_log)

        for bad in (float("nan"), float("inf"), float("-inf"), 0, -1):
            with self.subTest(bad=bad):
                with self.assertRaises(CuiError) as ctx:
                    validate_theta({"density": bad})
                self.assertEqual(ctx.exception.code, "CUI-E-100")

    def test_ig7_reduction_is_rejected(self) -> None:
        with self.assertRaises(CuiError) as ctx:
            validate_theta(
                {"density": 0.0625, "mandatory_checkpoints": ["tp_a"]},
                mandatory_checkpoints={"tp_a", "tp_b"},
            )
        self.assertEqual(ctx.exception.code, "CUI-E-407")

    def test_risk_is_parameterized(self) -> None:
        params = RiskPolicyParams(a=1.0, b=0.0)
        self.assertAlmostEqual(r_of_d(4.0, params), 0.25)


class RetentionTests(unittest.TestCase):
    def test_policy_fields_are_distinct(self) -> None:
        policy = RetentionPolicy()
        self.assertEqual(policy.keep_last_n_roots, 256)
        self.assertEqual(policy.keep_versions_per_path, 7)
        self.assertNotEqual(policy.keep_last_n_roots, policy.keep_versions_per_path)
        self.assertEqual(policy.to_dict()["keep_last_n_roots"], 256)
        cloned = policy.with_overrides(keep_last_n_roots=10)
        self.assertEqual(cloned.keep_last_n_roots, 10)
        self.assertEqual(cloned.keep_versions_per_path, 7)

    def test_single_flight_defers_not_preempts(self) -> None:
        scheduler = RetentionScheduler(RetentionPolicy(), clock=_FixedClock())
        inner: list[dict[str, Any]] = []

        def reenter(plan) -> None:
            inner.append(scheduler.run([], 1_700_000_000.0))

        result = scheduler.run([], 1_700_000_000.0, on_plan=reenter)
        self.assertFalse(result["deferred"])
        self.assertTrue(inner[0]["deferred"])
        self.assertEqual(inner[0]["code"], "CUI-E-508")
        self.assertEqual(scheduler.runs, 1)
        self.assertEqual(scheduler.deferred, 1)


class RuntimeTests(unittest.TestCase):
    def _runtime(self):
        storage = _MemoryStorage()
        tree = _FakeTree()
        cas = _MemoryCas()
        clock = _FixedClock()
        host = _FakeHost()
        settings = _FakeSettings()
        telemetry = _FakeTelemetry()
        governance = _FakeGovernance()
        fs = _FakeFs({"a": b"one"})
        runtime = WorkspaceRuntime(
            tree=tree,
            cas=cas,
            storage=storage,
            clock=clock,
            host=host,
            settings=settings,
            governance=governance,
            telemetry=telemetry,
            fs=fs,
            retention_policy=RetentionPolicy(),
        )
        return runtime, {
            "storage": storage,
            "tree": tree,
            "cas": cas,
            "clock": clock,
            "host": host,
            "settings": settings,
            "telemetry": telemetry,
            "governance": governance,
            "fs": fs,
        }

    def test_degraded_then_ready(self) -> None:
        runtime, fakes = self._runtime()
        status = runtime.attach()
        self.assertEqual(status["state"], "ready")

        runtime.report_health(False, "io")
        runtime.report_health(False, "io")
        self.assertEqual(runtime.state, "ready")
        runtime.report_health(False, "io")
        self.assertEqual(runtime.state, "degraded")
        self.assertFalse(runtime.status()["revert_enabled"])

        with self.assertRaises(CuiError) as ctx:
            runtime.issue_capability({"paths": ["a"]})
        self.assertEqual(ctx.exception.code, "CUI-E-506")
        with self.assertRaises(CuiError) as ctx:
            runtime.checkpoint()
        self.assertEqual(ctx.exception.code, "CUI-E-506")

        runtime.report_health(True)
        runtime.report_health(True)
        self.assertEqual(runtime.state, "degraded")
        runtime.report_health(True)
        self.assertEqual(runtime.state, "ready")

        ref = runtime.checkpoint(trigger_id="opaque")
        self.assertEqual(ref.seq, 1)
        capability = runtime.issue_capability({"paths": ["a"], "ttl_ms": 60_000})
        self.assertTrue(runtime.verify_capability(capability)["valid"])
        self.assertTrue(fakes["governance"].checkpoints)

    def test_oob_attribution_and_idempotency(self) -> None:
        runtime, fakes = self._runtime()
        fakes["host"].attribution_value = "out_of_band"
        runtime.attach()
        event = HostEvent(
            event_type="fs.changed",
            ts="1700000000000",
            source="watcher",
            source_seq=1,
            workspace_id="ws-test",
            payload={"path": "a"},
            attribution="unknown",
            idempotency_key="evt-1",
        )
        first = runtime.ingest(event)
        self.assertTrue(first["oob"])
        self.assertEqual(first["attribution"], "out_of_band")
        self.assertEqual(first["q_event"], 1)
        self.assertEqual(runtime.journal.records[-1]["attribution"], "out_of_band")

        second = runtime.ingest(event)
        self.assertTrue(second["dedup"])
        self.assertEqual(len(runtime.journal.records), 1)
        self.assertTrue(any(name == "oob_event" for name, _, _ in fakes["telemetry"].events))

    def test_checkpoint_ref_and_verify(self) -> None:
        runtime, fakes = self._runtime()
        runtime.attach()
        event = HostEvent(
            event_type="fs.changed",
            ts="1700000000000",
            source="watcher",
            source_seq=1,
            workspace_id="ws-test",
            payload={"path": "a", "op": "change", "data": b"one"},
            attribution="in_band",
            idempotency_key="evt-checkpoint",
        )
        runtime.ingest(event)
        ref = runtime.checkpoint(trigger_id="opaque")
        self.assertEqual(ref.seq, 1)
        self.assertEqual(
            set(runtime.checkpoint_ref().full()),
            {"root", "seq", "manifest_oid", "coverage"},
        )
        self.assertEqual(runtime.verify(["a"])["ok"], True)
        self.assertEqual(runtime.healthz()["state"], "ready")
        self.assertTrue(fakes["governance"].checkpoints)

    def test_settings_theta_is_validated(self) -> None:
        runtime, _ = self._runtime()
        runtime.attach()
        runtime.checkpoint(trigger_id="opaque")
        updated = runtime.put_settings(
            {"theta": {"density": 0.0625, "mandatory_checkpoints": ["tp_a", "tp_b"]}}
        )
        self.assertEqual(set(updated["theta"]), {"density", "explore_budget", "risk_gain"})
        with self.assertRaises(CuiError) as ctx:
            runtime.put_settings(
                {"theta": {"density": 0.0625, "mandatory_checkpoints": ["tp_a"]}}
            )
        self.assertEqual(ctx.exception.code, "CUI-E-407")


class RedFirstTests(unittest.TestCase):
    def test_wrong_expectations_raise_assertion_error(self) -> None:
        with self.assertRaises(AssertionError):
            self.assertEqual(classify_coverage(5, 5, 5, 5, {"a"}, {"a"}), "partial")
        with self.assertRaises(AssertionError):
            self.assertEqual(validate_theta({"density": 0.0625})["density"], 999)
        with self.assertRaises(AssertionError):
            self.assertEqual(crc32c(b"123456789"), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
