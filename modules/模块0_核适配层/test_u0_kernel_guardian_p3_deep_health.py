# -*- coding: utf-8 -*-
"""P3（2026-12-12）核守护「慢=未知不是死」深健康红先证。

变更档：.trae/documents/20261212_模块0_看护守护slow非dead.md
上位：.trae/documents/20261212_模块0_通信鲁棒性_四点修复设计与拓扑.md §二 P3。

判据（popper-sword-coding 三选一不变量 — 自愈 / 失败关闭 / 对账收口；静默即错）：
  - 深健康 = 进程活 ∧ /session/status 真回 ∧ comm_health(guardian_to_kernel/bridge_to_kernel)
    非 unhealthy；
  - 慢/不可观测（/session/status 超时、comm slow/unknown）⇒ **不判健康**（kernelDeepHealth
    ∈ {slow, unknown}）+ 升级 `kernel_slow_unobservable` 事件；
  - **不 respawn、不 terminate**（活进程不被当死杀掉）。
红先证：本文件对改前源码必红（`kernel_deep_health` 不存在 / 深探针从未被调用 → 断言失败）；
改后全绿。
"""
from __future__ import annotations

import os
import sys
import types

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kernel_guardian as kg  # noqa: E402


# ---------------------------------------------------------------------------
# 最小 Harness（镜像 test_u0_kernel_guardian.Harness；只带本用例需要的注入面）
# ---------------------------------------------------------------------------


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
    import json
    if not os.path.exists(path):
        return []
    out = []
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def _make_guard(tmp_path, *, shallow_ok: bool, deep_probe=None,
                comm_snapshot=None, comm_report=None, alive_pid: int = 5001):
    paths = _paths(tmp_path)
    clock = _Clock()
    alive = {int(alive_pid)}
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

    def default_spawn(port, env):
        spawn_calls.append({"port": int(port), "env": dict(env)})
        pid = 6000 + len(spawn_calls)
        alive.add(pid)
        return types.SimpleNamespace(pid=pid)

    kwargs = dict(
        paths=paths,
        spawn_fn=default_spawn,
        health_fn=lambda port: ({} if shallow_ok else None),
        port_scan_fn=lambda: [],
        ownership=_Owner(),
        lock=_Lock(),
        pid_alive_fn=pid_alive_fn,
        stop_pid_fn=stop_pid_fn,
        wait_pid_dead_fn=lambda pid: not pid_alive_fn(pid),
        sleep_fn=clock.sleep,
        now_fn=clock.now,
        poll_interval_s=5.0,
        miss_threshold=3,
        probe_window_s=5.0,
        second_kernel_scan_every=12,
        avail_mb_fn=lambda: 16384,
        rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True,
        mask_env_fn=lambda: {},
    )
    if deep_probe is not None:
        kwargs["deep_status_probe_fn"] = deep_probe
    if comm_snapshot is not None:
        kwargs["comm_snapshot_fn"] = comm_snapshot
    if comm_report is not None:
        kwargs["comm_report_fn"] = comm_report
    guard = kg.KernelGuardian(**kwargs)

    payload = kg.build_lease_payload(
        lease_id="lease-p3", guard_pid=999999, kernel_pid=int(alive_pid),
        actual_port=4096, config_path="C:/cfg/opencode.json", config_hash="h",
        adopted=False, fallback_used=False, fallback_reason=None, fallback_from=None,
        state="ready", generation=1, guard_seq=1, started_at="2026-12-12T00:00:00+08:00",
    )
    assert kg.atomic_write_json(paths.lease, payload)
    guard._lease_into_memory(payload)
    guard.state = "ready"
    guard.running = True
    return types.SimpleNamespace(
        guard=guard, paths=paths, spawn_calls=spawn_calls,
        stopped=stopped, alive=alive, pid=int(alive_pid),
    )


# ---------------------------------------------------------------------------
# RED/GREEN 1：/session/status 不可观测 ⇒ 不判健康 + 不 kill
# ---------------------------------------------------------------------------


def test_deep_status_unobservable_is_unknown_not_healthy(tmp_path):
    calls = {"n": 0}

    def deep(port, timeout):
        calls["n"] += 1
        return None, "TimeoutError: read timed out"

    h = _make_guard(tmp_path, shallow_ok=True, deep_probe=deep,
                    comm_snapshot=lambda: {}, comm_report=lambda **k: None)
    h.guard.poll_once()

    # 器械自检：深探针确实被调用（观测动作发生）
    assert calls["n"] >= 1, "深健康探针必须被调用（/session/status）"
    # 判据：慢/不可观测 ⇒ 不判健康
    assert getattr(h.guard, "kernel_deep_health", None) == "unknown", (
        "kernelDeepHealth 必须为 unknown（不得浅健康通过=健康）"
    )
    # 判据：不 kill（活进程不被当死）
    assert h.spawn_calls == [], "不可观测不得 respawn"
    assert h.stopped == [], "不可观测不得 terminate 活进程"
    assert h.guard.running is True
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "kernel_slow_unobservable" in events, "必须升级人类可观测事件"
    assert "probe_miss" not in events, "不可观测不得按 miss 计（不得走向 respawn）"


def test_deep_status_unobservable_never_respawns_over_many_polls(tmp_path):
    def deep(port, timeout):
        return None, "ConnectionAbortedError: aborted"

    h = _make_guard(tmp_path, shallow_ok=True, deep_probe=deep,
                    comm_snapshot=lambda: {}, comm_report=lambda **k: None)
    for _ in range(10):
        h.guard.poll_once()
    assert h.spawn_calls == []
    assert h.stopped == []
    assert h.guard.running is True
    assert h.guard.kernel_deep_health == "unknown"


# ---------------------------------------------------------------------------
# RED/GREEN 2：comm_health 通道 unhealthy（slow/unknown）⇒ 不判健康
# ---------------------------------------------------------------------------


def _comm(state: str):
    return {
        "guardian_to_kernel": {"state": state, "sampled_at_ms": 1_000_000_000},
        "bridge_to_kernel": {"state": "healthy", "sampled_at_ms": 1_000_000_000},
    }


def test_comm_slow_marks_not_healthy_no_kill(tmp_path):
    h = _make_guard(
        tmp_path, shallow_ok=True,
        deep_probe=lambda port, timeout: ({}, None),  # /session/status 真回
        comm_snapshot=lambda: _comm("slow"),
        comm_report=lambda **k: None,
    )
    h.guard.poll_once()
    assert h.guard.kernel_deep_health == "slow"
    assert h.spawn_calls == []
    assert h.stopped == []
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "kernel_slow_unobservable" in events


def test_bridge_to_kernel_slow_marks_not_healthy(tmp_path):
    snap = {
        "guardian_to_kernel": {"state": "healthy", "sampled_at_ms": 1_000_000_000},
        "bridge_to_kernel": {"state": "slow", "sampled_at_ms": 1_000_000_000},
    }
    h = _make_guard(
        tmp_path, shallow_ok=True,
        deep_probe=lambda port, timeout: ({}, None),
        comm_snapshot=lambda: snap,
        comm_report=lambda **k: None,
    )
    h.guard.poll_once()
    assert h.guard.kernel_deep_health == "slow"
    assert h.spawn_calls == []


def test_comm_channel_without_sample_is_not_blocking(tmp_path):
    """无采样数据（sampled_at_ms=None）的通道不可判 → 不得据此判 unhealthy。"""
    snap = {
        "guardian_to_kernel": {"state": "healthy", "sampled_at_ms": 1_000_000_000},
        "bridge_to_kernel": {"state": "unknown", "sampled_at_ms": None},
    }
    h = _make_guard(
        tmp_path, shallow_ok=True,
        deep_probe=lambda port, timeout: ({}, None),
        comm_snapshot=lambda: snap,
        comm_report=lambda **k: None,
    )
    h.guard.poll_once()
    assert h.guard.kernel_deep_health == "ok"


# ---------------------------------------------------------------------------
# 正向：/session/status 真回 + comm healthy ⇒ 健康（不得误判）
# ---------------------------------------------------------------------------


def test_deep_healthy_when_status_and_comm_ok(tmp_path):
    h = _make_guard(
        tmp_path, shallow_ok=True,
        deep_probe=lambda port, timeout: ({"ok": True}, None),
        comm_snapshot=lambda: {
            "guardian_to_kernel": {"state": "healthy", "sampled_at_ms": 1_000_000_000},
            "bridge_to_kernel": {"state": "healthy", "sampled_at_ms": 1_000_000_000},
        },
        comm_report=lambda **k: None,
    )
    h.guard.poll_once()
    assert h.guard.kernel_deep_health == "ok"
    assert h.guard.state == "ready"
    assert h.spawn_calls == []
    assert h.stopped == []


# ---------------------------------------------------------------------------
# G2：浅 /api/health 不可达但进程活 → 只升级不 respawn；确死（pid 退出）才 respawn
# ---------------------------------------------------------------------------


def test_shallow_unreachable_alive_no_respawn_then_dead_respawns(tmp_path):
    h = _make_guard(tmp_path, shallow_ok=False, alive_pid=5001)
    # 模拟 spawn 后仍健康，避免无限 respawn
    orig_spawn = h.guard.spawn_fn

    def spawn_and_heal(port, env):
        h.guard.health_fn = lambda p: {}
        return orig_spawn(port, env)

    h.guard.spawn_fn = spawn_and_heal
    for _ in range(5):
        h.guard.poll_once()
    assert h.spawn_calls == [], "存活 pid 的浅探不可达只升级，不 respawn"
    assert h.stopped == []
    assert h.guard.running is True
    events = [e["event"] for e in _read_events(h.paths.events)]
    assert "kernel_slow_unobservable" in events

    # 独立死亡证据：lease pid 退出 → 3 连失后 respawn
    h.alive.discard(h.pid)
    for _ in range(3):
        h.guard.poll_once()
    assert len(h.spawn_calls) == 1, "pid 确认退出后按阈值 respawn"
