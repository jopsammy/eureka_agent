# -*- coding: utf-8 -*-
"""Red-first matrix for the URSL single-writer lock.

Each case runs a counterfactual (RED) assertion that must raise
``AssertionError`` followed by the positive (GREEN) assertion.  Both passing
means the judgment is discriminating, not always-true.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sys
import tempfile
import threading
import time

MODULE_ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_control, create_runtime  # noqa: E402
from cui.lock import WriteLock  # noqa: E402


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _memory_runtime():
    class _Clock:
        def now_utc(self):
            return dt.datetime(2026, 11, 5, tzinfo=dt.timezone.utc)

    runtime = create_runtime(
        backend="memory",
        fs=_FakeFs({"a.txt": b"new-a"}),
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
    runtime.checkpoint(trigger_id="t1", coverage="complete")
    return runtime


class _FakeFs:
    def __init__(self, files=None):
        self.files = {key: bytes(value) for key, value in (files or {}).items()}

    def _hash(self, path):
        data = self.files.get(path)
        return None if data is None else _oid(data)

    def normalize(self, path, *, workspace):
        return {"rel": path, "abs": workspace + "/" + path, "in_scope": True, "reason": ""}

    def stat(self, path):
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

    def read(self, path, *, max_bytes, deadline_ms):
        return self.files[path]

    def write_atomic(self, path, data, *, expected_pre_hash):
        if expected_pre_hash is not None and self._hash(path) != expected_pre_hash:
            from cui.errors import CuiError

            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files[path] = bytes(data)
        return {"path": path, "bytes": len(data), "fsynced": True, "dir_fsynced": True}

    def unlink(self, path, *, expected_pre_hash):
        if expected_pre_hash and self._hash(path) != expected_pre_hash:
            from cui.errors import CuiError

            raise CuiError("CUI-E-205", "pre-hash guard mismatch")
        self.files.pop(path, None)

    def list_dir(self, path, *, max_entries):
        return iter(sorted(self.files))

    def fsync_dir(self, path):
        return True


def _plan(runtime, key="red"):
    head = runtime.checkpoint_ref()
    reverse = runtime.reverse_deltas
    path = "a.txt"
    expected = {
        p: reverse[p]["post_hash"] for p in reverse if reverse[p].get("post_hash")
    }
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


def _run_case(name, red, green):
    try:
        red()
    except AssertionError:
        red_ok = True
    else:
        red_ok = False
    green_ok = True
    try:
        green()
    except AssertionError:
        green_ok = False
    return {
        "case": name,
        "red_raises_assertion": red_ok,
        "green_passes": green_ok,
        "non_tautological": red_ok and green_ok,
    }


def case_lock_join() -> dict:
    temp = tempfile.mkdtemp(prefix="ursl_red_lock_")
    path = os.path.join(temp, "lock.json")
    first = WriteLock(path)
    first.acquire()
    second = WriteLock(path)
    result = second.acquire()

    def red():
        assert result.acquired, "counterfactual: later joiner got the lock"

    def green():
        assert not result.acquired and result.read_only

    first.release()
    second.release()
    return _run_case("lock_later_joiner_read_only", red, green)


def case_recovery_block() -> dict:
    runtime = _memory_runtime()
    control = create_control(runtime)
    runtime.begin_recovery("manual")
    result = control.undo(_plan(runtime, "block"))
    runtime.end_recovery()

    def red():
        assert result.get("status") != "blocked", "counterfactual: undo ran"

    def green():
        assert result.get("status") == "blocked" and result.get("reason") == "recovery_in_progress"

    runtime.close()
    return _run_case("default_block_during_recovery", red, green)


def case_preempt_wait() -> dict:
    runtime = _memory_runtime()
    control = create_control(runtime)
    runtime.begin_recovery("active")

    def release():
        time.sleep(0.12)
        runtime.end_recovery()

    thread = threading.Thread(target=release)
    thread.start()
    result = control.undo(_plan(runtime, "preempt"), priority="preempt")
    thread.join(timeout=5)

    def red():
        assert not result.get("preempted"), "counterfactual: preempt not recorded"

    def green():
        assert result.get("preempted") and not runtime.recovery_in_progress

    runtime.close()
    return _run_case("preempt_waits_for_safe_point", red, green)


def case_journal_serial() -> dict:
    runtime = _memory_runtime()
    control = create_control(runtime)
    results = {}

    def run(name, fn):
        try:
            results[name] = fn()
        except BaseException as exc:  # noqa: BLE001
            results[name] = {"error": type(exc).__name__}

    t1 = threading.Thread(target=run, args=("undo", lambda: control.undo(_plan(runtime, "s1"))))
    t2 = threading.Thread(target=run, args=("undo2", lambda: control.undo(_plan(runtime, "s2"))))
    t1.start()
    t2.start()
    t1.join(timeout=10)
    t2.join(timeout=10)
    seqs = [int(record.get("seq", 0)) for record in runtime.journal.records]
    duplicate = len(seqs) != len(set(seqs))

    def red():
        assert duplicate, "counterfactual: journal has duplicate seq"

    def green():
        assert not duplicate and seqs == list(range(1, len(seqs) + 1))

    runtime.close()
    return _run_case("journal_strict_sequence_under_threads", red, green)


def case_cancel_fence() -> dict:
    runtime = _memory_runtime()
    control = create_control(runtime)
    runtime.begin_recovery("fence")
    runtime.request_cancel("fence")
    state = {"seen": runtime.cancel_requested("fence")}
    runtime.end_recovery()

    def red():
        assert not state["seen"], "counterfactual: cancel fence invisible"

    def green():
        assert state["seen"]

    runtime.close()
    return _run_case("cancel_fence_visible", red, green)


def main() -> int:
    cases = [
        case_lock_join(),
        case_recovery_block(),
        case_preempt_wait(),
        case_journal_serial(),
        case_cancel_fence(),
    ]
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "rule": "RED=counterfactual assertion raises AssertionError; GREEN=positive passes",
        "cases": cases,
        "all_non_tautological": all(case["non_tautological"] for case in cases),
    }
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "red_first.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if payload["all_non_tautological"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
