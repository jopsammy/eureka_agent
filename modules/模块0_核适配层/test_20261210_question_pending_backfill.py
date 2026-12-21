# -*- coding: utf-8 -*-
"""2026-12-10：question 历史回填待答态修复（先红后绿）。

缺陷：核在 dispatch 前先落 tool.call，`question` 等待人类期间没有 tool.result；
`_normalize_prokaryon_message` 的 tool 分支对「无 result」默认 status='completed'，
导致切回/刷新走核快照回填后 question 卡进入完成态、失去选项与提交钮（不可答）。

判据：
- [绿] question tool_call 无 result、有 arguments.questions ⇒ state.status='pending'，
  且 state.input.questions 保留。
- [绿] question 有 tool_result（ok/err）⇒ 仍 completed/error（不回退成 pending）。
- [绿] 非 question 工具无 result ⇒ 仍 completed（既有历史语义不变）。

变更档：.trae/documents/20261210_模块0_question历史回填待答态修复.md
写面：仅本测试文件；不写产品 / public；不 spawn dev / 不碰端口 / 不碰共享核桥。
时间墙：模块级 watchdog 110s（§4.16）。
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time
import unittest
from typing import Optional

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

WALL_S = 110.0
_STARTED = time.monotonic()
_WATCHDOG: Optional[threading.Timer] = None

_QUESTIONS = [
    {"question": "是否继续？", "header": "继续", "options": [{"label": "是"}, {"label": "否"}]}
]


def _tool_part(normalized: dict) -> dict:
    return [p for p in normalized["parts"] if p.get("type") == "tool"][0]


class QuestionPendingBackfill(unittest.TestCase):
    def test_question_without_result_synthesized_pending(self) -> None:
        """先红：修前该用例 FAIL（status='completed'）；修后应为 'pending'。"""
        item = {
            "message_id": "mq1", "role": "assistant", "created_at_ms": 1000,
            "parts": [
                {"part_id": "pq1", "type": "tool_call", "seq": 0,
                 "data": {"name": "question", "tool_call_id": "call_q1",
                          "arguments": json.dumps({"questions": _QUESTIONS})}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        tool = _tool_part(normalized)
        state = tool["state"]
        self.assertEqual("pending", state.get("status"),
                         "无 result 的 question 历史回填必须为 pending（待答）")
        self.assertIsInstance(state.get("input"), dict)
        self.assertEqual(_QUESTIONS, state["input"].get("questions"),
                         "state.input.questions 必须保留（选项/提交依赖）")

    def test_question_dict_arguments_without_result_pending(self) -> None:
        """dict 形态 arguments 同判（B6 路径），仍为 pending。"""
        item = {
            "message_id": "mq2", "role": "assistant", "created_at_ms": 2000,
            "parts": [
                {"part_id": "pq2", "type": "tool_call", "seq": 0,
                 "data": {"name": "question", "tool_call_id": "call_q2",
                          "arguments": {"questions": _QUESTIONS}}},
            ],
        }
        tool = _tool_part(kernel._normalize_prokaryon_message(item))
        self.assertEqual("pending", tool["state"].get("status"))
        self.assertEqual(_QUESTIONS, tool["state"]["input"].get("questions"))

    def test_question_with_ok_result_stays_completed(self) -> None:
        """已答 question（有 result ok）仍 completed，不回退 pending。"""
        item = {
            "message_id": "mq3", "role": "assistant", "created_at_ms": 3000,
            "parts": [
                {"part_id": "pq3", "type": "tool_call", "seq": 0,
                 "data": {"name": "question", "tool_call_id": "call_q3",
                          "arguments": json.dumps({"questions": _QUESTIONS})}},
                {"part_id": "pr3", "type": "tool_result", "seq": 1,
                 "data": {"ok": True, "content": "answered", "tool_call_id": "call_q3"}},
            ],
        }
        tool = _tool_part(kernel._normalize_prokaryon_message(item))
        self.assertEqual("completed", tool["state"].get("status"))

    def test_question_with_error_result_stays_error(self) -> None:
        """已拒 question（result ok=False）仍 error，不回退 pending。"""
        item = {
            "message_id": "mq4", "role": "assistant", "created_at_ms": 4000,
            "parts": [
                {"part_id": "pq4", "type": "tool_call", "seq": 0,
                 "data": {"name": "question", "tool_call_id": "call_q4",
                          "arguments": json.dumps({"questions": _QUESTIONS})}},
                {"part_id": "pr4", "type": "tool_result", "seq": 1,
                 "data": {"ok": False, "content": "rejected", "tool_call_id": "call_q4"}},
            ],
        }
        tool = _tool_part(kernel._normalize_prokaryon_message(item))
        self.assertEqual("error", tool["state"].get("status"))

    def test_non_question_without_result_stays_completed(self) -> None:
        """回归：非 question 工具无 result 仍 completed（既有历史语义不变）。"""
        item = {
            "message_id": "mr1", "role": "assistant", "created_at_ms": 5000,
            "parts": [
                {"part_id": "pr5", "type": "tool_call", "seq": 0,
                 "data": {"name": "read", "tool_call_id": "call_r5",
                          "arguments": json.dumps({"path": "a.md"})}},
            ],
        }
        tool = _tool_part(kernel._normalize_prokaryon_message(item))
        self.assertEqual("completed", tool["state"].get("status"),
                         "非 question 工具维持「无结果≈已完成」既有语义")


def _clamp() -> None:
    elapsed = time.monotonic() - _STARTED
    if elapsed > WALL_S:
        raise AssertionError("code-level wall exceeded (%.1fs)" % elapsed)


def setUpModule() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(WALL_S, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def tearDownModule() -> None:
    global _WATCHDOG
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
        _WATCHDOG = None


if __name__ == "__main__":
    unittest.main(verbosity=2)
