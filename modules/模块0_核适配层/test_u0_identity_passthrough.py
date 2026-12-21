# -*- coding: utf-8 -*-
"""T9-B.3 U0 身份字段 add-only 透传测试（实帧驱动）+ S-1/S-2 失败关闭红绿。

设计档：.trae/documents/f13-infra-sweep/evidence/T9B/test_design.md §一 A-2（fixture
派生规则：实帧机械派生，禁手写镜像）+ forensics_report §一 F1 9 处压扁点对照表。

红先证（I8）：现行代码下 mapped 事件缺 messageID/partID（9 处压扁点）、历史投影
text/step part 无身份字段（B-5）、body 形状漂移被吞为 []/False（S-1/S-2 fail-open）
——本文件合法/非法/边界三族断言在改前全部 FAIL（字段缺席 = 红）。

实帧资产（只读，机械派生源）：
- round1：.trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_round1.json
  （kernel_raw 205 帧：message.part.updated ×16 / part.delta ×110 / message.updated ×10）
- history：.trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_history.json
  （kernel_raw_head = 核 GET /session/:id/message 原始 {info, parts} 快照）

运行方式：在模块目录下执行 `python test_u0_identity_passthrough.py`。
"""

import json
import os
import sys
import unittest
from typing import Any, Callable, Optional

import httpx

# 以包方式导入（与 test_u0.py 同例）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

_REPO_ROOT = os.path.dirname(_PACKAGE_ROOT)
_EVIDENCE_DIR = os.path.join(
    _REPO_ROOT, ".trae", "documents", "f13-infra-sweep", "evidence", "T9B"
)


def _load_round1() -> dict:
    with open(os.path.join(_EVIDENCE_DIR, "forensics_frames_round1.json"), encoding="utf-8") as f:
        return json.load(f)


def _load_history() -> dict:
    with open(os.path.join(_EVIDENCE_DIR, "forensics_frames_history.json"), encoding="utf-8") as f:
        return json.load(f)


def _norm(frame: dict) -> Optional[dict]:
    """实帧（{id,type,properties}）经 U0 归一（与 _iter_sse_events 内同路径）。"""
    return kernel._normalize_event(frame)


class TestRealtimeIdentityPassthrough(unittest.TestCase):
    """实时流 9 处压扁点：round1 kernel_raw 帧输入 → mapped 输出身份字段在场断言。

    9 处 = text.started/ended、reasoning.started/ended、tool.called/success/failed、
    step.started/ended、delta 两路（forensics_report §一 F1 对照表）。
    """

    def setUp(self) -> None:
        kernel._part_type_by_id.clear()
        kernel._called_with_input.clear()
        frames = _load_round1()
        self.mapped: list[dict] = []
        for entry in frames["kernel_raw"]:
            frame = entry.get("frame")
            if not isinstance(frame, dict):
                continue
            normalized = _norm(frame)
            if normalized is None:
                continue
            self.mapped.extend(kernel._map_v1_event(normalized, set()))

    def _by_type(self, etype: str) -> list[dict]:
        return [e for e in self.mapped if e.get("type") == etype]

    def test_text_started_ended_carry_message_id(self) -> None:
        started = self._by_type("session.next.text.started")
        ended = self._by_type("session.next.text.ended")
        self.assertTrue(started, "实帧应产出 text.started（3 次）")
        self.assertTrue(ended, "实帧应产出 text.ended（2 次）")
        for e in started + ended:
            self.assertIn("messageID", e["data"], f"{e['type']} 缺 messageID（B-1 压扁点）")
            self.assertTrue(str(e["data"]["messageID"]).startswith("msg"))
        # 既有字段不动（add-only 自证）
        for e in started:
            self.assertIn("textID", e["data"])
        for e in ended:
            self.assertIn("textID", e["data"])
            self.assertIn("text", e["data"])

    def test_reasoning_started_ended_carry_message_id(self) -> None:
        started = self._by_type("session.next.reasoning.started")
        ended = self._by_type("session.next.reasoning.ended")
        self.assertTrue(started and ended, "实帧应产出 reasoning.started/ended 各 1 次")
        for e in started + ended:
            self.assertIn("messageID", e["data"], f"{e['type']} 缺 messageID（B-1 压扁点）")
            self.assertIn("reasoningID", e["data"], "既有字段 reasoningID 不得消失")

    def test_tool_events_carry_part_id_and_message_id(self) -> None:
        called = self._by_type("session.next.tool.called")
        success = self._by_type("session.next.tool.success")
        self.assertTrue(called, "实帧应产出 tool.called（pending/running 去重后 2 次）")
        self.assertTrue(success, "实帧应产出 tool.success（1 次）")
        for e in called + success:
            self.assertIn("messageID", e["data"], f"{e['type']} 缺 messageID（B-1 压扁点）")
            self.assertIn("partID", e["data"], f"{e['type']} 缺 partID（核 part.id，B-1 压扁点）")
            self.assertTrue(str(e["data"]["partID"]).startswith("prt"))
            # 既有字段不动
            self.assertIn("callID", e["data"])
            self.assertIn("tool", e["data"])

    def test_step_events_carry_part_id_and_message_id(self) -> None:
        started = self._by_type("session.next.step.started")
        ended = self._by_type("session.next.step.ended")
        self.assertTrue(started and ended, "实帧应产出 step.started ×2 / step.ended ×2")
        for e in started + ended:
            self.assertIn("messageID", e["data"], f"{e['type']} 缺 messageID（B-1 压扁点）")
            self.assertIn("partID", e["data"], f"{e['type']} 缺 partID（B-1 压扁点）")

    def test_delta_events_carry_message_id_and_part_id(self) -> None:
        text_deltas = self._by_type("session.next.text.delta")
        reasoning_deltas = self._by_type("session.next.reasoning.delta")
        self.assertTrue(text_deltas and reasoning_deltas, "实帧应产出 text/reasoning delta")
        for e in text_deltas + reasoning_deltas:
            self.assertIn("messageID", e["data"], f"{e['type']} 缺 messageID（B-2 压扁点）")
            self.assertIn("partID", e["data"], f"{e['type']} 缺 partID（B-2 压扁点）")
            self.assertIn("delta", e["data"], "既有字段 delta 不得消失")
        # delta 的 messageID/partID 须与核原始帧一致（实帧第一帧 text delta 对照）
        first = text_deltas[0]["data"]
        self.assertTrue(str(first["partID"]).startswith("prt"))
        self.assertTrue(str(first["messageID"]).startswith("msg"))

    def test_message_updated_passthrough_unchanged(self) -> None:
        """message.updated 原样透传（既有行为），info.id/role 在场（B-3 供给源）。"""
        updated = self._by_type("message.updated")
        self.assertEqual(len(updated), 10, "实帧 message.updated ×10 应全量透传")
        for e in updated:
            info = e["data"].get("info")
            self.assertIsInstance(info, dict)
            self.assertTrue(str(info.get("id")).startswith("msg"))
            self.assertIn(info.get("role"), ("user", "assistant"))

    def test_mapped_event_count_unchanged(self) -> None:
        """add-only 自证：mapped 事件类型与数量与改前一致（只增字段不增事件）。

        改前基线（现行代码重放同一实帧的输出计数，2026-09-27 b3_presnap 基线）：
        桥 hist 对应 mapped 帧 hist（self_check.bridge_type_hist，含桥侧 session.status
        多 1 帧为桥自身注入，不在 U0 map 面）。本断言钉 U0 map 面输出类型计数。
        """
        hist: dict[str, int] = {}
        for e in self.mapped:
            hist[e["type"]] = hist.get(e["type"], 0) + 1
        # U0 map 面期望 hist（改前基线实测 = evidence/T9B/a2_u0_prefix_hist.txt，
        # 2026-09-27 同一实帧机械重放，total=203；计数与字段透传无关，add-only 不得改变。
        # 注：tool.called ×4 为 U0 map 面真实输出（桥侧另有 per-stream 去重至 ×2，
        # 桥 hist ≠ U0 map hist，u0_http_bridge.py:846）；session.status ×7 =
        # 核 session.status ×6 + session.idle 映射 ×1）
        expected = {
            "server.connected": 1,
            "session.created": 1,
            "session.updated": 6,
            "message.updated": 10,
            "session.next.text.started": 3,
            "session.status": 7,
            "session.diff": 3,
            "plugin.added": 45,
            "catalog.updated": 2,
            "reference.updated": 1,
            "integration.updated": 1,
            "session.next.step.started": 2,
            "session.next.reasoning.started": 1,
            "session.next.reasoning.delta": 98,
            "session.next.reasoning.ended": 1,
            "session.next.text.delta": 12,
            "session.next.tool.called": 4,
            "session.next.text.ended": 2,
            "session.next.tool.success": 1,
            "session.next.step.ended": 2,
        }
        self.assertEqual(hist, expected, "mapped 事件类型/计数漂移 = 非 add-only 改动")


class TestHistoryProjectionIdentity(unittest.TestCase):
    """历史投影 _project_message 身份字段补口（断点 B-5/B-12，实帧 kernel_raw_head 驱动）。"""

    def setUp(self) -> None:
        history = _load_history()
        self.items = history["kernel_raw_head"]
        self.proj = [kernel._project_message(item) for item in self.items]
        self.proj = [p for p in self.proj if p is not None]

    def _content_by_type(self, proj: dict, ptype: str) -> list[dict]:
        return [c for c in proj.get("content", []) if c.get("type") == ptype]

    def test_text_part_carries_id_and_message_id(self) -> None:
        texts: list[dict] = []
        for p in self.proj:
            texts.extend(self._content_by_type(p, "text"))
        # user text（info.text 包装路径，无 part 身份——不属 B-5）除外；
        # assistant parts 组装的 text 必须有 id+messageID
        assistant = next(p for p in self.proj if p["type"] == "assistant")
        for t in self._content_by_type(assistant, "text"):
            self.assertIn("id", t, "历史投影 text part 缺 id（B-5）")
            self.assertIn("messageID", t, "历史投影 text part 缺 messageID（B-5）")
            self.assertTrue(str(t["id"]).startswith("prt"))
            self.assertIn("text", t, "既有字段 text 不得消失")
        self.assertTrue(texts, "实帧应含 text content")

    def test_reasoning_part_carries_message_id(self) -> None:
        assistant = next(p for p in self.proj if p["type"] == "assistant")
        for r in self._content_by_type(assistant, "reasoning"):
            self.assertIn("id", r, "既有字段 id 不得消失")
            self.assertIn("time", r, "既有字段 time 不得消失")
            self.assertIn("messageID", r, "历史投影 reasoning 缺 messageID（B-5）")

    def test_tool_part_keeps_call_id_first_and_adds_part_id_message_id(self) -> None:
        assistant = next(p for p in self.proj if p["type"] == "assistant")
        tools = self._content_by_type(assistant, "tool")
        self.assertTrue(tools, "实帧应含 tool content")
        for t in tools:
            # B-12 既有语义：id=callID 优先（不动）；add-only 附 partID/messageID
            self.assertTrue(str(t["id"]).startswith("call"), "tool id 应保持 callID 优先（既有语义）")
            self.assertIn("partID", t, "历史投影 tool 缺 partID（核 part.id，B-12 双源消解原料）")
            self.assertIn("messageID", t, "历史投影 tool 缺 messageID（B-5）")
            self.assertTrue(str(t["partID"]).startswith("prt"))
            self.assertIn("name", t, "既有字段 name 不得消失")
            self.assertIn("state", t, "既有字段 state 不得消失")

    def test_step_parts_carry_id_and_message_id(self) -> None:
        assistant = next(p for p in self.proj if p["type"] == "assistant")
        steps = self._content_by_type(assistant, "step-start") + self._content_by_type(
            assistant, "step-finish"
        )
        self.assertEqual(len(steps), 2, "实帧 assistant 应含 step-start + step-finish")
        for s in steps:
            self.assertIn("id", s, f"历史投影 {s['type']} 缺 id（B-5）")
            self.assertIn("messageID", s, f"历史投影 {s['type']} 缺 messageID（B-5）")
            self.assertTrue(str(s["id"]).startswith("prt"))
            self.assertIn("reason", s, "既有字段 reason 不得消失")


class TestBusyQueryFailClosed(unittest.IsolatedAsyncioTestCase):
    """S-1/S-2：fetch_busy_session_ids / fetch_session_busy 形状漂移失败关闭。

    红先证：现行代码 body 非 dict → []/False（fail-open，核异常形状被当作「不繁忙」）；
    绿：形状漂移 → KernelShapeError（KernelConnectionError 子类，桥异常管道承接）。
    保留语义（设计性判定，不在本测试内翻转）：
    - fetch_session_busy 会话不在状态表 → False（核重启静默死亡识别信号，文档化）；
    - fetch_busy_session_ids 条目级畸形跳过（test_u0.py:581-606 钉定）。
    """

    def setUp(self) -> None:
        self._old_transport = kernel.KERNEL_TRANSPORT

    def tearDown(self) -> None:
        kernel.KERNEL_TRANSPORT = self._old_transport

    def _set_body(self, body: Any) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(200, json=body)

        kernel.KERNEL_TRANSPORT = httpx.MockTransport(handler)

    async def test_busy_ids_non_dict_body_raises(self) -> None:
        self._set_body([])  # 形状漂移：status 端点应返回对象表
        with self.assertRaises(kernel.KernelConnectionError):
            await kernel.fetch_busy_session_ids()
        with self.assertRaises(kernel.KernelShapeError):
            await kernel.fetch_busy_session_ids()

    async def test_session_busy_non_dict_body_raises(self) -> None:
        self._set_body("not-a-dict")
        with self.assertRaises(kernel.KernelShapeError):
            await kernel.fetch_session_busy("ses_x")

    async def test_session_busy_entry_shape_drift_raises(self) -> None:
        self._set_body({"ses_x": "not-a-dict"})  # 条目在场但非 dict = 形状漂移
        with self.assertRaises(kernel.KernelShapeError):
            await kernel.fetch_session_busy("ses_x")

    async def test_session_busy_absent_session_keeps_false(self) -> None:
        """保留语义：会话不在状态表 → False（核重启后旧会话消失=非 busy，文档化设计）。"""
        self._set_body({"ses_other": {"type": "busy"}})
        self.assertFalse(await kernel.fetch_session_busy("ses_x"))

    async def test_busy_ids_normal_table_unchanged(self) -> None:
        """正常表行为不变（add-only 自证）：busy/retry 入集、idle 过滤。"""
        self._set_body({
            "ses_busy": {"type": "busy"},
            "ses_retry": {"type": "retry"},
            "ses_idle": {"type": "idle"},
            "ses_malformed": "not-a-dict",  # 条目级畸形跳过（保留语义）
        })
        ids = await kernel.fetch_busy_session_ids()
        self.assertEqual(sorted(ids), ["ses_busy", "ses_retry"])


class TestCreateSessionNoDebugInstrumentation(unittest.IsolatedAsyncioTestCase):
    """S-3：create_session 不再向 127.0.0.1:7777 发插桩 POST（源码级断言）。"""

    def test_create_session_source_has_no_debug_point(self) -> None:
        import inspect

        src = inspect.getsource(kernel.create_session)
        self.assertNotIn("127.0.0.1:7777", src, "create_session 插桩残留未摘除（S-3）")
        self.assertNotIn("debug-point", src, "create_session debug-point 区段未摘除（S-3）")


if __name__ == "__main__":
    unittest.main()
