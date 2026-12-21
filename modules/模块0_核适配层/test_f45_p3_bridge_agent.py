# -*- coding: utf-8 -*-
"""f45 P3（新桥）：agent 代理 + prompt model/variant + spawn 形态修复。

判据（spec FC3 / checklist P3）：
- 桥代理：`GET/POST /api/agent`、`GET /api/agent/tools`、`GET/PUT/DELETE
  /api/agent/:id`、`POST /api/session/:id/agent` 转发到核对应 method/path/body，
  **保留状态码与错误信封**（不套 `{"data": ...}`）。
- prompt：`model`（含 variant）透传——prokaryon 下给出时走核原生
  `POST /session/:id/prompt`（prompt_async 兼容层会丢弃 model/variant）；
  opencode / 两者都不给时逐字保留 prompt_async。
- spawn_subagent：`model` 为 str 时，prokaryon 补成 `{provider, model_id}`（修 400）；
  opencode 路径保持 `{"id": model}` 逐字不变。

约束（time_wall / 资源，代码级）：
- 单 case ≤ 30s（autouse 夹具 teardown 断言实际耗时）
- 整轮 ≤ 120s（模块级 watchdog：threading.Timer 到点 os._exit(3)）
- 系统 avail ≥ 6144MB、本进程 RSS < 1GB（autouse 夹具断言）
- 不联网、不 spawn 进程：monkeypatch 模块内 `_request_json` / `_tx_http_json`。

跑法（仓库根）：
    python -m pytest "modules/模块0_核适配层/test_f45_p3_bridge_agent.py" -q
"""

from __future__ import annotations

import asyncio
import os
import sys
import threading
import time
from unittest import mock

import pytest

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

# 导入期避免 opencode 启动锚做 lease/canonical 探测（导入后恢复；被测函数动态读 env）。
_IMPORT_ENV = ("EUREKA_KERNEL_BACKEND", "EUREKA_KERNEL_BASE_URL")
_saved = {k: os.environ.get(k) for k in _IMPORT_ENV}
os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
os.environ["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:9"
try:
    import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
    import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
finally:
    for _k, _v in _saved.items():
        if _v is None:
            os.environ.pop(_k, None)
        else:
            os.environ[_k] = _v

_CASE_WALL_S = 30.0
_WHOLE_WALL_S = 120.0
_watchdog = None


def _hard_abort():
    sys.stderr.write("TIME_WALL_ABORT: pytest whole-run exceeded %ss\n" % _WHOLE_WALL_S)
    sys.stderr.flush()
    os._exit(3)


def setup_module(module):  # noqa: ARG001
    global _watchdog
    _watchdog = threading.Timer(_WHOLE_WALL_S, _hard_abort)
    _watchdog.daemon = True
    _watchdog.start()


def teardown_module(module):  # noqa: ARG001
    if _watchdog is not None:
        _watchdog.cancel()


@pytest.fixture(autouse=True)
def _case_wall_and_resource():
    import psutil

    mem = psutil.virtual_memory()
    assert mem.available / 1048576.0 >= 6144, "资源门：系统 avail < 6144MB"
    proc = psutil.Process(os.getpid())
    assert proc.memory_info().rss < 1024 * 1024 * 1024, "资源门：本进程 RSS ≥ 1GB"
    started = time.monotonic()
    yield
    elapsed = time.monotonic() - started
    assert elapsed <= _CASE_WALL_S, "单 case 超墙：%.1fs > %.1fs" % (elapsed, _CASE_WALL_S)


def _run(coro):
    return asyncio.run(coro)


# ============================================================ adapter: prompt


def test_send_prompt_forwards_model_variant_via_native(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    captured: dict = {}

    async def _fake(method, path, **kwargs):
        captured.update(method=method, path=path, payload=kwargs.get("json_payload"))
        return {"id": "ses_p"}

    monkeypatch.setattr(kernel, "_request_json", _fake)

    model = {"id": "m1", "providerID": "p1"}
    result = _run(kernel.send_prompt(
        "ses_p", "hi", agent="eureka", model=model, variant="high"))

    assert result == {"id": "ses_p"}
    assert captured["path"] == "/session/ses_p/prompt", "prokaryon 下须走原生 /prompt"
    assert captured["payload"]["parts"] == [{"type": "text", "text": "hi"}]
    assert captured["payload"]["agent"] == "eureka"
    assert captured["payload"]["model"] == model, "model 须原样透传给核统一归一"
    assert captured["payload"]["variant"] == "high"


def test_send_prompt_model_only_string(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    captured: dict = {}

    async def _fake(method, path, **kwargs):
        captured.update(path=path, payload=kwargs.get("json_payload"))
        return None

    monkeypatch.setattr(kernel, "_request_json", _fake)
    _run(kernel.send_prompt("ses_p", "hi", model="p/m"))

    assert captured["path"] == "/session/ses_p/prompt"
    assert captured["payload"]["model"] == "p/m"


def test_send_prompt_variant_only(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    captured: dict = {}

    async def _fake(method, path, **kwargs):
        captured.update(path=path, payload=kwargs.get("json_payload"))
        return None

    monkeypatch.setattr(kernel, "_request_json", _fake)
    _run(kernel.send_prompt("ses_p", "hi", variant="high"))

    assert captured["path"] == "/session/ses_p/prompt"
    assert captured["payload"]["variant"] == "high"


def test_send_prompt_legacy_prompt_async_when_no_model_variant(monkeypatch):
    captured: dict = {}

    async def _fake(method, path, **kwargs):
        captured.update(method=method, path=path, payload=kwargs.get("json_payload"))
        return None

    monkeypatch.setattr(kernel, "_request_json", _fake)
    _run(kernel.send_prompt("ses_p", "hi", agent="eureka"))

    assert captured["path"] == "/session/ses_p/prompt_async", "无 model/variant 时逐字旧路径"
    assert "model" not in captured["payload"]
    assert "variant" not in captured["payload"]


def test_send_prompt_opencode_keeps_prompt_async_with_model_variant(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "opencode")
    captured: dict = {}

    async def _fake(method, path, **kwargs):
        captured.update(path=path, payload=kwargs.get("json_payload"))
        return None

    monkeypatch.setattr(kernel, "_request_json", _fake)
    _run(kernel.send_prompt("ses_p", "hi", model="p/m", variant="high"))

    assert captured["path"] == "/session/ses_p/prompt_async", (
        "opencode prompt_async 原生支持 model/variant，保持原路径")
    assert captured["payload"]["model"] == "p/m"
    assert captured["payload"]["variant"] == "high"


# ============================================================ adapter: spawn


def _run_spawn(monkeypatch, config):
    captured: list = []

    async def _fake(method, path, **kwargs):
        captured.append({"method": method, "path": path, **kwargs})
        return {"id": "ses_spawn"}

    monkeypatch.setattr(kernel, "_request_json", _fake)
    handle = _run(kernel.spawn_subagent(config))
    assert handle.session_id == "ses_spawn"
    assert len(captured) == 1, "spawn_subagent 应只发一次 POST /session"
    assert captured[0]["method"] == "POST" and captured[0]["path"] == "/session"
    return captured[0]["json_payload"]


@pytest.mark.parametrize("raw, expected", [
    ("deepseek/deepseek-flash", {"provider": "deepseek", "model_id": "deepseek-flash"}),
    ("deepseek:deepseek-flash", {"provider": "deepseek", "model_id": "deepseek-flash"}),
])
def test_spawn_str_model_prokaryon_becomes_provider_model_id(monkeypatch, raw, expected):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.delenv("EUREKA_KERNEL_DEFAULT_MODEL", raising=False)

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": raw})

    assert payload["model"] == expected, "prokaryon 下 str model 必须补成 {provider, model_id}"


def test_spawn_str_bare_model_borrows_default_provider(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": "some-model"})

    assert payload["model"] == {"provider": "deepseek", "model_id": "some-model"}, (
        "无 provider 前缀时借默认 provider，保留用户 model_id")


def test_spawn_str_model_opencode_unchanged(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "opencode")
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": "a/b"})

    assert payload["model"] == {"id": "a/b"}, "opencode 路径逐字不变（Model.Ref 形状）"


def test_spawn_dict_model_verbatim_prokaryon(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    explicit = {"provider": "p", "model_id": "m"}

    payload = _run_spawn(monkeypatch, {"id": "Geass", "model": explicit})

    assert payload["model"] == explicit


def test_spawn_missing_model_still_injects_default_prokaryon(monkeypatch):
    monkeypatch.setenv("EUREKA_KERNEL_BACKEND", "prokaryon")
    monkeypatch.setenv("EUREKA_KERNEL_DEFAULT_MODEL", "deepseek:deepseek-flash")

    payload = _run_spawn(monkeypatch, {"id": "Geass"})

    assert payload["model"] == {"provider": "deepseek", "model_id": "deepseek-flash"}


# ============================================================ bridge: prompt


def _patch_bridge_send_deps(monkeypatch) -> None:
    async def _fake_fetch_state(_sid):
        return {}

    monkeypatch.setattr(bridge._kernel_cfg, "fetch_session_state", _fake_fetch_state)
    monkeypatch.setattr(bridge._hsg_signal, "prepare_prompt", lambda sid, txt: (txt, []))
    monkeypatch.setattr(bridge, "_b7_register_prompt_turn", lambda _sid: 0)
    monkeypatch.setattr(bridge, "_b7_start_prompt_poll", lambda *a, **k: None)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))


def test_bridge_prompt_forwards_model_and_hoists_variant(monkeypatch):
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None,
                                model=None, variant=None):
        captured.update(session_id=session_id, prompt=prompt_text, agent=agent,
                        location=location, model=model, variant=variant)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    body = {
        "prompt": {"text": "hi"},
        "agent": "eureka",
        "model": {"id": "m1", "providerID": "p1", "variant": "high"},
    }
    handler._read_json_body.return_value = body
    sent: dict = {}
    handler._send_success.side_effect = lambda result: sent.update(result=result)

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_b"})

    assert captured["session_id"] == "ses_b"
    assert captured["agent"] == "eureka"
    assert captured["model"] == body["model"], "model 须原样转发"
    assert captured["variant"] == "high", "opencode Model.Ref 内嵌 variant 须提升为顶层"
    assert sent["result"]["id"] == "ses_b"


@pytest.mark.parametrize("model", [
    "deepseek/deepseek-flash",                    # str 形
    {"provider": "deepseek", "model_id": "deepseek-flash"},  # 核原生 {provider, model_id}
    {"id": "deepseek-flash", "providerID": "deepseek"},      # opencode Model.Ref {id, providerID}
])
def test_bridge_prompt_forwards_all_model_shapes(monkeypatch, model):
    """human 诉求 f：prompt body.model 三种形态都必须被原样转发到 send_prompt（核侧统一归一）。"""
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None,
                                model=None, variant=None):
        captured.update(session_id=session_id, model=model, variant=variant)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {"prompt": {"text": "hi"}, "model": model}
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_shape"})

    assert captured["session_id"] == "ses_shape"
    assert captured["model"] == model, "model 须原样转发（形状不改写）"


def test_bridge_prompt_top_level_variant_wins(monkeypatch):
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None,
                                model=None, variant=None):
        captured.update(model=model, variant=variant)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {
        "prompt": {"text": "hi"},
        "model": {"id": "m1", "providerID": "p1", "variant": "low"},
        "variant": "high",
    }
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_b"})

    assert captured["variant"] == "high", "顶层 variant 优先于 model 内嵌 variant"


def test_bridge_prompt_omits_model_variant_when_absent(monkeypatch):
    captured: dict = {}

    async def _fake_send_prompt(session_id, prompt_text, agent=None, location=None):
        captured.update(seen=True)
        return {"id": session_id}

    monkeypatch.setattr(bridge, "send_prompt", _fake_send_prompt)
    _patch_bridge_send_deps(monkeypatch)

    handler = mock.MagicMock(spec=bridge._BridgeHandler)
    handler._read_json_body.return_value = {"prompt": {"text": "hi"}}
    handler._send_success.side_effect = lambda result: None

    bridge._BridgeHandler._handle_send_prompt(handler, {"sid": "ses_b"})
    assert captured.get("seen"), "无 model/variant 时不得追加关键字参数（旧调用形态）"


# ============================================================ bridge: agent proxy


def _proxy_handler(monkeypatch, response, body=None):
    calls: list = []

    async def _fake_tx(method, path, **kwargs):
        calls.append({"method": method, "path": path,
                      "body": kwargs.get("json_payload")})
        if isinstance(response, BaseException):
            raise response
        return response

    monkeypatch.setattr(bridge._kernel_cfg, "_tx_http_json", _fake_tx)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))

    handler = bridge._BridgeHandler.__new__(bridge._BridgeHandler)
    handler._read_json_body = lambda: body if body is not None else {}
    sent: dict = {}
    handler._send_json = lambda status, payload: sent.update(status=status, payload=payload)
    handler.send_response = lambda status: sent.update(status=status)
    handler.send_header = lambda *a, **k: sent.update(headers=True)
    handler.end_headers = lambda: None
    return handler, calls, sent


def test_proxy_agent_list(monkeypatch):
    payload = {"agents": [{"id": "a1"}], "errors": []}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_agent_list(handler, {})

    assert calls == [{"method": "GET", "path": "/api/agent", "body": None}]
    assert sent["status"] == 200 and sent["payload"] == payload, "原样保留核 body（不套 data）"


def test_proxy_agent_create_forward_body_and_201(monkeypatch):
    created = {"id": "a1", "content": "..."}
    handler, calls, sent = _proxy_handler(monkeypatch, (201, created), body={"id": "a1"})

    bridge._BridgeHandler._handle_agent_create(handler, {})

    assert calls == [{"method": "POST", "path": "/api/agent", "body": {"id": "a1"}}]
    assert sent["status"] == 201 and sent["payload"] == created


def test_proxy_agent_tools(monkeypatch):
    payload = {"tools": [{"name": "read", "description": ""}]}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_agent_tools(handler, {})

    assert calls == [{"method": "GET", "path": "/api/agent/tools", "body": None}]
    assert sent["payload"] == payload


def test_proxy_agent_get(monkeypatch):
    doc = {"id": "a1", "prompt": "hi"}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, doc))

    bridge._BridgeHandler._handle_agent_get(handler, {"aid": "a1"})

    assert calls == [{"method": "GET", "path": "/api/agent/a1", "body": None}]
    assert sent["payload"] == doc


def test_proxy_agent_update(monkeypatch):
    updated = {"id": "a1"}
    handler, calls, sent = _proxy_handler(
        monkeypatch, (200, updated), body={"content": "new"})

    bridge._BridgeHandler._handle_agent_update(handler, {"aid": "a1"})

    assert calls == [{"method": "PUT", "path": "/api/agent/a1", "body": {"content": "new"}}]
    assert sent["status"] == 200 and sent["payload"] == updated


def test_proxy_agent_delete_204_empty(monkeypatch):
    handler, calls, sent = _proxy_handler(monkeypatch, (204, None))

    bridge._BridgeHandler._handle_agent_delete(handler, {"aid": "a1"})

    assert calls == [{"method": "DELETE", "path": "/api/agent/a1", "body": None}]
    assert sent["status"] == 204
    assert "payload" not in sent, "204 应回空体，不写 JSON body"


def test_proxy_agent_delete_reserved_403_envelope(monkeypatch):
    err = {"error": {"code": "agent_reserved", "message": "reserved"}}
    handler, calls, sent = _proxy_handler(monkeypatch, (403, err))

    bridge._BridgeHandler._handle_agent_delete(handler, {"aid": "geass"})

    assert sent["status"] == 403 and sent["payload"] == err, "错误信封须原样保留"


def test_proxy_session_agent_bind(monkeypatch):
    bound = {"session_id": "ses_1", "agent": "a1"}
    handler, calls, sent = _proxy_handler(
        monkeypatch, (200, bound), body={"agent": "a1"})

    bridge._BridgeHandler._handle_session_agent_bind(handler, {"sid": "ses_1"})

    assert calls == [{"method": "POST", "path": "/api/session/ses_1/agent",
                      "body": {"agent": "a1"}}]
    assert sent["status"] == 200 and sent["payload"] == bound


def test_proxy_upstream_timeout_maps_504(monkeypatch):
    handler, _calls, sent = _proxy_handler(
        monkeypatch, kernel.KernelTimeoutError("timeout"))

    bridge._BridgeHandler._handle_agent_list(handler, {})

    assert sent["status"] == 504
    assert sent["payload"]["error"]["code"] == "BRIDGE_UPSTREAM_TIMEOUT"


def test_proxy_upstream_unavailable_maps_503(monkeypatch):
    handler, _calls, sent = _proxy_handler(
        monkeypatch, kernel.KernelConnectionError("down"))

    bridge._BridgeHandler._handle_agent_list(handler, {})

    assert sent["status"] == 503
    assert sent["payload"]["error"]["code"] == "BRIDGE_UPSTREAM_UNAVAILABLE"


# ============================================================ bridge: routes


def test_agent_routes_registered_addonly():
    routes = [(m, p.pattern) for p, m, _h in bridge._BridgeHandler._ROUTES]
    f45 = [(m, p.pattern) for p, m, _h in bridge._BridgeHandler._F45_AGENT_ROUTES]

    assert len(bridge._BridgeHandler._ROUTES) == 42, "_ROUTES 42 冻结表不得改动"
    expected = {
        ("GET", r"^/api/agent$"),
        ("POST", r"^/api/agent$"),
        ("GET", r"^/api/agent/tools$"),
        ("GET", r"^/api/agent/(?P<aid>[^/]+)$"),
        ("PUT", r"^/api/agent/(?P<aid>[^/]+)$"),
        ("DELETE", r"^/api/agent/(?P<aid>[^/]+)$"),
        ("POST", r"^/api/session/(?P<sid>[^/]+)/agent$"),
    }
    assert set(f45) == expected, "f45 路由清单与契约不一致"
    assert not (expected & set(routes)), "f45 路由不得混入 _ROUTES 冻结表"
    # tools 必须先于 item 匹配（同一列表顺序）
    patterns = [p for _m, p in f45]
    assert patterns.index(r"^/api/agent/tools$") < patterns.index(
        r"^/api/agent/(?P<aid>[^/]+)$")
