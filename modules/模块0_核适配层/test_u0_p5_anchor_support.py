# -*- coding: utf-8 -*-
"""P5 修复：anchor 批准留痕对齐（allow-only + closure 同源 + 来源如实记）自测。

运行方式：在模块目录下执行 `python -m pytest test_u0_p5_anchor_support.py`。

覆盖（对齐 `20261019_模块0_P5_锚点批准留痕对齐.md §七 A1 / §八 / §九`）：
1. A1① allow-only：仅 anchor + allow 补锚点域事件；deny / contract 不补；
2. A1② closure 同源：锚点域事件 closure_status == payload.anchor.handover_status，
   **不得硬编码「已闭合」**；
3. A1③ 来源如实记：actor=human → source=人类裁决；actor=madoka（skip 免裁决）
   → source=规则引擎（R7：不得伪造人类授权）；
4. A1⑤ 追加后 replay 读回：读不回 → 显式返回 False（不静默放行）；
5. 端到端：anchor 批准后 `produce_write_before_decision(anchor_ref, handover_status)`
   exit=="allow"（原合规路径恒失败的倒挂修复）。

红先证：本文件在旧实现（无锚点域事件 / source 恒为人类裁决）上失败，实现后转绿。
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块2_状态投影引擎 as u2  # noqa: E402
import 模块2_状态投影引擎.u2_state_projection as u2_projection  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as u3_gate  # noqa: E402


class _MemoryLedger:
    """内存 U1 账本（鸭子类型 replay + append）。"""

    def __init__(self, persist: bool = True) -> None:
        self.events: list = []
        self.persist = persist

    def replay(self, checkpoint_ref: str) -> list:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        if self.persist:
            self.events.append(event)


def _anchor_payload(**overrides) -> dict:
    base = {
        "submission_type": "anchor",
        "submission_id": "sub_p5_anchor",
        "initiator": "eureka",
        "target": "F24:CG:C2:V03-a",
        "what": "记录 V03 批准结果",
        "why": "阶段闭合",
        "excluded_alternatives": [],
        "anchor": {
            "handover_status": "未闭合",
            "next_steps": "继续",
            "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
            "evidence_refs": [],
        },
    }
    base.update(overrides)
    return base


class _NoSpawnGateway:
    """U6 网关替身（避免真实投递）。"""

    def publish(self, signal: dict) -> None:  # noqa: D401 - 鸭子类型
        pass


class P5AnchorDecisionLedgerTestCase(unittest.TestCase):
    """`_record_submission_decision` 锚点域留痕语义（不依赖 store/dispatch）。"""

    def setUp(self) -> None:
        self.ledger = _MemoryLedger()
        self._prev_ledger = getattr(u3_gate, "_LEDGER", None)
        u3_gate._LEDGER = self.ledger

    def tearDown(self) -> None:
        u3_gate._LEDGER = self._prev_ledger

    def _anchor_events(self, payload: dict) -> list:
        return [
            e for e in self.ledger.events
            if e.get("checkpoint_ref") == payload["target"]
        ]

    def _submission_events(self, payload: dict) -> list:
        return [
            e for e in self.ledger.events
            if e.get("checkpoint_ref") == "submission:%s" % payload["submission_id"]
        ]

    def test_anchor_human_allow_closure_same_source(self) -> None:
        """① ② ③：anchor + allow + human → 锚点域事件 closure=未闭合、source=人类裁决。"""
        payload = _anchor_payload()
        ok = gov._record_submission_decision(payload, "allow", rationale="批准", actor="human")
        self.assertTrue(ok)

        anchor_events = self._anchor_events(payload)
        self.assertEqual(len(anchor_events), 1, "anchor 批准必须补写恰好一条锚点域事件")
        event = anchor_events[0]
        self.assertEqual(event["closure_status"], "未闭合", "closure 必须取 handover_status，禁止硬编码已闭合")
        self.assertEqual(event["source"], "人类裁决")
        self.assertEqual(event["decision"], "allow")

        # 原 submission_id 键事件保留（append-only，不替换）
        sub_events = self._submission_events(payload)
        self.assertEqual(len(sub_events), 1, "submission_id 键事件应保留")
        self.assertEqual(sub_events[0]["source"], "人类裁决")

    def test_anchor_madoka_skip_source_rule_engine(self) -> None:
        """③=A：免裁决（actor=madoka）自动批准不得伪造人类授权。"""
        payload = _anchor_payload(submission_id="sub_p5_skip")
        ok = gov._record_submission_decision(payload, "allow", rationale="免裁决", actor="madoka")
        self.assertTrue(ok)

        anchor_events = self._anchor_events(payload)
        self.assertEqual(len(anchor_events), 1)
        self.assertEqual(anchor_events[0]["source"], "规则引擎")
        self.assertEqual(self._submission_events(payload)[0]["source"], "规则引擎")

    def test_anchor_deny_no_anchor_domain_event(self) -> None:
        """① allow-only：anchor deny 不补锚点域事件（deny 永不支撑）。"""
        payload = _anchor_payload(submission_id="sub_p5_deny")
        gov._record_submission_decision(payload, "deny", rationale="拒绝", actor="human")
        self.assertEqual(self._anchor_events(payload), [], "deny 不得产生锚点域支撑事件")

    def test_contract_allow_no_anchor_domain_event(self) -> None:
        """① allow-only：contract 型批准不补锚点域事件。"""
        payload = _anchor_payload(
            submission_type="contract",
            submission_id="sub_p5_contract",
            target="public/schema/example.schema.json",
        )
        gov._record_submission_decision(payload, "allow", actor="human")
        self.assertEqual(self._anchor_events(payload), [])

    def test_invalid_handover_status_no_anchor_event(self) -> None:
        """② closure 非法/缺失 → 不补事件并显式返回 False（失败关闭）。"""
        payload = _anchor_payload(submission_id="sub_p5_bad")
        payload["anchor"]["handover_status"] = "已完成"  # 二值降级，非法
        ok = gov._record_submission_decision(payload, "allow", actor="human")
        self.assertFalse(ok)
        self.assertEqual(self._anchor_events(payload), [])

    def test_replay_readback_failure_returns_false(self) -> None:
        """⑤ 追加后 replay 读不回 → 显式 False（不静默放行）。"""
        u3_gate._LEDGER = _MemoryLedger(persist=False)
        payload = _anchor_payload(submission_id="sub_p5_noreplay")
        ok = gov._record_submission_decision(payload, "allow", actor="human")
        self.assertFalse(ok, "replay 读回失败必须显式失败/告警，不得静默成功")

    def test_no_ledger_returns_false(self) -> None:
        """S2：U1 账本未注入 ≠ 读回成功 → 显式 False（不静默放行）。"""
        u3_gate._LEDGER = None
        ok = gov._record_submission_decision(
            _anchor_payload(submission_id="sub_p5_noledger"), "allow", actor="human"
        )
        self.assertFalse(ok, "无账本时锚点域批准无法确认，必须返回 False")

    def test_submission_lifecycle_key_namespaced(self) -> None:
        """H2：上交生命周期事件键 = submission:<id>，与锚点 checkpoint 键空间隔离。"""
        payload = _anchor_payload(submission_id="sub_p5_ns")
        gov._record_submission_decision(payload, "allow", actor="human")
        self.assertEqual(len(self._submission_events(payload)), 1)
        self.assertEqual(
            [e for e in self.ledger.events
             if e.get("checkpoint_ref") == payload["submission_id"]],
            [],
            "生命周期事件不得直接占用 submission_id 键（会被当 checkpoint 支撑）",
        )

    def test_unclosed_approval_does_not_support_closed_claim(self) -> None:
        """H2：批准 anchor（handover_status=未闭合）不得为「已闭合」写入背书。"""
        payload = _anchor_payload(submission_id="sub_p5_h2")
        gov._record_submission_decision(payload, "allow", actor="madoka")
        prev = u2_projection._LEDGER
        u2.set_ledger(self.ledger)
        try:
            decision = u2.produce_write_before_decision(payload["target"], "已闭合")
        finally:
            u2_projection._LEDGER = prev
        self.assertFalse(decision["supported"], "未闭合批准不得支撑已闭合声明")
        self.assertNotEqual(decision["exit"], "allow")

    def test_contract_approval_id_collision_does_not_support_ref(self) -> None:
        """H2：contract 批准（submission_id == 某 ref）不得支撑该 ref 的闭合声明。"""
        payload = _anchor_payload(
            submission_type="contract",
            submission_id="S2:步1",
            target="public/schema/example.schema.json",
        )
        gov._record_submission_decision(payload, "allow", actor="human")
        prev = u2_projection._LEDGER
        u2.set_ledger(self.ledger)
        try:
            decision = u2.produce_write_before_decision("S2:步1", "已闭合")
        finally:
            u2_projection._LEDGER = prev
        self.assertFalse(decision["supported"])
        self.assertEqual(decision["evidence_refs"], [])


class P5AnchorEndToEndTestCase(unittest.TestCase):
    """B02-V03 式端到端：批准 anchor → 确定性 Homura 写锚点成功（不再恒失败）。"""

    def setUp(self) -> None:
        self.ledger = _MemoryLedger()
        self.tmp = tempfile.TemporaryDirectory()
        self._prev = {
            "ledger": gov._STATE.get("ledger"),
            "ready": gov._STATE.get("ready"),
            "anchors_dir": gov._STATE.get("anchors_dir"),
            "homura_mode": gov._STATE.get("homura_mode"),
        }
        gov.configure(
            stage_id="S5",
            anchors_dir=self.tmp.name,
            homura_mode="direct",
            signal_gateway=_NoSpawnGateway(),
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        gov.reset_submission_store(os.path.join(self.tmp.name, "submission_events.jsonl"))
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功")

    def tearDown(self) -> None:
        gov.reset_submission_store(None)
        gov._STATE["ledger"] = self._prev["ledger"]
        gov._STATE["ready"] = self._prev["ready"]
        gov.configure(
            stage_id="S2",
            anchors_dir=self._prev["anchors_dir"] or gov.DEFAULT_ANCHORS_DIR,
            homura_mode=self._prev["homura_mode"] or "real",
        )
        self.tmp.cleanup()

    def test_approved_anchor_writes_and_supports_gate(self) -> None:
        payload = _anchor_payload(submission_id="sub_p5_e2e")
        r = gov.submit_governance(payload, session_id="ses_p5")
        self.assertTrue(r["ok"], "anchor 上交应受理")

        r = gov.resolve_submission_decision("sub_p5_e2e", "allow", "批准锚点", actor="human")
        self.assertTrue(r["ok"])
        self.assertEqual(r.get("agent"), "Homura")

        # 锚点文件已由确定性路径写入（旧实现无支撑 → 拒绝写入）
        anchor_path = os.path.join(self.tmp.name, gov._safe_ref(payload["target"]) + ".json")
        self.assertTrue(os.path.isfile(anchor_path), "批准后 Homura 写锚点应成功")

        # 写前闸门现在放行（合规路径不再恒失败）
        decision = u2.produce_write_before_decision(payload["target"], "未闭合")
        self.assertEqual(decision["exit"], "allow")
        self.assertTrue(decision["supported"])

    def test_resolve_propagates_ledger_record_ok(self) -> None:
        """S2：readback 失败时 resolve_submission_decision 返回值携带 False。"""
        payload = _anchor_payload(submission_id="sub_p5_prop")
        gov.submit_governance(payload, session_id="ses_p5_prop")
        prev = u3_gate._LEDGER
        u3_gate._LEDGER = _MemoryLedger(persist=False)
        try:
            r = gov.resolve_submission_decision(
                "sub_p5_prop", "allow", "批准锚点", actor="human"
            )
        finally:
            u3_gate._LEDGER = prev
        self.assertIn("ledger_record_ok", r)
        self.assertFalse(r["ledger_record_ok"], "读回失败必须传播到裁决结果")


if __name__ == "__main__":
    unittest.main(verbosity=2)
