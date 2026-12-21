# -*- coding: utf-8 -*-
"""桥 MCP 路由测试（K5 / A6 桥侧）。

判据：
- 新增独立 ``_MCP_ROUTES``；`_ROUTES` / `_BP2_NATIVE_ROUTES` / `_F45_AGENT_ROUTES`
  冻结表不被改动（``/api/mcp`` 不并入其中）；
- GET/PUT /api/mcp、POST /api/mcp/reload、POST /api/mcp/test 原样代理到核；
- 核侧状态码/错误信封原样透传。
"""

from __future__ import annotations

import asyncio
import os
import sys

_THIS = os.path.dirname(os.path.abspath(__file__))
_PARENT = os.path.dirname(_THIS)
if _PARENT not in sys.path:
    sys.path.insert(0, _PARENT)

_IMPORT_ENV = ("EUREKA_KERNEL_BACKEND", "EUREKA_KERNEL_BASE_URL")
_saved = {key: os.environ.get(key) for key in _IMPORT_ENV}
os.environ["EUREKA_KERNEL_BACKEND"] = "prokaryon"
os.environ["EUREKA_KERNEL_BASE_URL"] = "http://127.0.0.1:9"
try:
    import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
finally:
    for key, value in _saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def _run(coro):
    return asyncio.run(coro)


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
    return handler, calls, sent


def test_mcp_routes_add_only():
    routes = bridge._BridgeHandler._MCP_ROUTES
    assert len(routes) == 10
    methods = sorted((pattern.pattern, method) for pattern, method, _ in routes)
    assert ("^/api/mcp$", "GET") in methods
    assert ("^/api/mcp$", "PUT") in methods
    assert ("^/api/mcp/reload$", "POST") in methods
    assert ("^/api/mcp/test$", "POST") in methods
    assert ("^/api/mcp/diagnostics$", "GET") in methods
    assert ("^/api/mcp/artifact/(?P<aid>[^/]+)$", "GET") in methods
    assert ("^/api/mcp/servers/(?P<sid>[^/]+)/resources$", "GET") in methods
    assert ("^/api/mcp/servers/(?P<sid>[^/]+)/resources/read$", "POST") in methods
    assert ("^/api/mcp/servers/(?P<sid>[^/]+)/prompts$", "GET") in methods
    assert ("^/api/mcp/servers/(?P<sid>[^/]+)/prompts/get$", "POST") in methods

    for frozen in (bridge._BridgeHandler._ROUTES,
                   bridge._BridgeHandler._BP2_NATIVE_ROUTES,
                   bridge._BridgeHandler._F45_AGENT_ROUTES):
        assert not any(pattern.pattern == "^/api/mcp$" for pattern, _, _ in frozen), \
            "MCP 路由不得并入冻结表"


def test_proxy_mcp_snapshot(monkeypatch):
    payload = {"schema_version": "1.0.0", "servers": []}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_mcp_snapshot(handler, {})

    assert calls == [{"method": "GET", "path": "/api/mcp", "body": None}]
    assert sent["status"] == 200 and sent["payload"] == payload


def test_proxy_mcp_update_forward_body(monkeypatch):
    body = {"schema_version": "1.0.0", "servers": {"x": {"type": "local",
                                                          "command": ["a"], "enabled": False}}}
    snapshot = {"schema_version": "1.0.0", "servers": [{"id": "x"}]}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, snapshot), body=body)

    bridge._BridgeHandler._handle_mcp_update(handler, {})

    assert calls == [{"method": "PUT", "path": "/api/mcp", "body": body}]
    assert sent["status"] == 200 and sent["payload"] == snapshot


def test_proxy_mcp_reload(monkeypatch):
    payload = {"schema_version": "1.0.0", "servers": []}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_mcp_reload(handler, {})

    assert calls == [{"method": "POST", "path": "/api/mcp/reload", "body": None}]
    assert sent["payload"] == payload


def test_proxy_mcp_test_forward_body(monkeypatch):
    body = {"server": {"type": "local", "command": ["a"]}}
    result = {"ok": True, "tools": [], "error": None}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, result), body=body)

    bridge._BridgeHandler._handle_mcp_test(handler, {})

    assert calls == [{"method": "POST", "path": "/api/mcp/test", "body": body}]
    assert sent["payload"] == result


def test_proxy_mcp_preserves_error_envelope(monkeypatch):
    error = {"error": {"code": "mcp_hub_unavailable", "message": "down"}}
    handler, calls, sent = _proxy_handler(monkeypatch, (503, error))

    bridge._BridgeHandler._handle_mcp_snapshot(handler, {})

    assert sent["status"] == 503 and sent["payload"] == error


def test_dispatch_resolves_mcp_route(monkeypatch):
    handler = bridge._BridgeHandler.__new__(bridge._BridgeHandler)
    handler.path = "/api/mcp"
    captured: dict = {}
    handler._proxy_kernel_json = lambda method, path, **kwargs: captured.update(
        method=method, path=path)
    handler._send_json = lambda status, payload: captured.update(
        status=status, payload=payload)

    handler._dispatch("GET")

    assert captured.get("method") == "GET"
    assert captured.get("path") == "/api/mcp"


def test_dispatch_resolves_mcp_server_route():
    handler = bridge._BridgeHandler.__new__(bridge._BridgeHandler)
    handler.path = "/api/mcp/servers/fake/prompts"
    captured: dict = {}
    handler._proxy_kernel_json = lambda method, path, **kwargs: captured.update(
        method=method, path=path)
    handler._send_json = lambda status, payload: captured.update(
        status=status, payload=payload)

    handler._dispatch("GET")

    assert captured.get("method") == "GET"
    assert captured.get("path") == "/api/mcp/servers/fake/prompts"


# ---------------------------------------------------------------- v2：诊断 + artifact
def test_proxy_mcp_diagnostics(monkeypatch):
    payload = {"schema_version": "1.0.0", "enabled": True, "servers": [],
               "mcp_tools": [], "builtin_tools": ["read"], "model_tool_count": 1}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_mcp_diagnostics(handler, {})

    assert calls == [{"method": "GET", "path": "/api/mcp/diagnostics", "body": None}]
    assert sent["status"] == 200 and sent["payload"] == payload


class _RawResponse:
    def __init__(self, status_code: int, content: bytes, content_type: str) -> None:
        self.status_code = status_code
        self.content = content
        self.headers = {"content-type": content_type}


class _RawWriter:
    def __init__(self) -> None:
        self.data = b""

    def write(self, raw: bytes) -> None:
        self.data += raw


class _RawHandler:
    def __init__(self) -> None:
        self.status = None
        self.headers: dict = {}
        self.wfile = _RawWriter()

    def send_response(self, code: int) -> None:
        self.status = code

    def send_header(self, name: str, value: str) -> None:
        self.headers[name] = value

    def end_headers(self) -> None:
        pass


def _raw_bridge_handler() -> bridge._BridgeHandler:
    """真实 ``_BridgeHandler`` 实例，仅替换底层 socket 写出为内存捕获。"""
    handler = bridge._BridgeHandler.__new__(bridge._BridgeHandler)
    capture = _RawHandler()
    handler.send_response = capture.send_response
    handler.send_header = capture.send_header
    handler.end_headers = capture.end_headers
    handler.wfile = capture.wfile
    handler._send_json = lambda status, payload: capture.__dict__.update(
        status=status, json_payload=payload)
    handler._capture = capture  # type: ignore[attr-defined]
    return handler


def test_proxy_mcp_artifact_raw(monkeypatch):
    raw = b"\x89PNG\r\n\x1a\nDATA"

    class _FakeClient:
        async def request(self, method, path):
            assert method == "GET"
            assert path == "/api/mcp/artifact/abc123"
            return _RawResponse(200, raw, "image/png")

    monkeypatch.setattr(bridge._kernel_cfg, "_get_shared_client",
                        lambda timeout: _FakeClient())
    monkeypatch.setattr(bridge._kernel_cfg, "_is_strict_backend", lambda: False)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))

    handler = _raw_bridge_handler()
    handler._handle_mcp_artifact({"aid": "abc123"})
    capture = handler._capture

    assert capture.status == 200
    assert capture.wfile.data == raw
    assert capture.headers.get("Content-Type") == "image/png"
    assert capture.headers.get("Content-Length") == str(len(raw))


def test_proxy_mcp_artifact_404_passthrough(monkeypatch):
    body = b'{"error":{"code":"mcp_artifact_not_found","message":"nope"}}'

    class _FakeClient:
        async def request(self, method, path):
            return _RawResponse(404, body, "application/json")

    monkeypatch.setattr(bridge._kernel_cfg, "_get_shared_client",
                        lambda timeout: _FakeClient())
    monkeypatch.setattr(bridge._kernel_cfg, "_is_strict_backend", lambda: False)
    monkeypatch.setattr(bridge, "_run_async", lambda coro: _run(coro))

    handler = _raw_bridge_handler()
    handler._handle_mcp_artifact({"aid": "unknown"})
    capture = handler._capture

    assert capture.status == 404
    assert b"mcp_artifact_not_found" in capture.wfile.data


# ---------------------------------------------------------------- v2 Wave B：resources/prompts
def test_proxy_mcp_server_resources(monkeypatch):
    payload = {"resources": [{"uri": "file:///a"}], "templates": [],
               "capabilities": {"resources": True, "prompts": False}}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_mcp_server_resources(handler, {"sid": "fake"})

    assert calls == [{"method": "GET", "path": "/api/mcp/servers/fake/resources",
                      "body": None}]
    assert sent["status"] == 200 and sent["payload"] == payload


def test_proxy_mcp_server_resource_read(monkeypatch):
    body = {"uri": "file:///a"}
    payload = {"ok": True, "content": "body", "attachments": [], "mcp": {}}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload), body=body)

    bridge._BridgeHandler._handle_mcp_server_resource_read(handler, {"sid": "fake"})

    assert calls == [{"method": "POST",
                      "path": "/api/mcp/servers/fake/resources/read",
                      "body": body}]
    assert sent["payload"] == payload


def test_proxy_mcp_server_prompts(monkeypatch):
    payload = {"prompts": [{"name": "greet"}],
               "capabilities": {"resources": True, "prompts": True}}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload))

    bridge._BridgeHandler._handle_mcp_server_prompts(handler, {"sid": "fake"})

    assert calls == [{"method": "GET", "path": "/api/mcp/servers/fake/prompts",
                      "body": None}]
    assert sent["payload"] == payload


def test_proxy_mcp_server_prompt_get(monkeypatch):
    body = {"name": "greet", "arguments": {"name": "Ada"}}
    payload = {"ok": True, "content": "Hello", "attachments": [], "mcp": {}}
    handler, calls, sent = _proxy_handler(monkeypatch, (200, payload), body=body)

    bridge._BridgeHandler._handle_mcp_server_prompt_get(handler, {"sid": "fake"})

    assert calls == [{"method": "POST", "path": "/api/mcp/servers/fake/prompts/get",
                      "body": body}]
    assert sent["payload"] == payload


def test_proxy_mcp_server_capability_error_passthrough(monkeypatch):
    error = {"error": {"code": "mcp_capability_missing", "message": "no resources"}}
    handler, calls, sent = _proxy_handler(monkeypatch, (409, error))

    bridge._BridgeHandler._handle_mcp_server_resources(handler, {"sid": "tools_only"})

    assert sent["status"] == 409 and sent["payload"] == error
