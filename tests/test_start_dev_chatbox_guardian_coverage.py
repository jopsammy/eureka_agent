# -*- coding: utf-8 -*-
"""chatbox 形态守护覆盖（红先证）：不产生看护空窗 / 降级静默。

覆盖 `start_dev._ensure_chatbox_guardian_coverage`：
- 外部托管核在线：ensure kernel guardian + f34 ensure-only 各调用一次，覆盖块显式记录 managed；
- 核未在线（lazy chatbox）：不占资源不拉起；覆盖块显式记录 lazy_deferred + state.warn（不静默）；
- 既有外部 f34 守卫 pidfile/心跳可检测为 external_managed（不重复 ensure）；
- `_startup_chatbox` 接线：覆盖 helper 在 dispatch 前调用，state 暴露 guardian_coverage。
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


class _FakeState:
    def __init__(self):
        self.data = {}
        self.warnings = []

    def update(self, **fields):
        self.data.update(fields)

    def warn(self, message):
        self.warnings.append(message)


class _FakeRuntime:
    def run(self):
        pass

    def start_run(self, *a, **k):
        return None


def _helper():
    fn = getattr(start_dev, "_ensure_chatbox_guardian_coverage", None)
    assert callable(fn), "RED: _ensure_chatbox_guardian_coverage 尚未实现/未导出"
    return fn


def _env(tmp_path):
    return {
        "EUREKA_BRIDGE_SIDECAR_PATH": str(tmp_path / "bridge_instance.json"),
        "EUREKA_BRIDGE_PORT": "8770",
        "EUREKA_KERNEL_BASE_URL": "http://127.0.0.1:23336",
        "EUREKA_KERNEL_BACKEND": "prokaryon",
    }


def test_coverage_ensures_guardians_when_kernel_externally_present(tmp_path):
    helper = _helper()
    state = _FakeState()
    calls = []

    def fake_kernel(env, backend, port, **kw):
        calls.append(("kernel_ensure", backend, int(port)))
        return {"ok": True, "guardPid": 111, "reason": "already_running"}

    def fake_f34(env_arg, **kw):
        calls.append(("f34_ensure", kw.get("kernel_port"), kw.get("kernel_backend")))
        return {"ok": True, "skipped": False, "fatal": False, "guardPid": 222,
                "reason": "already_running"}

    res = helper(
        state, _env(tmp_path), {"bridge": 8770, "kernel": 23336},
        probe_kernel_present_fn=lambda env, ports: True,
        probe_f34_external_fn=lambda env: {"present": False, "alive": False},
        ensure_kernel_fn=fake_kernel,
        ensure_f34_fn=fake_f34,
    )
    assert calls == [
        ("kernel_ensure", "prokaryon", 23336),
        ("f34_ensure", 23336, "prokaryon"),
    ], calls
    cov = state.data.get("guardian_coverage") or {}
    assert res["kernel"]["managed"] is True
    assert res["f34"]["managed"] is True
    assert cov.get("kernel", {}).get("status") == "managed"
    assert cov.get("f34", {}).get("status") == "managed"
    assert not any("guardian_coverage_unmanaged" in w for w in state.warnings)


def test_coverage_lazy_deferred_when_kernel_absent_not_silent(tmp_path):
    helper = _helper()
    state = _FakeState()
    called = []

    res = helper(
        state, _env(tmp_path), {"bridge": 8770, "kernel": 23336},
        probe_kernel_present_fn=lambda env, ports: False,
        ensure_kernel_fn=lambda *a, **k: called.append("kernel"),
        ensure_f34_fn=lambda *a, **k: called.append("f34"),
    )
    assert called == [], "lazy chatbox 不得 eager 起核/守护"
    assert res["kernel"]["status"] == "lazy_deferred"
    assert res["f34"]["status"] in ("lazy_deferred", "external_managed")
    cov = state.data.get("guardian_coverage") or {}
    assert cov.get("kernel", {}).get("status") == "lazy_deferred"
    assert any("guardian_coverage" in w for w in state.warnings), \
        "外部未托管时必须显式告警，不得降级静默"


def test_coverage_detects_external_f34_managed(tmp_path):
    helper = _helper()
    state = _FakeState()
    f34_calls = []
    res = helper(
        state, _env(tmp_path), {"bridge": 8770, "kernel": 23336},
        probe_kernel_present_fn=lambda env, ports: True,
        probe_f34_external_fn=lambda env: {"present": True, "alive": True, "pid": 333},
        ensure_kernel_fn=lambda *a, **k: {"ok": True, "guardPid": 111},
        ensure_f34_fn=lambda *a, **k: f34_calls.append(1) or {"ok": True},
    )
    assert f34_calls == [], "既有外部 f34 守卫应识别为托管，不重复 ensure"
    assert res["f34"]["status"] == "external_managed"
    assert res["f34"]["pid"] == 333


def test_startup_chatbox_calls_coverage_before_dispatch(monkeypatch, tmp_path):
    order = []
    seen = {}

    def fake_cov(state, env, ports, log_fn=None, **kw):
        order.append("coverage")
        seen["ports"] = dict(ports)
        state.update(guardian_coverage={"kernel": {"status": "managed"}})
        return {"kernel": {"status": "managed"}, "f34": {"status": "managed"}}

    def fake_bridge(state, env, ports, log_fn=None, **kw):
        order.append("bridge_ensure")
        return {"ok": True, "external": True, "reason": "healthy"}

    def fake_prebuilt(*args, **kwargs):
        order.append("dispatch")
        return 0

    monkeypatch.setattr(start_dev, "_ensure_chatbox_guardian_coverage", fake_cov, raising=False)
    monkeypatch.setattr(start_dev, "_ensure_chatbox_bridge_standalone", fake_bridge)
    monkeypatch.setattr(start_dev, "_run_chatbox_prebuilt", fake_prebuilt)
    monkeypatch.setattr(start_dev, "_run_chatbox_dev", lambda *a, **k: 0)
    monkeypatch.setattr(start_dev, "_make_runtime_writer", lambda tag: _FakeRuntime())

    env = _env(tmp_path)
    ports = {"bridge": 8770, "kernel": 23336, "vite": 5173, "cdp": 9333}
    start_dev._startup_chatbox(
        types.SimpleNamespace(target="chatbox", renderer="prebuilt"),
        _FakeState(), None, env, ports, "dev-test", "rp.json", "present",
        renderer="prebuilt",
    )
    assert order.index("coverage") < order.index("dispatch")
    assert order.index("bridge_ensure") < order.index("dispatch")
