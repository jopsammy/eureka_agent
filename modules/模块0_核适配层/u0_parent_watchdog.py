# -*- coding: utf-8 -*-
"""ward 侧 parent-pid 看门狗（无孤儿兜底，2026-12-04）。

当守护侧 Windows Job Object（KILL_ON_JOB_CLOSE）不可用时，守护给 ward 注入
``--parent-pid <guardian_pid>``；ward 启动本看门狗，父进程消失即硬退出，保证
「守护死 ⇒ ward 死」。

纪律：只读父 PID 存活；父死时先执行显式 cleanup + 默认递归子进程 kill，再硬退出
（防 B4 learner 等孙进程成为孤儿）。父 pid<=0 时启用为空操作。
"""
from __future__ import annotations

import ctypes
import os
import threading
import time
from typing import Any, Callable, Optional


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


def _kill_descendants(pid: int) -> list:
    """best-effort 终止本进程的递归子进程（B4 learner 等），返回已 kill 的 pid。

    仅在父进程死亡时由看门狗线程调用；任何异常都不抛（必须继续 exit）。
    """
    killed: list = []
    try:
        import psutil  # type: ignore
    except Exception:  # noqa: BLE001
        return killed
    try:
        for child in psutil.Process(int(pid)).children(recursive=True):
            try:
                killed.append(int(child.pid))
                child.kill()
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        pass
    return killed


def start_parent_watchdog(
    parent_pid: int,
    *,
    interval_s: float = 2.0,
    logger: Optional[Callable[[str], None]] = None,
    alive_fn: Callable[[int], bool] = pid_alive,
    exit_fn: Optional[Callable[[int], None]] = None,
    cleanup_fn: Optional[Callable[[], Any]] = None,
) -> Optional[threading.Thread]:
    """启动父进程存活看门狗；父死 → 清理子进程 → ``exit_fn(0)``。

    清理顺序（S8 修复）：
    1) 显式 ``cleanup_fn``（如 producer.close_learner()；优雅收尾）；
    2) **默认递归子进程 kill**（防 ``os._exit`` 绕过 multiprocessing atexit 留下 B4 learner）；
    3) ``exit_fn(0)``（默认 ``os._exit``）。
    cleanup 抛错也继续 exit。``parent_pid<=0`` 时不启用。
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
                            "parent process %d is gone; cleaning up then exit (no orphan)"
                            % parent_pid)
                    except Exception:  # noqa: BLE001
                        pass
                # 1) 显式 cleanup（优雅）
                if cleanup_fn is not None:
                    try:
                        cleanup_fn()
                    except Exception:  # noqa: BLE001
                        pass
                # 2) 默认递归子进程 kill（硬兜底）
                try:
                    _kill_descendants(os.getpid())
                except Exception:  # noqa: BLE001
                    pass
                # 3) 退出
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
