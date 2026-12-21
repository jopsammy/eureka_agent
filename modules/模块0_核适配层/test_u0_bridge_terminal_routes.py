# -*- coding: utf-8 -*-
"""BP-2（F701-a W8）桥 V3 原生语义投影路由自测（契约级 + 红先证 + 器械自检）。

写面：仅本测试文件 + `test_reports/f701a/bp/bp2_20261116/**` 证据；不写产品/public。
装置：本地 ephemeral fake 核（随机端口）+ in-process 桥（随机端口）；不绑定 8770/4096/23390，
      不重启共享桥/核，不 spawn dev。

覆盖（FC-BP-2 切片）：
  - `/api/session/{id}/state`：V2 SessionStateView（五值/terminal/terminal_confirmed/source/stale）
    + 404/503/502/504 语义可区分；compat 归一（不自行计算 confirmed）。
  - `/api/session/active`：{session_ids, observed_at_ms, source}，busy 派生、terminal 消失、
    与旧 `/api/session/status` 同源；无第二集合。
  - `/api/event`：`id:`/`event:`/`data:` 帧；单会话 after_seq/Last-Event-ID；全局流显式
    `global_unsupported`；空洞 -> TX_REPLAY_GAP；live 同 id 去重。
  - `/api/session/{id}/message?after_seq&limit`：核 seq 严格大于/无重复/无漏；空=confirmed-empty；
    超时 != 空；旧数组 additive 补 seq/role（新核单页），旧核/多页回落既有路径。
  - permission 新核未实现 -> 501 EUREKA_CAPABILITY_MISSING fail-closed（无核请求）；
    question reply/reject 由核原生运行时实现（W3）-> 桥转发到核端点 200。
  - `/api/session` 全局列表不在本桥聚合、`/aep/leases` 不暴露；children 为桥按核
    `GET /session` 的 parentID **派生**（GB2 Wave3，非全局透传；详见 test_u0_gb2_endpoints）。

红先证：每个判据先跑反事实断言（期望 AssertionError），GREEN 再正向通过；
器械自检：fake 核确实收到预期请求（记录 method/path/query），不镜像 mock 实现。
"""

import asyncio
import json
import os
import re
import socket
import sys
import threading
import time
import unittest
from unittest import mock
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

_PUBLIC_TERMINAL = os.path.join(
    os.path.dirname(os.path.dirname(_MODULE_ROOT)), "public", "schema", "terminal")
_SCHEMA_CACHE: dict = {}
_OUT_DIR = ""
_REDGREEN: dict = {"green": [], "red": [], "red_results": []}
_WATCHDOG: Optional[threading.Timer] = None


def _iso(ts: int = 1760000000000) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(ts / 1000.0)) + ".000Z"


def _sha_digest(sid: str) -> str:
    import hashlib
    return "sha256:" + hashlib.sha256(sid.encode("utf-8")).hexdigest()


def _empty_terminal(sid: str) -> dict:
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "status": "none",
        "transaction_id": None,
        "terminal_id": None,
        "terminal_event_id": None,
        "reason": None,
        "cause": None,
        "error_code": None,
        "forced": None,
        "accepted_at": None,
        "terminal_at": None,
        "confirmed_at": None,
        "seq": None,
        "fencing_token": None,
        "scope": {
            "kind": "node",
            "digest": _sha_digest(sid),
            "targets_total": 1,
            "confirmed": 0,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": sid, "status": "pending"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": False},
        "integrity": "unverified",
        "confirmed": False,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


def _confirmed_terminal(sid: str) -> dict:
    terminal = _empty_terminal(sid)
    terminal.update({
        "status": "confirmed",
        "transaction_id": "txn_bp2_0001",
        "terminal_id": "term_bp2_0001",
        "terminal_event_id": "evt_term_0001",
        "reason": "interrupted",
        "cause": "user_cancel",
        "forced": True,
        "accepted_at": _iso(1760000000000),
        "terminal_at": _iso(1760000001000),
        "confirmed_at": _iso(1760000002000),
        "seq": 42,
        "fencing_token": 7,
        "scope": {
            "kind": "node",
            "digest": _sha_digest(sid),
            "targets_total": 1,
            "confirmed": 1,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": sid, "status": "confirmed"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": True},
        "integrity": "verified",
        "confirmed": True,
    })
    return terminal


def _state_view(sid: str, state: str, *, active: bool, terminal: Optional[dict] = None,
                terminal_confirmed: bool = False, unavailable_reason: Optional[str] = None) -> dict:
    terminal = terminal or _empty_terminal(sid)
    return {
        "schema_version": "1.0.0",
        "session_id": sid,
        "state_seq": 3,
        "state": state,
        "active": active,
        "active_executor": None,
        "last_event_seq": 7,
        "last_event_id": None,
        "terminal": terminal,
        "terminal_confirmed": terminal_confirmed,
        "accepted_at": terminal.get("accepted_at") if terminal_confirmed else None,
        "confirmed_at": terminal.get("confirmed_at") if terminal_confirmed else None,
        "fencing_token": 2,
        "lease_valid": active,
        "unavailable_reason": unavailable_reason,
        "source": "kernel",
        "stale": False,
        "observed_at": _iso(),
    }


# ---- fake 核（ephemeral；不镜像桥实现，只按核契约供数据） --------------------------


class _FakeKernel(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    captured: list = []
    audit: list = []
    state_body: dict = {}
    state_status: int = 200
    status_body: dict = {}
    status_status: int = 200
    legacy_mode: bool = False
    legacy_messages: list = []
    native_messages: list = []
    native_next_cursor: Optional[str] = None
    native_bad: bool = False
    backlog_rows: list = []
    backlog_delay: float = 0.0
    live_events: list = []
    native_malformed: str = ""
    legacy_absent: bool = False
    sessions: list = []

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _record(self) -> None:
        parsed = urlsplit(self.path)
        item = {
            "method": self.command,
            "path": parsed.path,
            "query": {k: v[0] for k, v in parse_qs(parsed.query).items() if v},
            "headers": {k.lower(): v for k, v in self.headers.items()},
        }
        _FakeKernel.captured.append(item)
        _FakeKernel.audit.append(item)

    def _send_json(self, status: int, payload: Any) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _sse_open(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "close")
        self.end_headers()

    def do_GET(self) -> None:
        self._record()
        parsed = urlsplit(self.path)
        path = parsed.path
        query = {k: v[0] for k, v in parse_qs(parsed.query).items() if v}

        if path == "/api/health":
            # 2026-12-08：strict backend 前置门探针（`_ensure_strict_ready` 要求 2xx）。
            self._send_json(200, {"healthy": True, "ok": True})
            return

        if path == "/event":
            self._sse_open()
            for event in list(_FakeKernel.live_events):
                self.wfile.write(
                    ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
            return

        if path == "/api/event":
            self._sse_open()
            if _FakeKernel.backlog_delay > 0:
                # H1：首帧慢/无帧（> adapter replay idle 0.5s）——服务端未结束且无帧，
                # _tx_replay_raw_events 返回 drained=False（不可判定）。
                time.sleep(float(_FakeKernel.backlog_delay))
                return
            sid = query.get("session_id") or ""
            after = int(query.get("after_seq") or -1)
            tail = str(query.get("tail") or "").strip().lower() in ("1", "true", "yes", "on")
            if tail:
                # 原生 session tail：只下发 live_events（raw durable 形状），不回放 backlog。
                rows = []
                for idx, event in enumerate(list(_FakeKernel.live_events)):
                    if isinstance(event, dict) and "event_id" in event and "aggregate_id" in event:
                        row = dict(event)
                    else:
                        props = dict((event or {}).get("properties") or {})
                        esid = props.get("sessionID") or (event or {}).get("sessionID") or sid
                        row = {
                            "event_id": (event or {}).get("id") or f"evt_live_{idx}",
                            "aggregate_id": esid,
                            "seq": int(props.get("seq", idx) or 0),
                            "type": (event or {}).get("type"),
                            "data": props,
                            "durable": True,
                        }
                    if sid and row.get("aggregate_id") not in (sid, None):
                        continue
                    rows.append(row)
                for row in rows:
                    frame = (
                        f"id: {row['event_id']}\n"
                        f"event: {row['type']}\n"
                        f"data: {json.dumps(row, ensure_ascii=False)}\n\n"
                    )
                    self.wfile.write(frame.encode("utf-8"))
                self.wfile.flush()
                return
            for row in list(_FakeKernel.backlog_rows):
                if sid and row.get("aggregate_id") not in (sid, None):
                    continue
                if int(row.get("seq", -1)) <= after:
                    continue
                frame = (
                    f"id: {row['event_id']}\n"
                    f"event: {row['type']}\n"
                    f"data: {json.dumps(row, ensure_ascii=False)}\n\n"
                )
                self.wfile.write(frame.encode("utf-8"))
            self.wfile.flush()
            return

        if path == "/session/status":
            self._send_json(_FakeKernel.status_status, _FakeKernel.status_body)
            return

        if path == "/session":
            # prokaryon `GET /session` 方言：{"sessions":[...], "next_cursor":...}。
            # 供 children 派生（桥侧按 parentID 归约）；其他用例不触发本分支。
            self._send_json(200, {"sessions": list(_FakeKernel.sessions),
                                  "next_cursor": None})
            return

        match = re.match(r"^/session/([^/]+)/state$", path)
        if match:
            self._send_json(_FakeKernel.state_status, _FakeKernel.state_body)
            return

        match = re.match(r"^/session/([^/]+)/message$", path)
        if match:
            sid = match.group(1)
            if _FakeKernel.legacy_mode:
                # 旧核：/session/{id}/message 返回数组（adapter 非 strict 投影路径）。
                self._send_json(200, _FakeKernel.legacy_messages)
                return
            after = int(query.get("after_seq") or -1)
            limit = int(query.get("limit") or 50)
            rows = [row for row in _FakeKernel.native_messages
                    if int(row.get("seq", -1)) > after]
            page = rows[:limit]
            if _FakeKernel.native_bad and page:
                page[0] = dict(page[0], seq=after)  # 违反严格大于（供 502 用例）
            if _FakeKernel.native_malformed == "non_dict":
                page = [*page, "bad-entry"]  # S1：畸形条目（不得投影成空）
            next_cursor = str(page[-1]["seq"]) if len(rows) > limit and page else None
            if _FakeKernel.native_next_cursor is not None and len(rows) > limit:
                next_cursor = _FakeKernel.native_next_cursor
            self._send_json(200, {
                "session_id": sid,
                "messages": page,
                "next_cursor": next_cursor,
            })
            return

        if re.match(r"^/api/session/([^/]+)/message$", path):
            if _FakeKernel.legacy_absent:
                self._send_json(404, {"error": "fake kernel 404"})
                return
            self._send_json(200, {"data": []})
            return

        match = re.match(r"^/session/([^/]+)$", path)
        if match:
            self._send_json(200, {"id": match.group(1)})
            return

        self._send_json(404, {"error": "fake kernel 404"})

    def do_POST(self) -> None:
        self._record()
        # 消费请求体：否则 keep-alive 连接上的残留字节会被下一请求误读为请求行
        # （W3 question reply 转发带 body 后暴露）。
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        if length > 0:
            self.rfile.read(length)
        path = urlsplit(self.path).path
        if re.match(r"^/(permission|question)/[^/]+/(reply|reject)$", path):
            self._send_json(200, True)
            return
        # 2026-12-08：prokaryon strict 下桥改投 session-scoped question 端点（registry 在 shard）。
        if re.match(r"^/session/[^/]+/question/[^/]+/(reply|reject)$", path):
            self._send_json(200, True)
            return
        self._send_json(404, {"error": "fake kernel 404"})


# ---- 测试基类 ---------------------------------------------------------------------


class TestBridgeNativeRoutes(unittest.TestCase):
    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    kernel_url = ""
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        cls._old = {
            "KERNEL_BASE_URL": kernel.KERNEL_BASE_URL,
            "KERNEL_TRANSPORT": kernel.KERNEL_TRANSPORT,
            "RECONNECT_BASE_DELAY": kernel.RECONNECT_BASE_DELAY,
            "MAX_RECONNECT_ATTEMPTS": kernel.MAX_RECONNECT_ATTEMPTS,
        }
        cls.kernel_server = ThreadingHTTPServer(("127.0.0.1", 0), _FakeKernel)
        cls.kernel_server.daemon_threads = True
        threading.Thread(target=cls.kernel_server.serve_forever, daemon=True).start()
        cls.kernel_url = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_BASE_URL = cls.kernel_url
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        kernel.MAX_RECONNECT_ATTEMPTS = 1
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        cls.bridge_server._native_pump = None  # 单会话重放/路由套件与共享 terminal 泵隔离
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        if getattr(cls, "client", None):
            cls.client.close()
        if cls.bridge_server:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old["KERNEL_BASE_URL"]
        kernel.KERNEL_TRANSPORT = cls._old["KERNEL_TRANSPORT"]
        kernel.RECONNECT_BASE_DELAY = cls._old["RECONNECT_BASE_DELAY"]
        kernel.MAX_RECONNECT_ATTEMPTS = cls._old["MAX_RECONNECT_ATTEMPTS"]

    def setUp(self) -> None:
        _FakeKernel.captured.clear()
        _FakeKernel.state_body = {}
        _FakeKernel.state_status = 200
        _FakeKernel.status_body = {}
        _FakeKernel.status_status = 200
        _FakeKernel.legacy_mode = False
        _FakeKernel.legacy_messages = []
        _FakeKernel.native_messages = []
        _FakeKernel.native_next_cursor = None
        _FakeKernel.native_bad = False
        _FakeKernel.backlog_rows = []
        _FakeKernel.backlog_delay = 0.0
        _FakeKernel.live_events = []
        _FakeKernel.native_malformed = ""
        _FakeKernel.legacy_absent = False
        _FakeKernel.sessions = []
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is not None:
            coalescer.clear()
        bridge._message_cache.clear()

    # ---- 证据/红先证小工具 -----------------------------------------------------

    def _green(self, label: str) -> None:
        _REDGREEN["green"].append(label)

    def _red(self, label: str, fn: Any) -> None:
        try:
            fn()
        except AssertionError:
            _REDGREEN["red"].append(label)
            _REDGREEN["red_results"].append(
                {"label": label, "raised_assertion_error": True})
            return
        _REDGREEN["red_results"].append(
            {"label": label, "raised_assertion_error": False})
        raise AssertionError(f"RED 反事实未触发（判据可能恒真）: {label}")

    def _paths(self, method: str = "GET") -> list:
        return [item["path"] for item in _FakeKernel.captured if item["method"] == method]

    def _request_count(self, path: str, method: str = "GET") -> int:
        return sum(1 for item in _FakeKernel.captured
                   if item["method"] == method and item["path"] == path)

    def _validate_state_schema(self, payload: dict) -> None:
        try:
            import jsonschema
        except ImportError:  # pragma: no cover —— 契约测试环境应有 jsonschema
            self.skipTest("jsonschema 不可用")
        if not _SCHEMA_CACHE:
            with open(os.path.join(_PUBLIC_TERMINAL, "session_state_view.schema.json"),
                      encoding="utf-8") as handle:
                _SCHEMA_CACHE["state"] = json.load(handle)
            with open(os.path.join(_PUBLIC_TERMINAL, "terminal_view.schema.json"),
                      encoding="utf-8") as handle:
                _SCHEMA_CACHE["terminal"] = json.load(handle)
        store = {
            "urn:eureka:terminal:session-state-view:1.0.0": _SCHEMA_CACHE["state"],
            "urn:eureka:terminal:terminal-view:1.0.0": _SCHEMA_CACHE["terminal"],
        }
        resolver = jsonschema.RefResolver.from_schema(_SCHEMA_CACHE["state"], store=store)
        jsonschema.Draft7Validator(_SCHEMA_CACHE["state"], resolver=resolver).validate(payload)

    # ---- /state ---------------------------------------------------------------

    def test_green_state_running_compat_normalized(self) -> None:
        _FakeKernel.state_body = {
            "session_id": "ses_x",
            "state": "busy",
            "version": 3,
            "seq": 7,
            "fencing_token": 2,
            "executor_shard_id": "shard-1",
            "executor_pid": 1234,
            "active_message_id": "msg_1",
            "terminal_reason": None,
            "terminal_event_id": None,
            "updated_at_ms": 1760000000000,
            "title": "t",
            "parentID": None,
        }
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(200, response.status_code, response.text)
        view = response.json()["data"]
        self.assertEqual("running", view["state"])
        self.assertTrue(view["active"])
        self.assertFalse(view["terminal_confirmed"])
        self.assertEqual("none", view["terminal"]["status"])
        self.assertFalse(view["terminal"]["confirmed"])
        self.assertEqual("kernel", view["source"])
        self.assertFalse(view["stale"])
        self.assertTrue(view["observed_at"])
        self._validate_state_schema(view)
        self.assertEqual(1, self._request_count("/session/ses_x/state"))
        self._green("state_running_compat_normalized")

    def test_green_state_native_five_values(self) -> None:
        cases = [
            ("idle", False, False, None),
            ("running", False, True, None),
            ("stopping", False, True, None),
        ]
        for state, term_confirmed, active, reason in cases:
            _FakeKernel.state_body = _state_view(
                "ses_x", state, active=active, terminal_confirmed=term_confirmed,
                unavailable_reason=reason)
            response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
            self.assertEqual(200, response.status_code, response.text)
            view = response.json()["data"]
            self.assertEqual(state, view["state"])
            self._validate_state_schema(view)
        terminal = _confirmed_terminal("ses_x")
        _FakeKernel.state_body = _state_view(
            "ses_x", "terminal", active=False, terminal=terminal, terminal_confirmed=True)
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(200, response.status_code, response.text)
        view = response.json()["data"]
        self.assertEqual("terminal", view["state"])
        self.assertTrue(view["terminal_confirmed"])
        self.assertEqual("confirmed", view["terminal"]["status"])
        self._validate_state_schema(view)
        _FakeKernel.state_body = _state_view(
            "ses_x", "unavailable", active=False, terminal_confirmed=False,
            unavailable_reason="kernel_not_ready")
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(200, response.status_code, response.text)
        view = response.json()["data"]
        self.assertEqual("unavailable", view["state"])
        self.assertEqual("kernel_not_ready", view["unavailable_reason"])
        self._validate_state_schema(view)
        self._green("state_native_five_values")

    def test_green_state_404_503_502_504_distinct(self) -> None:
        _FakeKernel.state_status = 404
        response = self.client.get(f"{self.bridge_url}/api/session/ses_missing/state")
        self.assertEqual(404, response.status_code, response.text)
        self.assertEqual("EUREKA_SESSION_NOT_FOUND", response.json()["error"]["code"])

        _FakeKernel.state_status = 200
        _FakeKernel.state_body = {"state": "weird", "version": 1, "seq": 1, "fencing_token": 1}
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(503, response.status_code, response.text)
        body = response.json()["error"]
        self.assertEqual("EUREKA_NOT_READY", body["code"])
        self.assertEqual("TX_UNAVAILABLE", body["tx_code"])

        async def _bad_view(_sid: str) -> dict:
            return {"state": "idle"}

        with mock.patch.object(kernel, "fetch_session_state", new=_bad_view):
            response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(502, response.status_code, response.text)
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])

        async def _timeout(_sid: str) -> dict:
            raise kernel.KernelTimeoutError("state timeout")

        with mock.patch.object(kernel, "fetch_session_state", new=_timeout):
            response = self.client.get(f"{self.bridge_url}/api/session/ses_x/state")
        self.assertEqual(504, response.status_code, response.text)
        self.assertEqual("BRIDGE_UPSTREAM_TIMEOUT", response.json()["error"]["code"])
        self._green("state_404_503_502_504_distinct")

    def test_red_state_404_is_not_200(self) -> None:
        _FakeKernel.state_status = 404
        response = self.client.get(f"{self.bridge_url}/api/session/ses_missing/state")
        self._red("state_404_is_not_200", lambda: self.assertEqual(200, response.status_code))

    # ---- /active --------------------------------------------------------------

    def test_green_active_busy_only_and_legacy_same_source(self) -> None:
        _FakeKernel.status_body = {
            "ses_busy": {"type": "busy"},
            "ses_idle": {"type": "idle"},
            "ses_terminal": {"type": "idle"},  # 核 status 将 terminal 归 idle
        }
        legacy = self.client.get(f"{self.bridge_url}/api/session/status")
        self.assertEqual(200, legacy.status_code, legacy.text)
        active = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(200, active.status_code, active.text)
        data = active.json()["data"]
        self.assertEqual(["ses_busy"], data["session_ids"])
        self.assertEqual("kernel", data["source"])
        self.assertFalse(data["stale"])
        self.assertIsInstance(data["observed_at_ms"], int)
        self.assertEqual(["ses_busy"], legacy.json()["data"])
        self.assertGreaterEqual(self._request_count("/session/status"), 1)
        # 同源：两次响应一致；coalescer 可复用同一核读取（不是第二集合）
        self.assertEqual(data["session_ids"], legacy.json()["data"])
        self._green("active_busy_only_and_legacy_same_source")

    def test_green_active_error_maps_503_504_502(self) -> None:
        async def _conn() -> list:
            raise kernel.KernelConnectionError("down")

        async def _timeout() -> list:
            raise kernel.KernelTimeoutError("timeout")

        async def _shape() -> list:
            raise kernel.KernelShapeError("shape drift")

        with mock.patch.object(bridge, "fetch_busy_session_ids", new=_conn):
            response = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(503, response.status_code, response.text)
        self.assertEqual("BRIDGE_UPSTREAM_UNAVAILABLE", response.json()["error"]["code"])

        with mock.patch.object(bridge, "fetch_busy_session_ids", new=_timeout):
            response = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(504, response.status_code, response.text)
        self.assertEqual("BRIDGE_UPSTREAM_TIMEOUT", response.json()["error"]["code"])

        with mock.patch.object(bridge, "fetch_busy_session_ids", new=_shape):
            response = self.client.get(f"{self.bridge_url}/api/session/active")
        self.assertEqual(502, response.status_code, response.text)
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])
        self._green("active_error_maps_503_504_502")

    def test_red_active_must_not_include_terminal(self) -> None:
        _FakeKernel.status_body = {
            "ses_busy": {"type": "busy"},
            "ses_terminal": {"type": "idle"},
        }
        response = self.client.get(f"{self.bridge_url}/api/session/active")
        data = response.json()["data"]
        self._red("active_must_not_include_terminal",
                  lambda: self.assertIn("ses_terminal", data["session_ids"]))

    # ---- /message -------------------------------------------------------------

    def _native_rows(self) -> list:
        return [
            {
                "message_id": f"msg_{seq}",
                "role": "assistant" if seq % 2 else "user",
                "seq": seq,
                "created_at_ms": 1760000000000 + seq,
                "parts": [{"part_id": f"part_{seq}", "seq": seq, "type": "text",
                           "data": {"text": f"m{seq}"}}],
            }
            for seq in range(6)
        ]

    def test_green_message_after_seq_strict_and_empty(self) -> None:
        _FakeKernel.native_messages = self._native_rows()
        response = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message?after_seq=2&limit=2")
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()["data"]
        self.assertEqual("ses_x", data["session_id"])
        self.assertEqual([3, 4], [item["seq"] for item in data["messages"]])
        self.assertEqual("4", data["next_cursor"])
        self.assertTrue(all(item["seq"] > 2 for item in data["messages"]))
        self.assertEqual({3, 4},
                         {item["seq"] for item in data["messages"]})
        captured = [item for item in _FakeKernel.captured
                    if item["path"] == "/session/ses_x/message"]
        self.assertTrue(captured)
        self.assertEqual("2", captured[-1]["query"].get("after_seq"))
        self.assertEqual("2", captured[-1]["query"].get("limit"))

        response = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message?after_seq=-1&limit=1")
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual([0], [item["seq"] for item in response.json()["data"]["messages"]])
        self.assertEqual("0", response.json()["data"]["next_cursor"])

        _FakeKernel.native_messages = []
        response = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message?after_seq=5&limit=2")
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()["data"]
        self.assertEqual([], data["messages"])
        self.assertIsNone(data["next_cursor"])
        self.assertTrue(data["confirmed_empty"])
        self._green("message_after_seq_strict_and_empty")

    def test_green_message_timeout_not_empty_and_bad_seq_502(self) -> None:
        async def _timeout(*_args: Any, **_kwargs: Any) -> Any:
            raise kernel.KernelTimeoutError("message timeout")

        with mock.patch.object(kernel, "_request_json", new=_timeout):
            response = self.client.get(
                f"{self.bridge_url}/api/session/ses_x/message?after_seq=0&limit=2")
        self.assertEqual(504, response.status_code, response.text)
        self.assertEqual("BRIDGE_UPSTREAM_TIMEOUT", response.json()["error"]["code"])

        _FakeKernel.native_messages = self._native_rows()
        _FakeKernel.native_bad = True
        response = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message?after_seq=2&limit=2")
        self.assertEqual(502, response.status_code, response.text)
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])
        self._green("message_timeout_not_empty_and_bad_seq_502")

    def test_green_message_compat_array_seq_role_additive(self) -> None:
        _FakeKernel.native_messages = self._native_rows()
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        self.assertTrue(items)
        self.assertTrue(all("seq" in item and "role" in item for item in items))
        self.assertEqual(sorted((item["seq"] for item in items), reverse=True),
                         [item["seq"] for item in items])
        self._green("message_compat_array_seq_role_additive")

    def test_green_message_legacy_core_fallback_unchanged(self) -> None:
        _FakeKernel.legacy_mode = True
        _FakeKernel.legacy_messages = [
            {"info": {"id": "msg_a", "type": "user", "text": "hi",
                      "time": {"created": 1760000000000}}, "parts": []},
            {"info": {"id": "msg_b", "type": "assistant",
                      "content": [{"type": "text", "text": "hello"}],
                      "time": {"created": 1760000001000}}, "parts": []},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        items = response.json()["data"]
        self.assertEqual(2, len(items))
        self.assertEqual({"id", "type", "time"}, set(items[0]) & {"id", "type", "time"})
        self._green("message_legacy_core_fallback_unchanged")

    def test_red_message_must_not_return_seq_at_or_below_after(self) -> None:
        _FakeKernel.native_messages = self._native_rows()
        response = self.client.get(
            f"{self.bridge_url}/api/session/ses_x/message?after_seq=2&limit=2")
        seqs = [item["seq"] for item in response.json()["data"]["messages"]]
        self._red("message_must_not_return_seq_at_or_below_after",
                  lambda: self.assertIn(2, seqs))

    def test_green_message_native_empty_not_short_circuited(self) -> None:
        # S1：新核原生空（dict messages=[]）不得短路 D-T9B-1；当前核无 legacy 第二源，
        # _verify_history_confirmed_empty 无法双源确证 -> fail-closed 502，不冒充 200-empty。
        _FakeKernel.native_messages = []
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertNotEqual(200, response.status_code, response.text)
        self.assertEqual(502, response.status_code, response.text)
        self.assertNotIn("data", response.json(), "不得返回 200 空数组冒充 confirmed-empty")
        self._green("message_native_empty_not_short_circuited")

    def test_red_message_native_empty_must_not_be_200_empty(self) -> None:
        _FakeKernel.native_messages = []
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self._red("message_native_empty_must_not_be_200_empty",
                  lambda: self.assertEqual(200, response.status_code))

    def test_green_message_malformed_entry_502_not_empty(self) -> None:
        # S1：畸形条目不得静默 skip 后投影成空。
        _FakeKernel.native_messages = self._native_rows()
        _FakeKernel.native_malformed = "non_dict"
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(502, response.status_code, response.text)
        self.assertEqual("BRIDGE_PROTOCOL_MISMATCH", response.json()["error"]["code"])
        self._green("message_malformed_entry_502_not_empty")

    def test_red_message_malformed_entry_must_not_be_200(self) -> None:
        _FakeKernel.native_messages = self._native_rows()
        _FakeKernel.native_malformed = "non_dict"
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self._red("message_malformed_entry_must_not_be_200",
                  lambda: self.assertEqual(200, response.status_code))

    def test_green_message_old_core_empty_confirmed_empty(self) -> None:
        # 旧核数组空 + legacy data 空 = D-T9B-1 双源确证 -> 200 空（既有语义）。
        _FakeKernel.legacy_mode = True
        _FakeKernel.legacy_messages = []
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual([], response.json()["data"])
        self._green("message_old_core_empty_confirmed_empty")

    def test_green_message_new_core_empty_with_no_legacy_source_502(self) -> None:
        # 新核原生空 + 无 legacy 端点（404） -> 双源确证失败 -> 502（不得 200 空）。
        _FakeKernel.native_messages = []
        _FakeKernel.legacy_absent = True
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/message")
        self.assertEqual(502, response.status_code, response.text)
        self._green("message_new_core_empty_with_no_legacy_source_502")

    # ---- /api/event -----------------------------------------------------------

    def _row(self, seq: int, event_type: str = "part.text") -> dict:
        return {
            "event_id": f"evt_{seq}",
            "aggregate_id": "ses_x",
            "seq": seq,
            "type": event_type,
            "data": {"sessionID": "ses_x", "seq": seq},
            "durable": True,
            "causation_id": None,
            "correlation_id": None,
            "fencing_token": 3,
            "schema_version": 1,
            "appended_at_ms": 1760000000000 + seq,
        }

    def test_green_sse_single_session_replay_frames(self) -> None:
        _FakeKernel.backlog_rows = [self._row(0), self._row(1), self._row(2)]
        _FakeKernel.live_events = [
            {"id": "evt_2", "type": "part.text",
             "properties": {"sessionID": "ses_x", "seq": 2}},
            {"id": "evt_3", "type": "session.terminal",
             "properties": {"sessionID": "ses_x", "seq": 3}},
            {"id": "evt_other", "type": "part.text",
             "properties": {"sessionID": "ses_other", "delta": "leak"}},
        ]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        text = response.text
        self.assertNotIn("evt_0", text)
        self.assertIn("id: evt_1", text)
        self.assertIn("id: evt_2", text)
        self.assertIn("event: part.text", text)
        self.assertIn("data: ", text)
        self.assertEqual(1, text.count("id: evt_2"), "live/replay 同 id 必须去重")
        self.assertIn("id: evt_3", text)
        self.assertNotIn("evt_other", text, "单会话流不得泄漏他会话事件")
        self.assertIn("bridge.upstream_eof", text)
        self.assertGreaterEqual(self._request_count("/api/event"), 1)
        # R2：live 段已切原生 session tail；不再打开 legacy /event compat-full。
        self.assertEqual(0, self._request_count("/event"))
        self._green("sse_single_session_replay_frames")

    def test_green_sse_last_event_id_and_gap(self) -> None:
        _FakeKernel.backlog_rows = [self._row(0), self._row(1), self._row(2)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x",
            headers={"Last-Event-ID": "evt_1"}, timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        text = response.text
        self.assertNotIn("evt_0", text)
        self.assertNotIn("id: evt_1", text)
        self.assertIn("id: evt_2", text)

        _FakeKernel.backlog_rows = [self._row(0), self._row(2)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self.assertEqual(409, response.status_code, response.text[:500])
        data = response.json()["error"]
        self.assertEqual("TX_REPLAY_GAP", data["code"])

        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x",
            headers={"Last-Event-ID": "evt_unknown"}, timeout=5.0)
        self.assertEqual(400, response.status_code, response.text[:500])
        self._green("sse_last_event_id_and_gap")

    def test_green_sse_no_frames_not_drained_503(self) -> None:
        # H1：首帧慢/无帧且流未结束（adapter idle 0.5s 超时）-> drained=False；
        # 不得 200 空重放，必须显式 fail-closed（与 adapter 同口径 TX_UNAVAILABLE）。
        _FakeKernel.backlog_rows = []
        _FakeKernel.backlog_delay = 0.65
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self.assertEqual(503, response.status_code, response.text[:500])
        body = response.json()["error"]
        self.assertEqual("EUREKA_NOT_READY", body["code"])
        self.assertEqual("TX_UNAVAILABLE", body["tx_code"])
        self._green("sse_no_frames_not_drained_503")

    def test_red_sse_no_frames_not_drained_must_not_be_200_empty(self) -> None:
        _FakeKernel.backlog_rows = []
        _FakeKernel.backlog_delay = 0.65
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self._red("sse_no_frames_not_drained_must_not_be_200_empty",
                  lambda: self.assertEqual(200, response.status_code))

    def test_green_sse_confirmed_empty_backlog_ok(self) -> None:
        # 对照（H1）：无帧但核流干净 EOF（drained=True）= 确认空 backlog，允许 200。
        _FakeKernel.backlog_rows = []
        _FakeKernel.backlog_delay = 0.0
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        self.assertIn("bridge.upstream_eof", response.text)
        self._green("sse_confirmed_empty_backlog_ok")

    def test_green_sse_duplicate_seq_409(self) -> None:
        # S2：同一会话重复 seq = 契约违规，必须 409（不得 continue 静默吞）。
        _FakeKernel.backlog_rows = [self._row(1), self._row(1)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self.assertEqual(409, response.status_code, response.text[:500])
        body = response.json()["error"]
        self.assertEqual("TX_REPLAY_GAP", body["code"])
        self.assertIn("重复", body["message"])
        self._green("sse_duplicate_seq_409")

    def test_red_sse_duplicate_seq_must_not_be_200(self) -> None:
        _FakeKernel.backlog_rows = [self._row(1), self._row(1)]
        response = self.client.get(
            f"{self.bridge_url}/api/event?session_id=ses_x&after_seq=0", timeout=5.0)
        self._red("sse_duplicate_seq_must_not_be_200",
                  lambda: self.assertEqual(200, response.status_code))

    def test_green_sse_global_last_event_id_supported(self) -> None:
        # 返修轮 R1：全局下游携带 Last-Event-ID 走原生 /api/event 锚点续接（不再 501）。
        _FakeKernel.backlog_rows = []
        response = self.client.get(
            f"{self.bridge_url}/api/event", headers={"Last-Event-ID": "evt_1"}, timeout=5.0)
        self.assertEqual(200, response.status_code, response.text[:500])
        self.assertEqual(0, self._request_count("/event"))
        self.assertGreaterEqual(self._request_count("/api/event"), 1)
        self._green("sse_global_last_event_id_supported")

    def test_red_sse_global_replay_no_longer_501(self) -> None:
        _FakeKernel.backlog_rows = []
        response = self.client.get(
            f"{self.bridge_url}/api/event", headers={"Last-Event-ID": "evt_1"}, timeout=5.0)
        # 反事实（旧契约）：不再返回 501；断言旧 501 会失败 → RED 判据非恒真。
        self._red("sse_global_replay_no_longer_501",
                  lambda: self.assertEqual(501, response.status_code))

    # ---- permission 501 / question 原生转发（W3） ---------------------------

    def test_green_permission_501_fail_closed(self) -> None:
        with mock.patch.object(kernel, "_is_strict_backend", return_value=True):
            perm = self.client.post(
                f"{self.bridge_url}/api/session/ses_x/permission/per_1/reply",
                json={"reply": "once"})
            self.assertEqual(501, perm.status_code, perm.text)
            self.assertEqual("EUREKA_CAPABILITY_MISSING", perm.json()["error"]["code"])
        self.assertEqual(0, sum(1 for item in _FakeKernel.captured
                                if item["method"] == "POST"))
        self._green("permission_501_fail_closed")

    def test_green_question_reply_reject_forwarded_to_kernel(self) -> None:
        # W3：question 不再 501；桥转发到核 `/question/:rid/{reply,reject}`。
        quest = self.client.post(
            f"{self.bridge_url}/api/session/ses_x/question/que_1/reply",
            json={"answers": [["yes"]]})
        self.assertEqual(200, quest.status_code, quest.text)
        reject = self.client.post(
            f"{self.bridge_url}/api/session/ses_x/question/que_2/reject", json={})
        self.assertEqual(200, reject.status_code, reject.text)
        paths = [item["path"] for item in _FakeKernel.captured if item["method"] == "POST"]
        self.assertIn("/question/que_1/reply", paths)
        self.assertIn("/question/que_2/reject", paths)
        self._green("question_reply_reject_forwarded_to_kernel")

    def test_green_question_strict_backend_session_scoped_forwarding(self) -> None:
        """桥级 strict=True：prokaryon 必须改投 session-scoped，legacy 路径计数为 0。

        严格路径注入 = `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=<fake>`，
        走真实 strict 前置门（`/api/health` 2xx）与实际请求分派，不 patch 产品分支。

        非恒真：若桥未按 backend 分支（仍全局寻址），strict=True 下只会打
        `/question/<rid>/reply`，session-scoped 断言失败；同用例再以 strict=False 对照，
        断言仍打 legacy 路径（两分支互斥、双向断言，判据不恒真）。
        """
        kernel._BACKEND_HEALTH.clear()
        with mock.patch.dict(os.environ, {"EUREKA_KERNEL_BACKEND": "prokaryon",
                                          "EUREKA_KERNEL_BASE_URL": self.kernel_url}):
            reply = self.client.post(
                f"{self.bridge_url}/api/session/ses_x/question/que_s1/reply",
                json={"answers": [["yes"]]})
            self.assertEqual(200, reply.status_code, reply.text)
            reject = self.client.post(
                f"{self.bridge_url}/api/session/ses_x/question/que_s2/reject", json={})
            self.assertEqual(200, reject.status_code, reject.text)
        strict_paths = [item["path"] for item in _FakeKernel.captured
                        if item["method"] == "POST"]
        self.assertIn("/session/ses_x/question/que_s1/reply", strict_paths, strict_paths)
        self.assertIn("/session/ses_x/question/que_s2/reject", strict_paths, strict_paths)
        # 反事实：strict 下不得再打 legacy 非 session 端点。
        self.assertEqual(0, self._request_count("/question/que_s1/reply", "POST"))
        self.assertEqual(0, self._request_count("/question/que_s2/reject", "POST"))

        # 对照：strict=False（legacy）仍打非 session 路径（不回归）。
        _FakeKernel.captured.clear()
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("EUREKA_KERNEL_BACKEND", None)
            os.environ.pop("EUREKA_KERNEL_BASE_URL", None)
            legacy = self.client.post(
                f"{self.bridge_url}/api/session/ses_x/question/que_l1/reply",
                json={"answers": [["yes"]]})
            self.assertEqual(200, legacy.status_code, legacy.text)
        legacy_paths = [item["path"] for item in _FakeKernel.captured
                        if item["method"] == "POST"]
        self.assertIn("/question/que_l1/reply", legacy_paths, legacy_paths)
        self.assertNotIn("/session/ses_x/question/que_l1/reply", legacy_paths)
        self._green("question_strict_backend_session_scoped_forwarding")

    def test_red_permission_must_not_fake_success(self) -> None:
        with mock.patch.object(kernel, "_is_strict_backend", return_value=True):
            response = self.client.post(
                f"{self.bridge_url}/api/session/ses_x/permission/per_1/reply",
                json={"reply": "once"})
        self._red("permission_must_not_fake_success",
                  lambda: self.assertEqual(200, response.status_code))

    # ---- list/AEP 不越界；children 为按 parentID 派生 --------------------------

    def test_green_no_bridge_aggregation_or_aep(self) -> None:
        # BLOCK-2（2026-11-26 复核）：产品行为正确——`/api/session` 全局列表不在本桥
        # 聚合（无 GET 路由，404）、`/aep/leases` 不暴露（404）；二者均不得触发核对
        # `/session` 的枚举。children 是 GB2 Wave3 的**按 parentID 派生**路由（本桥
        # 有意提供，见 test_u0_gb2_endpoints::TestGb2Children），属合法功能而非
        # 「全局聚合」，故不纳入本「不聚合/不暴露」判据；否则会把 children 枚举
        # 误计为全局 `/session` 透传（原断言 `_request_count("/session")==0` 曾因此误红）。
        for path in ("/api/session", "/aep/leases"):
            response = self.client.get(f"{self.bridge_url}{path}")
            self.assertEqual(404, response.status_code, f"{path}: {response.text}")
        self.assertEqual(0, self._request_count("/session"))
        self.assertEqual(0, self._request_count("/aep/leases"))
        self._green("no_bridge_aggregation_or_aep")

    def test_red_list_children_must_not_be_bridge_aggregated(self) -> None:
        # BLOCK-2 复核后重定义反事实：children 派生**必须按 parentID 归约**，不得把核
        # 全量会话当 children 透传。若归约的 parentID 过滤被移除，非子会话 `ses_other`
        # 会泄漏进 children，下面的 assertIn 将不再抛错 → RED 反事实失效（非恒真）。
        _FakeKernel.sessions = [
            {"session_id": "ses_x", "parentID": None, "agent": "eureka"},
            {"session_id": "ses_x_child", "parentID": "ses_x", "agent": "eureka"},
            {"session_id": "ses_other", "parentID": "ses_zzz", "agent": "eureka"},
        ]
        response = self.client.get(f"{self.bridge_url}/api/session/ses_x/children")
        self.assertEqual(200, response.status_code, response.text)
        data = response.json().get("data") or {}
        child_ids = {c.get("session_id") for c in (data.get("children") or [])}
        self.assertEqual({"ses_x_child"}, child_ids)
        self.assertGreaterEqual(self._request_count("/session"), 1)
        self._red("list_children_must_not_leak_non_child_sessions",
                  lambda: self.assertIn("ses_other", child_ids))


# ---- 证据落盘 ---------------------------------------------------------------


def _parse_out_arg() -> None:
    global _OUT_DIR
    argv = sys.argv[1:]
    kept: list = []
    index = 0
    while index < len(argv):
        if argv[index] == "--out" and index + 1 < len(argv):
            _OUT_DIR = argv[index + 1]
            index += 2
            continue
        kept.append(argv[index])
        index += 1
    sys.argv = [sys.argv[0]] + kept


def setUpModule() -> None:
    global _WATCHDOG
    _parse_out_arg()
    # 代码级整轮墙（failsafe）：F40 亦设 120s case 墙；此处防装置自锁（§4.13 v46）。
    _WATCHDOG = threading.Timer(110.0, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def tearDownModule() -> None:
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
    if not _OUT_DIR:
        return
    os.makedirs(_OUT_DIR, exist_ok=True)
    payload = {
        "green_count": len(_REDGREEN["green"]),
        "red_count": len(_REDGREEN["red"]),
        "green": list(_REDGREEN["green"]),
        "red": list(_REDGREEN["red"]),
        "red_results": list(_REDGREEN["red_results"]),
        # S5：逐条断言（每条 RED 必须实际抛 AssertionError），不是 len(red)>0。
        "red_non_tautological": bool(_REDGREEN["red_results"]) and all(
            item["raised_assertion_error"] for item in _REDGREEN["red_results"]),
        "fake_kernel_requests": list(_FakeKernel.audit),
        "instrument_self_check": {
            "state_request_seen": any(item["path"].endswith("/state")
                                      for item in _FakeKernel.audit),
            "status_request_seen": any(item["path"] == "/session/status"
                                       for item in _FakeKernel.audit),
            "native_message_request_seen": any(item["path"].endswith("/message")
                                               for item in _FakeKernel.audit),
            "event_backlog_seen": any(item["path"] == "/api/event"
                                      for item in _FakeKernel.audit),
            "event_live_seen": any(item["path"] == "/event"
                                   for item in _FakeKernel.audit),
        },
    }
    with open(os.path.join(_OUT_DIR, "bp2_assertions.json"), "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    _parse_out_arg()
    unittest.main(verbosity=2)
