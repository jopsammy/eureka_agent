# -*- coding: utf-8 -*-
"""URSL single-writer lock / default blocking / preemption regression.

Covers:
- per-worktree cross-process lease: later joiner is read-only, stale takeover;
- ``op.started`` / ``op.finished`` journal frames and crash recovery;
- Undo blocked before any side effect while Recovery is in progress;
- ``priority=preempt`` requests cancellation and waits for a safe point;
- cancellation fence at path boundaries (partial, never mid-write);
- two-process regression: same data dir, one writer, journal stays intact.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest

_TESTS_DIR = os.path.dirname(os.path.abspath(__file__))
_MODULE_ROOT = os.path.dirname(_TESTS_DIR)
_MODULES_ROOT = os.path.dirname(_MODULE_ROOT)
for path in (_TESTS_DIR, _MODULE_ROOT, _MODULES_ROOT):
    if path not in sys.path:
        sys.path.insert(0, path)

from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.api import create_control, create_runtime  # noqa: E402
from cui.core.journal import Journal  # noqa: E402
from cui.core.rollback import RollbackExecutor  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.lock import WriteLock  # noqa: E402
from cui.types import Capability  # noqa: E402
from test_cui_ursl_p1 import (  # noqa: E402
    _Clock,
    _FakeFs,
    _memory_runtime,
    _oid,
    _plan_request,
    _write_evidence,
)

EVIDENCE_DIR = os.environ.get("URSL_LOCK_EVIDENCE_DIR")


def _lock_evidence(name: str, payload: dict) -> None:
    if not EVIDENCE_DIR:
        return
    os.makedirs(EVIDENCE_DIR, exist_ok=True)
    path = os.path.join(EVIDENCE_DIR, name)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")


def _prepared_memory(files=None):
    runtime = _memory_runtime(files or {"a.txt": b"new-a"})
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
    return runtime


def _prepared_two_paths():
    runtime = _memory_runtime({"a.txt": b"new-a", "b.txt": b"new-b"})
    for index, (path, old, new) in enumerate(
        (("a.txt", b"old-a", b"new-a"), ("b.txt", b"old-b", b"new-b")), start=1
    ):
        runtime.ingest(
            {
                "event_type": "fs.changed",
                "source": "watcher",
                "source_seq": index,
                "session_id": "s1",
                "action_id": f"a{index}",
                "payload": {
                    "path": path,
                    "op": "change",
                    "before": old,
                    "before_hash": _oid(old),
                    "data": new,
                },
            }
        )
    runtime.checkpoint(trigger_id="t1", coverage="complete")
    return runtime


def _recovery_request(runtime, paths, key="rec"):
    base = _plan_request(runtime, paths, request_intent_key=key, receipt_id="rcpt-" + key)
    plan = dict(base["plan"])
    plan["v"] = "eureka.recovery.plan/1"
    plan["recovery"] = {"quarantine": False, "reason": "operator"}
    return {
        "v": "cui.undo.request/1",
        "profile": "recovery",
        "plan": plan,
        "request_intent_key": key,
        "undo_key": "recovery:" + key,
        "receipt_id": "rcpt-" + key,
    }


class WriteLockTests(unittest.TestCase):
    def test_later_joiner_is_read_only_and_release_reopens(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "lock.json")
            first = WriteLock(path)
            self.assertTrue(first.acquire().acquired)
            second = WriteLock(path)
            result = second.acquire()
            self.assertFalse(result.acquired)
            self.assertTrue(result.read_only)
            self.assertTrue(second.read_only)
            first.release()
            self.assertTrue(second.acquire().acquired)
            second.release()

    def test_same_process_second_instance_is_read_only(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "lock.json")
            first = WriteLock(path)
            self.assertTrue(first.acquire().acquired)
            second = WriteLock(path)
            result = second.acquire()
            self.assertFalse(result.acquired)
            self.assertEqual(result.reason, "lock_held_in_process")
            first.release()

    def test_stale_takeover_requires_dead_pid_and_old_mtime(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "lock.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(
                    {"pid": 999999, "instance_id": "dead", "worktree": temp}, handle
                )
            old = time.time() - 120
            os.utime(path, (old, old))
            lock = WriteLock(path, lease_ttl_ms=1000)
            result = lock.acquire()
            self.assertTrue(result.acquired)
            self.assertTrue(result.takeover)
            self.assertEqual(result.reason, "takeover_stale")
            lock.release()

    def test_live_holder_is_never_taken_over(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "lock.json")
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(
                    {"pid": os.getpid(), "instance_id": "live", "worktree": temp},
                    handle,
                )
            old = time.time() - 120
            os.utime(path, (old, old))
            lock = WriteLock(path, lease_ttl_ms=1000)
            self.assertFalse(lock.acquire().acquired)
            self.assertTrue(os.path.exists(path))
            os.unlink(path)

    def test_release_foreign_does_not_remove_lock(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            path = os.path.join(temp, "lock.json")
            owner = WriteLock(path)
            self.assertTrue(owner.acquire().acquired)
            foreign = WriteLock(path)
            foreign.release()
            self.assertTrue(os.path.exists(path))
            owner.release()
            self.assertFalse(os.path.exists(path))


class OpJournalTests(unittest.TestCase):
    def test_op_started_finished_frames_are_paired(self) -> None:
        runtime = _prepared_memory()
        try:
            kinds = [record.get("kind") for record in runtime.journal.records]
            self.assertIn("op.started", kinds)
            self.assertIn("op.finished", kinds)
            started = [
                record["payload"]["op_id"]
                for record in runtime.journal.records
                if record.get("kind") == "op.started"
            ]
            finished = [
                record["payload"]["op_id"]
                for record in runtime.journal.records
                if record.get("kind") == "op.finished"
            ]
            self.assertEqual(started, finished)
            self.assertEqual(runtime.abandoned_ops, [])
        finally:
            runtime.close()

    def test_crash_left_op_is_recovered_on_attach(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data_dir = os.path.join(temp, "data")
            os.makedirs(workspace)
            os.makedirs(data_dir)
            runtime = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
            try:
                runtime.runtime._append_op(
                    "op.started", {"op_id": "orphan-1", "kind": "undo"}
                )
            finally:
                runtime.close()

            reopened = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            try:
                self.assertIn(
                    "orphan-1",
                    [op.get("op_id") for op in reopened.abandoned_ops],
                )
                kinds = [record.get("kind") for record in reopened.journal.records]
                self.assertIn("op.recovered", kinds)
            finally:
                reopened.close()


class SerializationTests(unittest.TestCase):
    def test_two_threads_do_not_reach_mutation_together(self) -> None:
        runtime = _prepared_memory()
        control = create_control(runtime)
        errors: list[str] = []
        original = runtime.runtime.issue_capability
        guard = threading.Lock()
        state = {"active": 0, "max_active": 0}

        def wrapped(req=None):
            with guard:
                state["active"] += 1
                state["max_active"] = max(state["max_active"], state["active"])
            try:
                time.sleep(0.2)
                return original(req)
            finally:
                with guard:
                    state["active"] -= 1

        runtime.runtime.issue_capability = wrapped

        def run(name, fn):
            try:
                fn()
            except BaseException as exc:  # noqa: BLE001 - probe records all
                errors.append(f"{name}:{type(exc).__name__}")

        undo_thread = threading.Thread(
            target=run,
            args=(
                "undo",
                lambda: control.undo(_plan_request(runtime, ["a.txt"], request_intent_key="lock-a")),
            ),
        )
        restore_thread = threading.Thread(
            target=run,
            args=(
                "restore",
                lambda: control.restore(
                    {
                        "v": "eureka.restore.intent/1",
                        "request_id": "restore-lock",
                        "actor": "system",
                        "checkpoint_ref": {
                            "seq": runtime.checkpoint_ref().seq,
                            "root": runtime.checkpoint_ref().root,
                        },
                    }
                ),
            ),
        )
        undo_thread.start()
        restore_thread.start()
        undo_thread.join(timeout=10)
        restore_thread.join(timeout=10)

        self.assertEqual(state["max_active"], 1, "two writers overlapped")
        self.assertEqual(errors, [])
        runtime.runtime.journal.recover()
        runtime.close()

    def test_later_joiner_blocks_undo_before_side_effects(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data_dir = os.path.join(temp, "data")
            os.makedirs(workspace)
            with open(os.path.join(workspace, "a.txt"), "wb") as handle:
                handle.write(b"new-a")
            writer = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            try:
                writer.ingest(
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
                writer.checkpoint(trigger_id="t1", coverage="complete")
                joiner = create_runtime(
                    workspace=workspace, data_dir=data_dir, backend="fs"
                )
                try:
                    self.assertTrue(joiner.write_locked)
                    request = _plan_request(
                        joiner, ["a.txt"], request_intent_key="joiner-undo"
                    )
                    result = create_control(joiner).undo(request)
                    self.assertEqual(result["status"], "blocked")
                    self.assertEqual(result["reason"], "write_locked")
                    with open(os.path.join(workspace, "a.txt"), "rb") as handle:
                        self.assertEqual(handle.read(), b"new-a")
                    self.assertFalse(
                        any(
                            record.get("kind") == "undo_execution"
                            for record in joiner.journal.records
                        )
                    )
                    with self.assertRaises(CuiError) as ctx:
                        joiner.ingest(
                            {
                                "event_type": "fs.changed",
                                "source": "watcher",
                                "source_seq": 2,
                                "session_id": "s1",
                                "payload": {"path": "a.txt", "op": "change"},
                            }
                        )
                    self.assertEqual(ctx.exception.code, "CUI-E-216")
                finally:
                    joiner.close()
            finally:
                writer.close()


class DefaultBlockingTests(unittest.TestCase):
    def test_recovery_blocks_undo_without_side_effects(self) -> None:
        runtime = _prepared_memory()
        control = create_control(runtime)
        before_records = len(runtime.journal.records)
        before_file = runtime.fs.files["a.txt"]
        runtime.begin_recovery("manual-recovery")
        try:
            result = control.undo(
                _plan_request(runtime, ["a.txt"], request_intent_key="blocked")
            )
        finally:
            runtime.end_recovery()
        self.assertEqual(result["status"], "blocked")
        self.assertEqual(result["reason"], "recovery_in_progress")
        self.assertEqual(runtime.fs.files["a.txt"], before_file)
        after = [
            record.get("kind")
            for record in runtime.journal.records[before_records:]
        ]
        self.assertNotIn("undo_execution", after)
        runtime.close()

    def test_preempt_waits_for_safe_point_then_runs(self) -> None:
        runtime = _prepared_memory()
        control = create_control(runtime)
        runtime.begin_recovery("active-recovery")

        def reach_safe_point() -> None:
            time.sleep(0.15)
            runtime.end_recovery()

        thread = threading.Thread(target=reach_safe_point)
        thread.start()
        result = control.undo(
            _plan_request(runtime, ["a.txt"], request_intent_key="preempt-wait"),
            priority="preempt",
        )
        thread.join(timeout=5)
        self.assertNotEqual(result["status"], "blocked")
        self.assertTrue(result["preempted"])
        self.assertFalse(runtime.recovery_in_progress)
        self.assertEqual(runtime.fs.files["a.txt"], b"old-a")
        runtime.close()


class PreemptionTests(unittest.TestCase):
    def test_undo_preempt_stops_recovery_at_safe_point(self) -> None:
        runtime = _prepared_two_paths()
        control = create_control(runtime)
        recovery_request = _recovery_request(
            runtime, ["a.txt", "b.txt"], key="rec-preempted"
        )
        undo_request = _plan_request(
            runtime, ["a.txt"], request_intent_key="undo-wins"
        )
        original = runtime.runtime.rollback
        entered = threading.Event()

        def slow_rollback(*args, **kwargs):
            entered.set()
            time.sleep(0.25)
            return original(*args, **kwargs)

        runtime.runtime.rollback = slow_rollback
        results: dict = {}
        errors: list[str] = []

        def run_recovery():
            try:
                results["recovery"] = control.recovery(recovery_request)
            except BaseException as exc:  # noqa: BLE001
                errors.append(f"recovery:{type(exc).__name__}:{exc}")

        thread = threading.Thread(target=run_recovery)
        thread.start()
        self.assertTrue(entered.wait(5))
        undo_result = control.undo(undo_request, priority="preempt")
        thread.join(timeout=10)

        self.assertEqual(errors, [])
        recovery_result = results["recovery"]
        self.assertEqual(recovery_result["status"], "partial")
        self.assertTrue(recovery_result["cancelled"])
        self.assertTrue(recovery_result["superseded_by_undo"])
        self.assertEqual(recovery_result["cancel_reason"], "superseded_by_undo")
        self.assertNotEqual(undo_result["status"], "blocked")
        self.assertTrue(undo_result["preempted"])
        self.assertEqual(runtime.fs.files["a.txt"], b"old-a")
        self.assertEqual(runtime.fs.files["b.txt"], b"new-b")
        self.assertFalse(runtime.recovery_in_progress)
        runtime.close()

    def test_recovery_preempts_in_flight_undo(self) -> None:
        runtime = _prepared_two_paths()
        control = create_control(runtime)
        undo_request = _plan_request(
            runtime, ["a.txt", "b.txt"], request_intent_key="undo-preempted"
        )
        recovery_request = _recovery_request(
            runtime, ["b.txt"], key="recovery-wins"
        )
        original = runtime.runtime.rollback
        entered = threading.Event()

        def slow_rollback(*args, **kwargs):
            entered.set()
            time.sleep(0.25)
            return original(*args, **kwargs)

        runtime.runtime.rollback = slow_rollback
        results: dict = {}
        errors: list[str] = []

        def run_undo():
            try:
                results["undo"] = control.undo(undo_request)
            except BaseException as exc:  # noqa: BLE001
                errors.append(f"undo:{type(exc).__name__}:{exc}")

        thread = threading.Thread(target=run_undo)
        thread.start()
        self.assertTrue(entered.wait(5))
        recovery_result = control.recovery(recovery_request)
        thread.join(timeout=10)

        self.assertEqual(errors, [])
        undo_result = results["undo"]
        self.assertEqual(undo_result["status"], "partial")
        self.assertTrue(undo_result["cancelled"])
        self.assertEqual(undo_result["cancel_reason"], "superseded_by_recovery")
        self.assertEqual(recovery_result["status"], "applied")
        self.assertEqual(runtime.fs.files["a.txt"], b"new-a")
        self.assertEqual(runtime.fs.files["b.txt"], b"old-b")
        runtime.close()


class CancellationFenceTests(unittest.TestCase):
    def test_cancel_between_paths_leaves_partial_result(self) -> None:
        fs = _FakeFs({"a": b"new-a", "b": b"new-b"})
        storage = create_runtime(backend="memory", fs=fs, clock=_Clock()).storage
        executor = RollbackExecutor(
            fs=fs, cas=MemoryCas(), clock=_Clock(), journal=Journal(storage)
        )

        capability = Capability(
            capability_id="cap-a",
            root="r1",
            paths=("a", "b"),
            expires_at=1_700_000_600.0,
        )

        calls = {"n": 0}

        def cancel_check() -> bool:
            calls["n"] += 1
            return calls["n"] > 1

        result = executor.execute(
            capability,
            ["a", "b"],
            {"a": _oid(b"new-a"), "b": _oid(b"new-b")},
            reverse_deltas={
                "a": {"kind": "write", "data": b"old-a", "result_hash": _oid(b"old-a")},
                "b": {"kind": "write", "data": b"old-b", "result_hash": _oid(b"old-b")},
            },
            cancel_check=cancel_check,
        )
        self.assertTrue(result["cancelled"])
        self.assertEqual(result["applied"], ["a"])
        self.assertEqual(result["coverage"], "partial")
        self.assertEqual(fs.files["b"], b"new-b")


_CHILD_SCRIPT = r"""
import json, os, sys, time
sys.path.insert(0, sys.argv[7])
from cui.api import create_control, create_runtime
gate, mode, plan_path, out_path, workspace, data_dir, _root = sys.argv[1:8]
deadline = time.time() + 15
while not os.path.exists(gate):
    if time.time() > deadline:
        raise SystemExit("gate_timeout")
    time.sleep(0.01)
runtime = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
try:
    time.sleep(0.5)
    payload = json.load(open(plan_path, encoding="utf-8"))
    control = create_control(runtime)
    if mode == "undo":
        result = control.undo(payload)
    else:
        result = control.restore(payload["restore"])
    out = {
        "pid": os.getpid(),
        "mode": mode,
        "read_only": bool(runtime.write_locked),
        "status": result.get("status"),
        "reason": result.get("reason"),
        "result": result,
    }
finally:
    runtime.close()
with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
    json.dump(out, handle, ensure_ascii=False, indent=2, sort_keys=True)
"""


class CrossProcessTests(unittest.TestCase):
    def test_two_processes_same_data_dir_serialize(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data_dir = os.path.join(temp, "data")
            os.makedirs(workspace)
            with open(os.path.join(workspace, "a.txt"), "wb") as handle:
                handle.write(b"new-a")

            seed = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
            seed.ingest(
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
            ref = seed.checkpoint(trigger_id="t1", coverage="complete")
            seed.close()

            reader = create_runtime(workspace=workspace, data_dir=data_dir, backend="fs")
            try:
                undo_request = _plan_request(
                    reader, ["a.txt"], request_intent_key="xproc-undo", receipt_id="rcpt-xproc"
                )
                head = reader.checkpoint_ref()
            finally:
                reader.close()
            plan_path = os.path.join(temp, "plan.json")
            with open(plan_path, "w", encoding="utf-8") as handle:
                json.dump(
                    {
                        **undo_request,
                        "restore": {
                            "v": "eureka.restore.intent/1",
                            "request_id": "xproc-restore",
                            "actor": "system",
                            "checkpoint_ref": {"seq": head.seq, "root": head.root},
                        },
                    },
                    handle,
                )

            gate = os.path.join(temp, "gate")
            out_undo = os.path.join(temp, "undo.json")
            out_restore = os.path.join(temp, "restore.json")
            flags = 0x08000000 if os.name == "nt" else 0
            common = [
                sys.executable,
                "-c",
                _CHILD_SCRIPT,
                gate,
                "",
                plan_path,
                "",
                workspace,
                data_dir,
                _MODULE_ROOT,
            ]
            undo_cmd = list(common)
            undo_cmd[4] = "undo"
            undo_cmd[6] = out_undo
            restore_cmd = list(common)
            restore_cmd[4] = "restore"
            restore_cmd[6] = out_restore
            proc_undo = subprocess.Popen(
                undo_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                creationflags=flags,
            )
            proc_restore = subprocess.Popen(
                restore_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                creationflags=flags,
            )
            time.sleep(0.4)
            with open(gate, "w", encoding="utf-8") as handle:
                handle.write("go")
            for proc in (proc_undo, proc_restore):
                stdout, stderr = proc.communicate(timeout=30)
                self.assertEqual(
                    proc.returncode,
                    0,
                    stderr.decode("utf-8", "replace") or stdout.decode("utf-8", "replace"),
                )

            with open(out_undo, encoding="utf-8") as handle:
                undo_out = json.load(handle)
            with open(out_restore, encoding="utf-8") as handle:
                restore_out = json.load(handle)
            outcomes = [undo_out, restore_out]
            blocked = [item for item in outcomes if item["status"] == "blocked"]
            active = [item for item in outcomes if item["status"] != "blocked"]
            self.assertEqual(len(blocked), 1, outcomes)
            self.assertEqual(len(active), 1, outcomes)
            self.assertEqual(blocked[0]["reason"], "write_locked")
            self.assertEqual(len({item["pid"] for item in outcomes}), 2)

            verifier = create_runtime(
                workspace=workspace, data_dir=data_dir, backend="fs"
            )
            try:
                self.assertEqual(verifier.state, "ready")
                journal_seqs = [
                    int(record.get("seq", 0)) for record in verifier.journal.records
                ]
                self.assertEqual(journal_seqs, list(range(1, len(journal_seqs) + 1)))
                checkpoints = list(verifier.storage.read_checkpoints())
                cp_seqs = [int(row.get("seq", 0)) for row in checkpoints]
                self.assertEqual(len(cp_seqs), len(set(cp_seqs)))
            finally:
                verifier.close()
            _lock_evidence(
                "xproc_pytest.json",
                {
                    "checkpoint": {"seq": ref.seq, "root": ref.root},
                    "outcomes": outcomes,
                    "blocked_reason": blocked[0]["reason"],
                },
            )


if __name__ == "__main__":
    unittest.main()
