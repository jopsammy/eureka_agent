# -*- coding: utf-8 -*-
"""W2-A：桥 durable 工具事件 -> ``session.next.tool.*`` 帧（红先证 + 回归）。

缺陷：核（Prokaryon）在 compat ``/event`` 上产 durable ``tool.call`` /
``tool.result``；adapter ``_map_v1_event`` 未命中任何分支 → 原样透传；桥
``_stream_events`` 只把 durable 文本映射为 ``session.next.text.*``，**缺工具
映射器**。Cherry ``TYPE_MAPPERS`` 只认 ``session.next.tool.{called,success,failed}``
⇒ GUI 实时看不到任何工具调用。

写面：仅本测试文件；不写产品 / public；不 spawn dev / 不碰端口 / 不碰共享核桥。
时间墙：模块级 watchdog 110s + 单步 elapsed 断言（§4.16）。
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import threading
import time
import types
import unittest
from typing import Optional
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_w2a_tool"
WALL_S = 110.0
_STARTED = time.monotonic()
_WATCHDOG: Optional[threading.Timer] = None


def _clamp() -> None:
    elapsed = time.monotonic() - _STARTED
    if elapsed > WALL_S:
        raise AssertionError("code-level wall exceeded (%.1fs)" % elapsed)


# ---- 真实核事件形状（核 session/execution.py:1966-1972 / :1999-2011） ----------


def _tool_call(*, call_id: str = "call_1", name: str = "write",
               arguments: Optional[str] = None, mid: str = "msg_1") -> dict:
    if arguments is None:
        arguments = json.dumps({"path": "docs/a.md", "content": "x"}, ensure_ascii=False)
    return {
        "id": "evt_call_1",
        "type": "tool.call",
        "data": {
            "sessionID": SID,
            "message_id": mid,
            "tool_call_id": call_id,
            "name": name,
            "arguments": arguments,
        },
    }


def _tool_result(*, call_id: str = "call_1", name: str = "write", ok: bool = True,
                 content=None, error_code=None, mid: str = "msg_1") -> dict:
    if content is None:
        content = {"path": "docs/a.md", "bytes": 1} if ok else {"detail": "write_failed"}
    return {
        "id": "evt_result_1",
        "type": "tool.result",
        "data": {
            "sessionID": SID,
            "message_id": mid,
            "tool_call_id": call_id,
            "name": name,
            "ok": ok,
            "content": content,
            "error_code": error_code,
        },
    }


# ---- 流驱动器械（复用 test_f37_bridge_liveness / test_u0_timing 范式） ----------


class _ScriptedHandle:
    """脚本化核事件流：吐 events 后 EOF。"""

    def __init__(self, events: list) -> None:
        self.events = list(events)
        self.closed = False

    def aiter(self):
        events = list(self.events)

        async def _gen():
            for event in events:
                yield event

        return _gen()

    async def aclose(self) -> None:
        self.closed = True


class _FakeWFile:
    def __init__(self) -> None:
        self.frames: list = []

    def write(self, data) -> None:
        self.frames.append(data)

    def flush(self) -> None:
        pass


class _FakeHandler:
    """``_stream_events`` 依赖成员最小替身（真实方法借用，无 socket）。"""

    _stream_events = bridge._BridgeHandler._stream_events
    _sse_heartbeat = bridge._BridgeHandler._sse_heartbeat

    def __init__(self) -> None:
        self.wfile = _FakeWFile()
        self.connection = None
        self.server = None

    def _client_closed(self) -> bool:
        return False

    def _client_closed_cached(self) -> bool:
        return False


def _drive_stream(events: list, sid: str = SID) -> list:
    """驱动真实 ``_stream_events``，返回解析后的 SSE 帧（data: 行 JSON）。"""
    _clamp()
    handler = _FakeHandler()
    handle = _ScriptedHandle(events)
    with mock.patch.object(bridge, "_dispatch_governance_event", lambda event: None), \
            mock.patch.object(bridge, "_task_synthesizer",
                              types.SimpleNamespace(consume=lambda event: [])):
        asyncio.run(handler._stream_events(handle, sid))
    parsed: list = []
    for raw in handler.wfile.frames:
        text = raw.decode("utf-8") if isinstance(raw, (bytes, bytearray)) else str(raw)
        for line in text.splitlines():
            if line.startswith("data: "):
                parsed.append(json.loads(line[6:]))
    # 器械自检：确实产生了帧（观测动作发生）
    if not parsed:
        raise AssertionError("器械自检失败：_stream_events 未写出任何 data: 帧")
    return parsed


def _frames_of(frames: list, ftype: str) -> list:
    return [f for f in frames if f.get("type") == ftype]


# ---- 单元：_DurableToolMapper 直调（仿 _DurableTextMapper 测试风格） ------------


class ToolMapperUnit(unittest.TestCase):
    def _mapper(self):
        mapper_cls = getattr(bridge, "_DurableToolMapper", None)
        self.assertIsNotNone(
            mapper_cls,
            "RED：桥缺 _DurableToolMapper（durable tool.call/result 未被映射，GUI 无工具帧）")
        return mapper_cls()

    def test_tool_call_maps_to_called_frame_with_dict_input(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(_tool_call(call_id="c1", name="write",
                                       arguments=json.dumps({"path": "a.md"})))
        self.assertEqual(1, len(frames), "tool.call 应恰产一条 called 帧")
        frame = frames[0]
        self.assertEqual("session.next.tool.called", frame["type"])
        data = frame["data"]
        self.assertEqual("c1", data["callID"])
        self.assertEqual("write", data["tool"])
        self.assertEqual({"path": "a.md"}, data["input"])
        self.assertIsInstance(data["input"], dict, "input 必须是 dict 而非 JSON 字符串")
        self.assertEqual("msg_1", data["messageID"])
        self.assertTrue(data.get("partID"), "partID 必须为稳定 id（callID 兜底）")

    def test_invalid_arguments_preserved_as_raw(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(_tool_call(arguments="{not json"))
        self.assertEqual(
            {"raw": "{not json"}, frames[0]["data"]["input"],
            "非法 JSON 不得吞掉：input 应保留原文于 raw")

    def test_success_frame_carries_result(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(_tool_result(ok=True, content={"path": "a.md", "bytes": 1}))
        self.assertEqual(1, len(frames))
        self.assertEqual("session.next.tool.success", frames[0]["type"])
        data = frames[0]["data"]
        self.assertEqual("call_1", data["callID"])
        self.assertIn("result", data, "success 帧必须携带 result")
        self.assertEqual({"path": "a.md", "bytes": 1}, data["result"])
        self.assertNotIn("error_code", data, "error_code=None 不得出现在 success 帧")

    def test_failed_frame_carries_error(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(_tool_result(ok=False, error_code="denied",
                                         content={"detail": "denied"}))
        self.assertEqual(1, len(frames))
        self.assertEqual("session.next.tool.failed", frames[0]["type"])
        error = frames[0]["data"].get("error")
        self.assertTrue(error, "failed 帧 error 不得为空（实际=%r）" % (error,))

    # ---- V1 复核 B3：仅 `ok is True` 才 success ------------------------------

    def _result_without_ok(self, call_id: str = "c1", **extra) -> dict:
        event = _tool_result(call_id=call_id, ok=True, content={"x": 1})
        event["data"].pop("ok", None)
        event["data"].update(extra)
        return event

    def test_missing_ok_is_failed(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(self._result_without_ok())
        self.assertEqual(1, len(frames))
        self.assertEqual("session.next.tool.failed", frames[0]["type"],
                         "ok 缺失不得判 success（V1 B3）")
        self.assertEqual("tool_result_not_ok", frames[0]["data"].get("error"),
                         "无 error_code / content.detail 时 error 回退为 tool_result_not_ok")

    def test_ok_none_is_failed(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(self._result_without_ok(ok=None))
        self.assertEqual("session.next.tool.failed", frames[0]["type"],
                         "ok=None 不得判 success（V1 B3）")

    def test_ok_string_true_is_failed(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(self._result_without_ok(ok="true"))
        self.assertEqual("session.next.tool.failed", frames[0]["type"],
                         "字符串 'true' 不是 bool true，不得判 success（V1 B3）")

    def test_missing_ok_error_order(self) -> None:
        detail_frames = self._mapper().map(
            self._result_without_ok(content={"detail": "boom"}))
        self.assertEqual("boom", detail_frames[0]["data"].get("error"),
                         "ok 缺失时按 content.detail 定 error")
        code_frames = self._mapper().map(
            self._result_without_ok(error_code="denied", content={"detail": "boom"}))
        self.assertEqual("denied", code_frames[0]["data"].get("error"),
                         "error_code 优先于 content.detail")

    def test_replay_same_call_id_deduped(self) -> None:
        mapper = self._mapper()
        call = _tool_call(call_id="dup")
        result = _tool_result(call_id="dup", ok=True)
        self.assertEqual(1, len(mapper.map(call)), "首个 tool.call 应产帧")
        self.assertEqual([], mapper.map(call), "同 callID 重复 tool.call 必须 0 帧")
        self.assertEqual(1, len(mapper.map(result)), "首个终帧应产帧")
        self.assertEqual([], mapper.map(result), "同 callID 重复终帧必须 0 帧")

    def test_already_mapped_tool_frame_passthrough(self) -> None:
        mapper = self._mapper()
        event = {"type": "session.next.tool.called",
                 "data": {"callID": "c9", "tool": "bash", "input": {}}}
        frames = mapper.map(event)
        self.assertEqual([event], frames,
                         "已映射的 session.next.tool.* 必须原样返回（不双发、不重映射）")

    def test_non_tool_event_ignored(self) -> None:
        mapper = self._mapper()
        self.assertEqual([], mapper.map({"type": "session.status",
                                         "data": {"sessionID": SID}}))
        self.assertEqual([], mapper.map(None))

    # ---- B1：success/failed 关联 called 的 input + 帧 time -------------------

    def _with_ms(self, event: dict, ms: int) -> dict:
        event = json.loads(json.dumps(event))
        event["appended_at_ms"] = ms
        return event

    def test_success_carries_input_and_time_from_prior_called(self) -> None:
        mapper = self._mapper()
        call = self._with_ms(
            _tool_call(call_id="cin", arguments=json.dumps({"path": "b.md"})), 1000)
        called = mapper.map(call)
        self.assertEqual({"start": 1000}, called[0]["data"].get("time"),
                         "called 帧应带 time.start（取 appended_at_ms）")
        result = self._with_ms(_tool_result(call_id="cin", ok=True,
                                            content={"bytes": 2}), 2000)
        frames = mapper.map(result)
        self.assertEqual(1, len(frames))
        data = frames[0]["data"]
        self.assertEqual({"path": "b.md"}, data.get("input"),
                         "success 帧应关联 called 的 input")
        self.assertEqual({"end": 2000}, data.get("time"),
                         "success 帧应带 time.end")

    def test_failed_carries_input_and_time_from_prior_called(self) -> None:
        mapper = self._mapper()
        call = self._with_ms(
            _tool_call(call_id="cf", arguments=json.dumps({"cmd": "ls"})), 3000)
        mapper.map(call)
        result = self._with_ms(_tool_result(call_id="cf", ok=False,
                                            error_code="denied",
                                            content={"detail": "denied"}), 4000)
        frames = mapper.map(result)
        data = frames[0]["data"]
        self.assertEqual({"cmd": "ls"}, data.get("input"),
                         "failed 帧应关联 called 的 input")
        self.assertEqual({"end": 4000}, data.get("time"))

    def test_result_without_prior_called_has_no_input(self) -> None:
        mapper = self._mapper()
        frames = mapper.map(_tool_result(call_id="lonely", ok=True))
        self.assertEqual(1, len(frames))
        self.assertNotIn("input", frames[0]["data"],
                         "未见 called 的 callID 不得臆造 input")
        self.assertNotIn("time", frames[0]["data"],
                         "无可用时间不得伪造 time 键")


# ---- 集成：真实 _stream_events 输出工具帧 ------------------------------------


class StreamIntegration(unittest.TestCase):
    def test_tool_call_and_result_reach_gui_namespace(self) -> None:
        frames = _drive_stream([
            _tool_call(call_id="c1", name="write", arguments=json.dumps({"path": "a.md"})),
            _tool_result(call_id="c1", name="write", ok=True, content={"bytes": 1}),
        ])
        called = _frames_of(frames, "session.next.tool.called")
        success = _frames_of(frames, "session.next.tool.success")
        self.assertEqual(1, len(called), "GUI 命名空间必须收到恰一条 called 帧")
        self.assertEqual(1, len(success), "GUI 命名空间必须收到恰一条 success 帧")
        self.assertIsInstance(called[0]["data"]["input"], dict)
        self.assertEqual({"path": "a.md"}, called[0]["data"]["input"])
        # 不双发：被工具映射器消费的原始 durable 事件不得再原样透传
        self.assertEqual([], _frames_of(frames, "tool.call"),
                         "被消费的 tool.call 不得再原样透传（双帧）")
        self.assertEqual([], _frames_of(frames, "tool.result"),
                         "被消费的 tool.result 不得再原样透传（双帧）")

    def test_failed_result_reaches_failed_frame(self) -> None:
        frames = _drive_stream([
            _tool_call(call_id="c2", name="bash", arguments=json.dumps({"cmd": "ls"})),
            _tool_result(call_id="c2", name="bash", ok=False, error_code="denied",
                         content={"detail": "denied"}),
        ])
        failed = _frames_of(frames, "session.next.tool.failed")
        self.assertEqual(1, len(failed))
        self.assertTrue(failed[0]["data"].get("error"))

    def test_replay_in_stream_single_called(self) -> None:
        call = _tool_call(call_id="c3", name="read")
        result = _tool_result(call_id="c3", name="read", ok=True)
        frames = _drive_stream([call, call, result, result])
        self.assertEqual(1, len(_frames_of(frames, "session.next.tool.called")))
        self.assertEqual(1, len(_frames_of(frames, "session.next.tool.success")))

    def test_text_frames_unchanged(self) -> None:
        """不得影响文本帧：durable 文本仍产 started/delta/ended。"""
        part = {
            "id": "evt_text_1",
            "type": "part.text",
            "data": {"sessionID": SID, "message_id": "m1", "part_id": "p1",
                     "seq": 1, "text": "hello"},
        }
        frames = _drive_stream([part])
        types = [f.get("type") for f in frames]
        for expected in ("session.next.text.started", "session.next.text.delta",
                         "session.next.text.ended"):
            self.assertIn(expected, types, "文本帧行为不得因工具映射器改变")


# ---- 历史投影：readmodel tool part 的 arguments -> state.input -----------------


class HistoryProjection(unittest.TestCase):
    def test_tool_call_arguments_into_state_input(self) -> None:
        item = {
            "message_id": "m1", "role": "assistant", "created_at_ms": 1000,
            "parts": [
                {"part_id": "p3", "type": "tool_call", "seq": 2,
                 "data": {"name": "bash", "tool_call_id": "call_1",
                          "arguments": json.dumps({"cmd": "ls"})}},
                {"part_id": "p4", "type": "tool_result", "seq": 3,
                 "data": {"ok": True, "content": "out", "tool_call_id": "call_1"}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        self.assertIsNotNone(normalized)
        tool = [p for p in normalized["parts"] if p.get("type") == "tool"][0]
        state = tool.get("state")
        self.assertIsInstance(state, dict)
        self.assertIsInstance(state.get("input"), dict,
                              "历史 tool part 的 arguments 必须解析为 state.input（dict）")
        self.assertEqual({"cmd": "ls"}, state["input"])
        self.assertEqual("completed", state.get("status"))

    def test_tool_call_without_result_synthesized_completed(self) -> None:
        item = {
            "message_id": "m2", "role": "assistant", "created_at_ms": 2000,
            "parts": [
                {"part_id": "p5", "type": "tool_call", "seq": 0,
                 "data": {"name": "read", "tool_call_id": "call_9",
                          "arguments": json.dumps({"path": "a.md"})}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        tool = [p for p in normalized["parts"] if p.get("type") == "tool"][0]
        state = tool["state"]
        self.assertEqual("completed", state.get("status"),
                         "历史里出现即视为已完成（无显式状态字段）")
        self.assertEqual({"path": "a.md"}, state.get("input"))

    # ---- V1 复核 B6：dict / list 形态 arguments -> state.input ------------------

    def test_dict_arguments_into_state_input(self) -> None:
        item = {
            "message_id": "m4", "role": "assistant", "created_at_ms": 4000,
            "parts": [
                {"part_id": "p7", "type": "tool_call", "seq": 0,
                 "data": {"name": "bash", "tool_call_id": "call_d",
                          "arguments": {"cmd": "ls"}}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        tool = [p for p in normalized["parts"] if p.get("type") == "tool"][0]
        self.assertEqual({"cmd": "ls"}, tool["state"].get("input"),
                         "dict 形态 arguments 必须原样进 state.input（V1 B6）")

    def test_list_arguments_wrapped_as_raw(self) -> None:
        item = {
            "message_id": "m5", "role": "assistant", "created_at_ms": 5000,
            "parts": [
                {"part_id": "p8", "type": "tool_call", "seq": 0,
                 "data": {"name": "multi", "tool_call_id": "call_l",
                          "arguments": ["a", "b"]}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        tool = [p for p in normalized["parts"] if p.get("type") == "tool"][0]
        self.assertEqual({"raw": ["a", "b"]}, tool["state"].get("input"),
                         "list 形态 arguments 包一层 raw（与 mapper 同口径）")

    def test_dict_arguments_with_result_keeps_r13_5_shape(self) -> None:
        item = {
            "message_id": "m6", "role": "assistant", "created_at_ms": 6000,
            "parts": [
                {"part_id": "p9", "type": "tool_call", "seq": 0,
                 "data": {"name": "bash", "tool_call_id": "call_r",
                          "arguments": {"cmd": "ls"}}},
                {"part_id": "p10", "type": "tool_result", "seq": 1,
                 "data": {"ok": True, "content": "out", "tool_call_id": "call_r"}},
            ],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        tool = [p for p in normalized["parts"] if p.get("type") == "tool"][0]
        self.assertEqual({"status": "completed", "output": "out"}, tool["state"],
                         "含 result 合并的 dict-args part 维持 r13_5 精确形状")

    def test_text_part_unchanged(self) -> None:
        item = {
            "message_id": "m3", "role": "assistant", "created_at_ms": 3000,
            "parts": [{"part_id": "p6", "type": "text", "seq": 0,
                       "data": {"text": "hello"}}],
        }
        normalized = kernel._normalize_prokaryon_message(item)
        text = normalized["parts"][0]
        self.assertEqual({"type": "text", "text": "hello", "id": "p6",
                          "messageID": "m3"}, text)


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
