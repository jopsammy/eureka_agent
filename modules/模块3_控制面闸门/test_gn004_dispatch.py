# -*- coding: utf-8 -*-
"""S3b Task 4：Madoka 编排层第三类（GN-004 独立验证）分流单测。

覆盖 Madoka 纯逻辑（本模块禁止跨模块导入，不测实际调度）：
- validate_submission 接受第三类上交（submission_type=GN-004）；
- build_submission_question 对 GN-004 直接抛 ValueError（2026-11-16：无授权语义，
  不产生人类批准请示；消息中性命名，无"审查"/"review"）；
- route_submission_decision 第三类 dispatch 分支（allow → agent=GN-004）。

六段链（dispatch_started/execution_started/execution_succeeded）由模块0
u0_governance_consumer 实际调度执行，见模块0 test_u0_governance_submission.py。
"""

from __future__ import annotations

import unittest

from 模块3_控制面闸门 import madoka_orchestrator as mo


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


class TestGn004Validate(unittest.TestCase):
    def test_gn004_valid(self) -> None:
        self.assertEqual(mo.validate_submission(_gn004_payload()), [])

    def test_gn004_missing_core_fields(self) -> None:
        p = _gn004_payload(what="", why="")
        errs = mo.validate_submission(p)
        self.assertTrue(any("non-empty" in e for e in errs))


class TestGn004BuildQuestion(unittest.TestCase):
    """2026-11-16：GN-004 是独立观察/反馈、无授权语义 → 不产生人类批准请示卡。

    三项分别保留原意图：消息须含 GN-004（身份）、信息回传语义（无实质写入）、
    且中性命名（不含"审查"/"review"）。
    """

    def test_gn004_question_mentions_gn004(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            mo.build_submission_question(_gn004_payload())
        self.assertIn("GN-004", str(ctx.exception))

    def test_gn004_question_impact_is_information_return(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            mo.build_submission_question(_gn004_payload())
        message = str(ctx.exception)
        self.assertTrue(
            any(
                token in message
                for token in ("独立观察/反馈", "不承担授权语义", "不产生人类批准请示")
            ),
            message,
        )

    def test_gn004_question_neutral_naming(self) -> None:
        with self.assertRaises(ValueError) as ctx:
            mo.build_submission_question(_gn004_payload())
        message = str(ctx.exception)
        self.assertNotIn("审查", message)
        self.assertNotIn("review", message)


class TestGn004Route(unittest.TestCase):
    def test_gn004_allow_dispatches_gn004(self) -> None:
        r = mo.route_submission_decision(_gn004_payload(), "allow")
        self.assertEqual(r["verdict"], "dispatch")
        self.assertEqual(r["agent"], "GN-004")

    def test_gn004_deny_soft_reject(self) -> None:
        r = mo.route_submission_decision(_gn004_payload(), "deny", "意图未对齐")
        self.assertEqual(r["verdict"], "reject")
        self.assertEqual(r["reason"], "意图未对齐")


if __name__ == "__main__":
    unittest.main()
