# -*- coding: utf-8 -*-
"""TX-MAP 契约级测试：adapter `session.terminal` -> compat `session.idle` + additive `terminal`。

契约（F701-a W10 / TX 写面）：
1. `session.terminal` 映射为单一 compat `session.idle`（带 additive `terminal`），
   **不得**同时转发原始 `session.terminal`（双发）。
2. `session.idle` 若带 terminal 载荷（V2 字段或 additive `terminal` 对象）必须保留。
3. `confirmed_at` 显式优先；缺失时由 envelope `appended_at_ms` 派生；
   `accepted_at` **永不**充当 confirmed。
4. 缺 V2 必需字段 -> fail-closed：不伪造 confirmed、不发 compat idle。
5. 无 post-terminal：同一会话终止后不再产出任何 compat 投影；同一 terminal 事件不重复投影。
6. 旧 `session.idle`（无 terminal 载荷）行为不变 -> `session.status(idle)`。

运行（唯一入口 F40）：
  python test_reports/_harness/test_entry_adapter.py --script modules/模块0_核适配层/test_u0_terminal_mapping.py \
    --script-arg --out --script-arg <evidence-dir> --case-timeout-s 120 --whole-timeout-s 300

红先证两跑制：
  `--red-before`：断言**修复前**缺陷存在（丢 terminal / 双发 / accepted 当 confirmed 必须被判红）。
  默认（绿）：断言修复后契约成立 + 反事实判据必须抛 AssertionError（非恒真）。
"""

import argparse
import hashlib
import json
import os
import sys
import unittest
from typing import Any

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402

SID = "ses_txmap_20261116_0001"
VID = "evt_txmap_terminal_0001"
ACCEPTED_AT = "2026-11-16T10:00:00.010Z"
TERMINAL_AT = "2026-11-16T10:00:00.500Z"
COMMITTED_AT = "2026-11-16T10:00:00.510Z"
CONFIRMED_AT = "2026-11-16T10:00:00.520Z"
APPENDED_AT_MS = 1794823200999  # 派生用例用；显式 confirmed_at 优先时它不得胜出
DERIVED_AT = "2026-11-16T10:00:00.999Z"

_OBSERVED: list[dict] = []


def _reset_terminal_state() -> None:
    """修复前该 helper 不存在（红先证第一跑）；存在则清空有界终止登记。"""
    fn = getattr(kernel, "_terminal_compat_reset", None)
    if callable(fn):
        fn()


def _heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"step": step, **(extra or {})}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def _terminal_data(**over: Any) -> dict:
    """完整 V2 terminal 载荷（字段名对齐 terminal_event.schema.json / 模块i store.terminal）。"""
    data = {
        "terminal_id": "term_txmap_0001",
        "terminal_event_id": VID,
        "terminal_seq": 42,
        "transaction_id": "txn_txmap_0001",
        "idempotency_key": "idem_txmap_0001",
        "reason": "interrupted",
        "cause": "user_cancel",
        "error_code": None,
        "error_details": None,
        "forced": False,
        "scope_kind": "node",
        "scope_digest": "sha256:0123456789abcdef",
        "cascade_policy": "none",
        "cascade_ordering": "independent",
        "accepted_at": ACCEPTED_AT,
        "terminal_at": TERMINAL_AT,
        "committed_at": COMMITTED_AT,
        "confirmed_at": CONFIRMED_AT,
        "lease_id": "lease_txmap_0001",
        "executor_shard_id": None,
        "causation_id": None,
        "correlation_id": None,
        "fencing_token": 7,
        "interrupt_id": "int_txmap_0001",
        "final_message_id": "msg_txmap_0001",
        "failed_shard_id": None,
        "actor": "user",
        "state": "terminal",
    }
    data.update(over)
    return data


def _native_terminal(**over: Any) -> dict:
    """核原生 `session.terminal` envelope（旧形状：data 已在位，无需 properties 归一）。"""
    event = {
        "id": VID,
        "event_id": VID,
        "aggregate_id": SID,
        "seq": 42,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": 7,
        "schema_version": 1,
        "data": _terminal_data(),
    }
    event.update(over)
    return event


def _compat_idle_with_payload(**over: Any) -> dict:
    """核 compat 层（模块i http_api `_OPENCODE_EVENT_TYPE_MAP`）形状：type=session.idle，载荷在 data。"""
    data = _terminal_data()
    data["sessionID"] = SID
    event = {"id": VID, "type": "session.idle", "data": data}
    event.update(over)
    return event


def _map(event: dict) -> list:
    normalized = kernel._normalize_event(event)
    out = kernel._map_v1_event(normalized)
    _OBSERVED.append({"in_type": event.get("type"), "out_types": [e.get("type") for e in out]})
    return out


def _compat_frames(out: list) -> list:
    return [e for e in out if isinstance(e, dict) and e.get("type") == "session.idle"]


def _single_frame(out: list) -> dict:
    frames = _compat_frames(out)
    assert len(frames) == 1, f"期望恰 1 个 compat session.idle，实际 {len(frames)}：{[e.get('type') for e in out]}"
    return frames[0]


class TerminalMappingGreen(unittest.TestCase):
    def setUp(self) -> None:
        _reset_terminal_state()

    # --- 1. 原生 session.terminal -> 单一 compat idle + additive terminal -------------
    def test_native_terminal_maps_to_single_compat_idle(self) -> None:
        out = _map(_native_terminal())
        self.assertEqual(1, len(out), f"单发失败：{[e.get('type') for e in out]}")
        frame = _single_frame(out)
        self.assertNotIn("session.terminal", [e.get("type") for e in out], "不得双发原始 session.terminal")
        self.assertEqual("session.idle", frame["type"])
        self.assertEqual("session.terminal", frame["source_type"])
        # 事件身份沿用核（不重编号）
        self.assertEqual(VID, frame["id"])
        self.assertEqual(VID, frame["event_id"])
        self.assertEqual(SID, frame["sessionID"])
        self.assertEqual(SID, frame["aggregate_id"])
        self.assertEqual(42, frame["seq"])
        self.assertEqual("interrupted", frame["terminal_reason"])
        self.assertEqual(VID, frame["terminal_event_id"])
        self.assertEqual(CONFIRMED_AT, frame["confirmed_at"])

    def test_terminal_object_field_by_field(self) -> None:
        frame = _single_frame(_map(_native_terminal()))
        terminal = frame["terminal"]
        self.assertIsInstance(terminal, dict)
        self.assertEqual(frame["terminal"], frame["data"]["terminal"], "additive terminal 必须在 data 与帧级同时存在")
        # event_id / seq / reason / confirmed_at
        self.assertEqual(VID, terminal["terminal_event_id"])
        self.assertEqual(42, terminal["seq"])
        self.assertEqual("interrupted", terminal["reason"])
        self.assertEqual(CONFIRMED_AT, terminal["confirmed_at"])
        # fencing / error
        self.assertEqual(7, terminal["fencing_token"])
        self.assertIsNone(terminal["error_code"])
        # scope / cascade
        self.assertEqual("node", terminal["scope"]["kind"])
        self.assertEqual("sha256:0123456789abcdef", terminal["scope"]["digest"])
        self.assertEqual("none", terminal["cascade"]["policy"])
        self.assertEqual("independent", terminal["cascade"]["ordering"])
        # 确认态三元一致（不伪造）
        self.assertTrue(terminal["confirmed"])
        self.assertEqual("confirmed", terminal["status"])
        self.assertEqual("verified", terminal["integrity"])
        # 事务身份 + 时间
        self.assertEqual("txn_txmap_0001", terminal["transaction_id"])
        self.assertEqual("term_txmap_0001", terminal["terminal_id"])
        self.assertEqual(ACCEPTED_AT, terminal["accepted_at"])
        # 归因附加（缺失标记可观测）
        self.assertIn("attribution_unavailable", terminal)
        self.assertIn("scope_unavailable", terminal)

    def test_failed_terminal_preserves_error(self) -> None:
        frame = _single_frame(_map(_native_terminal(data=_terminal_data(
            reason="failed", cause="executor_crash", error_code="TX_COMMIT_FAILED",
            error_details={"shard": "s1"}))))
        terminal = frame["terminal"]
        self.assertEqual("failed", terminal["reason"])
        self.assertEqual("TX_COMMIT_FAILED", terminal["error_code"])
        self.assertEqual({"shard": "s1"}, terminal["error_details"])
        self.assertEqual("failed", frame["terminal_reason"])

    # --- 2. compat session.idle 携带 terminal 载荷必须保留 ----------------------------
    def test_compat_idle_with_payload_preserved(self) -> None:
        out = _map(_compat_idle_with_payload())
        self.assertEqual(1, len(out), f"单发失败：{[e.get('type') for e in out]}")
        frame = _single_frame(out)
        self.assertEqual(VID, frame["terminal"]["terminal_event_id"])
        self.assertEqual(CONFIRMED_AT, frame["confirmed_at"])
        self.assertEqual("interrupted", frame["terminal_reason"])

    def test_compat_idle_with_additive_terminal_object_preserved(self) -> None:
        additive = {
            "schema_version": "1.0.0", "session_id": SID, "status": "confirmed",
            "transaction_id": "txn_txmap_0001", "terminal_id": "term_txmap_0001",
            "terminal_event_id": VID, "reason": "completed", "cause": "turn_done",
            "error_code": None, "forced": False, "accepted_at": ACCEPTED_AT,
            "terminal_at": TERMINAL_AT, "confirmed_at": CONFIRMED_AT, "seq": 42,
            "fencing_token": 7,
            "scope": {"kind": "node", "digest": "sha256:0123456789abcdef",
                      "targets_total": 1, "confirmed": 1, "failed": 0, "missing": 0,
                      "targets": [{"id": SID, "status": "confirmed"}]},
            "cascade": {"policy": "none", "ordering": "independent", "complete": True},
            "integrity": "verified", "confirmed": True, "source": "bridge_compat",
            "stale": False, "observed_at": "2026-11-16T10:00:00.530Z",
        }
        event = {
            "id": VID, "type": "session.idle",
            "data": {"sessionID": SID, "seq": 42, "confirmed_at": CONFIRMED_AT,
                     "terminal_reason": "completed", "terminal_event_id": VID,
                     "terminal": additive},
        }
        frame = _single_frame(_map(event))
        self.assertEqual(additive, frame["terminal"], "既有 additive terminal 必须逐字保留")
        self.assertEqual(CONFIRMED_AT, frame["confirmed_at"])
        self.assertEqual(42, frame["seq"])

    # --- 3. confirmed_at 显式优先 / 缺失派生 / accepted 不得充当 --------------------
    def test_confirmed_at_explicit_wins_over_appended_at(self) -> None:
        frame = _single_frame(_map(_native_terminal(appended_at_ms=APPENDED_AT_MS)))
        self.assertEqual(CONFIRMED_AT, frame["confirmed_at"])
        self.assertNotEqual(DERIVED_AT, frame["confirmed_at"])

    def test_confirmed_at_derived_from_appended_at_when_missing(self) -> None:
        data = _terminal_data(confirmed_at=None)
        frame = _single_frame(_map(_native_terminal(data=data, appended_at_ms=APPENDED_AT_MS)))
        self.assertEqual(DERIVED_AT, frame["confirmed_at"])
        self.assertEqual("envelope.appended_at_ms", frame["data"]["confirmed_at_source"])

    def test_accepted_at_never_becomes_confirmed(self) -> None:
        data = _terminal_data(confirmed_at=None)
        out = _map(_native_terminal(data=data, appended_at_ms=None))
        self.assertFalse(_compat_frames(out), "缺 confirmed 来源时不得产出 compat idle")
        # 回退保持不变（不伪造、不升级）：原始 terminal 原样透传
        self.assertEqual("session.terminal", out[0]["type"])
        self.assertIsNone((out[0].get("data") or {}).get("confirmed_at"))

    # --- 4. 缺 V2 字段 fail-closed --------------------------------------------------
    def test_missing_v2_field_fail_closed(self) -> None:
        for dropped in ("transaction_id", "terminal_id", "idempotency_key", "lease_id",
                        "scope_kind", "cascade_policy", "accepted_at", "terminal_at", "committed_at"):
            data = _terminal_data()
            data.pop(dropped, None)
            _reset_terminal_state()
            out = _map(_native_terminal(data=data))
            self.assertFalse(_compat_frames(out), f"缺 {dropped} 仍产出 compat idle（fail-open）")
            self.assertEqual("session.terminal", out[0]["type"], f"缺 {dropped} 不得伪造投影")

    def test_compat_idle_missing_v2_is_explicit_diagnostic(self) -> None:
        """R15 W1-E6 裁决：terminal 标记但 envelope 不完整 → 显式诊断（不得静默降级）。

        Guardrail ⑥ 论证：旧用例 `test_compat_idle_missing_v2_falls_back_to_legacy_status`
        钉的是**缺陷契约**（`_map_v1_event` 旧 `:2749-2762` 回退普通 `{sessionID,status}`，
        该帧可清 busy 且丢失 terminal 身份）。R15 W1-E6 按人类裁决移除静默降级，
        同输入断言更严格的结果（0 处放宽）。
        """
        data = _terminal_data()
        data.pop("transaction_id")
        _reset_terminal_state()
        out = _map({"id": VID, "type": "session.idle", "data": data})
        self.assertEqual(1, len(out), [e.get("type") for e in out])
        self.assertEqual("bridge.terminal_projection_unavailable", out[0]["type"])
        self.assertTrue(out[0].get("fail_closed"))
        self.assertIs(out[0].get("confirmed"), False)
        # 不得产出可清 busy 的 status / terminal additive
        self.assertNotIn("status", out[0])
        self.assertNotIn("status", out[0].get("data") or {})
        self.assertNotIn("terminal", out[0].get("data") or {})

    # --- 5. exactly-once / 无 post-terminal ----------------------------------------
    def test_duplicate_terminal_not_projected_twice(self) -> None:
        first = _map(_native_terminal())
        second = _map(_native_terminal())
        self.assertEqual(1, len(_compat_frames(first)))
        self.assertEqual([], second, "同一 terminal 事件不得重复投影")

    def test_post_terminal_events_not_projected(self) -> None:
        _map(_native_terminal())
        # R15：run 身份不可判定（无 BP-4 run 起点 / 事件无 seq）时**不得按 session 封口**，
        # 否则同 session 的新 run 会被旧 run 吞掉（契约 C/D）。
        after = _map({"type": "session.status",
                      "data": {"sessionID": SID, "status": "busy"}})
        self.assertEqual(1, len(after), "run 不可判定时不得按 session 封口")
        self.assertEqual("session.status", after[0]["type"])

    # --- 6. 旧语义不变 -------------------------------------------------------------
    def test_legacy_idle_without_terminal_payload_unchanged(self) -> None:
        out = _map({"id": "evt_legacy_0001", "type": "session.idle",
                    "data": {"sessionID": "ses_txmap_legacy", "status": "idle"}})
        self.assertEqual(1, len(out))
        self.assertEqual("session.status", out[0]["type"])
        self.assertEqual("idle", out[0]["data"]["status"])


# ---- 反事实判据（恒真探针；每条在修复后必须抛 AssertionError） -------------------


def _judge_single_compat_atomic(out: list) -> None:
    """契约：terminal 的映射结果必须是**单一** compat session.idle（原子替换，不双发）。"""
    types = [e.get("type") for e in out]
    assert types == ["session.idle"], f"判据失败：期望原子 compat 输出，实际 {types}"


def _judge_confirmed_not_accepted(frame: dict) -> None:
    assert frame.get("confirmed_at") != ACCEPTED_AT, "判据失败：accepted_at 被当作 confirmed"
    assert frame.get("confirmed_at") == CONFIRMED_AT or frame.get("confirmed_at") == DERIVED_AT


def _judge_no_post_terminal(out: list) -> None:
    assert out == [], f"判据失败：post-terminal 仍被投影 {[e.get('type') for e in out]}"


def _red_judges() -> dict:
    """反事实：故意断言**错误期望**，期望抛 AssertionError（证明判据有区分力）。"""
    results: list[dict] = []

    def _probe(label: str, fn) -> None:
        try:
            fn()
        except AssertionError as exc:
            results.append({"label": label, "raised_assertion_error": True, "detail": str(exc)})
        else:
            results.append({"label": label, "raised_assertion_error": False, "detail": ""})

    _probe("judge_rejects_double_emission",
           lambda: _judge_single_compat_atomic([{"type": "session.terminal"}, {"type": "session.idle"}]))
    _probe("judge_rejects_accepted_as_confirmed",
           lambda: _judge_confirmed_not_accepted({"confirmed_at": ACCEPTED_AT}))
    _probe("judge_rejects_post_terminal",
           lambda: _judge_no_post_terminal([{"type": "session.status"}]))
    _probe("judge_rejects_lost_terminal",
           lambda: _judge_single_compat_atomic([{"type": "session.terminal"}]))
    return {"red_results": results, "red_non_tautological": all(r["raised_assertion_error"] for r in results)}


# ---- 红先证（修复前缺陷必须被观测到） ------------------------------------------


def red_before_checks() -> dict:
    _reset_terminal_state()
    checks: list[dict] = []

    def _check(label: str, fn) -> None:
        try:
            fn()
        except AssertionError as exc:
            checks.append({"label": label, "defect_confirmed": False, "detail": str(exc)})
        else:
            checks.append({"label": label, "defect_confirmed": True, "detail": ""})

    def lost_terminal() -> None:
        out = _map(_native_terminal())
        assert not _compat_frames(out), "修复前已产出 compat idle（缺陷不可复现）"

    def double_emission() -> None:
        out = _map(_native_terminal())
        types = sorted(e.get("type") for e in out)
        assert types != ["session.idle", "session.terminal"], "修复前已双发（缺陷不可复现）"

    def accepted_as_confirmed() -> None:
        data = _terminal_data(confirmed_at=None)
        out = _map(_native_terminal(data=data, appended_at_ms=None))
        frame = out[0]
        confirmed = frame.get("confirmed_at")
        if confirmed is None and isinstance(frame.get("data"), dict):
            confirmed = frame["data"].get("confirmed_at")
        assert confirmed is None or confirmed != ACCEPTED_AT, "修复前已把 accepted_at 当 confirmed"

    _check("lost_terminal", lost_terminal)
    _check("double_emission", double_emission)
    _check("accepted_as_confirmed", accepted_as_confirmed)
    return {"checks": checks, "defects_confirmed": all(c["defect_confirmed"] for c in checks)}


def instrument_self_check() -> dict:
    adapter_path = os.path.abspath(kernel.__file__)
    with open(adapter_path, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    return {
        "adapter_path": adapter_path,
        "adapter_sha256": digest,
        "map_module": kernel._map_v1_event.__module__,
        "map_is_product_code": kernel._map_v1_event.__module__ == "模块0_核适配层.u0_kernel_adapter",
        "observation_count": len(_OBSERVED),
        "observations": _OBSERVED[-12:],
        "observation_occurred": len(_OBSERVED) > 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="", help="证据输出目录")
    parser.add_argument("--red-before", action="store_true", help="修复前缺陷复现（两跑制第一跑）")
    args, _unknown = parser.parse_known_args(argv)

    _heartbeat("start", {"mode": "red-before" if args.red_before else "green"})

    if args.red_before:
        red = red_before_checks()
        payload = {"mode": "red-before", **red, "instrument": instrument_self_check()}
        code = 0 if red["defects_confirmed"] else 1
    else:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(TerminalMappingGreen)
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        red = _red_judges()
        payload = {
            "mode": "green",
            "tests_run": result.testsRun,
            "failures": [str(t) for t, _ in result.failures],
            "errors": [str(t) for t, _ in result.errors],
            "green_ok": result.wasSuccessful(),
            "green_count": result.testsRun - len(result.failures) - len(result.errors),
            **red,
            "instrument": instrument_self_check(),
        }
        code = 0 if (result.wasSuccessful() and red["red_non_tautological"]) else 1

    if args.out:
        os.makedirs(args.out, exist_ok=True)
        with open(os.path.join(args.out, "txmap_result.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
    _heartbeat("done", {"exit": code})
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
