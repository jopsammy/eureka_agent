# -*- coding: utf-8 -*-
"""Madoka 编排层单测（S3a 治理上交 Tool：信封校验 + question 组装 + 双拒绝分流）。"""

from __future__ import annotations

import unittest

from 模块3_控制面闸门 import madoka_orchestrator as mo


def _contract_payload(**overrides) -> dict:
    base = {
        "submission_type": "contract",
        "submission_id": "sub_1",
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
        "submission_id": "sub_2",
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


class TestValidateSubmission(unittest.TestCase):
    def test_contract_valid(self) -> None:
        self.assertEqual(mo.validate_submission(_contract_payload()), [])

    def test_anchor_valid(self) -> None:
        self.assertEqual(mo.validate_submission(_anchor_payload()), [])

    def test_missing_classified_payload(self) -> None:
        # contract 型缺 contract payload -> 报错
        p = _contract_payload()
        p.pop("contract")
        self.assertTrue(any("required property" in e for e in mo.validate_submission(p)))

    def test_missing_core_fields(self) -> None:
        # 缺 what/why -> 报错（核心必填不可推导）
        p = _contract_payload(what="", why="")
        errs = mo.validate_submission(p)
        self.assertTrue(any("non-empty" in e for e in errs))

    def test_invalid_semver(self) -> None:
        p = _contract_payload()
        p["contract"]["semver"] = "not-a-version"
        self.assertTrue(any("semver" in e for e in mo.validate_submission(p)))

    def test_invalid_handover_status(self) -> None:
        p = _anchor_payload()
        p["anchor"]["handover_status"] = "进行中"  # 非三值枚举
        self.assertTrue(any("handover_status" in e for e in mo.validate_submission(p)))

    def test_non_dict_rejected(self) -> None:
        self.assertTrue(len(mo.validate_submission("not a dict")) > 0)

    def test_anchor_payload_path_absolute_rejected(self) -> None:
        # Case 6 回归：anchor target 填绝对物理路径 -> 校验拒绝，错误信息指明应填 checkpoint_ref
        p = _anchor_payload(target=r"D:\eureka_agent\.anchors\case6_anchor_test_20260820-01.json")
        errs = mo.validate_submission(p)
        self.assertTrue(any("target" in e and "checkpoint_ref" in e for e in errs), errs)

    def test_anchor_payload_relative_path_rejected(self) -> None:
        p = _anchor_payload(target=".anchors/S2_步1.json")
        errs = mo.validate_submission(p)
        self.assertTrue(any("target" in e and "checkpoint_ref" in e for e in errs), errs)

    def test_anchor_payload_json_filename_rejected(self) -> None:
        p = _anchor_payload(target="S3a_Case6_anchor.json")
        errs = mo.validate_submission(p)
        self.assertTrue(any("target" in e and "checkpoint_ref" in e for e in errs), errs)

    def test_anchor_payload_path_traversal_rejected(self) -> None:
        p = _anchor_payload(target="../override.json")
        errs = mo.validate_submission(p)
        self.assertTrue(any("target" in e and "checkpoint_ref" in e for e in errs), errs)

    def test_anchor_payload_checkpoint_ref_accepted(self) -> None:
        # S2 遗留/逻辑 ref（带冒号）仍合法
        p = _anchor_payload(target="S2:步1")
        self.assertEqual(mo.validate_submission(p), [])

    def test_contract_target_path_still_valid(self) -> None:
        # contract 的 target 本就是路径，不受 anchor 校验影响
        p = _contract_payload(target="public/schema/governance_event_log/governance_event_log.schema.json")
        self.assertEqual(mo.validate_submission(p), [])

    def test_anchor_payload_wait_false_allowed(self) -> None:
        # wait=false 是 Cherry 人类交互主路径，不应被拒绝
        p = _anchor_payload(target="S3a:Debug:submit-entry-01", wait=False)
        self.assertEqual(mo.validate_submission(p), [])


class TestBuildSubmissionQuestion(unittest.TestCase):
    def test_two_options(self) -> None:
        q = mo.build_submission_question(_contract_payload())
        self.assertEqual(len(q["options"]), 2)
        self.assertIn("批准", q["options"][0]["label"])
        self.assertIn("拒绝", q["options"][1]["label"])

    def test_context_summary_contains_what_why(self) -> None:
        q = mo.build_submission_question(_contract_payload())
        self.assertIn("把 $id 改为 test", q["context_summary"])
        self.assertIn("验收契约变更链路", q["context_summary"])

    def test_contract_question_mentions_geass(self) -> None:
        q = mo.build_submission_question(_contract_payload())
        self.assertIn("Geass", q["options"][0]["label"])

    def test_anchor_question_mentions_homura(self) -> None:
        q = mo.build_submission_question(_anchor_payload())
        self.assertIn("Homura", q["options"][0]["label"])


class TestRouteSubmissionDecision(unittest.TestCase):
    def test_contract_allow_dispatches_geass(self) -> None:
        r = mo.route_submission_decision(_contract_payload(), "allow")
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Geass")

    def test_anchor_allow_dispatches_homura(self) -> None:
        r = mo.route_submission_decision(_anchor_payload(), "allow")
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "Homura")

    def test_deny_soft_reject_with_reason(self) -> None:
        r = mo.route_submission_decision(_contract_payload(), "deny", "没对齐意图")
        self.assertEqual(r["verdict"], "reject")
        self.assertEqual(r["reason"], "没对齐意图")

    def test_deny_without_reason_defaults(self) -> None:
        r = mo.route_submission_decision(_contract_payload(), "deny")
        self.assertEqual(r["verdict"], "reject")
        self.assertIn("未对齐", r["reason"])


if __name__ == "__main__":
    unittest.main()
