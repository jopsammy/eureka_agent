"""Fake MCP Streamable HTTP server（内核 MCP 客户端测试用）。

最小实现：``POST /mcp`` 处理 initialize / tools/list / tools/call，
响应可为 ``application/json``（默认）或 ``text/event-stream``（``respond_style="sse"``）。
``GET /mcp`` 返回 405（streamable 客户端的 GET 流回退重试后自行停止）。

不依赖官方 server SDK，只按 MCP JSON-RPC 线协议返回固定结果，用于验证
``mcp.client.streamable_http.streamablehttp_client`` 连接路径。
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

try:
    from mcp.types import LATEST_PROTOCOL_VERSION
except Exception:  # noqa: BLE001
    LATEST_PROTOCOL_VERSION = "2025-11-25"

_PATH = "/mcp"

_TOOLS = [
    {
        "name": "echo",
        "description": "Echo text back over HTTP.",
        "inputSchema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    }
]


def _result_for(method: str, params: dict | None) -> dict | None:
    params = params or {}
    if method == "initialize":
        return {
            "protocolVersion": LATEST_PROTOCOL_VERSION,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "eureka-fake-http", "version": "0.1.0"},
        }
    if method == "tools/list":
        return {"tools": _TOOLS}
    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        if name == "echo":
            return {"content": [{"type": "text", "text": str(arguments.get("text", ""))}],
                    "isError": False}
        return {"content": [{"type": "text", "text": f"unknown tool {name}"}],
                "isError": True}
    if method == "ping":
        return {}
    return None


def start_fake_mcp_http(*, respond_style: str = "json"):
    """启动 fake HTTP MCP server，返回 ``(server, thread, url)``。"""
    style = "sse" if respond_style == "sse" else "json"

    class _Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        server_version = "FakeMcpHttp/0.1"

        def log_message(self, fmt, *args):  # noqa: A003
            return

        def _read_json(self) -> dict:
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = 0
            raw = self.rfile.read(length) if length > 0 else b""
            try:
                parsed = json.loads(raw.decode("utf-8") or "{}")
            except Exception:  # noqa: BLE001
                return {}
            return parsed if isinstance(parsed, dict) else {}

        def _write(self, status: int, content_type: str, body: bytes) -> None:
            try:
                self.send_response(status)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                self.close_connection = True

        def do_POST(self) -> None:  # noqa: N802
            if self.path.split("?", 1)[0] != _PATH:
                self._write(404, "application/json", b"{}")
                return
            message = self._read_json()
            request_id = message.get("id")
            method = message.get("method")
            if request_id is None:
                # JSON-RPC notification (notifications/initialized) -> 202
                self._write(202, "application/json", b"")
                return
            result = _result_for(str(method), message.get("params"))
            if result is None:
                payload = {"jsonrpc": "2.0", "id": request_id,
                           "error": {"code": -32601, "message": f"unknown method {method}"}}
            else:
                payload = {"jsonrpc": "2.0", "id": request_id, "result": result}
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            if style == "sse":
                frame = b"event: message\ndata: " + data + b"\n\n"
                self._write(200, "text/event-stream", frame)
            else:
                self._write(200, "application/json", data)

        def do_GET(self) -> None:  # noqa: N802
            self._write(405, "application/json", b"{}")

        def do_DELETE(self) -> None:  # noqa: N802
            self._write(200, "application/json", b"{}")

    server = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever,
                              name="fake-mcp-http", daemon=True)
    thread.start()
    host, port = server.server_address[0], server.server_address[1]
    return server, thread, f"http://{host}:{port}{_PATH}"


def stop_fake_mcp_http(server, thread=None) -> None:
    try:
        server.shutdown()
    except Exception:  # noqa: BLE001
        pass
    try:
        server.server_close()
    except Exception:  # noqa: BLE001
        pass
    if thread is not None:
        try:
            thread.join(timeout=3.0)
        except Exception:  # noqa: BLE001
            pass
