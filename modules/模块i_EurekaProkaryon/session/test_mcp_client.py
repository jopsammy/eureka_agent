"""MCP 客户端协议测试（K5 / A2 / A3）。

覆盖：
- 真实 stdio 连接（fake FastMCP server）：initialize / tools/list / tools/call；
- 调用超时；
- 关闭后子进程回收（PID 消失）；
- remote Streamable HTTP（JSON 与 SSE 响应）连接路径；
- nextCursor 分页（fake session，非伪造核心调用）。
"""

from __future__ import annotations

import asyncio
import os
import sys
import time
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import mcp_client  # noqa: E402
from mcp_test_servers.fake_streamable_http_server import (  # noqa: E402
    start_fake_mcp_http, stop_fake_mcp_http)

_SERVER_SCRIPT = os.path.join(_HERE, "mcp_test_servers", "fake_stdio_server.py")


def _local_cfg(*, pidfile: str | None = None, timeout: int = 10000) -> dict:
    env = {"FAKE_MCP_PIDFILE": pidfile} if pidfile else {}
    return {"type": "local", "command": [sys.executable, _SERVER_SCRIPT],
            "environment": env, "enabled": True,
            "timeout": timeout, "connectTimeout": 10000}


def _run(coro):
    return asyncio.run(coro)


def test_stdio_initialize_list_and_call():
    async def scenario():
        async with mcp_client.open_client("fake", _local_cfg()) as session:
            tools = await mcp_client.list_tools(session, 10.0)
            names = {tool["name"] for tool in tools}
            assert {"echo", "add", "slow"} <= names
            result = await mcp_client.call_tool(session, "echo", {"text": "hello"}, 10.0)
            payload = mcp_client.result_payload(result)
            assert payload["isError"] is False
            assert mcp_client.content_summary(payload["content"]) == "hello"
            added = await mcp_client.call_tool(session, "add", {"a": 2, "b": 3}, 10.0)
            assert mcp_client.content_summary(
                mcp_client.result_payload(added)["content"]) == "5"

    _run(scenario())


def test_stdio_call_timeout():
    async def scenario():
        async with mcp_client.open_client("fake", _local_cfg(timeout=5000)) as session:
            with pytest.raises(mcp_client.McpClientError) as raised:
                await mcp_client.call_tool(session, "slow", {"seconds": 2.0}, 0.4)
            assert raised.value.code == "mcp_timeout"

    _run(scenario())


def test_stdio_process_reaped_after_close(tmp_path):
    pidfile = str(tmp_path / "pid.txt")

    async def scenario():
        async with mcp_client.open_client("fake", _local_cfg(pidfile=pidfile)) as session:
            await mcp_client.list_tools(session, 10.0)
            deadline = time.time() + 10
            while time.time() < deadline and not os.path.exists(pidfile):
                await asyncio.sleep(0.05)
            assert os.path.exists(pidfile), "fake server 未写出 PID"

    _run(scenario())
    pid = int(open(pidfile, encoding="utf-8").read().strip())

    def _alive() -> bool:
        try:
            import psutil
            return psutil.pid_exists(pid)
        except Exception:  # noqa: BLE001
            try:
                os.kill(pid, 0)
                return True
            except OSError:
                return False

    deadline = time.time() + 10
    while time.time() < deadline and _alive():
        time.sleep(0.1)
    assert not _alive(), f"关闭后 MCP 子进程 {pid} 仍存活"


@pytest.mark.parametrize("style", ["json", "sse"])
def test_remote_streamable_http(style):
    server, thread, url = start_fake_mcp_http(respond_style=style)
    cfg = {"type": "remote", "url": url, "enabled": True,
           "timeout": 8000, "connectTimeout": 8000}

    async def scenario():
        async with mcp_client.open_client("http", cfg) as session:
            tools = await mcp_client.list_tools(session, 8.0)
            assert [tool["name"] for tool in tools] == ["echo"]
            result = await mcp_client.call_tool(
                session, "echo", {"text": f"remote-{style}"}, 8.0)
            assert mcp_client.content_summary(
                mcp_client.result_payload(result)["content"]) == f"remote-{style}"

    try:
        _run(scenario())
    finally:
        stop_fake_mcp_http(server, thread)


def test_list_tools_handles_next_cursor_pagination():
    class _FakeSession:
        def __init__(self):
            self.cursors = []

        async def list_tools(self, cursor=None):
            self.cursors.append(cursor)
            if cursor is None:
                return SimpleNamespace(
                    tools=[SimpleNamespace(name="a", description="A",
                                           inputSchema={"type": "object"})],
                    nextCursor="page-2")
            return SimpleNamespace(
                tools=[SimpleNamespace(name="b", description="B",
                                       inputSchema={"type": "object"})],
                nextCursor=None)

    session = _FakeSession()
    tools = _run(mcp_client.list_tools(session, 1.0))
    assert [tool["name"] for tool in tools] == ["a", "b"]
    assert session.cursors == [None, "page-2"]


def test_input_schema_defaults_to_object():
    tool = SimpleNamespace(name="x", description=None, inputSchema=None)
    normalized = mcp_client._tool_dict(tool)
    assert normalized["inputSchema"] == {"type": "object", "properties": {}}
    assert normalized["description"] == ""
