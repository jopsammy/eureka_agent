# -*- coding: utf-8 -*-
"""Cross-process single-writer regression: two CUI processes, one data dir.

Both processes attach the same worktree/data-dir and then issue an Undo and a
Restore.  With the per-worktree lock exactly one is the writer; the later
joiner is read-only and returns ``BlockedOutcome(write_locked)`` before any
side effect.  The journal must stay strictly sequential and a fresh attach must
succeed.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

MODULE_ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_runtime  # noqa: E402
from cui.adapters.fs.storage import FsStorage  # noqa: E402
from cui.core.journal import Journal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CHILD = os.path.join(HERE, "probe_xproc_child.py")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _prepare(workspace: str, data_dir: str) -> dict:
    runtime = create_runtime(
        workspace=workspace, data_dir=data_dir, backend="fs", attach=True
    )
    try:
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
        return {"seq": ref.seq, "root": ref.root, "coverage": ref.coverage}
    finally:
        runtime.close()


def _build_requests(workspace: str, data_dir: str) -> dict:
    runtime = create_runtime(
        workspace=workspace, data_dir=data_dir, backend="fs", attach=True
    )
    try:
        head = runtime.checkpoint_ref()
        reverse = runtime.reverse_deltas
        expected = {
            path: reverse[path]["post_hash"]
            for path in reverse
            if reverse[path].get("post_hash")
        }
        path = "a.txt"
        plan = {
            "v": "eureka.undo.plan/1",
            "request_id": "req-xproc-undo",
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
            "capability_id": "cap:xproc",
            "mode": "in_place",
            "confirmation_required": False,
            "confirmation_scope": [],
        }
        return {
            "undo": {
                "v": "cui.undo.request/1",
                "profile": "undo",
                "plan": plan,
                "request_intent_key": "xproc-undo",
                "undo_key": "undo:xproc-undo",
                "receipt_id": "rcpt-xproc",
            },
            "restore": {
                "v": "eureka.restore.intent/1",
                "request_id": "req-xproc-restore",
                "actor": "system",
                "checkpoint_ref": {"seq": head.seq, "root": head.root},
            },
        }
    finally:
        runtime.close()


def _inspect(workspace: str, data_dir: str) -> dict:
    out: dict = {}
    storage = FsStorage()
    try:
        storage.open(data_dir)
        checkpoints = list(storage.read_checkpoints())
        cp_seqs = [int(row.get("seq", 0)) for row in checkpoints]
        out["checkpoint_seqs"] = cp_seqs
        out["checkpoint_seq_unique"] = len(cp_seqs) == len(set(cp_seqs))
        journal = Journal(storage)
        try:
            out["journal_recover"] = journal.recover().to_dict()
            out["journal_recover_ok"] = True
        except BaseException as exc:  # noqa: BLE001
            out["journal_recover_ok"] = False
            out["journal_recover_error"] = (
                f"{type(exc).__name__}:{getattr(exc, 'code', '')}:{exc}"
            )
        try:
            seqs = [int(row.get("seq", 0)) for row in journal.records]
            out["journal_seqs"] = seqs
            out["journal_seq_strict"] = seqs == list(range(1, len(seqs) + 1))
        except BaseException:  # noqa: BLE001
            out["journal_seq_strict"] = False
    finally:
        try:
            storage.close()
        except Exception:
            pass

    try:
        runtime = create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs", attach=True
        )
        out["fresh_attach"] = "ok"
        out["fresh_state"] = runtime.state
        out["final_file"] = None
        runtime.close()
    except BaseException as exc:  # noqa: BLE001
        out["fresh_attach"] = "failed"
        out["fresh_attach_error"] = (
            f"{type(exc).__name__}:{getattr(exc, 'code', '')}:{exc}"
        )
    out["lock_released"] = not os.path.exists(os.path.join(data_dir, "lock.json"))
    return out


def run_once(tag: str) -> dict:
    base = tempfile.mkdtemp(prefix=f"ursl_lock_{tag}_")
    workspace = os.path.join(base, "ws")
    data_dir = os.path.join(base, "data")
    os.makedirs(workspace, exist_ok=True)
    with open(os.path.join(workspace, "a.txt"), "wb") as handle:
        handle.write(b"new-a")
    ref = _prepare(workspace, data_dir)
    requests = _build_requests(workspace, data_dir)
    plan_path = os.path.join(base, "plan.json")
    with open(plan_path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(requests, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")

    gate = os.path.join(base, "gate")
    out_undo = os.path.join(base, "undo.json")
    out_restore = os.path.join(base, "restore.json")

    common = [
        sys.executable,
        CHILD,
        "--workspace",
        workspace,
        "--data-dir",
        data_dir,
        "--plan",
        plan_path,
        "--gate",
        gate,
    ]
    p_undo = subprocess.Popen(
        common + ["--mode", "undo", "--out", out_undo],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=NO_WINDOW,
    )
    p_restore = subprocess.Popen(
        common + ["--mode", "restore", "--out", out_restore],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=NO_WINDOW,
    )
    time.sleep(0.4)
    with open(gate, "w", encoding="utf-8") as handle:
        handle.write("go")

    children: dict = {}
    for name, proc, out_path in (
        ("undo", p_undo, out_undo),
        ("restore", p_restore, out_restore),
    ):
        try:
            stdout, stderr = proc.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
        payload: dict = {
            "rc": proc.returncode,
            "stdout_tail": stdout.decode("utf-8", "replace")[-500:],
            "stderr_tail": stderr.decode("utf-8", "replace")[-500:],
        }
        if os.path.exists(out_path):
            with open(out_path, encoding="utf-8") as handle:
                payload.update(json.load(handle))
        children[name] = payload

    outcomes = [
        {"mode": name, "status": item.get("status"), "reason": item.get("reason"),
         "read_only": item.get("read_only"), "pid": item.get("pid")}
        for name, item in children.items()
    ]
    blocked = [item for item in outcomes if item["status"] == "blocked"]
    active = [item for item in outcomes if item["status"] not in (None, "blocked")]
    inspection = _inspect(workspace, data_dir)
    with open(os.path.join(workspace, "a.txt"), "rb") as handle:
        final_file = handle.read().decode("ascii", "replace")

    checks = {
        "two_distinct_pids": len({item.get("pid") for item in children.values() if item.get("pid")}) == 2,
        "one_blocked_write_locked": len(blocked) == 1 and blocked[0]["reason"] == "write_locked",
        "one_active_writer": len(active) == 1,
        "one_read_only_joiner": len([item for item in children.values() if item.get("read_only")]) == 1,
        "journal_seq_strict": bool(inspection.get("journal_seq_strict")),
        "journal_recover_ok": bool(inspection.get("journal_recover_ok")),
        "checkpoint_seq_unique": bool(inspection.get("checkpoint_seq_unique")),
        "fresh_attach_ok": inspection.get("fresh_attach") == "ok",
        "lock_released": bool(inspection.get("lock_released")),
    }
    return {
        "tag": tag,
        "workspace": workspace,
        "data_dir": data_dir,
        "checkpoint": ref,
        "children": children,
        "outcomes": outcomes,
        "inspection": inspection,
        "final_file": final_file,
        "self_check": {"checks": checks, "pass": all(checks.values())},
    }


def main() -> int:
    runs = [run_once(f"r{i}") for i in range(1, 4)]
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "module_root": MODULE_ROOT,
        "no_window_flag": NO_WINDOW,
        "runs": runs,
        "self_check_pass": all(run["self_check"]["pass"] for run in runs),
    }
    out = os.path.join(HERE, "xproc.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if payload["self_check_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
