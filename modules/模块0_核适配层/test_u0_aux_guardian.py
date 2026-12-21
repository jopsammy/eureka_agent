# -*- coding: utf-8 -*-
"""u0_aux_guardian 通用守护引擎单测（fake spawn / health / clock / terminate）。

覆盖（对应 spec FC1–FC5）：
- FC1 核死连续 N 次 → terminate ward + run 返回 + kernel_dead 事件
- FC2 核活 ward 死 → 有界退避重启；预算耗尽 → restart_exhausted 显式事件
- FC3 已健康 ward adopt 不重复 spawn
- FC4 单实例跨进程锁 → 第二守护 already_running（run 返回 3）
- FC5 无孤儿：Job Object / parent-pid / 皆无显式告警
- 附加：资源低不 spawn；ward 宽限期后不健康 → 重启；stop_flow 精确停守护+ward；
        launch_detached already_running。
"""
from __future__ import annotations

import json
import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pytest  # noqa: E402

import 模块0_核适配层.u0_aux_guardian as aux  # noqa: E402


# ---------------------------------------------------------------------------
# fakes
# ---------------------------------------------------------------------------


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.now = float(start)

    def __call__(self) -> float:
        return self.now

    def advance(self, dt: float) -> None:
        self.now += float(dt)


class FakeProc:
    def __init__(self, pid: int) -> None:
        self.pid = int(pid)
        self.rc = None

    def poll(self):
        return self.rc


class FakeLock:
    def __init__(self) -> None:
        self.acquired = False

    def acquire(self) -> bool:
        if self.acquired:
            return False
        self.acquired = True
        return True

    def release(self) -> None:
        self.acquired = False


class FakeJob:
    def __init__(self, assign_ok: bool = True) -> None:
        self.assign_ok = assign_ok
        self.closed = False
        self.assigned = []

    def assign(self, pid: int) -> bool:
        self.assigned.append(pid)
        return self.assign_ok

    def close(self) -> None:
        self.closed = True


def make_paths(tmp_path):
    return aux.AuxGuardPaths(
        guard_record=str(tmp_path / "guard.json"),
        lock=str(tmp_path / "guard.lock"),
        launch_lock=str(tmp_path / "launch.lock"),
        events=str(tmp_path / "events.log"),
        ward_stdout=str(tmp_path / "ward.out"),
        ward_stderr=str(tmp_path / "ward.err"),
        guard_stdout=str(tmp_path / "guard.out"),
        guard_stderr=str(tmp_path / "guard.err"),
    )


def read_events(tmp_path):
    path = tmp_path / "events.log"
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            out.append({"raw": line})
    return out


def event_names(tmp_path):
    return [e.get("event") for e in read_events(tmp_path)]


def make_guardian(tmp_path, *, clock, kernel_alive=True, spawn=None,
                  health=None, adopt_pid=None, terminate=None,
                  extra=None, conflict=None, job_factory=None,
                  parent_pid_flag="--parent-pid", thresholds=None,
                  avail_mb=16000, rss_mb=100, lock=None,
                  resume_fn=None, kill_fn=None, kernel_backend="",
                  lease_port_fn=None, kernel_identity_fn=None,
                  enforce_identity=False, ward_marker=None):
    spawn_calls = []

    def _spawn(ppid):
        proc = FakeProc(100 + len(spawn_calls))
        spawn_calls.append(ppid)
        return proc

    spawn = spawn or _spawn
    g = aux.AuxGuardian(
        name="hsg",
        paths=make_paths(tmp_path),
        kernel_base="http://127.0.0.1:23336",
        kernel_probe_fn=lambda: kernel_alive,
        spawn_ward_fn=spawn,
        ward_health_fn=health,
        ward_conflict_fn=conflict,
        ward_alive_extra_fn=extra,
        adopt_pid_fn=adopt_pid,
        terminate_ward_fn=terminate or (lambda pid: True),
        clock=clock,
        sleep_fn=lambda _s: None,
        thresholds=thresholds or {
            "miss_threshold": 2, "poll_interval_s": 1.0,
            "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
            "max_restarts_per_window": 5, "restart_window_s": 3600.0,
            "stable_reset_s": 60.0, "ward_startup_grace_s": 5.0,
        },
        parent_pid_flag=parent_pid_flag,
        job_factory=job_factory if job_factory is not None else (lambda: None),
        lock_factory=None,
        lock=lock,
        pid_alive_fn=lambda _pid: True,
        resume_fn=resume_fn or (lambda _pid: True),
        kill_fn=kill_fn or (lambda _pid: True),
        avail_mb_fn=lambda: avail_mb,
        rss_mb_fn=lambda: rss_mb,
        max_ticks=None,
        kernel_backend=kernel_backend,
        lease_port_fn=lease_port_fn,
        kernel_identity_fn=kernel_identity_fn,
        enforce_kernel_identity=enforce_identity,
        ward_marker=ward_marker,
    )
    g.spawn_calls = spawn_calls
    return g


# ---------------------------------------------------------------------------
# FC1 核死 → 杀 ward + 退出
# ---------------------------------------------------------------------------


def test_fc1_kernel_unobservable_no_kill_then_death_evidence_stops(tmp_path):
    clock = FakeClock()
    terminated = []
    g = make_guardian(tmp_path, clock=clock, kernel_alive=False,
                      terminate=lambda pid: terminated.append(pid) or True)
    # 先让 ward 正常起（核先活一 tick）
    g.kernel_probe_fn = lambda: True
    g._setup_orphan_protection()
    assert g.poll_once() is True
    assert g.ward_pid is not None
    ward_pid = g.ward_pid
    # 核健康 miss 连续 2 次：只观察/升级，不 terminate
    g.kernel_probe_fn = lambda: False
    assert g.poll_once() is True
    assert g.poll_once() is True
    assert ward_pid not in terminated
    assert g.stopping is False and g.state != "kernel_dead"
    assert "kernel_unobservable_escalated" in event_names(tmp_path)
    # 仅独立死亡证据才随核退出
    g.kernel_death_evidence_fn = lambda: "lease_pid_dead"
    assert g.poll_once() is False
    assert ward_pid in terminated
    assert "kernel_dead" in event_names(tmp_path)
    assert g.stopping is True and g.state == "kernel_dead"


# ---------------------------------------------------------------------------
# FC2 ward 死 → 有界退避重启 + 预算耗尽
# ---------------------------------------------------------------------------


def test_fc2_ward_death_schedules_bounded_restart(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      thresholds={
                          "miss_threshold": 3, "poll_interval_s": 1.0,
                          "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
                          "max_restarts_per_window": 5, "restart_window_s": 3600.0,
                          "stable_reset_s": 60.0, "ward_startup_grace_s": 5.0,
                      })
    g._setup_orphan_protection()
    assert g.poll_once() is True  # 首次立即 spawn（delay 0）
    assert len(g.spawn_calls) == 1
    # ward 死亡
    g.ward_proc.rc = 1
    clock.advance(1.0)
    g.poll_once()  # 观测死亡 → 排程
    # 下一次 tick 排程（next_restart_at 未设 → 立即设 delay）
    clock.advance(0.1)
    g.poll_once()
    assert g._next_restart_at is not None
    # 越过退避时间 → 重启
    clock.advance(g._next_restart_at - clock.now + 0.01)
    g.poll_once()
    assert len(g.spawn_calls) == 2
    assert "ward_started" in event_names(tmp_path)


def test_fc2_restart_budget_exhausted_emits_event(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      thresholds={
                          "miss_threshold": 3, "poll_interval_s": 1.0,
                          "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
                          "max_restarts_per_window": 1, "restart_window_s": 3600.0,
                          "stable_reset_s": 60.0, "ward_startup_grace_s": 5.0,
                      })
    g._setup_orphan_protection()
    g.poll_once()  # 初始 spawn（不计入 restart 预算）
    assert len(g.spawn_calls) == 1
    # 第一次重启（消耗预算）
    g.ward_proc.rc = 1
    clock.advance(1.0)
    g.poll_once()
    clock.advance(0.1)
    g.poll_once()
    clock.advance(100.0)
    g.poll_once()
    assert len(g.spawn_calls) == 2
    # 第二次死亡 → 预算耗尽
    g.ward_proc.rc = 1
    clock.advance(1.0)
    g.poll_once()
    clock.advance(100.0)
    g.poll_once()
    assert g.exhausted is True
    assert g.state == "exhausted"
    assert "restart_exhausted" in event_names(tmp_path)


# ---------------------------------------------------------------------------
# FC3 adopt 不重复 spawn
# ---------------------------------------------------------------------------


def test_fc3_adopt_does_not_spawn(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      health=lambda: True, adopt_pid=lambda: 555)
    g._setup_orphan_protection()
    assert g.poll_once() is True
    assert g.adopted is True
    assert g.ward_pid == 555
    assert g.spawn_calls == []
    assert "ward_adopted" in event_names(tmp_path)


def test_fc3_adopt_lost_then_restart(tmp_path):
    clock = FakeClock()
    state = {"healthy": True}
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      health=lambda: state["healthy"], adopt_pid=lambda: 555)
    g._setup_orphan_protection()
    g.poll_once()
    assert g.adopted is True
    state["healthy"] = False
    g.poll_once()  # adopt_lost → 排程
    assert g.adopted is False
    clock.advance(0.1)
    g.poll_once()
    clock.advance(100.0)
    g.poll_once()
    assert len(g.spawn_calls) == 1
    assert "adopt_lost" in event_names(tmp_path)


# ---------------------------------------------------------------------------
# FC4 单实例锁
# ---------------------------------------------------------------------------


def test_fc4_second_guardian_already_running(tmp_path):
    lock = FakeLock()
    g1 = make_guardian(tmp_path, clock=FakeClock(), kernel_alive=True, lock=lock)
    g2 = make_guardian(tmp_path, clock=FakeClock(), kernel_alive=True, lock=lock)
    # g1 先占锁
    assert g1.acquire_runtime_lock() is True
    rc = g2.run()  # 拿不到锁 → 3
    assert rc == 3
    assert "already_running" in event_names(tmp_path)


# ---------------------------------------------------------------------------
# FC5 无孤儿三路
# ---------------------------------------------------------------------------


def test_fc5_job_object_preferred(tmp_path):
    clock = FakeClock()
    job = FakeJob(assign_ok=True)
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      job_factory=lambda: job)
    g._setup_orphan_protection()
    assert g.orphan_protection == aux.ORPHAN_JOB
    g.poll_once()
    assert g._job_bound is True
    assert job.assigned == [g.ward_pid]


def test_fc5_parent_pid_fallback_when_job_unavailable(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      job_factory=lambda: None)
    g._setup_orphan_protection()
    assert g.orphan_protection == aux.ORPHAN_PARENT
    g.poll_once()
    # spawn 收到守护自己的 pid（作为 --parent-pid 兜底）
    assert g.spawn_calls == [os.getpid()]


def test_fc5_none_warns_when_no_channel(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      job_factory=lambda: None, parent_pid_flag="")
    g._setup_orphan_protection()
    assert g.orphan_protection == aux.ORPHAN_NONE
    assert "orphan_protection_unavailable" in event_names(tmp_path)


def test_fc5_job_assign_failure_degrades_to_parent_pid(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      job_factory=lambda: FakeJob(assign_ok=False))
    g._setup_orphan_protection()
    g.poll_once()
    assert g.orphan_protection == aux.ORPHAN_PARENT
    assert "job_assign_failed" in event_names(tmp_path)


# ---------------------------------------------------------------------------
# 附加：资源门 / 不健康重启 / stop_flow / launch_detached
# ---------------------------------------------------------------------------


def test_resource_low_defers_spawn(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True, avail_mb=1000)
    g._setup_orphan_protection()
    g.poll_once()
    assert g.spawn_calls == []
    assert g.state == "waiting_resource"
    assert "resource_low" in event_names(tmp_path)


# ---------------------------------------------------------------------------
# 2026-12-19 资源门对齐：3072 硬底 / 6144 仅警告（目标机 8GB 允许 ward spawn）
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("avail_mb", [3500, 3072])
def test_resource_gate_allows_spawn_in_warn_band_at_3072(tmp_path, avail_mb):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True, avail_mb=avail_mb)
    g._setup_orphan_protection()
    assert aux.MIN_AVAIL_MB == 3072
    assert g.min_avail_mb == 3072

    g.poll_once()

    assert len(g.spawn_calls) == 1
    assert g.state == "running"
    assert "resource_low" not in event_names(tmp_path)
    # RED 反事实：旧 6144 硬门会拒 spawn（waiting_resource）⇒ 必须红
    assert g.spawn_calls != []


def test_resource_gate_denies_spawn_below_3072(tmp_path):
    clock = FakeClock()
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True, avail_mb=3071)
    g._setup_orphan_protection()

    g.poll_once()

    assert g.spawn_calls == []
    assert g.state == "waiting_resource"
    lows = [e for e in read_events(tmp_path) if e.get("event") == "resource_low"]
    assert lows and lows[-1]["thresholdMb"] == 3072


def test_ward_unhealthy_alive_observed_no_kill_then_exit_restarts(tmp_path):
    clock = FakeClock()
    state = {"extra": True}
    terminated = []
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      extra=lambda: state["extra"],
                      terminate=lambda pid: terminated.append(pid) or True,
                      thresholds={
                          "miss_threshold": 3, "poll_interval_s": 1.0,
                          "restart_backoff_s": (1.0, 2.0, 4.0, 8.0),
                          "max_restarts_per_window": 5, "restart_window_s": 3600.0,
                          "stable_reset_s": 60.0, "ward_startup_grace_s": 5.0,
                      })
    g._setup_orphan_protection()
    g.poll_once()
    pid = g.ward_pid
    clock.advance(6.0)  # 过宽限期
    state["extra"] = False
    g.poll_once()
    assert terminated == [], "ward 存活时额外健康失败不得 terminate"
    assert len(g.spawn_calls) == 1
    assert "ward_unhealthy_observed" in event_names(tmp_path)
    # 独立死亡证据：进程真实退出 → 重启
    g.ward_proc.rc = 1
    clock.advance(1.0)
    g.poll_once()
    for _ in range(3):
        clock.advance(100.0)
        g.poll_once()
    assert len(g.spawn_calls) == 2


def test_stop_flow_kills_guard_and_ward_precise(tmp_path):
    paths = make_paths(tmp_path)
    killed = []
    aux.atomic_write_json(paths.guard_record, {
        "kind": aux.KIND, "pid": 111, "wardPid": 222, "name": "hsg"})
    report = aux.stop_flow(
        paths, guard_marker="python",
        pid_alive_fn=lambda pid: int(pid) in (111, 222),
        stop_pid_fn=lambda pid: killed.append(int(pid)) or True,
    )
    assert report["stopped"] is True
    assert 111 in killed and 222 in killed
    assert not os.path.exists(paths.guard_record)


def test_launch_detached_already_running(tmp_path):
    paths = make_paths(tmp_path)
    aux.atomic_write_json(paths.guard_record, {
        "kind": aux.KIND, "pid": os.getpid(), "name": "hsg"})
    res = aux.launch_detached(
        paths=paths,
        guard_command=["python", "-c", "pass"],
        guard_marker="python",
        pid_alive_fn=lambda pid: True,
    )
    assert res["launched"] is False
    assert res["reason"] == "already_running"


# ---------------------------------------------------------------------------
# 加固（2026-12-04 红队自审）：#2 suspend+job / #3 ward 身份 / #4 核身份 / #5 lease / #6 already_running
# ---------------------------------------------------------------------------


def test_h2_suspended_spawn_assign_then_resume(tmp_path):
    clock = FakeClock()
    job = FakeJob(assign_ok=True)
    seen = {"spawn": [], "resume": []}

    def spawn(ppid, suspended=False):
        seen["spawn"].append(suspended)
        return FakeProc(200 + len(seen["spawn"]))

    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      spawn=spawn, job_factory=lambda: job,
                      resume_fn=lambda pid: seen["resume"].append(pid) or True)
    g._setup_orphan_protection()
    g.poll_once()
    assert seen["spawn"] == [True]           # 有 Job → CREATE_SUSPENDED
    assert job.assigned == [g.ward_pid]       # assign 在 resume 前
    assert seen["resume"] == [g.ward_pid]
    assert g._job_bound is True
    assert g.orphan_protection == aux.ORPHAN_JOB


def test_h2_assign_failure_kills_suspended_and_respawns_unsuspended(tmp_path):
    clock = FakeClock()
    job = FakeJob(assign_ok=False)
    calls = []

    def spawn(ppid, suspended=False):
        calls.append(suspended)
        return FakeProc(201 if len(calls) == 1 else 202)

    killed = []
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      spawn=spawn, job_factory=lambda: job,
                      kill_fn=lambda pid: killed.append(pid) or True)
    g._setup_orphan_protection()
    g.poll_once()
    assert calls == [True, False]
    assert 201 in killed
    assert g.orphan_protection == aux.ORPHAN_PARENT
    assert g.ward_pid == 202


def test_h2_resume_failure_kills_and_respawns(tmp_path):
    clock = FakeClock()
    job = FakeJob(assign_ok=True)
    calls = []

    def spawn(ppid, suspended=False):
        calls.append(suspended)
        return FakeProc(301 if len(calls) == 1 else 302)

    killed = []
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      spawn=spawn, job_factory=lambda: job,
                      resume_fn=lambda pid: False,
                      kill_fn=lambda pid: killed.append(pid) or True)
    g._setup_orphan_protection()
    g.poll_once()
    assert calls == [True, False]
    assert 301 in killed
    assert g.ward_pid == 302
    assert g.orphan_protection == aux.ORPHAN_PARENT


def test_h3_stop_flow_ward_identity_mismatch_not_killed(tmp_path):
    paths = make_paths(tmp_path)
    aux.atomic_write_json(paths.guard_record, {
        "kind": aux.KIND, "pid": 111, "wardPid": 222, "name": "hsg"})
    killed = []
    report = aux.stop_flow(
        paths, guard_marker="python", ward_marker="u0_cui_producer",
        pid_alive_fn=lambda pid: int(pid) in (111, 222),
        stop_pid_fn=lambda pid: killed.append(int(pid)) or True,
    )
    assert report.get("reason") == "ward_identity_mismatch"
    assert report["wardKilled"] is False
    assert 222 not in killed  # 不杀未核验 ward


def test_h4_kernel_identity_external_200_service_false():
    from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
    import threading

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802
            self.send_response(200)
            self.send_header("Content-Length", "2")
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *a):
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        base = "http://127.0.0.1:%d" % server.server_address[1]
        # 外部 200 服务（cmdline 非核入口）→ fail-closed False
        assert aux.kernel_identity_ok(base) is False
    finally:
        server.shutdown()


def test_h4_kernel_identity_injected_positive_and_lease_mismatch():
    base = "http://127.0.0.1:23336"
    cmd = ["python", "session/server.py", "--port", "23336"]
    assert aux.kernel_identity_ok(
        base, port_owner_fn=lambda _p: 55, cmdline_fn=lambda _pid: cmd,
        lease_reader=lambda: {"pid": 55, "actualPort": 23336}) is True
    # lease pid 与端口 owner 不一致 → False
    assert aux.kernel_identity_ok(
        base, port_owner_fn=lambda _p: 55, cmdline_fn=lambda _pid: cmd,
        lease_reader=lambda: {"pid": 99, "actualPort": 23336}) is False


def test_h4_kernel_identity_fail_observes_no_kill(tmp_path):
    clock = FakeClock()
    terminated = []
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      kernel_identity_fn=lambda: False,
                      terminate=lambda pid: terminated.append(pid) or True,
                      thresholds={
                          "miss_threshold": 2, "poll_interval_s": 1.0,
                          "restart_backoff_s": (1.0,), "max_restarts_per_window": 5,
                          "restart_window_s": 3600.0, "stable_reset_s": 60.0,
                          "ward_startup_grace_s": 5.0,
                      })
    g._setup_orphan_protection()
    assert g.poll_once() is True
    assert g.poll_once() is True
    assert terminated == [], "身份/健康失败不得 terminate ward"
    assert g.state != "kernel_dead"
    assert g.kernel_unobservable_escalations == 1
    assert "kernel_unobservable_escalated" in event_names(tmp_path)


def test_h5_legacy_lease_refresh_updates_base(tmp_path):
    clock = FakeClock()
    ports = iter([4096, 4097])
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      kernel_backend="opencode",
                      lease_port_fn=lambda: next(ports, 4097))
    g.kernel_base = "http://127.0.0.1:4096"
    g.lease_refresh_every = 1
    g._setup_orphan_protection()
    g.poll_once()
    assert g.kernel_base == "http://127.0.0.1:4096"
    g.poll_once()
    assert g.kernel_base == "http://127.0.0.1:4097"
    assert "kernel_base_refreshed" in event_names(tmp_path)


def test_h6_launch_detached_not_ready_reports_already_running(tmp_path):
    paths = make_paths(tmp_path)

    class FakeProc:
        pid = 777

    def factory(command, **kwargs):
        # 模拟「另一守护持有目标」：写 guard record（pid=999），本次 launcher 秒退
        aux.atomic_write_json(paths.guard_record, {
            "kind": aux.KIND, "pid": 999, "name": "hsg"})
        return FakeProc()

    tick = {"t": 1000.0}

    def now():
        tick["t"] += 0.1
        return tick["t"]

    res = aux.launch_detached(
        paths=paths, guard_command=["python", "-c", "pass"],
        guard_marker="python", force=True, wait_ready_s=0.5,
        popen_factory=factory, pid_alive_fn=lambda pid: True,
        now_fn=now, sleep_fn=lambda _s: None,
    )
    assert res["launched"] is False
    assert res["reason"] == "already_running"
    assert res["guardPid"] == 999


# ---------------------------------------------------------------------------
# 红队复跑：#S5 legacy lease 换口误杀 / #S9 POSIX detached
# ---------------------------------------------------------------------------


def test_s5_legacy_lease_move_before_kernel_dead(tmp_path):
    clock = FakeClock()
    state = {"port": 4096}
    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      kernel_backend="opencode",
                      lease_port_fn=lambda: state["port"])
    g.kernel_base = "http://127.0.0.1:4096"
    # 仅新口 4097 健康：旧口 4096 探测失败
    g.kernel_probe_fn = lambda: g.kernel_base.endswith(":4097")
    g._setup_orphan_protection()
    # tick1：lease 仍 4096 → 单次 miss（< threshold=2）
    g.poll_once()
    assert g._consec_miss == 1
    assert g.state != "kernel_dead"
    # 核移到 4097（lease 更新）→ 先复读再探测 → 健康 → 不判死、ward 存活
    state["port"] = 4097
    g.poll_once()
    assert g._consec_miss == 0
    assert g.state != "kernel_dead"
    assert g.ward_pid is not None


def test_s5_forced_reread_on_first_miss_avoids_death(tmp_path):
    # 即使顶部 refresh 尚未看到新口，首次 miss 的强制复读也能救回（repro_5 形态）
    clock = FakeClock()
    calls = {"n": 0}

    def lease_port():
        calls["n"] += 1
        # 第一次（顶部 refresh）读到旧口；第二次（miss 后强制复读）读到新口
        return 4096 if calls["n"] == 1 else 4097

    g = make_guardian(tmp_path, clock=clock, kernel_alive=True,
                      kernel_backend="opencode", lease_port_fn=lease_port,
                      thresholds={
                          "miss_threshold": 2, "poll_interval_s": 1.0,
                          "restart_backoff_s": (1.0,), "max_restarts_per_window": 5,
                          "restart_window_s": 3600.0, "stable_reset_s": 60.0,
                          "ward_startup_grace_s": 5.0,
                      })
    g.kernel_base = "http://127.0.0.1:4096"
    g.kernel_probe_fn = lambda: g.kernel_base.endswith(":4097")
    g._setup_orphan_protection()
    g.poll_once()
    assert g._consec_miss == 0
    assert g.state != "kernel_dead"
    assert g.ward_pid is not None


def test_s9_posix_detached_uses_start_new_session(monkeypatch):
    import os as _os
    monkeypatch.setattr(_os, "name", "posix")
    kwargs = aux.build_detached_popen_kwargs(
        env={}, stdout_handle=None, stderr_handle=None)
    assert kwargs.get("start_new_session") is True


def test_s9_windows_detached_no_start_new_session():
    kwargs = aux.build_detached_popen_kwargs(
        env={}, stdout_handle=None, stderr_handle=None)
    assert "start_new_session" not in kwargs
