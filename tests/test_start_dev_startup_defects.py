# -*- coding: utf-8 -*-
"""start_dev.py 启动缺陷 D1/D2/D3/D5/D6 红先证单测（通道 A）。

约束：**完全离网、无 spawn、无真实端口探测、不触碰生产栈**——一切外部动作经
monkeypatch / 注入 fake（health_fn / listening_fn / owner_fn / cmdline_fn / _listen_owner_pid）。

运行：
    python -m pytest tests/test_start_dev_startup_defects.py -q -p no:cacheprovider
"""
import os
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULES_DIR = os.path.join(ROOT, "modules")
ADAPTER_DIR = os.path.join(MODULES_DIR, "模块0_核适配层")
for _p in (ROOT, MODULES_DIR, ADAPTER_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402


SRC_PATH = os.path.join(ROOT, "start_dev.py")


def _read_src():
    with open(SRC_PATH, "r", encoding="utf-8") as f:
        return f.read()


class _RunRecorder(object):
    """subprocess.run 记录器（不执行任何真实命令）。"""

    def __init__(self):
        self.calls = []

    def __call__(self, argv, **kwargs):
        self.calls.append([str(x) for x in argv])
        return types.SimpleNamespace(stdout="", returncode=0)

    def joined(self):
        return [" ".join(c) for c in self.calls]


class _LogRecorder(object):
    def __init__(self):
        self.lines = []

    def __call__(self, msg, level="INFO"):
        self.lines.append((msg, level))

    def text(self):
        return "\n".join(m for m, _ in self.lines)


# ---------------------------------------------------------------------------
# D1：--scope=all 不得按名全局杀（/IM）
# ---------------------------------------------------------------------------
def test_d1_cleanup_scope_all_never_kills_by_image(monkeypatch):
    run = _RunRecorder()
    log = _LogRecorder()
    monkeypatch.setattr(start_dev.subprocess, "run", run)
    monkeypatch.setattr(start_dev, "port_owner", lambda port: None)
    monkeypatch.setattr(start_dev.time, "sleep", lambda s: None)

    start_dev.cleanup([], scope="all", log_fn=log)

    joined = run.joined()
    assert not any("/IM" in c for c in joined), f"仍有按名杀调用：{joined}"
    assert "已废弃" in log.text(), f"缺少迁移提示：{log.lines}"


def test_d1_cleanup_instance_scope_still_kills_exact_port_owner(monkeypatch):
    run = _RunRecorder()
    monkeypatch.setattr(start_dev.subprocess, "run", run)
    monkeypatch.setattr(start_dev, "port_owner", lambda port: 4321)
    monkeypatch.setattr(start_dev.time, "sleep", lambda s: None)

    start_dev.cleanup([5199], scope="instance")

    joined = run.joined()
    assert any("/PID" in c and "4321" in c for c in joined), joined
    assert not any("/IM" in c for c in joined), joined


def test_d1_emit_scope_all_deprecation_returns_migration_text():
    msg = start_dev.emit_scope_all_deprecation()
    assert "已废弃" in msg
    assert "instance" in msg


def test_d1_source_has_no_image_kill_literal():
    assert "/IM" not in _read_src()


# ---------------------------------------------------------------------------
# D2：--no-kill 语义退化 → 已废弃别名（默认即不清场）
# ---------------------------------------------------------------------------
def test_d2_help_marks_no_kill_deprecated_and_default_no_cleanup():
    text = "".join(start_dev.build_arg_parser().format_help().split())
    assert "--no-kill" in text
    assert "已废弃" in text
    assert "默认即不清场" in text


def test_d2_help_marks_scope_all_deprecated_alias():
    text = "".join(start_dev.build_arg_parser().format_help().split())
    assert "已废弃别名" in text
    assert "不按进程名全局清场" in text


def test_d2_emit_no_kill_deprecation_only_when_flag():
    log = _LogRecorder()
    msg = start_dev.emit_no_kill_deprecation(
        types.SimpleNamespace(no_kill=True), log)
    assert msg is not None
    assert "已废弃" in msg and "默认即不清场" in msg
    assert log.lines, "启用 --no-kill 时必须打印弃用提示"

    assert start_dev.emit_no_kill_deprecation(
        types.SimpleNamespace(no_kill=False), log) is None


def test_d2_no_kill_has_no_behavior_special_branch():
    # 旧实现：`if args.no_kill and not (args.force or args.replace): ... return 1`
    assert "args.no_kill and not" not in _read_src()


# ---------------------------------------------------------------------------
# D3：核复用身份校验（server.py + --port + --db）
# ---------------------------------------------------------------------------
def test_d3_kernel_identity_rejects_foreign_cmdline():
    with pytest.raises(start_dev.ProkaryonStartError) as ei:
        start_dev.ensure_prokaryon_kernel(
            {}, 23336, r"C:\eureka\truth_eureka.db", "k.log", "side.json",
            health_fn=lambda p: True,
            listening_fn=lambda p: True,
            owner_fn=lambda p: 4242,
            cmdline_fn=lambda pid: ["other.exe", "--port", "9999"])
    assert "不盲目复用" in str(ei.value)


def test_d3_kernel_identity_rejects_port_mismatch(tmp_path):
    truth = str(tmp_path / "truth.db")
    server = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py"
    with pytest.raises(start_dev.ProkaryonStartError):
        start_dev.ensure_prokaryon_kernel(
            {}, 23336, truth, str(tmp_path / "k.log"), str(tmp_path / "s.json"),
            health_fn=lambda p: True,
            listening_fn=lambda p: True,
            owner_fn=lambda p: 4242,
            cmdline_fn=lambda pid: [server, "--port", "24000", "--db", truth])


def test_d3_kernel_identity_rejects_db_mismatch(tmp_path):
    truth = str(tmp_path / "truth.db")
    other_db = str(tmp_path / "other.db")
    server = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py"
    with pytest.raises(start_dev.ProkaryonStartError):
        start_dev.ensure_prokaryon_kernel(
            {}, 23336, truth, str(tmp_path / "k.log"), str(tmp_path / "s.json"),
            health_fn=lambda p: True,
            listening_fn=lambda p: True,
            owner_fn=lambda p: 4242,
            cmdline_fn=lambda pid: [server, "--port", "23336", "--db", other_db])


def test_d3_kernel_identity_unreadable_cmdline_fails_loud(tmp_path):
    with pytest.raises(start_dev.ProkaryonStartError):
        start_dev.ensure_prokaryon_kernel(
            {}, 23336, str(tmp_path / "truth.db"),
            str(tmp_path / "k.log"), str(tmp_path / "s.json"),
            health_fn=lambda p: True,
            listening_fn=lambda p: True,
            owner_fn=lambda p: 4242,
            cmdline_fn=lambda pid: None)


def test_d3_matching_cmdline_reuses_without_spawn(tmp_path):
    truth = str(tmp_path / "truth.db")
    server = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\session\server.py"

    def _boom():
        raise AssertionError("身份匹配时不得 spawn 新核")

    payload = start_dev.ensure_prokaryon_kernel(
        {}, 23336, truth, str(tmp_path / "k.log"), str(tmp_path / "s.json"),
        health_fn=lambda p: True,
        listening_fn=lambda p: True,
        owner_fn=lambda p: 5150,
        spawn_fn=_boom,
        cmdline_fn=lambda pid: [server, "--host", "127.0.0.1",
                                "--port", "23336", "--db", truth])
    assert payload["reused"] is True
    assert payload["pid"] == 5150
    assert payload["owned"] is False


def test_d3_kernel_identity_ok_helper_contract(tmp_path):
    truth = str(tmp_path / "truth.db")
    cmd = ["python.exe",
           "D:/eureka_agent/modules/模块i_EurekaProkaryon/session/server.py",
           "--port=23336", "--db=" + truth]
    assert start_dev._kernel_identity_ok(7, 23336, truth, cmdline_fn=lambda pid: cmd)
    assert not start_dev._kernel_identity_ok(None, 23336, truth, cmdline_fn=lambda pid: cmd)
    assert not start_dev._kernel_identity_ok(7, 23336, truth, cmdline_fn=lambda pid: [])


# ---------------------------------------------------------------------------
# D5：--status 使用实时端口 owner pid
# ---------------------------------------------------------------------------
def _status_args():
    return types.SimpleNamespace(json=True)


def _base_state():
    return {
        "schema": "start_dev_state/1", "tag": "dev-9", "offset": 9,
        "status": "ready", "pid": 100,
        "ports": {"vite": 5199, "api": 23400, "kernel": 23336, "bridge": 8770},
        "kernel": {"port": 23336, "pid": 100, "owned": False},
        "bridge": {"port": 8770, "pid": 101, "owned": False},
        "hsg": {"port": 8779, "status": "ready", "owned": False},
        "warnings": [], "error": None, "logs": {},
    }


def _stub_status_env(monkeypatch, state, owners):
    captured = {}

    monkeypatch.setattr(start_dev, "read_json_file", lambda p: state)
    monkeypatch.setattr(start_dev, "_listen_owner_pid",
                        lambda port: owners.get(int(port)))
    monkeypatch.setattr(start_dev, "evaluate_state_health", lambda s: {
        "pid_alive": True, "vite": True, "api": True, "bridge": True,
        "hsg": True, "hsg_disabled": False, "core_healthy": True, "healthy": True,
    })
    monkeypatch.setattr(start_dev, "_emit_result",
                        lambda payload, as_json, lines: captured.update(payload))
    return captured


def test_d5_status_pid_is_live_port_owner(monkeypatch):
    captured = _stub_status_env(monkeypatch, _base_state(),
                                {23336: 200, 8770: 201})
    rc = start_dev.cmd_status(_status_args())

    assert rc == 0
    assert captured["kernel"]["pid"] == 200
    assert captured["kernel"]["spawn_pid"] == 100
    assert captured["kernel"]["pid_source"] == "live_port_owner"
    assert captured["bridge"]["pid"] == 201
    assert captured["bridge"]["spawn_pid"] == 101
    assert captured["bridge"]["pid_source"] == "live_port_owner"


def test_d5_status_falls_back_to_spawn_snapshot_when_owner_absent(monkeypatch):
    captured = _stub_status_env(monkeypatch, _base_state(), {})
    start_dev.cmd_status(_status_args())

    assert captured["kernel"]["pid"] == 100
    assert captured["kernel"]["pid_source"] == "state_spawn_snapshot"
    assert captured["bridge"]["pid"] == 101
    assert captured["bridge"]["pid_source"] == "state_spawn_snapshot"


# ---------------------------------------------------------------------------
# D6：--stop 无 state 时的投影身份核对；旧 state 保护
# ---------------------------------------------------------------------------
def test_d6_stop_refuses_projection_owner_mismatch(monkeypatch):
    fallback = {
        "schema": "start_dev_state/1", "tag": "dev-9", "offset": 9,
        "status": "running", "pid": 999,
        "ports": {"vite": 5199, "api": 23400},
        "bridge": {}, "kernel": {}, "hsg": {}, "warnings": [], "error": None,
    }
    killed = []
    captured = {}
    monkeypatch.setattr(start_dev, "read_json_file", lambda p: None)
    monkeypatch.setattr(start_dev, "_state_from_runtime_ports",
                        lambda tag, off: dict(fallback))
    monkeypatch.setattr(start_dev, "_listen_owner_pid", lambda port: 888)
    monkeypatch.setattr(start_dev, "_terminate_pid_tree",
                        lambda pid, label: killed.append((pid, label)))
    monkeypatch.setattr(start_dev, "_emit_result",
                        lambda payload, as_json, lines: captured.update(payload))

    rc = start_dev.cmd_stop(types.SimpleNamespace(json=True))

    assert rc == 2
    assert captured["status"] == "stop_refused"
    assert captured["reason"] == "projection_owner_mismatch"
    assert killed == [], f"拒绝假停时不得终止任何进程：{killed}"


def test_d6_stop_fallback_none_is_not_running(monkeypatch):
    captured = {}
    monkeypatch.setattr(start_dev, "read_json_file", lambda p: None)
    monkeypatch.setattr(start_dev, "_state_from_runtime_ports",
                        lambda tag, off: None)
    monkeypatch.setattr(start_dev, "_emit_result",
                        lambda payload, as_json, lines: captured.update(payload))

    rc = start_dev.cmd_stop(types.SimpleNamespace(json=True))
    assert rc == 0
    assert captured["status"] == "not_running"


def test_d6_stop_verifies_then_stops_when_owner_matches(monkeypatch):
    fallback = {
        "schema": "start_dev_state/1", "tag": "dev-9", "offset": 9,
        "status": "running", "pid": 999,
        "ports": {"vite": 5199, "api": 23400},
        "bridge": {}, "kernel": {}, "hsg": {}, "warnings": [], "error": None,
    }
    called = []
    monkeypatch.setattr(start_dev, "read_json_file", lambda p: None)
    monkeypatch.setattr(start_dev, "_state_from_runtime_ports",
                        lambda tag, off: dict(fallback))
    monkeypatch.setattr(start_dev, "_listen_owner_pid", lambda port: 999)
    monkeypatch.setattr(start_dev, "evaluate_state_health",
                        lambda s: {"pid_alive": True, "core_healthy": True,
                                   "healthy": True, "vite": True, "api": True,
                                   "bridge": False, "hsg": False})
    monkeypatch.setattr(start_dev, "_stop_instance",
                        lambda tag, state: called.append((tag, state["pid"])) or {
                            "killed": [], "ports": [], "released": True})
    monkeypatch.setattr(start_dev, "_emit_result", lambda *a, **k: None)

    rc = start_dev.cmd_stop(types.SimpleNamespace(json=True))
    assert rc == 0
    assert len(called) == 1
    assert called[0][1] == 999
    assert called[0][0] == start_dev._rp.instance_tag()


def test_d6_should_clear_stale_state_guard():
    alive = lambda pid: True
    dead = lambda pid: False
    assert start_dev._should_clear_stale_state(
        {"pid": 5}, force=False, replace=False, pid_alive_fn=alive) is False
    assert start_dev._should_clear_stale_state(
        {"pid": 5}, force=True, replace=False, pid_alive_fn=alive) is True
    assert start_dev._should_clear_stale_state(
        {"pid": 5}, force=False, replace=True, pid_alive_fn=alive) is True
    assert start_dev._should_clear_stale_state(
        {"pid": 5}, force=False, replace=False, pid_alive_fn=dead) is True
    assert start_dev._should_clear_stale_state(
        None, force=False, replace=False, pid_alive_fn=alive) is True
