# -*- coding: utf-8 -*-
"""R15 W1-E1：桥/适配 terminal 作用域 run 级键（红先证 + 回归新增用例）。

写面：仅本测试文件 + `test_reports/r15/w1/e1/**`；不写产品/public。
装置：纯进程内（桥/适配器直调），不 spawn dev、不碰共享核/桥端口。

契约（委派 §一）：
  A. `_terminated` / `_terminal_compat_terminated` 键 = `(sessionId, runId)`；
     `runId = "rs<run_start_seq>"`（来源 = 桥侧 BP-4 `_bp4_run_start_seq_get`）。
  B. 同一 `(sessionId, runId)` 的重复 terminal exactly-once（不投影第二次）。
  C. 同 session 新 run 的事件（busy/普通事件）不得被旧 run 抑制。
  D. `run_start_seq is None`（run 不可判定）⇒ 不按 session 封口，只按
     `terminal_event_id` 去重；诊断帧带 `runId`（可 None）与 `first_terminal_event_id`。
  E. 单一 compat 输出（不双发）；native 流保留原始 envelope。

红先证（两跑制 / 手法 7 消融）：`--red-before` 把 run 维度消融回 session 维度
（`_bp3_run_scope` / `_terminal_compat_run_id` 返回常量键），对**修复前语义**跑新
断言，期望 `AssertionError`；修复后同断言转绿。
"""

import json
import os
import sys
import threading
import time
import unittest
from typing import Any, Optional
from unittest import mock

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_http_bridge as bridge  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

_OUT_DIR = ""
_SID = "ses_r15"
_OBSERVED: dict = {"post_terminal_frames": [], "run_scope_hits": 0,
                   "run_start_reads": 0}
_WATCHDOG: Optional[threading.Timer] = None

_ACCEPTED_AT = "2026-11-18T00:00:00.000Z"
_CONFIRMED_AT = "2026-11-18T00:00:02.000Z"


def _heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(
                {"step": step, **(extra or {})}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _terminal_data(sid: str = _SID, seq: int = 5) -> dict:
    return {
        "session_id": sid,
        "terminal_id": f"term_r15_{seq:04d}",
        "terminal_event_id": f"evt_term_{seq:04d}",
        "terminal_seq": seq,
        "transaction_id": f"txn_r15_{seq:04d}",
        "idempotency_key": f"idem_r15_{seq:04d}",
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
        "lease_id": f"lease_r15_{seq:04d}",
        "executor_shard_id": None,
        "fencing_token": 7,
        "interrupt_id": "int_1",
        "final_message_id": "msg_1",
        "failed_shard_id": None,
        "actor": "human",
        "state": "terminal",
    }


def _terminal_event(seq: int = 5, sid: str = _SID,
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
        "appended_at_ms": 1760000002500,
        "data": data,
    }


def _busy_event(seq: int = 6, sid: str = _SID) -> dict:
    return {
        "id": f"evt_busy_{seq}",
        "event_id": f"evt_busy_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": "session.status",
        "durable": True,
        "data": {"sessionID": sid, "status": "busy"},
    }


def _part_event(seq: int = 6, sid: str = _SID) -> dict:
    return {
        "id": f"evt_part_{seq}",
        "event_id": f"evt_part_{seq}",
        "aggregate_id": sid,
        "seq": seq,
        "type": "part.text",
        "durable": True,
        "data": {"sessionID": sid, "seq": seq, "text": f"t{seq}"},
    }


def _map(event: dict) -> list:
    return kernel._map_v1_event(kernel._normalize_event(event))


def _install_provider() -> None:
    """确保适配层 provider = 桥侧 BP-4 读取面（生产接线在桥 import 时完成）。"""
    kernel._set_run_scope_provider(bridge._bp4_run_start_seq_get)


def _reset_all() -> None:
    bridge._bp4_run_start_seq_reset()
    kernel._terminal_compat_reset()
    _install_provider()


def _track_extras(extras: list) -> None:
    for frame in extras or []:
        if isinstance(frame, dict) and frame.get("type") == bridge._BP3_POST_TERMINAL_TYPE:
            _OBSERVED["post_terminal_frames"].append(frame)


class RunScopeTerminalGreen(unittest.TestCase):
    def setUp(self) -> None:
        _reset_all()

    # ---- A：键形状 / runId 来源 ------------------------------------------------
    def test_green_key_shape_and_run_id(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        _OBSERVED["run_start_reads"] += int(
            bridge._bp4_run_start_seq_get(_SID) is not None)
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward)
        self.assertEqual(1, len(extras))
        key = (_SID, "rs0")
        self.assertIn(key, tracker._terminated, "桥 tracker 键必须是 (sessionId, runId)")
        _OBSERVED["run_scope_hits"] += 1

        out = _map(_terminal_event(seq=5))
        self.assertEqual(["session.idle"], [e.get("type") for e in out])
        self.assertIn((_SID, "rs0"), kernel._terminal_compat_terminated,
                      "适配层键必须是 (sessionId, runId)")

    def test_green_provider_installed_from_bridge(self) -> None:
        _install_provider()
        self.assertIsNotNone(kernel._run_scope_provider)
        self.assertEqual(bridge._bp4_run_start_seq_get, kernel._run_scope_provider)

    # ---- C：新 run 不被旧 run 吞 ----------------------------------------------
    def test_green_new_run_events_forwarded_after_old_run_terminal(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        forward, _ = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward, "旧 run terminal 应正常投影")
        # 新 prompt：run 起点推进到 5（= 旧 run 终止 seq）
        bridge._bp4_run_start_seq_record(_SID, 5)
        for event in (_busy_event(6), _part_event(7)):
            forward, extras = tracker.observe(event)
            self.assertTrue(forward, f"新 run 事件被旧 run 吞: {event['type']}")
            self.assertEqual([], extras)
        _OBSERVED["run_scope_hits"] += 2

    def test_green_adapter_new_run_events_forwarded(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        first = _map(_terminal_event(seq=5))
        self.assertEqual(["session.idle"], [e.get("type") for e in first])
        bridge._bp4_run_start_seq_record(_SID, 5)
        out = _map(_busy_event(6))
        self.assertEqual(1, len(out), "适配层把新 run 的 busy 事件吞掉了")
        self.assertEqual("session.status", out[0].get("type"))
        out_part = _map(_part_event(7))
        self.assertEqual(1, len(out_part), "适配层把新 run 的普通事件吞掉了")

    # ---- D：run 不可判定不按 session 封口 --------------------------------------
    def test_green_run_start_none_does_not_seal_session(self) -> None:
        # 无 BP-4 登记 -> run 身份不可判定
        tracker = bridge._Bp3TerminalTracker()
        forward, _ = tracker.observe(_terminal_event(seq=5))
        self.assertTrue(forward)
        for event in (_busy_event(6), _part_event(7)):
            forward, extras = tracker.observe(event)
            self.assertTrue(forward, "run 不可判定时不得按 session 封口")
            self.assertEqual([], extras)

    def test_green_adapter_run_start_none_does_not_seal_session(self) -> None:
        first = _map(_terminal_event(seq=5))
        self.assertEqual(["session.idle"], [e.get("type") for e in first])
        out = _map(_busy_event(6))
        self.assertEqual(1, len(out), "run 不可判定时适配层不得按 session 封口")

    def test_green_unknown_run_duplicate_terminal_id_deduped(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        forward, extras = tracker.observe(_terminal_event(seq=5))
        self.assertFalse(forward, "同一 terminal_event_id 不得重复投影")
        self.assertEqual(1, len(extras))
        self.assertEqual("evt_term_0005", extras[0]["first_terminal_event_id"])
        # 不同 terminal 事件在 run 不可判定时视为可能的新 run -> 放行（契约 C/D）
        forward2, _ = tracker.observe(_terminal_event(seq=8))
        self.assertTrue(forward2, "不同终止事件不得被当作同 run 重复吞掉")
        # 适配层同一 event_id 去重
        first_map = _map(_terminal_event(seq=5))
        self.assertEqual(["session.idle"], [e.get("type") for e in first_map])
        out = _map(_terminal_event(seq=5))
        self.assertEqual([], out, "适配层同一 terminal_event_id 不得再投影")

    # ---- B：同 run exactly-once ----------------------------------------------
    def test_green_same_run_duplicate_terminal_exactly_once(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5, event_id="evt_term_0005"))
        forward, extras = tracker.observe(
            _terminal_event(seq=6, event_id="evt_term_0006"))
        self.assertFalse(forward, "同一 run 第二个 terminal 不得二次投影")
        self.assertEqual(1, len(extras))
        self.assertEqual("bridge.post_terminal_event", extras[0]["type"])
        _track_extras(extras)

        out = _map(_terminal_event(seq=5, event_id="evt_term_0005"))
        self.assertEqual(["session.idle"], [e.get("type") for e in out])
        again = _map(_terminal_event(seq=6, event_id="evt_term_0006"))
        self.assertEqual([], again, "同 run 重复 terminal 不得二次投影")

    # ---- D：诊断帧字段 --------------------------------------------------------
    def test_green_post_terminal_diag_carries_run_id(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 0)
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        forward, extras = tracker.observe(_part_event(6))
        self.assertFalse(forward)
        self.assertEqual(1, len(extras))
        frame = extras[0]
        _track_extras(extras)
        self.assertEqual("bridge.post_terminal_event", frame["type"])
        self.assertEqual("rs0", frame["runId"])
        self.assertEqual("evt_term_0005", frame["first_terminal_event_id"])

    def test_green_post_terminal_diag_run_id_null_when_unknown(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        tracker.observe(_terminal_event(seq=5))
        forward, extras = tracker.observe(_terminal_event(seq=5))
        self.assertFalse(forward)
        self.assertIn("runId", extras[0])
        self.assertIsNone(extras[0]["runId"])
        _track_extras(extras)

    # ---- 回放：旧 run terminal 不封当前 run -----------------------------------
    def test_green_prior_run_terminal_does_not_seal_current_run(self) -> None:
        bridge._bp4_run_start_seq_record(_SID, 10)
        tracker = bridge._Bp3TerminalTracker()
        prior, _ = tracker.observe_native(_terminal_event(seq=5))
        self.assertTrue(prior, "回放的旧 run terminal 仍按 native envelope 保留")
        live_busy, _ = tracker.observe_native(_busy_event(11))
        self.assertTrue(live_busy, "旧 run terminal 不得封掉当前 run 的实时事件")
        live_term, extras = tracker.observe_native(_terminal_event(seq=12))
        self.assertTrue(live_term, "当前 run terminal 应正常投影")
        self.assertEqual([], extras)

    # ---- E：单一 compat 输出 / native envelope --------------------------------
    def test_green_single_compat_output_not_double(self) -> None:
        out = _map(_terminal_event(seq=5))
        types = [e.get("type") for e in out]
        self.assertEqual(["session.idle"], types, f"单一 compat 输出被破坏: {types}")
        self.assertEqual("session.terminal", out[0].get("source_type"))

    def test_green_native_envelope_preserved(self) -> None:
        tracker = bridge._Bp3TerminalTracker()
        forward, extras = tracker.observe_native(_terminal_event(seq=5))
        self.assertTrue(forward)
        self.assertEqual([], extras, "native 流不得追加 compat 帧")


# ---- 消融复现（修复前语义）：RED ----------------------------------------------------

def _ablation_patches() -> list:
    """把 run 维度消融为常量键（= 修复前 session 级作用域）。"""
    return [
        mock.patch.object(bridge, "_bp3_run_scope", new=lambda _s, _e: ""),
        mock.patch.object(kernel, "_terminal_compat_run_id", new=lambda _s, _e, _d: ""),
    ]


def _expect_assertion(label: str, fn) -> dict:
    try:
        fn()
    except AssertionError as exc:
        return {"label": label, "raised_assertion_error": True, "detail": str(exc)}
    return {"label": label, "raised_assertion_error": False, "detail": ""}


def red_before_checks() -> dict:
    _reset_all()
    results: list[dict] = []
    patches = _ablation_patches()
    for patch in patches:
        patch.start()
    try:
        def new_run_busy() -> None:
            bridge._bp4_run_start_seq_record(_SID, 0)
            _OBSERVED["run_start_reads"] += int(
                bridge._bp4_run_start_seq_get(_SID) is not None)
            tracker = bridge._Bp3TerminalTracker()
            tracker.observe(_terminal_event(seq=5))
            bridge._bp4_run_start_seq_record(_SID, 5)
            forward, _extras = tracker.observe(_busy_event(6))
            _OBSERVED["run_scope_hits"] += 1
            assert forward, "A-1：新 run 事件被旧 run 抑制（修复前语义）"

        def unknown_run_seal() -> None:
            _reset_all()
            patch_run = mock.patch.object(kernel, "_terminal_compat_run_id",
                                          new=lambda _s, _e, _d: "")
            patch_scope = mock.patch.object(bridge, "_bp3_run_scope",
                                            new=lambda _s, _e: "")
            patch_run.start()
            patch_scope.start()
            try:
                tracker = bridge._Bp3TerminalTracker()
                tracker.observe(_terminal_event(seq=5))
                forward, _extras = tracker.observe(_busy_event(6))
                _OBSERVED["run_scope_hits"] += 1
                assert forward, "C-10：run 不可判定时按 session 封口（修复前语义）"
            finally:
                patch_scope.stop()
                patch_run.stop()

        def adapter_new_run() -> None:
            _reset_all()
            patch_run = mock.patch.object(kernel, "_terminal_compat_run_id",
                                          new=lambda _s, _e, _d: "")
            patch_run.start()
            try:
                first = _map(_terminal_event(seq=5))
                assert [e.get("type") for e in first] == ["session.idle"]
                bridge._bp4_run_start_seq_record(_SID, 5)
                _OBSERVED["run_start_reads"] += int(
                    bridge._bp4_run_start_seq_get(_SID) is not None)
                out = _map(_busy_event(6))
                assert out, "适配层新 run 事件被吞（修复前语义）"
            finally:
                patch_run.stop()

        results.append(_expect_assertion("red_new_run_busy_swallowed", new_run_busy))
        results.append(_expect_assertion("red_unknown_run_sealed", unknown_run_seal))
        results.append(_expect_assertion("red_adapter_new_run_swallowed", adapter_new_run))
    finally:
        for patch in reversed(patches):
            patch.stop()
    return {"red_results": results,
            "red_non_tautological": all(r["raised_assertion_error"] for r in results)}


# ---- 器械自检 ----------------------------------------------------------------

def instrument_self_check() -> dict:
    return {
        "post_terminal_frame_count": len(_OBSERVED["post_terminal_frames"]),
        "post_terminal_frame_run_ids": [
            f.get("runId") for f in _OBSERVED["post_terminal_frames"]],
        "run_scope_hit_count": int(_OBSERVED["run_scope_hits"]),
        "run_start_read_count": int(_OBSERVED["run_start_reads"]),
        "provider_present": kernel._run_scope_provider is not None,
        "observation_occurred": (
            len(_OBSERVED["post_terminal_frames"]) > 0
            or _OBSERVED["run_scope_hits"] > 0
            or _OBSERVED["run_start_reads"] > 0),
    }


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
    # 代码级整轮墙（failsafe）：F40 亦设 120s case 墙；防装置自锁（§4.13 v46）。
    _WATCHDOG = threading.Timer(110.0, lambda: os._exit(3))
    _WATCHDOG.daemon = True
    _WATCHDOG.start()


def tearDownModule() -> None:
    if _WATCHDOG is not None:
        _WATCHDOG.cancel()
    if not _OUT_DIR:
        return
    os.makedirs(_OUT_DIR, exist_ok=True)
    payload = {"observed": {k: _OBSERVED[k] for k in _OBSERVED},
               "instrument_self_check": instrument_self_check()}
    with open(os.path.join(_OUT_DIR, "r15_run_scope_assertions.json"), "w",
              encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="", help="证据输出目录")
    parser.add_argument("--red-before", action="store_true",
                        help="消融复现修复前语义（两跑制第一跑）")
    args, _unknown = parser.parse_known_args(argv)
    global _OUT_DIR
    _OUT_DIR = args.out or _OUT_DIR
    _heartbeat("start", {"mode": "red-before" if args.red_before else "green"})
    if args.red_before:
        red = red_before_checks()
        instrument = instrument_self_check()
        payload = {"mode": "red-before", **red, "instrument": instrument}
        if not instrument["observation_occurred"]:
            code = 4  # UNDECIDABLE：观测动作未发生，不得报红
        else:
            code = 0 if red["red_non_tautological"] else 1
        if _OUT_DIR:
            os.makedirs(_OUT_DIR, exist_ok=True)
            with open(os.path.join(_OUT_DIR, "red_before.json"), "w",
                      encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
        _heartbeat("done", {"exit": code})
        return code
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RunScopeTerminalGreen)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    instrument = instrument_self_check()
    payload = {
        "mode": "green",
        "tests_run": result.testsRun,
        "failures": [str(t) for t, _ in result.failures],
        "errors": [str(t) for t, _ in result.errors],
        "green_ok": result.wasSuccessful(),
        "instrument": instrument,
    }
    if result.wasSuccessful() and not instrument["observation_occurred"]:
        code = 4  # UNDECIDABLE：观测动作未发生，不得报绿
    else:
        code = 0 if result.wasSuccessful() else 1
    if _OUT_DIR:
        os.makedirs(_OUT_DIR, exist_ok=True)
        with open(os.path.join(_OUT_DIR, "green_summary.json"), "w",
                  encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    _heartbeat("done", {"exit": code})
    return code


if __name__ == "__main__":
    sys.exit(main())
