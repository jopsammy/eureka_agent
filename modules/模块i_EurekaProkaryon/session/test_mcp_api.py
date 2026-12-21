"""MCP 内核 API 测试（K5 / A6 核侧）。

覆盖：GET/PUT /api/mcp、POST /api/mcp/reload、POST /api/mcp/test 全链路；
执行面未就绪（not_ready）时仍可用；hub 不可用 → 503 ``mcp_hub_unavailable``。
真实 hub + fake stdio server 参与。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import http_api  # noqa: E402
import mcp_config  # noqa: E402
import mcp_hub  # noqa: E402

_SERVER_SCRIPT = os.path.join(_HERE, "mcp_test_servers", "fake_stdio_server.py")


def _fake_server_config(enabled: bool = True) -> dict:
    return {
        "type": "local",
        "command": [sys.executable, _SERVER_SCRIPT],
        "enabled": enabled,
        "timeout": 10000,
        "connectTimeout": 10000,
    }


@pytest.fixture(scope="module")
def hub(tmp_path_factory):
    root = tmp_path_factory.mktemp("mcp-api")
    config_path = root / "mcp.json"
    mcp_config.write_config(str(config_path), {
        "schema_version": "1.0.0",
        "servers": {"fake": _fake_server_config(True)},
    })
    instance = mcp_hub.McpHub(repo_root=str(root), config_path=str(config_path))
    instance.start()
    try:
        assert instance.wait_settled(25.0), "假 MCP server 未在时限内连接"
        previous = os.environ.get("EUREKA_MCP_HUB_URL")
        os.environ["EUREKA_MCP_HUB_URL"] = instance.url
        yield instance
    finally:
        if previous is None:
            os.environ.pop("EUREKA_MCP_HUB_URL", None)
        else:
            os.environ["EUREKA_MCP_HUB_URL"] = previous
        instance.stop()


@pytest.fixture()
def kernel_server():
    app = http_api.ExecutionApp(config=None, not_ready_reason="mcp-test-not-ready")
    server = http_api.make_server(app, "127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5.0)


def _request(method: str, url: str, body=None, timeout: float = 20.0):
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


def test_get_mcp_snapshot_before_not_ready_gate(hub, kernel_server):
    status, payload = _request("GET", kernel_server + "/api/mcp")
    assert status == 200, payload
    assert payload["config_path"].endswith("mcp.json")
    servers = {item["id"]: item for item in payload["servers"]}
    assert servers["fake"]["status"]["state"] == "connected"
    assert {tool["name"] for tool in servers["fake"]["status"]["tools"]} >= {"echo"}


def test_put_mcp_writes_and_applies(hub, kernel_server):
    body = {
        "schema_version": "1.0.0",
        "servers": {
            "fake": _fake_server_config(True),
            "off": {
                "type": "local",
                "command": [sys.executable, _SERVER_SCRIPT],
                "enabled": False,
            },
        },
    }
    status, payload = _request("PUT", kernel_server + "/api/mcp", body)
    assert status == 200, payload
    servers = {item["id"]: item for item in payload["servers"]}
    assert "off" in servers and servers["off"]["status"]["state"] == "disabled"
    on_disk = mcp_config.load_config(hub.config_path)
    assert on_disk["servers"]["off"]["enabled"] is False


def test_post_mcp_reload(hub, kernel_server):
    status, payload = _request("POST", kernel_server + "/api/mcp/reload", {})
    assert status == 200, payload
    assert any(item["id"] == "fake" for item in payload["servers"])


def test_post_mcp_test_ephemeral(hub, kernel_server):
    status, payload = _request(
        "POST", kernel_server + "/api/mcp/test", _fake_server_config(True))
    assert status == 200, payload
    assert payload["ok"] is True, payload
    assert "echo" in {tool["name"] for tool in payload["tools"]}
    # /test 不持久化：服务器列表仍只有 fake/off，不出现 test 项
    snapshot = hub.snapshot()
    assert "test" not in {item["id"] for item in snapshot["servers"]}


def test_hub_unavailable_returns_503(monkeypatch, kernel_server):
    monkeypatch.delenv("EUREKA_MCP_HUB_URL", raising=False)
    status, payload = _request("GET", kernel_server + "/api/mcp")
    assert status == 503
    assert payload["error"]["code"] == "mcp_hub_unavailable"
