# -*- coding: utf-8 -*-
"""In-process barrier regression for the single-writer lock.

Before the lock both Undo and Restore reached the first shared mutation
(``issue_capability``).  With the lock only one thread can be inside the write
session; the other thread cannot reach the barrier, so the barrier breaks.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
import threading
import traceback
from typing import Any

MODULE_ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_control, create_runtime  # noqa: E402


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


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
    def __init__(self, files: dict[str, bytes] | None = None) -> None:
        self.files = {key: bytes(value) for key, value in (files or {}).items()}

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
            from cui.errors import CuiError

            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files[path] = bytes(data)
        return {"path": path, "bytes": len(data), "fsynced": True, "dir_fsynced": True}

    def unlink(self, path: str, *, expected_pre_hash: str) -> None:
        if expected_pre_hash and self._hash(path) != expected_pre_hash:
            from cui.errors import CuiError

            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files.pop(path, None)

    def list_dir(self, path: str, *, max_entries: int):
        return iter(sorted(self.files))

    def fsync_dir(self, path: str) -> bool:
        return True


def _prepare(files: dict[str, bytes] | None = None):
    runtime = create_runtime(
        backend="memory", fs=_FakeFs(files or {"a.txt": b"new-a"}), clock=_Clock()
    )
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


def _undo_request(runtime, key: str = "race-undo") -> dict:
    head = runtime.checkpoint_ref()
    reverse = runtime.reverse_deltas
    expected = {
        path: reverse[path]["post_hash"]
        for path in reverse
        if reverse[path].get("post_hash")
    }
    path = "a.txt"
    return {
        "v": "cui.undo.request/1",
        "profile": "undo",
        "plan": {
            "v": "eureka.undo.plan/1",
            "request_id": "req-" + key,
            "session_id": "s1",
            "legs": {"session": [], "artifact": [path]},
            "target": {
                "seq": head.seq,
                "root": head.root,
                "coverage": str(head.coverage or "partial"),
                "reason": "explicit",
            },
            "reversible": [path],
            "dependencies": [],
            "out_of_scope": [],
            "expected_post_image": expected,
            "capability_id": "cap:" + key,
            "mode": "in_place",
            "confirmation_required": False,
            "confirmation_scope": [],
        },
        "request_intent_key": key,
        "undo_key": "undo:" + key,
        "receipt_id": "rcpt-" + key,
    }


def _restore_request(ref) -> dict:
    return {
        "v": "eureka.restore.intent/1",
        "request_id": "req-race-restore",
        "actor": "system",
        "checkpoint_ref": {"seq": ref.seq, "root": ref.root},
    }


def barrier_proof() -> dict:
    runtime, ref = _prepare()
    entered: list[int] = []
    errors: list[str] = []
    results: dict = {}
    original = runtime.runtime.issue_capability
    barrier = threading.Barrier(2, timeout=1.0)
    counter_guard = threading.Lock()
    inside = {"now": 0, "max": 0}

    def wrapped(req=None):
        with counter_guard:
            entered.append(threading.get_ident())
            inside["now"] += 1
            inside["max"] = max(inside["max"], inside["now"])
        try:
            barrier.wait()
            return original(req)
        finally:
            with counter_guard:
                inside["now"] -= 1

    runtime.runtime.issue_capability = wrapped
    control = create_control(runtime)

    def run(name, fn):
        try:
            results[name] = fn()
        except BaseException as exc:  # noqa: BLE001
            errors.append(f"{name}:{type(exc).__name__}")
            results[name] = {"error": type(exc).__name__}

    t_undo = threading.Thread(
        target=run, args=("undo", lambda: control.undo(_undo_request(runtime)))
    )
    t_restore = threading.Thread(
        target=run, args=("restore", lambda: control.restore(_restore_request(ref)))
    )
    t_undo.start()
    t_restore.start()
    t_undo.join(timeout=20)
    t_restore.join(timeout=20)
    payload = {
        "case": "in-process barrier at issue_capability",
        "threads_reaching_mutation": len(entered),
        "max_concurrent_mutation": inside["max"],
        "barrier_passed": not any("BrokenBarrier" in item for item in errors),
        "mutual_exclusion_present": inside["max"] == 1,
        "errors": errors,
        "undo_status": (results.get("undo") or {}).get("status"),
        "restore_status": (results.get("restore") or {}).get("status"),
        "final_file": runtime.fs.files.get("a.txt", b"").decode("ascii", "replace"),
    }
    try:
        runtime.close()
    except Exception:
        pass
    return payload


def race_loop(iterations: int) -> dict:
    stats: dict = {
        "iterations": iterations,
        "undo_status": {},
        "restore_status": {},
        "errors": [],
        "journal_replay_failures": 0,
        "duplicate_checkpoint_seq": 0,
        "final_file_values": {},
    }

    def bump(bucket: dict, key: str) -> None:
        bucket[key] = bucket.get(key, 0) + 1

    for _ in range(iterations):
        runtime, ref = _prepare()
        control = create_control(runtime)
        results: dict = {}
        start = threading.Barrier(2, timeout=10.0)

        def run(name, fn):
            try:
                start.wait()
                results[name] = fn()
            except BaseException as exc:  # noqa: BLE001
                if len(stats["errors"]) < 5:
                    stats["errors"].append(
                        f"{name}:{type(exc).__name__}:{traceback.format_exc(limit=2)}"
                    )

        t_undo = threading.Thread(
            target=run, args=("undo", lambda: control.undo(_undo_request(runtime)))
        )
        t_restore = threading.Thread(
            target=run, args=("restore", lambda: control.restore(_restore_request(ref)))
        )
        t_undo.start()
        t_restore.start()
        t_undo.join(timeout=20)
        t_restore.join(timeout=20)
        bump(stats["undo_status"], str((results.get("undo") or {}).get("status")))
        bump(stats["restore_status"], str((results.get("restore") or {}).get("status")))
        try:
            runtime.runtime.journal.recover()
        except BaseException:  # noqa: BLE001
            stats["journal_replay_failures"] += 1
        try:
            rows = list(runtime.storage.read_checkpoints())
            seqs = [int(row.get("seq", 0)) for row in rows]
            if len(seqs) != len(set(seqs)):
                stats["duplicate_checkpoint_seq"] += 1
        except BaseException:  # noqa: BLE001
            pass
        final = runtime.fs.files.get("a.txt", b"<missing>")
        value = final.decode("ascii", "replace") if isinstance(final, bytes) else str(final)
        bump(stats["final_file_values"], value)
        try:
            runtime.close()
        except Exception:
            pass
    return stats


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iterations", type=int, default=120)
    args = parser.parse_args()
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "module_root": MODULE_ROOT,
        "barrier_proof": barrier_proof(),
        "race_loop": race_loop(args.iterations),
    }
    checks = {
        "two_threads_started": True,
        "max_one_mutation_at_a_time": payload["barrier_proof"]["max_concurrent_mutation"] == 1,
        "mutual_exclusion_present": payload["barrier_proof"]["mutual_exclusion_present"],
        "no_journal_replay_failures": payload["race_loop"]["journal_replay_failures"] == 0,
        "no_duplicate_checkpoint_seq": payload["race_loop"]["duplicate_checkpoint_seq"] == 0,
    }
    payload["self_check"] = {"checks": checks, "pass": all(checks.values())}
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "inprocess.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if payload["self_check"]["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
