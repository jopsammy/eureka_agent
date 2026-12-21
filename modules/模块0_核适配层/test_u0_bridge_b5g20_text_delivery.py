# -*- coding: utf-8 -*-
"""F702 面-D · B5/G20 · H1（assistant 文本投递）红先证 + 回归单测（终版）。

写面：仅本测试文件 + `test_reports/f702/f/f1fix/run-20261127T004247Z/h1/**`；
不写产品/public，不 spawn dev、不碰端口、不碰共享核/桥。

终版口径（lead 复核裁定）：
  产品只改一处 —— `_resolve_run_start_seq` 取 kernel / BP-4 的 **monotonic max**。
  不保留 `_Bp3TerminalTracker.observe` 的 durable-text 早退 bypass（违反既有
  post-terminal 文本抑制契约，破坏 exactly-once）。

被测行为：
  A. 陈旧 `/state` 核值（kernel=0）不得把 run 起点从 prompt 时 BP-4 的新值（8）
     回退——旧代码「kernel 优先」返回 0，max 修复返回 8。
  B. live 形状：turn1 terminal(seq=8) 后 turn3 part.text(seq=15) 在新 run scope（rs8）
     下 forward=True 且 map 出 started/delta/ended（旧代码因 run 起点回退到 0，seq15
     落 rs0 命中旧 terminal → 被吞）。
  C. 旧 post-terminal 文本抑制语义**未破**：同 run（bp4=0）terminal(seq5) 后
     part.text(seq6) 仍 forward=False + 1 个 bridge.post_terminal_event 诊断帧。
  D. mapper exactly-once：同 part.text 二次 map → 0 帧；同 terminal_event_id 二次 →
     forward=False。

两跑制：`--red-before` 把 `_resolve_run_start_seq` 消融为旧「kernel 优先」实现，
对**修复前语义**跑 A/B，期望 `AssertionError`；恢复真实实现后同断言转绿。
"""

import os
import sys
import threading
import unittest
from typing import Optional
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402

_SID = "ses_b5g20_h1"

_ACCEPTED_AT = "2026-11-27T00:00:00.000Z"
_CONFIRMED_AT = "2026-11-27T00:00:02.000Z"

_WATCHDOG: Optional[threading.Timer] = None


def _terminal_data(sid: str, seq: int) -> dict:
    return {
        "session_id": sid,
        "terminal_id": f"term_h1_{seq:04d}",
        "terminal_event_id": f"evt_term_{seq:04d}",
        "terminal_seq": seq,
        "transaction_id": f"txn_h1_{seq:04d}",
        "idempotency_key": f"idem_h1_{seq:04d}",
        "reason": "interrupted",
        "cause": "user_cancel",
        "error_code": None,
        "error_details": None,
        "forced": True,
        "scope_kind": "node",
        "scope_digest": "sha256:" + "a" * 64,
        "cascade_policy": "none",
        "cascade_ordering": "independent",
        "accepted_at": _ACCEPTED_AT,
        "terminal_at": _ACCEPTED_AT,
        "committed_at": _CONFIRMED_AT,
        "confirmed_at": _CONFIRMED_AT,
        "lease_id": f"lease_h1_{seq:04d}",
        "executor_shard_id": None,
        "fencing_token": 7,
        "interrupt_id": "int_1",
        "final_message_id": "msg_1",
        "failed_shard_id": None,
        "actor": "human",
        "state": "terminal",
    }


def _terminal_event(seq: int = 8, sid: str = _SID,
                    event_id: Optional[str] = None) -> dict:
    event_id = event_id or f"evt_term_{seq:04d}"
    data = _terminal_data(sid, seq)
    data["terminal_event_id"] = event_id
    return {
        "id": event_id,
        "event_id": event_id,
        "aggregate_id": sid,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": 7,
        "schema_version": 1,
        "appended_at_ms": 1764200002500,
        "data": data,
    }


def _part_text_event(seq: int = 15, sid: str = _SID,
                     mid: str = "msg_h1", pid: str = "prt_h1",
                     text: str = "assistant body") -> dict:
    return {
        "id": f"evt_part_text_{seq}",
        "event_id": f"evt_part_text_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": "part.text",
        "durable": True,
        "data": {
            "sessionID": sid,
            "message_id": mid,
            "part_id": pid,
            "seq": seq,
            "text": text,
        },
    }


def _busy_event(seq: int = 16, sid: str = _SID) -> dict:
    return {
        "id": f"evt_busy_{seq}",
        "event_id": f"evt_busy_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": "session.status",
        "durable": True,
        "data": {"sessionID": sid, "status": "busy"},
    }


def _reset_all() -> None:
    # 联动清 kernel 采信缓存（见 _bp4_run_start_seq_reset）。
    bridge._bp4_run_start_seq_reset()


def _old_resolve_run_start_seq(session_id: str) -> Optional[int]:
    """修复前语义（消融用）：kernel 优先 -> BP-4 回退（陈旧核值会回退 run 起点）。"""
    kernel_value = bridge._kernel_run_start_seq_get(session_id)
    if kernel_value is not None:
        return kernel_value
    return bridge._bp4_valid_run_start_seq(bridge._bp4_run_start_seq_get(session_id))


class H1LiveShape(unittest.TestCase):
    """A + B：陈旧核值不回退 + live 形状文本可投递。"""

    def setUp(self) -> None:
        _reset_all()

    def test_live_shape_stale_kernel_does_not_regress_and_text_forwarded(self) -> None:
        # live 形状：prompt 时 BP-4 记录新 run 起点 8；随后旧 /state 轮询写入陈旧核值 0。
        bridge._bp4_run_start_seq_record(_SID, 8)
        bridge._kernel_run_start_seq_record(_SID, 0)
        # 修复前（kernel 优先）= 0；monotonic max = 8。
        self.assertEqual(8, bridge._resolve_run_start_seq(_SID),
                         "陈旧核值 0 不得把 run 起点从 BP-4 的 8 回退")

        tracker = bridge._Bp3TerminalTracker()
        mapper = bridge._DurableTextMapper()
        # turn1 terminal(seq=8)：max=8 ⇒ seq<=run_start ⇒ runId=None（仍投影）。
        forward_t, _ = tracker.observe(_terminal_event(seq=8))
        self.assertTrue(forward_t, "turn1 terminal 应正常投影")

        # turn3 part.text(seq=15)：新 run scope rs8，不被旧 terminal 抑制。
        part = _part_text_event(seq=15, text="assistant body")
        forward_p, extras_p = tracker.observe(part)
        self.assertTrue(forward_p,
                        "seq15 在新 run scope(rs8) 下应 forward（旧代码回退到 rs0 被吞）")
        self.assertEqual([], extras_p)

        frames = mapper.map(part)
        types = [f.get("type") for f in frames]
        self.assertEqual(
            ["session.next.text.started", "session.next.text.delta",
             "session.next.text.ended"], types,
            "part.text 单条终态形应产 started/delta/ended")
        delta = next(f for f in frames if f["type"] == "session.next.text.delta")
        ended = next(f for f in frames if f["type"] == "session.next.text.ended")
        self.assertEqual("assistant body", delta["data"]["delta"])
        self.assertTrue(delta["data"]["text"], "delta 文本不得为空（renderer 取文）")
        self.assertEqual("assistant body", ended["data"]["text"])


class H1PreservedSemantics(unittest.TestCase):
    """C + D：旧 post-terminal 文本抑制 / exactly-once 语义未破。"""

    def setUp(self) -> None:
        _reset_all()

    def test_post_terminal_text_still_suppressed_same_run(self) -> None:
        # 同 run（bp4=0）：terminal(seq5) 后 part.text(seq6) 仍被抑制 + 诊断帧。
        bridge._bp4_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        forward, extras = tracker.observe(_part_text_event(seq=6))
        self.assertFalse(forward,
                         "同 run post-terminal 文本抑制语义必须保留（bypass 已撤销）")
        self.assertEqual(1, len(extras))
        self.assertEqual(bridge._BP3_POST_TERMINAL_TYPE, extras[0]["type"])

    def test_text_mapper_exactly_once(self) -> None:
        mapper = bridge._DurableTextMapper()
        part = _part_text_event(seq=15, text="assistant body")
        self.assertEqual(3, len(mapper.map(part)))
        self.assertEqual([], mapper.map(part),
                         "同 (mid,pid,seq) 二次 map 必须 0 帧")

    def test_terminal_event_id_still_deduped(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=8, event_id="evt_term_0008"))
        forward, extras = tracker.observe(
            _terminal_event(seq=8, event_id="evt_term_0008"))
        self.assertFalse(forward, "同 terminal_event_id 二次投递必须仍被抑制")
        self.assertEqual(1, len(extras))
        self.assertEqual("evt_term_0008", extras[0]["first_terminal_event_id"])

    def test_run_start_none_does_not_seal_session(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward_t, _ = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward_t)
        forward_b, extras_b = tracker.observe(_busy_event(seq=6))
        self.assertTrue(forward_b, "run 不可判定时不得按 session 封口（契约 D）")
        self.assertEqual([], extras_b)


class TextFrameTime(unittest.TestCase):
    """B1：durable text 帧补 time（契约 2）。"""

    def test_single_part_text_carries_time(self) -> None:
        part = _part_text_event(seq=15, text="body")
        part["appended_at_ms"] = 5000
        frames = bridge._DurableTextMapper().map(part)
        self.assertEqual(3, len(frames))
        for f in frames:
            self.assertEqual({"start": 5000, "end": 5000}, f["data"].get("time"),
                             "单条 part.text 三帧均应带 {start,end} time")

    def test_lifecycle_part_text_time(self) -> None:
        mapper = bridge._DurableTextMapper()

        def _ev(kind: str, seq: int, ms: int, text=None) -> dict:
            return {"id": f"e_{kind}_{seq}", "type": f"part.text.{kind}",
                    "aggregate_id": _SID, "seq": seq, "appended_at_ms": ms,
                    "data": {"sessionID": _SID, "message_id": "m_t",
                             "part_id": "p_t", "seq": seq, "text": text}}

        started = mapper.map(_ev("started", 1, 100))
        self.assertEqual({"start": 100}, started[0]["data"].get("time"),
                         "started 帧 time.start")
        delta = mapper.map(_ev("delta", 2, 200, "A"))
        self.assertEqual("A", delta[0]["data"]["delta"])
        self.assertEqual({"start": 200}, delta[0]["data"].get("time"),
                         "delta 帧 time.start")
        ended = mapper.map(_ev("ended", 3, 300, "AB"))
        self.assertEqual({"end": 300}, ended[0]["data"].get("time"),
                         "ended 帧 time.end")

    def test_part_text_without_time_omits_time_key(self) -> None:
        frames = bridge._DurableTextMapper().map(
            _part_text_event(seq=15, text="body"))
        for f in frames:
            self.assertNotIn("time", f["data"], "无可用时间不得伪造 time 键")


# ---- 消融复现（修复前语义）：RED ------------------------------------------------

def _red_check(label: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"label": label, "raised_assertion_error": True, "detail": str(exc)}
    return {"label": label, "raised_assertion_error": False, "detail": ""}


def red_before_checks() -> dict:
    results: list = []

    def red_resolve() -> None:
        _reset_all()
        bridge._bp4_run_start_seq_record(_SID, 8)
        bridge._kernel_run_start_seq_record(_SID, 0)
        assert bridge._resolve_run_start_seq(_SID) == 8, \
            "A：陈旧核值 0 把 run 起点回退（修复前语义，应为 8）"

    def red_text() -> None:
        _reset_all()
        bridge._bp4_run_start_seq_record(_SID, 8)
        bridge._kernel_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=8))
        forward, _extras = tracker.observe(_part_text_event(seq=15))
        assert forward, \
            "B：seq15 被旧 run(rs0) terminal 吞掉（修复前语义，应 forward）"

    patch = mock.patch.object(bridge, "_resolve_run_start_seq",
                              _old_resolve_run_start_seq)
    patch.start()
    try:
        results.append(_red_check("red_resolve_stale_kernel_regresses", red_resolve))
        results.append(_red_check("red_text_swallowed_by_old_run", red_text))
    finally:
        patch.stop()
    return {"red_results": results,
            "red_non_tautological": all(r["raised_assertion_error"] for r in results)}


def setUpModule() -> None:
    global _WATCHDOG
    _WATCHDOG = threading.Timer(110.0, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def tearDownModule() -> None:
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()


def main(argv: list[str] | None = None) -> int:
    import argparse
    import json

    parser = argparse.ArgumentParser()
    parser.add_argument("--red-before", action="store_true",
                        help="消融 _resolve_run_start_seq 为旧 kernel 优先（两跑制第一跑）")
    args, _unknown = parser.parse_known_args(argv)
    if args.red_before:
        red = red_before_checks()
        print(json.dumps(red, ensure_ascii=False, indent=2))
        return 0 if red["red_non_tautological"] else 1
    unittest.main(argv=[sys.argv[0]], verbosity=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
