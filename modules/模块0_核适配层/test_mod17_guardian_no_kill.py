# -*- coding: utf-8 -*-
"""模块17 #1（红先证）：守护「慢/未知 ≠ 死，仅确死重启」+ 重启触发孤儿对账。

上位契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md`
  §三 判 / §四 判定阶梯 / §五 控制权分层 / §六 重启纪律 / §八 #1。

判据（popper-sword-coding 三选一不变量「自愈收敛 / 失败关闭 / 对账收口」）：
  - **慢/未知（reconnecting/abnormal）不重启**：lease PID 存活 + comm_health 已接线 +
    浅探不可达 ⇒ 只升级 `kernel_slow_unobservable`，**不累计 miss、不 respawn、不 terminate**。
    RED（改前）：旧代码走 miss→respawn（「观测=故障通道」缺陷）。
  - **仅确死（disconnected_confirmed）重启**：lease PID 退出（独立死亡证据）⇒ 3 连失后
    respawn，且**重启成功即触发孤儿对账**（POST 核 `/session/reconcile-orphans`）。
  - legacy 零回归：comm 未接线（注入 health_fn 的旧单测形态）保持既有 miss→respawn。

窗口标定：`poll_interval_s=5.0`（fake clock，与生产 `DEFAULT_POLL_INTERVAL_S` 同源）；
`miss_threshold=3`（生产 `DEFAULT_MISS_THRESHOLD` 同源）；pacing 7×1s 由 `_probe_health` 保留。
无边真实 sleep（fake clock），单案 ≪ 30s。
"""
from __future__ import annotations

import json
import os
import sys
import types

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kernel_guardian as kg  # noqa: E402


class _Clock:
    def __init__(self, start: float = 1_000_000.0) -> None:
        self.t = float(start)

    def now(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


class _Lock:
    def acquire(self) -> bool:
        return True

    def release(self) -> None:
        return None


class _Owner:
    def evaluate(self, pid):
        return kg.OwnershipResult(kg.OWNER_OURS, reason="fake")


def _paths(tmp_path):
    return kg.GuardPaths(
        lease=str(tmp_path / "kernel_instance.json"),
        guard_record=str(tmp_path / "kernel_standalone_guard.json"),
        lock=str(tmp_path / "kernel_shared.lock"),
        launch_lock=str(tmp_path / "kernel_launch.lock"),
        reset_flag=str(tmp_path / "kernel_reset.request"),
        events=str(tmp_path / "kernel_standalone_events.log"),
        birth_dir=str(tmp_path / "kernel_birth"),
        stdout=str(tmp_path / "kernel_stdout.log"),
        stderr=str(tmp_path / "kernel_stderr.log"),
        guard_stdout=str(tmp_path / "kernel_guardian_stdout.log"),
        guard_stderr=str(tmp_path / "kernel_guardian_stderr.log"),
    )


def _read_events(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _make(tmp_path, *, healthy_ports=None, alive_pids=None, comm_enabled=True,
          orphan_recorder=None, health_none=False):
    paths = _paths(tmp_path)
    clock = _Clock()
    healthy = set(int(p) for p in (healthy_ports or ()))
    alive = set(int(p) for p in (alive_pids or ()))
    spawn_calls = []
    stopped = []

    def pid_alive_fn(pid):
        try:
            return int(pid) in alive
        except (TypeError, ValueError):
            return False

    def stop_pid_fn(pid, tree=False):
        try:
            value = int(pid)
        except (TypeError, ValueError):
            return False
        stopped.append((value, bool(tree)))
        alive.discard(value)
        return True

    def spawn(port, env):
        spawn_calls.append({"port": int(port)})
        pid = 6000 + len(spawn_calls)
        alive.add(pid)
        healthy.add(int(port))
        return types.SimpleNamespace(pid=pid)

    def health_fn(port):
        if health_none:
            return None
        return {} if int(port) in healthy else None

    kwargs = dict(
        paths=paths, spawn_fn=spawn, health_fn=health_fn,
        port_scan_fn=lambda: [], ownership=_Owner(), lock=_Lock(),
        pid_alive_fn=pid_alive_fn, stop_pid_fn=stop_pid_fn,
        wait_pid_dead_fn=lambda pid: not pid_alive_fn(pid),
        sleep_fn=clock.sleep, now_fn=clock.now, poll_interval_s=5.0,
        miss_threshold=3, probe_window_s=5.0, second_kernel_scan_every=12,
        avail_mb_fn=lambda: 16384, rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True, mask_env_fn=lambda: {},
    )
    if comm_enabled:
        kwargs["comm_snapshot_fn"] = lambda: {}
        kwargs["comm_report_fn"] = lambda **k: None
    if orphan_recorder is not None:
        kwargs["orphan_reconcile_fn"] = orphan_recorder
    guard = kg.KernelGuardian(**kwargs)
    return types.SimpleNamespace(
        guard=guard, paths=paths, clock=clock, spawn_calls=spawn_calls,
        stopped=stopped, alive=alive, healthy=healthy)


def _seed_running(h, pid: int, port: int = 4096) -> None:
    payload = kg.build_lease_payload(
        lease_id="lease-mod17", guard_pid=999999, kernel_pid=int(pid),
        actual_port=port, config_path="C:/cfg/opencode.json", config_hash="h",
        adopted=False, fallback_used=False, fallback_reason=None, fallback_from=None,
        state="ready", generation=1, guard_seq=1, started_at="2026-12-12T00:00:00+08:00",
    )
    assert kg.atomic_write_json(h.paths.lease, payload)
    h.guard._lease_into_memory(payload)
    h.guard.state = "ready"
    h.guard.running = True


# ---------------------------------------------------------------------------
# 1. 慢/未知（alive + 浅探不可达）⇒ 只升级，绝不 respawn
# ---------------------------------------------------------------------------
def test_alive_slow_unreachable_does_not_respawn(tmp_path):
    h = _make(tmp_path, alive_pids=[5001], comm_enabled=True, health_none=True)
    _seed_running(h, 5001)
    for _ in range(10):
        h.guard.poll_once()

    assert h.spawn_calls == [], "alive+慢/不可观测不得 respawn（RED：旧代码 3 连失会 respawn）"
    assert h.stopped == [], "不得 terminate 活进程"
    assert h.guard.running is True
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "kernel_slow_unobservable" in events, "必须升级人类可观测事件"
    assert "probe_miss" not in events, "严格态不得按 miss 计（不得走向 respawn）"


# ---------------------------------------------------------------------------
# 2. 确死（lease PID 退出）⇒ respawn + 触发孤儿对账
# ---------------------------------------------------------------------------
def test_confirmed_dead_respawns_and_triggers_reconcile(tmp_path):
    reconciled = []

    def orphan(port):
        reconciled.append(int(port))
        return {"ok": True, "summary": {"interrupted": 1}}

    # alive=∅ ⇒ lease pid 5001 被视为进程退出（独立死亡证据）。
    h = _make(tmp_path, alive_pids=[], comm_enabled=True, orphan_recorder=orphan)
    _seed_running(h, 5001)
    for _ in range(3):
        h.guard.poll_once()

    assert h.spawn_calls, "确死（pid 退出）⇒ 必须重启"
    assert reconciled and reconciled[-1] == 4096, "重启成功必须触发孤儿对账（端口）"
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "startup_orphan_reconcile" in events
    assert h.guard.running is True


# ---------------------------------------------------------------------------
# 3. legacy（comm 未接线）也对齐 no-kill：存活 pid 只升级，确死后才 respawn
# ---------------------------------------------------------------------------
def test_legacy_without_comm_alive_still_no_kill_then_dead_respawns(tmp_path):
    h = _make(tmp_path, alive_pids=[5001], comm_enabled=False, health_none=True)
    _seed_running(h, 5001)
    for _ in range(10):
        h.guard.poll_once()
    assert h.spawn_calls == [], "存活 pid 一律不得 respawn（不因 comm 未接线分叉）"
    assert h.stopped == []
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "kernel_slow_unobservable" in events

    h.alive.discard(5001)
    for _ in range(3):
        h.guard.poll_once()
    assert h.spawn_calls, "lease pid 退出（独立死亡证据）后按阈值 respawn"


if __name__ == "__main__":
    raise SystemExit(pytest.main([os.path.abspath(__file__), "-q", "-p", "no:cacheprovider"]))
