"""W1：Pool 启动 spawn 并发化 + 资源门 + 失败清理（叶级单测）。

红先证（两跑制）：
- 串行实现下 ``test_spawns_are_concurrent`` 的 ``max_in_flight`` 恒为 1 → 失败（RED）；
- 并发实现下 ``max_in_flight >= 2`` 且总耗时显著下降 → 通过（GREEN）。

用假 ``subprocess.Popen`` + 假 ``_await_ready`` / ``_await_serviceable`` /
``_probe_healthz`` 隔离真实子进程，不碰共享核/桥，不开窗。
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

import pool as pool_mod  # noqa: E402
from errors import ExecutionError  # noqa: E402
from pool import Pool, PoolConfig  # noqa: E402


class _FakeProc:
    """最小 Popen 替身：有 pid / poll / kill / terminate / wait / std streams。"""

    _next_pid = 50000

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


class _SpawnProbe:
    """记录同时在飞的 spawn 数、总 spawn 次数与每次耗时。"""

    def __init__(self, delay_s: float = 0.15, fail_ids=()):
        self.delay_s = delay_s
        self.fail_ids = set(fail_ids)
        self.lock = threading.Lock()
        self.in_flight = 0
        self.max_in_flight = 0
        self.spawn_count = 0
        self.timings: list[float] = []

    def await_ready(self, proc, shard_id: str) -> dict:
        with self.lock:
            self.in_flight += 1
            self.spawn_count += 1
            self.max_in_flight = max(self.max_in_flight, self.in_flight)
        start = time.monotonic()
        try:
            time.sleep(self.delay_s)
            if shard_id in self.fail_ids:
                raise ExecutionError("EUREKA_SHARD_DOWN", f"synthetic fail {shard_id}")
            return {"event": "ready", "shard_id": shard_id,
                    "pid": int(proc.pid), "port": 0}
        finally:
            with self.lock:
                self.in_flight -= 1
                self.timings.append(time.monotonic() - start)


def _install_fakes(monkeypatch, probe: _SpawnProbe) -> list:
    fake_procs: list[_FakeProc] = []

    def _fake_popen(*args, **kwargs):
        proc = _FakeProc()
        fake_procs.append(proc)
        return proc

    monkeypatch.setattr(pool_mod.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(Pool, "_await_ready",
                        lambda self, proc, shard_id: probe.await_ready(proc, shard_id))
    monkeypatch.setattr(Pool, "_await_serviceable",
                        lambda self, proc, shard_id, port: None)
    monkeypatch.setattr(Pool, "_probe_healthz",
                        lambda self, port, timeout_s=1.0: True)
    return fake_procs


def _make_pool(count: int, avail_mb: int = 999999, **cfg_kwargs) -> Pool:
    cfg = PoolConfig(mode="fixed", min_shards=count, max_shards=count, **cfg_kwargs)
    return Pool(cfg, manage_processes=True, gateway_url="http://127.0.0.1:1",
                write_token="tok", avail_probe=lambda: avail_mb,
                rss_probe=lambda pid: 0, spawn_timeout_s=5.0)


def test_worker_cmd_uses_module_qualified_entry():
    """打包态 _pth 隔离不含 cwd：分片入口必须是模块全名（裸 aep.shard_worker 仅在 dev cwd 下成立）。"""
    pool = Pool(PoolConfig(mode="fixed", min_shards=1, max_shards=1),
                manage_processes=False)
    cmd = pool._worker_cmd("shard-1")
    assert cmd[0] == sys.executable
    assert cmd[1] == "-m"
    assert cmd[2] == "模块i_EurekaProkaryon.aep.shard_worker", cmd
    assert cmd[2] != "aep.shard_worker"
    assert cmd[3:] == ["--shard-id", "shard-1", "--host", "127.0.0.1", "--port", "0"]


def test_spawns_are_concurrent(monkeypatch):
    """RED on serial impl（max_in_flight==1）；GREEN on concurrent impl。"""
    probe = _SpawnProbe(delay_s=0.15)
    _install_fakes(monkeypatch, probe)
    started = time.monotonic()
    pool = _make_pool(4)
    elapsed = time.monotonic() - started
    try:
        assert probe.spawn_count == 4
        assert probe.max_in_flight >= 2, (
            f"spawn 未并发：max_in_flight={probe.max_in_flight}")
        # 4 个 shard × 0.15s：串行 ≈0.6s，并发应显著低于该值。
        assert elapsed < 0.15 * 4 * 0.75, f"并发未提速：{elapsed:.3f}s"
        assert len(pool.shards) == 4
    finally:
        pool.shutdown()


def test_one_failure_cleans_up_all_and_raises(monkeypatch):
    """任一 shard 失败 → 抛出且所有已起进程被清理（无泄漏）。"""
    probe = _SpawnProbe(delay_s=0.05, fail_ids={"shard-2"})
    procs = _install_fakes(monkeypatch, probe)
    with pytest.raises(ExecutionError):
        _make_pool(4)
    assert procs, "应至少启动过子进程"
    leaked = [p.pid for p in procs if not p.killed]
    assert not leaked, f"失败后有子进程未清理：{leaked}"


def test_resource_gate_degrades_to_serial_below_floor(monkeypatch):
    """可用内存低于门限 → 降级串行（max_in_flight==1），不得并发溢出。"""
    probe = _SpawnProbe(delay_s=0.1)
    _install_fakes(monkeypatch, probe)
    pool = _make_pool(4, avail_mb=1000)
    try:
        assert probe.spawn_count == 4
        assert probe.max_in_flight == 1, (
            f"低于资源门应串行：max_in_flight={probe.max_in_flight}")
    finally:
        pool.shutdown()


def test_spawn_concurrency_cap(monkeypatch):
    """显式并发上限生效（校验峰值不超过配置）。"""
    probe = _SpawnProbe(delay_s=0.1)
    _install_fakes(monkeypatch, probe)
    pool = _make_pool(6, avail_mb=999999, spawn_concurrency_max=2)
    try:
        assert probe.spawn_count == 6
        assert probe.max_in_flight <= 2, (
            f"并发上限失效：max_in_flight={probe.max_in_flight}")
    finally:
        pool.shutdown()


def test_spawn_timings_recorded(monkeypatch):
    """可观测性：每 shard spawn→ready 真实耗时被记录。"""
    probe = _SpawnProbe(delay_s=0.05)
    _install_fakes(monkeypatch, probe)
    pool = _make_pool(3)
    try:
        timings = pool.spawn_timings_ms
        assert len(timings) == 3, f"耗时记录条数={len(timings)}"
        assert all(t >= 40.0 for t in timings), f"耗时异常：{timings}"
    finally:
        pool.shutdown()
