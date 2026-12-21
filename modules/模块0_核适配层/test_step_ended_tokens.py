# -*- coding: utf-8 -*-
"""新核 `message.assistant` -> `session.next.step.ended` token 帧 + 历史 usage 透传测试。

变更档：.trae/documents/20261129_模块0_新核GUI显示链路修复.md

红先证（RED）：现行 `_map_v1_event` 无 `message.assistant` 分支（原样透传，无
`session.next.step.ended`）；`_normalize_prokaryon_message` 不映射 usage，
`_project_message` 不透传 tokens——本文件断言在改前全部 FAIL。
GREEN：实现后逐条通过。

运行：仓库根 `python -m pytest modules/模块0_核适配层/test_step_ended_tokens.py -q`。
"""

import os
import sys
import unittest
from typing import Any

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


def _assistant_event(data: dict, event_id: str = "evt_asst_1") -> dict:
    return {"id": event_id, "type": "message.assistant", "data": data}


def _base_data(**overrides: Any) -> dict:
    data: dict = {
        "sessionID": "ses_test_1",
        "message_id": "msg_asst_1",
        "role": "assistant",
        "created_at_ms": 1700000000123,
        "text": "hi",
        "usage": {
            "prompt_tokens": 11,
            "completion_tokens": 3,
            "total_tokens": 14,
            "reasoning_tokens": 5,
        },
        "tool_calls": [],
    }
    data.update(overrides)
    return data


class TestAssistantMessageMapping(unittest.TestCase):
    """`_map_v1_event` 对 message.assistant 的 token 帧映射（冻结契约）。"""

    def test_maps_to_single_step_ended_with_tokens(self) -> None:
        out = kernel._map_v1_event(_assistant_event(_base_data()))
        self.assertEqual(len(out), 1, "message.assistant 应恰产 1 帧")
        frame = out[0]
        self.assertEqual(frame["type"], "session.next.step.ended")
        d = frame["data"]
        self.assertEqual(d["sessionID"], "ses_test_1")
        self.assertEqual(d["finish"], "stop")
        self.assertEqual(d["tokens"]["input"], 11)
        self.assertEqual(d["tokens"]["output"], 3)
        self.assertEqual(d["tokens"]["reasoning"], 5)
        self.assertEqual(d["time"]["completed"], 1700000000123)
        self.assertEqual(d["messageID"], "msg_asst_1")

    def test_tool_calls_non_empty_finish_tool_calls(self) -> None:
        data = _base_data(tool_calls=[{"tool_call_id": "call_1", "name": "bash"}])
        out = kernel._map_v1_event(_assistant_event(data))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["data"]["finish"], "tool-calls")

    def test_no_reasoning_tokens_omits_reasoning_key(self) -> None:
        data = _base_data(usage={"prompt_tokens": 7, "completion_tokens": 2,
                                 "total_tokens": 9})
        out = kernel._map_v1_event(_assistant_event(data))
        tokens = out[0]["data"]["tokens"]
        self.assertEqual(tokens["input"], 7)
        self.assertEqual(tokens["output"], 2)
        self.assertNotIn("reasoning", tokens, "无 reasoning_tokens 时不得写 reasoning 键")

    def test_cache_passthrough(self) -> None:
        data = _base_data(usage={
            "prompt_tokens": 4, "completion_tokens": 1,
            "cache": {"read": 1, "write": 2},
        })
        out = kernel._map_v1_event(_assistant_event(data))
        self.assertEqual(out[0]["data"]["tokens"]["cache"], {"read": 1, "write": 2})

    def test_message_id_fallback_to_messageID(self) -> None:
        data = _base_data()
        del data["message_id"]
        data["messageID"] = "msg_fallback_9"
        out = kernel._map_v1_event(_assistant_event(data))
        self.assertEqual(out[0]["data"]["messageID"], "msg_fallback_9")


class TestHistoryUsageProjection(unittest.TestCase):
    """`_normalize_prokaryon_message` + `_project_message`：data.usage -> proj.tokens。"""

    def test_history_message_usage_maps_to_tokens(self) -> None:
        item = {
            "message_id": "msg_hist_1",
            "role": "assistant",
            "seq": 3,
            "created_at_ms": 1700000000456,
            "content": None,
            "data": {
                "usage": {
                    "prompt_tokens": 11,
                    "completion_tokens": 3,
                    "total_tokens": 14,
                    "reasoning_tokens": 5,
                    "cache": {"read": 1, "write": 2},
                },
            },
            "parts": [],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        self.assertIsNotNone(normalized)
        proj = kernel._project_message(normalized)
        self.assertIsNotNone(proj)
        self.assertEqual(
            proj["tokens"],
            {"input": 11, "output": 3, "reasoning": 5,
             "cache": {"read": 1, "write": 2}},
        )
        # 既有字段不得被破坏
        self.assertEqual(proj["id"], "msg_hist_1")
        self.assertEqual(proj["type"], "assistant")

    def test_history_without_usage_has_no_tokens(self) -> None:
        item = {
            "message_id": "msg_hist_2",
            "role": "user",
            "seq": 1,
            "created_at_ms": 1700000000000,
            "content": "hello",
            "data": {},
            "parts": [],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        proj = kernel._project_message(normalized)
        self.assertNotIn("tokens", proj, "无 usage 时不得伪造 tokens")


if __name__ == "__main__":
    unittest.main()
