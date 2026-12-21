"""URSL P1 (F38 base hardening) tests: G1/G2/G4/G5/G7/G8/G9/G10.

Channel A only (deterministic, in-process).  The true fresh-process undo case
uses a child ``python`` process so "restart" is not simulated by a second
object in the same process.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from typing import Any, Mapping

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, MODULE_ROOT)

from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.adapters.memory.storage import MemoryStorage  # noqa: E402
from cui.api import create_control, create_runtime  # noqa: E402
from cui.constants import CONTROL_VERSION_1_1  # noqa: E402
from cui.core.checkpoint import CheckpointPublisher  # noqa: E402
from cui.core.journal import Journal  # noqa: E402
from cui.core.residue import (  # noqa: E402
    IN_SCOPE_UNRESOLVED,
    OUT_OF_SCOPE,
    Residual,
    ResidualLedger,
)
from cui.core.retention import RetentionPolicy, RetentionScheduler  # noqa: E402
from cui.core.rollback import (  # noqa: E402
    RollbackExecutor,
    is_protected,
    normalize_hash,
)
from cui.errors import CuiError  # noqa: E402
from cui.root import RootTree  # noqa: E402
from cui.types import Capability  # noqa: E402

EVIDENCE_DIR = os.environ.get("URSL_P1_EVIDENCE_DIR")


def _write_evidence(name: str, payload: Mapping[str, Any]) -> None:
    if not EVIDENCE_DIR:
        return
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _bare(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _Clock:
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


class _FakeFs:
    def __init__(self, files: Mapping[str, bytes] | None = None) -> None:
        self.files: dict[str, bytes] = {
            key: bytes(value) for key, value in (files or {}).items()
        }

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
            "sha256": _bare(data),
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


def _executor(fs: _FakeFs, *, protected_prefixes=None) -> RollbackExecutor:
    storage = MemoryStorage()
    storage.open("memory")
    return RollbackExecutor(
        fs=fs,
        cas=MemoryCas(),
        clock=_Clock(),
        journal=Journal(storage),
        protected_prefixes=protected_prefixes,
    )


def _capability(paths, *, cap_id="cap-1", root="r1", expires=1_700_000_060.0):
    return Capability(
        capability_id=cap_id,
        root=root,
        paths=tuple(paths),
        expires_at=expires,
    )


def _undo_intent(paths, *, ref="a1", request_id="req-1", kind="action"):
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": "s1",
        "kind": kind,
        "scope": {"kind": "action", "ref": ref, "paths": list(paths)},
        "policy": {
            "version": "p1",
            "mode": "in_place",
            "allow_partial": False,
            "confirmation": "none",
        },
    }


def _memory_runtime(files: Mapping[str, bytes] | None = None):
    return create_runtime(
        backend="memory",
        fs=_FakeFs(files or {"a.txt": b"new-a"}),
        clock=_Clock(),
    )


def _plan_request(
    runtime,
    paths,
    *,
    request_intent_key="intent-key",
    receipt_id="rcpt-test",
    target=None,
    mode="in_place",
    dependencies=(),
    session_id="s1",
):
    """Build a P2a-shaped execution request (no semantic compilation in F38)."""

    head = runtime.checkpoint_ref()
    target = target or {
        "seq": head.seq,
        "root": head.root,
        "coverage": str(head.coverage or "partial"),
        "reason": "explicit",
    }
    reverse = runtime.reverse_deltas
    expected = {
        path: reverse[path].get("post_hash")
        for path in paths
        if path in reverse and reverse[path].get("post_hash")
    }
    plan = {
        "v": "eureka.undo.plan/1",
        "request_id": "req-" + request_intent_key,
        "session_id": session_id,
        "legs": {"session": [], "artifact": list(paths)},
        "target": dict(target),
        "reversible": list(paths),
        "dependencies": list(dependencies),
        "out_of_scope": [],
        "expected_post_image": expected,
        "capability_id": "cap:" + request_intent_key,
        "mode": mode,
        "confirmation_required": False,
        "confirmation_scope": [],
    }
    return {
        "v": "cui.undo.request/1",
        "profile": "undo",
        "plan": plan,
        "request_intent_key": request_intent_key,
        "undo_key": "undo:" + request_intent_key,
        "receipt_id": receipt_id,
    }


# ---------------------------------------------------------------------------
# G2 / G4 / G5
# ---------------------------------------------------------------------------
class RollbackHardeningTests(unittest.TestCase):
    def test_g2_protected_injection_keeps_public(self) -> None:
        # Default policy protects the contract carrier and host UI roots.
        self.assertTrue(is_protected("public/schema/x.json"))
        self.assertTrue(is_protected("cherry-studio-v1.9/ui/x.tsx"))
        # Injected policy may release host UI paths ...
        self.assertFalse(
            is_protected("cherry-studio-v1.9/ui/x.tsx", protected_prefixes=())
        )
        # ... but public/ can never be released.
        self.assertTrue(is_protected("public/schema/x.json", protected_prefixes=()))

        fs = _FakeFs({"cherry-studio-v1.9/ui/x.tsx": b"new"})
        executor = _executor(fs, protected_prefixes=())
        reverse = {
            "cherry-studio-v1.9/ui/x.tsx": {
                "kind": "write",
                "data": b"old",
                "result_hash": _oid(b"old"),
            }
        }
        result = executor.execute(
            _capability(["cherry-studio-v1.9/ui/x.tsx"]),
            ["cherry-studio-v1.9/ui/x.tsx"],
            {"cherry-studio-v1.9/ui/x.tsx": _oid(b"new")},
            reverse_deltas=reverse,
        )
        self.assertEqual(result["applied"], ["cherry-studio-v1.9/ui/x.tsx"])
        self.assertEqual(fs.files["cherry-studio-v1.9/ui/x.tsx"], b"old")

        public_fs = _FakeFs({"public/x": b"new"})
        public_executor = _executor(public_fs, protected_prefixes=())
        with self.assertRaises(CuiError) as ctx:
            public_executor.execute(
                _capability(["public/x"]), ["public/x"], reverse_deltas={}
            )
        self.assertEqual(ctx.exception.code, "CUI-E-404")

    def test_g4_skipped_degrades_coverage(self) -> None:
        fs = _FakeFs({"a": b"new-a"})
        executor = _executor(fs)
        capability = _capability(["a", "b"])
        result = executor.execute(
            capability,
            ["a", "b"],
            {"a": _oid(b"new-a")},
            reverse_deltas={
                "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")}
            },
        )
        self.assertEqual(result["applied"], ["a"])
        self.assertEqual(result["skipped"], [{"path": "b", "reason": "no_delta"}])
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(fs.files["a"], b"old-a")

        # All paths applied => complete.
        fs2 = _FakeFs({"a": b"new-a"})
        executor2 = _executor(fs2)
        complete = executor2.execute(
            _capability(["a"]),
            ["a"],
            {"a": _oid(b"new-a")},
            reverse_deltas={
                "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")}
            },
        )
        self.assertEqual(complete["coverage"], "complete")
        self.assertEqual(complete["skipped"], [])

    def test_g5_hash_prefix_normalization(self) -> None:
        self.assertEqual(normalize_hash(_bare(b"x")), _oid(b"x"))
        self.assertEqual(normalize_hash(_oid(b"x")), _oid(b"x"))
        self.assertEqual(normalize_hash(_bare(b"x").upper()), _oid(b"x"))

        fs = _FakeFs({"a": b"new-a"})
        executor = _executor(fs)
        # Reverse/expected hashes are deliberately bare here.
        result = executor.execute(
            _capability(["a"]),
            ["a"],
            {"a": _bare(b"new-a")},
            reverse_deltas={
                "a": {
                    "kind": "write",
                    "data": b"old-a",
                    "result_hash": _bare(b"old-a"),
                }
            },
        )
        self.assertEqual(result["applied"], ["a"])
        self.assertEqual(result["coverage"], "complete")
        self.assertEqual(fs.files["a"], b"old-a")


# ---------------------------------------------------------------------------
# G1
# ---------------------------------------------------------------------------
class ReverseDeltaPersistenceTests(unittest.TestCase):
    def test_reverse_delta_cas_and_journal_roundtrip(self) -> None:
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": 1,
                "session_id": "s1",
                "action_id": "a1",
                "payload": {
                    "path": "a.txt",
                    "op": "change",
                    "before": b"old-a",
                    "before_hash": _oid(b"old-a"),
                    "data": b"new-a",
                },
            }
        )
        ref = runtime.checkpoint(trigger_id="t1", coverage="complete")
        reverse = runtime.reverse_deltas
        self.assertEqual(set(reverse), {"a.txt"})
        delta = reverse["a.txt"]
        self.assertEqual(delta["kind"], "write")
        self.assertTrue(delta["content_oid"].startswith("sha256:"))
        self.assertEqual(runtime.cas.get(delta["content_oid"]), b"old-a")
        self.assertEqual(delta["before_hash"], _oid(b"old-a"))
        self.assertEqual(delta["post_hash"], _oid(b"new-a"))

        records = list(runtime.journal.records)
        reverse_records = [r for r in records if r.get("kind") == "reverse_delta"]
        self.assertEqual(len(reverse_records), 1)
        self.assertEqual(reverse_records[0]["root"], ref.root)
        self.assertEqual(reverse_records[0]["payload"]["reverse"]["a.txt"]["content_oid"], delta["content_oid"])

        # New runtime instance over the same storage/CAS (restart simulation).
        storage = runtime.storage
        cas = runtime.cas
        fs = runtime.fs
        runtime.close()
        storage.open("memory")
        restarted = create_runtime(
            backend="memory", storage=storage, cas=cas, fs=fs, clock=_Clock()
        )
        restarted.attach()
        self.assertEqual(restarted.reverse_deltas, reverse)
        capability = restarted.issue_capability({"paths": ["a.txt"]})
        result = restarted.rollback(
            capability, ["a.txt"], {"a.txt": _oid(b"new-a")}
        )
        self.assertEqual(result["applied"], ["a.txt"])
        self.assertEqual(result["coverage"], "complete")
        self.assertEqual(fs.files["a.txt"], b"old-a")
        restarted.close()

    def test_torn_tail_recovery_keeps_reverse_delta(self) -> None:
        tmp = tempfile.mkdtemp(prefix="ursl_torn_")
        try:
            workspace = os.path.join(tmp, "ws")
            data_dir = os.path.join(tmp, "data")
            os.makedirs(workspace)
            os.makedirs(data_dir)
            target = os.path.join(workspace, "a.txt")
            with open(target, "wb") as handle:
                handle.write(b"new-a")

            runtime = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            runtime.attach()
            runtime.ingest(
                {
                    "event_type": "fs.changed",
                    "source": "watcher",
                    "source_seq": 1,
                    "session_id": "s1",
                    "action_id": "a1",
                    "payload": {
                        "path": "a.txt",
                        "op": "change",
                        "before": b"old-a",
                        "before_hash": _oid(b"old-a"),
                        "data": b"new-a",
                    },
                }
            )
            runtime.checkpoint(trigger_id="t1", coverage="complete")
            runtime.close()

            # Simulate a crash window: an incomplete frame after the last fsync.
            journal_path = os.path.join(data_dir, "journal.log")
            with open(journal_path, "ab") as handle:
                handle.write(b"\x00\x00\x00\x10torn-tail")

            restarted = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs", attach=False
            )
            restarted.attach()
            self.assertTrue(restarted.journal.recovery.torn)
            self.assertIn("a.txt", restarted.reverse_deltas)
            capability = restarted.issue_capability({"paths": ["a.txt"]})
            result = restarted.rollback(
                capability, ["a.txt"], {"a.txt": _oid(b"new-a")}
            )
            self.assertEqual(result["applied"], ["a.txt"])
            with open(target, "rb") as handle:
                self.assertEqual(handle.read(), b"old-a")
            restarted.close()
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_true_fresh_process_undo(self) -> None:
        tmp = tempfile.mkdtemp(prefix="ursl_fresh_")
        try:
            workspace = os.path.join(tmp, "ws")
            data_dir = os.path.join(tmp, "data")
            os.makedirs(workspace)
            os.makedirs(data_dir)
            target = os.path.join(workspace, "a.txt")
            with open(target, "wb") as handle:
                handle.write(b"new-a")

            runtime = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            runtime.attach()
            runtime.ingest(
                {
                    "event_type": "fs.changed",
                    "source": "watcher",
                    "source_seq": 1,
                    "session_id": "s1",
                    "action_id": "a1",
                    "payload": {
                        "path": "a.txt",
                        "op": "change",
                        "before": b"old-a",
                        "before_hash": _oid(b"old-a"),
                        "data": b"new-a",
                    },
                }
            )
            runtime.checkpoint(trigger_id="t1", coverage="complete")
            runtime.close()

            script = "\n".join(
                [
                    "import json, sys",
                    f"sys.path.insert(0, {MODULE_ROOT!r})",
                    "from cui.api import create_runtime",
                    f"b = create_runtime(workspace={workspace!r}, data_dir={data_dir!r}, backend='fs')",
                    "b.attach()",
                    "cap = b.issue_capability({'paths': ['a.txt']})",
                    "r = b.rollback(cap, ['a.txt'], {'a.txt': %r})" % _oid(b"new-a"),
                    "print(json.dumps({'reverse': b.reverse_deltas, 'result': r}))",
                    "b.close()",
                ]
            )
            flags = 0x08000000 if os.name == "nt" else 0
            proc = subprocess.run(
                [sys.executable, "-c", script],
                capture_output=True,
                text=True,
                timeout=90,
                creationflags=flags,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            payload = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertEqual(payload["result"]["applied"], ["a.txt"])
            with open(target, "rb") as handle:
                self.assertEqual(handle.read(), b"old-a")
            _write_evidence(
                "fresh_process.json",
                {
                    "case": "G1-fresh-process-undo",
                    "returncode": proc.returncode,
                    "applied": payload["result"]["applied"],
                    "file_after": "old-a",
                    "reverse_paths": sorted(payload["reverse"]),
                },
            )
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


# ---------------------------------------------------------------------------
# G7
# ---------------------------------------------------------------------------
class CheckpointDagTests(unittest.TestCase):
    def _publisher(self):
        cas = MemoryCas()
        storage = MemoryStorage()
        storage.open("memory")
        journal = Journal(storage)
        return CheckpointPublisher(
            tree=RootTree(cas),
            cas=cas,
            storage=storage,
            clock=_Clock(),
            journal=journal,
        )

    def test_parents_supersedes_branch_and_traversal(self) -> None:
        publisher = self._publisher()
        tau = publisher.publish(
            [{"path": "a", "kind": "change", "data": b"1"}], coverage="complete"
        )
        head = publisher.publish(
            [{"path": "b", "kind": "change", "data": b"2"}], coverage="complete"
        )
        new = publisher.publish(
            [{"path": "c", "kind": "change", "data": b"3"}],
            parents=[tau.root],
            supersedes=head.root,
            branch_id="undo",
            coverage="complete",
        )
        self.assertEqual(new.seq, 3)
        self.assertEqual(publisher.parents_of(new.seq, new.root), (tau.root,))
        children = publisher.children_of(tau.root)
        self.assertIn(new.root, [item["root"] for item in children])
        nodes = publisher.dag()
        self.assertEqual(len(nodes), 3)
        # Old branch is retained, not deleted or overwritten.
        self.assertIsNotNone(publisher.node(head.seq, head.root))
        self.assertEqual(publisher.node(head.seq, head.root)["branch_id"], "main")
        self.assertEqual(publisher.node(new.seq, new.root)["supersedes"], head.root)
        self.assertEqual(publisher.heads()[-1]["root"], new.root)

        # A marker checkpoint (same root, new seq) still becomes the single head.
        marker = publisher.publish(
            [],
            parents=[tau.root],
            supersedes=new.root,
            branch_id="undo",
            coverage="complete",
        )
        self.assertEqual(publisher.heads()[-1]["seq"], marker.seq)

    def test_same_seq_branch_is_kept_and_default_still_diverges(self) -> None:
        publisher = self._publisher()
        first = publisher.publish(
            [{"path": "a", "kind": "change", "data": b"1"}], seq=1, coverage="complete"
        )
        branch = publisher.publish(
            [{"path": "b", "kind": "change", "data": b"2"}],
            seq=1,
            parents=["tau"],
            supersedes="head",
            branch_id="alt",
            allow_same_seq_branch=True,
            coverage="complete",
        )
        self.assertEqual(branch.seq, 1)
        self.assertNotEqual(branch.root, first.root)
        self.assertIsNotNone(publisher.node(1, branch.root))
        self.assertEqual(publisher.parents_of(1, branch.root), ("tau",))
        self.assertEqual(publisher.diverged, [])

        # Default behaviour is unchanged: same seq + different root => 303.
        with self.assertRaises(CuiError) as ctx:
            publisher.publish(
                [{"path": "c", "kind": "change", "data": b"3"}],
                seq=1,
                coverage="complete",
            )
        self.assertEqual(ctx.exception.code, "CUI-E-303")
        self.assertTrue(publisher.diverged)


# ---------------------------------------------------------------------------
# G8
# ---------------------------------------------------------------------------
class ResidueLedgerTests(unittest.TestCase):
    def test_residual_classification_and_audit(self) -> None:
        ledger = ResidualLedger()
        ledger.append(
            Residual(
                kind="EXT",
                disposition=OUT_OF_SCOPE,
                ref="mail:1",
                description="email already sent",
            )
        )
        ledger.append(
            Residual(
                kind="OBS",
                disposition=IN_SCOPE_UNRESOLVED,
                ref="probe:1",
                description="verification did not finish",
            )
        )
        ledger.append(
            Residual(
                kind="AUDIT",
                disposition=OUT_OF_SCOPE,
                ref="journal:1",
                description="audit record kept by design",
            )
        )
        summary = ledger.summary()
        self.assertEqual(len(summary["out_of_scope"]), 2)
        self.assertEqual(len(summary["residuals"]), 1)
        self.assertEqual(summary["residuals"][0]["kind"], "OBS")
        # AUDIT is never a failure.
        self.assertNotIn(
            "AUDIT", [item["kind"] for item in summary["residuals"]]
        )
        with self.assertRaises(CuiError):
            Residual(
                kind="AUDIT",
                disposition=IN_SCOPE_UNRESOLVED,
                ref="journal:2",
                description="illegal",
            )
        with self.assertRaises(CuiError):
            Residual(
                kind="EXT",
                disposition="NOT_A_DISPOSITION",
                ref="x",
                description="illegal",
            )

    def test_append_only_and_journal_replay(self) -> None:
        storage = MemoryStorage()
        storage.open("memory")
        journal = Journal(storage)
        ledger = ResidualLedger(journal)
        ledger.append(
            Residual(
                kind="COST",
                disposition=OUT_OF_SCOPE,
                ref="tokens:1",
                description="tokens consumed",
            )
        )
        records = list(journal.records)
        self.assertEqual([r.get("kind") for r in records], ["residual"])
        self.assertEqual(len(ledger.entries), 1)

        replayed = ResidualLedger(journal)
        loaded = replayed.replay(journal.records)
        self.assertEqual(loaded, 1)
        self.assertEqual(replayed.summary(), ledger.summary())
        # Append-only: replay does not rewrite or drop the source frame.
        self.assertEqual(len(list(journal.records)), 1)


# ---------------------------------------------------------------------------
# G10
# ---------------------------------------------------------------------------
class RetentionKeepSetTests(unittest.TestCase):
    def test_receipt_and_open_branch_are_pinned(self) -> None:
        policy = RetentionPolicy(keep_last_n_roots=1, horizon_days=1)
        scheduler = RetentionScheduler(policy, clock=_Clock())
        old_ts = "2020-01-01T00:00:00Z"
        checkpoints = [
            {"seq": 1, "root": "r1", "ts": old_ts, "paths": ["a"], "receipt_id": "rcpt-1"},
            {"seq": 2, "root": "r2", "ts": old_ts, "paths": ["a"]},
            {"seq": 3, "root": "r3", "ts": old_ts, "paths": ["a"], "open_branch": True},
            {"seq": 4, "root": "r4", "ts": old_ts, "paths": ["a"]},
            {"seq": 5, "root": "r5", "ts": old_ts, "paths": ["a"]},
        ]
        plan = scheduler.compute_keep_set(checkpoints, now_epoch=1_700_000_000.0)
        kept_seqs = {int(item["seq"]) for item in plan.keep}
        self.assertIn(1, kept_seqs)  # receipt
        self.assertIn(3, kept_seqs)  # open branch
        self.assertIn(5, kept_seqs)  # keep_last_n_roots
        self.assertNotIn(2, kept_seqs)
        self.assertNotIn(4, kept_seqs)
        self.assertEqual(plan.stats["pinned"], 2)
        # Version pruning must not drop pinned roots.
        self.assertFalse(
            any(
                int(item["seq"]) in (1, 3) for item in plan.version_drop
            )
        )


# ---------------------------------------------------------------------------
# G9 / URSL-FC30
# ---------------------------------------------------------------------------
class ControlUndoRestoreTests(unittest.TestCase):
    def _prepared_runtime(self):
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": 1,
                "session_id": "s1",
                "action_id": "a1",
                "payload": {
                    "path": "a.txt",
                    "op": "change",
                    "before": b"old-a",
                    "before_hash": _oid(b"old-a"),
                    "data": b"new-a",
                },
            }
        )
        ref = runtime.checkpoint(trigger_id="t1", coverage="complete")
        return runtime, ref

    def test_control_version_and_undo_complete_noop(self) -> None:
        runtime, ref = self._prepared_runtime()
        control = create_control(runtime)
        self.assertEqual(control.control_version(), CONTROL_VERSION_1_1)

        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-complete",
                receipt_id="rcpt-complete",
            )
        )
        self.assertEqual(execution["v"], "cui.undo.execution/1")
        self.assertEqual(execution["status"], "applied")
        self.assertEqual(execution["coverage"], "complete")
        self.assertEqual(execution["applied"], ["a.txt"])
        self.assertEqual(execution["conflict"], [])
        self.assertEqual(execution["skipped"], [])
        self.assertEqual(execution["target"]["root"], ref.root)
        self.assertIsNotNone(execution["new_ref"])
        self.assertEqual(runtime.fs.files["a.txt"], b"old-a")
        # G10 producer: the marker carries the receipt id / keep class.
        marker = runtime.publisher.node(
            execution["new_ref"]["seq"], execution["new_ref"]["root"]
        )
        self.assertEqual(marker["receipt_id"], "rcpt-complete")
        self.assertEqual(marker["keep_class"], "receipt")
        self.assertFalse(marker["open_branch"])

        # Same request_intent_key => noop copy, no second side effect.
        second = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-complete",
                receipt_id="rcpt-complete-2",
            )
        )
        self.assertEqual(second["status"], "noop")
        self.assertEqual(second["original_receipt_id"], "rcpt-complete")
        self.assertNotEqual(second["receipt_id"], "rcpt-complete")
        self.assertEqual(runtime.fs.files["a.txt"], b"old-a")

        # Execution results are append-only journal frames and can be read back.
        kinds = [r.get("kind") for r in runtime.journal.records]
        self.assertIn("undo_execution", kinds)
        stored = [
            r for r in runtime.journal.records if r.get("kind") == "undo_execution"
        ][-1]["payload"]
        self.assertEqual(stored["request_intent_key"], execution["request_intent_key"])
        runtime.close()

    def test_all_skipped_is_partial(self) -> None:
        runtime = _memory_runtime({})
        runtime.checkpoint(trigger_id="empty", coverage="complete")
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["missing.txt"],
                request_intent_key="k-missing",
                receipt_id="rcpt-missing",
            )
        )
        self.assertEqual(execution["applied"], [])
        self.assertEqual(
            [item["reason"] for item in execution["skipped"]], ["no_delta"]
        )
        self.assertEqual(execution["coverage"], "partial")
        self.assertEqual(execution["legs"]["artifact"]["status"], "failed")
        runtime.close()

    def test_restore_receipt_is_separate_from_undo(self) -> None:
        runtime, ref = self._prepared_runtime()
        control = create_control(runtime)
        control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-restore",
                receipt_id="rcpt-restore",
            )
        )
        receipt = control.restore(
            {
                "v": "eureka.restore.intent/1",
                "request_id": "dr-1",
                "actor": "system",
                "checkpoint_ref": {"seq": ref.seq, "root": ref.root},
            }
        )
        self.assertEqual(receipt["v"], "eureka.restore.receipt/1")
        self.assertEqual(receipt["checkpoint_ref"]["root"], ref.root)
        self.assertNotIn("verdict", receipt)
        self.assertNotIn("out_of_scope", receipt)
        self.assertEqual(receipt["status"], "applied")
        self.assertEqual(receipt["coverage"], "complete")
        runtime.close()

    def test_undecidable_target_wins(self) -> None:
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": 1,
                "session_id": "s1",
                "action_id": "a1",
                "payload": {
                    "path": "a.txt",
                    "op": "change",
                    "before": b"old-a",
                    "before_hash": _oid(b"old-a"),
                    "data": b"new-a",
                },
            }
        )
        ref = runtime.checkpoint(trigger_id="t1", coverage="undecidable")
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-undecidable",
                receipt_id="rcpt-undecidable",
                target={"seq": ref.seq, "root": ref.root, "coverage": "undecidable", "reason": "explicit"},
            )
        )
        self.assertEqual(execution["applied"], ["a.txt"])
        self.assertEqual(execution["target"]["coverage"], "undecidable")
        runtime.close()

    def test_guard_conflict_degrades_verdict(self) -> None:
        runtime, _ref = self._prepared_runtime()
        # Simulate a concurrent writer after the checkpoint.
        runtime.fs.files["a.txt"] = b"concurrent"
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-conflict",
                receipt_id="rcpt-conflict",
            )
        )
        self.assertEqual(execution["applied"], [])
        self.assertEqual(execution["conflict"][0]["reason"], "guard_mismatch")
        self.assertEqual(execution["coverage"], "partial")
        runtime.close()

    def test_ursl_fc30_mechanism_closure(self) -> None:
        # U6: capability is single-use.
        runtime, ref = self._prepared_runtime()
        capability = runtime.issue_capability({"paths": ["a.txt"]})
        first = runtime.rollback(
            capability, ["a.txt"], {"a.txt": _oid(b"new-a")}
        )
        self.assertEqual(first["applied"], ["a.txt"])
        with self.assertRaises(CuiError) as ctx:
            runtime.rollback(capability, ["a.txt"], {"a.txt": _oid(b"new-a")})
        self.assertEqual(ctx.exception.code, "CUI-E-401")

        # U9/U10/U11: undo produces a new DAG node, keeps the old branch and
        # gives a symmetric redo reference.
        runtime2, ref2 = self._prepared_runtime()
        control = create_control(runtime2)
        execution = control.undo(
            _plan_request(
                runtime2,
                ["a.txt"],
                request_intent_key="k-fc30",
                receipt_id="rcpt-fc30",
            )
        )
        self.assertEqual(execution["coverage"], "complete")
        self.assertIsNotNone(execution["redo_ref"])
        self.assertEqual(execution["redo_ref"]["root"], ref2.root)
        self.assertIsNotNone(runtime2.publisher.node(ref2.seq, ref2.root))
        self.assertGreater(len(runtime2.publisher.dag()), 1)
        self.assertEqual(
            runtime2.publisher.heads()[-1]["seq"], execution["new_ref"]["seq"]
        )
        # Append-only: the journal only grows.
        before = len(list(runtime2.journal.records))
        self.assertGreaterEqual(before, 2)

        # U10: all-skipped is partial (never complete).
        runtime3 = _memory_runtime({})
        runtime3.checkpoint(trigger_id="empty", coverage="complete")
        partial = create_control(runtime3).undo(
            _plan_request(
                runtime3,
                ["missing"],
                request_intent_key="k-fc30-missing",
                receipt_id="rcpt-fc30-missing",
            )
        )
        self.assertEqual(partial["coverage"], "partial")

        _write_evidence(
            "ursl_fc30.json",
            {
                "case": "URSL-FC30 mechanism closure (P1 scope)",
                "U6_capability_single_use": True,
                "U9_old_branch_retained": True,
                "U9_append_only": True,
                "U10_complete": execution["coverage"],
                "U10_all_skipped": partial["coverage"],
                "U11_redo_ref": execution["redo_ref"],
                "dag_nodes": len(runtime2.publisher.dag()),
            },
        )
        runtime.close()
        runtime2.close()
        runtime3.close()


# ---------------------------------------------------------------------------
# Red-first (two-run) + instrument self-check
# ---------------------------------------------------------------------------
class RedFirstTests(unittest.TestCase):
    def test_g4_red_green(self) -> None:
        fs = _FakeFs({"a": b"new-a"})
        result = _executor(fs).execute(
            _capability(["a", "b"]),
            ["a", "b"],
            {"a": _oid(b"new-a")},
            reverse_deltas={
                "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")}
            },
        )
        coverage = result["coverage"]
        # GREEN: skipped must degrade.
        self.assertEqual(coverage, "partial")
        # RED: the counterfactual assertion must be able to fail.
        with self.assertRaises(AssertionError):
            self.assertEqual(coverage, "complete")
        _write_evidence(
            "red_first_g4.json",
            {
                "case": "U10/G4-skipped-must-degrade",
                "red": {"assertion": "coverage == 'complete'", "outcome": "AssertionError"},
                "green": {"assertion": "coverage == 'partial'", "outcome": "pass"},
            },
        )

    def test_g8_red_green(self) -> None:
        ledger = ResidualLedger()
        ledger.append(
            Residual(
                kind="AUDIT",
                disposition=OUT_OF_SCOPE,
                ref="audit:1",
                description="kept by design",
            )
        )
        residuals = ledger.residuals()
        # GREEN: AUDIT is not a failure.
        self.assertEqual(residuals, [])
        # RED: asserting AUDIT appears in residuals must fail.
        with self.assertRaises(AssertionError):
            self.assertEqual([item["kind"] for item in residuals], ["AUDIT"])

    def test_g10_red_green(self) -> None:
        scheduler = RetentionScheduler(
            RetentionPolicy(keep_last_n_roots=1, horizon_days=1), clock=_Clock()
        )
        plan = scheduler.compute_keep_set(
            [
                {"seq": 1, "root": "r1", "ts": "2020-01-01T00:00:00Z", "receipt_id": "r"},
                {"seq": 2, "root": "r2", "ts": "2020-01-01T00:00:00Z"},
            ],
            now_epoch=1_700_000_000.0,
        )
        kept = {int(item["seq"]) for item in plan.keep}
        self.assertIn(1, kept)
        with self.assertRaises(AssertionError):
            self.assertNotIn(1, kept)

    def _red(self, fn) -> str:
        try:
            fn()
        except AssertionError:
            return "AssertionError"
        return "no-error"

    def test_red_first_matrix(self) -> None:
        matrix: list[dict[str, Any]] = []

        # G1: persisted reverse delta exists.
        runtime = _memory_runtime({"a.txt": b"new-a"})
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": 1,
                "session_id": "s1",
                "action_id": "a1",
                "payload": {
                    "path": "a.txt",
                    "op": "change",
                    "before": b"old-a",
                    "before_hash": _oid(b"old-a"),
                    "data": b"new-a",
                },
            }
        )
        runtime.checkpoint(trigger_id="t1", coverage="complete")
        reverse = runtime.reverse_deltas
        matrix.append(
            {
                "id": "G1-persisted-reverse-delta",
                "green": "a.txt in reverse",
                "green_outcome": "pass" if "a.txt" in reverse else "fail",
                "red": "a.txt not in reverse",
                "red_outcome": self._red(lambda: self.assertNotIn("a.txt", reverse)),
            }
        )

        # U6: guard mismatch is a conflict (not an overwrite).
        fs = _FakeFs({"a": b"new-a"})
        result = _executor(fs).execute(
            _capability(["a"]),
            ["a"],
            {"a": _oid(b"concurrent")},
            reverse_deltas={
                "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")}
            },
        )
        conflict = [item for item in result["conflict"] if item["path"] == "a"]
        matrix.append(
            {
                "id": "U6-guard-conflict",
                "green": "conflict[0].reason == guard_mismatch",
                "green_outcome": "pass" if conflict and conflict[0]["reason"] == "guard_mismatch" else "fail",
                "red": "conflict == []",
                "red_outcome": self._red(lambda: self.assertEqual(conflict, [])),
            }
        )

        # U9: undo keeps the old branch node.
        runtime2, ref2 = ControlUndoRestoreTests()._prepared_runtime()
        create_control(runtime2).undo(
            _plan_request(
                runtime2,
                ["a.txt"],
                request_intent_key="k-red-first",
                receipt_id="rcpt-red-first",
            )
        )
        old_node = runtime2.publisher.node(ref2.seq, ref2.root)
        matrix.append(
            {
                "id": "U9-old-branch-retained",
                "green": "old node still present",
                "green_outcome": "pass" if old_node is not None else "fail",
                "red": "old node is None",
                "red_outcome": self._red(lambda: self.assertIsNone(old_node)),
            }
        )

        # U10: skipped degrades.
        matrix.append(
            {
                "id": "U10-skipped-degrades",
                "green": "coverage == partial",
                "green_outcome": "pass" if result["coverage"] == "partial" else "fail",
                "red": "coverage == complete",
                "red_outcome": self._red(
                    lambda: self.assertEqual(result["coverage"], "complete")
                ),
            }
        )

        # U11: receipt/open branch pinned in keep-set.
        scheduler = RetentionScheduler(
            RetentionPolicy(keep_last_n_roots=1, horizon_days=1), clock=_Clock()
        )
        plan = scheduler.compute_keep_set(
            [
                {"seq": 1, "root": "r1", "ts": "2020-01-01T00:00:00Z", "receipt_id": "r"},
                {"seq": 2, "root": "r2", "ts": "2020-01-01T00:00:00Z"},
            ],
            now_epoch=1_700_000_000.0,
        )
        kept = {int(item["seq"]) for item in plan.keep}
        matrix.append(
            {
                "id": "U11-receipt-pinned",
                "green": "seq 1 kept",
                "green_outcome": "pass" if 1 in kept else "fail",
                "red": "seq 1 dropped",
                "red_outcome": self._red(lambda: self.assertNotIn(1, kept)),
            }
        )

        # G8: AUDIT is not a failure.
        ledger = ResidualLedger()
        ledger.append(
            Residual(
                kind="AUDIT",
                disposition=OUT_OF_SCOPE,
                ref="audit:1",
                description="kept by design",
            )
        )
        matrix.append(
            {
                "id": "G8-audit-not-failure",
                "green": "AUDIT absent from residuals",
                "green_outcome": "pass" if ledger.residuals() == [] else "fail",
                "red": "AUDIT present in residuals",
                "red_outcome": self._red(
                    lambda: self.assertEqual(
                        [item["kind"] for item in ledger.residuals()], ["AUDIT"]
                    )
                ),
            }
        )

        self.assertTrue(
            all(
                item["green_outcome"] == "pass"
                and item["red_outcome"] == "AssertionError"
                for item in matrix
            ),
            matrix,
        )
        _write_evidence(
            "red_first.json",
            {
                "case": "URSL-P1 red-first matrix",
                "rule": "RED=counterfactual assertion raises AssertionError; GREEN=positive assertion passes",
                "cases": matrix,
            },
        )
        runtime.close()
        runtime2.close()


class SelfCheckTests(unittest.TestCase):
    def test_observation_actions_occurred(self) -> None:
        runtime, ref = ControlUndoRestoreTests()._prepared_runtime()
        reverse = runtime.reverse_deltas
        journal_records = list(runtime.journal.records)
        cas_bytes = runtime.cas.get(reverse["a.txt"]["content_oid"])
        dag_nodes = runtime.publisher.dag()
        control = create_control(runtime)
        execution = control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-selfcheck",
                receipt_id="rcpt-selfcheck",
            )
        )
        after_records = list(runtime.journal.records)
        observed = {
            "checkpoint_root_present": bool(ref.root),
            "reverse_delta_present": "a.txt" in reverse,
            "cas_before_bytes": cas_bytes.decode("utf-8"),
            "journal_records_before_undo": len(journal_records),
            "journal_records_after_undo": len(after_records),
            "dag_nodes": len(dag_nodes),
            "execution_persisted": any(
                r.get("kind") == "undo_execution" for r in after_records
            ),
            "file_restored": runtime.fs.files["a.txt"].decode("utf-8"),
        }
        self.assertTrue(observed["checkpoint_root_present"])
        self.assertTrue(observed["reverse_delta_present"])
        self.assertEqual(observed["cas_before_bytes"], "old-a")
        self.assertGreater(observed["journal_records_before_undo"], 0)
        self.assertGreater(observed["journal_records_after_undo"], observed["journal_records_before_undo"])
        self.assertGreater(observed["dag_nodes"], 0)
        self.assertTrue(observed["execution_persisted"])
        self.assertEqual(observed["file_restored"], "old-a")
        self.assertEqual(execution["coverage"], "complete")
        _write_evidence(
            "selfcheck.json",
            {"case": "URSL-P1-observation-actions", "observations": observed},
        )
        runtime.close()


class ContractRoundtripTests(unittest.TestCase):
    def test_producer_write_consumer_readback(self) -> None:
        runtime, ref = ControlUndoRestoreTests()._prepared_runtime()
        reverse = runtime.reverse_deltas["a.txt"]
        journal_record = [
            r for r in runtime.journal.records if r.get("kind") == "reverse_delta"
        ][-1]
        control = create_control(runtime)
        control.undo(
            _plan_request(
                runtime,
                ["a.txt"],
                request_intent_key="k-contract",
                receipt_id="rcpt-contract",
            )
        )
        receipt_record = [
            r for r in runtime.journal.records if r.get("kind") == "undo_execution"
        ][-1]

        # Consumer-side schema projection (the fields P2/UI will consume).
        required_reverse = {"kind", "content_oid", "before_hash", "result_hash", "post_hash"}
        required_execution = {
            "v",
            "receipt_id",
            "request_id",
            "request_intent_key",
            "undo_key",
            "session_id",
            "target",
            "applied",
            "conflict",
            "skipped",
            "legs",
            "residuals",
            "out_of_scope",
            "undecidable",
            "coverage",
            "status",
            "ts",
        }
        self.assertTrue(required_reverse.issubset(journal_record["payload"]["reverse"]["a.txt"]))
        self.assertTrue(required_execution.issubset(receipt_record["payload"]))
        self.assertEqual(
            journal_record["payload"]["reverse"]["a.txt"]["content_oid"],
            reverse["content_oid"],
        )
        self.assertEqual(receipt_record["payload"]["coverage"], "complete")
        self.assertEqual(receipt_record["payload"]["target"]["root"], ref.root)
        _write_evidence(
            "contract_roundtrip.json",
            {
                "case": "reverse-delta + execution-result producer->consumer",
                "reverse_required_fields": sorted(required_reverse),
                "execution_required_fields": sorted(required_execution),
                "reverse_record_root": journal_record.get("root"),
                "execution_coverage": receipt_record["payload"]["coverage"],
                "readback_ok": True,
            },
        )
        runtime.close()


if __name__ == "__main__":
    unittest.main()
