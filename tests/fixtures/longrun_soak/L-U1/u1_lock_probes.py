# -*- coding: utf-8 -*-
"""U1 共享账本跨进程锁——锁超时 / 崩溃释放探针（Wave 5 · L-U1 取证）。

子命令：
    hold <lock_path> <hold_seconds>   # 获取跨进程锁并持有，打印 ACQUIRED（供父进程配合）
    selfcheck                         # 自跑两类场景并输出 JSON 摘要

场景：
    timeout：他进程持锁 > EUREKA_LEDGER_LOCK_WAIT_S → append 抛显式 LedgerLockTimeoutError；
             释放后同一账本可再次 append 成功。
    crash  ：持锁进程被强制终止 → OS 释放 advisory 锁，append 可在有界等待内成功（无死锁）。

安全：tempfile 临时目录；预注入 bridge 桩阻断 touch_unit 真实上报；子进程无窗。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from datetime import datetime, timezone

NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_REPO_ROOT = os.path.abspath(os.path.join(_MODULE_DIR, "..", "..", "..", ".."))
_MODULES_DIR = os.path.join(_REPO_ROOT, "modules")


def _stub_bridge() -> None:
    import types

    pkg_name = "模块0_核适配层"
    if pkg_name not in sys.modules:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = []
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
        "checkpoint_ref": "u1-wave5-lock",
        "decision": "allow",
        "rationale": "wave5 L-U1 lock probe",
        "source": "规则引擎",
        "closure_status": "未闭合",
        "id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


def _hold(lock_path: str, hold_seconds: float) -> int:
    u1 = _import_ledger()
    with u1._interprocess_lock(lock_path, 30.0):
        print(json.dumps({"acquired": True, "pid": os.getpid()}), flush=True)
        deadline = time.monotonic() + hold_seconds
        while time.monotonic() < deadline:
            time.sleep(0.05)
    return 0


def _spawn_holder(lock_path: str, hold_seconds: float) -> subprocess.Popen:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONPATH"] = _MODULES_DIR + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    env["EUREKA_LEDGER_LOCK_PATH"] = lock_path
    return subprocess.Popen(
        [sys.executable, os.path.abspath(__file__), "hold", lock_path, str(hold_seconds)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        env=env,
        creationflags=NO_WINDOW,
    )


def _read_line_with_timeout(stream, timeout: float) -> str | None:
    box: dict = {"line": None}

    def run() -> None:
        try:
            box["line"] = stream.readline()
        except Exception:  # noqa: BLE001
            box["line"] = None

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(timeout)
    return box["line"]


def _wait_acquired(proc: subprocess.Popen, timeout: float = 30.0) -> bool:
    line = _read_line_with_timeout(proc.stdout, timeout)
    if not line:
        return False
    try:
        payload = json.loads(line.strip())
    except ValueError:
        return False
    return bool(isinstance(payload, dict) and payload.get("acquired"))


def _terminate(proc: subprocess.Popen) -> None:
    try:
        proc.terminate()
    except Exception:  # noqa: BLE001
        pass
    try:
        proc.wait(timeout=15)
    except Exception:  # noqa: BLE001
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
        try:
            proc.wait(timeout=10)
        except Exception:  # noqa: BLE001
            pass


def _selfcheck() -> int:
    u1 = _import_ledger()
    tmp = tempfile.mkdtemp(prefix="u1_lock_")
    ledger = os.path.join(tmp, "events.jsonl")
    lock_path = ledger + ".lock"

    os.environ["EUREKA_LEDGER_SHARED_WRITE"] = "1"
    os.environ["EUREKA_LEDGER_LOCK_PATH"] = lock_path

    default_lock_path = u1._lock_path_for(ledger)

    # --- 场景 A：锁等待超时 → 显式错误；释放后可再获取 ---
    timeout_raised = False
    timeout_error = None
    recovered = False
    timeout_elapsed = None
    timeout_holder_acquired = False
    holder = _spawn_holder(lock_path, 8.0)
    try:
        timeout_holder_acquired = _wait_acquired(holder)
        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "0.3"
        t0 = time.monotonic()
        try:
            u1._append(_event(), ledger, update_manifest=True)
        except u1.LedgerLockTimeoutError as exc:
            timeout_raised = True
            timeout_error = str(exc)
        except Exception as exc:  # noqa: BLE001
            timeout_error = f"UNEXPECTED {type(exc).__name__}: {exc}"
        timeout_elapsed = time.monotonic() - t0
    finally:
        _terminate(holder)

    os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "5"
    try:
        u1._append(_event(), ledger, update_manifest=True)
        recovered = True
    except Exception:  # noqa: BLE001
        recovered = False

    # --- 场景 B：持锁进程崩溃 → 锁随进程释放，无死锁 ---
    crash_released = False
    crash_elapsed = None
    holder2 = _spawn_holder(lock_path, 300.0)
    try:
        acquired2 = _wait_acquired(holder2)
        _terminate(holder2)
        os.environ["EUREKA_LEDGER_LOCK_WAIT_S"] = "5"
        t1 = time.monotonic()
        try:
            u1._append(_event(), ledger, update_manifest=True)
            crash_released = True
        except Exception:  # noqa: BLE001
            crash_released = False
        crash_elapsed = time.monotonic() - t1
    finally:
        _terminate(holder2)

    summary = {
        "lock_path_default_suffix_ok": default_lock_path == ledger + ".lock",
        "timeout_holder_acquired": timeout_holder_acquired,
        "timeout_raised": timeout_raised,
        "timeout_error": timeout_error,
        "timeout_elapsed_s": round(timeout_elapsed, 3) if timeout_elapsed is not None else None,
        "recovered_after_release": recovered,
        "crash_released": crash_released,
        "crash_elapsed_s": round(crash_elapsed, 3) if crash_elapsed is not None else None,
        "ledger_dir": tmp,
        "ok": bool(
            default_lock_path == ledger + ".lock"
            and timeout_raised
            and recovered
            and crash_released
        ),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if summary["ok"] else 1


def main(argv: list[str]) -> int:
    if argv and argv[0] == "hold":
        return _hold(argv[1], float(argv[2]))
    if argv and argv[0] == "selfcheck":
        return _selfcheck()
    print(json.dumps({"error": "unknown mode; use hold|selfcheck"}))
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
