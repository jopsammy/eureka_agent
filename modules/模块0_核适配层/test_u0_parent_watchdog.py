# -*- coding: utf-8 -*-
"""u0_parent_watchdog 单测（S8）：父死时先清理递归子进程，再退出。

真实进程测试（隔离临时目录；不触共享核/桥）：
父 PID 用不存在的 999999（看门狗立即触发），ward 先 spawn 一个 sleep 子进程，
断言看门狗清理该子进程后自身退出（无孤儿）。
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_MODULES = os.path.dirname(_MODULE_ROOT)
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import 模块0_核适配层.u0_parent_watchdog as wd  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

_SCRIPT = r'''
import os, subprocess, sys, time
sys.path.insert(0, os.environ["PYTHONPATH"])
child = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(60)"],
    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print(child.pid, flush=True)
from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog
start_parent_watchdog(999999, interval_s=0.2, exit_fn=lambda c: os._exit(c))
while True:
    time.sleep(0.2)
'''


def _wait_dead(pid, timeout_s):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if not wd.pid_alive(pid):
            return True
        time.sleep(0.2)
    return not wd.pid_alive(pid)


def test_watchdog_kills_descendants_before_exit(tmp_path):
    script = tmp_path / "ward.py"
    script.write_text(_SCRIPT, encoding="utf-8")
    env = dict(os.environ)
    env["PYTHONPATH"] = _MODULES
    proc = subprocess.Popen(
        [sys.executable, str(script)], env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, text=True, creationflags=_NO_WINDOW)
    child_pid = None
    try:
        line = proc.stdout.readline().strip()
        assert line.isdigit(), "ward did not report child pid: %r" % line
        child_pid = int(line)
        assert wd.pid_alive(child_pid) is True
        # 父 pid 999999 不存在 → 看门狗立即清理子进程并退出
        proc.wait(timeout=15)
        assert _wait_dead(child_pid, 10) is True
    finally:
        if child_pid:
            try:
                os.kill(child_pid, 9) if os.name != "nt" else subprocess.run(
                    ["taskkill", "/PID", str(child_pid), "/F"],
                    capture_output=True, creationflags=_NO_WINDOW)
            except Exception:  # noqa: BLE001
                pass
        try:
            proc.kill()
        except Exception:  # noqa: BLE001
            pass
