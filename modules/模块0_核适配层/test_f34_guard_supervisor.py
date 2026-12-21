# -*- coding: utf-8 -*-
"""wave-6：f34-E 守卫常驻看护 + 心跳韧性 + 缺席可见 的通道 A 测试。

覆盖：
- RED-A（树级豁免已在既有 `test_a02_parent_waiting_active_child_is_exempt` 钉住；本文件
  另证 supervisor 在守卫健康时不干预、缺席时可见）；
- RED-B：`atomic_write_json` 在 `os.replace` 失败时改前 False（心跳丢失）→ 改后降级可写；
- RED-C：守卫缺席/拉起失败**可见**（supervisor status + kernel status + healthz 块 +
  start_dev 实例状态映射）。
"""

from __future__ import annotations

import json
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_guard_supervisor as sup_mod  # noqa: E402
import f34_hang_guard as guard_mod  # noqa: E402
import guardian_config as gc  # noqa: E402
import kernel_guardian as kg  # noqa: E402


def _paths(tmp_path):
    return {
        "pidfile": str(tmp_path / "eureka_guard.pid"),
        "heartbeat": str(tmp_path / "heartbeat.json"),
        "events": str(tmp_path / "events.jsonl"),
        "log": str(tmp_path / "eureka_guard.log"),
        "shared_lock": str(tmp_path / "f34_shared.lock"),
    }


class _Clock:
    def __init__(self, t=1000.0, ms=1_700_000_000_000):
        self.t = float(t)
        self.ms = int(ms)

    def __call__(self):
        return self.t

    def wall_ms(self):
        return self.ms


def _probe(*, alive, fresh, present=True, supervisor_alive=False, pid=4242):
    return {
        "present": present,
        "alive": alive,
        "fresh": fresh,
        "pid": pid if present else None,
        "pidfile": "x",
        "heartbeat": {},
        "heartbeatPath": "x",
        "freshness": {"state": "fresh" if fresh else "blind"},
        "supervisorPid": 9000 if supervisor_alive else None,
        "supervisorAlive": supervisor_alive,
        "supervisorPidfile": "sp",
    }


def test_supervisor_reuses_healthy_guard(tmp_path):
    clock = _Clock()
    launches = []
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=True, fresh=True),
        launch_fn=lambda args, **kw: launches.append(kw) or {},
        now_fn=clock, wall_ms_fn=clock.wall_ms,
    )
    status = sup.tick(kernel_ready=True)
    assert status["state"] == "running"
    assert status["healthy"] is True
    assert launches == []


def test_supervisor_returns_running_after_launch(tmp_path):
    clock = _Clock()
    state = {"healthy": False}
    launches = []

    def _probe_fn(_paths):
        return _probe(alive=state["healthy"], fresh=state["healthy"],
                      present=True)

    def _launch(args, **kw):
        launches.append(args)
        return {"launched": True, "reason": "spawned_detached"}

    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path), probe_fn=_probe_fn, launch_fn=_launch,
        now_fn=clock, wall_ms_fn=clock.wall_ms,
    )
    first = sup.tick(kernel_ready=True)
    assert first["state"] == "starting"
    assert len(launches) == 1
    state["healthy"] = True
    clock.t += 6
    second = sup.tick(kernel_ready=True)
    assert second["state"] == "running"


def test_supervisor_does_not_launch_before_kernel_ready(tmp_path):
    clock = _Clock()
    launches = []
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=False, fresh=False, present=False),
        launch_fn=lambda args, **kw: launches.append(args) or {},
        now_fn=clock, wall_ms_fn=clock.wall_ms,
    )
    status = sup.tick(kernel_ready=False)
    assert status["state"] == "degraded"
    assert status["lastReason"] == "kernel_not_ready"
    assert launches == []


def test_supervisor_lock_held_blocked_visible(tmp_path):
    clock = _Clock()
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=False, fresh=False, present=False),
        launch_fn=lambda args, **kw: {"launched": False,
                                      "reason": "lock_held_no_pidfile"},
        now_fn=clock, wall_ms_fn=clock.wall_ms,
    )
    status = sup.tick(kernel_ready=True)
    assert status["state"] == "blocked"
    assert status["lastReason"] == "lock_held_no_pidfile"


def test_supervisor_launch_failure_is_error_not_silent(tmp_path):
    """RED-C：拉起失败必须暴露为 error/degraded（旧实现无任何可见状态）。"""
    clock = _Clock()
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=False, fresh=False, present=False),
        launch_fn=lambda args, **kw: {"launched": False,
                                      "reason": "spawned_detached_not_ready"},
        now_fn=clock, wall_ms_fn=clock.wall_ms,
    )
    status = sup.tick(kernel_ready=True)
    assert status["state"] == "error"
    assert status["consecutiveFailures"] == 1
    assert status["lastReason"] == "spawned_detached_not_ready"
    assert status["enabled"] is True


def test_supervisor_stale_alive_without_supervisor_forces_relaunch(tmp_path):
    """活但心跳陈旧且自身 supervisor 不在 → 有界后按精确 PID 强拉。"""
    clock = _Clock()
    launches = []
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=True, fresh=False, supervisor_alive=False),
        launch_fn=lambda args, **kw: launches.append(args) or {
            "launched": True, "reason": "spawned_detached"},
        now_fn=clock, wall_ms_fn=clock.wall_ms,
        stale_force_after_ms=30_000,
    )
    first = sup.tick(kernel_ready=True)
    assert first["state"] == "degraded"
    assert launches == []
    clock.ms += 31_000
    clock.t += 31.0
    second = sup.tick(kernel_ready=True)
    assert len(launches) == 1
    assert getattr(launches[0], "force", False) is True


def test_supervisor_stop_uses_stop_fn(tmp_path):
    calls = []
    sup = sup_mod.F34GuardSupervisor(
        paths=_paths(tmp_path),
        probe_fn=lambda p: _probe(alive=True, fresh=True),
        stop_fn=lambda paths: calls.append(paths) or {"stopped": True},
    )
    result = sup.stop()
    assert result["stopped"] is True
    assert len(calls) == 1


# ---------------------------------------------------------------------------
# RED-A（补）：守卫树级豁免——活跃子存在时父不判挂；子静默才可仲裁。
# 既有 test_a02 已用 FakeClock 钉定；此处补「registry 树活动 -> _tree_last_activity」。
# ---------------------------------------------------------------------------


def test_tree_last_activity_uses_active_grandchild():
    now = 10_000
    guard = object.__new__(guard_mod.HangGuard)
    guard.registry = {}

    def _entry(sid, last):
        entry = guard_mod.SessionEntry(
            session_id=sid, seeded_at_ms=0, last_activity_ms=last,
            last_activity_type="message.part.delta")
        guard.registry[sid] = entry
        return entry

    root = _entry("root", now - 60_000)
    child = _entry("child", now - 40_000)
    grand = _entry("grand", now - 100)   # 活跃孙
    guard._children = {"root": ["child"], "child": ["grand"]}
    tree_last = guard._tree_last_activity("root", {})
    assert tree_last == now - 100
    # 反事实：孙也静默 → tree_last 回落到更旧
    grand.last_activity_ms = now - 50_000
    assert guard._tree_last_activity("root", {}) == now - 40_000


# ---------------------------------------------------------------------------
# RED-B：atomic_write_json 心跳降级写（改前 os.replace 失败即 False）
# ---------------------------------------------------------------------------


def _old_atomic_write_json(path, payload):
    """改前算法（仅主路径 replace，失败直接 False）——用于反事实 RED。"""
    parent = os.path.dirname(os.path.abspath(path))
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, exist_ok=True)
    tmp = "%s.%d.tmp" % (path, os.getpid())
    try:
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError:
        try:
            if os.path.exists(tmp):
                os.remove(tmp)
        except OSError:
            pass
        return False


def test_atomic_write_json_recoverable_when_replace_fails(tmp_path, monkeypatch):
    path = str(tmp_path / "heartbeat.json")

    def _boom(*_args, **_kwargs):
        raise OSError("file temporarily locked")

    monkeypatch.setattr(os, "replace", _boom)
    red = _old_atomic_write_json(path, {"seq": 1})
    assert red is False, "RED: 改前实现丢弃心跳（外部判活盲区）"
    green = guard_mod.atomic_write_json(path, {"seq": 2})
    assert green is True, "GREEN: 改后降级直写，心跳可写"
    with open(path, "r", encoding="utf-8") as handle:
        assert json.load(handle) == {"seq": 2}


# ---------------------------------------------------------------------------
# RED-C：kernel_guardian 生命周期 + 省缺可见
# ---------------------------------------------------------------------------


class _FakeSupervisor:
    def __init__(self):
        self.ticks = []
        self.stops = 0
        self._state = "running"

    def tick(self, *, kernel_ready=True):
        self.ticks.append(kernel_ready)
        return {"enabled": True, "state": self._state, "healthy": True,
                "alive": True, "fresh": True}

    def stop(self):
        self.stops += 1
        return {"stopped": True}

    def status(self):
        return {"enabled": True, "state": self._state, "healthy": True,
                "alive": True, "fresh": True}


def _guard_paths(tmp_path):
    return kg.GuardPaths(
        lease=str(tmp_path / "lease.json"),
        guard_record=str(tmp_path / "guard.json"),
        lock=str(tmp_path / "lock"),
        launch_lock=str(tmp_path / "launch.lock"),
        reset_flag=str(tmp_path / "reset.flag"),
        events=str(tmp_path / "events.log"),
        birth_dir=str(tmp_path / "birth"),
        stdout=str(tmp_path / "stdout.log"),
        stderr=str(tmp_path / "stderr.log"),
        guard_stdout=str(tmp_path / "g_stdout.log"),
        guard_stderr=str(tmp_path / "g_stderr.log"),
    )


def test_kernel_guardian_poll_ticks_f34_supervisor(tmp_path, monkeypatch):
    fake = _FakeSupervisor()
    guard = kg.KernelGuardian(
        paths=_guard_paths(tmp_path), backend="prokaryon",
        canonical_port=23336, f34_supervisor=fake,
        health_fn=lambda port: None, spawn_fn=lambda port, env: None,
        port_scan_fn=lambda: [], other_port_scan_fn=lambda: [],
    )
    monkeypatch.setattr(guard, "_poll_kernel_once", lambda: True)
    assert guard.poll_once() is True
    assert fake.ticks == [False]   # state != ready -> kernel_ready False

    guard.running = True
    guard.state = "ready"
    assert guard.poll_once() is True
    assert fake.ticks[-1] is True


def test_kernel_guardian_status_and_shutdown_expose_f34(tmp_path):
    fake = _FakeSupervisor()
    guard = kg.KernelGuardian(
        paths=_guard_paths(tmp_path), backend="prokaryon",
        canonical_port=23336, f34_supervisor=fake,
        health_fn=lambda port: None, spawn_fn=lambda port, env: None,
        port_scan_fn=lambda: [], other_port_scan_fn=lambda: [],
    )
    snapshot = guard.status_snapshot()
    assert snapshot["f34Guard"]["state"] == "running"
    guard._shutdown()
    assert fake.stops == 1


def test_f34_guard_status_absent_is_visible(tmp_path):
    env = {
        "EUREKA_F34_GUARD_PIDFILE_PATH": str(tmp_path / "eureka_guard.pid"),
        "EUREKA_F34_GUARD_HEARTBEAT_PATH": str(tmp_path / "heartbeat.json"),
        "EUREKA_F34_GUARD_EVENTS_PATH": str(tmp_path / "events.jsonl"),
        "EUREKA_F34_GUARD_LOG_PATH": str(tmp_path / "eureka_guard.log"),
        "EUREKA_F34_GUARD_SHARED_LOCK_PATH": str(tmp_path / "f34_shared.lock"),
        "EUREKA_ISOLATION": "shared",
    }
    block = kg.f34_guard_status(env, now_ms=1_700_000_000_000)
    assert block["enabled"] is True
    assert block["present"] is False
    assert block["alive"] is False
    assert block["state"] == "absent"


def test_f34_guard_status_running_and_degraded(tmp_path):
    pidfile = tmp_path / "eureka_guard.pid"
    heartbeat = tmp_path / "heartbeat.json"
    env = {
        "EUREKA_F34_GUARD_PIDFILE_PATH": str(pidfile),
        "EUREKA_F34_GUARD_HEARTBEAT_PATH": str(heartbeat),
        "EUREKA_F34_GUARD_EVENTS_PATH": str(tmp_path / "events.jsonl"),
        "EUREKA_F34_GUARD_LOG_PATH": str(tmp_path / "eureka_guard.log"),
        "EUREKA_F34_GUARD_SHARED_LOCK_PATH": str(tmp_path / "f34_shared.lock"),
        "EUREKA_ISOLATION": "shared",
    }
    now = 1_700_000_000_000
    pidfile.write_text(json.dumps({"pid": os.getpid()}), encoding="utf-8")
    heartbeat.write_text(json.dumps({"asOfMs": now - 1000, "tickMs": 5000,
                                     "staleFactor": 3, "state": "running"}),
                         encoding="utf-8")
    block = kg.f34_guard_status(env, now_ms=now)
    assert block["state"] == "running"
    assert block["fresh"] is True
    # 心跳陈旧 -> degraded（仍 alive；不静默成 absent）
    block2 = kg.f34_guard_status(env, now_ms=now + 60_000)
    assert block2["state"] == "degraded"
    assert block2["alive"] is True


def test_healthz_f34_guard_block_absent(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_F34_GUARD_PIDFILE_PATH",
                       str(tmp_path / "eureka_guard.pid"))
    monkeypatch.setenv("EUREKA_F34_GUARD_HEARTBEAT_PATH",
                       str(tmp_path / "heartbeat.json"))
    monkeypatch.delenv("EUREKA_ISOLATION", raising=False)
    package_root = os.path.dirname(HERE)
    if package_root not in sys.path:
        sys.path.insert(0, package_root)
    import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
    block = bridge.f34_guard_healthz_block()
    assert block["enabled"] is True
    assert block["state"] == "absent"
    assert block["alive"] is False


def test_start_dev_f34_wire_failure_is_exposed():
    """RED-C（start_dev 侧）：失败不得只有一行 WARN——必须写入实例状态可见块。"""
    root = os.path.dirname(os.path.dirname(HERE))
    with open(os.path.join(root, "start_dev.py"), "r", encoding="utf-8") as handle:
        src = handle.read()
    assert "def _f34_guard_state(" in src
    assert "state.update(f34_guard=" in src
    assert "state.warn(" in src and "f34_e guard absent" in src


def test_f34_supervise_enabled_auto_shared_full_off():
    assert kg._f34_supervise_enabled("on", {}) is True
    assert kg._f34_supervise_enabled("off", {}) is False
    assert kg._f34_supervise_enabled("auto", {"EUREKA_ISOLATION": "shared"}) is True
    assert kg._f34_supervise_enabled("auto", {"EUREKA_ISOLATION": "full"}) is False
    assert kg._f34_supervise_enabled(
        "auto", {"EUREKA_F34_GUARD_SUPERVISE": "0"}) is False


def test_build_f34_supervisor_uses_f34_paths(tmp_path):
    pidfile = tmp_path / "eureka_guard.pid"
    env = {
        "EUREKA_F34_GUARD_PIDFILE_PATH": str(pidfile),
        "EUREKA_F34_GUARD_HEARTBEAT_PATH": str(tmp_path / "heartbeat.json"),
        "EUREKA_F34_GUARD_EVENTS_PATH": str(tmp_path / "events.jsonl"),
        "EUREKA_F34_GUARD_LOG_PATH": str(tmp_path / "eureka_guard.log"),
        "EUREKA_F34_GUARD_SHARED_LOCK_PATH": str(tmp_path / "f34_shared.lock"),
        "EUREKA_ISOLATION": "shared",
    }
    paths = _guard_paths(tmp_path)
    sup = kg.build_f34_supervisor(paths, canonical_port=23336,
                                  backend="prokaryon", env=env)
    assert sup is not None
    assert sup.enabled is True
    assert sup.paths["pidfile"] == str(pidfile)
    assert sup.lease_path == paths.lease
    args = sup._build_args()
    assert args.pidfile == str(pidfile)
    assert args.lease == paths.lease
    assert args.kernel_protocol == "prokaryon"
    assert int(args.canonical_port) == 23336


def test_status_report_includes_f34_guard(tmp_path):
    paths = _guard_paths(tmp_path)
    report = kg.status_report(paths, now_ms=1_700_000_000_000)
    assert "f34Guard" in report
    assert report["f34Guard"]["state"] in ("absent", "degraded", "running")

