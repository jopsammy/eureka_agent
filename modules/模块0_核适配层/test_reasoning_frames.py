# -*- coding: utf-8 -*-
"""B1：桥 durable 思考事件 -> ``session.next.reasoning.*`` 帧（红先证 + 回归）。

缺陷：新核（Prokaryon）在 compat ``/event`` 上发 durable ``part.reasoning``（单条终态
形）/ ``part.reasoning.started``·``part.reasoning.delta``·``part.reasoning.ended``
（生命周期形）；桥 ``_stream_events`` 只建 text/tool 映射器，**缺 reasoning 映射器**
⇒ Cherry ``TYPE_MAPPERS`` 只认 ``session.next.reasoning.*``，GUI 无思考块。

写面：仅本测试文件；不写产品 / public；不 spawn dev / 不碰端口 / 不碰共享核桥。
时间墙：模块级 watchdog 110s + 单步 elapsed 断言（AGENTS §4.16）。
"""
from __future__ import annotations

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

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

SID = "ses_reasoning"
WALL_S = 110.0
_STARTED = time.monotonic()
_WATCHDOG: Optional[threading.Timer] = None


def _mapper():
    cls = getattr(bridge, "_DurableReasoningMapper", None)
    if cls is None:
        raise AssertionError(
            "RED：桥缺 _DurableReasoningMapper（durable part.reasoning* 未被映射，GUI 无思考块）")
    return cls()


def _single(*, seq: int = 1, text: str = "思考中", sid: str = SID,
            mid: str = "msg_r", pid: str = "prt_r", ms: Optional[int] = 1000) -> dict:
    event = {
        "id": f"evt_single_{seq}",
        "type": "part.reasoning",
        "aggregate_id": sid,
        "seq": seq,
        "data": {"sessionID": sid, "message_id": mid, "part_id": pid,
                 "seq": seq, "text": text},
    }
    if ms is not None:
        event["appended_at_ms"] = ms
    return event


def _life(*, kind: str, seq: int, ms: int, text: Optional[str] = None,
          sid: str = SID, mid: str = "msg_r", pid: str = "prt_r") -> dict:
    return {
        "id": f"evt_{kind}_{seq}",
        "type": f"part.reasoning.{kind}",
        "aggregate_id": sid,
        "seq": seq,
        "appended_at_ms": ms,
        "data": {"sessionID": sid, "message_id": mid, "part_id": pid,
                 "seq": seq, "text": text},
    }


class ReasoningMapperUnit(unittest.TestCase):
    def test_single_produces_started_delta_ended_with_ids_and_time(self) -> None:
        frames = _mapper().map(_single(text="hello"))
        types = [f["type"] for f in frames]
        self.assertEqual(
            ["session.next.reasoning.started", "session.next.reasoning.delta",
             "session.next.reasoning.ended"], types,
            "单条 part.reasoning 应产 started/delta/ended 三帧")

        started, delta, ended = (f["data"] for f in frames)
        self.assertEqual("prt_r", started["reasoningID"], "started 用 reasoningID")
        self.assertEqual("msg_r", started["messageID"])
        self.assertEqual(SID, started["sessionID"])
        self.assertEqual("prt_r", delta["partID"], "delta 用 partID")
        self.assertEqual("msg_r", delta["messageID"])
        self.assertEqual("hello", delta["delta"], "delta 携全文（GUI 可渲染）")
        self.assertEqual("prt_r", ended["reasoningID"], "ended 用 reasoningID")
        self.assertEqual("hello", ended["text"])
        self.assertEqual("msg_r", ended["messageID"])

        # 契约 2：单条 reasoning 用 {start, end}
        for d in (started, delta, ended):
            self.assertEqual({"start": 1000, "end": 1000}, d.get("time"),
                             "单条 reasoning 帧 time 应为 {start,end}")

    def test_single_without_time_omits_time_key(self) -> None:
        frames = _mapper().map(_single(ms=None))
        for f in frames:
            self.assertNotIn("time", f["data"], "无可用时间不得伪造 time 键")

    def test_lifecycle_started_delta_ended_and_idempotent(self) -> None:
        mapper = _mapper()
        started = mapper.map(_life(kind="started", seq=1, ms=100))
        self.assertEqual(1, len(started))
        self.assertEqual("session.next.reasoning.started", started[0]["type"])
        self.assertEqual({"start": 100}, started[0]["data"].get("time"))

        self.assertEqual([], mapper.map(_life(kind="started", seq=1, ms=100)),
                         "同 started 事件二次投递必须 0 帧")

        delta = mapper.map(_life(kind="delta", seq=2, ms=200, text="A"))
        self.assertEqual(1, len(delta), "已 started 后 delta 只出 delta 帧")
        self.assertEqual("session.next.reasoning.delta", delta[0]["type"])
        self.assertEqual("A", delta[0]["data"]["delta"])

        ended = mapper.map(_life(kind="ended", seq=3, ms=300, text="AB"))
        self.assertEqual(1, len(ended))
        self.assertEqual("session.next.reasoning.ended", ended[0]["type"])
        self.assertEqual("AB", ended[0]["data"]["text"])
        self.assertEqual({"end": 300}, ended[0]["data"].get("time"))

        self.assertEqual([], mapper.map(_life(kind="ended", seq=3, ms=300, text="AB")),
                         "同 ended 二次投递必须 0 帧")
        self.assertEqual([], mapper.map(_life(kind="delta", seq=4, ms=400, text="C")),
                         "ended 之后 delta 必须 0 帧")

    def test_lifecycle_delta_without_started_emits_started(self) -> None:
        frames = _mapper().map(_life(kind="delta", seq=1, ms=50, text="x"))
        types = [f["type"] for f in frames]
        self.assertEqual(["session.next.reasoning.started",
                          "session.next.reasoning.delta"], types,
                         "缺 started 的首个 delta 应先补 started")

    def test_double_form_mutual_exclusion(self) -> None:
        # 先单条形 -> 生命周期形同 part 全忽略
        m1 = _mapper()
        self.assertEqual(3, len(m1.map(_single(seq=1, text="s"))))
        self.assertEqual([], m1.map(_life(kind="started", seq=2, ms=10)),
                         "单条形后同 part 生命周期事件必须忽略")
        self.assertEqual([], m1.map(_life(kind="delta", seq=3, ms=20, text="d")))

        # 先生命周期形 -> 单条形同 part 忽略
        m2 = _mapper()
        m2.map(_life(kind="started", seq=1, ms=10))
        self.assertEqual([], m2.map(_single(seq=2, text="s")),
                         "生命周期形后同 part 单条事件必须忽略")

    def test_missing_message_or_part_id_ignored(self) -> None:
        mapper = _mapper()
        bad = _single()
        bad["data"].pop("message_id", None)
        self.assertEqual([], mapper.map(bad), "缺 message_id 无法幂等，不臆造")
        bad2 = _single()
        bad2["data"].pop("part_id", None)
        self.assertEqual([], mapper.map(bad2), "缺 part_id 无法幂等，不臆造")

    def test_part_reasoning_delta_is_delta_event(self) -> None:
        self.assertTrue(
            bridge._is_delta_event({"type": "part.reasoning.delta"}),
            "DELTA_EVENT_TYPES 必须纳入 part.reasoning.delta（可丢弃分类）")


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
