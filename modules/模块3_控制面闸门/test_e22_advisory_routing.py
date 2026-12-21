# -*- coding: utf-8 -*-
"""E22 裁决路由字段（D12）通道A红先证·模块3 面：契约校验 + Madoka 路由 + 账本终态。

D12 卡面（ledger/33 §九.2，人类 2026-09-28 裁决）：
- ①载体 = submission_type 新增「无绑定」取值 advisory（契约 MINOR 2.1.0，add-only）；
- ②悬空 = 仅裁决留痕 + 回传主线程（route → verdict=record，不拉起任何 subagent）；
- ③绑定（单值）= 批准后直拉该治理族 subagent（advisory.bind_agent ∈ 三族枚举）；
- ④免裁决通路 = 统一经 madoka 但跳过人类裁决（skip_human_review 标志）；
- ⑤contract（Geass）保留「必经裁决」硬约束（schema 层 then:false 钉死）。

红形态（对旧实现的 FAIL 预期，先红后绿——本文件写于实现前）：
- 契约：advisory 信封合法 —— 旧 enum 不含 advisory → validate_submission 返回非空（红）；
       contract+skip_human_review 应拒 —— 旧 schema 无该字段约束（红）；
- 路由：advisory 悬空 allow → verdict=record —— 旧实现回落 dispatch Homura（红）；
       is_human_review_required 不存在（AttributeError 红）；
- 账本：finalize_record / record_finalized 迁移不存在（AttributeError/KeyError 红）；
       decide 无 actor 参数（TypeError 红）。
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest

_PACKAGE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.madoka_orchestrator as mo  # noqa: E402
from 模块3_控制面闸门.submission_store import (  # noqa: E402
    SubmissionStore,
    SubmissionStoreError,
)


def _advisory_payload(**overrides) -> dict:
    """E22 advisory 信封（悬空形态基准；绑定/免裁决经 overrides 注入）。"""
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


class TestE22ContractValidation(unittest.TestCase):
    """判据①（advisory 取值）+ ④⑤（skip_human_review 合法域）——schema 层钉定。"""

    def test_advisory_unbound_envelope_valid(self) -> None:
        """② 悬空形态：无 advisory payload 的 advisory 信封合法（旧 enum 红）。"""
        errors = mo.validate_submission(_advisory_payload())
        self.assertEqual(errors, [], "advisory 悬空信封应通过契约校验： %s" % errors)

    def test_advisory_bound_envelope_valid(self) -> None:
        """③ 绑定形态：advisory.bind_agent 单值（三族枚举）合法。"""
        errors = mo.validate_submission(_advisory_payload(advisory={"bind_agent": "GN-004"}))
        self.assertEqual(errors, [], "advisory 绑定信封应通过契约校验： %s" % errors)

    def test_advisory_bind_agent_invalid_rejected(self) -> None:
        """③ 单值硬校验：bind_agent 不在三族枚举 → 失败关闭拒绝。"""
        errors = mo.validate_submission(_advisory_payload(advisory={"bind_agent": "Madoka"}))
        self.assertTrue(errors, "非法治理族 bind_agent 必须被 schema 拒绝（失败关闭）")

    def test_contract_with_skip_flag_rejected(self) -> None:
        """⑤ Geass 必经裁决硬约束：contract + skip_human_review=true → schema 拒绝。"""
        errors = mo.validate_submission(_contract_payload(skip_human_review=True))
        self.assertTrue(
            any("skip_human_review" in e for e in errors),
            "contract 型携带免裁决标志必须在信封层被拒（D12⑤），实际: %s" % errors,
        )

    def test_advisory_with_skip_flag_valid(self) -> None:
        """④ 免裁决通路：advisory + skip_human_review=true 合法（经 madoka 跳过人类）。"""
        errors = mo.validate_submission(_advisory_payload(skip_human_review=True))
        self.assertEqual(errors, [], "advisory 免裁决形态应合法： %s" % errors)

    def test_legacy_envelopes_unchanged(self) -> None:
        """add-only 兼容锚：既有 contract/anchor/GN-004 信封（不带新字段）校验行为不变。"""
        anchor = {
            "submission_type": "anchor",
            "submission_id": "sub_anchor_e22",
            "initiator": "eureka",
            "target": "S2:步1",
            "what": "锚点",
            "why": "E22 兼容",
            "excluded_alternatives": [],
            "anchor": {
                "handover_status": "已闭合",
                "next_steps": "继续",
                "closure_criteria": {"file_exists": [], "tests_passed": [], "review_records": []},
                "evidence_refs": [],
            },
        }
        gn004 = {
            "submission_type": "GN-004",
            "submission_id": "sub_gn004_e22",
            "initiator": "eureka",
            "target": "sandbox/x.txt",
            "what": "验证",
            "why": "E22 兼容",
            "excluded_alternatives": [],
            "evidence_refs": ["sandbox/x.txt"],
        }
        for name, payload in (("contract", _contract_payload()), ("anchor", anchor), ("GN-004", gn004)):
            self.assertEqual(mo.validate_submission(payload), [], "%s 旧形态必须零劣化" % name)


class TestE22MadokaRouting(unittest.TestCase):
    """判据②③④⑤——Madoka 路由分支与免裁决判定。"""

    def test_route_advisory_unbound_allow_records(self) -> None:
        """② 悬空 allow → verdict=record（仅裁决留痕，不拉起）——旧实现回落 dispatch（红）。"""
        result = mo.route_submission_decision(_advisory_payload(), "allow")
        self.assertEqual(result.get("verdict"), "record", "advisory 悬空批准必须是 record 留痕形态")
        self.assertNotIn("agent", result, "record 不得携带直拉目标（无 subagent 拉起）")

    def test_route_advisory_bound_allow_dispatches_bound_agent(self) -> None:
        """③ 绑定 allow → 直拉 bind_agent 指定的治理族（单值）。"""
        payload = _advisory_payload(advisory={"bind_agent": "GN-004"})
        result = mo.route_submission_decision(payload, "allow")
        self.assertEqual(result.get("verdict"), "dispatch")
        self.assertEqual(result.get("agent"), "GN-004", "批准后直拉绑定的治理族（D12③ 单值）")

    def test_route_advisory_deny_rejects(self) -> None:
        """advisory deny → 软拒绝回传（与既有型同权）。"""
        result = mo.route_submission_decision(_advisory_payload(), "deny", "方向不对")
        self.assertEqual(result.get("verdict"), "reject")
        self.assertEqual(result.get("reason"), "方向不对")

    def test_human_review_required_contract_always(self) -> None:
        """⑤ Geass 必经裁决硬约束：contract 恒 True——携带免裁决标志也不例外（红：函数不存在）。"""
        self.assertTrue(mo.is_human_review_required(_contract_payload()))
        self.assertTrue(
            mo.is_human_review_required(_contract_payload(skip_human_review=True)),
            "contract+skip=true 必须仍必经裁决（schema 已拒，判定层双保险）",
        )

    def test_human_review_required_flag_semantics(self) -> None:
        """④ 免裁决判定：非 contract 型 = 未声明 skip_human_review=true 即必经。"""
        self.assertTrue(mo.is_human_review_required(_advisory_payload()), "缺省必经人类裁决")
        self.assertFalse(
            mo.is_human_review_required(_advisory_payload(skip_human_review=True)),
            "advisory+skip=true → 免裁决通路（统一经 madoka，跳过人类）",
        )

    def test_madness_contract_is_preauthorized(self) -> None:
        """2026-11-07 人类 Q1 裁决：疯狂档合约免人类裁决（预授权），其他档位不变。"""
        payload = {
            "submission_type": "contract",
            "submission_id": "sub_contract_madness",
            "initiator": "eureka",
            "target": "public/schema/governance_event_log/governance_event_log.schema.json",
            "what": "改 $id",
            "why": "验证疯狂档预授权",
            "excluded_alternatives": ["直接改 public（否决：违反治理边界）"],
            "contract": {"semver": "1.0.0->1.1.0", "impact": "下游适配"},
        }
        self.assertIs(
            mo.is_human_review_required(payload, mode_name=mo.MADNESS_MODE_NAME), False
        )
        self.assertIs(mo.is_human_review_required(payload, mode_name="指挥档"), True)
        self.assertIs(mo.is_human_review_required(payload), True)  # 向后兼容
        self.assertEqual(
            mo.validate_submission(
                {**payload, "skip_human_review": True}, mode_name=mo.MADNESS_MODE_NAME
            ),
            [],
        )
        self.assertNotEqual(
            mo.validate_submission(
                {**payload, "skip_human_review": True}, mode_name="指挥档"
            ),
            [],
        )

    @unittest.skipUnless(os.environ.get("F26_RED_FIRST") == "1", "红先证反事实")
    def test_red_first_madness_contract_still_requires_human(self) -> None:
        """红先证反事实：旧口径「contract 恒必经裁决」在疯狂档下必须红（期望 AssertionError）。"""
        payload = {
            "submission_type": "contract",
            "submission_id": "sub_contract_madness_red",
            "initiator": "eureka",
            "target": "public/schema/governance_event_log/governance_event_log.schema.json",
            "what": "改 $id",
            "why": "红先证反事实",
            "excluded_alternatives": ["直接改 public（否决：违反治理边界）"],
            "contract": {"semver": "1.0.0->1.1.0", "impact": "下游适配"},
        }
        assert (
            mo.is_human_review_required(payload, mode_name=mo.MADNESS_MODE_NAME) is True
        )

    def test_build_question_advisory_forms(self) -> None:
        """⑥ 呈现面数据源：advisory 两形态选项文案 + bind_agent 超集字段（渲染层消费）。"""
        unbound = mo.build_submission_question(_advisory_payload(), session_id="sess_e22")
        self.assertEqual(unbound["submission_type"], "advisory")
        self.assertIn("留痕", unbound["options"][0]["label"], "悬空批准选项必须言明仅留痕（不误导人类）")
        self.assertEqual(unbound.get("bind_agent") or "", "", "悬空 bind_agent 为空串")
        bound = mo.build_submission_question(
            _advisory_payload(advisory={"bind_agent": "Homura"}), session_id="sess_e22"
        )
        self.assertEqual(bound.get("bind_agent"), "Homura", "绑定形态透传 bind_agent 超集字段")
        self.assertIn("Homura", bound["options"][0]["label"], "绑定批准选项言明直拉目标")


class TestE22StoreRecordFinalized(unittest.TestCase):
    """判据② 账本面：record_finalized 终态路径（防 decision_approved 无出口悬挂）。"""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.events_path = os.path.join(self._tmp.name, "submission_events.jsonl")
        self.store = SubmissionStore(self.events_path)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _read_events(self) -> list:
        with open(self.events_path, encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def test_advisory_unbound_chain_reaches_terminal(self) -> None:
        """② 全链：submit→ask→decide(allow)→finalize_record → execution_succeeded（第二证据源=JSONL）。"""
        payload = _advisory_payload()
        self.store.submit(payload, session_id="sess_e22", wait=False)
        self.store.ask_question("sub_adv_1")
        self.store.decide("sub_adv_1", "allow")
        snapshot = self.store.finalize_record("sub_adv_1", "advisory 悬空：裁决留痕收口")
        self.assertEqual(snapshot["status"], "execution_succeeded", "悬空留痕必须终态化（不得停 decision_approved）")
        types = [e["event_type"] for e in self._read_events()]
        self.assertIn("record_finalized", types, "终态经 record_finalized 事件（可审计区分执行成功）")

    def test_finalize_record_rejects_non_advisory(self) -> None:
        """失败关闭守卫：contract 型走 record 终态 → 拒绝（防「批准即完成」洗白假闭合）。"""
        payload = _contract_payload()
        self.store.submit(payload, session_id="sess_e22", wait=False)
        self.store.ask_question("sub_contract_e22")
        self.store.decide("sub_contract_e22", "allow")
        with self.assertRaises(SubmissionStoreError):
            self.store.finalize_record("sub_contract_e22", "越权尝试")

    def test_decide_actor_parameter(self) -> None:
        """④ 留痕区分：decide actor 缺省 human；免裁决通路传 madoka（事件 source 可审计）。"""
        payload = _advisory_payload()
        self.store.submit(payload, session_id="sess_e22", wait=False)
        self.store.ask_question("sub_adv_1")
        self.store.decide("sub_adv_1", "allow", actor="madoka")
        approved = [e for e in self._read_events() if e["event_type"] == "human_approved"]
        self.assertEqual(len(approved), 1)
        self.assertEqual(approved[0]["source"], "madoka", "免裁决批准的事件 source 必须可区分（非 human）")


if __name__ == "__main__":
    unittest.main()
