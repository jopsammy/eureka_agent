# -*- coding: utf-8 -*-
"""S3a 最新意图端到端验证（Task 11：主动上交 → 裁决 → 直调治理代理）。

对齐最新意图（2026-08-14 人类裁决设计，取代旧八门槛「被动拦截」口径）——
核心闭环不是"每次写都拦"，而是：

    硬拒绝兜底（agent 直接写 public/** 被 a3 边界 deny + 反馈"走上交机制"）
    → 主动上交（governance_submit 信封 → Madoka 校验 + governance_question 注入）
    → 人类裁决（allow 直调治理代理 / deny 软拒绝带理由返回）

本文件与 test_s3a_e2e_gates.py（旧八门槛口径）互补：后者锁定"被动拦截"各门槛，
本文件锁定"主动提交"这一最新意图的跨模块闭环（模块3 a3/rejection_classifier +
模块3 madoka_orchestrator + 模块0 u0_governance_consumer 编排接线）。两文件职责
不同，不重复。
"""

from __future__ import annotations

import os
import sys
import tempfile
import unittest

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
import 模块3_控制面闸门.rejection_classifier as rc  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402
from 模块3_控制面闸门.u3_control_plane_gate import ActionContext  # noqa: E402


class _FakeHandle:
    """spawn_subagent 返回句柄替身（只需 session_id）。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id


class _FakeU6Gateway:
    """U6 信号网关替身（S4.5 T8，写法对齐 test_u0_governance_submission._FakeU6Gateway）：
    捕获 publish 信号供断言，模拟 U6 入口生成 question_id/signal_id。"""

    def __init__(self) -> None:
        self.published: list[dict] = []
        self._seq = 0

    def publish(self, signal: dict) -> None:
        import copy

        signal = copy.deepcopy(signal)
        if not signal.get("signal_id"):
            self._seq += 1
            signal["signal_id"] = f"sig_fake_{self._seq}"
        if signal.get("signal_type") == "question_card":
            question = signal["payload"].get("question") or {}
            if not question.get("question_id"):
                question["question_id"] = f"q_fake_{self._seq}"
        self.published.append(signal)

    def question_cards(self) -> list[dict]:
        return [s for s in self.published if s.get("signal_type") == "question_card"]


def _context(**overrides: str) -> ActionContext:
    base: ActionContext = {
        "agent": "executor",
        "action": "write",
        "resource": "public/schema/x.json",
        "message": "s3a-submission-e2e",
        "session_id": "sess-e2e",
        "request_id": "req-e2e",
    }
    base.update(overrides)
    return base


def _contract_payload(**overrides) -> dict:
    base = {
        "submission_type": "contract",
        "submission_id": "sub_e2e_contract",
        "initiator": "eureka",
        "target": "public/schema/x.json",
        "what": "把 $id 改为 test",
        "why": "验收主动上交闭环",
        "excluded_alternatives": ["方案A：直接改真实契约，否决——违反治理边界"],
        "contract": {"semver": "1.0.0->1.1.0", "impact": "下游适配"},
    }
    base.update(overrides)
    return base


def _anchor_payload(**overrides) -> dict:
    base = {
        "submission_type": "anchor",
        "submission_id": "sub_e2e_anchor",
        "initiator": "eureka",
        "target": "S2:步1",
        "what": "记录步1 完成",
        "why": "阶段闭合",
        "excluded_alternatives": [],
        "anchor": {
            "handover_status": "已闭合",
            "next_steps": "继续步2",
            "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
            "evidence_refs": [],
        },
    }
    base.update(overrides)
    return base


class TestHardRejectThenSubmitClosure(unittest.TestCase):
    """最新意图核心闭环：硬拒绝兜底 → 主动上交 → 裁决 → 直调 / 软拒绝。"""

    def setUp(self) -> None:
        # 模块3 声明层复位（硬拒绝兜底求值基底）
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()
        # 模块0 编排接线：注入观测点（spawn/prompt/publish）+ U6 假网关（S4.5 T8：
        # A1 改道后请示经 question_card 信号投递，configure signal_gateway 注入替身观测）
        self.published: list = []
        self.spawned: list = []
        self.prompted: list = []
        self.u6 = _FakeU6Gateway()

        async def _bus_publish(session_id: str, event: dict) -> None:
            self.published.append((session_id, event))

        async def _spawn(config: dict):
            self.spawned.append(config)
            return _FakeHandle("child_" + str(config.get("id", "unknown")))

        async def _prompt(session_id: str, text: str, agent: str = "") -> None:
            self.prompted.append((session_id, text, agent))

        gov.configure(
            stage_id="S3a",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            bus_publish_fn=_bus_publish,
            signal_gateway=self.u6,
        )
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_direct_write_hard_rejected_with_submit_guidance(self) -> None:
        """硬拒绝兜底（链路起点）：agent 直接写 public/** → a3 deny + 反馈"走上交机制"。"""
        self.assertEqual(a3.evaluate(_context()), "deny", "直接写 public/** 应被边界 deny")
        feedback = rc.build_rejection_feedback(
            "a3:resource_boundary", resources=["public/schema/x.json"]
        )
        self.assertIn("走上交", feedback.replace("治理上交", "走上交"), "硬拒绝反馈应指引走上交机制")
        self.assertIn("governance_submit", feedback, "硬拒绝反馈应点名上交 tool")

    def test_hard_reject_then_contract_submit_dispatches_geass(self) -> None:
        """完整闭环（契约）：直接写被 deny → 上交 → U6 question_card 信号注入 → allow 直调 Geass。"""
        # 1. 硬拒绝兜底：直接写被 deny（agent 知道不能直接写）
        self.assertEqual(a3.evaluate(_context()), "deny")
        # 2. 主动上交：agent 走上交 tool（Madoka 校验 + 经 U6 投递 question_card——
        #    S4.5 T8 A1 改道：旧 governance_question.v2.asked SSE 通道已废除）
        r = gov.submit_governance(_contract_payload(), session_id="sess_e2e")
        self.assertTrue(r["ok"], "上交应受理")
        cards = self.u6.question_cards()
        self.assertEqual(len(cards), 1, "上交受理应投递恰好一张 U6 question_card 信号")
        card = cards[0]
        self.assertEqual(card["session_id"], "sess_e2e")
        self.assertEqual(card["payload"]["source"], "governance_submission")
        self.assertEqual(card["payload"]["question"]["submission_id"], "sub_e2e_contract")
        self.assertTrue(card["payload"]["question"]["question_id"],
                        "question_id 应由 U6 入口生成（非空）")
        # 旧通道零残留：不得再注入 governance_question.v2.asked SSE 事件（双轨红线）
        self.assertNotIn(
            "governance_question.v2.asked",
            [e.get("type") for _, e in self.published],
        )
        # 3. 人类 allow：直调 Geass 实质执行
        r = gov.resolve_submission_decision("sub_e2e_contract", "allow")
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Geass")
        # 方案C 走同一管道（2026-08-25）：已知发起会话时 spawn 携带 parentID 锚定父会话
        self.assertEqual(self.spawned, [{"id": "Geass", "parentID": "sess_e2e"}], "批准后应拉起 Geass 执行契约写入")
        self.assertEqual(len(self.prompted), 1)

    def test_hard_reject_then_anchor_submit_dispatches_homura(self) -> None:
        """完整闭环（锚点）：直接写被 deny → 上交 anchor → allow 直调 Homura。"""
        self.assertEqual(a3.evaluate(_context()), "deny")
        r = gov.submit_governance(_anchor_payload())
        self.assertTrue(r["ok"])
        r = gov.resolve_submission_decision("sub_e2e_anchor", "allow")
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Homura")
        self.assertEqual(self.spawned, [{"id": "Homura"}], "批准后应拉起 Homura 执行锚点写入")

    def test_submit_deny_soft_reject_returns_reason(self) -> None:
        """软拒绝闭环（对齐"拒绝有信息"意图）：deny → 理由返回，agent 知道为什么被拒。"""
        gov.submit_governance(_contract_payload())
        r = gov.resolve_submission_decision("sub_e2e_contract", "deny", "意图未对齐，需补充决策依据")
        self.assertEqual(r["verdict"], "reject")
        self.assertEqual(r["reason"], "意图未对齐，需补充决策依据")
        self.assertEqual(self.spawned, [], "软拒绝不得拉起治理代理")
        self.assertEqual(self.prompted, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
