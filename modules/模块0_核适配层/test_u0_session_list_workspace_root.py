# -*- coding: utf-8 -*-
"""W6-A（add-only）· 桥 GET /api/session workspace_root 透传 + 行投影。

覆盖：
1. 传 workspace_root query → 转发核 GET /session 的同名 query；
2. 无该参数 → 不转发 workspace_root（保留旧行为）；空串 → 原样转发；
3. `_session_list_row` add-only 投影顶层 workspace_root（仅非空字符串；缺省/空/null 不伪造）；
4. 既有字段/投影不回归（见 test_u0_session_list_proxy.py 全量）。
"""

import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlsplit

import httpx

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _row(session_id: str, created_ms: int, **extra: Any) -> dict:
    row = {
        "session_id": session_id,
        "state": "idle",
        "agent": "eureka",
        "created_at_ms": int(created_ms),
        "updated_at_ms": int(created_ms) + 1,
        "title": None,
        "parentID": None,
    }
    row.update(extra)
    return row


class _MockKernelHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    SESSIONS: list[dict] = []
    calls: list[dict] = []

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed = urlsplit(self.path or "")
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query, keep_blank_values=True).items()}
        _MockKernelHandler.calls.append({
            "method": "GET", "path": self.path, "query": query,
        })
        if path != "/session":
            self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})
            return
        rows = sorted(
            _MockKernelHandler.SESSIONS,
            key=lambda r: (-int(r.get("created_at_ms") or 0), str(r.get("session_id") or "")),
        )
        try:
            limit = int(query.get("limit") or 50)
        except (TypeError, ValueError):
            limit = 50
        page = rows[:limit]
        self._send_json(200, {"sessions": page, "next_cursor": None})


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _BridgeWorkspaceCase(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    client: Optional[httpx.Client] = None
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls.kernel_server = _start_server(_MockKernelHandler)
        kernel_url = "http://127.0.0.1:%d" % cls.kernel_server.server_address[1]
        kernel.KERNEL_BASE_URL = kernel_url
        kernel.KERNEL_TRANSPORT = None
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = "http://127.0.0.1:%d" % cls.bridge_server.server_address[1]
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if cls.client is not None:
            cls.client.close()
        if cls.bridge_server is not None:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server is not None:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old_base_url
        kernel.KERNEL_TRANSPORT = cls._old_transport

    def setUp(self) -> None:
        _MockKernelHandler.SESSIONS = []
        _MockKernelHandler.calls.clear()

    def _get(self, path: str) -> httpx.Response:
        return self.client.get(self.bridge_url + path)

    def _kernel_session_calls(self) -> list[dict]:
        return [c for c in _MockKernelHandler.calls if urlsplit(c["path"]).path == "/session"]


class TestSessionListWorkspaceRoot(_BridgeWorkspaceCase):
    def test_forwards_workspace_root_and_projects_row(self) -> None:
        _MockKernelHandler.SESSIONS = [
            _row("ses_a", 2000, workspace_root="D:\\Repo\\A"),
            _row("ses_b", 1000),
            _row("ses_c", 500, workspace_root=""),
            _row("ses_d", 400, workspace_root=None),
        ]
        resp = self._get("/api/session?limit=50&workspace_root=D%3A%5CRepo%5CA")
        self.assertEqual(resp.status_code, 200, resp.text)
        calls = self._kernel_session_calls()
        self.assertTrue(calls, "桥应转发核 GET /session")
        self.assertEqual(calls[0]["query"].get("workspace_root"), "D:\\Repo\\A")

        rows = {row["session_id"]: row for row in resp.json()["data"]["sessions"]}
        self.assertEqual(rows["ses_a"]["workspace_root"], "D:\\Repo\\A")
        for sid in ("ses_b", "ses_c", "ses_d"):
            self.assertNotIn("workspace_root", rows[sid], f"{sid} 缺省/空不得伪造")

    def test_no_parameter_does_not_forward_workspace_root(self) -> None:
        _MockKernelHandler.SESSIONS = [
            _row("ses_a", 2000, workspace_root="D:\\Repo\\A"),
        ]
        resp = self._get("/api/session?limit=50")
        self.assertEqual(resp.status_code, 200, resp.text)
        calls = self._kernel_session_calls()
        self.assertTrue(calls)
        self.assertNotIn("workspace_root", calls[0]["query"])
        self.assertNotIn("workspace_root", calls[0]["path"])
        row = resp.json()["data"]["sessions"][0]
        self.assertEqual(row["workspace_root"], "D:\\Repo\\A")

    def test_empty_workspace_root_still_forwarded(self) -> None:
        _MockKernelHandler.SESSIONS = []
        resp = self._get("/api/session?limit=50&workspace_root=")
        self.assertEqual(resp.status_code, 200, resp.text)
        calls = self._kernel_session_calls()
        self.assertTrue(calls)
        self.assertIn("workspace_root", calls[0]["query"])
        self.assertEqual(calls[0]["query"]["workspace_root"], "")


if __name__ == "__main__":
    unittest.main()
