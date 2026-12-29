"""Leaf B：AEP shard Job Object 根治 —— 通道 A + 红先证（两跑制）。

判据（可复算）：

- **(a) GREEN**：helper 子进程创建 ``KILL_ON_JOB_CLOSE`` job，spawn 一个长睡 child，
  ``assign_process`` 绑定；测试父进程用 ``taskkill /PID <helper> /F``（**不带 /T**）
  强杀 helper → helper 持有的 job 句柄关闭 → OS 杀 job 内 child。
  断言：短暂轮询后 ``child_died is True``。
- **(b) 红先证 / 反事实**：同一 helper **不建/不 assign** job；强杀 helper 后 child
  **仍存活**。即「child 应死」判据在无 job 时为 **False（RED）**，有 job 时为
  **True（GREEN）** —— 判据非恒真。两跑记录见 ``test_reports/.../B/``。
- **(c) pool 绑定**：假 Popen + monkeypatch ``assign_process``，验证
  ``_spawn_shard_proc`` 对子进程 pid 调 assign；assign 失败仅计数降级不破 spawn；
  ``shutdown`` 关 job。

安全：所有临时进程只按**自己记录**的 pid 精确清理（``taskkill /PID /F``，禁 /T、
禁按名/端口），不触碰外部在跑栈（共享核 pid 13200 / shard 17812）。
"""

from __future__ import annotations

import os
import sys
import threading
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SESSION_DIR = os.path.join(os.path.dirname(_HERE), "session")
for _path in (_HERE, _SESSION_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import job_object  # noqa: E402
import pool as pool_mod  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_ON_WINDOWS = os.name == "nt"


# ---------------------------------------------------------------------------
# 子进程辅助工具
# ---------------------------------------------------------------------------
def _pid_alive(pid: int) -> bool:
    """进程是否仍存活（Windows OpenProcess+GetExitCodeProcess；POSIX kill(0)）。"""
    if not _ON_WINDOWS:
        try:
            os.kill(int(pid), 0)
            return True
        except OSError:
            return False
    import ctypes
    from ctypes import wintypes

    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
    if not handle:
        return False
    try:
        code = wintypes.DWORD(0)
        k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        ok = k32.GetExitCodeProcess(handle, ctypes.byref(code))
        if not ok:
            return True  # 读不到退出码 -> 保守当存活
        return code.value == STILL_ACTIVE
    finally:
        k32.CloseHandle(handle)


def _force_kill_pid(pid: int) -> None:
    """只按自己记录的单个 pid 精确强杀（禁 /T、禁按名、禁按端口）。"""
    if pid is None:
        return
    try:
        if _ON_WINDOWS:
            import subprocess
            subprocess.run(
                ["taskkill", "/PID", str(int(pid)), "/F"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=_NO_WINDOW, timeout=10, check=False,
            )
        else:
            try:
                os.kill(int(pid), 9)
            except OSError:
                pass
    except Exception:  # noqa: BLE001 - 清理失败不得上抛
        pass


def _readline_timeout(stream, timeout_s: float):
    """带超时的 readline（线程 + join），避免 helper 不输出时卡死到时间墙。"""
    box: dict = {}

    def _read() -> None:
        try:
            box["line"] = stream.readline()
        except Exception:  # noqa: BLE001
            box["line"] = ""

    thread = threading.Thread(target=_read, daemon=True)
    thread.start()
    thread.join(timeout_s)
    if thread.is_alive():
        return None
    return box.get("line")


_HELPER_TEMPLATE = r'''
import sys, os, time, subprocess
sys.path.insert(0, r"__HERE__")
import job_object as jo

_use_job = __USE_JOB__
job = None
if _use_job:
    job = jo.create_kill_on_close_job()
    if job is None:
        print("FATAL JOB_FAIL", flush=True)
        sys.exit(3)

_no_window = 0x08000000 if os.name == "nt" else 0
# child 输出丢弃，避免持有 helper stdout 管道（强杀 helper 后管道不阻塞父读取）。
child = subprocess.Popen(
    [sys.executable, "-c", "import time; time.sleep(120)"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    creationflags=_no_window,
)

if _use_job:
    ok = jo.assign_process(job, child.pid)
    if not ok:
        print("FATAL ASSIGN_FAIL", child.pid, flush=True)
        try:
            child.kill()
        except Exception:
            pass
        sys.exit(4)

print("READY", os.getpid(), child.pid, flush=True)
# 阻塞且**不关 job 句柄** —— 只有进程被强杀时 OS 才关句柄触发 kill-on-close。
while True:
    time.sleep(0.5)
'''


def _spawn_helper(use_job: bool):
    import subprocess
    code = (_HELPER_TEMPLATE
            .replace("__HERE__", _HERE)
            .replace("__USE_JOB__", "True" if use_job else "False"))
    return subprocess.Popen(
        [sys.executable, "-c", code],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", errors="replace",
        creationflags=_NO_WINDOW,
    )


def arm_child_died(use_job: bool, *, settle_s: float = 6.0) -> dict:
    """跑一个实验臂：强杀 helper（不带 /T）后判定 child 是否随死。

    返回 dict：use_job / helper_pid / child_pid / killed / child_died / error。
    该函数被 pytest 用例与本文件外部的红先证脚本共同复用。
    """
    helper = _spawn_helper(use_job)
    info: dict = {
        "use_job": bool(use_job), "helper_pid": helper.pid, "child_pid": None,
        "killed": False, "child_died": None, "error": None,
    }
    child_pid = None
    try:
        line = _readline_timeout(helper.stdout, 10.0)
        if not line:
            info["error"] = "no_ready_line"
            return info
        parts = line.split()
        if len(parts) >= 3 and parts[0] == "READY":
            info["child_pid"] = int(parts[2])
            child_pid = int(parts[2])
        else:
            info["error"] = line.strip()
            return info

        # 精确强杀 helper（不带 /T）：子进程不应被 taskkill 连带，只能靠 job 兜底。
        _force_kill_pid(helper.pid)
        info["killed"] = True
        try:
            helper.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass

        deadline = time.monotonic() + settle_s
        died = False
        while time.monotonic() < deadline:
            if not _pid_alive(child_pid):
                died = True
                break
            time.sleep(0.2)
        info["child_died"] = died
        return info
    finally:
        # finally 精确清理自己 spawn 的 helper / child（已死者跳过）。
        try:
            if helper.poll() is None:
                _force_kill_pid(helper.pid)
        except Exception:  # noqa: BLE001
            pass
        if child_pid is not None and _pid_alive(child_pid):
            _force_kill_pid(child_pid)


# ---------------------------------------------------------------------------
# (a) GREEN —— 真进程 job 语义
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _ON_WINDOWS, reason="Windows Job Object only")
def test_job_kills_child_when_helper_force_killed():
    info = arm_child_died(use_job=True)
    assert info.get("error") is None, f"helper 前置失败: {info}"
    assert info.get("child_pid"), f"未获取 child pid: {info}"
    assert info.get("killed") is True
    assert info["child_died"] is True, (
        f"GREEN 失败：job 未在 helper 强杀后杀死 child: {info}")


# ---------------------------------------------------------------------------
# (b) 反事实（支撑红先证）—— 无 job 时 child 存活
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _ON_WINDOWS, reason="Windows Job Object only")
def test_counterfactual_without_job_child_survives():
    info = arm_child_died(use_job=False)
    assert info.get("error") is None, f"helper 前置失败: {info}"
    assert info.get("child_pid"), f"未获取 child pid: {info}"
    assert info.get("killed") is True
    assert info["child_died"] is False, (
        f"反事实失败：无 job 时 child 竟随死（判据可能恒真）: {info}")


# ---------------------------------------------------------------------------
# 纯单元：非法 pid 不抛、返回 False
# ---------------------------------------------------------------------------
@pytest.mark.skipif(not _ON_WINDOWS, reason="Windows Job Object only")
def test_assign_invalid_pid_returns_false():
    job = job_object.create_kill_on_close_job()
    assert job is not None, "CreateJobObjectW 失败"
    try:
        assert job_object.assign_process(job, 2 ** 31 - 1) is False
    finally:
        job_object.close_job(job)
    # close_job 幂等
    job_object.close_job(job)


# ---------------------------------------------------------------------------
# (c) pool 绑定集成（假 Popen）
# ---------------------------------------------------------------------------
class _FakeProc:
    _next_pid = 61000

    def __init__(self, *args, **kwargs):
        type(self)._next_pid += 1
        self.pid = type(self)._next_pid
        self.stdout = None
        self.stderr = None
        self.killed = False
        self._returncode = None

    def poll(self):
        return self._returncode

    def kill(self):
        self.killed = True
        self._returncode = -9

    def terminate(self):
        self.killed = True
        self._returncode = -15

    def wait(self, timeout=None):
        return self._returncode


def _install_fakes(monkeypatch):
    fake_procs: list[_FakeProc] = []

    def _fake_popen(*args, **kwargs):
        proc = _FakeProc()
        fake_procs.append(proc)
        return proc

    monkeypatch.setattr(pool_mod.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(
        Pool, "_await_ready",
        lambda self, proc, shard_id: {
            "event": "ready", "shard_id": shard_id,
            "pid": int(proc.pid), "port": 0,
        },
    )
    monkeypatch.setattr(Pool, "_await_serviceable",
                        lambda self, proc, shard_id, port: None)
    monkeypatch.setattr(Pool, "_probe_healthz",
                        lambda self, port, timeout_s=1.0: True)
    return fake_procs


def _make_pool(count: int) -> Pool:
    cfg = PoolConfig(mode="fixed", min_shards=count, max_shards=count)
    return Pool(cfg, manage_processes=True, gateway_url="http://127.0.0.1:1",
                write_token="tok", avail_probe=lambda: 999999,
                rss_probe=lambda pid: 0, spawn_timeout_s=5.0)


def test_spawn_assigns_child_to_job(monkeypatch):
    assign_calls: list = []
    close_calls: list = []
    fake_job = object()

    monkeypatch.setattr(pool_mod, "create_kill_on_close_job", lambda: fake_job)
    monkeypatch.setattr(pool_mod, "assign_process",
                        lambda job, pid: (assign_calls.append((job, int(pid))) or True))
    monkeypatch.setattr(pool_mod, "close_job",
                        lambda job: close_calls.append(job))
    procs = _install_fakes(monkeypatch)

    pool = _make_pool(1)
    try:
        assert procs, "未 spawn 任何 shard"
        assert len(assign_calls) == 1, f"assign 次数异常: {assign_calls}"
        job, pid = assign_calls[0]
        assert job is fake_job
        assert pid == procs[0].pid, f"assign pid 非子进程 pid: {pid} != {procs[0].pid}"
        assert pool.job_assign_failures == 0
    finally:
        pool.shutdown()
    assert close_calls == [fake_job], f"shutdown 未关 job: {close_calls}"


def test_assign_failure_degrades_but_spawn_succeeds(monkeypatch):
    monkeypatch.setattr(pool_mod, "create_kill_on_close_job", lambda: object())
    monkeypatch.setattr(pool_mod, "assign_process", lambda job, pid: False)
    monkeypatch.setattr(pool_mod, "close_job", lambda job: None)
    _install_fakes(monkeypatch)

    pool = _make_pool(1)
    try:
        assert len(pool.shards) == 1, "assign 失败不应破坏 spawn"
        assert pool.job_assign_failures == 1, (
            f"assign 失败未计数: {pool.job_assign_failures}")
    finally:
        pool.shutdown()


def test_no_job_when_create_returns_none(monkeypatch):
    monkeypatch.setattr(pool_mod, "create_kill_on_close_job", lambda: None)
    called: list = []
    monkeypatch.setattr(pool_mod, "assign_process",
                        lambda job, pid: (called.append(pid) or True))
    monkeypatch.setattr(pool_mod, "close_job", lambda job: None)
    _install_fakes(monkeypatch)

    pool = _make_pool(1)
    try:
        assert pool._job is None
        assert not called, "无 job 时不应调用 assign_process"
        assert pool.job_assign_failures == 0
    finally:
        pool.shutdown()


# ---------------------------------------------------------------------------
# POSIX fallback（2026-12-29 review #43）：honest semantics
# ---------------------------------------------------------------------------
@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX fallback only")
def test_posix_is_supported_false_but_has_fallback():
    assert job_object.is_supported() is False
    assert job_object.has_posix_fallback() is True


@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX fallback only")
def test_posix_assign_close_job_terminates_child():
    import subprocess
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        job = job_object.create_kill_on_close_job()
        assert job is not None
        assert job_object.assign_process(job, proc.pid) is True
        job_object.close_job(job)
        try:
            proc.wait(timeout=3)
            gone = True
        except Exception:
            gone = False
        assert gone, "POSIX close_job 应 TERM→KILL 登记的 pid"
        assert not _pid_alive(proc.pid)
    finally:
        try:
            proc.kill()
        except Exception:
            pass


@pytest.mark.skipif(_ON_WINDOWS, reason="POSIX fallback only")
def test_posix_assign_invalid_pid_returns_false():
    job = job_object.create_kill_on_close_job()
    assert job is not None
    assert job_object.assign_process(job, None) is False
    assert job_object.assign_process(job, -3) is False
    job_object.close_job(job)   # 幂等 / 空集
    job_object.close_job(job)
