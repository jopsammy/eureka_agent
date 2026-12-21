# -*- coding: utf-8 -*-
"""chatbox/lazy 形态桥独立守护归属：A′ 契约扩展（红先证 + GREEN 通道 A 套件）。

隔离声明：不拉起真实 standalone/electron、不占真实端口；ensure 全部注入 fake。
覆盖：
- `_ensure_chatbox_bridge_standalone`：成功 → `EUREKA_BRIDGE_EXTERNAL=1` 注入；
- ensure 失败 → WARN 降级、不设 external、`state.warnings` 登记 `bridge_standalone_unavailable`、不阻断；
- kernelBaseUrl 不匹配 → fail-loud（降级）不劫持、不注入 external；
- 空 env 夹具（既有单测）→ 不触发真实拉起（行为零变化）；
- `_startup_chatbox` 接线：桥 ensure 在 dispatch（spawn electron）之前；env 注入传入渲染层；
  失败仍 dispatch（降级不阻断 chatbox）。
"""
from __future__ import annotations

import os
import sys
import types

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES = os.path.join(_ROOT, "modules")
_ADAPTER = os.path.join(_MODULES, "模块0_核适配层")
for _p in (_ROOT, _MODULES, _ADAPTER):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import start_dev  # noqa: E402

EXPECTED_BASE = "http://127.0.0.1:23336"


class _FakeState:
    def __init__(self):
        self.data = {}
        self.warnings = []

    def update(self, **fields):
        self.data.update(fields)

    def warn(self, message):
        self.warnings.append(message)


class _FakeRuntime:
    def __init__(self):
        self.runs = 0

    def start_run(self, *args, **kwargs):
        self.runs += 1


def _get_helper():
    fn = getattr(start_dev, "_ensure_chatbox_bridge_standalone", None)
    assert callable(fn), "RED: start_dev._ensure_chatbox_bridge_standalone 尚未实现/未导出"
    return fn


def _env(tmp_path):
    return {
        "EUREKA_BRIDGE_SIDECAR_PATH": str(tmp_path / "bridge_instance.json"),
        "EUREKA_BRIDGE_PORT": "8770",
        "EUREKA_KERNEL_BASE_URL": EXPECTED_BASE,
    }


def test_helper_success_injects_external_flag(tmp_path):
    helper = _get_helper()
    env = _env(tmp_path)
    calls = []
    state = _FakeState()

    def fake_ensure(env_arg, port, sidecar, log_fn=None, **kw):
        calls.append((env_arg, port, sidecar, kw))
        return {"ok": True, "guardPid": 888, "reason": "healthy",
                "health": {"pid": 4242, "kernelBaseUrl": EXPECTED_BASE}}

    res = helper(state, env, {"bridge": 8770, "kernel": 23336}, ensure_fn=fake_ensure)

    assert res["ok"] is True
    assert calls and calls[0][1] == 8770
    assert calls[0][2] == env["EUREKA_BRIDGE_SIDECAR_PATH"]
    assert calls[0][3].get("wait_health_s") is not None, "ensure 必须带显式超时"
    assert env.get("EUREKA_BRIDGE_EXTERNAL") == "1", "成功后必须注入 external 标记"
    assert state.warnings == []


def test_helper_failure_degrades_without_external_and_registers_warning(tmp_path):
    helper = _get_helper()
    env = _env(tmp_path)
    state = _FakeState()

    def fake_ensure(*a, **k):
        return {"ok": False, "guardPid": None, "reason": "bridge_healthz_timeout"}

    res = helper(state, env, {"bridge": 8770, "kernel": 23336}, ensure_fn=fake_ensure)

    assert res["ok"] is False
    assert "EUREKA_BRIDGE_EXTERNAL" not in env, "失败降级不得设 external（保持旧行为）"
    assert any("bridge_standalone_unavailable" in w for w in state.warnings), \
        "失败必须在 state/warnings 显式登记 bridge_standalone_unavailable"


def test_helper_kernel_mismatch_fails_loud_no_external(tmp_path):
    helper = _get_helper()
    env = _env(tmp_path)
    state = _FakeState()

    def fake_ensure(*a, **k):
        return {"ok": True, "guardPid": 888, "reason": "healthy",
                "health": {"pid": 4242, "kernelBaseUrl": "http://127.0.0.1:4096"}}

    res = helper(state, env, {"bridge": 8770, "kernel": 23336}, ensure_fn=fake_ensure)

    assert res["ok"] is False and res.get("reason") == "bridge_kernel_mismatch"
    assert "EUREKA_BRIDGE_EXTERNAL" not in env
    assert any("bridge_standalone_unavailable" in w for w in state.warnings)


def test_helper_empty_env_fixture_does_not_launch(monkeypatch, tmp_path):
    helper = _get_helper()
    env = {}
    state = _FakeState()
    called = []
    monkeypatch.setattr(start_dev, "ensure_bridge_standalone",
                        lambda *a, **k: called.append(1) or {"ok": True})

    res = helper(state, env, {"bridge": 8770, "kernel": 23336},
                 ensure_fn=lambda *a, **k: called.append(2) or {"ok": True})

    assert not called, "空 env 夹具（既有单测）不得触发真实/注入 ensure"
    assert "EUREKA_BRIDGE_EXTERNAL" not in env
    assert res["ok"] is False


def test_startup_chatbox_bridge_ensure_before_dispatch_and_injects_env(monkeypatch, tmp_path):
    order = []
    captured = {}

    def fake_ensure(env_arg, port, sidecar, log_fn=None, **kw):
        order.append("bridge_ensure")
        return {"ok": True, "health": {"pid": 4242, "kernelBaseUrl": EXPECTED_BASE}}

    def fake_run_prebuilt(*args, **kwargs):
        order.append("dispatch_prebuilt")
        captured["env"] = args[3]
        return 0

    monkeypatch.setattr(start_dev, "ensure_bridge_standalone", fake_ensure)
    monkeypatch.setattr(
        start_dev, "_ensure_chatbox_guardian_coverage",
        lambda *a, **k: {"kernel": {"status": "managed"}, "f34": {"status": "managed"}},
        raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt", fake_run_prebuilt)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev",
                        lambda *a, **k: order.append("dispatch_dev") or 0)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())

    env = _env(tmp_path)
    ports = {"bridge": 8770, "kernel": 23336, "vite": 5173, "cdp": 9333}
    start_dev._startup_chatbox(
        types.SimpleNamespace(target="chatbox", renderer="prebuilt"),
        _FakeState(), None, env, ports, "dev-test", "rp.json", "present",
        renderer="prebuilt")

    assert order == ["bridge_ensure", "dispatch_prebuilt"], \
        "桥 ensure 必须在 electron spawn（dispatch）之前"
    assert captured["env"].get("EUREKA_BRIDGE_EXTERNAL") == "1", \
        "注入的 env 必须传给渲染层子进程（Cherry provider 只 attach）"


def test_startup_chatbox_bridge_ensure_failure_still_dispatches_degraded(monkeypatch, tmp_path):
    order = []
    state = _FakeState()

    def fake_ensure(*a, **k):
        order.append("bridge_ensure")
        return {"ok": False, "reason": "spawn_error"}

    def fake_run_prebuilt(*args, **kwargs):
        order.append("dispatch_prebuilt")
        assert "EUREKA_BRIDGE_EXTERNAL" not in args[3]
        return 0

    monkeypatch.setattr(start_dev, "ensure_bridge_standalone", fake_ensure)
    monkeypatch.setattr(
        start_dev, "_ensure_chatbox_guardian_coverage",
        lambda *a, **k: {"kernel": {"status": "managed"}, "f34": {"status": "managed"}},
        raising=False)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt", fake_run_prebuilt)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev", lambda *a, **k: 0)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())

    start_dev._startup_chatbox(
        types.SimpleNamespace(target="chatbox", renderer="prebuilt"),
        state, None, _env(tmp_path),
        {"bridge": 8770, "kernel": 23336, "vite": 5173, "cdp": 9333},
        "dev-test", "rp.json", "present", renderer="prebuilt")

    assert order == ["bridge_ensure", "dispatch_prebuilt"], "ensure 失败必须降级继续而非阻断"
    assert any("bridge_standalone_unavailable" in w for w in state.warnings)
