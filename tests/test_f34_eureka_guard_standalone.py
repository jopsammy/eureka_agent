# -*- coding: utf-8 -*-
"""WP-A 单测：f34_e launcher（单例/stop/isolation/双启）+ start_dev ensure。

不启真实核 / dev / 桥；守卫用 fake guard 脚本。单案远小于 120s。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
MODULES_DIR = os.path.join(ROOT, "modules")
MODULE_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, MODULE_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import f34_eureka_guard_standalone as launcher  # noqa: E402
import guardian_config as gc  # noqa: E402
import start_dev  # noqa: E402

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
LAUNCHER = os.path.join(MODULE_DIR, "f34_eureka_guard_standalone.py")


def _paths(tmp_path):
    return {
        "pidfile": str(tmp_path / "eureka_guard.pid"),
        "heartbeat": str(tmp_path / "heartbeat.json"),
        "events": str(tmp_path / "events.jsonl"),
        "log": str(tmp_path / "eureka_guard.log"),
        "shared_lock": str(tmp_path / "f34_shared.lock"),
        "bridge_sidecar": str(tmp_path / "bridge_instance.json"),
    }


def _wait_until(predicate, timeout_s=10.0, interval_s=0.1):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if predicate():
            return True
        time.sleep(interval_s)
    return False


# ---------------------------------------------------------------------------
# 参数转发 / 命令构造
# ---------------------------------------------------------------------------


def test_forwarded_args_scope_and_no_lock_leak(tmp_path):
    paths = _paths(tmp_path)
    args = launcher.make_args(
        lease=str(tmp_path / "lease.json"),
        pidfile=paths["pidfile"],
        heartbeat=paths["heartbeat"],
        events=paths["events"],
        log=paths["log"],
        shared_lock=paths["shared_lock"],
        bridge_sidecar=paths["bridge_sidecar"],
        canonical_port=23336,
        scope=str(tmp_path / "ws"),
        agents_db=["a.db", "b.db"],
    )
    forwarded = launcher._forwarded_args(args)
    assert "--scope-directory" in forwarded
    assert forwarded[forwarded.index("--scope-directory") + 1] == str(tmp_path / "ws")
    assert "--canonical-port" in forwarded
    assert forwarded[forwarded.index("--canonical-port") + 1] == "23336"
    assert "--bridge-sidecar" in forwarded
    assert forwarded.count("--agents-db") == 2
    assert "--shared-lock" not in forwarded, "launcher-only lock 不得转发给守卫"


def test_build_guard_command_points_to_launcher_hold_run(tmp_path):
    args = launcher.make_args(**_paths(tmp_path))
    command = launcher.build_guard_command(args)
    assert os.path.basename(command[2]) == "f34_eureka_guard_standalone.py"
    assert "--hold-run" in command


# ---------------------------------------------------------------------------
# 跨进程单例 / 双启
# ---------------------------------------------------------------------------


def test_hold_run_double_launch_only_one_wins(tmp_path):
    paths = _paths(tmp_path)
    fake = tmp_path / "fake_guard.py"
    fake.write_text("import time\ntime.sleep(3.0)\n", encoding="utf-8")
    cmd = [
        sys.executable, "-u", LAUNCHER, "--hold-run",
        "--guard-script", str(fake),
        "--shared-lock", paths["shared_lock"],
        "--pidfile", paths["pidfile"],
        "--heartbeat", paths["heartbeat"],
        "--events", paths["events"],
        "--log", paths["log"],
    ]
    p1 = subprocess.Popen(cmd, creationflags=_NO_WINDOW,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert _wait_until(lambda: launcher.lock_is_held(paths["shared_lock"])), \
            "第一个守卫应在启动后持有 f34_shared.lock"
        second = subprocess.run(cmd, creationflags=_NO_WINDOW,
                                capture_output=True, text=True, timeout=60)
        assert second.returncode == launcher.ALREADY_RUNNING_EXIT, \
            f"双启第二个必须显式 already_running，实际 {second.returncode}: {second.stdout}{second.stderr}"
        first_rc = p1.wait(timeout=60)
        assert first_rc == 0, "第一个守卫应正常结束（fake guard sleep 结束）"
    finally:
        if p1.poll() is None:
            subprocess.run(["taskkill", "/PID", str(p1.pid), "/T", "/F"],
                           capture_output=True, creationflags=_NO_WINDOW)


def test_lock_is_held_detects_external_holder(tmp_path):
    lock_path = tmp_path / "held.lock"
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys,time; sys.path.insert(0,%r); import f34_eureka_guard_standalone as l; "
         "lk=l.CrossProcessLock(%r); assert lk.acquire(); time.sleep(3.0)"
         % (MODULE_DIR, str(lock_path))],
        creationflags=_NO_WINDOW,
    )
    try:
        assert _wait_until(lambda: launcher.lock_is_held(str(lock_path)))
        assert launcher.lock_is_held(str(lock_path)) is True
        probe = launcher.CrossProcessLock(str(lock_path))
        assert probe.acquire(blocking=False) is False, "外部持锁时本进程必须拿不到锁"
    finally:
        holder.wait(timeout=30)


def test_hold_run_returns_already_running_when_lock_held(tmp_path):
    paths = _paths(tmp_path)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys,time; sys.path.insert(0,%r); import f34_eureka_guard_standalone as l; "
         "lk=l.CrossProcessLock(%r); assert lk.acquire(); time.sleep(3.0)"
         % (MODULE_DIR, paths["shared_lock"])],
        creationflags=_NO_WINDOW,
    )
    ran = {"called": False}

    def _run(argv):
        ran["called"] = True
        return 0

    try:
        assert _wait_until(lambda: launcher.lock_is_held(paths["shared_lock"]))
        args = launcher.make_args(
            shared_lock=paths["shared_lock"],
            pidfile=paths["pidfile"], heartbeat=paths["heartbeat"],
            events=paths["events"], log=paths["log"],
        )
        rc = launcher.hold_run(args, run_fn=_run)
        assert rc == launcher.ALREADY_RUNNING_EXIT
        assert ran["called"] is False, "拿不到锁时不得运行守卫"
    finally:
        holder.wait(timeout=30)


# ---------------------------------------------------------------------------
# status / stop
# ---------------------------------------------------------------------------


def test_status_reports_freshness_and_endpoints(tmp_path, capsys):
    paths = _paths(tmp_path)
    with open(paths["heartbeat"], "w", encoding="utf-8") as fh:
        json.dump({"asOfMs": int(time.time() * 1000), "pid": os.getpid(),
                   "kernelBaseUrl": "http://127.0.0.1:23336"}, fh)
    with open(paths["bridge_sidecar"], "w", encoding="utf-8") as fh:
        json.dump({"bridgePort": 8770}, fh)
    with open(paths["pidfile"], "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid()}, fh)
    with open(launcher.supervisor_pidfile(paths["pidfile"]), "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid()}, fh)
    rc = launcher.status(
        {"pidfile": paths["pidfile"], "heartbeat": paths["heartbeat"],
         "tick_ms": 5000, "stale_factor": 3,
         "bridge_sidecar": paths["bridge_sidecar"]},
        json_output=True,
    )
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert out["running"] is True
    assert out["freshness"]["state"] == "fresh"
    assert out["kernelBaseUrl"] == "http://127.0.0.1:23336"
    assert out["bridgePort"] == 8770
    assert out["supervisorAlive"] is True
    assert out["supervisorPid"] == os.getpid()


def test_stop_terminates_exact_pid(tmp_path):
    pidfile = tmp_path / "guard.pid"
    proc = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"],
                            creationflags=_NO_WINDOW)
    try:
        with open(pidfile, "w", encoding="utf-8") as fh:
            json.dump({"pid": proc.pid}, fh)
        assert _wait_until(lambda: launcher.base.pid_alive(proc.pid))
        rc = launcher.stop(str(pidfile), json_output=True)
        assert rc == 0
        assert not pidfile.exists()
        assert _wait_until(lambda: not launcher.base.pid_alive(proc.pid)), \
            "精确 PID 必须被终止"
    finally:
        if proc.poll() is None:
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                           capture_output=True, creationflags=_NO_WINDOW)


def test_stop_missing_pidfile_returns_2(tmp_path):
    assert launcher.stop(str(tmp_path / "absent.pid"), json_output=True) == 2


# ---------------------------------------------------------------------------
# 隔离键
# ---------------------------------------------------------------------------


def test_instance_guard_env_has_f34_isolation_keys(tmp_path):
    env7 = gc.instance_guard_env(str(tmp_path), "dev-7")
    env8 = gc.instance_guard_env(str(tmp_path), "dev-8")
    expected = {
        "EUREKA_F34_GUARD_PIDFILE_PATH",
        "EUREKA_F34_GUARD_HEARTBEAT_PATH",
        "EUREKA_F34_GUARD_EVENTS_PATH",
        "EUREKA_F34_GUARD_LOG_PATH",
        "EUREKA_F34_GUARD_SHARED_LOCK_PATH",
        "EUREKA_TIME_WALL_GRANT_PATH",
        "EUREKA_F34_AGENTS_DB",
        "EUREKA_BRIDGE_SIDECAR_PATH",
        "EUREKA_BASH_KILL_AUDIT_PATH",
        "EUREKA_MADOKA_STATE_PATH",
    }
    assert expected.issubset(env7)
    for key in expected:
        assert env7[key] != env8[key], f"{key} 必须每实例独立"
        assert os.path.join("instances", "dev-7") in env7[key]
    # 每实例 agents.db（避免 auto-discovery 命中人类库）
    assert env7["EUREKA_F34_AGENTS_DB"].replace("\\", "/").endswith(
        "instances/dev-7/userData/Data/agents.db")
    assert start_dev._f34_agents_db_from_env(env7) == (env7["EUREKA_F34_AGENTS_DB"],)
    # 每实例 bridge sidecar（full 隔离下守卫只连本实例桥）
    assert env7["EUREKA_BRIDGE_SIDECAR_PATH"].replace("\\", "/").endswith(
        "instances/dev-7/bridge/bridge_instance.json")
    # G3 命令树收割审计路径每实例独立
    assert env7["EUREKA_BASH_KILL_AUDIT_PATH"].replace("\\", "/").endswith(
        "instances/dev-7/bash_kills.jsonl")
    # W3 长墙 B：madoka 状态源每实例独立
    assert env7["EUREKA_MADOKA_STATE_PATH"].replace("\\", "/").endswith(
        "instances/dev-7/madoka_state.json")
    # f34_paths 消费同一单点：env 覆盖优先生效
    resolved = gc.f34_paths(env7)
    assert resolved["pidfile"] == env7["EUREKA_F34_GUARD_PIDFILE_PATH"]
    assert resolved["shared_lock"] == env7["EUREKA_F34_GUARD_SHARED_LOCK_PATH"]
    assert resolved["grant"] == env7["EUREKA_TIME_WALL_GRANT_PATH"]


def test_build_hang_guard_args_bridge_sidecar_isolation(tmp_path):
    env7 = gc.instance_guard_env(str(tmp_path), "dev-7")
    args = start_dev._build_hang_guard_args(env7, kernel_port=23343,
                                            kernel_protocol="prokaryon")
    assert args.bridge_sidecar == env7["EUREKA_BRIDGE_SIDECAR_PATH"]
    forwarded = launcher._forwarded_args(args)
    assert "--bridge-sidecar" in forwarded
    assert forwarded[forwarded.index("--bridge-sidecar") + 1] == \
        env7["EUREKA_BRIDGE_SIDECAR_PATH"]


# ---------------------------------------------------------------------------
# W3 旋钮：短窗 env 透传 / 默认值不变
# ---------------------------------------------------------------------------


def test_env_short_window_passthrough_through_wire():
    captured = {}

    def _ensure(env, **kwargs):
        captured.update(kwargs)
        return {"ok": True, "guardPid": 1, "reason": "ready"}

    env = {"EUREKA_F34_WINDOW_MS": "8000", "EUREKA_F34_TICK_MS": "1000"}
    args = start_dev.build_arg_parser().parse_args([])
    res = start_dev._wire_hang_guard(
        args, env, kernel_port=23336, kernel_backend="prokaryon", ensure_fn=_ensure)
    assert res["ok"] is True
    assert captured["window_ms"] == 8000
    assert captured["tick_ms"] == 1000


def test_env_short_window_passthrough_to_args(tmp_path):
    captured = {}

    def _launch(args, *, wait_ready_s=0.0, python=None):
        captured["args"] = args
        return {"launched": True, "reason": "ready", "pid": 9}

    env = gc.instance_guard_env(str(tmp_path), "dev-7")
    env.update({"EUREKA_F34_WINDOW_MS": "8000", "EUREKA_F34_TICK_MS": "1000"})
    start_dev.ensure_hang_guard(
        env, kernel_port=23343,
        probe_fn=lambda paths: {"present": False, "alive": False},
        launch_fn=_launch)
    assert captured["args"].window_ms == 8000
    assert captured["args"].tick_ms == 1000


def test_default_window_unchanged_and_invalid_env_ignored(tmp_path):
    captured = {}

    def _launch(args, *, wait_ready_s=0.0, python=None):
        captured["args"] = args
        return {"launched": True, "reason": "ready", "pid": 9}

    # 未设 env → 守卫默认 900000/5000
    start_dev.ensure_hang_guard(
        {}, probe_fn=lambda paths: {"present": False, "alive": False},
        launch_fn=_launch)
    assert captured["args"].window_ms == 900_000
    assert captured["args"].tick_ms == 5_000

    # 非法 env 不得改变产品默认
    start_dev.ensure_hang_guard(
        {"EUREKA_F34_WINDOW_MS": "abc", "EUREKA_F34_TICK_MS": "-5"},
        probe_fn=lambda paths: {"present": False, "alive": False},
        launch_fn=_launch)
    assert captured["args"].window_ms == 900_000
    assert captured["args"].tick_ms == 5_000


# ---------------------------------------------------------------------------
# start_dev.ensure_hang_guard（ensure-only）
# ---------------------------------------------------------------------------


def test_ensure_hang_guard_reuses_alive_guard(tmp_path):
    called = {"launch": False}

    def _launch(*args, **kwargs):
        called["launch"] = True
        raise AssertionError("已有活守卫时不得重复拉起")

    res = start_dev.ensure_hang_guard(
        {},
        probe_fn=lambda paths: {"present": True, "alive": True, "pid": 4321},
        launch_fn=_launch,
    )
    assert res == {"ok": True, "guardPid": 4321, "reason": "already_running"}
    assert called["launch"] is False


def test_ensure_hang_guard_launches_with_isolation_paths(tmp_path):
    captured = {}

    def _launch(args, *, wait_ready_s=0.0, python=None):
        captured["args"] = args
        captured["wait"] = wait_ready_s
        return {"launched": True, "reason": "ready", "pid": 5555}

    env = gc.instance_guard_env(str(tmp_path), "dev-7")
    res = start_dev.ensure_hang_guard(
        env, kernel_port=23343,
        probe_fn=lambda paths: {"present": False, "alive": False},
        launch_fn=_launch,
    )
    assert res["ok"] is True and res["guardPid"] == 5555
    args = captured["args"]
    assert args.pidfile == env["EUREKA_F34_GUARD_PIDFILE_PATH"]
    assert args.heartbeat == env["EUREKA_F34_GUARD_HEARTBEAT_PATH"]
    assert args.shared_lock == env["EUREKA_F34_GUARD_SHARED_LOCK_PATH"]
    assert args.canonical_port == 23343
    assert captured["wait"] == 30.0


def test_build_hang_guard_args_scope_and_agents_db(tmp_path):
    env = gc.instance_guard_env(str(tmp_path), "dev-9")
    env.pop("EUREKA_F34_AGENTS_DB", None)  # 验证 generic 回退
    env["EUREKA_AGENTS_DB"] = "x.db,y.db"
    args = start_dev._build_hang_guard_args(env, kernel_port=23344,
                                            scope_directory="D:/ws")
    assert args.scope == "D:/ws"
    assert args.agents_db == ["x.db", "y.db"]
    assert args.bridge_sidecar


def test_f34_agents_db_precedence(tmp_path):
    env = gc.instance_guard_env(str(tmp_path), "dev-9")
    env["EUREKA_AGENTS_DB"] = "human.db"
    # 每实例 F34 键优先，避免命中人类库
    assert start_dev._f34_agents_db_from_env(env) == (
        env["EUREKA_F34_AGENTS_DB"],)


# ---------------------------------------------------------------------------
# W2：kernel-protocol / lease 参数 / main 接线开关
# ---------------------------------------------------------------------------


def test_build_hang_guard_args_kernel_protocol_and_lease(tmp_path):
    env = gc.instance_guard_env(str(tmp_path), "dev-7")
    args = start_dev._build_hang_guard_args(
        env, kernel_port=23343, kernel_protocol="prokaryon")
    assert args.kernel_protocol == "prokaryon"
    assert args.canonical_port == 23343
    assert args.lease == env["EUREKA_KERNEL_LEASE_PATH"]  # full 实例 lease
    forwarded = launcher._forwarded_args(args)
    assert "--kernel-protocol" in forwarded
    assert forwarded[forwarded.index("--kernel-protocol") + 1] == "prokaryon"

    legacy = start_dev._build_hang_guard_args({}, kernel_port=4096,
                                              kernel_protocol="opencode")
    assert legacy.kernel_protocol == "opencode"
    assert "--kernel-protocol" in launcher._forwarded_args(legacy)


def test_wire_hang_guard_disabled_does_not_launch():
    called = {"ensure": False}

    def _ensure(*a, **k):
        called["ensure"] = True
        raise AssertionError("--no-f34-guard 时不得调用 ensure")

    args = start_dev.build_arg_parser().parse_args(["--no-f34-guard"])
    assert args.no_f34_guard is True
    res = start_dev._wire_hang_guard(
        args, {}, kernel_port=23336, kernel_backend="prokaryon", ensure_fn=_ensure)
    assert res == {"ok": True, "skipped": True, "fatal": False, "reason": "disabled"}
    assert called["ensure"] is False


def test_wire_hang_guard_failure_warn_by_default():
    args = start_dev.build_arg_parser().parse_args([])
    assert args.require_f34_guard is False
    res = start_dev._wire_hang_guard(
        args, {}, kernel_port=23336, kernel_backend="prokaryon",
        ensure_fn=lambda *a, **k: {"ok": False, "reason": "boom"})
    assert res["ok"] is False and res["fatal"] is False
    assert res["reason"] == "boom"


def test_wire_hang_guard_failure_fatal_when_required():
    args = start_dev.build_arg_parser().parse_args(["--require-f34-guard"])
    assert args.require_f34_guard is True
    res = start_dev._wire_hang_guard(
        args, {}, kernel_port=23336, kernel_backend="prokaryon",
        ensure_fn=lambda *a, **k: {"ok": False, "reason": "boom"})
    assert res["ok"] is False and res["fatal"] is True


def test_wire_hang_guard_success_passes_protocol():
    captured = {}

    def _ensure(env, **kwargs):
        captured.update(kwargs)
        return {"ok": True, "guardPid": 777, "reason": "ready"}

    args = start_dev.build_arg_parser().parse_args([])
    res = start_dev._wire_hang_guard(
        args, {}, kernel_port=23336, kernel_backend="prokaryon", ensure_fn=_ensure)
    assert res["ok"] is True and res["guardPid"] == 777
    assert captured["kernel_port"] == 23336
    assert captured["kernel_protocol"] == "prokaryon"


def test_main_wires_hang_guard_after_bridge():
    import inspect

    # 真实启动链：main → run_foreground → _startup_and_wait。
    main_src = inspect.getsource(start_dev.main)
    run_src = inspect.getsource(start_dev.run_foreground)
    startup_src = inspect.getsource(start_dev._startup_and_wait)
    assert "_startup_and_wait(" in run_src
    assert "_wire_hang_guard(" in startup_src, "启动链必须调用 f34 守卫接线"
    assert startup_src.index("_wire_hang_guard(") > startup_src.index("ensure_bridge_standalone("), \
        "f34 守卫必须在桥就绪之后接线"
    assert "cmd_detach" in main_src or "run_foreground" in main_src


# ---------------------------------------------------------------------------
# W3 ensure 状态机（not ready / lock 竞争 / require fatal）
# ---------------------------------------------------------------------------


def test_ensure_not_ready_ok_false():
    def _launch(args, *, wait_ready_s=0.0, python=None):
        return {"launched": True, "reason": "spawned_detached_not_ready", "pid": 500}

    res = start_dev.ensure_hang_guard(
        {}, probe_fn=lambda p: {"present": False, "alive": False}, launch_fn=_launch)
    assert res["ok"] is False
    assert res["reason"] == "spawned_detached_not_ready"


def test_ensure_not_ready_require_fatal():
    args = start_dev.build_arg_parser().parse_args(["--require-f34-guard"])
    res = start_dev._wire_hang_guard(
        args, {}, kernel_port=23336, kernel_backend="prokaryon",
        ensure_fn=lambda *a, **k: {"ok": False, "reason": "spawned_detached_not_ready"})
    assert res["ok"] is False and res["fatal"] is True


def test_ensure_lock_held_no_pidfile_fail():
    def _launch(args, *, wait_ready_s=0.0, python=None):
        return {"launched": False, "reason": "lock_held_no_pidfile"}

    res = start_dev.ensure_hang_guard(
        {}, probe_fn=lambda p: {"present": False, "alive": False}, launch_fn=_launch)
    assert res["ok"] is False
    assert res["reason"] == "lock_held_no_pidfile"


def test_ensure_already_running_waits_ready():
    state = {"probes": 0}

    def _probe(paths):
        state["probes"] += 1
        if state["probes"] == 1:
            return {"present": False, "alive": False}
        return {"present": True, "alive": True, "pid": 1234}

    def _launch(args, *, wait_ready_s=0.0, python=None):
        return {"launched": False, "reason": "already_running"}

    res = start_dev.ensure_hang_guard(
        {}, probe_fn=_probe, launch_fn=_launch,
        readiness_fn=lambda paths, timeout_s: True)
    assert res["ok"] is True and res["reason"] == "already_running"
    assert res["guardPid"] == 1234


def test_launch_detached_lock_held_no_pidfile(tmp_path):
    paths = _paths(tmp_path)
    holder = subprocess.Popen(
        [sys.executable, "-c",
         "import sys,time; sys.path.insert(0,%r); import f34_eureka_guard_standalone as l; "
         "lk=l.CrossProcessLock(%r); assert lk.acquire(); time.sleep(3.0)"
         % (MODULE_DIR, paths["shared_lock"])],
        creationflags=_NO_WINDOW,
    )

    def _boom(*a, **k):
        raise AssertionError("lock 被占且无 pidfile 时不得盲目 spawn")

    try:
        assert _wait_until(lambda: launcher.lock_is_held(paths["shared_lock"]))
        args = launcher.make_args(**paths)
        result = launcher.launch_detached(args, popen_factory=_boom)
        assert result["launched"] is False
        assert result["reason"] == launcher.LOCK_HELD_NO_PIDFILE
    finally:
        holder.wait(timeout=30)


def test_launch_detached_live_pidfile_already_running(tmp_path):
    paths = _paths(tmp_path)
    with open(paths["pidfile"], "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid()}, fh)
    args = launcher.make_args(**paths)
    result = launcher.launch_detached(
        args, popen_factory=lambda *a, **k: (_ for _ in ()).throw(
            AssertionError("活守卫时不得 spawn")))
    assert result["launched"] is False
    assert result["reason"] == "already_running"
    assert result["pid"] == os.getpid()


# ---------------------------------------------------------------------------
# W3 watch supervisor / stop 顺序
# ---------------------------------------------------------------------------


def test_build_command_supervise_vs_hold_run_and_no_watch(tmp_path):
    args = launcher.make_args(**_paths(tmp_path))
    assert "--supervise" in launcher.build_guard_command(args, as_supervisor=True)
    assert "--hold-run" in launcher.build_guard_command(args, as_supervisor=False)
    assert launcher.launch_mode(None, launcher.make_args()) is True
    assert launcher.launch_mode(None, launcher.make_args(no_watch=True)) is False
    # 产品 ensure 默认未关闭 watch
    assert start_dev._build_hang_guard_args({}).no_watch is False


def test_supervise_starts_guard_then_watch_and_cleans_pidfile(tmp_path):
    paths = _paths(tmp_path)
    args = launcher.make_args(**paths)
    sp = launcher.supervisor_pidfile(args.pidfile)
    calls = []

    def _launch(a, **kw):
        calls.append(("launch", kw))
        return {"launched": True, "reason": "ready", "pid": 111}

    def _watch(a, **kw):
        calls.append(("watch", kw))
        assert os.path.exists(sp), "watch 运行期间 supervisor pidfile 必须在场"
        return 0

    rc = launcher.supervise(args, watch_fn=_watch, launch_fn=_launch)
    assert rc == 0
    assert [c[0] for c in calls] == ["launch", "watch"]
    assert not os.path.exists(sp), "supervisor 退出后必须清理自身 pidfile"


def test_stop_stops_supervisor_before_guard(tmp_path, monkeypatch):
    paths = _paths(tmp_path)
    sp = launcher.supervisor_pidfile(paths["pidfile"])
    with open(paths["pidfile"], "w", encoding="utf-8") as fh:
        json.dump({"pid": 1001}, fh)
    with open(sp, "w", encoding="utf-8") as fh:
        json.dump({"pid": 1000}, fh)
    alive = {1000, 1001}
    order = []

    monkeypatch.setattr(launcher.base, "pid_alive",
                        lambda pid: int(pid) in alive)

    def _term(pid, timeout_s=5.0):
        order.append(int(pid))
        alive.discard(int(pid))
        return True

    monkeypatch.setattr(launcher.base, "terminate_pid", _term)
    rc = launcher.stop(paths["pidfile"], json_output=True)
    assert rc == 0
    assert order == [1000, 1001], "必须先停 supervisor 再停 guard"


def test_wait_guard_ready_requires_fresh_heartbeat(tmp_path):
    paths = _paths(tmp_path)
    with open(paths["pidfile"], "w", encoding="utf-8") as fh:
        json.dump({"pid": os.getpid()}, fh)
    probes = {
        "pidfile": paths["pidfile"],
        "heartbeat": paths["heartbeat"],
        "tick_ms": 5000,
        "stale_factor": 3,
    }
    with open(paths["heartbeat"], "w", encoding="utf-8") as fh:
        json.dump({"asOfMs": int(time.time() * 1000), "pid": os.getpid()}, fh)
    assert launcher.wait_guard_ready(probes, timeout_s=0.0) is True

    with open(paths["heartbeat"], "w", encoding="utf-8") as fh:
        json.dump({"asOfMs": int(time.time() * 1000) - 9_999_999,
                   "pid": os.getpid()}, fh)
    assert launcher.wait_guard_ready(probes, timeout_s=0.0) is False


# ---------------------------------------------------------------------------
# W3 残余：30s 就绪 / 一次重试 / agents.db 隔离 / watch backoff / bash audit
# ---------------------------------------------------------------------------


def test_ensure_retries_once_then_ready():
    waits = []

    def _launch(args, *, wait_ready_s=0.0, python=None):
        waits.append(wait_ready_s)
        if len(waits) == 1:
            return {"launched": True, "reason": "spawned_detached_not_ready", "pid": 501}
        return {"launched": True, "reason": "ready", "pid": 502}

    res = start_dev.ensure_hang_guard(
        {}, probe_fn=lambda p: {"present": False, "alive": False}, launch_fn=_launch)
    assert res["ok"] is True and res["guardPid"] == 502
    assert waits == [30.0, 5.0], "首轮 30s + 一次内部短重试 ≤5s"


def test_ensure_not_ready_after_retry_fails():
    waits = []

    def _launch(args, *, wait_ready_s=0.0, python=None):
        waits.append(wait_ready_s)
        return {"launched": True, "reason": "spawned_detached_not_ready", "pid": 1}

    res = start_dev.ensure_hang_guard(
        {}, probe_fn=lambda p: {"present": False, "alive": False}, launch_fn=_launch)
    assert res["ok"] is False
    assert len(waits) == 2 and waits[1] <= 5.0


def test_explicit_agents_db_disables_auto(tmp_path):
    env = gc.instance_guard_env(str(tmp_path), "dev-7")
    args = start_dev._build_hang_guard_args(env)
    assert args.no_agents_db_auto is True
    forwarded = launcher._forwarded_args(args)
    assert "--no-agents-db-auto" in forwarded
    assert forwarded.count("--agents-db") == 1

    # shared（无显式 agents.db）→ 保留 auto-discovery
    shared_args = start_dev._build_hang_guard_args({})
    assert shared_args.no_agents_db_auto is False
    assert "--no-agents-db-auto" not in launcher._forwarded_args(shared_args)


def test_watch_backoff_first_restart_within_5s(tmp_path):
    args = launcher.make_args(**_paths(tmp_path))
    assert args.watch_interval_s == 1.0
    assert args.watch_miss_threshold == 2
    launches = []
    clock = {"t": 0.0}

    def _status(paths):
        return 2

    def _launch(a, **kw):
        launches.append(kw.get("wait_ready_s"))
        return {"launched": True, "reason": "ready"}

    def _sleep(seconds):
        clock["t"] += seconds

    rc = launcher.watch(
        args, status_fn=_status, launch_fn=_launch,
        sleep_fn=_sleep, monotonic_fn=lambda: clock["t"])
    assert rc == 1, "有界预算耗尽应返回 1"
    assert launches, "必须发生重启"
    assert launches[0] == launcher.WATCH_RESPAWN_WAIT_S
    assert launcher.WATCH_RESPAWN_WAIT_S <= 5.0


# ---------------------------------------------------------------------------
# W3 长墙 B：madoka state 按实例隔离 / seed / gate 读取
# ---------------------------------------------------------------------------


def _madoka_payload(enabled=True, tier=None, session_id=None, revision=0):
    return {
        "enabled": enabled,
        "phase": "eureka" if enabled else "chatbox",
        "tier": tier,
        "session_id": session_id,
        "revision": revision,
        "updated_at": "2026-12-01T00:00:00+08:00",
        "actor": "test",
    }


def test_seed_madoka_copies_enabled_global(tmp_path):
    global_path = tmp_path / "global_madoka.json"
    global_path.write_text(json.dumps(_madoka_payload(True, tier="commander",
                                                      session_id="ses_x", revision=5)),
                           encoding="utf-8")
    inst = tmp_path / "inst" / "madoka_state.json"
    res = gc.seed_instance_madoka_state(str(inst), str(global_path))
    assert res["seeded"] is True and res["source"] == "global"
    data = json.loads(inst.read_text(encoding="utf-8"))
    assert data["enabled"] is True and data["tier"] == "commander"
    assert data["session_id"] == "ses_x" and data["revision"] == 5


def test_seed_madoka_seeds_enabled_when_missing(tmp_path):
    inst = tmp_path / "inst" / "madoka_state.json"
    res = gc.seed_instance_madoka_state(str(inst), str(tmp_path / "absent.json"))
    assert res["seeded"] is True and res["source"] == "seed"
    data = json.loads(inst.read_text(encoding="utf-8"))
    assert data["enabled"] is True and data["phase"] == "eureka"


def test_seed_madoka_global_disabled_preserved(tmp_path):
    global_path = tmp_path / "global_madoka.json"
    global_path.write_text(json.dumps(_madoka_payload(False)), encoding="utf-8")
    before = global_path.read_bytes()
    inst = tmp_path / "inst" / "madoka_state.json"
    res = gc.seed_instance_madoka_state(str(inst), str(global_path))
    assert res["seeded"] is True and res["source"] == "seed"
    assert json.loads(inst.read_text(encoding="utf-8"))["enabled"] is True
    assert global_path.read_bytes() == before, "不得改写全局 state"


def test_seed_madoka_same_path_safety(tmp_path):
    path = str(tmp_path / "madoka_state.json")
    res = gc.seed_instance_madoka_state(path, path)
    assert res["seeded"] is False and res["reason"] == "instance_equals_global"


def test_start_dev_seed_full_isolation_reads_global_before_override(tmp_path, monkeypatch):
    global_path = tmp_path / "global_madoka.json"
    global_path.write_text(json.dumps(_madoka_payload(True, tier="commander")),
                           encoding="utf-8")
    inst = tmp_path / "inst" / "madoka_state.json"
    monkeypatch.setenv("EUREKA_MADOKA_STATE_PATH", str(global_path))
    res = start_dev._seed_full_isolation_madoka_state(
        {"EUREKA_MADOKA_STATE_PATH": str(inst)})
    assert res["seeded"] is True and res["source"] == "global"
    assert json.loads(inst.read_text(encoding="utf-8"))["enabled"] is True


def test_gate_governance_available_reads_instance_state(tmp_path, monkeypatch):
    import importlib

    state_path = tmp_path / "madoka_state.json"
    state_path.write_text(json.dumps(_madoka_payload(True)), encoding="utf-8")
    monkeypatch.setenv("EUREKA_MADOKA_STATE_PATH", str(state_path))

    ms = importlib.import_module("模块3_控制面闸门.madoka_state")
    monkeypatch.setattr(ms, "_state", None)
    gate = importlib.import_module("模块0_核适配层.u0_madoka_gate")
    assert gate.governance_available() is True

    state_path.write_text(json.dumps(_madoka_payload(False)), encoding="utf-8")
    monkeypatch.setattr(ms, "_state", None)
    assert gate.governance_available() is False, "instance 切 chatbox 后必须不可用"


# ---------------------------------------------------------------------------
# W3 长墙 B：资源自停测试旋钮（仅显式 env 覆盖；产品默认不变）
# ---------------------------------------------------------------------------


def test_f34_resource_env_passthrough():
    env = {"EUREKA_F34_MIN_AVAIL_MB": "4096", "EUREKA_F34_RSS_LIMIT_MB": "2048"}
    args = start_dev._build_hang_guard_args(env)
    assert args.min_avail_mb == 4096
    assert args.rss_limit_mb == 2048
    forwarded = launcher._forwarded_args(args)
    assert forwarded[forwarded.index("--min-avail-mb") + 1] == "4096"
    assert forwarded[forwarded.index("--rss-limit-mb") + 1] == "2048"


def test_f34_resource_env_default_unchanged():
    args = start_dev._build_hang_guard_args({})
    assert args.min_avail_mb == 3072
    assert args.rss_limit_mb == 1024
    assert launcher.make_args().min_avail_mb == 3072
    assert launcher.make_args().rss_limit_mb == 1024


def test_f34_resource_env_zero_disables():
    args = start_dev._build_hang_guard_args(
        {"EUREKA_F34_MIN_AVAIL_MB": "0", "EUREKA_F34_RSS_LIMIT_MB": "0"})
    assert args.min_avail_mb == 0, "avail < 0 恒 false → 禁用"
    assert args.rss_limit_mb == start_dev.F34_RSS_DISABLED_MB
    assert args.rss_limit_mb > 1024
    forwarded = launcher._forwarded_args(args)
    assert forwarded[forwarded.index("--min-avail-mb") + 1] == "0"
    assert forwarded[forwarded.index("--rss-limit-mb") + 1] == \
        str(start_dev.F34_RSS_DISABLED_MB)


def test_f34_resource_env_invalid_ignored():
    args = start_dev._build_hang_guard_args(
        {"EUREKA_F34_MIN_AVAIL_MB": "abc", "EUREKA_F34_RSS_LIMIT_MB": "-3"})
    assert args.min_avail_mb == 3072
    assert args.rss_limit_mb == 1024


def test_f34_resource_env_reaches_ensure_launch_args():
    captured = {}

    def _launch(args, *, wait_ready_s=0.0, python=None):
        captured["args"] = args
        return {"launched": True, "reason": "ready", "pid": 1}

    start_dev.ensure_hang_guard(
        {"EUREKA_F34_MIN_AVAIL_MB": "0"},
        probe_fn=lambda p: {"present": False, "alive": False}, launch_fn=_launch)
    assert captured["args"].min_avail_mb == 0


# ---------------------------------------------------------------------------
# 2026-12-19 资源门对齐：3072 硬底 / 6144 仅警告（f34_hang_guard 基线）
# ---------------------------------------------------------------------------


def test_f34_resource_policy_defaults_3072_across_launchers():
    import f34_eureka_guard as eg
    import f34_hang_guard as base
    import f34_hang_guard_standalone as hang_launcher

    assert base.DEFAULT_MIN_AVAIL_MB == 3072
    assert base.RESOURCE_WARN_MB == 6144
    assert base.Config().min_avail_mb == 3072
    assert eg.EurekaConfig().min_avail_mb == 3072

    base_args = base._build_parser().parse_args([])
    assert base_args.min_avail_mb == 3072
    assert base.config_from_args(base_args).min_avail_mb == 3072
    assert hang_launcher._build_parser().parse_args([]).min_avail_mb == 3072

    e_args = launcher._build_parser().parse_args([])
    assert e_args.min_avail_mb == 3072
    assert eg.config_from_args(e_args).min_avail_mb == 3072
    assert launcher._effective_min_avail_mb(launcher.make_args()) == 3072


def test_watch_and_resource_backoff_default_min_avail_3072(tmp_path):
    paths = _paths(tmp_path)
    args = launcher.make_args(
        **paths,
        watch_max_restarts=0,
        watch_max_iterations=4,
        watch_miss_threshold=1,
        watch_interval_s=0.05,
        resource_backoff_s=0.05,
        resource_backoff_max_s=1.0,
    )
    assert args.min_avail_mb == 3072
    path_map = launcher._paths_from_args(args)
    with open(path_map["heartbeat"], "w", encoding="utf-8") as fh:
        json.dump(
            {
                "pid": 4321,
                "asOfMs": 1,
                "state": "stopped",
                "stopReason": "resource_guard:avail 3500MB < 3072MB",
            },
            fh,
        )

    class _Mono:
        def __init__(self):
            self.t = 0.0

        def __call__(self):
            return self.t

        def sleep(self, s):
            self.t += max(0.0, float(s))

    mono = _Mono()
    state = {"healthy": False, "launches": 0}

    def _status(_paths):
        return 0 if state["healthy"] else 2

    def _launch(_a, **_kw):
        state["launches"] += 1
        state["healthy"] = True
        return {"launched": True, "reason": "ready", "pid": 999}

    rc = launcher.watch(
        args,
        status_fn=_status,
        launch_fn=_launch,
        sleep_fn=mono.sleep,
        monotonic_fn=mono,
        avail_probe=lambda: 3500,
    )
    assert rc == 0
    assert state["launches"] == 1
    watch_log = paths["events"] + ".watch.jsonl"
    events = [
        json.loads(line)
        for line in open(watch_log, encoding="utf-8").read().splitlines()
        if line.strip()
    ]
    detected = [e for e in events if e.get("kind") == "resource_stop_detected"]
    assert detected and detected[0]["minAvailMb"] == 3072
    resume = [e for e in events if e.get("kind") == "resource_backoff_resume"]
    assert resume and resume[0]["minAvailMb"] == 3072


def test_resource_backoff_default_gate_waits_below_3072(tmp_path):
    paths = _paths(tmp_path)
    args = launcher.make_args(
        **paths,
        resource_backoff_s=0.5,
        resource_backoff_max_s=1.0,
    )

    class _Mono:
        def __init__(self):
            self.t = 0.0

        def __call__(self):
            return self.t

        def sleep(self, s):
            self.t += max(0.0, float(s))

    class _Writer:
        def __init__(self):
            self.items = []

        def append(self, item):
            self.items.append(item)

    writer = _Writer()
    mono = _Mono()
    ok = launcher._resource_backoff(
        args,
        launcher._paths_from_args(args),
        writer,
        status_fn=lambda _p: 2,
        avail_probe=lambda: 3071,
        sleep_fn=mono.sleep,
        monotonic_fn=mono,
        cause="resource_guard:test",
    )
    assert ok is False
    timeout = writer.items[-1]
    assert timeout["kind"] == "resource_backoff_timeout"
    assert timeout["minAvailMb"] == 3072
    assert all(item.get("minAvailMb") == 3072 for item in writer.items)






