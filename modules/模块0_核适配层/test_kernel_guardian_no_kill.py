# -*- coding: utf-8 -*-
"""kernel_guardian no-kill 红先证：存活 pid 不因 health miss / ours_unhealthy 被杀。

覆盖：
- comm 未接线的 legacy 路径：pid 存活 + health 失败多次 → 只升级、不 respawn；
- 仅 pid 退出（独立死亡证据）后按 miss 阈值 respawn；
- ours_unhealthy 连续确认达阈值 → 只 fail_loud/升级，不再 reclaim/kill 存活 pid；
- OURS_UNHEALTHY_CONFIRM_THRESHOLD 常量保留可读（=3）。
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import test_mod17_guardian_no_kill as h  # noqa: E402
import kernel_guardian as kg  # noqa: E402


def test_legacy_comm_off_alive_pid_never_respawns_then_dead_respawns(tmp_path):
    ctx = h._make(tmp_path, alive_pids=[5001], comm_enabled=False, health_none=True)
    h._seed_running(ctx, 5001)
    for _ in range(10):
        ctx.guard.poll_once()
    assert ctx.spawn_calls == [], "legacy 路径也不得因 health miss 杀活 pid"
    assert ctx.stopped == []
    events = [e["event"] for e in h._read_events(ctx.paths.events)]
    assert "kernel_slow_unobservable" in events

    # 独立死亡证据：lease pid 退出。
    ctx.alive.discard(5001)
    for _ in range(3):
        ctx.guard.poll_once()
    assert ctx.spawn_calls, "进程确认退出后应 respawn"
    assert ctx.spawn_calls[-1]["port"] == 4096


def test_ours_unhealthy_no_reclaim_kill_after_confirmations(tmp_path):
    paths = h._paths(tmp_path)
    scan = [{"port": 4096, "pid": 7001}]
    alive = {7001}
    stopped = []
    calls = []

    class Owner:
        def evaluate(self, pid):
            return kg.OwnershipResult(kg.OWNER_OURS, reason="fake")

    def stop_pid_fn(pid, tree=False):
        stopped.append((int(pid), bool(tree)))
        alive.discard(int(pid))
        return True

    def spawn(port, env):
        calls.append(port)
        return type("P", (), {"pid": 9001})()

    clock = h._Clock()
    guard = kg.KernelGuardian(
        paths=paths,
        spawn_fn=spawn,
        health_fn=lambda port: None,
        port_scan_fn=lambda: list(scan),
        ownership=Owner(),
        lock=h._Lock(),
        pid_alive_fn=lambda pid: int(pid) in alive,
        stop_pid_fn=stop_pid_fn,
        wait_pid_dead_fn=lambda pid: int(pid) not in alive,
        sleep_fn=clock.sleep, now_fn=clock.now,
        poll_interval_s=5.0, miss_threshold=3, probe_window_s=5.0,
        second_kernel_scan_every=12,
        avail_mb_fn=lambda: 16384, rss_mb_fn=lambda: 50,
        plugin_preseed_fn=lambda *a, **k: True, mask_env_fn=lambda: {},
    )
    old = kg.build_lease_payload(
        lease_id="stale-ours", guard_pid=999999, kernel_pid=7001,
        actual_port=4096, config_path="C:/cfg/opencode.json", config_hash="h",
        adopted=False, fallback_used=False, fallback_reason=None,
        fallback_from=None, state="ready", generation=1, guard_seq=1,
        started_at="2026-12-15T00:00:00+08:00",
    )
    assert kg.atomic_write_json(paths.lease, old)

    actions = []
    for _ in range(5):
        d = guard.startup_decision()
        actions.append((d.get("action"), d.get("reason")))
        guard.apply_decision(d)

    assert not any(a == "reclaim" for a, _ in actions), actions
    assert stopped == [], "healthz 失败不得终止存活的本工程核"
    assert 7001 in alive
    assert calls == [], "ours_unhealthy 不得 spawn 第二核"
    assert kg.OURS_UNHEALTHY_CONFIRM_THRESHOLD == 3
    events = [e["event"] for e in h._read_events(paths.events)]
    assert "ours_unhealthy_confirm" in events
    assert "reclaim_unhealthy" not in events
    assert "reclaim_done" not in events
