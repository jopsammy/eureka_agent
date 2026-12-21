# -*- coding: utf-8 -*-
"""U1 共享账本跨进程写 soak（Wave 5 · L-U1 取证探针）。

用途：
    driver 模式：拉起 N 个独立 worker 进程（subprocess + CREATE_NO_WINDOW，无窗），
                 并发向**同一临时账本** append M 条事件；回收后统计丢行 / 坏行 /
                 manifest 一致性，输出 JSON 摘要并按不变量置返回码。
    worker 模式：被 driver 拉起，导入 U1 ledger 并 append M 条，打印自身 pid/计数。

RED/GREEN：
    - `EUREKA_LEDGER_SHARED_WRITE=0`（旧行为，无跨进程锁）→ 丢行/坏行断言失败（rc=1）。
    - `EUREKA_LEDGER_SHARED_WRITE=1`（默认，跨进程锁）→ 0 丢行、manifest 一致（rc=0）。

安全：
    - 只用 tempfile 临时目录，绝不触碰真实 data/ / 共享 DB / 共享栈。
    - 预注入 `模块0_核适配层.u0_http_bridge` 桩，阻断 `touch_unit` 的真实跨进程上报（不触共享栈）。
    - 所有子进程带 `creationflags=0x08000000`（无窗）。
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import uuid
from datetime import datetime, timezone

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_MODULE_DIR, "..", "..", "..", ".."))
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")


def _stub_bridge() -> None:
    """阻断 touch_unit 真实上报（不触共享栈）：预占 sys.modules 父包 + 子模块。"""
    import types

    pkg_name = "模块0_核适配层"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = []  # 标记为 package，阻止真实子模块导入
        sys.modules[pkg_name] = pkg
    stub_name = "模块0_核适配层.u0_http_bridge"
    if stub_name not in sys.modules:
        stub = types.ModuleType(stub_name)
        stub.touch_unit = lambda unit_id: None  # noqa: E731
        sys.modules[stub_name] = stub


def _import_ledger():
    if _MODULES_DIR not in sys.path:
        sys.path.insert(0, _MODULES_DIR)
    _stub_bridge()
    import importlib

    return importlib.import_module("模块1_治理事件日志.u1_governance_ledger")


def _event() -> dict:
    return {
        "event_type": "permission_裁决",
        "checkpoint_ref": "u1-wave5-soak",
        "decision": "allow",
        "rationale": "wave5 L-U1 cross-process soak",
        "source": "规则引擎",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _worker(ledger: str, count: int, shared_write: str) -> int:
    os.environ["EUREKA_LEDGER_SHARED_WRITE"] = shared_write
    u1 = _import_ledger()
    wrote = 0
    for _ in range(count):
        u1._append(_event(), ledger, update_manifest=True)
        wrote += 1
    print(json.dumps({"pid": os.getpid(), "wrote": wrote}), flush=True)
    return 0


def _count_ledger(ledger: str) -> dict:
    ids: set[str] = set()
    valid = 0
    invalid = 0
    blank = 0
    if os.path.isfile(ledger):
        with open(ledger, "rb") as f:
            for raw in f:
                if not raw.strip():
                    blank += 1
                    continue
                try:
                    rec = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    invalid += 1
                    continue
                if not isinstance(rec, dict) or "id" not in rec:
                    invalid += 1
                    continue
                valid += 1
                ids.add(str(rec["id"]))
    return {
        "valid_lines": valid,
        "invalid_lines": invalid,
        "blank_lines": blank,
        "distinct_ids": len(ids),
    }


def _manifest_state(ledger: str) -> dict:
    u1 = _import_ledger()
    try:
        lm = u1._ledger_manifest_module()
        mpath = lm.manifest_path_for(ledger)
        if not os.path.isfile(mpath):
            return {"present": False, "ok": False, "reason": "missing"}
        manifest = lm.load_manifest(mpath)
        validation = lm.validate_manifest(manifest, ledger, verify_hashes=True)
        file_size = os.path.getsize(ledger)
        total_rows = sum(int(s["rows"]) for s in manifest.get("segments", [])) + int(
            manifest.get("tail", {}).get("rows", 0)
        )
        return {
            "present": True,
            "valid": bool(validation.ok),
            "errors": validation.errors,
            "committed_bytes": int(manifest.get("committed_bytes", -1)),
            "file_size": file_size,
            "total_rows": total_rows,
        }
    except Exception as exc:  # noqa: BLE001 - 取证，不让 manifest 异常中断统计
        return {"present": True, "valid": False, "reason": f"{type(exc).__name__}: {exc}"}


def _driver(procs: int, per_proc: int, shared_write: str, samples_path: str | None) -> int:
    tmp = tempfile.mkdtemp(prefix="u1_soak_") if os.environ.get("EUREKA_SOAK_TMP") in (None, "") else os.environ["EUREKA_SOAK_TMP"]
    os.makedirs(tmp, exist_ok=True)
    ledger = os.path.join(tmp, "events.jsonl")
    env = os.environ.copy()
    env["EUREKA_LEDGER_SHARED_WRITE"] = shared_write
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = _MODULES_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")

    children = []
    for _ in range(procs):
        p = subprocess.Popen(
            [sys.executable, os.path.abspath(__file__), "worker", ledger, str(per_proc), shared_write],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            env=env,
            creationflags=NO_WINDOW,
        )
        children.append(p)

    worker_reports = []
    timed_out = False
    for p in children:
        try:
            out, err = p.communicate(timeout=120)
        except subprocess.TimeoutExpired:
            timed_out = True
            p.kill()
            out, err = p.communicate()
        report = {"pid": p.pid, "returncode": p.returncode}
        for line in (out or "").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                payload = json.loads(line)
            except ValueError:
                continue
            if isinstance(payload, dict) and "pid" in payload:
                report["worker_pid"] = payload.get("pid")
                report["wrote"] = payload.get("wrote")
        if err and err.strip():
            report["stderr_tail"] = err.strip().splitlines()[-3:]
        worker_reports.append(report)

    stats = _count_ledger(ledger)
    expected = procs * per_proc
    lost = expected - stats["distinct_ids"]
    manifest = _manifest_state(ledger)

    manifest_consistent = bool(
        manifest.get("present")
        and manifest.get("valid")
        and manifest.get("committed_bytes") == manifest.get("file_size")
        and manifest.get("total_rows") == stats["valid_lines"]
    )
    invariant_ok = (
        (not timed_out)
        and lost == 0
        and stats["invalid_lines"] == 0
        and manifest_consistent
    )

    summary = {
        "shared_write": shared_write,
        "procs": procs,
        "per_proc": per_proc,
        "expected": expected,
        "valid_lines": stats["valid_lines"],
        "invalid_lines": stats["invalid_lines"],
        "blank_lines": stats["blank_lines"],
        "distinct_ids": stats["distinct_ids"],
        "lost": lost,
        "timed_out": timed_out,
        "manifest": manifest,
        "manifest_consistent": manifest_consistent,
        "invariant_ok": invariant_ok,
        "distinct_worker_pids": len({w.get("worker_pid") for w in worker_reports}),
        "worker_pids": [w.get("worker_pid") for w in worker_reports],
        "worker_counts": [w.get("wrote") for w in worker_reports],
        "ledger_dir": tmp,
        "workers": worker_reports,
    }

    if samples_path:
        phase = "GREEN" if invariant_ok else "RED"
        with open(samples_path, "a", encoding="utf-8", newline="\n") as f:
            f.write(
                json.dumps(
                    {
                        "phase": phase,
                        "shared_write": shared_write,
                        "expected": expected,
                        "distinct_ids": stats["distinct_ids"],
                        "lost": lost,
                        "invalid_lines": stats["invalid_lines"],
                        "manifest_consistent": manifest_consistent,
                        "worker_pids": [w.get("worker_pid") for w in worker_reports],
                        "worker_counts": [w.get("wrote") for w in worker_reports],
                        "distinct_worker_pids": len({w.get("worker_pid") for w in worker_reports}),
                    },
                    ensure_ascii=False,
                )
                + "\n"
            )

    print(json.dumps(summary, ensure_ascii=False))
    return 0 if invariant_ok else 1


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("worker")
    d = sub.add_parser("driver")
    d.add_argument("--procs", type=int, default=6)
    d.add_argument("--per-proc", type=int, default=150)
    d.add_argument("--shared-write", default="1")
    d.add_argument("--samples", default=None)

    # worker 用位置参数（subprocess 直传）
    if argv and argv[0] == "worker":
        return _worker(argv[1], int(argv[2]), argv[3])

    args = parser.parse_args(argv)
    if args.mode == "worker":
        print(json.dumps({"error": "worker requires positional args"}), flush=True)
        return 2
    return _driver(args.procs, args.per_proc, args.shared_write, args.samples)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
