"""MCP v2 hub / 核 HTTP 端点 / mcp_status 测试（spec-v2 Wave A · hub + 核侧）。

覆盖：
- artifact 落盘 → hub ``/artifact/<id>`` → 核 ``/api/mcp/artifact/<id>`` 全回路；
- 未知 / 路径穿越 artifact → 404；
- structuredContent 进 content 且 ``mcp.structuredContent`` 保留；annotations 保留；
- ``tools/list_changed`` 触发缓存失效 + 重拉（``dynamic_echo`` 出现）；
- ``/api/mcp/diagnostics``（核层）字段齐备且不泄露 headers/env；
- ``mcp_status`` 工具：enabled / disabled / hub 不可用降级；
- ``EUREKA_MCP_DISABLE`` 语义：``mcp_status`` 返回 ``{enabled:false}``。
"""

from __future__ import annotations

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import http_api  # noqa: E402
import mcp_config  # noqa: E402
import mcp_hub  # noqa: E402

_V2_SERVER = os.path.join(_HERE, "mcp_test_servers", "fake_v2_server.py")


def _fake_v2(enabled: bool = True) -> dict:
    return {"type": "local", "command": [sys.executable, _V2_SERVER],
            "enabled": enabled, "timeout": 10000, "connectTimeout": 10000}


@pytest.fixture(scope="module")
def v2_hub(tmp_path_factory):
    root = tmp_path_factory.mktemp("mcp-v2-hub")
    config_path = root / "mcp.json"
    mcp_config.write_config(str(config_path), {
        "schema_version": "1.0.0",
        "servers": {
            "fake": _fake_v2(True),
            "off": _fake_v2(False),
            "broken": {"type": "local",
                       "command": [sys.executable, "-c", "import sys; sys.exit(1)"],
                       "enabled": True, "timeout": 1500, "connectTimeout": 1500},
        },
    })
    instance = mcp_hub.McpHub(repo_root=str(root), config_path=str(config_path))
    instance.start()
    try:
        assert instance.wait_settled(25.0), "fake v2 server 未在时限内连接"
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
    app = http_api.ExecutionApp(config=None, not_ready_reason="mcp-v2-not-ready")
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


def _get_json(url: str, timeout: float = 10.0):
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8") or "{}")


def _get_raw(url: str, timeout: float = 10.0):
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read(), response.headers.get("Content-Type")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read(), exc.headers.get("Content-Type") if exc.headers else None


def _tool_name(hub, suffix: str) -> str:
    snapshot = hub.tools_snapshot(force=True)
    for tool in snapshot["tools"]:
        if tool["name"].endswith(suffix):
            return tool["name"]
    raise AssertionError(f"未找到工具后缀 {suffix}")


# --------------------------------------------------------------------- artifact
def test_artifact_roundtrip_hub_and_kernel(v2_hub, kernel_server):
    name = _tool_name(v2_hub, "__image")
    result = v2_hub.call_tool(name, {})
    assert result["ok"] is True, result
    attachments = result["attachments"] or []
    assert len(attachments) == 1 and attachments[0]["mimeType"] == "image/png"
    artifact_id = attachments[0]["id"]
    # 模型 content 不含 base64
    assert result["content"] and "artifact" in result["content"]
    # 核层 artifact HTTP
    status, raw, content_type = _get_raw(kernel_server + f"/api/mcp/artifact/{artifact_id}")
    assert status == 200, raw[:200]
    assert content_type.startswith("image/png")
    assert raw and len(raw) == attachments[0]["bytes"]


def test_artifact_unknown_and_traversal_404(v2_hub, kernel_server):
    status, _ = _get_json(kernel_server + "/api/mcp/artifact/doesnotexist00")
    assert status == 404
    status, payload = _get_json(kernel_server + "/api/mcp/artifact/..%2f..%2fsecret")
    assert status == 404


# --------------------------------------------------------------------- structured / annotations
def test_structured_content_in_summary_and_meta(v2_hub):
    name = _tool_name(v2_hub, "__structured")
    result = v2_hub.call_tool(name, {})
    assert result["ok"] is True
    assert "structuredContent" in result["content"]
    assert result["mcp"]["structuredContent"]["answer"] == 42
    assert "42" in result["content"]


def test_annotations_preserved(v2_hub):
    name = _tool_name(v2_hub, "__annotated")
    result = v2_hub.call_tool(name, {})
    assert result["ok"] is True
    item = result["mcp"]["content"][0]
    assert item["type"] == "text"
    assert item["annotations"]["audience"] == ["user"]
    assert result["mcp"]["annotations"]


# --------------------------------------------------------------------- list_changed
def test_list_changed_refreshes_tool_cache(v2_hub):
    names_before = {tool["name"] for tool in v2_hub.tools_snapshot(force=True)["tools"]}
    assert not any(name.endswith("__dynamic_echo") for name in names_before)

    list_changed = _tool_name(v2_hub, "__list_changed")
    result = v2_hub.call_tool(list_changed, {})
    assert result["ok"] is True

    deadline = time.time() + 5.0
    names_after: set[str] = set()
    while time.time() < deadline:
        names_after = {tool["name"] for tool in v2_hub.tools_snapshot()["tools"]}
        if any(name.endswith("__dynamic_echo") for name in names_after):
            break
        time.sleep(0.1)
    assert any(name.endswith("__dynamic_echo") for name in names_after), names_after


# --------------------------------------------------------------------- diagnostics
def test_hub_diagnostics_no_secret_leak(v2_hub):
    diagnostic = v2_hub.diagnostics()
    assert diagnostic["enabled"] is True
    servers = {item["id"]: item for item in diagnostic["servers"]}
    assert servers["fake"]["state"] == "connected"
    assert servers["broken"]["state"] == "error"
    assert servers["off"]["state"] == "disabled"
    assert isinstance(diagnostic["mcp_tools"], list) and diagnostic["mcp_tools"]
    assert isinstance(diagnostic["logs"], list)
    assert set(diagnostic["counters"]) == {"calls", "errors", "artifacts"}
    # 不泄露 headers/env/config 原文
    blob = json.dumps(diagnostic)
    assert "environment" not in blob and "headers" not in blob and '"config"' not in blob


def test_kernel_diagnostics_endpoint(v2_hub, kernel_server):
    status, payload = _get_json(kernel_server + "/api/mcp/diagnostics")
    assert status == 200, payload
    assert payload["enabled"] is True
    assert payload["builtin_tools"] == list(builtin_tools.ALLOWED_TOOL_NAMES)
    assert isinstance(payload["mcp_tools"], list) and payload["mcp_tools"]
    assert payload["model_tool_count"] == (
        len(builtin_tools.ALLOWED_TOOL_NAMES) + len(payload["mcp_tools"]))
    assert set(payload["counters"]) == {"calls", "errors", "artifacts"}


# --------------------------------------------------------------------- mcp_status
def test_mcp_status_tool_enabled(v2_hub):
    result = builtin_tools.dispatch_tool("mcp_status", {})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["enabled"] is True
    assert content["config_path"]
    servers = {item["id"]: item for item in content["servers"]}
    assert servers["fake"]["state"] == "connected"
    assert content["mcp_tool_count"] >= 1
    assert content["builtin_tool_count"] == len(builtin_tools.ALLOWED_TOOL_NAMES)


def test_mcp_status_tool_not_swallowed_by_mcp_prefix(v2_hub):
    # mcp_status 不以 mcp__ 开头，必须走内置 dispatch 而非 MCP 分支
    assert not "mcp_status".startswith("mcp__")
    result = builtin_tools.dispatch_tool("mcp_status", {})
    assert result["ok"] is True
    assert "error_code" not in result


def test_mcp_status_disabled(monkeypatch):
    monkeypatch.setenv("EUREKA_MCP_DISABLE", "1")
    result = builtin_tools.dispatch_tool("mcp_status", {})
    assert result["ok"] is True
    assert result["content"] == {"enabled": False}


def test_mcp_status_hub_unavailable(monkeypatch):
    monkeypatch.delenv("EUREKA_MCP_DISABLE", raising=False)
    monkeypatch.setenv("EUREKA_MCP_HUB_URL", "http://127.0.0.1:1")
    result = builtin_tools.dispatch_tool("mcp_status", {})
    assert result["ok"] is False
    assert result["error_code"] == "mcp_status_error"


def test_diagnostics_endpoint_503_when_hub_down(monkeypatch, kernel_server):
    monkeypatch.delenv("EUREKA_MCP_HUB_URL", raising=False)
    status, payload = _get_json(kernel_server + "/api/mcp/diagnostics")
    assert status == 503
    assert payload["error"]["code"] == "mcp_hub_unavailable"
