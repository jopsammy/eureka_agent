# -*- coding: utf-8 -*-
"""E22 裁决路由字段（D12）通道A红先证·模块0 消费链四分支（编排接线集成）。

对齐 test_u0_governance_submission.py 惯例：只测编排接线（submit → resolve →
dispatch/push 真实调用链，注入 spawn_fn/send_prompt_fn/signal_gateway 观测）。

E22 四分支（D12 卡面②③④⑤）：
- ② 悬空 allow → verdict=record：仅裁决留痕（账本终态）+ 回传主线程（push 观测），
     不拉起任何 subagent（spawned 空）；
- ③ 绑定 allow → 直拉 bind_agent 治理族（spawned 观测，单值）；
- ④ 免裁决通路：skip_human_review=true → 零 question_card 投递 + 经 madoka 自动
     批准结算（事件 source=madoka）+ 回传；绑定形态免裁决 → 直接直拉；
     GN-004 型 + skip=true → 免裁决直拉 GN-004（R12 案3 补口，2026-10-11：人类设计
     意图「geass 必经裁决，homura/gn-004 可免裁决」——机制层已通，补单元覆盖）；
- ⑤ Geass 必经裁决：contract+skip=true 信封层硬拒；contract 正常上交恒投请示卡。

红形态（对旧实现 FAIL 预期，先红后绿——本文件写于实现前）：
- 旧 schema 拒 advisory 信封（submit ok=False 红）；旧 route 把 advisory allow 回落
  dispatch Homura（verdict 断言红）；旧 submit 无免裁决分支（question_cards 非空红）。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

# 注入 modules/ 到 sys.path（与 test_u0_governance_submission.py 同惯例）
_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402


class _FakeHandle:
    """spawn_subagent 返回句柄替身（只需 session_id）。"""

    def __init__(self, session_id: str) -> None:
        self.session_id = session_id


class _FakeU6Gateway:
    """U6 信号网关替身：捕获 publish 信号供断言（question_card 投递观测面）。"""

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


def _advisory_payload(**overrides) -> dict:
    base = {
        "submission_type": "advisory",
        "submission_id": "sub_adv_1",
        "initiator": "eureka",
        "target": "方向确认：是否沿勘察结论推进",
        "what": "B 路线勘察完成，请示是否继续",
        "why": "方向分叉需人类对齐，避免返工",
        "excluded_alternatives": ["不请示自行推进：否决——方向分叉不可自决"],
    }
    base.update(overrides)
    return base


def _contract_payload(**overrides) -> dict:
    base = {
        "submission_type": "contract",
        "submission_id": "sub_contract_e22",
        "initiator": "eureka",
        "target": "public/schema/demo.schema.json",
        "what": "演示契约字段",
        "why": "E22 硬约束锚",
        "excluded_alternatives": [],
        "contract": {"semver": "1.0.0->1.1.0", "impact": "演示"},
    }
    base.update(overrides)
    return base


def _gn004_payload(**overrides) -> dict:
    base = {
        "submission_type": "GN-004",
        "submission_id": "sub_gn004_skip_1",
        "initiator": "eureka",
        "target": "sandbox/r12c_gn004_target.md",
        "what": "核验 sandbox/r12c_gn004_target.md 存在性与内容逐字一致",
        "why": "R12 案3 免裁决直拉单元补口（GN-004 型 + skip 直拉）",
        "excluded_alternatives": [],
        "evidence_refs": ["sandbox/r12c_gn004_target.md"],
    }
    base.update(overrides)
    return base


class E22ConsumerAdvisoryTestCase(unittest.TestCase):
    """E22 四分支编排接线集成（注入观测，不触真实核/桥）。"""

    def setUp(self) -> None:
        self.spawned: list = []
        self.prompted: list = []  # (session_id, text, agent) —— 回传 push 观测面
        self.u6 = _FakeU6Gateway()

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
            signal_gateway=self.u6,
        )
        self.store_dir = tempfile.TemporaryDirectory()
        self.events_path = os.path.join(self.store_dir.name, "submission_events.jsonl")
        gov.reset_submission_store(self.events_path)

    def tearDown(self) -> None:
        self.store_dir.cleanup()
        gov._STATE["spawn_fn"] = None
        gov._STATE["send_prompt_fn"] = None
        gov._STATE["bus_publish_fn"] = None
        gov._STATE["signal_gateway"] = None
        gov._STATE["ready"] = False
        gov._STATE["ledger"] = None
        gov.configure(stage_id="S2", anchors_dir=gov.DEFAULT_ANCHORS_DIR, homura_mode="real")

    def _read_events(self) -> list:
        with open(self.events_path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    # ---- 判据② 悬空：仅裁决留痕 + 回传主线程 -----------------------------------

    def test_unbound_allow_records_and_pushes_back(self) -> None:
        """② 悬空 allow → verdict=record：账本终态 + 不直拉 + 回传 push 观测。"""
        r = gov.submit_governance(_advisory_payload(), session_id="sess_main")
        self.assertTrue(r["ok"], "advisory 悬空信封应受理（红：旧 enum 拒绝）")
        self.assertEqual(len(self.u6.question_cards()), 1, "悬空 advisory 仍投请示卡（裁决载体）")
        card_question = self.u6.question_cards()[0]["payload"]["question"]
        self.assertEqual(card_question.get("submission_type"), "advisory",
                         "SubmissionQuestion 超集字段 submission_type 必须透传（三类呈现数据源）")
        self.assertEqual(card_question.get("bind_agent"), "",
                         "悬空形态 bind_agent 空串透传（entryFromSignal 提取前提）")
        self.assertEqual(gov.query_submission_status("sub_adv_1")["status"], "awaiting_human")

        resolved = gov.resolve_submission_decision("sub_adv_1", "allow")
        self.assertTrue(resolved["ok"])
        self.assertEqual(resolved["verdict"], "record", "悬空批准必须是 record 留痕形态（D12②）")
        self.assertEqual(self.spawned, [], "悬空裁决留痕不得拉起任何 subagent")
        self.assertEqual(
            gov.query_submission_status("sub_adv_1")["status"],
            "execution_succeeded",
            "悬空留痕必须账本终态化（不停 decision_approved）",
        )
        self.assertTrue(
            any(sid == "sess_main" and "advisory" in text for sid, text, _ in self.prompted),
            "悬空裁决留痕必须回传主线程（push 注入发起会话）： %s" % self.prompted,
        )

    # ---- 判据③ 绑定：批准后直拉该治理族（单值） ---------------------------------

    def test_bound_allow_dispatches_bound_agent(self) -> None:
        """③ 绑定 GN-004 allow → 直拉 GN-004（spawned 观测；旧实现回落 Homura 红）。"""
        payload = _advisory_payload(advisory={"bind_agent": "GN-004"})
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertTrue(r["ok"])
        resolved = gov.resolve_submission_decision("sub_adv_1", "allow")
        self.assertEqual(resolved["verdict"], "dispatch")
        self.assertEqual(resolved["agent"], "GN-004", "批准后直拉绑定的治理族（D12③）")
        # 断言钉消费方契约（拉起目标 id），不钉 spawn config 实现细节字段全集
        # （真实链路 spawn config 含 parentID 等装配字段——见 _spawn_gn004）。
        self.assertEqual(
            [c.get("id") for c in self.spawned], ["GN-004"], "单值绑定直拉观测"
        )

    # ---- 判据④ 免裁决通路：统一经 madoka 但跳过人类裁决 -------------------------

    def test_advisory_skip_flag_bypasses_human(self) -> None:
        """④ advisory+skip=true：零 question_card 投递 + madoka 自动批准 + 回传。"""
        payload = _advisory_payload(skip_human_review=True)
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertTrue(r["ok"], "免裁决形态应受理并直接结算")
        self.assertEqual(self.u6.question_cards(), [], "免裁决通路不得投递请示卡（跳过人类）")
        self.assertEqual(
            gov.query_submission_status("sub_adv_1")["status"],
            "execution_succeeded",
            "悬空免裁决：受理即留痕终态（无人工环节）",
        )
        approved = [e for e in self._read_events() if e["event_type"] == "human_approved"]
        self.assertEqual(len(approved), 1)
        self.assertEqual(approved[0]["source"], "madoka", "免裁决批准事件 source=madoka（可审计）")
        self.assertTrue(
            any(sid == "sess_main" for sid, _, _ in self.prompted),
            "免裁决结算必须回传主线程： %s" % self.prompted,
        )

    def test_bound_skip_flag_dispatches_without_human(self) -> None:
        """④ 绑定+免裁决：零请示卡 + 直接直拉绑定族（效率通路完整形态）。"""
        payload = _advisory_payload(advisory={"bind_agent": "GN-004"}, skip_human_review=True)
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertTrue(r["ok"])
        self.assertEqual(self.u6.question_cards(), [], "免裁决绑定不得投请示卡")
        self.assertEqual(
            [c.get("id") for c in self.spawned], ["GN-004"], "免裁决绑定直接直拉观测"
        )

    # ---- 判据④（R12 案3 补口）GN-004 型免裁决直拉：零请示卡 + madoka 批准 + 直拉 ----

    def test_gn004_skip_flag_dispatches_without_human(self) -> None:
        """④ GN-004 型+skip=true：零请示卡 + madoka 自动批准 + 免裁决直拉 GN-004。

        R12 案3 补口（2026-10-11，红先证两跑制）：RED = 反事实断言（旧语义
        「GN-004 必须批准」期望形态）；GREEN = 正向断言（零请示卡 + 直拉观测 +
        账本 human_approved source=madoka）。
        """
        payload = _gn004_payload(skip_human_review=True)
        r = gov.submit_governance(payload, session_id="sess_main")
        self.assertTrue(r["ok"], "GN-004+skip 免裁决形态应受理并直接结算")
        # GREEN 正向断言（红先证两跑制第二跑；RED 反事实证据见
        # test_reports/f21/r12/c/A_red_run.txt：0!=1 / ['GN-004']!=[] 两断言可红）。
        self.assertEqual(self.u6.question_cards(), [], "免裁决通路不得投递请示卡（跳过人类）")
        self.assertEqual(r.get("verdict"), "dispatch", "GN-004+skip 必须直拉（非留痕收口）")
        self.assertEqual(r.get("agent"), "GN-004", "免裁决直拉目标 = GN-004 型对应治理族")
        self.assertEqual([c.get("id") for c in self.spawned], ["GN-004"], "免裁决 GN-004 直拉观测")
        self.assertEqual(self.prompted[0][2], "GN-004",
                         "GN-004 指令必须显式 agent=GN-004（Case6-04 教训）")
        events = self._read_events()
        approved = [e for e in events if e["event_type"] == "human_approved"]
        self.assertEqual(len(approved), 1, "账本必须恰有一次 human_approved（自动批准）")
        self.assertEqual(approved[0]["source"], "madoka", "免裁决批准事件 source=madoka（可审计）")
        self.assertIn("GN-004 观察入口", str(approved[0]["payload"].get("rationale") or ""),
                      "rationale 必须标记 GN-004 观察入口（无授权语义）")
        self.assertEqual(
            [e["event_type"] for e in events],
            ["accepted", "question_asked", "human_approved", "dispatch_started", "execution_started"],
            "六段链前五段（终态由测试显式驱动，观察器被 mock 注入短路）",
        )
        dispatch = [e for e in events if e["event_type"] == "dispatch_started"][0]
        self.assertEqual(dispatch["payload"]["agent"], "GN-004", "dispatch_started 直拉目标")
        self.assertEqual(
            gov.query_submission_status("sub_gn004_skip_1")["status"],
            "executing",
            "免裁决直拉后事务进入 executing（无人类环节）",
        )

    # ---- 判据⑤ Geass 必经裁决硬约束 ---------------------------------------------

    def test_contract_skip_flag_hard_rejected(self) -> None:
        """⑤ contract+skip=true → 信封层硬拒绝（不得进入受理流程）。"""
        r = gov.submit_governance(_contract_payload(skip_human_review=True), session_id="sess_main")
        self.assertFalse(r["ok"], "contract 型免裁决必须在信封校验被拒（D12⑤）")
        self.assertEqual(self.u6.question_cards(), [], "被拒信封不得投递任何请示卡")

    def test_contract_normal_still_asks(self) -> None:
        """⑤ contract 正常上交恒投请示卡（必经裁决，零劣化锚）。"""
        r = gov.submit_governance(_contract_payload(), session_id="sess_main")
        self.assertTrue(r["ok"])
        self.assertEqual(len(self.u6.question_cards()), 1, "contract 必经人类裁决")


if __name__ == "__main__":
    unittest.main()
