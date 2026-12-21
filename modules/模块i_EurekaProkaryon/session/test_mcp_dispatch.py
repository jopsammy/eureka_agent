"""MCP 工具注入与 dispatch 路由测试（K5 / A4 / A5）。

覆盖：
- enabled + connected 工具出现在本轮 tools；
- disabled / 故障服务器不出现；
- dispatch 成功 / 未知工具 / hub 不可用（不阻断）；
- 工具名净化（长度 ≤64 / 字符集）。
"""

from __future__ import annotations

import os
import sys
import time

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import execution  # noqa: E402
import mcp_config  # noqa: E402
import mcp_hub  # noqa: E402

_SERVER_SCRIPT = os.path.join(_HERE, "mcp_test_servers", "fake_stdio_server.py")


@pytest.fixture(scope="module")
def hub(tmp_path_factory):
    root = tmp_path_factory.mktemp("mcp-dispatch")
    config_path = root / "mcp.json"
    config = {
        "schema_version": "1.0.0",
        "servers": {
            "fake": {
                "type": "local",
                "command": [sys.executable, _SERVER_SCRIPT],
                "enabled": True,
                "timeout": 10000,
                "connectTimeout": 10000,
            },
            "off": {
                "type": "local",
                "command": [sys.executable, _SERVER_SCRIPT],
                "enabled": False,
            },
            "broken": {
                "type": "local",
                "command": [sys.executable, "-c", "import sys; sys.exit(1)"],
                "enabled": True,
                "timeout": 1500,
                "connectTimeout": 1500,
            },
        },
    }
    mcp_config.write_config(str(config_path), config)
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


def _spec_names() -> set[str]:
    return {spec["function"]["name"] for spec in execution._mcp_tool_specs_for_turn()}


def test_enabled_connected_tools_injected(hub):
    names = _spec_names()
    assert names, "enabled+connected 服务器工具应出现在本轮 tools"
    assert all(name.startswith("mcp__fake__") for name in names)


def test_disabled_server_tools_absent(hub):
    names = _spec_names()
    assert not any(name.startswith("mcp__off__") for name in names)


def test_broken_server_tools_absent_and_error_state(hub):
    names = _spec_names()
    assert not any(name.startswith("mcp__broken__") for name in names)
    snapshot = {item["id"]: item for item in hub.snapshot()["servers"]}
    assert snapshot["broken"]["status"]["state"] == "error"
    assert snapshot["broken"]["status"]["error"]


def test_dispatch_success_via_hub(hub):
    name = next(name for name in _spec_names() if name.endswith("__echo"))
    result = builtin_tools.dispatch_tool(name, {"text": "dispatch-ok"})
    assert result["ok"] is True
    # v2（B3）：structuredContent（FastMCP 自动生成 {"result": ...}）追加到 content；
    # 文本摘要仍以 text 项开头。
    assert result["content"].startswith("dispatch-ok")
    assert result["mcp"]["server"] == "fake"
    assert result["mcp"]["tool"] == "echo"
    assert result["mcp"]["content"][0]["text"] == "dispatch-ok"


def test_dispatch_unknown_mcp_tool(hub):
    result = builtin_tools.dispatch_tool("mcp__fake__does_not_exist", {})
    assert result["ok"] is False
    assert result["error_code"] == "mcp_unknown_tool"


def test_dispatch_tool_iserror_maps_to_mcp_tool_error(hub):
    name = next(name for name in _spec_names() if name.endswith("__fail"))
    result = builtin_tools.dispatch_tool(name, {"message": "expected"})
    assert result["ok"] is False
    assert result["error_code"] == "mcp_tool_error"


def test_dispatch_hub_unavailable_is_typed(monkeypatch):
    monkeypatch.setenv("EUREKA_MCP_HUB_URL", "http://127.0.0.1:1")
    result = builtin_tools.dispatch_tool("mcp__fake__echo", {"text": "x"})
    assert result["ok"] is False
    assert result["error_code"] == "mcp_not_connected"


def test_append_without_hub_keeps_identity(monkeypatch):
    monkeypatch.delenv("EUREKA_MCP_HUB_URL", raising=False)
    base = [{"type": "function", "function": {"name": "read"}}]
    assert execution._append_mcp_tool_specs(base) is base
    assert execution._append_mcp_tool_specs(None) is None
    assert execution._mcp_tool_specs_for_turn() == []


def test_specs_dead_hub_returns_empty_quickly(monkeypatch):
    monkeypatch.setenv("EUREKA_MCP_HUB_URL", "http://127.0.0.1:1")
    started = time.time()
    specs = execution._mcp_tool_specs_for_turn()
    elapsed = time.time() - started
    assert specs == []
    assert elapsed < 3.0, f"hub 不可用时应快速返回（实际 {elapsed:.2f}s）"


def test_tool_name_sanitized_and_bounded():
    name = mcp_hub._make_tool_name("s" * 200, "t" * 200)
    assert name.startswith("mcp__")
    assert len(name) <= 64
    assert all(ch.isalnum() or ch in "_-" for ch in name)
    short = mcp_hub._make_tool_name("my server", "my tool")
    assert short == "mcp__my_server__my_tool"
