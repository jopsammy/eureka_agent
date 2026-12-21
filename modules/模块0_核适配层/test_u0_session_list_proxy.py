# -*- coding: utf-8 -*-
"""f42 7C-1 · `GET /api/session` 会话列表只读代理桥单测（进程内起服 + mock 核）。

被测：`modules/模块0_核适配层/u0_http_bridge.py::_handle_session_list`（add-only）。

覆盖：
1. 正常列表 + 字段映射（id/session_id 双键、title、parent_id/parentID、created_at/updated_at
   epoch-ms；缺失 -> null 不伪造；metadata 不入响应）；
2. 空列表 = 核确认空（200 + sessions=[]，不伪造 next_cursor）；
3. 形状漂移 -> 502；上游 500 -> 503；上游 404（核未实现）-> 501；超时 -> 504；不可达 -> 503；
4. limit 边界（1..1000）+ 有界翻页 + truncated；cursor/state 透传；
5. 路由 add-only 红线（`_ROUTES` 42 条不动，新路由只在 `_BP2_NATIVE_ROUTES`）；
6. 不泄漏（metadata / api_key / base_url）。

红先证：实现前本文件应全红（路由不存在 -> GET /api/session 返回 404）；实现后全绿。

运行（正式执行须经 F40 适配器；本文件亦可直接 `python test_u0_session_list_proxy.py`）。
"""

import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from unittest import mock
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
    """mock prokaryon：`GET /session` 按核方言分页返回 `{sessions, next_cursor}`。"""

    protocol_version = "HTTP/1.1"
    SESSIONS: list[dict] = []
    STATUS_OVERRIDE: Optional[int] = None
    SHAPE_OVERRIDE: Any = None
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
        query = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}
        _MockKernelHandler.calls.append({"method": "GET", "path": self.path, "query": query})
        if path != "/session":
            self._send_json(404, {"code": "EUREKA_SESSION_NOT_FOUND", "message": "mock 404"})
            return
        if _MockKernelHandler.STATUS_OVERRIDE is not None:
            self._send_json(
                _MockKernelHandler.STATUS_OVERRIDE,
                {"code": "MOCK_ERROR", "message": "mock upstream failure"},
            )
            return
        if _MockKernelHandler.SHAPE_OVERRIDE is not None:
            self._send_json(200, _MockKernelHandler.SHAPE_OVERRIDE)
            return
        try:
            limit = int(query.get("limit", "50"))
        except (TypeError, ValueError):
            limit = 50
        if limit < 1 or limit > 200:
            self._send_json(400, {"code": "EUREKA_BAD_REQUEST", "message": "limit 必须在 1..200"})
            return
        rows = sorted(
            _MockKernelHandler.SESSIONS,
            key=lambda r: (-int(r.get("created_at_ms") or 0), str(r.get("session_id") or "")),
        )
        state = query.get("state")
        if state:
            rows = [r for r in rows if str(r.get("state") or "") == state]
        cursor = query.get("cursor")
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except (TypeError, ValueError):
                self._send_json(400, {"code": "EUREKA_BAD_REQUEST", "message": "cursor 非法"})
                return
            rows = [
                r
                for r in rows
                if int(r["created_at_ms"]) < cts
                or (int(r["created_at_ms"]) == cts and str(r["session_id"]) > csid)
            ]
        page = rows[:limit]
        next_cursor = None
        if len(rows) > limit and page:
            last = page[-1]
            next_cursor = "%d:%s" % (int(last["created_at_ms"]), last["session_id"])
        self._send_json(200, {"sessions": page, "next_cursor": next_cursor})


def _start_server(handler_cls: type) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


class _BridgeListCase(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    client: Optional[httpx.Client] = None
    kernel_url = ""
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_transport = kernel.KERNEL_TRANSPORT
        cls.kernel_server = _start_server(_MockKernelHandler)
        cls.kernel_url = "http://127.0.0.1:%d" % cls.kernel_server.server_address[1]
        kernel.KERNEL_BASE_URL = cls.kernel_url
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
        _MockKernelHandler.STATUS_OVERRIDE = None
        _MockKernelHandler.SHAPE_OVERRIDE = None
        _MockKernelHandler.calls.clear()

    def _get(self, path: str) -> httpx.Response:
        return self.client.get(self.bridge_url + path)


class TestSessionListShape(_BridgeListCase):
    def test_ok_and_field_mapping(self) -> None:
        _MockKernelHandler.SESSIONS = [
            _row("ses_b", 2000, title="Beta", parentID="ses_root"),
            _row("ses_a", 1000, title=None, metadata={"api_key": "SECRET-LEAK", "base_url": "x"}),
        ]
        _MockKernelHandler.SESSIONS[1].pop("updated_at_ms", None)
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["source"], "kernel:/session")
        self.assertFalse(data["truncated"])
        self.assertEqual(len(data["sessions"]), 2)
        first = data["sessions"][0]
        self.assertEqual(first["id"], "ses_b")
        self.assertEqual(first["session_id"], "ses_b")
        self.assertEqual(first["title"], "Beta")
        self.assertEqual(first["parent_id"], "ses_root")
        self.assertEqual(first["parentID"], "ses_root")
        self.assertEqual(first["created_at"], 2000)
        self.assertEqual(first["updated_at"], 2001)
        second = data["sessions"][1]
        self.assertIsNone(second["title"])
        self.assertIsNone(second["updated_at"])
        self.assertEqual(second["created_at"], 1000)

    def test_empty_list_is_kernel_confirmed_empty(self) -> None:
        _MockKernelHandler.SESSIONS = []
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(data["sessions"], [])
        self.assertIsNone(data["next_cursor"])
        self.assertFalse(data["truncated"])
        self.assertEqual(data["source"], "kernel:/session")

    def test_shape_drift_is_502(self) -> None:
        _MockKernelHandler.SHAPE_OVERRIDE = {"sessions": "not-a-list"}
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 502, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "BRIDGE_PROTOCOL_MISMATCH")

    def test_upstream_500_is_503(self) -> None:
        _MockKernelHandler.STATUS_OVERRIDE = 500
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 503, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "BRIDGE_UPSTREAM_UNAVAILABLE")

    def test_upstream_404_is_501_not_empty(self) -> None:
        _MockKernelHandler.STATUS_OVERRIDE = 404
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 501, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "BRIDGE_UPSTREAM_UNSUPPORTED")
        self.assertNotEqual(resp.status_code, 200)

    def test_timeout_is_504(self) -> None:
        with mock.patch.object(
            kernel, "_request_json", side_effect=kernel.KernelTimeoutError("mock timeout")
        ):
            resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 504, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "BRIDGE_UPSTREAM_TIMEOUT")

    def test_connection_error_is_503_not_empty(self) -> None:
        with mock.patch.object(
            kernel, "_request_json", side_effect=kernel.KernelConnectionError("核不可达 mock")
        ):
            resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 503, resp.text)
        self.assertEqual(resp.json()["error"]["code"], "BRIDGE_UPSTREAM_UNAVAILABLE")
        self.assertNotIn("sessions", resp.text)


class TestSessionListPaging(_BridgeListCase):
    def _many(self, count: int) -> None:
        _MockKernelHandler.SESSIONS = [
            _row("s%03d" % i, 100000 - i) for i in range(count)
        ]

    def test_limit_bounds(self) -> None:
        self.assertEqual(self._get("/api/session?limit=0").status_code, 400)
        self.assertEqual(self._get("/api/session?limit=1001").status_code, 400)
        self.assertEqual(
            self._get("/api/session?limit=abc").json()["error"]["code"], "EUREKA_BAD_REQUEST"
        )

    def test_default_limit_and_truncated(self) -> None:
        self._many(250)
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(len(data["sessions"]), 200)
        self.assertTrue(data["truncated"])
        self.assertIsNotNone(data["next_cursor"])
        self.assertEqual(len(_MockKernelHandler.calls), 1)
        self.assertEqual(_MockKernelHandler.calls[0]["query"]["limit"], "200")

    def test_bounded_paging_up_to_1000(self) -> None:
        self._many(260)
        resp = self._get("/api/session?limit=250")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(len(data["sessions"]), 250)
        self.assertTrue(data["truncated"])
        self.assertEqual(len(_MockKernelHandler.calls), 2)
        lens = sorted(int(c["query"]["limit"]) for c in _MockKernelHandler.calls)
        self.assertEqual(lens, [50, 200])

    def test_all_rows_no_truncation(self) -> None:
        self._many(250)
        resp = self._get("/api/session?limit=1000")
        self.assertEqual(resp.status_code, 200, resp.text)
        data = resp.json()["data"]
        self.assertEqual(len(data["sessions"]), 250)
        self.assertFalse(data["truncated"])
        self.assertIsNone(data["next_cursor"])

    def test_cursor_and_state_passthrough(self) -> None:
        _MockKernelHandler.SESSIONS = [_row("s1", 1000, state="busy")]
        resp = self._get("/api/session?limit=5&state=busy&cursor=2000:s9")
        self.assertEqual(resp.status_code, 200, resp.text)
        query = _MockKernelHandler.calls[-1]["query"]
        self.assertEqual(query["state"], "busy")
        self.assertEqual(query["cursor"], "2000:s9")
        self.assertEqual(query["limit"], "5")


class TestSessionListRedLines(_BridgeListCase):
    def test_route_addonly(self) -> None:
        routes = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._ROUTES]
        bp2 = [(m, p.pattern, h) for p, m, h in bridge._BridgeHandler._BP2_NATIVE_ROUTES]
        self.assertEqual(len(routes), 42, "_ROUTES 冻结 42 条，不得改动")
        self.assertNotIn(
            (r"^/api/session$", "GET"),
            {(p, m) for m, p, _h in routes},
            "GET /api/session 不得进 _ROUTES",
        )
        self.assertIn(
            (r"^/api/session$", "GET"),
            {(p, m) for m, p, _h in bp2},
            "GET /api/session 必须追加进 _BP2_NATIVE_ROUTES 尾部",
        )

    def test_no_sensitive_leak(self) -> None:
        _MockKernelHandler.SESSIONS = [
            _row("ses_x", 1234, metadata={"api_key": "SECRET-LEAK", "base_url": "http://x"})
        ]
        resp = self._get("/api/session")
        self.assertEqual(resp.status_code, 200, resp.text)
        text = resp.text
        for needle in ("metadata", "SECRET-LEAK", "api_key", "base_url"):
            self.assertNotIn(needle, text, "响应泄漏内部字段: %s" % needle)


if __name__ == "__main__":
    unittest.main(verbosity=2)
