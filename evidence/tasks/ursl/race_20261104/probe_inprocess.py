# -*- coding: utf-8 -*-
"""URSL Recovery x Undo race probe (in-process, read-only / temp only).

Purpose: determine whether the unified CUI runtime has any mutual exclusion
between `ControlServer.undo` (Undo) and `ControlServer.restore` (the only
Recovery-shaped entry that exists today).  It does not modify the product code.

Evidence:
  * barrier proof: a barrier placed *before* the first shared mutation
    (`issue_capability`) can only be passed by both threads if no mutex
    serializes the two operations.
  * race loop: N organic concurrent runs, counting journal replay failures,
    duplicate checkpoint seq, receipt inconsistencies.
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
from typing import Any, Mapping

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
    """Thread-shared fake FS (dict operations only; mirrors P1 test helper)."""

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


def _prepare(files: Mapping[str, bytes] | None = None):
    runtime = create_runtime(
        backend="memory",
        fs=_FakeFs(files or {"a.txt": b"new-a"}),
        clock=_Clock(),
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


def _undo_intent(request_id: str = "req-undo") -> dict[str, Any]:
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": "s1",
        "kind": "action",
        "scope": {"kind": "action", "ref": "a1", "paths": ["a.txt"]},
        "policy": {
            "version": "p1",
            "mode": "in_place",
            "allow_partial": False,
            "confirmation": "none",
        },
    }


def _restore_intent(ref, request_id: str = "req-restore") -> dict[str, Any]:
    return {
        "v": "eureka.restore.intent/1",
        "request_id": request_id,
        "actor": "system",
        "checkpoint_ref": {"seq": ref.seq, "root": ref.root},
    }


def _err(exc: BaseException) -> str:
    code = getattr(exc, "code", "")
    return f"{type(exc).__name__}:{code}" if code else f"{type(exc).__name__}:{exc}"


def barrier_proof() -> dict[str, Any]:
    """Both operations must reach the first shared mutation for the barrier to pass."""

    runtime, ref = _prepare()
    entered: list[int] = []
    errors: list[str] = []
    result: dict[str, Any] = {}

    orig_issue = runtime.runtime.issue_capability
    barrier = threading.Barrier(2, timeout=5.0)

    def wrapped_issue(req=None):
        entered.append(threading.get_ident())
        barrier.wait()
        return orig_issue(req)

    runtime.runtime.issue_capability = wrapped_issue  # instance shadow (probe only)
    control = create_control(runtime)

    def run(name, fn):
        try:
            result[name] = fn()
        except BaseException as exc:  # noqa: BLE001 - probe records everything
            errors.append(f"{name}: {_err(exc)}")
            result[name] = {"error": _err(exc), "trace": traceback.format_exc(limit=3)}

    t_undo = threading.Thread(target=run, args=("undo", lambda: control.undo(_undo_intent())))
    t_restore = threading.Thread(
        target=run, args=("restore", lambda: control.restore(_restore_intent(ref)))
    )
    t_undo.start()
    t_restore.start()
    t_undo.join(timeout=20)
    t_restore.join(timeout=20)

    both_reached = len(entered) == 2
    broken = any("BrokenBarrier" in e for e in errors)
    payload = {
        "case": "A: barrier at first shared mutation (issue_capability)",
        "threads_reaching_mutation": len(entered),
        "barrier_passed": both_reached and not broken,
        "mutual_exclusion_present": broken,
        "errors": errors,
        "undo_status": (result.get("undo") or {}).get("status"),
        "restore_status": (result.get("restore") or {}).get("status"),
        "final_file": runtime.fs.files.get("a.txt", b"").decode("ascii", "replace"),
    }
    try:
        runtime.close()
    except Exception:
        pass
    return payload


def race_loop(iterations: int) -> dict[str, Any]:
    stats: dict[str, Any] = {
        "case": "B: organic concurrent undo x restore loop",
        "iterations": iterations,
        "undo_ok": 0,
        "restore_ok": 0,
        "undo_errors": {},
        "restore_errors": {},
        "undo_status": {},
        "restore_status": {},
        "undo_verdict": {},
        "restore_coverage": {},
        "journal_replay_failures": 0,
        "journal_replay_errors": {},
        "duplicate_checkpoint_seq": 0,
        "both_applied": 0,
        "new_ref_none_with_complete_or_undo": 0,
        "final_file_values": {},
        "sample_traces": [],
    }

    def bump(bucket: dict[str, int], key: str) -> None:
        bucket[key] = bucket.get(key, 0) + 1

    for _ in range(iterations):
        runtime, ref = _prepare()
        control = create_control(runtime)
        results: dict[str, Any] = {}
        errors: list[str] = []
        start = threading.Barrier(2, timeout=10.0)

        def run(name, fn):
            try:
                start.wait()
                results[name] = fn()
            except BaseException as exc:  # noqa: BLE001
                errors.append(f"{name}: {_err(exc)}")
                if len(stats["sample_traces"]) < 3:
                    stats["sample_traces"].append(traceback.format_exc(limit=4))

        t_undo = threading.Thread(
            target=run, args=("undo", lambda: control.undo(_undo_intent()))
        )
        t_restore = threading.Thread(
            target=run, args=("restore", lambda: control.restore(_restore_intent(ref)))
        )
        t_undo.start()
        t_restore.start()
        t_undo.join(timeout=20)
        t_restore.join(timeout=20)

        undo = results.get("undo") or {}
        restore = results.get("restore") or {}
        if undo and "error" not in undo:
            stats["undo_ok"] += 1
            bump(stats["undo_status"], str(undo.get("status")))
            bump(stats["undo_verdict"], str(undo.get("verdict")))
            if undo.get("new_ref") is None and undo.get("verdict") == "complete":
                stats["new_ref_none_with_complete_or_undo"] += 1
            if len(undo.get("applied") or []) > 0 and len(restore.get("applied") or []) > 0:
                stats["both_applied"] += 1
        if restore and "error" not in restore:
            stats["restore_ok"] += 1
            bump(stats["restore_status"], str(restore.get("status")))
            bump(stats["restore_coverage"], str(restore.get("coverage")))
        for item in errors:
            name, _, msg = item.partition(": ")
            bucket = "undo_errors" if name == "undo" else "restore_errors"
            bump(stats[bucket], msg)

        # Fresh replay == the next process attach.  MemoryStorage is shared with
        # the live runtime, so this reads exactly what a restart would read.
        try:
            runtime.runtime.journal.recover()
        except BaseException as exc:  # noqa: BLE001
            stats["journal_replay_failures"] += 1
            bump(stats["journal_replay_errors"], _err(exc))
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
    parser.add_argument("--out", default=os.path.join(os.path.dirname(__file__), "inprocess.json"))
    args = parser.parse_args()
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "module_root": MODULE_ROOT,
        "barrier_proof": barrier_proof(),
        "race_loop": race_loop(args.iterations),
    }
    with open(args.out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
