# -*- coding: utf-8 -*-
"""ward 侧 parent-pid 看门狗（无孤儿兜底，2026-12-04）。

当守护侧 Windows Job Object（KILL_ON_JOB_CLOSE）不可用时，守护给 ward 注入
``--parent-pid <guardian_pid>``；ward 启动本看门狗，父进程消失即硬退出，保证
「守护死 ⇒ ward 死」。

纪律：只读父 PID 存活，不杀任何进程；父 pid<=0 时启用为空操作。
"""
from __future__ import annotations

import ctypes
import os
import threading
import time
from typing import Callable, Optional


def pid_alive(pid: int) -> bool:
    """进程存活（Windows OpenProcess + GetExitCodeProcess；POSIX os.kill(0)）。"""
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if os.name == "nt":
        process_query_limited_information = 0x1000
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(process_query_limited_information, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            ok = kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
            return bool(ok) and code.value == 259  # STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def start_parent_watchdog(
    parent_pid: int,
    *,
    interval_s: float = 2.0,
    logger: Optional[Callable[[str], None]] = None,
    alive_fn: Callable[[int], bool] = pid_alive,
    exit_fn: Optional[Callable[[int], None]] = None,
) -> Optional[threading.Thread]:
    """启动父进程存活看门狗；父死 → ``exit_fn(0)``（默认 ``os._exit``）。

    返回 daemon 线程（parent_pid<=0 时返回 None，不启用）。
    """
    try:
        parent_pid = int(parent_pid or 0)
    except (TypeError, ValueError):
        parent_pid = 0
    if parent_pid <= 0:
        return None
    if parent_pid == os.getpid():
        return None
    exit_fn = exit_fn or (lambda code: os._exit(int(code)))
    interval_s = max(0.2, float(interval_s))

    def _loop() -> None:
        while True:
            if not alive_fn(parent_pid):
                if logger:
                    try:
                        logger(
                            "parent process %d is gone; ward exiting (no orphan)"
                            % parent_pid)
                    except Exception:  # noqa: BLE001
                        pass
                try:
                    exit_fn(0)
                except Exception:  # noqa: BLE001
                    os._exit(0)
                return
            time.sleep(interval_s)

    thread = threading.Thread(target=_loop, daemon=True, name="parent-watchdog")
    thread.start()
    return thread


__all__ = ["pid_alive", "start_parent_watchdog"]
