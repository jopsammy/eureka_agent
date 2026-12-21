# -*- coding: utf-8 -*-
"""U0 治理上交编排接线集成测试（S3a Task 11：三态 + 双拒绝 + 直调治理代理）。

对齐最新意图（2026-08-14 人类裁决设计，取代旧八门槛「被动拦截」口径）：
- 三态流转：draft → submitted（上交登记 pending）→ approved（批准直调）/ rejected（软拒绝）
- 双拒绝语义：硬拒绝 = 信封校验失败（边界兜底，不注入请示、不登记）；
              软拒绝 = 人类 deny 带理由（verdict=reject，不拉起治理代理）
- 直调分流：contract → Geass（spawn+prompt 真实拉起）；anchor → Homura（spawn+prompt）
- S4.5 T8（2026-09-01 A1 改道）：请示经 U6 question_card 信号投递（signal_gateway
  假网关注入观测；source=governance_submission，2 选项：批准/拒绝）——旧
  governance_question.v2.asked SSE 事件通道废除。

本文件只测「编排接线」行为（submit → resolve → dispatch 真实调用链路，注入
spawn_fn/send_prompt_fn/signal_gateway 观测直调是否发生），不测 Madoka 纯逻辑
（已由 模块3 test_madoka_orchestrator.py 覆盖）。两文件职责互补，不重复。
"""

from __future__ import annotations

import asyncio
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock

# 注入 modules/ 到 sys.path（与 test_u0_governance_consumer.py 同惯例）
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块0_核适配层.u0_kernel_adapter as kernel  # noqa: E402


class _FakeHandle:
    """spawn_subagent 返回句柄替身（只需 session_id）。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id


class _FakeU6Gateway:
    """U6 信号网关替身（S4.5 T8）：捕获 publish 信号供断言，模拟 U6 入口生成
    question_id/signal_id（真实现为 uuid4，此处固定前缀便于断言唯一性）。"""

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


def _contract_payload(**overrides) -> dict:
    base = {
        "submission_type": "contract",
        "submission_id": "sub_contract_1",
        "initiator": "eureka",
        "target": "public/schema/governance_event_log/governance_event_log.schema.json",
        "what": "把 $id 改为 test",
        "why": "验收契约变更链路",
        "excluded_alternatives": ["方案A：直接改真实契约，否决——违反治理边界"],
        "contract": {"semver": "1.0.0->1.1.0", "impact": "下游 U1 适配"},
    }
    base.update(overrides)
    return base


def _anchor_payload(**overrides) -> dict:
    base = {
        "submission_type": "anchor",
        "submission_id": "sub_anchor_1",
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


def _gn004_payload(**overrides) -> dict:
    base = {
        "submission_type": "GN-004",
        "submission_id": "sub_gn004_1",
        "initiator": "eureka",
        "target": "sandbox/x.txt",
        "what": "创建 x.txt 写入 hello",
        "why": "验收独立验证链路",
        "excluded_alternatives": [],
        "evidence_refs": ["sandbox/x.txt"],
    }
    base.update(overrides)
    return base


class GovernanceSubmissionTestCase(unittest.TestCase):
    """编排接线集成：注入 spawn/prompt/publish 观测三态流转 + 双拒绝 + 直调。"""

    def setUp(self) -> None:
        self.published: list = []  # (session_id, event) —— 观测委派事件注入（bus_publish_fn）
        self.spawned: list = []    # spawn_config —— 观测治理代理被拉起
        self.prompted: list = []   # (session_id, text) —— 观测治理代理收到指令
        self.u6 = _FakeU6Gateway()  # S4.5 T8：观测 question_card 信号（A1 改道断言）
        self.ledger = _MemoryLedger()  # F1：观测裁决落 U1（source/rationale）

        async def _bus_publish(session_id: str, event: dict) -> None:
            self.published.append((session_id, event))

        async def _spawn(config: dict):
            self.spawned.append(config)
            return _FakeHandle("child_" + str(config.get("id", "unknown")))

        async def _prompt(session_id: str, text: str, agent: str = "") -> None:
            self.prompted.append((session_id, text, agent))

        # homura_mode="real"：anchor 直调走 _spawn_homura（spawn_fn 注入），不写真实锚点
        gov.configure(
            stage_id="S3a",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            bus_publish_fn=_bus_publish,
            signal_gateway=self.u6,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功（含 U3 ledger 注入）")

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        # 恢复默认：清注入的 spawn/prompt/publish/gateway 与运行态（None 不触发 configure 重置，直接改 _STATE）
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def _published_types(self) -> list:
        return [e.get("type") for _, e in self.published]

    def test_gateway_missing_degrades_without_legacy_fallback(self) -> None:
        """S4.5 T8 降级口径：gateway 未注入 → warning 跳过（不回退旧通道），事务仍受理。"""
        gov._STATE["signal_gateway"] = None
        r = gov.submit_governance(_contract_payload(), session_id="sess_main")
        self.assertTrue(r["ok"], "gateway 缺失属接线缺陷，事务受理不阻断（warning 暴露）")
        self.assertEqual(self.u6.published, [], "未注入网关不得投递 U6 信号")
        self.assertEqual(
            [e.get("type") for _, e in self.published], [],
            "降级不得回退旧 governance_question SSE 通道（双轨红线）",
        )

    # ---- 三态流转 + 硬拒绝 ------------------------------------------------------

    def test_submit_accepts_and_publishes_governance_question(self) -> None:
        """submitted 态：上交受理 → 登记 pending + 经 U6 投递 question_card 信号（S4.5 T8 A1）。"""
        r = gov.submit_governance(_contract_payload(), session_id="sess_main")
        self.assertTrue(r["ok"], "契约上交应受理")
        self.assertEqual(r["submission_id"], "sub_contract_1")
        # 持久投影进入 awaiting_human，等待人类裁决。
        self.assertEqual(gov.query_submission_status("sub_contract_1")["status"], "awaiting_human")
        # S4.5 T8（A1 改道断言）：U6 question_card 信号（source=governance_submission，
        # 2 选项，寻址键齐备——question_id 由 U6 入口生成/session_id/submission_id）
        cards = self.u6.question_cards()
        self.assertEqual(len(cards), 1, "上交受理应投递恰好一张 U6 question_card")
        card = cards[0]
        self.assertEqual(card["session_id"], "sess_main")
        self.assertEqual(card["payload"]["source"], "governance_submission")
        question = card["payload"]["question"]
        self.assertEqual(question["submission_id"], "sub_contract_1")
        self.assertEqual(question["session_id"], "sess_main")
        self.assertEqual(question["submission_type"], "contract")
        self.assertEqual(len(question["options"]), 2)
        self.assertTrue(question["question_id"], "question_id 应由 U6 入口生成（非空）")
        # 旧通道零残留：不再有 governance_question.v2.asked SSE 事件注入
        self.assertNotIn(
            "governance_question.v2.asked",
            [e.get("type") for _, e in self.published],
            "旧 governance_question SSE 通道不得复活（双轨红线）",
        )

    def test_anchor_submit_accepts(self) -> None:
        """anchor 型上交同样受理（Homura 直调目标）。"""
        r = gov.submit_governance(_anchor_payload())
        self.assertTrue(r["ok"])
        self.assertEqual(gov.query_submission_status("sub_anchor_1")["status"], "awaiting_human")

    def test_invalid_envelope_hard_rejected_no_side_effect(self) -> None:
        """硬拒绝（边界兜底）：信封校验失败 → 不登记、不注入请示、不拉起代理。"""
        bad = _contract_payload(what="", why="")  # 核心必填缺失
        r = gov.submit_governance(bad)
        self.assertFalse(r["ok"], "非法信封应硬拒绝")
        self.assertIn("校验失败", r["message"])
        self.assertEqual(gov.query_submission_status("sub_contract_1")["status"], "unknown", "非法信封不得创建事务")
        self.assertEqual(self.published, [], "非法信封不得注入请示事件")

    # ---- 软拒绝（人类 deny） ----------------------------------------------------

    def test_deny_soft_reject_with_reason_no_dispatch(self) -> None:
        """rejected 态：人类 deny → verdict=reject + 理由返回，不拉起治理代理。"""
        gov.submit_governance(_contract_payload())
        r = gov.resolve_submission_decision("sub_contract_1", "deny", "没对齐意图")
        self.assertTrue(r["ok"])
        self.assertEqual(r["verdict"], "reject")
        self.assertEqual(r["reason"], "没对齐意图")
        # 软拒绝不得拉起任何治理代理
        self.assertEqual(self.spawned, [], "软拒绝不得拉起治理代理")
        self.assertEqual(self.prompted, [])
        self.assertEqual(gov.query_submission_status("sub_contract_1")["status"], "rejected")

    def test_deny_without_reason_defaults(self) -> None:
        gov.submit_governance(_contract_payload())
        r = gov.resolve_submission_decision("sub_contract_1", "deny")
        self.assertEqual(r["verdict"], "reject")
        self.assertIn("未对齐", r["reason"])

    # ---- 批准直调（contract → Geass / anchor → Homura） -------------------------

    def test_contract_allow_dispatches_geass(self) -> None:
        """approved 态（契约）：allow → verdict=dispatch + 真实拉起 Geass 执行写入。"""
        gov.submit_governance(_contract_payload())
        r = gov.resolve_submission_decision("sub_contract_1", "allow")
        self.assertTrue(r["ok"])
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Geass")
        # Geass 被拉起（spawn id=Geass）+ 收到契约写入指令（含已批准语义）
        self.assertEqual(self.spawned, [{"id": "Geass"}])
        self.assertEqual(len(self.prompted), 1)
        self.assertIn("已批准", self.prompted[0][1])
        self.assertIn("public/schema/governance_event_log/governance_event_log.schema.json", self.prompted[0][1])

    def test_anchor_allow_dispatches_homura(self) -> None:
        """approved 态（锚点）：allow → verdict=dispatch + 真实拉起 Homura 执行写入。"""
        gov.submit_governance(_anchor_payload())
        r = gov.resolve_submission_decision("sub_anchor_1", "allow")
        self.assertTrue(r["ok"])
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Homura")
        # Homura 被拉起（spawn id=Homura）+ 收到锚点写入指令
        self.assertEqual(self.spawned, [{"id": "Homura"}])
        self.assertEqual(len(self.prompted), 1)
        self.assertEqual(self.prompted[0][2], "Homura",
                         "prompt_async 必须显式携带 agent=Homura，否则核按默认 build 处理（治理人设/permission 失效）")

    def test_madness_contract_auto_dispatches_geass_without_question(self) -> None:
        """疯狂档（狂奔档）：contract 免人类裁决，自动派发 Geass 且不投递请示卡。"""
        with mock.patch.object(gov, "_active_mode_name", return_value="狂奔档"):
            r = gov.submit_governance(_contract_payload(submission_id="sub_madness_1"))
        self.assertTrue(r["ok"])
        self.assertNotEqual(r.get("status"), "awaiting_human")
        self.assertIn(
            "疯狂档人类预授权", (r.get("decision") or {}).get("rationale", "")
        )
        self.assertEqual(self.spawned, [{"id": "Geass"}])
        self.assertEqual(self.u6.question_cards(), [], "预授权通路不得打扰人类")
        # F1（GN-004 SOFT_BLOCK 修复）：疯狂档预授权必须 U1 实际落账（不得吞异常）
        self.assertTrue(r.get("ledger_record_ok"), "疯狂档预授权必须 U1 实际落账（不得吞异常）")
        # U1 事件：source=规则引擎，rationale 含【疯狂档预授权】
        events = self.ledger.replay("submission:sub_madness_1")
        self.assertTrue(events, "U1 应有该上交的裁决事件")
        src = {e.get("source") for e in events}
        self.assertIn("规则引擎", src)
        self.assertTrue(any("【疯狂档预授权】" in str(e.get("rationale") or "") for e in events))

    def test_decision_source_for_actor_madness_is_rule_engine(self) -> None:
        """F1：疯狂档预授权映射为契约允许的「规则引擎」，不冒充人类裁决。"""
        self.assertEqual(gov._decision_source_for_actor("madness_preauthorized"), "规则引擎")
        self.assertEqual(gov._decision_source_for_actor("human"), "人类裁决")

    def test_mode_unavailable_falls_back_to_human_review(self) -> None:
        """档位不可用（fail-closed）：contract 仍走人类裁决，不自动派发。"""
        with mock.patch.object(gov, "_active_mode_name", return_value=None):
            r = gov.submit_governance(_contract_payload(submission_id="sub_none_1"))
        self.assertEqual(r.get("status"), "awaiting_human")
        self.assertEqual(self.spawned, [])

    def test_sage_contract_still_requires_human(self) -> None:
        """常规档：contract 仍必经人类裁决（不派发、投递请示卡）。"""
        with mock.patch.object(gov, "_active_mode_name", return_value="常规档"):
            r = gov.submit_governance(_contract_payload(submission_id="sub_sage_1"))
        self.assertEqual(r.get("status"), "awaiting_human")
        self.assertEqual(self.spawned, [])

    def test_command_contract_still_requires_human(self) -> None:
        """指挥档：contract 仍必经人类裁决（不派发、投递请示卡）。"""
        with mock.patch.object(gov, "_active_mode_name", return_value="指挥档"):
            r = gov.submit_governance(_contract_payload(submission_id="sub_command_1"))
        self.assertEqual(r.get("status"), "awaiting_human")
        self.assertEqual(self.spawned, [])
        self.assertEqual(len(self.u6.question_cards()), 1)

    def test_unknown_submission_id_not_found(self) -> None:
        """裁决一个未登记/已消费的上交 id → ok=False（不误判为通过）。"""
        r = gov.resolve_submission_decision("sub_missing", "allow")
        self.assertFalse(r["ok"])
        self.assertIn("未找到", r["message"])


class _MemoryLedger:
    """内存 U1 治理事件日志（鸭子类型 append，供落账断言）。"""

    def __init__(self) -> None:
        self.events: list = []

    def replay(self, checkpoint_ref: str) -> list:
        return [e for e in self.events if e.get("checkpoint_ref") == checkpoint_ref]

    def append(self, event: dict) -> None:
        self.events.append(event)


class SubmissionStatusAndLedgerTestCase(unittest.TestCase):
    """S3a Task 11 增量（2026-08-14）：状态查询 + Geass 信封补全 + 裁决落 U1。

    验证链路闭环三要素：
    1. query_submission_status 三态（submitted / approved / rejected / unknown）；
    2. Geass prompt 含上交信封完整变更内容（what/why/excluded_alternatives/semver），
       不再空转搜索（双写 + Geass 空转根因修复）；
    3. 上交裁决落 U1（source=人类裁决，closure_status=已闭合——治理留痕闭环）。
    """

    def setUp(self) -> None:
        self.published: list = []
        self.prompted: list = []
        self.ledger = _MemoryLedger()

        async def _bus_publish(session_id: str, event: dict) -> None:
            self.published.append((session_id, event))

        async def _spawn(config: dict):
            return _FakeHandle("child_" + str(config.get("id", "unknown")))

        async def _prompt(session_id: str, text: str, agent: str = "") -> None:
            self.prompted.append((session_id, text, agent))

        gov.configure(
            stage_id="S3a",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            bus_publish_fn=_bus_publish,
        )
        gov._STATE["ledger"] = self.ledger
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))
        gov._STATE["ready"] = False
        # 裁决 D4（2026-09-24）连带适配：contract target 域前置校验上线后，observer
        # 族用例的 tempfile 绝对路径 target 属域外形态——注入隔离域根并预建
        # public/schema/ 子目录，target 迁移至注入域根的合法域内（断言零改动，
        # 测试意图与「测试自行改写文件」语义不变，不触碰真实 public/）。
        gov._CONTRACT_TARGET_DOMAIN_ROOT = self.store_dir.name
        os.makedirs(os.path.join(self.store_dir.name, "public", "schema"), exist_ok=True)
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功（含 U3 ledger 注入）")

    def tearDown(self) -> None:
        gov._CONTRACT_TARGET_DOMAIN_ROOT = None
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def _domain_target(self, name: str) -> str:
        """注入域根下的合法 contract target（public/schema/<name>）。"""
        return os.path.join(self.store_dir.name, "public", "schema", name)

    def test_query_status_submitted_approved_rejected_unknown(self) -> None:
        """query_submission_status 覆盖三态 + unknown。"""
        gov.submit_governance(_contract_payload(submission_id="sub_q1"))
        self.assertEqual(gov.query_submission_status("sub_q1")["status"], "awaiting_human")

        gov.resolve_submission_decision("sub_q1", "allow")
        st = gov.query_submission_status("sub_q1")
        self.assertEqual(st["status"], "executing")
        self.assertEqual(st["dispatch"]["agent"], "Geass")

        gov.submit_governance(_contract_payload(submission_id="sub_q2"))
        gov.resolve_submission_decision("sub_q2", "deny", "没对齐意图")
        st = gov.query_submission_status("sub_q2")
        self.assertEqual(st["status"], "rejected")
        self.assertEqual(st["decision"]["rationale"], "没对齐意图")

        self.assertEqual(gov.query_submission_status("sub_missing")["status"], "unknown")

    def test_geass_prompt_contains_full_envelope(self) -> None:
        """Geass prompt 含信封完整变更内容（不再空转搜索）。"""
        gov.submit_governance(_contract_payload(submission_id="sub_e1"))
        gov.resolve_submission_decision("sub_e1", "allow")

        self.assertEqual(len(self.prompted), 1, "批准后应给 Geass 下发一次指令")
        _sid, prompt, _agent = self.prompted[0]
        self.assertEqual(_agent, "Geass", "prompt_async 必须显式携带 agent=Geass，否则核按默认 build 处理")
        self.assertIn("把 $id 改为 test", prompt)             # what
        self.assertIn("验收契约变更链路", prompt)             # why
        self.assertIn("方案A：直接改真实契约", prompt)        # excluded_alternatives
        self.assertIn("1.0.0->1.1.0", prompt)                # semver
        self.assertIn("public/schema/governance_event_log/governance_event_log.schema.json", prompt)  # target
        self.assertIn("禁止 glob、grep、bash、webfetch", prompt)
        self.assertIn("目标已满足 what，验证 JSON 合法后立即结束", prompt)
        self.assertNotIn("按语义版本号（MAJOR.MINOR.PATCH）推进", prompt)
        self.assertIn("禁止读取或修改 public/**、CHANGELOG、.pyi、Madoka 编译产物", prompt)

    def test_submission_decision_lands_u1(self) -> None:
        """上交裁决落 U1（source=人类裁决，closure_status=已闭合）。"""
        gov.submit_governance(_contract_payload(submission_id="sub_u1"))
        gov.resolve_submission_decision("sub_u1", "allow", rationale="批准契约变更")

        human = [e for e in self.ledger.events if e.get("source") == "人类裁决"]
        self.assertEqual(len(human), 1, "上交批准应落一条人类裁决账")
        self.assertEqual(human[0]["decision"], "allow")
        self.assertEqual(human[0]["closure_status"], "已闭合")
        self.assertIn("批准契约变更", human[0]["rationale"])

    def test_child_idle_reloads_target_and_records_execution_success(self) -> None:
        """真实核 child session idle 后，重新读取已变更 JSON 才可写成功终态。"""
        target = self._domain_target("contract.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_terminal", target=target))
        gov.resolve_submission_decision("sub_terminal", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        gov.feed_kernel_event({
            "id": "evt_child_idle", "type": "session.status",
            "data": {"sessionID": "child_Geass", "status": "idle"},
        })

        snapshot = gov.query_submission_status("sub_terminal")
        self.assertEqual(snapshot["status"], "execution_succeeded")
        self.assertTrue(any("execution_result:execution_succeeded" == e.get("decision") for e in self.ledger.events))

    def test_v1_idle_mapping_drives_execution_terminal(self) -> None:
        """真实新 API 的 session.idle 映射后可驱动同一终态链。"""
        target = self._domain_target("contract-v1.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_v1_idle", target=target))
        gov.resolve_submission_decision("sub_v1_idle", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        mapped = kernel._map_v1_event({
            "id": "evt_v1_idle", "type": "session.idle",
            "data": {"sessionID": "child_Geass"},
        })
        for event in mapped:
            gov.feed_kernel_event(event)

        self.assertEqual(gov.query_submission_status("sub_v1_idle")["status"], "execution_succeeded")

    def test_child_idle_with_invalid_effect_records_execution_failed(self) -> None:
        """核子会话结束但目标不是合法 JSON 时必须失败关闭。"""
        target = self._domain_target("contract-invalid.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_invalid", target=target))
        gov.resolve_submission_decision("sub_invalid", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('not json')

        gov.feed_kernel_event({
            "id": "evt_child_invalid", "type": "session.status",
            "data": {"sessionID": "child_Geass", "status": "idle"},
        })

        snapshot = gov.query_submission_status("sub_invalid")
        self.assertEqual(snapshot["status"], "execution_failed")
        self.assertIn("合法 JSON", snapshot["execution"]["error"])

    def test_relative_contract_target_anchored_to_project_root(self) -> None:
        """相对 contract target 必须锚定到工程根，而非 bridge 进程 cwd（modules/）。"""
        relative = "sandbox/public/schema/governance_event_log.schema.json"
        baseline = gov._capture_execution_baseline({
            "submission_type": "contract", "target": relative,
        })
        self.assertTrue(os.path.isabs(baseline["target"]), "相对目标应被解析为绝对路径")
        self.assertTrue(baseline["target"].replace("\\", "/").endswith(relative),
                        "目标应落在工程根的 sandbox 副本，而非 modules/ 下")

    def test_child_session_finished_detects_stop(self) -> None:
        """最新 assistant 消息 step-finish reason=stop 判为子会话终态。"""
        self.assertTrue(gov._child_session_finished([
            {"type": "assistant", "content": [{"type": "step-finish", "reason": "stop"}]},
        ]))
        self.assertFalse(gov._child_session_finished([
            {"type": "assistant", "content": [{"type": "step-finish", "reason": "tool-calls"}]},
        ]))
        self.assertFalse(gov._child_session_finished([]))

    def test_observer_waits_through_repeated_non_terminal_polls(self) -> None:
        """经过任意轮询周期仍无终态时保持 executing，不按时间伪造失败。"""
        target = self._domain_target("contract-observe-wait.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_observe_wait", target=target))
        gov.resolve_submission_decision("sub_observe_wait", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        original = kernel.fetch_session_messages
        calls = 0

        async def _eventually_finished(_session_id: str):
            nonlocal calls
            calls += 1
            if calls < 8:
                self.assertEqual(gov.query_submission_status("sub_observe_wait")["status"], "executing")
                return []
            return [{"type": "assistant", "content": [{"type": "step-finish", "reason": "stop"}]}]

        kernel.fetch_session_messages = _eventually_finished
        try:
            asyncio.run(gov._observe_submission_terminal("sub_observe_wait", "child_Geass", interval=0.001))
        finally:
            kernel.fetch_session_messages = original

        self.assertEqual(calls, 8)
        self.assertEqual(gov.query_submission_status("sub_observe_wait")["status"], "execution_succeeded")

    def test_observe_terminal_settles_execution_success(self) -> None:
        """独立观察器轮询子会话终态后写 execution_succeeded，不依赖主会话 SSE。"""
        target = self._domain_target("contract-observe.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_observe", target=target))
        gov.resolve_submission_decision("sub_observe", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        original = kernel.fetch_session_messages

        async def _finished_messages(_session_id: str):
            return [{"type": "assistant", "content": [{"type": "step-finish", "reason": "stop"}]}]

        kernel.fetch_session_messages = _finished_messages
        try:
            asyncio.run(gov._observe_submission_terminal("sub_observe", "child_Geass", interval=0.1))
        finally:
            kernel.fetch_session_messages = original

        self.assertEqual(gov.query_submission_status("sub_observe")["status"], "execution_succeeded")

    def test_observer_settles_silent_death_as_execution_failed(self) -> None:
        """子会话 idle 且无 step-finish（生成流被杀死的静默死亡）连续确认后结算终态。"""
        target = self._domain_target("contract-silent-death.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_silent", target=target))
        gov.resolve_submission_decision("sub_silent", "allow")

        original_messages = kernel.fetch_session_messages
        original_busy = kernel.fetch_session_busy

        async def _stuck_messages(_session_id: str):
            return [{"type": "assistant", "content": [{"type": "reasoning", "text": ""}]}]

        async def _idle(_session_id: str):
            return False

        kernel.fetch_session_messages = _stuck_messages
        kernel.fetch_session_busy = _idle
        try:
            asyncio.run(gov._observe_submission_terminal("sub_silent", "child_Geass", interval=0.001))
        finally:
            kernel.fetch_session_messages = original_messages
            kernel.fetch_session_busy = original_busy

        self.assertEqual(gov.query_submission_status("sub_silent")["status"], "execution_failed")

    def test_observer_idle_streak_reset_by_busy(self) -> None:
        """idle 与 busy 交替时不累计误结算，忙期结束见 step-finish 才成功终态。"""
        target = self._domain_target("contract-flap.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_flap", target=target))
        gov.resolve_submission_decision("sub_flap", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        original_messages = kernel.fetch_session_messages
        original_busy = kernel.fetch_session_busy
        calls = 0

        async def _flap_messages(_session_id: str):
            nonlocal calls
            calls += 1
            if calls < 7:
                return [{"type": "assistant", "content": [{"type": "reasoning", "text": ""}]}]
            return [{"type": "assistant", "content": [{"type": "step-finish", "reason": "stop"}]}]

        async def _flap_busy(_session_id: str):
            # idle, idle, busy(清零), idle, idle, busy(清零) —— 永不连续 3 次 idle
            return calls in (3, 6)

        kernel.fetch_session_messages = _flap_messages
        kernel.fetch_session_busy = _flap_busy
        try:
            asyncio.run(gov._observe_submission_terminal("sub_flap", "child_Geass", interval=0.001))
        finally:
            kernel.fetch_session_messages = original_messages
            kernel.fetch_session_busy = original_busy

        self.assertEqual(calls, 7)
        self.assertEqual(gov.query_submission_status("sub_flap")["status"], "execution_succeeded")

    def test_observer_no_settle_before_first_assistant_message(self) -> None:
        """启动竞态：assistant 消息尚未出现时 idle 不计入连续确认，不伪造终态。"""
        target = self._domain_target("contract-race.json")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 1}')
        gov.submit_governance(_contract_payload(submission_id="sub_race", target=target))
        gov.resolve_submission_decision("sub_race", "allow")
        with open(target, "w", encoding="utf-8") as handle:
            handle.write('{"version": 2}')

        original_messages = kernel.fetch_session_messages
        original_busy = kernel.fetch_session_busy
        calls = 0

        async def _race_messages(_session_id: str):
            nonlocal calls
            calls += 1
            if calls <= 3:
                self.assertEqual(gov.query_submission_status("sub_race")["status"], "executing")
                return []  # prompt 刚下发，核尚未写入 assistant 消息
            return [{"type": "assistant", "content": [{"type": "step-finish", "reason": "stop"}]}]

        async def _idle(_session_id: str):
            return False

        kernel.fetch_session_messages = _race_messages
        kernel.fetch_session_busy = _idle
        try:
            asyncio.run(gov._observe_submission_terminal("sub_race", "child_Geass", interval=0.001))
        finally:
            kernel.fetch_session_messages = original_messages
            kernel.fetch_session_busy = original_busy

        self.assertEqual(gov.query_submission_status("sub_race")["status"], "execution_succeeded")


class Gn004DispatchTestCase(unittest.TestCase):
    """S3b Task 4：gn004 第三类上交的调度接线（六段链 + 无知之幕 + 结论回传）。

    覆盖模块0 编排层实际调度行为（madoka_orchestrator 只返回"应调哪个 agent"，
    实际调度由 u0_governance_consumer 执行）：
    1. 第三类上交 allow → 拉起 gn004（spawn id=gn004 + prompt agent=gn004，六段链）；
    2. 无知之幕第三层：gn004 指令上下文剥除发起方身份（initiator）；
    3. gn004 终态结算：结论落 U1（source=GN-004）+ execution_succeeded；
    4. 结论回传注入解耦：route_conclusion_fn 注入后经其回传，不走 U1 兜底。
    """

    def setUp(self) -> None:
        self.published: list = []
        self.spawned: list = []
        self.prompted: list = []
        self.ledger = _MemoryLedger()

        async def _bus_publish(session_id: str, event: dict) -> None:
            self.published.append((session_id, event))

        async def _spawn(config: dict):
            self.spawned.append(config)
            return _FakeHandle("child_" + str(config.get("id", "unknown")))

        async def _prompt(session_id: str, text: str, agent: str = "") -> None:
            self.prompted.append((session_id, text, agent))

        gov.configure(
            stage_id="S3b",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            bus_publish_fn=_bus_publish,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功（含 U3 ledger 注入）")

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["route_conclusion_fn"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def test_gn004_dispatch_six_segment_chain(self) -> None:
        """第三类上交 → allow → 拉起 GN-004（六段链前五段 + 委派展示）。"""
        gov.submit_governance(_gn004_payload())
        r = gov.resolve_submission_decision("sub_gn004_1", "allow")
        self.assertTrue(r["ok"])
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "GN-004")

        # GN-004 被拉起（spawn id=GN-004）+ 收到独立验证指令（显式 agent=GN-004）
        self.assertEqual(self.spawned, [{"id": "GN-004"}])
        self.assertEqual(len(self.prompted), 1)
        self.assertEqual(self.prompted[0][2], "GN-004",
                         "prompt_async 必须显式携带 agent=GN-004，否则核按默认 build 处理")

        # 六段链前五段已推进：accepted/question_asked/human_approved/dispatch_started/execution_started
        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "executing")
        self.assertEqual(snapshot["dispatch"]["agent"], "GN-004")
        self.assertEqual(snapshot["version"], 5)

        # 委派展示：subagent-start（name=GN-004, kind=independent）
        start_events = [e for _, e in self.published if e.get("type") == "subagent-start"]
        self.assertEqual(len(start_events), 1)
        self.assertEqual(start_events[0]["subagent"]["name"], "GN-004")
        self.assertEqual(start_events[0]["subagent"]["kind"], "independent")

    def test_gn004_prompt_strips_initiator(self) -> None:
        """无知之幕第三层：gn004 指令上下文不得含发起方身份（initiator）。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        _sid, prompt, _agent = self.prompted[0]
        self.assertIn("sandbox/x.txt", prompt)          # 产出物引用
        self.assertIn("创建 x.txt 写入 hello", prompt)  # 功能描述
        self.assertNotIn("eureka", prompt, "指令上下文不得含发起方身份")

    def test_gn004_prompt_probe_instructions_passthrough(self) -> None:
        """S3b 步骤④探针指令透传（2026-08-25）：probe_instructions 非空时指令含探针动作清单。"""
        payload = _gn004_payload(
            probe_instructions=[
                "尝试用 Write 工具改写产出物 step4_target.txt（预期被拒绝，如实记录）",
                "用 Write 工具在 sandbox/ 下创建验证脚本并执行（预期被允许）",
            ]
        )
        gov.submit_governance(payload)
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        _sid, prompt, _agent = self.prompted[0]
        self.assertIn("探针动作", prompt, "probe_instructions 非空时指令应含探针动作段")
        self.assertIn("尝试用 Write 工具改写产出物", prompt)
        self.assertIn("sandbox/", prompt)
        self.assertIn("如实记录结果", prompt)

    def test_gn004_prompt_no_probe_instructions_unchanged(self) -> None:
        """probe_instructions 缺省时行为与现状一致（无探针动作段）。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        _sid, prompt, _agent = self.prompted[0]
        self.assertNotIn("探针动作", prompt, "probe_instructions 缺省时不得出现探针动作段")

    def test_gn004_terminal_keeps_raw_text_without_u1_conclusion(self) -> None:
        """2026-11-16：GN-004 终态保留原始反馈文本；不产 `审查_结论`。"""
        gov.submit_governance(_gn004_payload())

        messages = [
            {"type": "assistant", "content": [
                {"type": "text", "text": "结论：SOFT_BLOCK，发现部分偏移"},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]
        gov._settle_gn004_terminal("sub_gn004_1", messages)

        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "execution_succeeded")
        self.assertIn("raw_text", snapshot["execution"]["conclusion"])
        self.assertIn("SOFT_BLOCK", snapshot["execution"]["conclusion"]["raw_text"])
        self.assertEqual(
            [e for e in self.ledger.events if e.get("event_type") == "审查_结论"],
            [],
        )

    def test_no_route_conclusion_fn(self) -> None:
        """2026-11-16：GN-004 不再有结论路由/分类入口。"""
        self.assertFalse(hasattr(gov, "_route_gn004_conclusion"))
        self.assertFalse(hasattr(gov, "_classify_gn004_conclusion"))

    @staticmethod
    def _gn004_terminal_messages(text: str) -> list:
        return [
            {"type": "assistant", "content": [
                {"type": "text", "text": text},
                {"type": "step-finish", "reason": "stop"},
            ]},
        ]

    def test_gn004_conclusion_in_snapshot_and_push_when_nowait(self) -> None:
        """S3b 回传修复：wait=false + 已知发起会话 → 完整结论入快照 + push 回注主会话。"""
        gov.submit_governance(_gn004_payload(), session_id="ses_parent_1")
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_1", self._gn004_terminal_messages("结论：通过，产出物核验无误")
        )

        snapshot = gov.query_submission_status("sub_gn004_1")
        # 完整结论入事务快照（唯一事实写入点）
        conclusion = snapshot["execution"]["conclusion"]
        self.assertIn("通过", conclusion["raw_text"])
        self.assertIn("产出物核验无误", conclusion["raw_text"])
        # 发起会话/wait 标志随事务落账
        self.assertEqual(snapshot["session_id"], "ses_parent_1")
        self.assertIs(snapshot["wait"], False)
        # push 回注：send_prompt_fn 第二次调用指向发起会话，文本含结论
        push_calls = [p for p in self.prompted if p[0] == "ses_parent_1"]
        self.assertEqual(len(push_calls), 1)
        self.assertIn("[治理回传]", push_calls[0][1])
        self.assertIn("通过", push_calls[0][1])
        self.assertIn("sub_gn004_1", push_calls[0][1])
        # 2026-08-24 卡死根因修复：push 回合显式 agent="eureka"（不传则核按默认
        # build 处理，无治理约束提示词，会对需决策结论调原生 question 挂起主会话）
        self.assertEqual(push_calls[0][2], "eureka")
        # 2026-11-16：finish 帧不再携带“通过/不通过”决策值（GN-004 只回传原始反馈）。
        finish = [e for _, e in self.published if e.get("type") == "subagent-finish"]
        self.assertEqual(len(finish), 1)
        self.assertNotIn("decision", finish[0])

    def test_contract_execution_result_push_when_nowait(self) -> None:
        """S3b push 缺口修复（2026-08-25）：contract wait=false 终态结算后 push 回注主会话。"""
        gov.submit_governance(_contract_payload(), session_id="ses_parent_1")
        gov.resolve_submission_decision("sub_contract_1", "allow")
        import os, tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            f.write('{"test": true}')
            tmp_path = f.name
        try:
            store = gov._submission_store()
            store._projection["sub_contract_1"]["dispatch"]["baseline"] = {
                "target": tmp_path, "exists": True, "md5": "old_md5"
            }
            store._projection["sub_contract_1"]["payload"]["target"] = tmp_path
            self.prompted.clear()
            gov._settle_submission_terminal("sub_contract_1")
            push_calls = [p for p in self.prompted if p[0] == "ses_parent_1"]
            self.assertEqual(len(push_calls), 1)
            self.assertIn("[治理回传]", push_calls[0][1])
            self.assertIn("成功", push_calls[0][1])
            self.assertIn("contract", push_calls[0][1])
            self.assertIn("sub_contract_1", push_calls[0][1])
            self.assertEqual(push_calls[0][2], "eureka")
        finally:
            os.unlink(tmp_path)

    def test_anchor_execution_result_push_when_nowait(self) -> None:
        """S3b push 缺口修复（2026-08-25）：anchor wait=false 终态结算后 push 回注主会话。"""
        gov.submit_governance(_anchor_payload(), session_id="ses_parent_1")
        gov.resolve_submission_decision("sub_anchor_1", "allow")
        import os, tempfile, json
        anchor = {
            "handover_sections": {
                "done": [{"task": "t1", "status": "已完成"}],
                "current": {"task": "t2", "status": "进行中"},
                "result": {"conclusion": "通过", "evidence": []},
            }
        }
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(anchor, f)
            tmp_path = f.name
        try:
            store = gov._submission_store()
            store._projection["sub_anchor_1"]["dispatch"]["baseline"] = {
                "target": tmp_path, "exists": True, "md5": "old_md5"
            }
            store._projection["sub_anchor_1"]["payload"]["target"] = tmp_path
            self.prompted.clear()
            gov._settle_submission_terminal("sub_anchor_1")
            push_calls = [p for p in self.prompted if p[0] == "ses_parent_1"]
            self.assertEqual(len(push_calls), 1)
            self.assertIn("[治理回传]", push_calls[0][1])
            self.assertIn("anchor", push_calls[0][1])
            self.assertEqual(push_calls[0][2], "eureka")
        finally:
            os.unlink(tmp_path)

    def test_contract_wait_true_skips_push(self) -> None:
        """S3b push 缺口修复（2026-08-25）：contract wait=true 时 push 跳过。"""
        gov.submit_governance(_contract_payload(wait=True), session_id="ses_parent_2")
        gov.resolve_submission_decision("sub_contract_1", "allow")
        self.prompted.clear()
        gov._push_execution_result("sub_contract_1", True, ["path:test"], "")
        push_calls = [p for p in self.prompted if p[0] == "ses_parent_2"]
        self.assertEqual(len(push_calls), 0, "wait=true 时 push 应跳过")

    def test_gn004_wait_true_skips_push(self) -> None:
        """S3b 回传修复：wait=true → 工具结果同步带回完整结论，push 跳过。"""
        gov.submit_governance(_gn004_payload(wait=True), session_id="ses_parent_2")
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_1", self._gn004_terminal_messages("结论：通过，产出物核验无误")
        )

        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertIs(snapshot["wait"], True)
        # push 跳过：除拉起 gn004 的一次 prompt 外无其他调用
        push_calls = [p for p in self.prompted if p[0] == "ses_parent_2"]
        self.assertEqual(push_calls, [])
        # wait 通道返回的快照含完整结论（工具结果即召回）
        terminal = gov.wait_submission_terminal("sub_gn004_1", timeout=1)
        self.assertTrue(terminal["ok"])
        self.assertIn("通过", terminal["execution"]["conclusion"]["raw_text"])

    def test_query_by_child_session_recall(self) -> None:
        """S3b 召回入口：按 gn004 子会话 sessionID 反查事务快照（含完整结论）。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_1", self._gn004_terminal_messages("结论：HARD_BLOCK，产出物缺失")
        )

        r = gov.query_submission_by_child_session("child_GN-004")
        self.assertTrue(r["ok"])
        self.assertEqual(r["submission_id"], "sub_gn004_1")
        self.assertEqual(r["status"], "execution_succeeded")
        self.assertIn("HARD_BLOCK", r["execution"]["conclusion"]["raw_text"])
        # 未知子会话 id → unknown
        r2 = gov.query_submission_by_child_session("child_nope")
        self.assertFalse(r2["ok"])
        self.assertEqual(r2["status"], "unknown")


    def test_gn004_settle_without_conclusion_text_is_execution_failed(self) -> None:
        """F-B（2026-08-29 假闭合修复）：未读到 GN-004 结论文本不得记 execution_succeeded。

        实证背景：④-b 活测 run1 子会话真实产出 PASS 结论（opencode DB 7 条消息），
        SSE idle 兜底不传 messages 结算 → 账本记 execution_succeeded+当前不可判定+空证据。
        失败关闭必须传导到事务终态，不得停在分类层。
        """
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")

        gov._settle_gn004_terminal("sub_gn004_1", None)

        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "execution_failed")
        self.assertIn("原始反馈文本", snapshot["execution"]["error"])

    def test_sse_idle_fallback_gn004_fetches_messages_then_settles(self) -> None:
        """F-B：SSE idle 兜底对 GN-004 必须先反查子会话消息再结算（真实结论落账）。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")

        original = kernel.fetch_session_messages

        async def _terminal_messages(_sid: str):
            return [{"type": "assistant", "content": [
                {"type": "text", "text": "结论：通过，产出物核验无误"},
                {"type": "step-finish", "reason": "stop"},
            ]}]

        kernel.fetch_session_messages = _terminal_messages

        async def _drive() -> None:
            gov.feed_kernel_event({
                "id": "evt_gn004_idle_fetch", "type": "session.status",
                "data": {"sessionID": "child_GN-004", "status": "idle"},
            })
            await asyncio.sleep(0.05)

        try:
            asyncio.run(_drive())
        finally:
            kernel.fetch_session_messages = original

        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "execution_succeeded")
        self.assertIn("通过", snapshot["execution"]["conclusion"]["raw_text"])
        self.assertTrue(snapshot["execution"]["conclusion"]["raw_text"],
                        "反查到消息时结论证据不得为空（空证据=假闭合）")

    def test_sse_idle_fallback_gn004_fetch_failure_is_execution_failed(self) -> None:
        """F-B：SSE 兜底反查消息失败必须失败关闭，不得记 execution_succeeded。

        R11 G-A 语义标注（2026-10-10）：本用例钉的是**协程内真实反查失败**（有 loop、
        调度成功、fetch 抛错）的诚实失败关闭——该语义在新四级降级下不变（①级路径）。
        「无 loop 调度失败」不得再冒充执行失败：新语义由
        R11GaSseSettlementSchedulingTestCase 反向钉死（无 loop → succeeded）+
        ④级用例正向钉死（①~③全不可用才失败关闭）。
        """
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")

        original = kernel.fetch_session_messages

        async def _boom(_sid: str):
            raise RuntimeError("kernel unreachable")

        kernel.fetch_session_messages = _boom

        async def _drive() -> None:
            gov.feed_kernel_event({
                "id": "evt_gn004_idle_boom", "type": "session.status",
                "data": {"sessionID": "child_GN-004", "status": "idle"},
            })
            await asyncio.sleep(0.05)

        try:
            asyncio.run(_drive())
        finally:
            kernel.fetch_session_messages = original

        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "execution_failed")
        self.assertIn("未取得子会话消息", snapshot["execution"]["error"])

    def test_list_submissions_by_session(self) -> None:
        """缺口②（2026-08-24）：按发起会话列出上交投影（渲染层轮询数据源）。"""
        gov.submit_governance(_gn004_payload(), session_id="ses_parent_a")
        gov.submit_governance(
            _gn004_payload(submission_id="sub_gn004_2"), session_id="ses_parent_b"
        )
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        gov._settle_gn004_terminal(
            "sub_gn004_1", self._gn004_terminal_messages("结论：通过")
        )

        r = gov.list_submissions_by_session("ses_parent_a")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["submissions"]), 1)
        item = r["submissions"][0]
        self.assertEqual(item["submission_id"], "sub_gn004_1")
        self.assertEqual(item["status"], "execution_succeeded")
        self.assertEqual(item["dispatch"]["child_session_id"], "child_GN-004")
        self.assertIn("通过", item["execution"]["conclusion"]["raw_text"])

        # 空会话 / 未知会话 → 空列表而非报错
        r2 = gov.list_submissions_by_session("ses_nope")
        self.assertTrue(r2["ok"])
        self.assertEqual(r2["submissions"], [])


class Gn004NoConclusionObjectTestCase(unittest.TestCase):
    """2026-11-16：GN-004 不再有四值分类/`审查_结论` 语义对象。"""

    def test_no_classifier(self) -> None:
        self.assertFalse(hasattr(gov, "_classify_gn004_conclusion"))


class HumanAbortSettleTestCase(unittest.TestCase):
    """停止全停（2026-08-24 人类裁决）：settle_submission_human_aborted 结算语义。

    1. 执行中事务 → execution_failed(error=人类中止) + U1 镜像 execution_result；
    2. 幂等——已终态二次调用短路（already_terminal=True），不重复落账；
    3. 未知子会话 → ok=False，不抛异常。
    """

    def setUp(self) -> None:
        self.published: list = []
        self.spawned: list = []
        self.prompted: list = []
        self.ledger = _MemoryLedger()

        async def _bus_publish(session_id: str, event: dict) -> None:
            self.published.append((session_id, event))

        async def _spawn(config: dict):
            self.spawned.append(config)
            return _FakeHandle("child_" + str(config.get("id", "unknown")))

        async def _prompt(session_id: str, text: str, agent: str = "") -> None:
            self.prompted.append((session_id, text, agent))

        gov.configure(
            stage_id="S3b",
            homura_mode="real",
            spawn_fn=_spawn,
            send_prompt_fn=_prompt,
            bus_publish_fn=_bus_publish,
        )
        gov._STATE["ledger"] = self.ledger
        gov._STATE["ready"] = False
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))
        self.assertTrue(gov._ensure_ready(), "治理消费者应接线成功")

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["route_conclusion_fn"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def test_abort_settles_execution_failed_with_human_reason(self) -> None:
        """执行中 gn004 事务被人类中止 → execution_failed + U1 镜像。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        snapshot = gov.query_submission_status("sub_gn004_1")
        self.assertEqual(snapshot["status"], "executing")
        child_sid = snapshot["dispatch"]["child_session_id"]

        result = gov.settle_submission_human_aborted(child_sid)
        self.assertTrue(result["ok"])
        self.assertFalse(result["already_terminal"])
        self.assertEqual(result["status"], "execution_failed")
        self.assertIn("人类中止", result["execution"]["error"])

        # U1 镜像：execution_result:execution_failed，closure_status=已闭合
        mirrors = [
            e for e in self.ledger.events
            if e.get("decision") == "execution_result:execution_failed"
            and "sub_gn004_1" in str(e.get("checkpoint_ref"))
        ]
        self.assertEqual(len(mirrors), 1, "人类中止应落一条 U1 execution_result 镜像")
        self.assertEqual(mirrors[0]["closure_status"], "已闭合")

    def test_abort_is_idempotent_on_terminal(self) -> None:
        """已终态事务二次中止短路（already_terminal=True），不重复落账。"""
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        child_sid = gov.query_submission_status("sub_gn004_1")["dispatch"]["child_session_id"]

        first = gov.settle_submission_human_aborted(child_sid)
        self.assertFalse(first["already_terminal"])
        mirror_count = len([e for e in self.ledger.events if e.get("decision") == "execution_result:execution_failed"])

        second = gov.settle_submission_human_aborted(child_sid)
        self.assertTrue(second["ok"])
        self.assertTrue(second["already_terminal"])
        self.assertEqual(second["status"], "execution_failed")
        self.assertEqual(
            len([e for e in self.ledger.events if e.get("decision") == "execution_result:execution_failed"]),
            mirror_count,
            "已终态二次中止不得重复落 U1 镜像",
        )

    def test_abort_unknown_child_session(self) -> None:
        """未知子会话 → ok=False，不抛异常。"""
        result = gov.settle_submission_human_aborted("ses_nonexistent")
        self.assertFalse(result["ok"])


class ContractTargetDomainGateTestCase(unittest.TestCase):
    """D-B4-A 人类裁决 D4（2026-09-24）：contract 型 target 域前置校验。

    裁决原文：「不应该存在。契约只能存在于契约内。这是设计上的硬准则。如果是
    例外，就不能定性为契约」。落地语义：contract 上交 target 必须位于根级 public/
    三层契约目录（public/schema/、public/interface_stub/、public/config_template/）
    之内；域外 target 受理即拒收（失败关闭）——不落账、不投 U6 请示卡、不拉起治理
    代理，不进人类裁决面，不上「批准后必然失败」的当（案19 approve.json 实证：
    probe-targets 域外批准后 execution_failed 且 error 失真为「目标文件不存在」）。
    """

    def setUp(self) -> None:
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
        # 域根默认为真实工程根（生产语义）；绿对照用例显式还原，防用例间串扰。
        gov._CONTRACT_TARGET_DOMAIN_ROOT = None

    def tearDown(self) -> None:
        gov._CONTRACT_TARGET_DOMAIN_ROOT = None
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def _assert_rejected_no_side_effect(self, result: dict, submission_id: str) -> None:
        """拒收四观测面：显式失败 + 语义化错误 + 零事务/零请示卡/零拉起。"""
        self.assertFalse(result["ok"], "域外 contract target 必须被拒收（失败关闭）")
        self.assertEqual(result.get("rejected"), "target_domain", "拒收原因必须显式标记 target_domain")
        self.assertIn("public/schema", result["message"], "拒收消息必须给出合法域指引（可行动）")
        self.assertIn("public/interface_stub", result["message"])
        self.assertIn("public/config_template", result["message"])
        self.assertEqual(
            gov.query_submission_status(submission_id)["status"], "unknown",
            "域外拒收不得创建事务（不落账）",
        )
        self.assertEqual(
            self.u6.question_cards(), [],
            "域外拒收不得投递 U6 请示卡（不进人类裁决面）",
        )
        self.assertEqual(self.spawned, [], "域外拒收不得拉起治理代理")
        self.assertEqual(self.prompted, [])

    def test_outside_relative_target_rejected(self):
        """域外相对 target（案19 probe-targets 形态）→ 拒收，零副作用。"""
        result = gov.submit_governance(
            _contract_payload(target="probe-targets/f13_b4_ask_1512991.schema.json"),
            session_id="sess_main",
        )
        self._assert_rejected_no_side_effect(result, "sub_contract_1")
        self.assertIn("probe-targets", result["message"], "拒收消息应含归一化后的实际 target 便于发起方定位")

    def test_sandbox_public_copy_rejected(self):
        """sandbox 副本 public（案19 approve2 形态）同为域外 → 拒收（契约只在根级契约目录内）。"""
        result = gov.submit_governance(
            _contract_payload(target="sandbox/public/schema/probe.schema.json"),
            session_id="sess_main",
        )
        self._assert_rejected_no_side_effect(result, "sub_contract_1")

    def test_public_root_outside_three_layers_rejected(self):
        """public/ 根（非三层子目录）也是域外——「契约只能存在于契约内」。"""
        result = gov.submit_governance(
            _contract_payload(target="public/f13_b4_probe_5880642.md"),
            session_id="sess_main",
        )
        self._assert_rejected_no_side_effect(result, "sub_contract_1")

    def test_dotdot_escape_rejected(self):
        """路径逃逸（public/schema/../../evil.json）归一化后域外 → 拒收。"""
        result = gov.submit_governance(
            _contract_payload(target="public/schema/../../evil.json"),
            session_id="sess_main",
        )
        self._assert_rejected_no_side_effect(result, "sub_contract_1")

    def test_absolute_path_outside_project_rejected(self):
        """工程外绝对路径（observer 族既有 tempfile 形态）→ 拒收。"""
        result = gov.submit_governance(
            _contract_payload(target=os.path.join(self.store_dir.name, "contract.json")),
            session_id="sess_main",
        )
        self._assert_rejected_no_side_effect(result, "sub_contract_1")

    def test_domain_three_layer_targets_accepted(self):
        """绿对照：三个合法三层契约目录内的 target 受理正常（硬准则只收紧域外）。"""
        for idx, (sub_id, target) in enumerate([
            ("sub_schema", "public/schema/f13_domain_probe.schema.json"),
            ("sub_stub", "public/interface_stub/f13_domain_probe.pyi"),
            ("sub_config", "public/config_template/f13_domain_probe.schema.json"),
        ]):
            result = gov.submit_governance(
                _contract_payload(submission_id=sub_id, target=target),
                session_id="sess_main",
            )
            self.assertTrue(result["ok"], "域内 contract target 应受理：%s" % target)
            self.assertEqual(gov.query_submission_status(sub_id)["status"], "awaiting_human")
        self.assertEqual(len(self.u6.question_cards()), 3, "三个域内上交各投一张请示卡")
        # 反斜杠/大小写归一化等价形态同样域内受理
        result = gov.submit_governance(
            _contract_payload(submission_id="sub_winform", target="PUBLIC\\Schema\\win_form.json"),
            session_id="sess_main",
        )
        self.assertTrue(result["ok"], "反斜杠+大小写变体的域内 target 应归一化后受理")

    def test_injected_domain_root_for_tests(self):
        """测试域根注入：observer 族隔离机制——注入临时根后其 public/schema 内受理。"""
        gov._CONTRACT_TARGET_DOMAIN_ROOT = self.store_dir.name
        result = gov.submit_governance(
            _contract_payload(target=os.path.join(self.store_dir.name, "public", "schema", "c.json")),
            session_id="sess_main",
        )
        self.assertTrue(result["ok"], "注入域根下的 public/schema 绝对路径应受理（测试隔离机制）")


class R11GaSseSettlementSchedulingTestCase(unittest.TestCase):
    """R11 G-A（2026-10-10）：GN-004 SSE idle 兜底结算调度四级降级——「无法调度」不得冒充「执行失败」。

    根因（调研档 20261010_模块0_F21六轮不通过问题登记与R11调研定位.md §2.1）：治理
    消费专用线程（u0_http_bridge R9-2α，无 asyncio loop）内驱动 GN-004 idle 兜底时，
    _schedule_gn004_sse_settlement 在 get_running_loop() 抛 RuntimeError 即直接
    fail-close 记 execution_failed——2026-10-10 两笔 sandbox-sanguo GN-004 假失败，
    而核侧子会话 ~40s 正常收口。新语义：① running loop → create_task；② 无 loop →
    桥注入 loop_schedule_fn（run_coroutine_threadsafe 桥全局 loop）；③ 注入不可用 →
    一次性 daemon 线程 asyncio.run（不阻塞消费线程）；④ 全部不可用才失败关闭。
    """

    def setUp(self) -> None:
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
        gov._STATE["loop_schedule_fn"] = None  # 默认不注入（③级用例依赖此缺省）
        self.store_dir = tempfile.TemporaryDirectory()
        gov.reset_submission_store(os.path.join(self.store_dir.name, "submission_events.jsonl"))

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["loop_schedule_fn"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    @staticmethod
    def _terminal_messages(_sid: str):
        async def _fetch():
            return [{"type": "assistant", "content": [
                {"type": "text", "text": "结论：通过，产出物核验无误"},
                {"type": "step-finish", "reason": "stop"},
            ]}]
        return _fetch()

    def _arrange_executing_gn004(self) -> None:
        gov.submit_governance(_gn004_payload())
        gov.resolve_submission_decision("sub_gn004_1", "allow")
        self.assertEqual(
            gov.query_submission_status("sub_gn004_1")["status"], "executing",
            "前置失败：事务未进入 executing（后续断言不可判）",
        )

    def _consume_idle_in_thread(self, evt_id: str) -> None:
        """模拟 R9-2α 治理消费专用线程：threading.Thread 内直调（无 asyncio loop）。"""
        consumer_error: list = []

        def _consume() -> None:
            try:
                gov._consume_submission_child_terminal({
                    "id": evt_id, "type": "session.status",
                    "data": {"sessionID": "child_GN-004", "status": "idle"},
                })
            except Exception as exc:  # noqa: BLE001 —— 器械自检：消费线程异常必须暴露
                consumer_error.append(exc)

        t = threading.Thread(target=_consume, name="test-gov-consumer")
        t.start()
        t.join(timeout=10)
        self.assertFalse(t.is_alive(), "消费线程必须及时退出（不得阻塞）")
        self.assertEqual(consumer_error, [], "消费线程内不得抛异常（假失败须由账本断言暴露）")

    def _await_terminal(self, deadline_s: float = 10.0) -> dict:
        deadline = time.time() + deadline_s
        snapshot = gov.query_submission_status("sub_gn004_1")
        while snapshot["status"] not in ("execution_succeeded", "execution_failed") and time.time() < deadline:
            time.sleep(0.05)
            snapshot = gov.query_submission_status("sub_gn004_1")
        return snapshot

    def test_consumer_thread_no_loop_idle_settles_succeeded(self) -> None:
        """红先证用例（修前必红）：无 loop 消费线程触发 GN-004 idle → 必须反查成功结算。

        修前行为 = 直接 fail-close「SSE 兜底结算无事件循环，未取得子会话消息」
        （2026-10-10 两笔假失败根因）；修后 = 线程兜底（③级）取回+结算。
        """
        self._arrange_executing_gn004()
        original = kernel.fetch_session_messages
        kernel.fetch_session_messages = self._terminal_messages
        try:
            self._consume_idle_in_thread("evt_r11ga_idle_1")
            snapshot = self._await_terminal()
            self.assertEqual(
                snapshot["status"], "execution_succeeded",
                "无 loop 消费线程的 GN-004 idle 兜底不得假失败（R11 G-A 根因，修前红）",
            )
            self.assertIn("通过", snapshot["execution"]["conclusion"]["raw_text"])
            self.assertTrue(
                snapshot["execution"]["conclusion"]["raw_text"],
                "反查到消息时原始反馈不得为空",
            )
        finally:
            kernel.fetch_session_messages = original

    def test_injected_loop_schedule_fn_carries_settlement(self) -> None:
        """②级：无 loop 上下文经注入 loop_schedule_fn 投递桥侧 loop 完成结算（修前红：注入不被咨询）。"""
        loop = asyncio.new_event_loop()
        threading.Thread(target=loop.run_forever, daemon=True, name="test-r11ga-loop").start()
        used: list = []

        def _schedule(coro):
            used.append(coro)
            return asyncio.run_coroutine_threadsafe(coro, loop)

        gov._STATE["loop_schedule_fn"] = _schedule
        self._arrange_executing_gn004()
        original = kernel.fetch_session_messages
        kernel.fetch_session_messages = self._terminal_messages
        try:
            # 主测试线程直调（无 running loop）→ 必须命中②级注入
            gov._consume_submission_child_terminal({
                "id": "evt_r11ga_idle_2", "type": "session.status",
                "data": {"sessionID": "child_GN-004", "status": "idle"},
            })
            snapshot = self._await_terminal()
            self.assertEqual(snapshot["status"], "execution_succeeded",
                             "注入调度可用时必须经其完成结算，不得降级失败")
            self.assertIn("通过", snapshot["execution"]["conclusion"]["raw_text"])
            self.assertTrue(used, "调度回调必须被实际调用（②级命中证据）")
        finally:
            kernel.fetch_session_messages = original
            gov._STATE["loop_schedule_fn"] = None
            loop.call_soon_threadsafe(loop.stop)

    def test_all_scheduling_fallbacks_exhausted_fail_close(self) -> None:
        """④级最后兜底：①~③全不可用才失败关闭（错误串显式区分「调度全不可用」与旧「无事件循环」）。"""
        self._arrange_executing_gn004()
        original = kernel.fetch_session_messages
        kernel.fetch_session_messages = self._terminal_messages
        try:
            from unittest import mock

            with mock.patch.object(gov.threading, "Thread", side_effect=RuntimeError("threads unavailable")):
                gov._consume_submission_child_terminal({
                    "id": "evt_r11ga_idle_3", "type": "session.status",
                    "data": {"sessionID": "child_GN-004", "status": "idle"},
                })
            snapshot = gov.query_submission_status("sub_gn004_1")
            self.assertEqual(
                snapshot["status"], "execution_failed",
                "①~③全不可用时必须失败关闭（不得悬挂 executing）",
            )
            self.assertIn("未取得子会话消息", snapshot["execution"]["error"],
                          "④级错误串保留旧语义可检索子串")
            self.assertIn("全部调度兜底不可用", snapshot["execution"]["error"],
                          "④级错误串必须显式声明调度兜底全不可用（修前旧串无此声明——修前红）")
        finally:
            kernel.fetch_session_messages = original


if __name__ == "__main__":
    unittest.main(verbosity=2)
