# -*- coding: utf-8 -*-
"""Cross-process Recovery x Undo probe (two CUI composition roots, one data dir).

Scenario: two CUI processes attach the same workspace/data-dir (CLI + sidecar,
or two dev instances sharing the default project-hash data dir) and one issues
Undo while the other issues Restore/Recovery.  No product code is changed.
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
import time

MODULE_ROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from cui.api import create_runtime  # noqa: E402
from cui.adapters.fs.storage import FsStorage  # noqa: E402
from cui.core.journal import Journal  # noqa: E402
from cui.errors import CuiError  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
CHILD = os.path.join(HERE, "probe_xproc_child.py")
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def _oid(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def _prepare(workspace: str, data_dir: str):
    runtime = create_runtime(
        workspace=workspace, data_dir=data_dir, backend="fs", attach=True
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
    result = {"seq": ref.seq, "root": ref.root, "coverage": ref.coverage}
    runtime.close()
    return result


def _inspect(workspace: str, data_dir: str) -> dict:
    out: dict = {}
    storage = FsStorage()
    try:
        storage.open(data_dir)
        out["checkpoints"] = [
            {"seq": row.get("seq"), "root": row.get("root"), "digest": row.get("digest")}
            for row in storage.read_checkpoints()
        ]
        seqs = [int(row.get("seq", 0)) for row in out["checkpoints"]]
        out["duplicate_checkpoint_seq"] = len(seqs) != len(set(seqs))

        journal = Journal(storage)
        try:
            recovery = journal.recover()
            out["journal_recover_ok"] = True
            out["journal_recovery"] = recovery.to_dict()
        except BaseException as exc:  # noqa: BLE001
            out["journal_recover_ok"] = False
            out["journal_recover_error"] = (
                f"{type(exc).__name__}:{getattr(exc, 'code', '')}:{exc}"
            )
        try:
            out["journal_entries"] = [
                {
                    "seq": row.get("seq"),
                    "kind": row.get("kind"),
                    "prev_hash": str(row.get("prev_hash"))[:8],
                    "hash": str(row.get("hash"))[:8],
                }
                for row in journal.records
            ]
        except BaseException:  # noqa: BLE001
            pass
    except BaseException as exc:  # noqa: BLE001
        out["storage_error"] = f"{type(exc).__name__}:{getattr(exc, 'code', '')}:{exc}"
    finally:
        try:
            storage.close()
        except Exception:
            pass

    # A fresh attach is what the next CLI/sidecar start does.
    try:
        runtime = create_runtime(
            workspace=workspace, data_dir=data_dir, backend="fs", attach=True
        )
        out["fresh_attach"] = "ok"
        out["fresh_status"] = {
            "state": runtime.state,
            "last_seq": runtime.publisher.seq,
            "heads": [
                {"seq": item.get("seq"), "root": str(item.get("root"))[:12]}
                for item in runtime.publisher.heads()
            ],
            "checkpoint_ref": runtime.checkpoint_ref().full(),
        }
        runtime.close()
    except BaseException as exc:  # noqa: BLE001
        out["fresh_attach"] = "failed"
        out["fresh_attach_error"] = (
            f"{type(exc).__name__}:{getattr(exc, 'code', '')}:{exc}"
        )
    return out


def run_once(tag: str) -> dict:
    base = tempfile.mkdtemp(prefix=f"ursl_race_{tag}_")
    workspace = os.path.join(base, "ws")
    data_dir = os.path.join(base, "data")
    os.makedirs(workspace, exist_ok=True)
    with open(os.path.join(workspace, "a.txt"), "wb") as handle:
        handle.write(b"new-a")
    ref = _prepare(workspace, data_dir)
    gate = os.path.join(base, "gate")
    out_undo = os.path.join(base, "undo.json")
    out_restore = os.path.join(base, "restore.json")

    common = [sys.executable, CHILD, "--workspace", workspace, "--data-dir", data_dir,
              "--seq", str(ref["seq"]), "--root", ref["root"], "--gate", gate]
    p_undo = subprocess.Popen(
        common + ["--action", "undo", "--out", out_undo],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=NO_WINDOW,
    )
    p_restore = subprocess.Popen(
        common + ["--action", "restore", "--out", out_restore],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        creationflags=NO_WINDOW,
    )
    # Let both children finish attach/import before releasing the gate.
    time.sleep(1.2)
    with open(gate, "w", encoding="utf-8") as handle:
        handle.write("go")

    children = {}
    for name, proc in (("undo", p_undo), ("restore", p_restore)):
        try:
            stdout, stderr = proc.communicate(timeout=60)
        except subprocess.TimeoutExpired:
            proc.kill()
            stdout, stderr = proc.communicate()
        children[name] = {
            "rc": proc.returncode,
            "stdout_tail": stdout.decode("utf-8", "replace")[-800:],
            "stderr_tail": stderr.decode("utf-8", "replace")[-800:],
        }
        path = out_undo if name == "undo" else out_restore
        if os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                children[name]["result"] = json.load(handle)

    with open(os.path.join(workspace, "a.txt"), "rb") as handle:
        final = handle.read().decode("ascii", "replace")
    payload = {
        "tag": tag,
        "workspace": workspace,
        "data_dir": data_dir,
        "checkpoint": ref,
        "children": children,
        "final_file": final,
        "inspection": _inspect(workspace, data_dir),
    }
    return payload


def main() -> int:
    runs = [run_once(f"r{i}") for i in range(1, 4)]
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "module_root": MODULE_ROOT,
        "no_window_flag": NO_WINDOW,
        "runs": runs,
    }
    out = os.path.join(HERE, "xproc.json")
    with open(out, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
