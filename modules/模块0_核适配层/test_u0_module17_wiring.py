# -*- coding: utf-8 -*-
"""模块0 G1：模块17 公开契约生产消费 + 桥列表/状态 axes add-only 红先证测试。

覆盖：
- 三个生产文件真实消费 `anyaforger_public`（create_provider / AnyAForgerProvider /
  build_envelope / axes_payload / map_transport_health），不 import 私有实现；
- adapter / bridge / comm_health 入口 provider 构造与可注入；
- bridge `/api/session` 列表行与 `/api/session/status?with_axes=1` 的 canonical axes
  add-only；缺 canonical 数据不伪造。
"""
from __future__ import annotations

import asyncio
import importlib
import inspect
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

_MODULE_ROOT = Path(__file__).resolve().parent
_REPO_ROOT = _MODULE_ROOT.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

import 模块0_核适配层.comm_health as comm_health  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _source(name: str) -> str:
    return (_MODULE_ROOT / name).read_text(encoding="utf-8")


def _valid_axes(**over) -> dict:
    axes = {
        "lifecycle": "running",
        "liveness": "active",
        "suspend_kind": None,
        "transport": "normal",
        "terminal_resumable": None,
        "transport_health": {
            "channel_id": "bridge_to_kernel",
            "state": "normal",
            "reason": None,
            "channels": {"bridge_to_kernel": "normal"},
        },
        "observer": {"health": "healthy", "fault_domain": "session", "source": "test"},
        "coverage": {"status": "complete", "observed": ["turn"], "expected": None, "reason": None},
        "progress": {"epoch": 1, "age_ms": 10, "observed_at_ms": 100},
        "isolation": "attached",
        "generation": 3,
        "last_action": {"action": "run", "actor": "test", "reason": None, "generation": 3},
        "reason_code": None,
        "terminal": None,
    }
    axes.update(over)
    return axes


def test_production_files_consume_module17_public_contract() -> None:
    kernel_src = _source("u0_kernel_adapter.py")
    bridge_src = _source("u0_http_bridge.py")
    comm_src = _source("comm_health.py")

    for src, label in (
        (kernel_src, "u0_kernel_adapter.py"),
        (bridge_src, "u0_http_bridge.py"),
        (comm_src, "comm_health.py"),
    ):
        assert "from anyaforger_public import" in src, f"{label} 未消费模块17公开入口"
        assert "create_provider" in src, f"{label} 缺公开工厂 create_provider"
        assert "AnyAForgerProvider" in src, f"{label} 缺公开协议 AnyAForgerProvider"
        assert "from state_envelope" not in src, f"{label} 不得 import 模块17私有实现"

    assert "provider.build_envelope(" in kernel_src
    assert "provider.axes_payload(" in kernel_src
    assert "provider.build_envelope(" in bridge_src
    assert "provider.axes_payload(" in bridge_src
    assert "provider.map_transport_health(" in comm_src
    assert "map_transport_health" in comm_src

    assert "init_anyforger_provider()" in inspect.getsource(bridge.create_bridge_server)
    assert "init_anyforger_provider()" in inspect.getsource(bridge.run_bridge)


def test_kernel_provider_injection_is_hit_by_axes_validation() -> None:
    calls = {"build": 0, "axes": 0}

    class DummyProvider:
        def build_envelope(self, frame):
            calls["build"] += 1
            return {"frame": frame}

        def axes_payload(self, envelope):
            calls["axes"] += 1
            return _valid_axes()

    old_provider = kernel._ANYA_PROVIDER
    old_source = kernel._ANYA_PROVIDER_SOURCE
    try:
        injected = DummyProvider()
        assert kernel.init_anyforger_provider(injected) is injected
        assert kernel.get_anyforger_provider() is injected
        errors = kernel._tx_validate_state_view({
            "schema_version": "1.0.0",
            "session_id": "ses_wiring_0001",
            "state_seq": 1,
            "state": "running",
            "active": True,
            "active_executor": None,
            "last_event_seq": 1,
            "last_event_id": None,
            "terminal": kernel._tx_empty_terminal_view("ses_wiring_0001"),
            "terminal_confirmed": False,
            "accepted_at": None,
            "confirmed_at": None,
            "fencing_token": 1,
            "lease_valid": True,
            "unavailable_reason": None,
            "source": "kernel",
            "stale": False,
            "observed_at": "2026-12-15T10:00:00.000Z",
            "axes": _valid_axes(),
        })
        assert errors == [], errors
        assert calls["build"] == 1 and calls["axes"] == 1
    finally:
        kernel._ANYA_PROVIDER = old_provider
        kernel._ANYA_PROVIDER_SOURCE = old_source


def test_bridge_provider_construction_and_injection() -> None:
    sentinel = object()
    old_provider = bridge._ANYA_PROVIDER
    old_source = bridge._ANYA_PROVIDER_SOURCE
    try:
        with mock.patch.object(bridge, "create_provider", return_value=sentinel) as factory:
            got = bridge.init_anyforger_provider()
            assert got is sentinel
            factory.assert_called_once()
            assert factory.call_args.args[0]["transport_channel"] == "bridge_to_kernel"
        assert bridge.get_anyforger_provider() is sentinel
        injected = object()
        assert bridge.init_anyforger_provider(injected) is injected
        assert bridge.get_anyforger_provider() is injected
    finally:
        bridge._ANYA_PROVIDER = old_provider
        bridge._ANYA_PROVIDER_SOURCE = old_source


def test_comm_health_provider_constructed() -> None:
    provider = comm_health.get_transport_provider()
    assert provider is not None
    assert callable(getattr(provider, "map_transport_health", None))
    assert callable(comm_health.map_transport_health)


def test_session_list_row_exposes_axes_add_only() -> None:
    legacy_row = {
        "session_id": "ses_legacy",
        "state": "idle",
        "agent": "eureka",
        "created_at_ms": 100,
        "updated_at_ms": 200,
        "title": "Legacy",
        "parentID": None,
    }
    legacy = bridge._session_list_row(legacy_row)
    assert "axes" not in legacy
    assert "lifecycle" not in legacy

    row = {
        **legacy_row,
        "session_id": "ses_axes",
        "state": "busy",
        "lifecycle": "running",
        "liveness": "suspended",
        "suspend_kind": "question",
        "terminal_resumable": None,
        "run_id": "rs3",
        "resumable": False,
    }
    out = bridge._session_list_row(row)
    assert out["axes"]["lifecycle"] == "running"
    assert out["axes"]["liveness"] == "suspended"
    assert out["axes"]["suspend_kind"] == "question"
    assert out["lifecycle"] == "running"
    assert out["run_id"] == "rs3"


class _FakeStatusHandler:
    def __init__(self, query: dict) -> None:
        self.query = query
        self.sent: list[object] = []

    def _status_read_acquire(self) -> bool:
        return True

    def _status_read_release(self) -> None:
        pass

    def _coalesced_read(self, key, fn, cacheable=None, fresh=False, wait_timeout_s=None):
        return fn()

    def _send_success(self, result) -> None:
        self.sent.append(result)


def test_session_status_with_axes_add_only_and_default_unchanged() -> None:
    async def _busy_ids():
        return ["ses_status_axes"]

    async def _state(session_id):
        assert session_id == "ses_status_axes"
        return {
            "session_id": session_id,
            "lifecycle": "running",
            "liveness": "active",
            "suspend_kind": None,
            "terminal_resumable": None,
        }

    with mock.patch.object(bridge, "fetch_busy_session_ids", _busy_ids), \
            mock.patch.object(bridge._kernel_cfg, "fetch_session_state", _state):
        default_handler = _FakeStatusHandler({})
        bridge._BridgeHandler._handle_session_status(default_handler, {"_query": {}})
        assert default_handler.sent == [["ses_status_axes"]]

        axes_handler = _FakeStatusHandler({"with_axes": "1"})
        bridge._BridgeHandler._handle_session_status(
            axes_handler, {"_query": {"with_axes": "1"}}
        )
        assert axes_handler.sent[0]["session_ids"] == ["ses_status_axes"]
        axes = axes_handler.sent[0]["axes"]["ses_status_axes"]
        assert axes["lifecycle"] == "running"
        assert axes["liveness"] == "active"


class _FakeHealthzHandler:
    def __init__(self) -> None:
        self.sent: list[dict] = []
        self.server = SimpleNamespace(_metrics=None)

    def _send_json(self, status: int, payload, extra_headers=None) -> None:
        self.sent.append({"status": status, "payload": payload, "headers": extra_headers})

    def _send_success(self, result) -> None:
        self._send_json(200, None if result is None else {"data": result})


def _call_healthz() -> dict:
    h = _FakeHealthzHandler()
    patches = [
        mock.patch.object(bridge, "b7_healthz_block", lambda: None),
        mock.patch.object(bridge, "kernel_backend_healthz_block", lambda: {}),
        mock.patch.object(bridge, "kernel_timing_healthz_block", lambda: {}),
        mock.patch.object(bridge, "comm_healthz_block", lambda *a, **k: {
            "threshold_version": "test",
            "asOfMs": 0,
            "channels": {},
        }),
        mock.patch.object(bridge, "_get_anchor_d2", lambda: None),
        mock.patch.object(bridge, "anchor_index_status",
                          lambda: {"enabled": False, "degraded": False}),
        mock.patch.object(bridge, "governance_ledger_health",
                          lambda: {"status": "uninitialized"}),
        mock.patch.object(bridge._kernel_cfg, "prewarm_state", lambda: {"status": "ready"}),
        mock.patch.object(bridge._kernel_cfg, "prewarm_healthz_block",
                          lambda: {"status": "ready", "complete": True}),
        mock.patch.object(bridge._kernel_cfg, "kernel_handshake_cached", lambda: {}),
    ]
    for p in patches:
        p.start()
    try:
        bridge._BridgeHandler._handle_healthz(h, {})
    finally:
        for p in reversed(patches):
            p.stop()
    assert h.sent, "healthz 未产生响应"
    return h.sent[-1]


def test_healthz_anyforger_block_exposes_provider_and_public_metadata() -> None:
    mod = importlib.import_module("anyaforger_public")
    expected_version = mod.__version__
    expected_threshold = mod.DEFAULT_THRESHOLD_VERSION

    resp = _call_healthz()
    assert resp["status"] == 200
    data = resp["payload"]["data"]
    # add-only 不覆盖既有 healthz 顶层字段。
    assert "kernelChannel" in data
    assert "anyforger" in data
    block = data["anyforger"]
    assert set(block) >= {
        "provider_ready", "source", "import_error",
        "version", "threshold_version", "available",
    }
    assert block["provider_ready"] is True
    assert block["source"] == "create_provider"
    assert block["import_error"] is None
    assert block["version"] == expected_version
    assert block["threshold_version"] == expected_threshold
    assert block["available"] is True


def test_anyforger_status_counterfactual_provider_none_and_import_unavailable() -> None:
    # 反事实 1：provider=None（构造失败/未就绪）→ provider_ready=False。
    old_provider = bridge._ANYA_PROVIDER
    old_source = bridge._ANYA_PROVIDER_SOURCE
    try:
        bridge._ANYA_PROVIDER = None
        bridge._ANYA_PROVIDER_SOURCE = "create_provider_failed:RuntimeError"
        st = bridge.anyforger_provider_status()
        assert st["provider_ready"] is False
        assert st["source"] == "create_provider_failed:RuntimeError"
    finally:
        bridge._ANYA_PROVIDER = old_provider
        bridge._ANYA_PROVIDER_SOURCE = old_source

    # 反事实 2：导入不可用 → provider_ready=False、source/import_error 反映，元信息为 null。
    with mock.patch.object(bridge, "_anyaforger_public_metadata", return_value={
        "version": None,
        "threshold_version": None,
        "available": False,
        "import_error": "ImportError: injected import failure",
    }), mock.patch.object(bridge, "create_provider", None), \
            mock.patch.object(bridge, "_ANYA_PROVIDER", None), \
            mock.patch.object(bridge, "_ANYA_PROVIDER_SOURCE", "import_unavailable"), \
            mock.patch.object(bridge, "_ANYA_PUBLIC_IMPORT_ERROR",
                              "ImportError: injected import failure"):
        resp = _call_healthz()
    assert resp["status"] == 200
    block = resp["payload"]["data"]["anyforger"]
    assert block["provider_ready"] is False
    assert block["source"] == "import_unavailable"
    assert block["import_error"] == "ImportError: injected import failure"
    assert block["version"] is None
    assert block["threshold_version"] is None
    assert block["available"] is False


def test_healthz_anyforger_block_is_fail_soft() -> None:
    with mock.patch.object(
        bridge, "anyforger_provider_status", side_effect=RuntimeError("injected status failure")
    ):
        resp = _call_healthz()
    assert resp["status"] == 200
    block = resp["payload"]["data"]["anyforger"]
    assert block["provider_ready"] is False
    assert block["source"] == "status_failed"
    assert "injected status failure" in (block["import_error"] or "")
    assert block["version"] is None
    assert block["threshold_version"] is None
    assert block["available"] is False


if __name__ == "__main__":
    import pytest

    raise SystemExit(pytest.main([__file__, "-q"]))
