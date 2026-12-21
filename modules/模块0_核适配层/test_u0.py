# -*- coding: utf-8 -*-
"""U0 核适配层自测脚本（mock SSE 事件，不依赖真实核）。

运行方式：在模块目录下执行 `python test_u0.py`。

验证范围：
1. 6 个 async 函数 + 5 个异常 + 类型可导入
2. SSE→TextStreamPart 映射器对核心 9 种 type 转换正确
3. permission.v2.asked / question.v2.asked 不入 TextStreamPart 流（走 U3 独立通道）
4. HTTP 交互函数（create_session / send_prompt / reply_permission /
   reply_question / spawn_subagent）经 httpx.MockTransport 验证请求与异常映射
5. SSE 断连自动重连：重连恢复 / 重连耗尽抛 KernelConnectionError / 超时抛 KernelTimeoutError
"""

import asyncio
import json
import os
import sys
import tempfile
import types
import unittest
import uuid
from datetime import datetime
from typing import Any, Callable, Optional
from unittest import mock

import httpx

# 以包方式导入（保证 u0 包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层 as u0  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402
import 模块0_核适配层.sse_mapper as mapper  # noqa: E402
import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402

SSE_HEADERS = {"content-type": "text/event-stream"}


# ---- 工具 ----------------------------------------------------------------------


def _event(etype: str, **data: Any) -> dict:
    """构造符合 opencode 事件帧形状的 mock 事件（payload 在 data 内）。"""
    return {"type": etype, "sessionID": "ses_test", "data": {"sessionID": "ses_test", **data}}


def _capture_async_handler(captured: dict) -> Callable[[httpx.Request], httpx.Response]:
    """构造记录请求的 MockTransport handler（返回 200 JSON，可用 captured["override"] 覆盖）。

    默认响应对齐新 API（experimental HttpApi）：裸 Session.Info（无 {data} 包裹）。
    """

    def handler(request: httpx.Request) -> httpx.Response:
        captured["method"] = request.method
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content) if request.content else None
        override = captured.get("override")
        if isinstance(override, Exception):
            raise override
        if override is not None:
            return override
        return httpx.Response(200, json={"id": "ses_mock", "sessionID": "ses_mock"})

    return handler


# ---- 1. 导入测试 ---------------------------------------------------------------


class TestImports(unittest.TestCase):
    """闭合判据：6 个函数可导入、5 个异常类完整、类型可构造。"""

    def test_async_functions_importable(self) -> None:
        for name in (
            "subscribe_events",
            "create_session",
            "send_prompt",
            "reply_permission",
            "reply_question",
            # f23 E5b-3（2026-10-17）：U0 契约 2.1.0 add-only 新增（完整 string[][] 回传 + 拒绝）
            "reply_question_answers",
            "reject_question",
            "interrupt_session",
            "fetch_session_messages",
            "spawn_subagent",
        ):
            fn = getattr(u0, name)
            self.assertTrue(callable(fn), f"{name} 应可调用")

    def test_exception_classes_importable(self) -> None:
        for name in (
            "KernelConnectionError",
            "KernelTimeoutError",
            "PermissionReplyError",
            "QuestionReplyError",
            "SubagentSpawnError",
        ):
            cls = getattr(u0, name)
            self.assertTrue(issubclass(cls, Exception), f"{name} 应为 Exception 子类")

    def test_types_constructible(self) -> None:
        handle = u0.AgentHandle(agent_id="gn004", session_id="ses_1", status="running")
        self.assertEqual(handle.agent_id, "gn004")
        self.assertEqual(handle.session_id, "ses_1")
        self.assertEqual(handle.status, "running")

    def test_all_exceptions_raisable(self) -> None:
        for cls in (
            u0.KernelConnectionError,
            u0.KernelTimeoutError,
            u0.PermissionReplyError,
            u0.QuestionReplyError,
            u0.SubagentSpawnError,
        ):
            with self.assertRaises(cls):
                raise cls("test")

    def test_config_exported(self) -> None:
        self.assertEqual(u0.KERNEL_BASE_URL, kernel.KERNEL_BASE_URL)
        self.assertEqual(u0.MAX_RECONNECT_ATTEMPTS, kernel.MAX_RECONNECT_ATTEMPTS)


# ---- 2. SSE→TextStreamPart 映射器测试 -------------------------------------------


class TestSseMapper(unittest.TestCase):
    """闭合判据：核心 9 种 type 转换正确；permission/question 不入文本流。"""

    def test_core_nine_mappings(self) -> None:
        cases = [
            # (事件 type, data 字段, 期望 TextStreamPart)
            (
                "session.next.text.delta",
                {"assistantMessageID": "msg_1", "textID": "t1", "delta": "Hello"},
                {"type": "text-delta", "textDelta": "Hello"},
            ),
            (
                "session.next.text.ended",
                {"assistantMessageID": "msg_1", "textID": "t1", "text": "Hello"},
                {"type": "text-end"},
            ),
            (
                "session.next.reasoning.delta",
                {"assistantMessageID": "msg_1", "reasoningID": "r1", "delta": "思考中"},
                {"type": "reasoning-delta", "textDelta": "思考中"},
            ),
            (
                "session.next.reasoning.ended",
                {"assistantMessageID": "msg_1", "reasoningID": "r1", "text": "思考完"},
                {"type": "reasoning-end"},
            ),
            (
                "session.next.tool.called",
                {"assistantMessageID": "msg_1", "callID": "call_1", "tool": "read", "input": {"path": "/x"}},
                {"type": "tool-call", "toolCallId": "call_1", "toolName": "read", "input": {"path": "/x"}},
            ),
            (
                "session.next.tool.success",
                {"assistantMessageID": "msg_1", "callID": "call_1", "result": "file-content"},
                {"type": "tool-result", "toolCallId": "call_1", "result": "file-content"},
            ),
            (
                "session.next.tool.failed",
                {"assistantMessageID": "msg_1", "callID": "call_1", "error": {"name": "ToolError", "message": "boom"}},
                {"type": "tool-error", "toolCallId": "call_1", "error": {"name": "ToolError", "message": "boom"}},
            ),
            (
                "session.next.step.ended",
                {"assistantMessageID": "msg_1", "finish": "stop", "cost": 0.5, "tokens": {"input": 1, "output": 2}},
                {"type": "finish-step", "finishReason": "stop", "usage": {"input": 1, "output": 2, "cost": 0.5}},
            ),
            (
                "session.next.step.failed",
                {"assistantMessageID": "msg_1", "error": {"name": "StepError", "message": "step failed"}},
                {"type": "error", "error": {"name": "StepError", "message": "step failed"}},
            ),
        ]
        for etype, data, expected in cases:
            with self.subTest(etype=etype):
                result = mapper.map_to_text_stream_part(_event(etype, **data))
                self.assertIsNotNone(result, f"{etype} 应映射为 TextStreamPart")
                self.assertEqual(result, expected)

    def test_permission_question_not_in_text_stream(self) -> None:
        """闭合判据：permission.v2.asked / question.v2.asked 不入 TextStreamPart 流。"""
        permission_event = _event(
            "permission.v2.asked",
            id="per_1",
            action="read",
            resources=["/data"],
            source={"type": "tool", "messageID": "msg_1", "callID": "call_1"},
        )
        question_event = _event(
            "question.v2.asked",
            id="que_1",
            questions=[{"question": "继续?", "header": "继续", "options": [{"label": "是", "description": "d"}]}],
        )
        self.assertIsNone(mapper.map_to_text_stream_part(permission_event))
        self.assertIsNone(mapper.map_to_text_stream_part(question_event))

    def test_control_request_extraction(self) -> None:
        """控制事件经独立通道提取（U3 用），requestID 取自核载荷 id（per_*/que_*）。"""
        permission_event = _event(
            "permission.v2.asked",
            id="per_1",
            action="read",
            resources=["/data"],
        )
        control = mapper.extract_control_request(permission_event)
        self.assertEqual(control["type"], "permission.v2.asked")
        self.assertEqual(control["sessionID"], "ses_test")
        self.assertEqual(control["requestID"], "per_1")
        self.assertEqual(control["data"]["action"], "read")

        question_event = _event("question.v2.asked", id="que_9", questions=[])
        control_q = mapper.extract_control_request(question_event)
        self.assertEqual(control_q["type"], "question.v2.asked")
        self.assertEqual(control_q["requestID"], "que_9")

        # 非 control 事件返回 None
        self.assertIsNone(mapper.extract_control_request(_event("session.next.text.delta", delta="x")))

    def test_classify_event(self) -> None:
        self.assertEqual(mapper.classify_event(_event("session.next.text.delta", delta="x")), mapper.TEXT_EVENT)
        self.assertEqual(mapper.classify_event(_event("permission.v2.asked", id="per_1")), mapper.CONTROL_EVENT)
        self.assertEqual(mapper.classify_event(_event("session.status", status="busy")), mapper.INTERNAL_EVENT)
        self.assertEqual(mapper.classify_event({"type": "server.connected", "data": {}}), mapper.INTERNAL_EVENT)
        self.assertEqual(mapper.classify_event({"type": "whatever.unknown"}), mapper.UNKNOWN_EVENT)
        self.assertEqual(mapper.classify_event("not-a-dict"), mapper.UNKNOWN_EVENT)

    def test_internal_events_map_to_none(self) -> None:
        for etype, data in [
            ("server.connected", {}),
            ("session.status", {"status": "busy"}),
            ("session.next.step.started", {}),
            ("session.next.tool.progress", {"callID": "c1", "progress": 50}),
            ("session.next.prompted", {}),
        ]:
            with self.subTest(etype=etype):
                self.assertIsNone(mapper.map_to_text_stream_part(_event(etype, **data)))

    def test_tool_success_without_result_composes_fields(self) -> None:
        event = _event(
            "session.next.tool.success",
            callID="call_2",
            structured={"output": "x"},
            content=[{"type": "text", "text": "y"}],
            outputPaths=["/out"],
        )
        part = mapper.map_to_text_stream_part(event)
        self.assertEqual(part["type"], "tool-result")
        self.assertEqual(part["toolCallId"], "call_2")
        self.assertEqual(part["result"], {"structured": {"output": "x"}, "content": [{"type": "text", "text": "y"}], "outputPaths": ["/out"]})

    def test_malformed_event_returns_none(self) -> None:
        self.assertIsNone(mapper.map_to_text_stream_part(None))
        self.assertIsNone(mapper.map_to_text_stream_part("str"))


# ---- 3. HTTP 交互函数测试（MockTransport） --------------------------------------


class _TransportTestCase(unittest.IsolatedAsyncioTestCase):
    """基类：注入/恢复 MockTransport 与重连退避参数。"""

    def setUp(self) -> None:
        self._old_transport = kernel.KERNEL_TRANSPORT
        self._old_delay = kernel.RECONNECT_BASE_DELAY
        self._old_max_retries = kernel.MAX_RECONNECT_ATTEMPTS
        kernel.KERNEL_TRANSPORT = None
        kernel.RECONNECT_BASE_DELAY = 0.01
        kernel.MAX_RECONNECT_ATTEMPTS = 3

    def tearDown(self) -> None:
        kernel.KERNEL_TRANSPORT = self._old_transport
        kernel.RECONNECT_BASE_DELAY = self._old_delay
        kernel.MAX_RECONNECT_ATTEMPTS = self._old_max_retries

    def _set_handler(self, handler: Callable[[httpx.Request], httpx.Response]) -> None:
        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)


class TestHttpFunctions(_TransportTestCase):
    async def test_create_session_ok(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        session = await u0.create_session(agent="homura")

        self.assertEqual(session["id"], "ses_mock")
        self.assertEqual(session["agent"], "homura")
        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].endswith("/session"))
        self.assertEqual(captured["body"], {"agent": "homura"})

    async def test_create_session_reuse_existing(self) -> None:
        """会话复用：session_id 非空 + GET /session/:id 200 -> 直接复用，不再 POST /session。"""
        captured: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["method"] = request.method
            captured["url"] = str(request.url)
            captured["body"] = json.loads(request.content) if request.content else None
            self.assertEqual(request.method, "GET", "复用探测应为 GET")
            return httpx.Response(200, json={"id": "ses_existing", "agent": "homura"})

        self._set_handler(handler)

        session = await u0.create_session(session_id="ses_existing", agent="homura")

        self.assertEqual(session["id"], "ses_existing")
        self.assertEqual(session["agent"], "homura")
        self.assertEqual(captured["method"], "GET")
        self.assertTrue(captured["url"].endswith("/session/ses_existing"))
        self.assertIsNone(captured["body"])

    async def test_create_session_reuse_404_creates_new(self) -> None:
        """会话复用回退：GET /session/:id 404（不存在）-> POST /session 新建。"""
        calls: list[tuple] = []

        def handler(request: httpx.Request) -> httpx.Response:
            calls.append((request.method, str(request.url)))
            if request.method == "GET":
                return httpx.Response(404, json={"error": "session not found"})
            return httpx.Response(200, json={"id": "ses_new"})

        self._set_handler(handler)

        session = await u0.create_session(session_id="ses_gone", agent="homura")

        self.assertEqual(session["id"], "ses_new")
        self.assertEqual([c[0] for c in calls], ["GET", "POST"], "应先 GET 探测再 POST 新建")
        self.assertTrue(calls[1][1].endswith("/session"))

    async def test_create_session_minimal_payload(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))
        await u0.create_session()
        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].endswith("/session"))
        self.assertEqual(captured["body"], {})

    async def test_create_session_with_model(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        session = await u0.create_session(
            agent="eureka",
            model={"id": "deepseek-v4-flash", "providerID": "Cherry-deepseek"},
        )

        self.assertEqual(session["id"], "ses_mock")
        self.assertEqual(
            captured["body"],
            {"agent": "eureka", "model": {"id": "deepseek-v4-flash", "providerID": "Cherry-deepseek"}},
        )

    async def test_send_prompt_ok(self) -> None:
        captured: dict = {}
        captured["override"] = httpx.Response(204)  # prompt_async 成功 204 NoContent
        self._set_handler(_capture_async_handler(captured))

        session = await u0.send_prompt("ses_1", "你好，请完成 U0 任务")

        self.assertEqual(session["id"], "ses_1")
        self.assertTrue(captured["url"].endswith("/session/ses_1/prompt_async"))
        self.assertEqual(captured["body"], {"parts": [{"type": "text", "text": "你好，请完成 U0 任务"}]})

    async def test_send_prompt_with_agent_adds_agent_to_payload(self) -> None:
        captured: dict = {"override": httpx.Response(204)}
        self._set_handler(_capture_async_handler(captured))

        await u0.send_prompt("ses_1", "你好", agent="eureka")

        self.assertEqual(
            captured["body"],
            {"parts": [{"type": "text", "text": "你好"}], "agent": "eureka"},
        )

    async def test_send_prompt_validates_args(self) -> None:
        with self.assertRaises(ValueError):
            await u0.send_prompt("", "x")
        with self.assertRaises(ValueError):
            await u0.send_prompt("ses_1", "")

    async def test_reply_permission_ok(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        result = await u0.reply_permission("ses_1", "per_1", "once", message="允许本次")

        self.assertIsNone(result)
        # 新 API：URL 无 sessionID，按 requestID 全局寻址
        self.assertTrue(captured["url"].endswith("/permission/per_1/reply"))
        self.assertEqual(captured["body"], {"reply": "once", "message": "允许本次"})

    async def test_reply_permission_without_message(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))
        await u0.reply_permission("ses_1", "per_1", "reject")
        self.assertEqual(captured["body"], {"reply": "reject"})

    async def test_reply_question_ok(self) -> None:
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        result = await u0.reply_question("ses_1", "que_1", "是")

        self.assertIsNone(result)
        # 新 API：URL 无 sessionID
        self.assertTrue(captured["url"].endswith("/question/que_1/reply"))
        self.assertEqual(captured["body"], {"answers": [["是"]]})

    # ---- f23 E5b-3（2026-10-17）：U0 契约 2.1.0 add-only——
    # 完整 string[][] 回传（多题 × 多选 × 自定义） + reject 出口 ----

    async def test_reply_question_answers_full_string_matrix(self) -> None:
        """多题 × 多选 × 自定义：完整 [[A,B],[custom]] 按原结构透传（不降维）。"""
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        result = await u0.reply_question_answers("ses_1", "que_2", [["A", "B"], ["custom 填空"]])

        self.assertIsNone(result)
        self.assertTrue(captured["url"].endswith("/question/que_2/reply"))
        self.assertEqual(captured["body"], {"answers": [["A", "B"], ["custom 填空"]]})

    async def test_reply_question_answers_validates_args(self) -> None:
        with self.assertRaises(ValueError):
            await u0.reply_question_answers("", "que_2", [["A"]])
        with self.assertRaises(ValueError):
            await u0.reply_question_answers("ses_1", "", [["A"]])
        # 载荷形状非法（非 list[list[str]]）——fail-closed
        with self.assertRaises(ValueError):
            await u0.reply_question_answers("ses_1", "que_2", "不是矩阵")
        with self.assertRaises(ValueError):
            await u0.reply_question_answers("ses_1", "que_2", ["不是内层数组"])
        with self.assertRaises(ValueError):
            await u0.reply_question_answers("ses_1", "que_2", [["A", 2]])  # type: ignore[list-item]

    async def test_reject_question_ok(self) -> None:
        """拒绝出口：POST /question/:rid/reject（无 payload；核侧模型收到 dismissed 继续）。"""
        captured: dict = {}
        self._set_handler(_capture_async_handler(captured))

        result = await u0.reject_question("ses_1", "que_3")

        self.assertIsNone(result)
        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].endswith("/question/que_3/reject"))
        self.assertIsNone(captured["body"])

    async def test_reject_question_validates_args(self) -> None:
        with self.assertRaises(ValueError):
            await u0.reject_question("", "que_3")
        with self.assertRaises(ValueError):
            await u0.reject_question("ses_1", "")

    async def test_reject_question_http_error(self) -> None:
        captured: dict = {"override": httpx.Response(404, json={"error": "not found"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.QuestionReplyError):
            await u0.reject_question("ses_1", "que_x")

    async def test_spawn_subagent_ok(self) -> None:
        captured: dict = {}
        captured["override"] = httpx.Response(200, json={"id": "ses_sub_1"})  # 新 API 裸对象
        self._set_handler(_capture_async_handler(captured))

        config: u0.AgentConfig = {
            "id": "homura",
            "permissions": [{"agent": "homura", "action": "read", "resource": "*", "effect": "allow"}],
            "tools": ["read", "grep"],
            "model": "gpt-4o",
        }
        handle = await u0.spawn_subagent(config)

        self.assertIsInstance(handle, u0.AgentHandle)
        self.assertEqual(handle.agent_id, "homura")
        self.assertEqual(handle.session_id, "ses_sub_1")
        self.assertEqual(handle.status, "running")
        self.assertEqual(captured["body"], {"agent": "homura", "model": {"id": "gpt-4o"}})

    async def test_spawn_subagent_passes_parent_id(self) -> None:
        captured: dict = {}
        captured["override"] = httpx.Response(200, json={"id": "ses_sub_2"})
        self._set_handler(_capture_async_handler(captured))

        await u0.spawn_subagent({"id": "gn004", "parentID": "ses_parent_1"})

        self.assertEqual(captured["body"], {"agent": "gn004", "parentID": "ses_parent_1"})

    async def test_spawn_subagent_missing_id(self) -> None:
        with self.assertRaises(ValueError):
            await u0.spawn_subagent({})

    async def test_create_session_network_error(self) -> None:
        captured: dict = {"override": httpx.ConnectError("connection refused")}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.KernelConnectionError):
            await u0.create_session()

    async def test_create_session_timeout(self) -> None:
        captured: dict = {"override": httpx.ConnectTimeout("connect timeout")}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.KernelTimeoutError):
            await u0.create_session()

    async def test_reply_permission_http_error(self) -> None:
        captured: dict = {"override": httpx.Response(404, json={"error": "not found"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.PermissionReplyError):
            await u0.reply_permission("ses_1", "per_x", "once")

    async def test_reply_question_http_error(self) -> None:
        captured: dict = {"override": httpx.Response(404, json={"error": "not found"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.QuestionReplyError):
            await u0.reply_question("ses_1", "que_x", "是")

    # ---- S3a Task 7 增量：interrupt_session / fetch_session_messages（U0 契约 1.1.0） ----

    async def test_interrupt_session_ok(self) -> None:
        captured: dict = {}
        kernel_response = {
            "success": True,
            "affectedSessionIds": ["ses_1", "ses_child"],
            "targetSessionId": "ses_1",
            "confirmedAt": "2026-11-05T00:00:00.000Z",
        }
        captured["override"] = httpx.Response(200, json=kernel_response)
        self._set_handler(_capture_async_handler(captured))

        result = await u0.interrupt_session("ses_1")

        self.assertEqual(result, kernel_response)
        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].endswith("/session/ses_1/abort"))
        self.assertIsNone(captured["body"])

    async def test_interrupt_session_normalizes_legacy_boolean(self) -> None:
        """旧核仅返回 Boolean ⇒ 归一为对象（不吞响应，保持向后兼容）。"""
        captured: dict = {}
        captured["override"] = httpx.Response(200, json=True)
        self._set_handler(_capture_async_handler(captured))

        result = await u0.interrupt_session("ses_1")

        self.assertEqual(result, {"success": True, "affectedSessionIds": []})

    async def test_interrupt_session_validates_args(self) -> None:
        with self.assertRaises(ValueError):
            await u0.interrupt_session("")

    async def test_interrupt_session_carries_terminal_body(self) -> None:
        """M13 R2-7：显式提供 terminal ⇒ abort optional body {"terminal": ...}。

        内核（M13）abort 端点接受可选 body；U0 只透传 terminal 子集，不构造
        source/owner/sessionId（防伪造）。
        """
        terminal = {
            "frameId": "trm_r2_7",
            "state": "cancelled",
            "cause": "human_terminated",
            "actor": "human",
            "confirmedAt": "2026-10-24T04:00:00.000Z",
        }
        captured: dict = {}
        captured["override"] = httpx.Response(200, json=True)
        self._set_handler(_capture_async_handler(captured))

        await u0.interrupt_session("ses_1", terminal)

        self.assertEqual(captured["method"], "POST")
        self.assertTrue(captured["url"].endswith("/session/ses_1/abort"))
        self.assertEqual(captured["body"], {"terminal": terminal})

    async def test_interrupt_session_without_terminal_keeps_legacy(self) -> None:
        """M13 R2-7：terminal=None（缺省）⇒ 原无 body abort（legacy 逐字兼容）。"""
        captured: dict = {}
        captured["override"] = httpx.Response(200, json=True)
        self._set_handler(_capture_async_handler(captured))

        await u0.interrupt_session("ses_1", None)

        self.assertIsNone(captured["body"])

    async def test_fetch_session_messages_ok(self) -> None:
        captured: dict = {}
        # 新 API：直接数组 Array({info, parts})，无 {data} 包裹
        captured["override"] = httpx.Response(
            200,
            json=[{"info": {"id": "msg_1", "type": "user", "text": "hi", "time": {"created": 1}}, "parts": []}],
        )
        self._set_handler(_capture_async_handler(captured))

        messages = await u0.fetch_session_messages("ses_1")

        self.assertEqual(len(messages), 1)
        self.assertEqual(messages[0]["id"], "msg_1")
        self.assertEqual(messages[0]["type"], "user")
        # user 消息 info.text -> [{type:"text", text}]
        self.assertEqual(messages[0]["content"], [{"type": "text", "text": "hi"}])
        self.assertEqual(messages[0]["time"]["created"], 1)
        self.assertEqual(captured["method"], "GET")
        self.assertTrue(captured["url"].endswith("/session/ses_1/message"))

    async def test_fetch_session_messages_projection_and_desc_order(self) -> None:
        """消息投影归一：info.content 透传 / info.text 包装 / model 透传 / 最新在前倒序。"""
        captured: dict = {}
        # mock 核返回正序（旧在前、新在后）：U0 归一时反转为倒序（最新在前）
        captured["override"] = httpx.Response(
            200,
            json=[
                {
                    "info": {
                        "id": "msg_old",
                        "type": "user",
                        "text": "旧消息",
                        "time": {"created": 100},
                    },
                    "parts": [],
                },
                {
                    "info": {
                        "id": "msg_new",
                        "type": "assistant",
                        "content": [
                            {"type": "text", "text": "新消息"},
                            {"type": "tool", "id": "call_1", "name": "read", "state": {"status": "completed"}},
                        ],
                        "time": {"created": 200},
                        "model": {"id": "deepseek-v4-flash"},
                    },
                    "parts": [],
                },
            ],
        )
        self._set_handler(_capture_async_handler(captured))

        messages = await u0.fetch_session_messages("ses_1")

        self.assertEqual([m["id"] for m in messages], ["msg_new", "msg_old"], "最新在前（倒序）")
        # assistant 消息 content 直接透传（TS 消费 text 的 text 字段 + tool 的 id/name/state）
        self.assertEqual(messages[0]["content"][0], {"type": "text", "text": "新消息"})
        self.assertEqual(messages[0]["content"][1]["type"], "tool")
        self.assertEqual(messages[0]["content"][1]["id"], "call_1")
        self.assertEqual(messages[0]["content"][1]["name"], "read")
        self.assertEqual(messages[0]["model"]["id"], "deepseek-v4-flash")
        # user 消息 text 包装为 content
        self.assertEqual(messages[1]["content"], [{"type": "text", "text": "旧消息"}])
        self.assertEqual(messages[1]["time"]["created"], 100)
        self.assertNotIn("model", messages[1], "user 消息无 model 字段则省略")

    async def test_fetch_session_messages_projects_finish_add_only(self) -> None:
        """B1.2（2026-10-29）：投影 add-only 透传 `info.finish`，缺失/非 str 不伪造。

        桥侧 D2 轮询靠 latest assistant 的 finish 区分每步完成（tool-calls）与回合
        完成（stop）；若投影不携带 finish，真实核路径恒为 None ⇒ B1 判据失效。
        """
        captured: dict = {}
        captured["override"] = httpx.Response(
            200,
            json=[
                {
                    "info": {
                        "id": "msg_assistant",
                        "role": "assistant",
                        "finish": "tool-calls",
                        "time": {"created": 200, "completed": 250},
                    },
                    "parts": [],
                },
                {
                    "info": {
                        "id": "msg_user",
                        "role": "user",
                        "text": "hi",
                        "time": {"created": 100},
                    },
                    "parts": [],
                },
                {
                    "info": {
                        "id": "msg_no_finish",
                        "role": "assistant",
                        "finish": None,
                        "time": {"created": 50},
                    },
                    "parts": [],
                },
            ],
        )
        self._set_handler(_capture_async_handler(captured))

        messages = await u0.fetch_session_messages("ses_1")

        by_id = {m["id"]: m for m in messages}
        self.assertEqual(by_id["msg_assistant"]["finish"], "tool-calls", "finish 必须 add-only 投影")
        self.assertNotIn("finish", by_id["msg_user"], "缺失 finish 不得伪造")
        self.assertNotIn("finish", by_id["msg_no_finish"], "finish 非 str 不得投影")
        # 既有字段不因 add-only 丢失
        self.assertEqual(by_id["msg_assistant"]["time"]["completed"], 250)
        self.assertEqual(by_id["msg_assistant"]["type"], "assistant")

    async def test_fetch_session_messages_non_list_data(self) -> None:
        """核返回非列表（缺失/非法结构）-> 空列表，不抛异常。"""
        captured: dict = {"override": httpx.Response(200, json={})}
        self._set_handler(_capture_async_handler(captured))
        self.assertEqual(await u0.fetch_session_messages("ses_1"), [])

        captured["override"] = httpx.Response(200, json={"data": {}})
        self.assertEqual(await u0.fetch_session_messages("ses_1"), [])

    async def test_fetch_session_messages_validates_args(self) -> None:
        with self.assertRaises(ValueError):
            await u0.fetch_session_messages("")

    async def test_fetch_session_messages_http_error(self) -> None:
        captured: dict = {"override": httpx.Response(404, json={"error": "not found"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.KernelConnectionError):
            await u0.fetch_session_messages("ses_gone")

    async def test_spawn_subagent_http_error(self) -> None:
        captured: dict = {"override": httpx.Response(400, json={"error": "bad agent"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(u0.SubagentSpawnError):
            await u0.spawn_subagent({"id": "ghost-agent"})

    async def test_fetch_busy_session_ids_filters_idle(self) -> None:
        """D-B6-F：busy 全集谓词与 fetch_session_busy 同源（type != idle 才入集）。

        模块内部消费面（不进包 __init__ 导出——与 fetch_session_busy 同例），经
        kernel 模块直取。
        """
        captured: dict = {}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["url"] = str(request.url)
            return httpx.Response(
                200,
                json={
                    "ses_busy": {"type": "busy"},
                    "ses_retry": {"type": "retry"},
                    "ses_idle": {"type": "idle"},
                    "ses_malformed": "not-a-dict",
                },
            )

        self._set_handler(handler)

        ids = await kernel.fetch_busy_session_ids()

        self.assertEqual(sorted(ids), ["ses_busy", "ses_retry"])
        self.assertTrue(captured["url"].endswith("/session/status"))

    async def test_fetch_busy_session_ids_empty_and_non_dict(self) -> None:
        """空表（无处理中会话）-> 空列表；非 dict 形态 -> KernelShapeError 失败关闭。

        T9-B.3 S-1 连带变更（Guardrail ⑥ 论证）：本用例原钉「非 dict 形态 -> []
        不抛异常」，该契约正是 S-1 要修复的 fail-open 缺陷本身（形状漂移被当作
        「无繁忙会话」，与桥 _handle_session_status 声明的 fail-closed 管道矛盾）
        ——改断言属缺陷修复的必然连带而非放宽。空对象表 {} 仍 -> []（合法真空）。
        """
        captured: dict = {}
        # 默认 handler 返回 dict（无 busy 条目）= 合法真空 -> 空列表（原语义保留）
        self._set_handler(_capture_async_handler(captured))
        self.assertEqual(await kernel.fetch_busy_session_ids(), [])

        # 空对象表 = 合法真空（无任何处理中会话）-> 空列表
        captured["override"] = httpx.Response(200, json={})
        self.assertEqual(await kernel.fetch_busy_session_ids(), [])

        # 空 body（200 无内容 → _request_json 返回 None）= 形状漂移 -> 失败关闭
        captured["override"] = httpx.Response(200)
        with self.assertRaises(kernel.KernelShapeError):
            await kernel.fetch_busy_session_ids()

        # 非 dict 形态（JSON 数组）= 形状漂移 -> 失败关闭
        captured["override"] = httpx.Response(200, json=[])
        with self.assertRaises(kernel.KernelShapeError):
            await kernel.fetch_busy_session_ids()

    async def test_fetch_busy_session_ids_http_error(self) -> None:
        """核错误状态 -> KernelConnectionError 上抛（门控侧 fail-closed 承接）。"""
        captured: dict = {"override": httpx.Response(500, json={"error": "boom"})}
        self._set_handler(_capture_async_handler(captured))
        with self.assertRaises(kernel.KernelConnectionError):
            await kernel.fetch_busy_session_ids()


# ---- 4. SSE 订阅与断连重连测试 ---------------------------------------------------


class TestSubscribeEvents(_TransportTestCase):
    async def test_subscribe_reconnect_until_exhausted(self) -> None:
        """闭合判据：断连后自动重连，重试耗尽抛 KernelConnectionError。"""
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            raise httpx.ConnectError("connection refused")

        self._set_handler(handler)
        with self.assertRaises(u0.KernelConnectionError):
            async for _ in u0.subscribe_events():
                pass
        # 初始 1 次 + 重试 MAX_RECONNECT_ATTEMPTS 次 = 共 4 次连接尝试
        self.assertEqual(calls["n"], kernel.MAX_RECONNECT_ATTEMPTS + 1)

    async def test_subscribe_reconnect_recovers(self) -> None:
        """闭合判据：首次断连后重连成功，自动恢复事件订阅。"""
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                raise httpx.ConnectError("first attempt refused")
            payload = 'data: {"type": "session.next.text.delta", "data": {"delta": "hi"}}\n\n'
            return httpx.Response(200, text=payload, headers=SSE_HEADERS)

        self._set_handler(handler)
        received: list[u0.Event] = []
        async for event in u0.subscribe_events():
            received.append(event)
            break  # 收到一个事件后主动停止订阅

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["type"], "session.next.text.delta")
        self.assertEqual(received[0]["data"]["delta"], "hi")
        self.assertGreaterEqual(calls["n"], 2)  # 第 1 次失败 + 第 2 次重连成功

    async def test_subscribe_connect_timeout_raises_kernel_timeout(self) -> None:
        """闭合判据：连接/首帧超时抛 KernelTimeoutError（不重连）。"""
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            raise httpx.ConnectTimeout("connect timeout")

        self._set_handler(handler)
        with self.assertRaises(u0.KernelTimeoutError):
            async for _ in u0.subscribe_events():
                pass
        self.assertEqual(calls["n"], 1)  # 超时不重连

    async def test_subscribe_eof_triggers_reconnect(self) -> None:
        """闭合判据：流正常结束（EOF=服务端断开）视为断连，触发重连。"""
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            if calls["n"] == 1:
                # 第 1 次：yield 一个事件后立即 EOF
                payload = 'data: {"type": "session.next.text.ended"}\n\n'
            else:
                # 第 2 次（重连成功）：yield 事件后继续 EOF，交由消费者退出
                payload = 'data: {"type": "session.next.reasoning.delta", "data": {"delta": "t"}}\n\n'
            return httpx.Response(200, text=payload, headers=SSE_HEADERS)

        self._set_handler(handler)
        received: list[u0.Event] = []
        async for event in u0.subscribe_events():
            received.append(event)
            if len(received) >= 2:
                break

        self.assertEqual(len(received), 2)
        self.assertEqual(received[0]["type"], "session.next.text.ended")
        self.assertEqual(received[1]["type"], "session.next.reasoning.delta")
        self.assertGreaterEqual(calls["n"], 2)

    async def test_subscribe_sse_parser_multiline_data(self) -> None:
        """SSE 解析器：多 data: 行聚合为单事件（JSON 跨行）。"""
        captured: dict = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["n"] += 1
            payload = (
                'data: {"type": "session.next.text.delta",\n'
                'data:  "data": {"delta": "multi"}}\n\n'
            )
            return httpx.Response(200, text=payload, headers=SSE_HEADERS)

        self._set_handler(handler)
        received: list[u0.Event] = []
        async for event in u0.subscribe_events():
            received.append(event)
            break

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["data"]["delta"], "multi")

    async def test_subscribe_bad_json_frame_is_ignored(self) -> None:
        """SSE 解析器：非 JSON 帧记日志并忽略，不中断流。"""
        captured: dict = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["n"] += 1
            payload = (
                "data: not-json\n\n"
                'data: {"type": "session.next.text.ended"}\n\n'
            )
            return httpx.Response(200, text=payload, headers=SSE_HEADERS)

        self._set_handler(handler)
        received: list[u0.Event] = []
        async for event in u0.subscribe_events():
            received.append(event)
            break

        self.assertEqual(len(received), 1)
        self.assertEqual(received[0]["type"], "session.next.text.ended")

    async def test_subscribe_normalizes_properties_and_filters_heartbeat(self) -> None:
        """新 API 事件归一：{id, type, properties} -> {id, type, data}；heartbeat 过滤不产出。

        闭合判据：
        1. properties 内容归一到 data（sse_mapper._data_of 读 data、feed_kernel_event、
           桥接透传、TS 全部零改动的前提）；
        2. server.heartbeat 不产出（心跳 10s 会打断桥接 SSE 空闲回收 15s，导致
           悬挂连接累积——2026-08-11 修复过的问题）。
        """
        captured: dict = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            captured["n"] += 1
            payload = (
                'data: {"id": "evt_1", "type": "session.next.text.delta", "properties": {"delta": "hi"}}\n\n'
                'data: {"id": "evt_2", "type": "server.heartbeat", "properties": {}}\n\n'
                'data: {"id": "evt_3", "type": "session.next.text.ended", "properties": {}}\n\n'
            )
            return httpx.Response(200, text=payload, headers=SSE_HEADERS)

        self._set_handler(handler)
        received: list[u0.Event] = []
        async for event in u0.subscribe_events():
            received.append(event)
            if len(received) >= 2:
                break

        self.assertEqual(len(received), 2, "heartbeat 应被过滤，只剩 delta + ended 两帧")
        types = [e["type"] for e in received]
        self.assertEqual(types, ["session.next.text.delta", "session.next.text.ended"])
        self.assertEqual(received[0]["data"]["delta"], "hi")
        self.assertNotIn("properties", received[0], "properties 键应被归一删除（data=properties）")
        self.assertNotIn("server.heartbeat", types, "server.heartbeat 不得产出")


# ---- 5. V1 事件 -> 旧事件模型语义映射（2026-08-15 迁移补） -----------------------


class TestV1EventMapping(unittest.TestCase):
    """V1 事件（新 API message.part.* / permission.asked / session.idle 等）
    -> 旧事件模型（session.next.* / permission.v2.asked）语义映射。"""

    def setUp(self) -> None:
        kernel._part_type_by_id.clear()

    def _norm(self, etype: str, data: dict) -> dict:
        """构造归一化后的 V1 事件（{id, type, data}，data = 原 properties）。"""
        return {"id": "evt_test", "type": etype, "data": data}

    def test_permission_asked_maps_to_v2(self) -> None:
        out = kernel._map_v1_event(self._norm("permission.asked", {
            "id": "per_1", "sessionID": "ses_1",
            "permission": "write", "patterns": ["public/a"],
            "always": ["public/a"], "metadata": {"k": "v"},
            "tool": {"messageID": "msg_1", "callID": "call_1"},
        }))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "permission.v2.asked")
        self.assertEqual(out[0]["data"]["id"], "per_1")
        self.assertEqual(out[0]["data"]["action"], "write")
        self.assertEqual(out[0]["data"]["resources"], ["public/a"])
        self.assertEqual(out[0]["data"]["save"], ["public/a"])
        self.assertEqual(out[0]["data"]["source"], {"type": "tool", "messageID": "msg_1", "callID": "call_1"})

    def test_question_asked_maps_to_v2(self) -> None:
        out = kernel._map_v1_event(self._norm("question.asked", {
            "id": "que_1", "sessionID": "ses_1",
            "questions": [{"question": "q", "header": "h", "options": []}],
        }))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "question.v2.asked")
        self.assertEqual(out[0]["data"]["id"], "que_1")
        self.assertEqual(out[0]["data"]["questions"][0]["question"], "q")

    def test_session_idle_maps_to_status_idle(self) -> None:
        out = kernel._map_v1_event(self._norm("session.idle", {"sessionID": "ses_1"}))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "session.status")
        self.assertEqual(out[0]["data"]["status"], "idle")

    def test_session_status_flattens_type(self) -> None:
        out = kernel._map_v1_event(self._norm("session.status", {"sessionID": "ses_1", "status": {"type": "busy"}}))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "session.status")
        self.assertEqual(out[0]["data"]["status"], "busy")

    def test_part_updated_text_started_then_ended(self) -> None:
        started = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1", "part": {"id": "prt_1", "type": "text", "text": "", "time": {"start": 1}},
        }))
        self.assertEqual(started[0]["type"], "session.next.text.started")
        self.assertEqual(started[0]["data"]["textID"], "prt_1")

        ended = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1", "part": {"id": "prt_1", "type": "text", "text": "OK", "time": {"start": 1, "end": 2}},
        }))
        self.assertEqual(ended[0]["type"], "session.next.text.ended")
        self.assertEqual(ended[0]["data"]["text"], "OK")

    def test_part_delta_routes_by_part_type(self) -> None:
        kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1", "part": {"id": "prt_t", "type": "text", "text": "", "time": {"start": 1}},
        }))
        kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1", "part": {"id": "prt_r", "type": "reasoning", "text": "", "time": {"start": 1}},
        }))
        text_delta = kernel._map_v1_event(self._norm("message.part.delta", {
            "sessionID": "ses_1", "partID": "prt_t", "field": "text", "delta": "hi",
        }))
        self.assertEqual(text_delta[0]["type"], "session.next.text.delta")
        self.assertEqual(text_delta[0]["data"]["delta"], "hi")

        reasoning_delta = kernel._map_v1_event(self._norm("message.part.delta", {
            "sessionID": "ses_1", "partID": "prt_r", "field": "text", "delta": "think",
        }))
        self.assertEqual(reasoning_delta[0]["type"], "session.next.reasoning.delta")

    def test_tool_part_state_machine(self) -> None:
        pending = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_tool", "type": "tool", "callID": "call_1", "tool": "write",
                     "state": {"status": "pending", "input": {"file": "a"}, "raw": "{}"}},
        }))
        self.assertEqual(pending[0]["type"], "session.next.tool.called")
        self.assertEqual(pending[0]["data"]["tool"], "write")
        self.assertEqual(pending[0]["data"]["input"], {"file": "a"})

        completed = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_tool", "type": "tool", "callID": "call_1", "tool": "write",
                     "state": {"status": "completed", "input": {"file": "a"}, "output": "done",
                               "title": "t", "metadata": {}, "time": {"start": 1, "end": 2}}},
        }))
        self.assertEqual(completed[0]["type"], "session.next.tool.success")
        self.assertEqual(completed[0]["data"]["result"], "done")

    def test_tool_success_carries_tool_and_input_for_panel_trace(self) -> None:
        """D-B6-C 红锚（2026-09-24）：tool.success/failed 合成事件必须携带 tool 名与
        input——cherry 侧 TraceAggregator 依赖 data.tool 解析 kind（traceAggregator.ts
        handleKernelEvent）与 data.input.command/filePath 产帧；缺失=聚合器入口丢弃
        （面板 bash/edit/write 的 terminal+trace 帧全灭）。
        证据：evidence/B6/case41_live_trace/ + case51_killbridge/db6c_verdict*.json。"""
        completed = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_b", "type": "tool", "callID": "call_b", "tool": "bash",
                     "state": {"status": "completed", "input": {"command": "echo hi"},
                               "output": "hi", "time": {"start": 1, "end": 2}}},
        }))
        self.assertEqual(completed[0]["type"], "session.next.tool.success")
        self.assertEqual(completed[0]["data"]["tool"], "bash")
        self.assertEqual(completed[0]["data"]["input"], {"command": "echo hi"})

        failed = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_e", "type": "tool", "callID": "call_e", "tool": "edit",
                     "state": {"status": "error", "input": {"filePath": "/x"},
                               "error": "boom"}},
        }))
        self.assertEqual(failed[0]["type"], "session.next.tool.failed")
        self.assertEqual(failed[0]["data"]["tool"], "edit")
        self.assertEqual(failed[0]["data"]["input"], {"filePath": "/x"})

    def test_tool_running_maps_to_called_with_real_input(self) -> None:
        """D10 红锚（2026-09-24）：running 态 part（核 SSE 实测携带真实入参，
        db6c_verdict3_native.json 行10-12）必须转发为 session.next.tool.called 且
        携带 tool+input——cherry 侧 TraceAggregator called 分支（traceAggregator.ts
        :136-154）依赖 input.command 产 bash 开始帧（$ cmd 回显）；桥接现状把
        running 态当过渡态忽略（return []）→ 唯一携带真实入参的事件被丢弃 →
        面板开始帧全灭。pending 态（input 恒 {}）核设计性为空（opencode TUI
        同期仅显示 "Writing command..." 占位），真源在 running。
        证据：evidence/T75/d10_fix/ + db6c_verdict3_native.json。"""
        kernel._called_with_input.clear()  # 用例隔离（D10 去重集合为模块级）
        running = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_r", "type": "tool", "callID": "call_r", "tool": "bash",
                     "state": {"status": "running", "input": {"command": "echo D10-PROBE"},
                               "metadata": {"output": ""}, "time": {"start": 1}}},
        }))
        self.assertEqual(len(running), 1)
        self.assertEqual(running[0]["type"], "session.next.tool.called")
        self.assertEqual(running[0]["data"]["tool"], "bash")
        self.assertEqual(running[0]["data"]["input"], {"command": "echo D10-PROBE"})
        self.assertEqual(running[0]["data"]["callID"], "call_r")

        # 核 bash 执行期间对同 callID 发多个 running part.updated（output 增量，
        # db6c_verdict3_native 行10-12 / d10_live_sse.json 实测 3 次）——仅首次
        # 携带非空 input 的 running 转发 called，后续不重发（cherry dedup 按事件
        # id 各异，不去重=面板多条重复 $ cmd 开始帧）。
        running_dup = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_r", "type": "tool", "callID": "call_r", "tool": "bash",
                     "state": {"status": "running", "input": {"command": "echo D10-PROBE"},
                               "metadata": {"output": "D10-PROBE\r\n"}, "time": {"start": 1}}},
        }))
        self.assertEqual(running_dup, [])

        # success 收口释放去重记忆（不残留）。
        completed = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_r", "type": "tool", "callID": "call_r", "tool": "bash",
                     "state": {"status": "completed", "input": {"command": "echo D10-PROBE"},
                               "output": "D10-PROBE", "time": {"start": 1, "end": 2}}},
        }))
        self.assertEqual(completed[0]["type"], "session.next.tool.success")
        self.assertNotIn("call_r", kernel._called_with_input)

        # 同 callID 先 pending（input 空）后 running（input 实）→ 双 called 合成，
        # cherry 侧空命令静默丢弃 + 独立事件 id dedup（核 SSE 上 pending/running
        # 为两个独立 message.part.updated 事件，id 单调唯一，见 db6c_verdict3_native
        # 行9/10），无双帧。running 态 input 仍为空的罕见形态不转发。
        pending = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_r", "type": "tool", "callID": "call_r", "tool": "bash",
                     "state": {"status": "pending", "input": {}, "raw": ""}},
        }) | {"id": "evt_pending"})
        self.assertEqual(pending[0]["type"], "session.next.tool.called")
        self.assertEqual(pending[0]["data"]["input"], {})
        self.assertNotEqual(pending[0]["id"], running[0]["id"])

        # per-stream 去重（多客户端扇出安全）：两条独立流（各自 called_seen）对同
        # 一核事件序列各自转发——先到的流抢发不再吞掉后到的流（活测实证：全局集合
        # 下 probe 观测位被 cherry 常连流抢发吞掉，running called 全部失踪）。
        kernel._called_with_input.clear()
        stream_a: set = set()
        stream_b: set = set()
        evt_running = {"id": "evt_s", "type": "message.part.updated", "data": {
            "sessionID": "ses_1",
            "part": {"id": "prt_s", "type": "tool", "callID": "call_s", "tool": "bash",
                     "state": {"status": "running", "input": {"command": "echo S"},
                               "metadata": {"output": ""}, "time": {"start": 1}}},
        }}
        out_a1 = kernel._map_v1_event(evt_running, stream_a)
        out_b1 = kernel._map_v1_event(evt_running, stream_b)
        evt_dup = {"id": "evt_s2", **{k: v for k, v in evt_running.items() if k != "id"},
                   "data": {**evt_running["data"],
                            "part": {**evt_running["data"]["part"],
                                     "state": {**evt_running["data"]["part"]["state"],
                                               "metadata": {"output": "S\r\n"}}}}}
        out_a2 = kernel._map_v1_event(evt_dup, stream_a)
        self.assertEqual(len(out_a1), 1)
        self.assertEqual(len(out_b1), 1)  # 流 B 不受流 A 抢发影响
        self.assertEqual(out_a2, [])      # 同流内重复 running 仍去重

    def test_step_finish_maps_to_step_ended(self) -> None:
        out = kernel._map_v1_event(self._norm("message.part.updated", {
            "sessionID": "ses_1",
            "part": {"id": "prt_sf", "type": "step-finish", "reason": "stop",
                     "tokens": {"input": 1, "output": 2}, "cost": 0},
        }))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "session.next.step.ended")
        self.assertEqual(out[0]["data"]["finish"], "stop")

    def test_legacy_event_passthrough(self) -> None:
        out = kernel._map_v1_event(self._norm("session.next.text.delta", {"delta": "hi"}))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["type"], "session.next.text.delta")
        self.assertEqual(out[0]["data"]["delta"], "hi")


class TestTimeoutIntentAlignment(unittest.TestCase):
    def test_sse_read_is_unbounded_but_http_requests_keep_network_timeouts(self) -> None:
        self.assertIsNone(kernel.SSE_TIMEOUT.read)
        self.assertEqual(kernel.SSE_TIMEOUT.connect, kernel.SSE_CONNECT_TIMEOUT)
        self.assertEqual(kernel.REQUEST_TIMEOUT.read, kernel.KERNEL_READ_TIMEOUT)
        self.assertEqual(kernel.REQUEST_TIMEOUT.connect, kernel.KERNEL_CONNECT_TIMEOUT)


# ---- 6. 时序故障注入测试族 Batch 1 Wave 1（T-05~T-09） ---------------------------
# 父锚点：.trae/documents/20260827_模块0_时序故障注入测试族立项.md（P0 治理链完整性）。
# 纪律：每条用例先以对当前代码的 FAIL 证明缺陷真实存在（红归因锚=事务状态快照/
# 观察窗口超时/分类返回值），最小修复后转绿。「永久」类断言一律窗口化。


def _gov_payload(submission_id: str, submission_type: str = "anchor") -> dict:
    """构造最小上交信封（SubmissionStore.submit 仅强制 submission_id）。"""
    return {
        "submission_id": submission_id,
        "submission_type": submission_type,
        "initiator": "itest",
        "target": "ck_%s" % submission_id,
        "what": "时序故障注入测试产出物",
        "why": "Batch 1 Wave 1 先红后绿",
    }


class _GovStoreTestCase(unittest.IsolatedAsyncioTestCase):
    """T-05/T-06 共用基座：临时账本 + 临时锚点目录 + mock 拉起注入/恢复。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._anchors_dir = os.path.join(self._tmp.name, ".anchors")
        gov.configure(anchors_dir=self._anchors_dir, homura_mode="real")
        gov.reset_submission_store(os.path.join(self._tmp.name, "submission_events.jsonl"))
        self._store = gov._submission_store()

    def tearDown(self) -> None:
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov.reset_submission_store(None)
        gov.configure(anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")
        self._tmp.cleanup()

    def _advance_to(self, submission_id: str, status: str, child_session_id: str = "") -> None:
        """把事务推进到指定状态（submitted/awaiting_human/decision_approved/dispatching/executing）。"""
        self._store.submit(_gov_payload(submission_id), session_id="", wait=False)
        if status == "submitted":
            return
        self._store.ask_question(submission_id)
        if status == "awaiting_human":
            return
        self._store.decide(submission_id, "allow")
        if status == "decision_approved":
            return
        self._store.dispatch_started(submission_id, "homura", child_session_id or "ses_child_x", {})
        if status == "dispatching":
            return
        self._store.execution_started(submission_id)


class TestT05HomuraDispatchHanging(_GovStoreTestCase):
    """T-05：dispatch_started 落账后 prompt_fn 抛异常 → 事务必须收口终态。

    不变量：dispatch_started 后必有终态（对照 _spawn_geass/_spawn_gn004 失败路径
    均有 report_execution(False) 收口，homura 独缺 → 事务永停 dispatching）。
    """

    async def test_prompt_failure_settles_execution_failed(self) -> None:
        sid = "sub_t05_1"
        self._advance_to(sid, "decision_approved")

        async def _spawn_ok(config: dict) -> Any:
            return types.SimpleNamespace(session_id="ses_homura_t05")

        async def _prompt_boom(session_id: str, text: str, agent: str = "") -> None:
            raise RuntimeError("核连接中断（故障注入）")

        gov._STATE["spawn_fn"] = _spawn_ok
        gov._STATE["send_prompt_fn"] = _prompt_boom

        gov_event = {
            "checkpoint_ref": "ck_%s" % sid,
            "closure_status": "当前不可判定",
            "rationale": "时序故障注入",
            "decision": "T-05",
            "parent_session_id": "",
            "submission": _gov_payload(sid),
        }
        await gov._spawn_homura(gov_event)

        snapshot = self._store.snapshot(sid)
        # 红归因锚：当前代码事务快照停在 dispatching（dispatch_started 已落账但无终态收口）
        self.assertEqual(
            snapshot["status"],
            "execution_failed",
            "dispatch_started 后 prompt_fn 异常必须收口 execution_failed"
            "（红归因：事务停在 %s = dispatching 悬挂，见账本事件链 %s）"
            % (snapshot["status"], snapshot.get("dispatch")),
        )
        self.assertIn("核连接中断", (snapshot.get("execution") or {}).get("error", ""))
        # 既有兜底语义不破坏：降级直写锚点仍应发生
        self.assertTrue(
            os.path.isfile(os.path.join(self._anchors_dir, "ck_%s.json" % sid)),
            "Homura 拉起失败的降级直写锚点语义不得被修复破坏",
        )


class TestG21Gn004SpawnFailureSettles(_GovStoreTestCase):
    """G-21：GN-004 spawn 失败（父会话离线 / 核不可达）必须收口 `execution_failed`。

    红先证（修复前必红）：`_spawn_gn004()` 在 `decision_approved` 直接调
    `report_execution(False)`，被 `submission_store._TRANSITIONS["execution_failed"]`
    拒绝（`decision_approved` 不在合法前态），异常被 `except: pass` 吞掉 → 事务滞留
    `decision_approved`（无终态出口）。本类断言 `status == execution_failed` 在修复前
    失败、修复后通过，构成「先红后绿」闭环（见 PRODUCT_RED_GATE.md）。
    """

    def _event(self, sid: str) -> dict:
        return {
            "agent": "GN-004",
            "action": "verify",
            "resource": "ck_%s" % sid,
            "request_id": sid,
            "parent_session_id": "itest-offline-parent",
            "submission": _gov_payload(sid, "GN-004"),
        }

    async def test_spawn_failure_settles_execution_failed(self) -> None:
        sid = "sub_g21_spawn_fail"
        self._advance_to(sid, "decision_approved")

        async def _spawn_boom(config: dict) -> Any:
            raise RuntimeError("父会话离线，核不可达（故障注入）")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_boom
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_gn004(self._event(sid))

        snapshot = self._store.snapshot(sid)
        self.assertEqual(
            snapshot["status"],
            "execution_failed",
            "GN-004 spawn 失败必须收口 execution_failed（红归因：滞留 %r = 无终态出口，"
            "根因 decision_approved→execution_failed 非法迁移被 except:pass 吞掉）"
            % snapshot["status"],
        )
        self.assertIn(
            "父会话离线", (snapshot.get("execution") or {}).get("error", ""),
            "失败终态须保留可审计原因：%r" % (snapshot.get("execution"),),
        )
        dispatch = snapshot.get("dispatch") or {}
        self.assertTrue(
            str(dispatch.get("child_session_id") or "").startswith("<spawn-failed>"),
            "未派生时应落哨兵 child id 明示「未真实派发」：%r" % (dispatch,),
        )

    async def test_repeat_spawn_failure_is_idempotent(self) -> None:
        """重复失败不双收口：已终态时二次调用不追加终态事件（version 不变）。"""
        sid = "sub_g21_idem"
        self._advance_to(sid, "decision_approved")

        async def _spawn_boom(config: dict) -> Any:
            raise RuntimeError("核不可达（故障注入）")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_boom
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_gn004(self._event(sid))
        first = self._store.snapshot(sid)
        self.assertEqual(first["status"], "execution_failed")

        await gov._spawn_gn004(self._event(sid))
        second = self._store.snapshot(sid)
        self.assertEqual(second["status"], "execution_failed")
        self.assertEqual(
            second["version"], first["version"],
            "已终态事务重复收口不得再写终态事件（幂等；version %r→%r）"
            % (first["version"], second["version"]),
        )

    async def test_success_path_unchanged(self) -> None:
        """正常路径不变：spawn + prompt 成功 ⇒ dispatching→executing（不收口失败）。"""
        sid = "sub_g21_ok"
        self._advance_to(sid, "decision_approved")

        async def _spawn_ok(config: dict) -> Any:
            return types.SimpleNamespace(session_id="ses_g21_ok")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_ok
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_gn004(self._event(sid))

        snapshot = self._store.snapshot(sid)
        self.assertEqual(
            snapshot["status"], "executing",
            "正常拉起成功必须落 executing（不得被失败收口误伤）：%r" % snapshot["status"],
        )
        self.assertEqual(
            (snapshot.get("dispatch") or {}).get("child_session_id"), "ses_g21_ok",
            "真实 child session 应落在 dispatch 快照",
        )


class TestG21C1SpawnFailureSettlesAllKinds(_GovStoreTestCase):
    """G-21 · C1：Homura / Geass 通用 spawn 失败同样必须收口 `execution_failed`。

    红先证（改前必红）：两分支在 `decision_approved` 直接 `report_execution(False)`，
    被 `submission_store` 迁移表拒绝（`decision_approved` 非合法前态），再被
    `except: pass` 吞掉 → 事务滞留 `decision_approved`。修复 = 复用未派生哨兵。
    """

    def _homura_event(self, sid: str) -> dict:
        return {
            "checkpoint_ref": "ck_%s" % sid,
            "closure_status": "当前不可判定",
            "rationale": "C1 故障注入",
            "decision": "G-21-C1",
            "parent_session_id": "itest-offline-parent",
            "submission": _gov_payload(sid, "anchor"),
        }

    def _geass_event(self, sid: str) -> dict:
        return {
            "agent": "Geass",
            "action": "write",
            "resource": "ck_%s" % sid,
            "request_id": sid,
            "parent_session_id": "itest-offline-parent",
            "submission": _gov_payload(sid, "contract"),
        }

    async def test_homura_spawn_failure_settles_execution_failed(self) -> None:
        sid = "sub_c1_homura"
        self._advance_to(sid, "decision_approved")

        async def _spawn_boom(config: dict) -> Any:
            raise RuntimeError("核不可达（C1 故障注入）")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_boom
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_homura(self._homura_event(sid))

        snapshot = self._store.snapshot(sid)
        self.assertEqual(
            snapshot["status"], "execution_failed",
            "Homura spawn 失败必须收口 execution_failed（红归因：滞留 %r = 无终态出口）"
            % snapshot["status"],
        )
        self.assertIn("核不可达", (snapshot.get("execution") or {}).get("error", ""))
        self.assertTrue(
            str((snapshot.get("dispatch") or {}).get("child_session_id") or "").startswith(
                "<spawn-failed>"
            ),
            "未派生应落哨兵 child id：%r" % (snapshot.get("dispatch"),),
        )
        # 既有降级语义不破坏：Homura 失败后仍直写锚点
        self.assertTrue(
            os.path.isfile(os.path.join(self._anchors_dir, "ck_%s.json" % sid)),
            "Homura 拉起失败的降级直写锚点语义不得被 C1 修复破坏",
        )

    async def test_geass_spawn_failure_settles_execution_failed(self) -> None:
        sid = "sub_c1_geass"
        self._advance_to(sid, "decision_approved")

        async def _spawn_boom(config: dict) -> Any:
            raise RuntimeError("父会话离线（C1 故障注入）")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_boom
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_geass(self._geass_event(sid))

        snapshot = self._store.snapshot(sid)
        self.assertEqual(
            snapshot["status"], "execution_failed",
            "Geass spawn 失败必须收口 execution_failed（fail closed，不得滞留 decision_approved）：%r"
            % snapshot["status"],
        )
        self.assertIn("父会话离线", (snapshot.get("execution") or {}).get("error", ""))
        self.assertTrue(
            str((snapshot.get("dispatch") or {}).get("child_session_id") or "").startswith(
                "<spawn-failed>"
            ),
            "未派生应落哨兵 child id：%r" % (snapshot.get("dispatch"),),
        )

    async def test_repeat_homura_spawn_failure_is_idempotent(self) -> None:
        sid = "sub_c1_idem"
        self._advance_to(sid, "decision_approved")

        async def _spawn_boom(config: dict) -> Any:
            raise RuntimeError("核不可达（C1 幂等注入）")

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_boom
        gov._STATE["send_prompt_fn"] = _prompt_noop

        await gov._spawn_homura(self._homura_event(sid))
        first = self._store.snapshot(sid)
        self.assertEqual(first["status"], "execution_failed")

        await gov._spawn_homura(self._homura_event(sid))
        second = self._store.snapshot(sid)
        self.assertEqual(second["status"], "execution_failed")
        self.assertEqual(
            second["version"], first["version"],
            "已终态重复收口不得再写终态事件（幂等；version %r→%r）"
            % (first["version"], second["version"]),
        )

    async def test_success_path_unchanged_homura_and_geass(self) -> None:
        async def _spawn_ok(config: dict) -> Any:
            return types.SimpleNamespace(session_id="ses_c1_ok_%s" % config.get("id", "x"))

        async def _prompt_noop(session_id: str, text: str, agent: str = "") -> None:
            return None

        gov._STATE["spawn_fn"] = _spawn_ok
        gov._STATE["send_prompt_fn"] = _prompt_noop

        homura_sid = "sub_c1_ok_homura"
        self._advance_to(homura_sid, "decision_approved")
        await gov._spawn_homura(self._homura_event(homura_sid))
        homura_snap = self._store.snapshot(homura_sid)
        self.assertEqual(
            homura_snap["status"], "executing",
            "Homura 正常拉起成功必须落 executing：%r" % homura_snap["status"],
        )

        geass_sid = "sub_c1_ok_geass"
        self._advance_to(geass_sid, "decision_approved")
        await gov._spawn_geass(self._geass_event(geass_sid))
        geass_snap = self._store.snapshot(geass_sid)
        self.assertEqual(
            geass_snap["status"], "executing",
            "Geass 正常拉起成功必须落 executing：%r" % geass_snap["status"],
        )


class TestT06ObserverDeadLoop(_GovStoreTestCase):
    """T-06：终态观察器在核重启场景（fetch 持续异常）不得死循环悬挂。

    窗口化判据：连续失败上限 N=30 次。依据——观察器轮询间隔 1s，核冷启动到
    /api/health 就绪的实测上限为 30s（tests/integration/test_fault_injection.py
    _wait_health timeout=30.0），30 次连续失败 ≈ 覆盖一次完整核重启+恢复窗口；
    超过即认定子会话已随核消失，必须失败关闭结算 execution_failed。
    """

    async def test_persistent_fetch_failure_settles_execution_failed(self) -> None:
        sid = "sub_t06_1"
        child = "ses_child_t06"
        self._advance_to(sid, "executing", child_session_id=child)

        async def _fetch_boom(session_id: str) -> Any:
            raise RuntimeError("核已重启，会话 404（故障注入）")

        timed_out = False
        with mock.patch.object(kernel, "fetch_session_messages", new=_fetch_boom), \
                mock.patch.object(kernel, "fetch_session_busy", new=_fetch_boom):
            try:
                # 可控 sleep：interval=0 避免真实等待；5s 观察窗口判定死循环
                await asyncio.wait_for(
                    gov._observe_submission_terminal(sid, child, interval=0.0),
                    timeout=5.0,
                )
            except asyncio.TimeoutError:
                timed_out = True

        snapshot = self._store.snapshot(sid)
        # 红归因锚：5s 窗口内（interval=0 已空转数千轮）未结算，快照停在 executing
        self.assertEqual(
            snapshot["status"],
            "execution_failed",
            "连续轮询失败达上限必须结算 execution_failed"
            "（红归因：5s 窗口内未达终态 timed_out=%s，事务停在 %s = 观察器死循环悬挂）"
            % (timed_out, snapshot["status"]),
        )
        self.assertFalse(timed_out, "观察器必须在失败上限处主动返回，不得等到超时")


class TestGn004NoConclusionObject(unittest.TestCase):
    """2026-11-16：GN-004 不再有四值分类/`审查_结论` 语义对象。"""

    def test_no_classifier(self) -> None:
        self.assertFalse(hasattr(gov, "_classify_gn004_conclusion"))


class TestT08RecoveryWindowCoverage(unittest.TestCase):
    """T-08：submitted/decision_approved 崩溃窗口必须有恢复出口。

    不变量：recover_unconfirmed 覆盖全部非终态崩溃窗口——submitted（submit 后
    ask_question 前崩溃）与 decision_approved（decide 后 dispatch 前崩溃）重启后
    标 recovery_required（与 dispatching/executing 口径一致），可按事实结算。
    """

    def test_submitted_and_decision_approved_recovered(self) -> None:
        from 模块3_控制面闸门.submission_store import SubmissionStore

        tmp = tempfile.TemporaryDirectory()
        path = os.path.join(tmp.name, "submission_events.jsonl")
        try:
            store = SubmissionStore(path)
            # A：submit 后 ask_question 前崩溃 → 停在 submitted
            store.submit(_gov_payload("sub_t08_a"))
            # B：decide(allow) 后 dispatch 前崩溃 → 停在 decision_approved（人类已批准）
            store.submit(_gov_payload("sub_t08_b"))
            store.ask_question("sub_t08_b")
            store.decide("sub_t08_b", "allow")
            # 控制组：终态不受影响
            store.submit(_gov_payload("sub_t08_c"))
            store.ask_question("sub_t08_c")
            store.decide("sub_t08_c", "deny")

            # 模拟桥接重启：新实例从同一 JSONL 账本冷加载后执行恢复
            restarted = SubmissionStore(path)
            restarted.recover_unconfirmed()

            snap_a = restarted.snapshot("sub_t08_a")
            snap_b = restarted.snapshot("sub_t08_b")
            # 红归因锚：当前代码两态快照仍停在 submitted / decision_approved（无出口）
            self.assertEqual(
                snap_a["status"], "recovery_required",
                "submitted 崩溃窗口必须标 recovery_required（红归因：重启后仍 %s）" % snap_a["status"],
            )
            self.assertEqual(
                snap_b["status"], "recovery_required",
                "decision_approved 崩溃窗口必须标 recovery_required（红归因：重启后仍 %s）" % snap_b["status"],
            )
            self.assertEqual(restarted.snapshot("sub_t08_c")["status"], "rejected", "终态不得被恢复改写")
            # 恢复后可按事实结算（recovery_required → execution_failed 唯一出口）
            settled = restarted.report_execution("sub_t08_b", False, error="重启后查明未执行")
            self.assertEqual(settled["status"], "execution_failed")
        finally:
            tmp.cleanup()


class TestT09ProjectionColdRebuild(unittest.TestCase):
    """T-09：治理消费者初始化必须从 U1 账本冷重建投影，重建失败须显式标记。

    不变量：桥接重启后 query_current_cross_section 不得静默返回空断面（与 U1
    账本/锚点分叉）；重建失败时断面显式标记「未重建」而非静默空。
    """

    def test_init_rebuilds_projection_from_u1_ledger(self) -> None:
        import 模块1_治理事件日志.u1_governance_ledger as u1
        import 模块2_状态投影引擎.u2_state_projection as u2

        tmp = tempfile.TemporaryDirectory()
        data_file = os.path.join(tmp.name, "events.jsonl")
        ref = "ck_t09_%s" % uuid.uuid4().hex[:8]
        old_data_file = u1._DATA_FILE
        old_ledger = gov._STATE.get("ledger")
        old_ready = gov._STATE.get("ready")
        try:
            # U1 账本预置事件（重启前的真实历史）
            u1._DATA_FILE = data_file
            u1._append({
                "event_type": "状态_标注",
                "checkpoint_ref": ref,
                "decision": "T-09 冷重建注入",
                "rationale": "桥接重启前已落账的 checkpoint 信号",
                "source": "规则引擎",
                "closure_status": "当前不可判定",
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now().astimezone().isoformat(),
            }, data_file)

            # 模拟桥接重启后惰性接线（投影注册表为进程级内存，断面视图丢失）
            gov._STATE["ledger"] = None
            gov._STATE["ready"] = False
            self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功")

            section = u2.query_current_cross_section()
            ids = [c["id"] for c in section["checkpoints"]]
            # 红归因锚：当前代码初始化不调用重建，断面不含账本中已有的 checkpoint
            self.assertIn(
                ref, ids,
                "初始化必须从 U1 账本冷重建投影（红归因：断面缺 %s，实际 checkpoints=%s = 静默空断面）"
                % (ref, ids),
            )
            self.assertEqual(u2.last_rebuild_status()["status"], "已重建")
        finally:
            u1._DATA_FILE = old_data_file
            gov._STATE["ledger"] = old_ledger
            gov._STATE["ready"] = old_ready
            # 隔离修复（2026-08-27）：冷重建把 ck_t09 注入了进程级共享投影器实例，
            # 不清除则污染后续用例的断面精确断言（test_cross_section_returns_checkpoints 假红实锚）
            _projector = u2._PROJECTOR_REGISTRY.get("state-projection")
            if _projector is not None:
                _projector._checkpoints.pop(ref, None)
            tmp.cleanup()

    def test_rebuild_failure_explicitly_marked_not_rebuilt(self) -> None:
        import 模块2_状态投影引擎.u2_state_projection as u2

        class _BrokenLedger:
            """鸭子类型账本：可枚举 checkpoint 但回放即损坏（注入重建失败）。"""

            def list_checkpoint_refs(self) -> list:
                return ["ck_t09_broken"]

            def replay(self, checkpoint_ref: str) -> list:
                raise RuntimeError("账本损坏（故障注入）")

            def append(self, event: dict) -> None:
                pass

        old_ledger = gov._STATE.get("ledger")
        old_ready = gov._STATE.get("ready")
        old_u2_ledger = u2._LEDGER
        old_status = u2.last_rebuild_status()
        try:
            gov._STATE["ledger"] = _BrokenLedger()
            gov._STATE["ready"] = False
            self.assertTrue(gov._ensure_ready(), "重建失败不得阻断治理接线（降级）")
            # 红归因锚：当前代码无标记机制（AttributeError）/静默空断面
            self.assertEqual(
                u2.last_rebuild_status()["status"], "未重建",
                "重建失败必须显式标记「未重建」，不得静默空",
            )
        finally:
            gov._STATE["ledger"] = old_ledger
            gov._STATE["ready"] = old_ready
            u2._LEDGER = old_u2_ledger
            u2._REBUILD_STATUS.update(old_status)


class TestN1ReconcileScheduling(unittest.TestCase):
    """N-1：B7 对账调度点断言——step.ended 必须把 reconcile_all 调度到 _RECONCILE_EXECUTOR。

    背景：reconcile_all 已移入 _RECONCILE_EXECUTOR 后台串行执行器（2026-08-27
    O-5 修复，同步对账实测 5-9s 会冻结 SSE 转发热路径），触发点在
    feed_kernel_event 的 session.next.step.ended 分支——但「对账在该触发时
    真的被调度」此前零断言，静默失调度不可测。

    不变量：
    1. feed step.ended 事件 → _RECONCILE_EXECUTOR.submit 恰好被调用一次且
       载荷为 reconcile_all；
    2. 对照：非 step.ended 事件不得触发对账调度。
    本用例只断言调度点（spy submit），不执行真实对账；无时间窗口断言。
    """

    def test_step_ended_schedules_reconcile(self) -> None:
        old_ready = gov._STATE.get("ready")
        gov._STATE["ready"] = True  # 跳过惰性接线；只测调度点，不触发真实数据流
        try:
            # 本用例专测 **legacy** 分支（docstring N-1）；默认引擎已是 ldr，
            # 必须显式设 legacy 才能命中 _RECONCILE_EXECUTOR.submit（测试环境漂移修正）。
            with mock.patch.dict(os.environ, {"EUREKA_B7_ENGINE": "legacy"}):
                with mock.patch.object(gov._RECONCILE_EXECUTOR, "submit") as submit_spy:
                    gov.feed_kernel_event(_event("session.next.step.ended"))
                    submit_spy.assert_called_once_with(gov.reconcile_all)
        finally:
            gov._STATE["ready"] = old_ready

    def test_non_step_ended_does_not_schedule_reconcile(self) -> None:
        old_ready = gov._STATE.get("ready")
        gov._STATE["ready"] = True
        try:
            with mock.patch.object(gov._RECONCILE_EXECUTOR, "submit") as submit_spy:
                gov.feed_kernel_event(_event("session.next.step.started"))
                submit_spy.assert_not_called()
        finally:
            gov._STATE["ready"] = old_ready


if __name__ == "__main__":
    unittest.main(verbosity=2)
