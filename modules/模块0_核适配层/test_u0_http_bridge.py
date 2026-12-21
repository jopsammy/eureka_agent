# -*- coding: utf-8 -*-
"""U0 跨进程桥接自测脚本（mock 核验证桥接全链路，不依赖真实核）。

运行方式：在模块目录下执行 `python test_u0_http_bridge.py`。

验证范围（对应 tasks.md Task 7 桥接测试）：
1. mock 核（本地 HTTP server，模拟 opencode serve 七端点：/api/session、
   /api/session/:id/prompt、/api/event SSE、permission/question reply、
   interrupt、message 历史读取）
2. 桥接六接口 + SSE 透传（TS 侧同构消费者验证帧格式）：
   - POST /api/session（create_session）经桥接成功，mock 核收到同构请求
   - POST /api/session/:id/prompt（send_prompt）经桥接成功
   - GET /api/event（subscribe_events）SSE 帧透传，事件形状不变
   - POST permission / question reply 经桥接落到 mock 核
   - POST /api/session/:id/interrupt（interrupt_session）经桥接落到 mock 核
   - GET /api/session/:id/message（fetch_session_messages）经桥接返回投影消息
3. 异常映射：U0 异常 -> HTTP 4xx/5xx + JSON 错误体 {"error": {"name", "message"}}
4. 端到端全链路（mock 核版"创建 hello.txt"）：create -> prompt -> SSE 事件回流
   -> permission reply 落账
5. 桥接是 U0 的薄封装：桥接只经 u0_kernel_adapter 接口访问核（mock 核即验证点）
"""

import asyncio
import json
import os
import re
import shutil
import socket
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional

import httpx

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层 as u0  # noqa: E402
import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SSE_HEADERS = {"content-type": "text/event-stream"}


# ---- mock 核（模拟 opencode serve 五端点） ----------------------------------------


class _MockKernelHandler(BaseHTTPRequestHandler):
    """mock opencode serve（新 API experimental HttpApi）：记录请求 + 标准响应 + 可配置失败路径（fail_paths）。"""

    protocol_version = "HTTP/1.1"
    captured: list[dict] = []  # 请求记录 {"method", "path", "body"}（类级，测试间清空）
    fail_paths: set[str] = set()  # 命中路径返回 404（模拟核错误，测异常映射）
    # 每次 SSE 连接发送的事件序列（新 API 形状 {id, type, properties}，U0 归一为
    # data=properties 旧形状后透传；U0 断连后重连会重复收到——正好验证重连透传）
    SSE_EVENTS = [
        {"id": "evt_1", "type": "session.next.text.delta", "sessionID": "ses_mock", "properties": {"sessionID": "ses_mock", "delta": "Hello"}},
        {"id": "evt_2", "type": "permission.v2.asked", "sessionID": "ses_mock", "properties": {"id": "per_1", "action": "read", "resources": ["/data"]}},
        {"id": "evt_3", "type": "session.next.step.ended", "sessionID": "ses_mock", "properties": {"sessionID": "ses_mock", "finish": "stop"}},
    ]
    # D-B6-F：核状态表（GET /session/status）——busy 全集真相（含 idle 对照项验证过滤）
    SESSION_STATUS = {
        "ses_busy": {"type": "busy"},
        "ses_idle": {"type": "idle"},
    }
    # 会话历史消息（新 API：GET /session/:sid/message 返回直接数组 Array({info, parts})；
    # U0 归一为旧投影 id/type/content/time/model 子集——TS fetchKernelSessionMessages 消费形态）
    MOCK_MESSAGES = [
         {
            "info": {
                "id": "msg_1",
                "type": "user",
                "text": "创建 hello.txt",
                "time": {"created": 1755000000},
            },
            "parts": [],
        },
        {
            "info": {
                "id": "msg_2",
                "type": "assistant",
                "content": [{"type": "text", "text": "已创建 hello.txt"}],
                "time": {"created": 1755000010},
                "model": {"id": "deepseek-v4-flash"},
            },
            "parts": [],
        },
    ]

    def log_message(self, fmt: str, *args: Any) -> None:  # 静默 mock 日志
        pass

    def _record(self, body: Any = None) -> None:
        _MockKernelHandler.captured.append({"method": self.command, "path": self.path, "body": body})

    def _read_body(self) -> Any:
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            return None
        if length <= 0:
            return None
        raw = self.rfile.read(length)
        try:
            return json.loads(raw.decode("utf-8"))
        except ValueError:
            return None

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _is_failed(self) -> bool:
        if self.path in _MockKernelHandler.fail_paths:
            self._send_json(404, {"error": "mock kernel 404"})
            return True
        return False

    def do_POST(self) -> None:
        body = self._read_body()
        self._record(body)
        if self._is_failed():
            return
        if self.path == "/session":
            agent = body.get("agent") if isinstance(body, dict) else None
            self._send_json(200, {"id": "ses_mock", "agent": agent})  # 新 API 裸 Session.Info
        elif re.match(r"^/session/[^/]+/prompt_async$", self.path):
            # 新 API prompt_async 成功 204 NoContent
            self.send_response(204)
            self.end_headers()
        elif re.match(r"^/session/[^/]+/abort$", self.path):
            # f39 W1-B2：核 abort 响应携带 affectedSessionIds（K_target）
            sid = self.path.split("/")[-2]
            self._send_json(
                200,
                {
                    "success": True,
                    "affectedSessionIds": [sid, "ses_desc"],
                    "targetSessionId": sid,
                    "confirmedAt": "2026-11-05T00:00:00.000Z",
                },
            )
        elif re.match(r"^/(permission|question)/[^/]+/(reply|reject)$", self.path):
            # 新 API reply/reject 端点（URL 无 sessionID）成功 Boolean
            # （question reject 于 f23 E5b-3 2026-10-17 入桥接路由）
            self._send_json(200, True)
        else:
            self._send_json(404, {"error": "mock kernel 404"})

    @staticmethod
    def _raw_native_rows(events: list) -> list:
        """把本 mock 的旧帧形状转换为原生 durable `/api/event` 行（桥上游已切原生）。"""
        rows = []
        for index, ev in enumerate(events):
            props = ev.get("properties") if isinstance(ev.get("properties"), dict) else {}
            sid = ev.get("sessionID") or props.get("sessionID") or ""
            rows.append({
                "event_id": ev.get("id") or f"evt_mock_{index}",
                "aggregate_id": sid,
                "seq": index,
                "type": ev.get("type"),
                "data": dict(props),
                "durable": True,
            })
        return rows

    def do_GET(self) -> None:
        self._record()
        if self._is_failed():
            return
        path = self.path.split("?", 1)[0]
        if path in ("/event", "/api/event"):
            # SSE：每连接发送 3 个事件后 EOF（触发 U0 断连重连），帧格式 data: <json>\n\n
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            items = (_MockKernelHandler._raw_native_rows(_MockKernelHandler.SSE_EVENTS)
                     if path == "/api/event" else _MockKernelHandler.SSE_EVENTS)
            for ev in items:
                self.wfile.write(("data: " + json.dumps(ev, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
                time.sleep(0.01)
            return
        if self.path == "/session/status":
            # D-B6-F：核状态表（busy 全集真相）——须在 /session/:id 复用探测分支之前
            self._send_json(200, _MockKernelHandler.SESSION_STATUS)
            return
        if re.match(r"^/session/[^/]+/message$", self.path):
            # 新 API：直接数组 Array({info, parts})，无 {data} 包裹
            self._send_json(200, _MockKernelHandler.MOCK_MESSAGES)
            return
        if re.match(r"^/session/[^/]+$", self.path):
            # 会话复用探测：GET /session/:id 200 裸 Session.Info（不存在时经 fail_paths 404）
            sid = self.path.split("/")[-1]
            self._send_json(200, {"id": sid, "agent": "homura"})
            return
        self._send_json(404, {"error": "mock kernel 404"})


def _start_server(handler_cls: type, daemon: bool = True) -> ThreadingHTTPServer:
    """启动随机端口 HTTP server（serve_forever 在 daemon 线程中）。"""
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler_cls)
    server.daemon_threads = daemon
    threading.Thread(target=server.serve_forever, daemon=daemon).start()
    return server


# ---- 测试基类 ---------------------------------------------------------------------


class _BridgeTestCase(unittest.TestCase):
    """基类：启动 mock 核 + 桥接（U0 指向 mock 核），提供 httpx 消费者。"""

    kernel_server: Optional[ThreadingHTTPServer] = None
    bridge_server: Optional[ThreadingHTTPServer] = None
    kernel_url = ""
    bridge_url = ""

    @classmethod
    def setUpClass(cls) -> None:
        # 1. 保存 U0 全局配置，改指向 mock 核（_new_client 运行时读模块全局，改后生效）
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_delay = kernel.RECONNECT_BASE_DELAY
        cls._old_max_retries = kernel.MAX_RECONNECT_ATTEMPTS
        cls._old_transport = kernel.KERNEL_TRANSPORT
        # 2. 起 mock 核
        cls.kernel_server = _start_server(_MockKernelHandler)
        cls.kernel_url = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        kernel.KERNEL_BASE_URL = cls.kernel_url
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01  # 加速 SSE 断连重连，测试不等待
        kernel.MAX_RECONNECT_ATTEMPTS = 3
        _MockKernelHandler.captured.clear()
        _MockKernelHandler.fail_paths.clear()
        # 3. 起桥接（端口 0 = 随机），U0 配置已指向 mock 核
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        # 本套件只钉通用路由与全局透传；关闭共享 terminal 泵避免额外上游连接噪声。
        cls.bridge_server._native_pump = None
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        # 消费者复用单客户端（trust_env=False 直连；本机 Windows 环境 httpx 客户端
        # 构造有 ~1.9s 固定开销——select/SSL 层环境特性，复用消除每请求构造成本）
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
        kernel.KERNEL_BASE_URL = cls._old_base_url
        kernel.KERNEL_TRANSPORT = cls._old_transport
        kernel.RECONNECT_BASE_DELAY = cls._old_delay
        kernel.MAX_RECONNECT_ATTEMPTS = cls._old_max_retries

    def setUp(self) -> None:
        _MockKernelHandler.captured.clear()
        _MockKernelHandler.fail_paths.clear()
        # F21 R17-B1 [β]：清只读微合流缓存——生产语义允许成功载荷 ≤TTL 新鲜度
        # （设计档 20261011_模块0_桥槽位解耦方案候选.md §二-β），但用例间需 full
        # isolation（前例 mock 状态切换后，同 key 用例不得命中上一用例的缓存）。
        coalescer = getattr(self.bridge_server, "_read_coalescer", None)
        if coalescer is not None:
            coalescer.clear()

    def _last_kernel_request(self) -> dict:
        """取 mock 核最后一次收到的请求记录。"""
        return _MockKernelHandler.captured[-1]


# ---- 1. create_session / send_prompt 经桥接 ---------------------------------------


class TestBridgeSession(_BridgeTestCase):
    def test_create_session_via_bridge(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session", json={"agent": "eureka"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["id"], "ses_mock")
        self.assertEqual(data["agent"], "eureka")
        # mock 核收到新 API 请求（桥接薄封装，U0 内部已迁移 /session）
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "POST")
        self.assertEqual(rec["path"], "/session")
        self.assertEqual(rec["body"], {"agent": "eureka"})

    def test_create_session_with_id_reuse(self) -> None:
        """带 id 的 create_session = 会话复用：U0 先 GET /session/:id 探测（200 复用，不再 POST）。"""
        resp = self.client.post(f"{self.bridge_url}/api/session", json={"id": "ses_existing", "agent": "homura"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["id"], "ses_existing")
        self.assertEqual(data["agent"], "homura")
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "GET")
        self.assertEqual(rec["path"], "/session/ses_existing")
        self.assertIsNone(rec["body"])

    def test_create_session_with_unknown_id_creates_new(self) -> None:
        """复用探测 404（id 不存在）-> POST /session 新建（复用语义回退）。"""
        _MockKernelHandler.fail_paths.add("/session/ses_ghost")
        resp = self.client.post(f"{self.bridge_url}/api/session", json={"id": "ses_ghost", "agent": "eureka"})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["id"], "ses_mock")  # 新建返回 mock 核默认 id
        paths = [r["path"] for r in _MockKernelHandler.captured]
        self.assertIn("/session/ses_ghost", paths, "应先 GET 探测")
        self.assertIn("/session", paths, "探测 404 后应 POST /session 新建")

    def test_create_session_with_model_via_bridge(self) -> None:
        resp = self.client.post(
            f"{self.bridge_url}/api/session",
            json={"agent": "eureka", "model": {"id": "deepseek-v4-flash", "providerID": "Cherry-deepseek"}},
        )
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(
            rec["body"],
            {"agent": "eureka", "model": {"id": "deepseek-v4-flash", "providerID": "Cherry-deepseek"}},
        )

    def test_send_prompt_via_bridge(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/prompt", json={"prompt": {"text": "创建 hello.txt"}})
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["id"], "ses_mock")
        rec = self._last_kernel_request()
        self.assertEqual(rec["path"], "/session/ses_mock/prompt_async")
        self.assertEqual(rec["body"], {"parts": [{"type": "text", "text": "创建 hello.txt"}]})

    def test_send_prompt_with_agent_via_bridge(self) -> None:
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/prompt",
            json={"prompt": {"text": "创建 hello.txt"}, "agent": "eureka"},
        )
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["path"], "/session/ses_mock/prompt_async")
        self.assertEqual(
            rec["body"],
            {"parts": [{"type": "text", "text": "创建 hello.txt"}], "agent": "eureka"},
        )


# ---- 2. SSE 透传（TS 侧同构消费者） ------------------------------------------------


class TestBridgeSse(_BridgeTestCase):
    def _consume_sse(self, count: int = 3) -> list[dict]:
        """TS 侧 decodeSseFrame 等价消费者：data: 行聚合 + JSON 解析，读够 count 帧。"""
        received: list[dict] = []
        with self.client.stream("GET", f"{self.bridge_url}/api/event?session_id=ses_mock") as resp:
            self.assertEqual(resp.status_code, 200)
            content_type = resp.headers.get("content-type", "")
            self.assertTrue(content_type.startswith("text/event-stream"), content_type)
            data_lines: list[str] = []
            for line in resp.iter_lines():
                if line == "":
                    if data_lines:
                        payload = "\n".join(data_lines)
                        try:
                            event = json.loads(payload)
                        except ValueError:
                            event = None
                        if isinstance(event, dict):
                            received.append(event)
                        data_lines = []
                        if len(received) >= count:
                            break
                elif line.startswith("data:"):
                    data_lines.append(line[len("data:"):].lstrip())
        return received

    def test_sse_transparent_relay_frames(self) -> None:
        """闭合判据：桥接 SSE 端点返回正确帧（data: <json>\\n\\n），事件形状不变。"""
        received = self._consume_sse(3)
        types = [ev["type"] for ev in received]
        self.assertEqual(types, ["session.next.text.delta", "permission.v2.asked", "session.next.step.ended"])
        # 载荷字段保持 U0 透传形状（data 内 delta / id）
        self.assertEqual(received[0]["data"]["delta"], "Hello")
        self.assertEqual(received[1]["data"]["id"], "per_1")
        self.assertEqual(received[2]["data"]["finish"], "stop")

    def test_sse_global_transparent_passthrough(self) -> None:
        """闭合判据（2026-08-25 方案C 传输层）：/api/event 全局透传，不再按 session 过滤；
        混合多 session 的核事件全部透传给订阅方（session 过滤已迁移到主进程客户端侧）。"""
        other_event = {
            "id": "evt_other",
            "type": "session.next.text.delta",
            "sessionID": "ses_other",
            "properties": {"sessionID": "ses_other", "delta": "OTHER"},
        }
        # 插到第 2 位：若仍按 session 过滤，ses_other 帧会被丢弃，session_ids 将只有 ses_mock
        _MockKernelHandler.SSE_EVENTS.insert(1, other_event)
        try:
            received = self._consume_sse(4)
            session_ids = {ev.get("sessionID") for ev in received}
            self.assertEqual(session_ids, {"ses_mock", "ses_other"})
            deltas = [ev.get("data", {}).get("delta") for ev in received]
            self.assertIn("OTHER", deltas)
        finally:
            _MockKernelHandler.SSE_EVENTS.remove(other_event)

    def test_sse_global_subscription_without_session_id(self) -> None:
        """闭合判据（2026-08-25 方案C 传输层）：/api/event 不带 session_id 亦可用
        （全局透传订阅，缺省 = 全局订阅），不再拒绝匿名事件路由。"""
        received: list[dict] = []
        with self.client.stream("GET", f"{self.bridge_url}/api/event") as resp:
            self.assertEqual(resp.status_code, 200)
            data_lines: list[str] = []
            for line in resp.iter_lines():
                if line == "":
                    if data_lines:
                        payload = "\n".join(data_lines)
                        try:
                            event = json.loads(payload)
                        except ValueError:
                            event = None
                        if isinstance(event, dict):
                            received.append(event)
                        data_lines = []
                        if len(received) >= 3:
                            break
                elif line.startswith("data:"):
                    data_lines.append(line[len("data:"):].lstrip())
        self.assertEqual(len(received), 3)
        types = [ev["type"] for ev in received]
        self.assertEqual(types, ["session.next.text.delta", "permission.v2.asked", "session.next.step.ended"])


# ---- 2.5 有界 dropping 背压（2026-08-25 方案C 传输层） -----------------------------


class TestBridgeDroppingQueue(unittest.TestCase):
    """闭合判据：队列满时只丢 delta（逐 token 中间态），终态/控制事件直通永不丢弃。"""

    def test_delta_dropped_when_full(self) -> None:
        q = bridge._DroppingQueue(2)
        self.assertTrue(q.put_delta(b"d1"))
        self.assertTrue(q.put_delta(b"d2"))
        # 队列满（容量 2）：第三个 delta 丢弃并计数
        self.assertFalse(q.put_delta(b"d3"))
        self.assertEqual(q.dropped, 1)
        self.assertEqual(len(q), 2)

    def test_terminal_never_dropped_bypasses_capacity(self) -> None:
        q = bridge._DroppingQueue(2)
        q.put_delta(b"d1")
        q.put_delta(b"d2")
        # 终态/控制事件直通：突破容量，绝不丢弃
        q.put_terminal(b"step.ended")
        q.put_terminal(b"subagent-finish")
        self.assertEqual(q.dropped, 0)
        # FIFO 顺序保持：delta 在前，terminal 在后
        self.assertEqual(q.get(), b"d1")
        self.assertEqual(q.get(), b"d2")
        self.assertEqual(q.get(), b"step.ended")
        self.assertEqual(q.get(), b"subagent-finish")
        self.assertIsNone(q.get())

    def test_delta_classification(self) -> None:
        self.assertTrue(bridge._is_delta_event({"type": "session.next.text.delta"}))
        self.assertTrue(bridge._is_delta_event({"type": "session.next.reasoning.delta"}))
        self.assertFalse(bridge._is_delta_event({"type": "session.next.step.ended"}))
        self.assertFalse(bridge._is_delta_event({"type": "session.next.step.failed"}))
        self.assertFalse(bridge._is_delta_event({"type": "session.next.tool.success"}))
        self.assertFalse(bridge._is_delta_event({"type": "permission.v2.asked"}))


# ---- 3. permission / question reply 经桥接落到 mock 核 -----------------------------


class TestBridgeReply(_BridgeTestCase):
    def test_reply_permission_allow_once(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/permission/per_1/reply", json={"reply": "once"})
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        # 新 API：URL 无 sessionID，按 requestID 全局寻址
        self.assertEqual(rec["path"], "/permission/per_1/reply")
        self.assertEqual(rec["body"], {"reply": "once"})

    def test_reply_permission_reject_with_message(self) -> None:
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/permission/per_1/reply",
            json={"reply": "reject", "message": "该操作被 A3 治理边界拒绝（受保护资源，未执行）"},
        )
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["body"], {"reply": "reject", "message": "该操作被 A3 治理边界拒绝（受保护资源，未执行）"})

    def test_reply_question_via_bridge(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/question/que_1/reply", json={"answers": [["是"]]})
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["path"], "/question/que_1/reply")
        self.assertEqual(rec["body"], {"answers": [["是"]]})

    # ---- f23 E5b-3（2026-10-17）：完整 string[][] 回传 + reject 出口经桥接 ----

    def test_reply_question_full_matrix_via_bridge(self) -> None:
        """多题 × 多选 × 自定义：完整矩阵透传（修前红：仅取 answers[0][0] 降维）。"""
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/question/que_2/reply",
            json={"answers": [["A", "B"], ["custom 填空"]]},
        )
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["path"], "/question/que_2/reply")
        self.assertEqual(rec["body"], {"answers": [["A", "B"], ["custom 填空"]]})

    def test_reply_question_legacy_single_form_unchanged(self) -> None:
        """旧单串形态（{"answers": [["x"]]}）语义不变（向后兼容回归不变量）。"""
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/question/que_old/reply", json={"answers": [["旧单串"]]})
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["body"], {"answers": [["旧单串"]]})

    def test_reply_question_rejects_malformed_answers(self) -> None:
        for bad in ("不是矩阵", ["不是内层数组"], [[2]], []):
            resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/question/que_bad/reply", json={"answers": bad})
            self.assertEqual(resp.status_code, 400, f"answers={bad!r} 应拒绝为 400")

    def test_reject_question_via_bridge(self) -> None:
        """拒绝出口：POST /api/session/:sid/question/:rid/reject -> 核 /question/:rid/reject。"""
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/question/que_3/reject")
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "POST")
        self.assertEqual(rec["path"], "/question/que_3/reject")
        self.assertIsNone(rec["body"])


# ---- 3.5 S3a Task 7：interrupt / message 经桥接（U0 契约 1.1.0 增量） ---------------


class TestBridgeInterruptAndMessage(_BridgeTestCase):
    """闭合判据：interrupt/message 经桥接可用，mock 核收到新 API 请求（TS 不再直连核）。"""

    def test_interrupt_via_bridge(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/interrupt")
        self.assertEqual(resp.status_code, 200)
        # f39 W1-B2：桥透传 K_target（{"data": ...} 交 cherry unwrap），不得 200 空 body
        data = resp.json()["data"]
        self.assertEqual(data["affectedSessionIds"], ["ses_mock", "ses_desc"])
        self.assertEqual(data["targetSessionId"], "ses_mock")
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "POST")
        self.assertEqual(rec["path"], "/session/ses_mock/abort")
        self.assertIsNone(rec["body"])

    def test_fetch_messages_via_bridge(self) -> None:
        resp = self.client.get(f"{self.bridge_url}/api/session/ses_mock/message")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(len(data), 2)
        # U0 归一投影（最新在前倒序）+ 消息结构与 TS fetchKernelSessionMessages 消费形态对齐
        self.assertEqual(data[0]["id"], "msg_2")  # created 1755000010 最新在前
        self.assertEqual(data[0]["type"], "assistant")
        self.assertEqual(data[0]["content"][0]["text"], "已创建 hello.txt")
        self.assertEqual(data[0]["model"]["id"], "deepseek-v4-flash")
        self.assertEqual(data[1]["id"], "msg_1")  # created 1755000000
        self.assertEqual(data[1]["type"], "user")
        self.assertEqual(data[1]["content"][0]["text"], "创建 hello.txt")  # user text 归一为 content
        self.assertEqual(data[1]["time"]["created"], 1755000000)
        # mock 核收到新 API GET 请求（桥接薄封装）
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "GET")
        self.assertEqual(rec["path"], "/session/ses_mock/message")

    def test_interrupt_unknown_session_404_not_exposed(self) -> None:
        """核返回 404（SessionNotFoundError）-> KernelConnectionError -> 桥接 502。"""
        _MockKernelHandler.fail_paths.add("/session/ses_gone/abort")
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_gone/interrupt")
        self.assertEqual(resp.status_code, 502)
        self.assertEqual(resp.json()["error"]["name"], "KernelConnectionError")

    # ---- M13 R2-7：interrupt → abort optional body（terminal 透传） ----------------

    _TERMINAL = {
        "frameId": "trm_r2_7",
        "state": "cancelled",
        "cause": "human_terminated",
        "actor": "human",
        "confirmedAt": "2026-10-24T04:00:00.000Z",
    }

    def test_interrupt_with_terminal_body_forwarded(self) -> None:
        """有 terminal ⇒ 桥解析 body 并原样透传到核 abort optional body。"""
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/interrupt",
            json={"terminal": self._TERMINAL},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["data"]["affectedSessionIds"], ["ses_mock", "ses_desc"])
        rec = self._last_kernel_request()
        self.assertEqual(rec["method"], "POST")
        self.assertEqual(rec["path"], "/session/ses_mock/abort")
        self.assertEqual(rec["body"], {"terminal": self._TERMINAL})

    def test_interrupt_empty_body_keeps_legacy(self) -> None:
        """无 body / 空 body / 缺 terminal ⇒ None ⇒ legacy 无 body abort。"""
        for body in (None, {}, {"source": "human"}):
            _MockKernelHandler.captured.clear()
            resp = (
                self.client.post(f"{self.bridge_url}/api/session/ses_mock/interrupt")
                if body is None
                else self.client.post(f"{self.bridge_url}/api/session/ses_mock/interrupt", json=body)
            )
            self.assertEqual(resp.status_code, 200, f"body={body!r}")
            rec = self._last_kernel_request()
            self.assertEqual(rec["path"], "/session/ses_mock/abort")
            self.assertIsNone(rec["body"], f"body={body!r} 应保持 legacy 无 body")

    def test_interrupt_malformed_terminal_400_no_kernel_call(self) -> None:
        """terminal 非 JSON 对象 ⇒ 桥 400（fail-fast），核侧零请求。"""
        for bad in ("human", [1], 3, True):
            _MockKernelHandler.captured.clear()
            resp = self.client.post(
                f"{self.bridge_url}/api/session/ses_mock/interrupt",
                json={"terminal": bad},
            )
            self.assertEqual(resp.status_code, 400, f"terminal={bad!r}")
            self.assertEqual(resp.json()["error"]["name"], "ValueError")
            self.assertEqual(_MockKernelHandler.captured, [], f"terminal={bad!r} 不得打到核")

    def test_interrupt_malformed_json_400(self) -> None:
        """非 JSON body ⇒ 400（沿用 _read_json_body 既有边界）。"""
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/interrupt",
            content=b"not-json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["name"], "ValueError")


# ---- 3.6 R5-11：治理子会话中断（/governance/child/:sid/interrupt）terminal 透传 ------


class TestBridgeGovernanceChildInterrupt(_BridgeTestCase):
    """R5-11：治理首停桥口收到的 terminal 必须透传到核 abort（父 task 才能看到人类终止理由）。"""

    _TERMINAL = {
        "frameId": "trm_r5_11",
        "state": "cancelled",
        "cause": "human_terminated",
        "actor": "human",
        "confirmedAt": "2026-10-25T00:00:00.000Z",
        "note": "方向不对，请停一下",
        "tags": ["drift"],
        "reasonCode": "direction_drift",
    }

    def _abort_requests(self) -> list[dict]:
        """核侧 abort 观测面（失败排查时可直接读取，避免只看桥响应）。"""
        return [
            rec
            for rec in _MockKernelHandler.captured
            if rec["method"] == "POST" and re.match(r"^/session/[^/]+/abort$", rec["path"])
        ]

    def test_governance_child_interrupt_forwards_terminal_to_kernel(self) -> None:
        resp = self.client.post(
            f"{self.bridge_url}/api/governance/child/ses_mock/interrupt",
            json={"terminal": self._TERMINAL},
        )
        self.assertEqual(resp.status_code, 200)
        abort_reqs = self._abort_requests()
        # 器械自检：abort 观测动作确实发生（0 = 未做观测，不得判绿）。
        self.assertEqual(len(abort_reqs), 1)
        self.assertEqual(abort_reqs[0]["path"], "/session/ses_mock/abort")
        self.assertEqual(abort_reqs[0]["body"], {"terminal": self._TERMINAL})
        # 反事实（红先证）：旧实现走无 terminal 路径时 body 为 None，本断言必须炸。
        self.assertNotEqual(abort_reqs[0]["body"], None)

    def test_governance_child_interrupt_merges_affected_session_ids(self) -> None:
        """f39 W1-B2：governance-child 返回体合并 K，且保留 settlement 字段。"""
        resp = self.client.post(f"{self.bridge_url}/api/governance/child/ses_mock/interrupt")
        self.assertEqual(resp.status_code, 200)
        body = resp.json()["data"]
        self.assertEqual(body["affectedSessionIds"], ["ses_mock", "ses_desc"])
        self.assertIn("ok", body)

    def test_governance_child_interrupt_without_body_keeps_legacy(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/governance/child/ses_mock/interrupt")
        self.assertEqual(resp.status_code, 200)
        abort_reqs = self._abort_requests()
        self.assertEqual(len(abort_reqs), 1)
        self.assertIsNone(abort_reqs[0]["body"])

    def test_governance_child_interrupt_malformed_terminal_400_no_kernel_call(self) -> None:
        for bad in ("human", [1], 3, True):
            _MockKernelHandler.captured.clear()
            resp = self.client.post(
                f"{self.bridge_url}/api/governance/child/ses_mock/interrupt",
                json={"terminal": bad},
            )
            self.assertEqual(resp.status_code, 400, f"terminal={bad!r}")
            self.assertEqual(resp.json()["error"]["name"], "ValueError")
            self.assertEqual(_MockKernelHandler.captured, [], f"terminal={bad!r} 不得打到核")


# ---- 4. 异常映射（U0 异常 -> HTTP 4xx/5xx + JSON 错误体） --------------------------


class TestBridgeErrorMapping(_BridgeTestCase):
    def test_missing_prompt_text_400(self) -> None:
        """调用方参数错误 -> 400 + error.name=ValueError。"""
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/prompt", json={"prompt": {}})
        self.assertEqual(resp.status_code, 400)
        err = resp.json()["error"]
        self.assertEqual(err["name"], "ValueError")
        self.assertIn("prompt.text", err["message"])

    def test_bad_json_body_400(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/prompt", content=b"not-json", headers={"Content-Type": "application/json"})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["name"], "ValueError")

    def test_reply_permission_missing_reply_400(self) -> None:
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/permission/per_1/reply", json={})
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(resp.json()["error"]["name"], "ValueError")

    def test_kernel_http_error_maps_502(self) -> None:
        """核返回非 2xx -> U0 异常（PermissionReplyError）-> 502 + error.name 保真。"""
        _MockKernelHandler.fail_paths.add("/permission/per_x/reply")
        resp = self.client.post(f"{self.bridge_url}/api/session/ses_mock/permission/per_x/reply", json={"reply": "once"})
        self.assertEqual(resp.status_code, 502)
        err = resp.json()["error"]
        self.assertEqual(err["name"], "PermissionReplyError")
        self.assertIn("HTTP 404", err["message"])

    def test_kernel_unreachable_maps_502(self) -> None:
        """核不可达（连接被拒）-> KernelConnectionError -> 502。"""
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            dead_port = s.getsockname()[1]  # bind 后 close，端口空闲（竞态可接受）
        # 独立桥接实例，U0 指向未监听端口
        dead_bridge = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=dead_bridge.serve_forever, daemon=True).start()
        old_base = kernel.KERNEL_BASE_URL
        try:
            kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{dead_port}"
            # D15（f36 W8）：shared 重锚候选 = lease + canonical 单次。本机真实核可能正在
            # canonical 4096 监听——为使「核不可达」夹具确定，只保留死口候选（不触碰真实核）。
            with mock.patch.object(kernel, "candidate_kernel_ports", return_value=[dead_port]):
                resp = self.client.post(f"http://127.0.0.1:{dead_bridge.server_address[1]}/api/session", json={})
            self.assertEqual(resp.status_code, 502)
            self.assertEqual(resp.json()["error"]["name"], "KernelConnectionError")
        finally:
            kernel.KERNEL_BASE_URL = old_base
            dead_bridge.shutdown()
            dead_bridge.server_close()

    def test_unknown_route_404(self) -> None:
        resp = self.client.get(f"{self.bridge_url}/api/unknown")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(resp.json()["error"]["name"], "ValueError")


# ---- 5. 端到端全链路（mock 核版"创建 hello.txt"同型） ------------------------------


class TestBridgeEndToEnd(_BridgeTestCase):
    def test_full_flow_create_prompt_sse_reply(self) -> None:
        """模拟 TS invoke 主链路：create_session -> send_prompt -> SSE 事件回流
        -> permission reply 落 mock 核（A3 deny 场景 + 透传档 once 场景）。"""
        # ① 创建会话
        resp = self.client.post(f"{self.bridge_url}/api/session", json={"agent": "eureka"})
        self.assertEqual(resp.status_code, 200)
        kernel_session_id = resp.json()["data"]["id"]
        self.assertEqual(kernel_session_id, "ses_mock")

        # ② 下发 prompt（"创建 hello.txt"同型任务文本）
        resp = self.client.post(f"{self.bridge_url}/api/session/{kernel_session_id}/prompt", json={"prompt": {"text": "创建 hello.txt"}})
        self.assertEqual(resp.status_code, 200)

        # ③ SSE 订阅：事件回流（TS 侧 invoke 在事件流中消费 delta / control / step.ended）
        control_request: Optional[dict] = None
        with self.client.stream("GET", f"{self.bridge_url}/api/event?session_id=ses_mock") as resp:
            data_lines: list[str] = []
            for line in resp.iter_lines():
                if line == "" and data_lines:
                    event = json.loads("\n".join(data_lines))
                    data_lines = []
                    if event.get("type") == "permission.v2.asked":
                        control_request = event  # U3 通道提取（TS extractControlRequest 等价）
                    if event.get("type") == "session.next.step.ended":
                        break
                elif line.startswith("data:"):
                    data_lines.append(line[len("data:"):].lstrip())

        self.assertIsNotNone(control_request, "SSE 事件流中应包含 permission.v2.asked（A3 判定来源）")
        self.assertEqual(control_request["data"]["id"], "per_1")  # requestID（per_* 前缀）

        # ④ A3 判定结果经桥接回落 mock 核（透传档：批准本次 once）
        resp = self.client.post(
            f"{self.bridge_url}/api/session/ses_mock/permission/{control_request['data']['id']}/reply",
            json={"reply": "once"},
        )
        self.assertEqual(resp.status_code, 200)
        rec = self._last_kernel_request()
        # 新 API：URL 无 sessionID
        self.assertEqual(rec["path"], "/permission/per_1/reply")
        self.assertEqual(rec["body"], {"reply": "once"})

        # ⑤ 桥接薄封装自检：mock 核收到的 create/prompt/reply 均为新 API 路径
        paths = [r["path"] for r in _MockKernelHandler.captured]
        self.assertIn("/session", paths)
        self.assertIn("/session/ses_mock/prompt_async", paths)


# ---- 6. 桥接配置与启动面 ----------------------------------------------------------


class TestBridgeConfig(unittest.TestCase):
    def test_config_defaults(self) -> None:
        self.assertEqual(bridge.BRIDGE_HOST, "127.0.0.1")
        self.assertEqual(bridge.BRIDGE_PORT, 8770)

    def test_error_status_mapping(self) -> None:
        self.assertEqual(bridge.error_status(ValueError("x")), 400)
        self.assertEqual(bridge.error_status(u0.KernelTimeoutError("x")), 504)
        self.assertEqual(bridge.error_status(u0.KernelConnectionError("x")), 502)
        self.assertEqual(bridge.error_status(u0.PermissionReplyError("x")), 502)
        self.assertEqual(bridge.error_status(u0.QuestionReplyError("x")), 502)
        self.assertEqual(bridge.error_status(u0.SubagentSpawnError("x")), 502)
        self.assertEqual(bridge.error_status(RuntimeError("x")), 500)

    def test_create_bridge_server_serves_and_close(self) -> None:
        """验证 server 可服务：SSE 端点流式返回 200 头（就绪屏障 + 帧透传）。"""
        # 就绪屏障（2026-08-11）：_handle_sse 先建核订阅再回 200——测试需指向 mock 核
        old_base = kernel.KERNEL_BASE_URL
        mock = _start_server(_MockKernelHandler)
        try:
            kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{mock.server_address[1]}"
            server = bridge.create_bridge_server("127.0.0.1", 0)
            try:
                threading.Thread(target=server.serve_forever, daemon=True).start()
                with httpx.Client(trust_env=False, timeout=10.0) as client:
                    with client.stream("GET", f"http://127.0.0.1:{server.server_address[1]}/api/event?session_id=ses_mock") as resp:
                        self.assertEqual(resp.status_code, 200)
                        # 200 已返回 = 核订阅就绪：mock 核必须已收到原生 GET /api/event
                        paths = [r["path"].split("?", 1)[0] for r in _MockKernelHandler.captured]
                        self.assertIn("/api/event", paths)
                        # 事件帧透传（mock 核 3 帧首帧 server 事件）
                        data_lines: list[str] = []
                        for line in resp.iter_lines():
                            if line == "" and data_lines:
                                ev = json.loads("\n".join(data_lines))
                                self.assertEqual(ev["type"], "session.next.text.delta")
                                break
                            elif line.startswith("data:"):
                                data_lines.append(line[len("data:"):].lstrip())
            finally:
                server.shutdown()
                server.server_close()
        finally:
            mock.shutdown()
            mock.server_close()
            kernel.KERNEL_BASE_URL = old_base

    def test_sse_kernel_unreachable_returns_500(self) -> None:
        """就绪屏障：核不可达时 GET /api/event 回 500（不悬挂，Cherry fetch reject）。"""
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            dead_port = s.getsockname()[1]
        old_base = kernel.KERNEL_BASE_URL
        dead_bridge = bridge.create_bridge_server("127.0.0.1", 0)
        threading.Thread(target=dead_bridge.serve_forever, daemon=True).start()
        try:
            kernel.KERNEL_BASE_URL = f"http://127.0.0.1:{dead_port}"
            # D15（f36 W8）：夹具隔离——只保留死口候选，避免重锚到本机真实 canonical 核。
            with mock.patch.object(kernel, "candidate_kernel_ports", return_value=[dead_port]):
                # timeout=15s（2026-08-27 O-5 收尾）：本用例断言 500 语义而非时延；负路径含
                # Windows 拒连 ~2s OS 底噪 + 并发负载下调度饥饿，原 5s 贴崖（安静环境请求
                # 本身即 ~4.9s），并发跑套件时假红。断言不变，仅放大超时余量。
                with httpx.Client(trust_env=False, timeout=15.0) as client:
                    resp = client.get(f"http://127.0.0.1:{dead_bridge.server_address[1]}/api/event?session_id=ses_mock")
            self.assertEqual(resp.status_code, 500)
            self.assertIn("error", resp.json())
        finally:
            kernel.KERNEL_BASE_URL = old_base
            dead_bridge.shutdown()
            dead_bridge.server_close()


class TestHumanWaitKeepsSseAlive(unittest.TestCase):
    class _Handle:
        def __init__(self, delay: float) -> None:
            self.delay = delay
            self.closed = False

        async def _events(self):
            await asyncio.sleep(self.delay)
            yield {"type": "session.next.tool.success", "data": {"sessionID": "ses_wait"}}

        def aiter(self):
            return self._events().__aiter__()

        async def aclose(self) -> None:
            self.closed = True

    class _Writer:
        def __init__(self) -> None:
            self.frames: list[bytes] = []

        def write(self, data: bytes) -> None:
            self.frames.append(data)

        def flush(self) -> None:
            pass

    class _Handler:
        _stream_events = bridge._BridgeHandler._stream_events
        # W8：静默窗心跳写探并入流循环——宿主绑定真实实现（wfile 为内存写件）
        _sse_heartbeat = bridge._BridgeHandler._sse_heartbeat
        # C′（2026-10-10，EP-F20F21）：读循环帧后探测改用节流缓存版——宿主同步绑定
        # 真实实现（缺陷修复的必然连带：_stream_events 调用面变更；判读语义不变——
        # 真检内核仍为测试计数的 _client_closed，缓存命中仅影响调用频次；checks
        # 计数主源自 15ms 周期路径，原断言口径保持）。
        _client_closed_cached = bridge._BridgeHandler._client_closed_cached

        def __init__(self, close_after_checks: Optional[int] = None) -> None:
            self.wfile = TestHumanWaitKeepsSseAlive._Writer()
            self.checks = 0
            self.close_after_checks = close_after_checks

        def _client_closed(self) -> bool:
            self.checks += 1
            return self.close_after_checks is not None and self.checks >= self.close_after_checks

    def setUp(self) -> None:
        self.old_interval = bridge.SSE_CLIENT_CHECK_INTERVAL_MS
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = 5

    def tearDown(self) -> None:
        bridge.SSE_CLIENT_CHECK_INTERVAL_MS = self.old_interval

    @staticmethod
    def _business_frames(frames: list) -> list:
        """过滤 W8 心跳注释帧（`:hb`）——只保留业务帧（原断言口径）。"""
        return [f for f in frames if f != b":hb\n\n"]

    def test_live_client_survives_many_silent_check_cycles(self) -> None:
        handler = self._Handler()
        handle = self._Handle(0.04)
        asyncio.run(handler._stream_events(handle, "ses_test"))

        self.assertGreaterEqual(handler.checks, 3)
        business = self._business_frames(handler.wfile.frames)
        # W8：静默窗允许心跳注释帧在场；业务帧仍恰为 1（事件不重不漏）
        self.assertEqual(len(business), 1)
        self.assertIn(b"session.next.tool.success", business[0])
        self.assertTrue(handle.closed)

    def test_confirmed_client_disconnect_reclaims_stream(self) -> None:
        handler = self._Handler(close_after_checks=3)
        handle = self._Handle(1.0)
        asyncio.run(handler._stream_events(handle, "ses_test"))

        # W8：探测窗内可能有心跳注释帧；业务帧必须为 0
        self.assertEqual(self._business_frames(handler.wfile.frames), [])
        self.assertTrue(handle.closed)


# ---- 7. 桥接 = U0 薄封装（唯一碰核自检） -------------------------------------------


class TestBridgeThinWrapper(_BridgeTestCase):
    async def _direct_u0_create(self) -> dict:
        """对照：不经桥接直接调 U0 create_session（应得到同一 mock 核响应）。"""
        return await u0.create_session(agent="eureka")

    def test_bridge_route_table_has_no_kernel_http_call(self) -> None:
        """闭合判据：桥接 handler 只经 u0_kernel_adapter async 函数碰核。"""
        import inspect

        source = inspect.getsource(bridge)
        self.assertNotIn("import httpx", source)
        self.assertIn("from .u0_kernel_adapter import", source)

    def test_sse_has_no_silence_based_termination(self) -> None:
        """业务静默不是终止信号；周期只能检查真实 TCP 断开。"""
        import inspect

        source = inspect.getsource(bridge._BridgeHandler._stream_events)
        self.assertNotIn("SSE_BRIDGE_IDLE_TIMEOUT_MS", source)
        self.assertNotIn("SSE_GOVERNANCE_TERMINAL_GRACE_MS", source)
        self.assertNotIn("_governance_waiters", source)
        self.assertIn("SSE_CLIENT_CHECK_INTERVAL_MS", source)
        self.assertIn("if self._client_closed()", source)

    def test_direct_u0_same_kernel(self) -> None:
        """闭合判据：桥接结果与直调 U0 一致（薄封装，同一核）。"""
        async def _run() -> tuple:
            direct = await self._direct_u0_create()
            resp = self.client.post(f"{self.bridge_url}/api/session", json={"agent": "eureka"})
            return direct["id"], resp.json()["data"]["id"]

        loop = asyncio.new_event_loop()
        try:
            direct_id, bridge_id = loop.run_until_complete(_run())
        finally:
            loop.close()
        self.assertEqual(direct_id, "ses_mock")
        self.assertEqual(bridge_id, "ses_mock")

    def test_session_status_route_busy_fullset(self) -> None:
        """D-B6-F：GET /api/session/status -> fetch_busy_session_ids 薄封装。

        busy 全集返回（idle 过滤）+ 核侧路径核实（桥接只经 adapter 碰核）。
        """

        async def _run() -> dict:
            resp = self.client.get(f"{self.bridge_url}/api/session/status")
            return {"status": resp.status_code, "json": resp.json()}

        loop = asyncio.new_event_loop()
        try:
            out = loop.run_until_complete(_run())
        finally:
            loop.close()
        self.assertEqual(out["status"], 200)
        self.assertEqual(out["json"]["data"], ["ses_busy"])
        self.assertIn(
            "/session/status",
            [c["path"] for c in _MockKernelHandler.captured],
            "桥接必须经 adapter 转发核 GET /session/status",
        )

    def test_session_status_route_kernel_error_502(self) -> None:
        """D-B6-F：核错误状态 -> 502（KernelConnectionError 映射；消费侧 fail-closed 由 TS 门控承载）。"""
        _MockKernelHandler.fail_paths.add("/session/status")
        try:

            async def _run() -> int:
                resp = self.client.get(f"{self.bridge_url}/api/session/status")
                return resp.status_code

            loop = asyncio.new_event_loop()
            try:
                status = loop.run_until_complete(_run())
            finally:
                loop.close()
            self.assertEqual(status, 502)
        finally:
            _MockKernelHandler.fail_paths.discard("/session/status")


# ---- 8. S2-b 事件总线：subagent 事件经 SSE raw 帧注入主线流 -------------------------


class TestBridgeSubagentBus(unittest.TestCase):
    """治理 SSE 按会话定向；无归属的历史委派事件才允许明确广播。"""

    def setUp(self) -> None:
        self._old_sinks = {session_id: set(sinks) for session_id, sinks in bridge._active_sse_sinks.items()}
        bridge._active_sse_sinks.clear()
        self._old_pending = {sid: list(q) for sid, q in bridge._pending_governance_events.items()}
        bridge._pending_governance_events.clear()

    def tearDown(self) -> None:
        bridge._active_sse_sinks.clear()
        bridge._active_sse_sinks.update(self._old_sinks)
        bridge._pending_governance_events.clear()
        for sid, events in self._old_pending.items():
            bridge._pending_governance_events[sid].extend(events)

    @staticmethod
    def _fake_sink(store: list) -> object:
        class _FakeSink:
            def __init__(self, target: list) -> None:
                self.target = target

            def write(self, data: bytes) -> None:
                self.target.append(data)

            def flush(self) -> None:
                pass

        return _FakeSink(store)

    def test_governance_publish_targets_only_origin_session(self) -> None:
        """治理信号只能投递给发起会话，另一活跃会话不得收到。

        S4.5 T8：夹具事件类型换 U6 信号信封（治理请示现行载体；机制与类型无关）。
        """
        captured_a: list = []
        captured_b: list = []
        bridge._active_sse_sinks["sess_a"].add(self._fake_sink(captured_a))
        bridge._active_sse_sinks["sess_b"].add(self._fake_sink(captured_b))

        asyncio.run(bridge._sse_bus_publish(
            "sess_a", {"type": "u6_signal.v2.published", "sessionID": "sess_a", "id": "sig_sub_a"}
        ))

        self.assertEqual(len(captured_a), 1, "发起会话应收到治理信号")
        self.assertEqual(captured_b, [], "其他会话不得收到治理信号")
        text = captured_a[0].decode("utf-8")
        self.assertTrue(text.startswith("data: "), "SSE raw 帧应以 'data: '开头")
        self.assertTrue(text.endswith("\n\n"), "SSE 帧应以空行结束")
        payload = json.loads(text[len("data: "):])
        self.assertEqual(payload["id"], "sig_sub_a")

    def test_unowned_subagent_event_explicitly_broadcasts(self) -> None:
        """历史无归属委派展示事件可明确广播，不能与治理请示混用。"""
        captured: list = []
        bridge._active_sse_sinks["sess_a"].add(self._fake_sink(captured))
        bridge._active_sse_sinks["sess_b"].add(self._fake_sink(captured))

        asyncio.run(bridge._sse_bus_publish(
            "", {"type": "subagent-start", "subagent": {"name": "homura", "kind": "governance"}, "childSessionId": "ses_homura_1"}
        ))

        self.assertEqual(len(captured), 2, "无归属委派事件应明确广播给各订阅")

    def test_bus_publish_skips_disconnected_sink(self) -> None:
        """客户端断开的 sink（写抛 BrokenPipeError）被静默跳过，不影响其余连接。"""
        captured: list = []

        class _BrokenSink:
            def write(self, data: bytes) -> None:
                raise BrokenPipeError("client gone")

            def flush(self) -> None:
                pass

        bridge._active_sse_sinks["sess_a"].update([_BrokenSink(), self._fake_sink(captured)])

        asyncio.run(bridge._sse_bus_publish("sess_a", {"type": "u6_signal.v2.published", "id": "sig_sub"}))

        self.assertEqual(len(captured), 1, "断开 sink 被跳过，其余连接仍收到帧")
        payload = json.loads(captured[0].decode("utf-8")[len("data: "):])
        self.assertEqual(payload["type"], "u6_signal.v2.published")
        self.assertEqual(payload["id"], "sig_sub")

    def test_governance_publish_without_target_sink_does_not_broadcast(self) -> None:
        """找不到目标订阅时不回退广播，避免请示卡串到其他会话。"""
        captured: list = []
        bridge._active_sse_sinks["sess_other"].add(self._fake_sink(captured))
        asyncio.run(bridge._sse_bus_publish("sess_missing", {"type": "u6_signal.v2.published"}))
        self.assertEqual(captured, [])

    def test_directed_publish_falls_back_to_global_sink(self) -> None:
        """方案C 全局单连（登记在 "" 键）下，定向治理事件须投递到全局连接——客户端
        GlobalEventStream 按事件 sessionID 路由到正确会话。不得入待投队列（方案C 下
        按会话订阅永不建立，入队即死信，2026-08-28 ④-a 活测卡片不可见事故）。"""
        captured_global: list = []
        captured_other: list = []
        bridge._active_sse_sinks[""].add(self._fake_sink(captured_global))
        bridge._active_sse_sinks["sess_other"].add(self._fake_sink(captured_other))

        asyncio.run(bridge._sse_bus_publish(
            "sess_probe",
            {"type": "u6_signal.v2.published", "sessionID": "sess_probe", "id": "sig_probe"}
        ))

        self.assertEqual(len(captured_global), 1, "全局连接应收到定向治理事件（客户端按 sessionID 路由）")
        self.assertEqual(captured_other, [], "其他命名会话不得收到")
        payload = json.loads(captured_global[0].decode("utf-8")[len("data: "):])
        self.assertEqual(payload["id"], "sig_probe")
        self.assertEqual(
            len(bridge._pending_governance_events.get("sess_probe", ())), 0,
            "存在全局连接时不得入待投队列"
        )

    # ---- P1 事件归属寻址（2026-09-01，变更文档 20260901_模块0_P1事件归属寻址.md） ----
    # 冻结条款：20260831 §二 P1-3——桥接 session_id 参数必须注入载荷（sessionID 键），
    # 保证四端任何一端的消费者都能自校验；缺键载荷在客户端 dispatch 走广播分支（F-Q 根因）。

    def test_directed_publish_injects_session_id_into_payload(self) -> None:
        """P1-3：定向发布的治理事件载荷必须带 sessionID 键（先红：修复前只选 sink 不注入）。"""
        captured: list = []
        bridge._active_sse_sinks["sess_a"].add(self._fake_sink(captured))

        asyncio.run(bridge._sse_bus_publish(
            "sess_a",
            {"type": "subagent-start", "childSessionId": "ses_child_p1", "parentSessionId": "sess_a"}
        ))

        self.assertEqual(len(captured), 1)
        payload = json.loads(captured[0].decode("utf-8")[len("data: "):])
        self.assertEqual(
            payload.get("sessionID"), "sess_a",
            "P1-3: 载荷必须注入 sessionID（客户端 GlobalEventStream 按此键定向，缺键即广播）",
        )

    def test_pending_queue_events_carry_session_id(self) -> None:
        """P1-3/P1-4：无订阅入待投队列的事件也必须带 sessionID——补投重放只透传不具现的前提。"""
        asyncio.run(bridge._sse_bus_publish(
            "sess_pending", {"type": "subagent-start", "childSessionId": "ses_child_pending"}
        ))

        queued = list(bridge._pending_governance_events.get("sess_pending", ()))
        self.assertEqual(len(queued), 1, "无任何订阅时应入待投队列（T-04）")
        self.assertEqual(
            queued[0].get("sessionID"), "sess_pending",
            "P1-3: 待投队列事件必须带 sessionID，补投重放不得退化为缺键广播",
        )

    def test_publish_does_not_overwrite_existing_session_id(self) -> None:
        """P1-3：已有 sessionID 键的事件不被覆盖（setdefault 语义）。"""
        captured: list = []
        bridge._active_sse_sinks["sess_a"].add(self._fake_sink(captured))

        asyncio.run(bridge._sse_bus_publish(
            "sess_a", {"type": "subagent-start", "sessionID": "ses_origin", "childSessionId": "ses_child_o"}
        ))

        payload = json.loads(captured[0].decode("utf-8")[len("data: "):])
        self.assertEqual(payload.get("sessionID"), "ses_origin", "已有键不得被 session_id 参数覆盖")

    def test_unowned_publish_does_not_inject_session_id(self) -> None:
        """P1-4 边界：无归属（空 session_id）广播事件不注入 sessionID，广播语义保持。"""
        captured: list = []
        bridge._active_sse_sinks["sess_a"].add(self._fake_sink(captured))

        asyncio.run(bridge._sse_bus_publish("", {"type": "subagent-start", "childSessionId": "ses_child_u"}))

        self.assertEqual(len(captured), 1)
        payload = json.loads(captured[0].decode("utf-8")[len("data: "):])
        self.assertNotIn("sessionID", payload, "无归属事件不得伪造 sessionID（显式广播语义）")


# ---- f35（2026-11-09）：受限 U6 信号注入路由 POST /api/u6/signal --------------------
# 加法式接线：仅 root_pacing 白名单（notification + payload.kind=root_pacing）；
# 鉴权沿用 X-Eureka-Mode-Token；临时端口 + 临时令牌文件，不触 8770。


class TestBridgeU6SignalRoute(_BridgeTestCase):
    def setUp(self) -> None:
        super().setUp()
        self._captured: list = []
        self._old_sinks = {sid: set(sinks) for sid, sinks in bridge._active_sse_sinks.items()}
        self._old_pending = {sid: list(q) for sid, q in bridge._pending_governance_events.items()}
        bridge._active_sse_sinks.clear()
        bridge._pending_governance_events.clear()
        self._old_env_token_path = os.environ.get(bridge._mode_control.TOKEN_PATH_ENV)
        self._old_env_token = os.environ.get(bridge._mode_control.TOKEN_ENV)
        self._old_token = bridge._mode_control._token
        self._token_dir = tempfile.mkdtemp(prefix="f35_u6_signal_")
        os.environ[bridge._mode_control.TOKEN_PATH_ENV] = os.path.join(
            self._token_dir, "bridge_mode_token"
        )
        os.environ[bridge._mode_control.TOKEN_ENV] = "f35-u6-signal-test-token"
        bridge._mode_control._token = None

    def tearDown(self) -> None:
        bridge._active_sse_sinks.clear()
        bridge._active_sse_sinks.update(self._old_sinks)
        bridge._pending_governance_events.clear()
        for sid, events in self._old_pending.items():
            bridge._pending_governance_events[sid].extend(events)
        for env_name, old_value in (
            (bridge._mode_control.TOKEN_PATH_ENV, self._old_env_token_path),
            (bridge._mode_control.TOKEN_ENV, self._old_env_token),
        ):
            if old_value is None:
                os.environ.pop(env_name, None)
            else:
                os.environ[env_name] = old_value
        bridge._mode_control._token = self._old_token
        shutil.rmtree(self._token_dir, ignore_errors=True)
        super().tearDown()

    def _sink(self) -> object:
        target = self._captured

        class _Sink:
            def write(self, data: bytes) -> None:
                target.append(data)

            def flush(self) -> None:
                pass

        return _Sink()

    def _root_pacing_signal(self, **overrides: Any) -> dict:
        signal = {
            "signal_id": "root-pacing:ses_root:1:1700000000000",
            "signal_type": "notification",
            "level": "L2",
            "session_id": "ses_root",
            "parent_session_id": None,
            "payload": {"kind": "root_pacing", "attempt": 1, "root_session_id": "ses_root"},
            "created_at": "2026-11-09T00:00:00+00:00",
        }
        signal.update(overrides)
        return signal

    def _post_signal(self, body: dict, token: Optional[str] = "f35-u6-signal-test-token"):
        headers = {"X-Eureka-Mode-Token": token} if token is not None else {}
        return self.client.post(f"{self.bridge_url}/api/u6/signal", json=body, headers=headers)

    def test_root_pacing_signal_injected_to_target_session(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        resp = self._post_signal(self._root_pacing_signal())
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["data"]["delivered"])
        self.assertEqual(len(self._captured), 1, "定向会话应收到一帧 u6_signal.v2.published")
        frame = json.loads(self._captured[0].decode("utf-8")[len("data: "):])
        self.assertEqual(frame["type"], "u6_signal.v2.published")
        self.assertEqual(frame["id"], "root-pacing:ses_root:1:1700000000000")
        self.assertEqual(frame["sessionID"], "ses_root")
        self.assertEqual(frame["data"]["payload"]["kind"], "root_pacing")
        self.assertNotIn("content", frame["data"]["payload"], "root_pacing 信号不携带 content（不弹 toast）")

    def test_missing_or_bad_token_forbidden(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        resp = self._post_signal(self._root_pacing_signal(), token=None)
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self._captured, [], "无令牌不得注入任何帧")

        resp = self._post_signal(self._root_pacing_signal(), token="wrong-token")
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(self._captured, [])

    def test_whitelist_rejects_non_root_pacing_notification(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        body = self._root_pacing_signal(payload={"content": "普通通知"})
        resp = self._post_signal(body)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self._captured, [], "非 root_pacing payload 不得注入")

    def test_whitelist_rejects_non_notification_signal_type(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        body = self._root_pacing_signal(signal_type="governance_status")
        resp = self._post_signal(body)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self._captured, [])

    def test_missing_required_fields_rejected(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        for field_name in ("signal_id", "session_id"):
            body = self._root_pacing_signal()
            body.pop(field_name)
            resp = self._post_signal(body)
            self.assertEqual(resp.status_code, 400, f"缺少 {field_name} 应 400")
        self.assertEqual(self._captured, [])

    def test_malformed_signal_type_is_400_not_500(self) -> None:
        bridge._active_sse_sinks["ses_root"].add(self._sink())
        body = self._root_pacing_signal(signal_type=["notification"])
        resp = self._post_signal(body)
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self._captured, [])

    def test_pending_queue_fallback_when_no_sink(self) -> None:
        # 无活跃订阅且无全局连接 → 进每会话待投队列（与既有 U6 投递同语义）。
        resp = self._post_signal(self._root_pacing_signal())
        self.assertEqual(resp.status_code, 200)
        pending = bridge._pending_governance_events.get("ses_root", ())
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0]["type"], "u6_signal.v2.published")


# ---- 9. S3a Task 3：EC-7 请示闸门桥接 E2E（mock 核全链路） -------------------------
# 闭环（S4.5 T8 A1/A8 迁移后）：permission.v2.asked（主链路写 public/**）→ U3 求值
# deny（不注入请示）/ ask（U6 question_card 信号）→ 治理上交 submit → U6
# question_card（source=governance_submission）经 SSE 信封 u6_signal.v2.published
# 注入主线流 →（模拟人类）reply（含 question_id）→ 账本结算 + u6.resolve 唤醒钩子。


class _Ec7MockKernelHandler(_MockKernelHandler):
    """mock 核变体：SSE 事件序列含主链路写 public/** 的 permission.v2.asked。

    permission 帧后延时 0.5s：给桥接 question 呈现事件注入（create_task）时间，
    确保 question 帧在 step.ended 前写入 SSE 主线流（避免注入 task 晚于回合结束）。
    事件形状为新 API {id, type, properties}（U0 归一后 data 存在，下游消费不变）。
    """

    SSE_EVENTS = [
        {"id": "evt_1", "type": "session.next.text.delta", "sessionID": "ses_mock", "properties": {"sessionID": "ses_mock", "delta": "准备修改契约"}},
        {"id": "evt_2", "type": "permission.v2.asked", "sessionID": "ses_mock", "properties": {"id": "per_ec7", "action": "write", "resources": ["public/schema/x.json"]}},
        {"id": "evt_3", "type": "session.next.step.ended", "sessionID": "ses_mock", "properties": {"sessionID": "ses_mock", "finish": "stop"}},
    ]

    def do_GET(self) -> None:
        self._record()
        path = self.path.split("?", 1)[0]
        if path in ("/event", "/api/event"):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            events = list(_Ec7MockKernelHandler.SSE_EVENTS)
            items = (self._raw_native_rows(events) if path == "/api/event" else events)
            for ev in items:
                self.wfile.write(("data: " + json.dumps(ev, ensure_ascii=False) + "\n\n").encode("utf-8"))
                self.wfile.flush()
                time.sleep(0.05)
                if ev["type"] == "permission.v2.asked":
                    time.sleep(0.5)  # question 呈现事件注入窗口（竞态修复）
            return
        self._send_json(404, {"error": "mock kernel 404"})


class _Ec7MemoryLedger:
    """内存 U1 治理事件日志（U2/U3 set_ledger 协议：append + replay）。"""

    def __init__(self) -> None:
        self.events: list[dict] = []

    def append(self, event: dict) -> None:
        self.events.append(event)

    def replay(self, checkpoint_ref: str) -> list[dict]:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]


class TestBridgeEc7AskGate(unittest.TestCase):
    """桥接 U6 信号通路 E2E（mock 核）：submit → question_card SSE 信封 → reply → 闭环。

    S4.5 T8（A1 改道）：consumer signal_gateway 注入真实 u6 模块 + set_delivery
    桥接真实投递通道——治理上交经 U6 publish 全链投递，question_card 以 SSE 信封
    u6_signal.v2.published 进入主线流（TS 消费形态对齐）；本类即「生产注入改道 +
    决策回传对齐」的机械化 E2E 证据（等待 SSE 消费或直接读 _publish 观测）。
    """

    @classmethod
    def setUpClass(cls) -> None:
        cls.tmpdir = tempfile.mkdtemp(prefix="bridge_ec7_")
        cls.mem_ledger = _Ec7MemoryLedger()  # 内存 U1（实例注入 U2/U3/U6）
        # 1. mock 核（EC-7 事件序列）
        cls.kernel_server = _start_server(_Ec7MockKernelHandler)
        cls.kernel_url = f"http://127.0.0.1:{cls.kernel_server.server_address[1]}"
        cls._old_base_url = kernel.KERNEL_BASE_URL
        cls._old_delay = kernel.RECONNECT_BASE_DELAY
        cls._old_max_retries = kernel.MAX_RECONNECT_ATTEMPTS
        cls._old_transport = kernel.KERNEL_TRANSPORT
        kernel.KERNEL_BASE_URL = cls.kernel_url
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        kernel.MAX_RECONNECT_ATTEMPTS = 3
        _MockKernelHandler.captured.clear()
        _MockKernelHandler.fail_paths.clear()
        # 2. 治理消费者接线：U3 + mock ledger + bus_publish_fn = 桥接真实 SSE 注入
        #    + S4.5 T8：signal_gateway = 真实 u6 模块（set_ledger/set_delivery 同步
        #    接线——A1 改道全链：submit → u6.publish → SSE 信封注入主线流）。
        import 模块0_核适配层.u0_governance_consumer as gov
        from 模块6_人机信号网关 import u6_human_signal_gateway

        cls.gov = gov
        cls.u6 = u6_human_signal_gateway
        cls._old_u6_ledger = getattr(u6_human_signal_gateway, "_LEDGER", None)
        cls._old_u6_delivery = getattr(u6_human_signal_gateway, "_DELIVERY", None)
        u6_human_signal_gateway.set_ledger(cls.mem_ledger)
        u6_human_signal_gateway.set_delivery(bridge._u6_delivery_channel())
        bridge.set_signal_gateway(u6_human_signal_gateway)
        gov.configure(
            stage_id="S3a",
            anchors_dir=cls.tmpdir,
            homura_mode="direct",
            bus_publish_fn=bridge._sse_bus_publish,
            signal_gateway=u6_human_signal_gateway,
        )
        gov._STATE["ledger"] = cls.mem_ledger
        gov._STATE["main_agent"] = "eureka"
        gov._PENDING_ASK.clear()
        gov._SEEN_EVENT_IDS.clear()
        # S3a Task 6：批准后 Geass 接管写入——注入 mock 拉起，防 Geass spawn 的
        # POST /api/session 污染 mock 核"最近请求"记录（_last_kernel_request 断言）。
        async def _mock_spawn(config: dict) -> object:
            return type("Handle", (), {
                "agent_id": config.get("id", "geass"),
                "session_id": "ses_geass_bridge",
                "status": "running",
            })()

        async def _mock_send_prompt(session_id: str, prompt: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _mock_spawn
        gov._STATE["send_prompt_fn"] = _mock_send_prompt
        gov._STATE["ready"] = False
        assert gov._ensure_ready(), "治理消费者应接线成功（含 U3）"
        # 3. 起桥接
        cls.bridge_server = bridge.create_bridge_server("127.0.0.1", 0)
        cls.bridge_server._native_pump = None
        threading.Thread(target=cls.bridge_server.serve_forever, daemon=True).start()
        cls.bridge_url = f"http://127.0.0.1:{cls.bridge_server.server_address[1]}"
        cls.client = httpx.Client(trust_env=False, timeout=10.0)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.gov._PENDING_ASK.clear()
        cls.gov._STATE["bus_publish_fn"] = None
        cls.gov._STATE["signal_gateway"] = None
        cls.gov._STATE["ledger"] = None
        cls.gov._STATE["spawn_fn"] = None
        cls.gov._STATE["send_prompt_fn"] = None
        cls.gov._STATE["ready"] = False
        # S4.5 T8：复位桥接/网关全局注入（防跨类污染）
        bridge._SIGNAL_GATEWAY = None
        cls.u6._LEDGER = cls._old_u6_ledger
        cls.u6._DELIVERY = cls._old_u6_delivery
        cls.u6._SEEN_SIGNAL_IDS.clear()
        cls.u6._PENDING_ASK.clear()
        if getattr(cls, "client", None):
            cls.client.close()
        if cls.bridge_server:
            cls.bridge_server.shutdown()
            cls.bridge_server.server_close()
        if cls.kernel_server:
            cls.kernel_server.shutdown()
            cls.kernel_server.server_close()
        kernel.KERNEL_BASE_URL = cls._old_base_url
        kernel.KERNEL_TRANSPORT = cls._old_transport
        kernel.RECONNECT_BASE_DELAY = cls._old_delay
        kernel.MAX_RECONNECT_ATTEMPTS = cls._old_max_retries
        shutil.rmtree(cls.tmpdir, ignore_errors=True)

    def setUp(self) -> None:
        self.mem_ledger.events.clear()
        self.gov._PENDING_ASK.clear()
        self.gov._SEEN_EVENT_IDS.clear()

    def _consume_sse(self) -> list[dict]:
        """消费桥接 SSE 流直至 step.ended（TS invoke 等价消费者），返回全部事件。"""
        received: list[dict] = []
        with self.client.stream("GET", f"{self.bridge_url}/api/event?session_id=ses_mock") as resp:
            self.assertEqual(resp.status_code, 200)
            data_lines: list[str] = []
            for line in resp.iter_lines():
                if line == "" and data_lines:
                    event = json.loads("\n".join(data_lines))
                    data_lines = []
                    received.append(event)
                    if event.get("type") == "session.next.step.ended":
                        break
                elif line.startswith("data:"):
                    data_lines.append(line[len("data:"):].lstrip())
        return received

    def test_main_agent_contract_write_denied_no_question(self) -> None:
        """E2E：主链路写契约 → deny（桥接落 deny 账，不注入 question 呈现事件）。

        S3a 语义变更（2026-08-14）：E4 升级 ask 废除，主链路写契约直接 deny（硬拒绝
        兜底，反馈引导走 governance_submit 上交），不再注入 EC-7 请示卡（旧语义批准后
        reply once 放行主线程自己写 = 双写根因）。
        """
        events = self._consume_sse()
        types = [ev["type"] for ev in events]
        self.assertIn("permission.v2.asked", types, "mock 核应发 permission.v2.asked")
        self.assertNotIn("question.v2.asked", types, "主链路写契约应 deny，不再注入 question")

        # deny 落 U1（source=规则引擎，closure_status=已闭合）
        self.assertEqual(len(self.mem_ledger.events), 1, "deny 应落 U1 一条")
        deny_evt = self.mem_ledger.events[0]
        self.assertEqual(deny_evt["event_type"], "permission_裁决")
        self.assertEqual(deny_evt["source"], "规则引擎")
        self.assertEqual(deny_evt["decision"], "deny")
        self.assertEqual(deny_evt["closure_status"], "已闭合")

    def _last_kernel_request(self) -> dict:
        return _MockKernelHandler.captured[-1]

    def test_submit_wait_true_blocks_until_approved(self) -> None:
        """wait=true：submit 端点阻塞直到人类裁决完成，返回 approved 最终信号。

        S3a 增量（2026-08-15）：阻塞语义落在端点层（不依赖发起方式）。submit 在
        线程 A 阻塞轮询，主线程裁决批准后 submit 返回 approved（Geass 接管执行）。
        """
        result_holder: dict = {}
        submission_id = "sub_wait_%d" % time.time_ns()

        def _do_submit() -> None:
            try:
                resp = self.client.post(
                    f"{self.bridge_url}/api/governance/submit",
                    json={
                        "submission_type": "contract",
                        "submission_id": submission_id,
                        "initiator": "eureka",
                        "target": "public/schema/x.json",
                        "what": "wait 阻塞测试",
                        "why": "验证端点阻塞语义",
                        "excluded_alternatives": [],
                        "contract": {"semver": "1.0.0", "impact": "test"},
                        "session_id": "ses_mock",
                        "wait": True,
                    },
                    timeout=30,
                )
                result_holder["status"] = resp.status_code
                result_holder["json"] = resp.json()
            except Exception as exc:  # noqa: BLE001 —— 测试收集
                result_holder["error"] = exc

        t = threading.Thread(target=_do_submit, daemon=True)
        t.start()
        time.sleep(0.5)
        # 人类批准不是终态；必须收到治理代理的真实执行回执后才释放 wait=true。
        resp = self.client.post(
            f"{self.bridge_url}/api/governance/submission/{submission_id}/reply",
            json={"decision": "allow", "rationale": "批准"},
            timeout=10,
        )
        self.assertEqual(resp.status_code, 200)
        time.sleep(0.2)
        self.assertTrue(t.is_alive(), "批准后、执行回执前不得结束 wait=true")
        resp = self.client.post(
            f"{self.bridge_url}/api/governance/submission/{submission_id}/execution",
            json={"succeeded": True, "evidence": ["md5:test"]},
            timeout=10,
        )
        self.assertEqual(resp.status_code, 200)
        t.join(timeout=20)
        self.assertFalse(t.is_alive(), "真实终态回执后 submit 应返回")
        self.assertNotIn("error", result_holder, "submit 不应异常：%s" % result_holder.get("error"))
        self.assertEqual(result_holder["status"], 200)
        data = result_holder["json"]["data"]
        self.assertEqual(data["ok"], True)
        self.assertEqual(data["status"], "execution_succeeded")
        self.assertEqual(data["dispatch"]["agent"], "Geass")

    def test_wait_true_uses_bounded_terminal_wait(self) -> None:
        """wait=true 必须有上限失败关闭（T-12 修复后语义，2026-08-27）：GOVERNANCE_WAIT_TIMEOUT_S=300 与核读超时对齐，超时返 504；旧「无上限等待」契约即 T-12 槽位泄漏缺陷本身，已废止。"""
        import inspect

        source = inspect.getsource(bridge._BridgeHandler._handle_governance_submit)
        self.assertIn("GOVERNANCE_WAIT_TIMEOUT_S", source)
        self.assertNotIn("submission_id, None", source)

    def test_submit_wait_true_rejected_releases_waiter(self) -> None:
        """wait=true 拒绝：跨过多个 idle 周期后返回 rejected，生命周期计数归零。"""
        result_holder: dict = {}
        submission_id = "sub_wait_reject_%d" % time.time_ns()

        def _do_submit() -> None:
            try:
                resp = self.client.post(
                    f"{self.bridge_url}/api/governance/submit",
                    json={
                        "submission_type": "contract",
                        "submission_id": submission_id,
                        "initiator": "eureka",
                        "target": "public/schema/x.json",
                        "what": "wait 拒绝测试",
                        "why": "验证长等待拒绝终态",
                        "excluded_alternatives": [],
                        "contract": {"semver": "1.0.0", "impact": "test"},
                        "session_id": "ses_mock",
                        "wait": True,
                    },
                    timeout=30,
                )
                result_holder["status"] = resp.status_code
                result_holder["json"] = resp.json()
            except Exception as exc:  # noqa: BLE001
                result_holder["error"] = exc

        t = threading.Thread(target=_do_submit, daemon=True)
        t.start()
        time.sleep(0.2)
        self.assertTrue(t.is_alive(), "没有人类裁决时 wait=true 必须持续等待")

        resp = self.client.post(
            f"{self.bridge_url}/api/governance/submission/{submission_id}/reply",
            json={"decision": "deny", "rationale": "影响范围不清晰"},
            timeout=10,
        )
        self.assertEqual(resp.status_code, 200)
        t.join(timeout=10)
        self.assertFalse(t.is_alive())
        self.assertNotIn("error", result_holder)
        data = result_holder["json"]["data"]
        self.assertEqual(data["status"], "rejected")
        self.assertEqual(data["decision"]["rationale"], "影响范围不清晰")

    def test_submit_without_session_id_is_rejected(self) -> None:
        """匿名治理上交必须失败关闭，不能产生可误投递的请示卡。"""
        resp = self.client.post(
            f"{self.bridge_url}/api/governance/submit",
            json={
                "submission_type": "contract",
                "submission_id": "sub_anonymous",
                "initiator": "eureka",
                "target": "public/schema/x.json",
                "what": "匿名提交",
                "why": "验证失败关闭",
                "excluded_alternatives": [],
                "contract": {"semver": "1.0.0", "impact": "test"},
            },
            timeout=10,
        )
        self.assertEqual(resp.status_code, 400)
        self.assertIn("session_id", resp.json()["error"]["message"])
        self.assertEqual(self.gov.query_submission_status("sub_anonymous")["status"], "unknown")

    def test_submit_wait_false_immediate_submitted(self) -> None:
        """wait=false：持久受理后立即返回 awaiting_human，不阻塞。"""
        resp = self.client.post(
            f"{self.bridge_url}/api/governance/submit",
            json={
                "submission_type": "contract",
                "submission_id": "sub_nowait1",
                "initiator": "eureka",
                "target": "public/schema/x.json",
                "what": "非阻塞测试",
                "why": "验证受理即返回",
                "excluded_alternatives": [],
                "contract": {"semver": "1.0.0", "impact": "test"},
                "session_id": "ses_mock",
            },
            timeout=10,
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["ok"], True)
        self.assertEqual(data["status"], "awaiting_human")
        self.assertEqual(data["submission_id"], "sub_nowait1")
        self.assertEqual(
            self.gov.query_submission_status("sub_nowait1")["status"], "awaiting_human"
        )


class TestResolvePendingU6Semantics(unittest.TestCase):
    """任务2（D1 彻底幂等）：桥接 `_resolve_pending_u6_question` 返回结构化处置语义。

    变更文档 20260914_模块0_显式上报补归属与U6幂等.md §2.2。修复前返回 None（含糊，
    与「无匹配」不可分辨）；修复后返回 resolved / not_applicable / unavailable。
    """

    def setUp(self) -> None:
        self._old_gateway = bridge._SIGNAL_GATEWAY

    def tearDown(self) -> None:
        bridge._SIGNAL_GATEWAY = self._old_gateway

    class _FakeGateway:
        """鸭子类型 U6 出口：notify 满足 set_signal_gateway 校验，resolve 可配返回。"""

        def __init__(self, resolve_result: bool) -> None:
            self._resolve_result = resolve_result
            self.resolve_calls: list = []

        def notify(self, level: str, content: str, session_id=None) -> None:  # noqa: D401
            return None

        def resolve(self, question_id: str, decision) -> bool:
            self.resolve_calls.append((question_id, decision))
            return self._resolve_result

    def test_not_applicable_when_no_pending(self) -> None:
        """无匹配 pending（resolve 返回 False）→ 明确语义 not_applicable（非含糊 False）。"""
        gateway = self._FakeGateway(resolve_result=False)
        bridge._SIGNAL_GATEWAY = gateway
        status = bridge._resolve_pending_u6_question("q-nonexistent", "allow")
        self.assertEqual(status, "not_applicable")
        self.assertEqual(len(gateway.resolve_calls), 1, "钩子仍应调用 resolve 一次（幂等空操作在网关内）")

    def test_resolved_when_woken(self) -> None:
        """命中 pending ask 并唤醒（resolve 返回 True）→ resolved。"""
        bridge._SIGNAL_GATEWAY = self._FakeGateway(resolve_result=True)
        self.assertEqual(bridge._resolve_pending_u6_question("q-any", "allow"), "resolved")

    def test_unavailable_when_gateway_missing_resolve(self) -> None:
        """网关未注入 / 缺 resolve → unavailable（降级跳过，不阻断结算链）。"""
        bridge._SIGNAL_GATEWAY = None
        self.assertEqual(bridge._resolve_pending_u6_question("q-any", "allow"), "unavailable")

    def test_blank_question_id_is_noop(self) -> None:
        """空 question_id → 直接 not_applicable（不调用 resolve）。"""
        gateway = self._FakeGateway(resolve_result=True)
        bridge._SIGNAL_GATEWAY = gateway
        self.assertEqual(bridge._resolve_pending_u6_question("", "allow"), "not_applicable")
        self.assertEqual(gateway.resolve_calls, [])


class TestHealthzB7Contract(unittest.TestCase):
    """f37 W3B：healthz `b7` add-only 块（W5 D1 严格 ISO / D2 legacy 未启用语义）。

    独立起一台桥（healthz 不触核），以真实 HTTP 验证消费面形状与 HTTP 200。
    """

    def setUp(self) -> None:
        self._tmp = tempfile.mkdtemp(prefix="b7_healthz_http_")
        self._env_patch = mock.patch.dict(
            os.environ,
            {"EUREKA_B7_DIR": self._tmp, "EUREKA_B7_ENGINE": "ldr"},
            clear=False,
        )
        self._env_patch.start()
        self.server = bridge.create_bridge_server("127.0.0.1", 0)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%d" % self.server.server_address[1]

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)
        self._env_patch.stop()
        shutil.rmtree(self._tmp, ignore_errors=True)

    def _status(self, **overrides: Any) -> dict:
        doc = {
            "state": "running",
            "lagMs": 12,
            "queueDepth": 0,
            "coalesced": 0,
            "annotationsEmitted": 0,
            "persistentInconsistencies": 12,
            "supportedCount": 0,
            "watermark": {"last_seq": 1, "committed_bytes": 2},
            "integrity": "ok",
            # f37 W7 D3：healthz 新增 worker pid 存活判定 → 健康态 fixture 必须用存活 PID。
            "pid": os.getpid(),
            "startedAt": "2026-10-29T00:00:00+00:00",
        }
        doc.update(overrides)
        return doc

    def _write_status(self, doc: dict) -> None:
        with open(os.path.join(self._tmp, "status.json"), "w", encoding="utf-8") as handle:
            json.dump(doc, handle, ensure_ascii=False)

    def _healthz(self) -> tuple:
        response = httpx.get(self.base + "/healthz", timeout=5.0)
        return response.status_code, response.json()["data"]

    def test_ldr_missing_status_reports_failed_and_http_200(self) -> None:
        status_code, data = self._healthz()
        self.assertEqual(status_code, 200)
        block = data.get("b7")
        self.assertIsNotNone(block, "ldr 无 status = worker 缺失（真实故障），必须有 failed 块")
        self.assertEqual(block["state"], "failed")
        self.assertEqual(block["integrity"], "failed")
        self.assertEqual(block["pid"], 0)
        self.assertEqual(block["startedAt"], "")

    def test_legacy_missing_status_omits_b7_block(self) -> None:
        os.environ["EUREKA_B7_ENGINE"] = "legacy"
        status_code, data = self._healthz()
        self.assertEqual(status_code, 200)
        self.assertNotIn("b7", data, "legacy 未启用且无 status → 省略 b7（未启用 ≠ failed）")
        for field in ("pid", "uptimeMs", "version", "startedAt"):
            self.assertIn(field, data)

    def test_started_at_z_suffix_normalized(self) -> None:
        self._write_status(self._status(startedAt="2026-10-29T00:00:00Z"))
        status_code, data = self._healthz()
        self.assertEqual(status_code, 200)
        self.assertEqual(data["b7"]["startedAt"], "2026-10-29T00:00:00+00:00")
        self.assertEqual(data["b7"]["pid"], os.getpid())

    def test_started_at_space_separator_rejected_as_failed(self) -> None:
        self._write_status(self._status(startedAt="2026-10-29 00:00:00+00:00"))
        status_code, data = self._healthz()
        self.assertEqual(status_code, 200)
        self.assertEqual(data["b7"]["state"], "failed")
        self.assertEqual(data["b7"]["startedAt"], "", "非法 startedAt 不得原样透传")

    def test_normal_status_keeps_eleven_fields(self) -> None:
        self._write_status(self._status())
        status_code, data = self._healthz()
        self.assertEqual(status_code, 200)
        block = data["b7"]
        for field in bridge._B7_BLOCK_FIELDS:
            self.assertIn(field, block)
        self.assertEqual(block["state"], "running")
        self.assertEqual(block["lagMs"], 12)
        self.assertEqual(block["persistentInconsistencies"], 12)
        self.assertEqual(block["supportedCount"], 0)
        self.assertEqual(block["watermark"], {"last_seq": 1, "committed_bytes": 2})


if __name__ == "__main__":
    unittest.main(verbosity=2)
