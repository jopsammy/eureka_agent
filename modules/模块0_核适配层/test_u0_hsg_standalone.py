# -*- coding: utf-8 -*-
"""u0_hsg_standalone 纯函数 / 拉起 / 守护构造单测（fake，不连真实端口）。

覆盖：build_ward_argv / classify_hsg_port 四分支 / hsg_health_ok 注入 opener /
launch_guardian 命令构造 / build_guardian spawn argv；附红先证反事实。
"""
from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_ROOT = os.path.dirname(_PACKAGE_ROOT)
for _p in (_ROOT, _PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pytest  # noqa: E402

import 模块0_核适配层.u0_hsg_standalone as hsg  # noqa: E402
import 模块0_核适配层.u0_aux_guardian as aux  # noqa: E402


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


class FakeResp:
    def __init__(self, status: int) -> None:
        self.status = status

    def read(self) -> bytes:
        return b"{}"

    def close(self) -> None:
        pass


class FakeProc:
    def __init__(self, pid: int = 4242) -> None:
        self.pid = pid

    def poll(self):
        return None


# ---------------------------------------------------------------------------
# T1 build_ward_argv
# ---------------------------------------------------------------------------


def test_t1_build_ward_argv_has_port_and_bridge():
    argv = hsg.build_ward_argv(
        8779, "http://127.0.0.1:8770", None, python="py-test")
    assert argv == ["py-test", hsg.SERVE_PY,
                    "--port", "8779", "--bridge-url", "http://127.0.0.1:8770"]
    assert "--parent-pid" not in argv


def test_t1_build_ward_argv_includes_parent_pid():
    argv = hsg.build_ward_argv(
        8779, "http://127.0.0.1:8770", 4321, python="py-test")
    idx = argv.index("--parent-pid")
    assert argv[idx + 1] == "4321"


# ---------------------------------------------------------------------------
# T2 classify_hsg_port 四分支（+ spawn）
# ---------------------------------------------------------------------------


def test_t2_adopt_when_healthy_and_upstream_consistent():
    assert hsg.classify_hsg_port(
        health_ok=True, port_listening=False,
        upstream_port=8770, expected_bridge_port=8770) == "adopt"


def test_t2_adopt_when_upstream_undecidable():
    assert hsg.classify_hsg_port(
        health_ok=True, port_listening=False,
        upstream_port=None, expected_bridge_port=8770) == "adopt"


def test_t2_unavailable_when_upstream_mismatch():
    assert hsg.classify_hsg_port(
        health_ok=True, port_listening=False,
        upstream_port=8781, expected_bridge_port=8770) == "unavailable"


def test_t2_unavailable_when_unhealthy_but_listening():
    assert hsg.classify_hsg_port(
        health_ok=False, port_listening=True,
        upstream_port=None, expected_bridge_port=8770) == "unavailable"


def test_t2_spawn_when_healthy_false_and_free():
    assert hsg.classify_hsg_port(
        health_ok=False, port_listening=False,
        upstream_port=None, expected_bridge_port=8770) == "spawn"


# ---------------------------------------------------------------------------
# T3 hsg_health_ok 注入 opener
# ---------------------------------------------------------------------------


def test_t3_health_ok_true_on_2xx(monkeypatch):
    monkeypatch.setattr(hsg, "_open_url", lambda url, timeout: FakeResp(200))
    assert hsg.hsg_health_ok(8779) is True


def test_t3_health_ok_false_on_5xx(monkeypatch):
    monkeypatch.setattr(hsg, "_open_url", lambda url, timeout: FakeResp(500))
    assert hsg.hsg_health_ok(8779) is False


def test_t3_health_ok_false_on_exception(monkeypatch):
    def _boom(url, timeout):
        raise OSError("unreachable")

    monkeypatch.setattr(hsg, "_open_url", _boom)
    assert hsg.hsg_health_ok(8779) is False


# ---------------------------------------------------------------------------
# T4 launch_guardian 命令构造
# ---------------------------------------------------------------------------


def test_t4_launch_guardian_builds_detached_command(tmp_path):
    captured = {}

    def _popen(command, **kwargs):
        captured["command"] = command
        captured["kwargs"] = kwargs
        return FakeProc(4242)

    result = hsg.launch_guardian(
        port=8779,
        bridge_url="http://127.0.0.1:8770",
        kernel_url=None,
        paths=make_paths(tmp_path),
        popen_factory=_popen,
    )
    assert result["launched"] is True
    command = captured["command"]
    assert "-m" in command
    assert "模块0_核适配层.u0_hsg_standalone" in command
    assert "--foreground" in command
    port_idx = command.index("--port")
    assert command[port_idx + 1] == "8779"
    bridge_idx = command.index("--bridge-url")
    assert command[bridge_idx + 1] == "http://127.0.0.1:8770"
    assert "stdin" in captured["kwargs"]


# ---------------------------------------------------------------------------
# T5 build_guardian 构造 + spawn argv 含 --parent-pid
# ---------------------------------------------------------------------------


def test_t5_build_guardian_metadata(tmp_path):
    guardian = hsg.build_guardian(
        port=8779,
        bridge_url="http://127.0.0.1:8770",
        kernel_url="http://127.0.0.1:23336",
        paths=make_paths(tmp_path),
    )
    assert guardian.name == "hsg"
    assert guardian.ward_port == 8779
    assert guardian.backend == "hsg"


def test_t5_spawn_ward_argv_has_parent_pid(tmp_path, monkeypatch):
    captured = {}

    def _popen(argv, **kwargs):
        captured["argv"] = argv
        return FakeProc(5150)

    monkeypatch.setattr(hsg.subprocess, "Popen", _popen)
    guardian = hsg.build_guardian(
        port=8779,
        bridge_url="http://127.0.0.1:8770",
        kernel_url="http://127.0.0.1:23336",
        paths=make_paths(tmp_path),
    )
    proc = guardian.spawn_ward_fn(12345)
    assert proc.pid == 5150
    argv = captured["argv"]
    idx = argv.index("--parent-pid")
    assert argv[idx + 1] == "12345"
    assert "--port" in argv and argv[argv.index("--port") + 1] == "8779"


# ---------------------------------------------------------------------------
# T6 红先证（反事实）：MISMATCH 不是 adopt
# ---------------------------------------------------------------------------


def test_t6_mismatch_counterfactual_is_not_adopt():
    result = hsg.classify_hsg_port(
        health_ok=True, port_listening=False,
        upstream_port=8781, expected_bridge_port=8770)
    with pytest.raises(AssertionError):
        assert result == "adopt"
    assert result == "unavailable"


def test_h1_hsg_build_guardian_wires_tree_terminate(tmp_path, monkeypatch):
    captured = []
    monkeypatch.setattr(
        hsg._aux, "stop_pid",
        lambda pid, tree=False: captured.append((pid, tree)) or True)
    g = hsg.build_guardian(
        port=18001, bridge_url="http://127.0.0.1:1",
        kernel_url="http://127.0.0.1:1", paths=make_paths(tmp_path))
    assert g.ward_marker == "serve.py"
    g.terminate_ward_fn(321)
    assert captured == [(321, True)]
