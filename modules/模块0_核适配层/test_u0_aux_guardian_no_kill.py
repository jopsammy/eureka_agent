# -*- coding: utf-8 -*-
"""u0_aux_guardian 红先证：aux 守护对齐 no-kill（阶段A：补）。

覆盖：
- ward 存活但额外健康失败（宽限期后）→ 只观察/升级，不 terminate、不重启；
  仅 ward 进程真实退出（poll 返回码）才走既有重启；
- 核健康探测失败达阈值 → 只观察/升级，不 terminate ward、守护不退出；
  仅显式独立死亡证据（kernel_death_evidence_fn）才随核退出。
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import test_u0_aux_guardian as base  # noqa: E402
import 模块0_核适配层.u0_aux_guardian as aux  # noqa: E402


def _events(tmp_path):
    return base.read_events(tmp_path)


def test_ward_unhealthy_alive_only_observed_no_kill_no_restart(tmp_path):
    clock = base.FakeClock()
    state = {"extra": True}
    terminated = []
    g = base.make_guardian(
        tmp_path, clock=clock, kernel_alive=True,
        extra=lambda: state["extra"],
        terminate=lambda pid: terminated.append(pid) or True,
        thresholds={
            "miss_threshold": 3, "poll_interval_s": 1.0,
            "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
            "max_restarts_per_window": 5, "restart_window_s": 3600.0,
            "stable_reset_s": 60.0, "ward_startup_grace_s": 5.0,
        },
    )
    g._setup_orphan_protection()
    g.poll_once()
    pid = g.ward_pid
    clock.advance(6.0)
    state["extra"] = False
    g.poll_once()
    g.poll_once()
    assert terminated == [], "ward 存活时 health 失败不得 terminate"
    assert len(g.spawn_calls) == 1, "不得因额外健康失败重启 ward"
    assert g.ward_pid == pid
    evs = [e.get("event") for e in _events(tmp_path)]
    assert "ward_unhealthy_observed" in evs
    assert "ward_terminated" not in evs

    # 独立死亡证据：进程真实退出 → 既有重启路径。
    g.ward_proc.rc = 3
    clock.advance(1.0)
    g.poll_once()
    for _ in range(3):
        clock.advance(100.0)
        g.poll_once()
    assert len(g.spawn_calls) == 2


def test_kernel_unobservable_no_ward_kill_then_death_evidence_exits(tmp_path):
    clock = base.FakeClock()
    state = {"alive": False}
    terminated = []
    g = base.make_guardian(
        tmp_path, clock=clock, kernel_alive=True,
        terminate=lambda pid: terminated.append(pid) or True,
        thresholds={
            "miss_threshold": 2, "poll_interval_s": 1.0,
            "restart_backoff_s": (1.0,), "max_restarts_per_window": 5,
            "restart_window_s": 3600.0, "stable_reset_s": 60.0,
            "ward_startup_grace_s": 5.0,
        },
    )
    g.kernel_probe_fn = lambda: True
    g._setup_orphan_protection()
    g.poll_once()
    pid = g.ward_pid
    g.kernel_probe_fn = lambda: state["alive"]
    assert g.poll_once() is True
    assert g.poll_once() is True
    assert terminated == [], "核 health miss 不得 terminate ward"
    assert g.stopping is False
    assert g.state != "kernel_dead"
    assert g.ward_pid == pid
    evs = [e.get("event") for e in _events(tmp_path)]
    assert "kernel_unobservable_escalated" in evs

    # 仅独立死亡证据才随核退出。
    g.kernel_death_evidence_fn = lambda: "lease_pid_dead"
    assert g.poll_once() is False
    assert pid in terminated
    assert g.state == "kernel_dead"
