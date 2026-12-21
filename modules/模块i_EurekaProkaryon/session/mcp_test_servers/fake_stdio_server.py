"""Fake MCP stdio server（内核 MCP 客户端测试用）。

使用官方 ``mcp.server.fastmcp`` 实现 initialize / tools/list / tools/call。
工具：
- ``echo(text)``：原样返回文本。
- ``add(a, b)``：返回两数之和。
- ``slow(seconds)``：等待指定秒数（用于客户端超时测试）。
"""

from __future__ import annotations

import os
import time

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("eureka-fake-stdio")


def _write_pid_file() -> None:
    path = os.environ.get("FAKE_MCP_PIDFILE")
    if not path:
        return
    try:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(str(os.getpid()))
    except OSError:
        pass


@mcp.tool()
def echo(text: str) -> str:
    """Echo the given text back."""
    return text


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two integers."""
    return int(a) + int(b)


@mcp.tool()
def slow(seconds: float) -> str:
    """Sleep for the given number of seconds, then return 'done'."""
    time.sleep(max(0.0, float(seconds)))
    return "done"


@mcp.tool()
def fail(message: str = "boom") -> str:
    """Always raise, to exercise MCP tool-error (isError) mapping."""
    raise ValueError(message)


if __name__ == "__main__":
    _write_pid_file()
    mcp.run()
