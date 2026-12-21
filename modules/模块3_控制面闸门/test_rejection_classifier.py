# -*- coding: utf-8 -*-
"""U3 A5 拒绝理由分类 + 反馈路由自测脚本（Task 4 闭合判据验证）。

运行方式：在模块目录下执行 `python -m pytest test_rejection_classifier.py -q`
（或随模块3 全套一起运行）。

验证范围（对应 Task 4 闭合判据）：
1. 至少两种拒绝类别反馈语义可区分：机械约束 deny 反馈 ≠ 治理性拒绝 deny 反馈
   （文本内容可区分——类别标签 + 语义短语不同；绝不含 "unknown errors"）
2. 理由落 U1 rationale 含独占裁决分类归属：Homura 独占裁决与 Geass 独占裁决
   在 rationale 中可区分来源（拒绝源标签不同）
3. 分类注册扩展用例：新增拒绝源仅 register_rejection_source 登记一条（不改
   evaluate/匹配代码）-> 新拒绝源分类查询与反馈组装正确
4. 统一 deny reply 通道（deny_with_classification）：反馈文本 + U1 落账
   （event_type=permission_裁决, source=规则引擎, decision=deny）
5. evaluate() deny 分类落账集成（A3 声明层 deny -> rationale 带分类标签）+
   record_human_decision deny 分类标注（EC-7 人类裁决）
6. 登记校验：source_key 重复 / 缺字段 / 类别未定义 / "unknown errors" 无语义
   模板 -> ValueError
"""

import os
import sys
import unittest
from typing import List, Optional

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门 as u3  # noqa: E402
import 模块3_控制面闸门.rejection_classifier as rc  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402


# ---- Mock 对象 ----------------------------------------------------------------


class _MockLedger:
    """满足 Ledger 协议的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.events: List[dict] = []

    def append(self, event: dict) -> None:
        self.events.append(event)


def _context(**overrides: str) -> u3.ActionContext:
    """构造 ActionContext（默认对齐核 permission 三元组 + 会话上下文）。"""
    base: u3.ActionContext = {
        "agent": "some-agent",
        "action": "write",
        "resource": "public/config_template/x.json",
        "message": "a5-test",
        "session_id": "sess-a5",
        "request_id": "req-a5",
    }
    base.update(overrides)
    return base


def _reset_registry() -> None:
    """测试隔离：还原登记表到初始六条源、清空注册表与 ledger。

    登记表初始内容为模块定义的 REJECTION_SOURCES 快照（测试中新增的登记
    条目不残留到其他用例）。
    """
    rc.REJECTION_SOURCES[:] = [
        dict(s, match=s.get("match")) for s in _INITIAL_SOURCES
    ]
    gate._RULE_REGISTRY.clear()
    gate._LEDGER = None


# 初始登记表快照（import 时捕获，供测试隔离还原）
_INITIAL_SOURCES: List[dict] = [
    dict(s, match=s.get("match")) for s in rc.REJECTION_SOURCES
]


# ---- 1. 分类登记表结构（四类六源，F-4 补齐） -------------------------------------


class TestRegistryStructure(unittest.TestCase):
    """闭合判据：分类登记表覆盖四类拒绝源（含 Homura/Geass 独占裁决）。"""

    def setUp(self) -> None:
        _reset_registry()

    def test_four_categories_defined(self) -> None:
        """四类拒绝类别齐全：机械约束/OS 权限/外部约束/治理性拒绝。"""
        labels = {c["label"] for c in rc.REJECTION_CATEGORIES.values()}
        self.assertTrue({"机械约束", "OS 权限", "外部约束", "治理性拒绝"} <= labels)

    def test_six_sources_registered(self) -> None:
        """登记表覆盖六条拒绝源（四类 + 治理性拒绝三个子源）。"""
        keys = {s["source_key"] for s in rc.REJECTION_SOURCES}
        self.assertEqual(
            keys,
            {
                "mechanical:tool_internal",
                "os:filesystem_permission",
                "a3:resource_boundary",
                "governance:ec7_human",
                "governance:homura_exclusive",
                "governance:geass_exclusive",
            },
        )

    def test_kernel_carriers_aligned_with_section52(self) -> None:
        """内核载体对齐六稿 §5.2 补注：机械/OS=ToolFailure；外部约束=
        CorrectedError.feedback；独占裁决=BlockedError。"""
        by_key = {s["source_key"]: s["kernel_carrier"] for s in rc.REJECTION_SOURCES}
        self.assertEqual(by_key["mechanical:tool_internal"], "ToolFailure")
        self.assertEqual(by_key["os:filesystem_permission"], "ToolFailure")
        self.assertEqual(by_key["a3:resource_boundary"], "CorrectedError.feedback")
        self.assertEqual(by_key["governance:ec7_human"], "CorrectedError.feedback")
        self.assertEqual(by_key["governance:homura_exclusive"], "BlockedError")
        self.assertEqual(by_key["governance:geass_exclusive"], "BlockedError")


# ---- 2. 两类反馈语义可区分（机械约束 vs 治理性拒绝） ------------------------------


class TestFeedbackSemantics(unittest.TestCase):
    """闭合判据：至少两种拒绝类别反馈语义可区分（文本内容可断言差异）。"""

    def setUp(self) -> None:
        _reset_registry()

    def test_mechanical_vs_governance_feedback_distinguishable(self) -> None:
        """机械约束 deny 反馈 ≠ 治理性拒绝 deny 反馈（类别标签 + 语义短语不同）。"""
        mechanical = rc.build_rejection_feedback(
            "mechanical:tool_internal", reason="input schema mismatch"
        )
        governance = rc.build_rejection_feedback(
            "governance:ec7_human", reason="人类裁决拒绝"
        )
        self.assertIn("机械约束", mechanical)
        self.assertIn("input schema mismatch", mechanical)
        self.assertIn("治理性拒绝", governance)
        self.assertIn("EC-7 人类裁决", governance)
        # 语义短语不同：机械约束=泛化失败；治理性拒绝=停止等待，不再继续尝试
        self.assertIn("泛化失败", rc.classify_rejection("mechanical:tool_internal")["feedback_semantics"])
        self.assertIn("停止等待", rc.classify_rejection("governance:ec7_human")["feedback_semantics"])
        self.assertNotEqual(mechanical, governance)

    def test_no_unknown_errors_in_any_feedback(self) -> None:
        """红线 4：登记表全部反馈模板不含 "unknown errors" 类无语义文本。"""
        for source in rc.REJECTION_SOURCES:
            feedback = rc.build_rejection_feedback(source["source_key"], reason="r")
            lowered = feedback.lower()
            self.assertNotIn("unknown errors", lowered)
            self.assertNotIn("unknown error", lowered)

    def test_external_a3_feedback_carries_reason_and_resources(self) -> None:
        """外部约束（A3）反馈带理由继续判断：受保护资源 + 资源清单（Case 2 口径）。"""
        feedback = rc.build_rejection_feedback(
            "a3:resource_boundary",
            resources=["public/schema/x.json", "public/interface_stub/y.pyi"],
        )
        self.assertIn("治理边界拒绝", feedback)
        self.assertIn("受保护资源", feedback)
        self.assertIn("public/schema/x.json", feedback)
        self.assertIn("public/interface_stub/y.pyi", feedback)


# ---- 3. 独占裁决分类归属（U1 rationale 可区分 Homura/Geass） ---------------------


class TestExclusiveArbitration(unittest.TestCase):
    """闭合判据：Homura/Geass 独占裁决在 U1 rationale 中可区分来源。"""

    def setUp(self) -> None:
        _reset_registry()

    def _last_rationale(self, ledger: _MockLedger) -> str:
        return ledger.events[-1]["rationale"]

    def test_homura_vs_geass_rationale_distinguishable(self) -> None:
        """deny_with_classification：Homura 与 Geass 独占裁决 rationale 来源可区分。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)

        gate.deny_with_classification(
            _context(agent="other-agent", resource=".anchors/S2_step1.json"),
            "governance:homura_exclusive",
            reason="状态锚点写入权唯一归属 Homura",
        )
        gate.deny_with_classification(
            _context(agent="other-agent", resource="public/schema/x.json"),
            "governance:geass_exclusive",
            reason="public 契约写入权唯一归属 Geass",
        )
        homura_evt = ledger.events[0]
        geass_evt = ledger.events[1]
        for evt in (homura_evt, geass_evt):
            self.assertEqual(evt["event_type"], "permission_裁决")
            self.assertEqual(evt["source"], "规则引擎")
            self.assertEqual(evt["decision"], "deny")
            self.assertEqual(evt["closure_status"], "已闭合")
        self.assertIn("拒绝分类=治理性拒绝", homura_evt["rationale"])
        self.assertIn("Homura 独占裁决", homura_evt["rationale"])
        self.assertNotIn("Geass", homura_evt["rationale"])
        self.assertIn("拒绝分类=治理性拒绝", geass_evt["rationale"])
        self.assertIn("Geass 独占裁决", geass_evt["rationale"])
        self.assertNotIn("Homura", geass_evt["rationale"])
        self.assertNotEqual(homura_evt["rationale"], geass_evt["rationale"])

    def test_classify_denied_context_a3_fallback(self) -> None:
        """自动归类兜底（spec Case 3）：subagent 直写 public/.anchors、bash run
        拦截等外部约束统一归 a3:resource_boundary（反馈语义"带理由继续判断"）；
        独占裁决拥有者自身（Geass 写 public / Homura 写 .anchors）不判独占。"""
        self.assertEqual(
            rc.classify_denied_context(
                _context(agent="sub-agent", resource="public/schema/x.json")
            ),
            "a3:resource_boundary",
        )
        self.assertEqual(
            rc.classify_denied_context(
                _context(agent="sub-agent", resource=".anchors/S2_step1.json")
            ),
            "a3:resource_boundary",
        )
        self.assertEqual(
            rc.classify_denied_context(
                _context(action="run", resource="rm -rf public/schema/x.json")
            ),
            "a3:resource_boundary",
        )
        self.assertEqual(
            rc.classify_denied_context(_context(agent="Geass", resource="public/x")),
            "a3:resource_boundary",
        )
        self.assertEqual(
            rc.classify_denied_context(
                _context(agent="Homura", resource=".anchors/x")
            ),
            "a3:resource_boundary",
        )


# ---- 4. 分类注册扩展用例（新增拒绝源只登记分类，不改匹配代码） ----------------------


class TestRegistryExtension(unittest.TestCase):
    """闭合判据：新增拒绝源仅追加分类登记即生效（不改 evaluate/匹配代码）。"""

    def setUp(self) -> None:
        _reset_registry()

    def test_register_new_source_with_match(self) -> None:
        """新增带 match 谓词的拒绝源：登记后自动归类命中 + 反馈组装正确。"""
        rc.register_rejection_source(
            {
                "source_key": "s3b:gn004_review_block",
                "category": "governance",
                "kernel_carrier": "BlockedError",
                "source_label": "GN-004 审查阻断（S3b 预留）",
                "feedback_template": "该操作被治理性拒绝（GN-004 审查阻断）：{reason}；已停止等待",
                "match": lambda ctx: str(ctx.get("agent") or "") == "GN-004"
                and str(ctx.get("action") or "") == "write",
            }
        )
        # 自动归类（沿用既有 classify_denied_context 扫描，未改匹配代码）
        self.assertEqual(
            rc.classify_denied_context(
                _context(agent="GN-004", action="write", resource="public/x.json")
            ),
            "s3b:gn004_review_block",
        )
        # 反馈组装（沿用既有 build_rejection_feedback，未改组装代码）
        feedback = rc.build_rejection_feedback(
            "s3b:gn004_review_block", reason="审查结论 HARD_BLOCK"
        )
        self.assertIn("GN-004 审查阻断", feedback)
        self.assertIn("已停止等待", feedback)
        self.assertIn("HARD_BLOCK", feedback)
        # 既有六条源不受影响（2026-08-14 反馈模板：A3 硬拒绝「不能直接写，要走上交机制」）
        self.assertEqual(
            rc.build_rejection_feedback("a3:resource_boundary", resources=["public/x"]),
            "该操作被治理边界拒绝（你不能直接写受保护资源）：public/x；请通过治理上交（governance_submit）机制发起契约变更/锚点写入，经人类裁决后由治理代理执行",
        )

    def test_register_new_source_without_match(self) -> None:
        """新增显式调用的拒绝源（无 match）：分类查询 + 描述标注可用。"""
        rc.register_rejection_source(
            {
                "source_key": "governance:future_arbitrator",
                "category": "governance",
                "kernel_carrier": "DeclinedError",
                "source_label": "未来裁决源（扩展位）",
                "feedback_template": "该操作被治理性拒绝（{source_label} 裁决）：{reason}；已停止等待",
            }
        )
        info = rc.classify_rejection("governance:future_arbitrator")
        self.assertEqual(info["category_label"], "治理性拒绝")
        self.assertEqual(info["kernel_carrier"], "DeclinedError")
        desc = rc.describe_classification("governance:future_arbitrator")
        self.assertIn("治理性拒绝", desc)
        self.assertIn("未来裁决源", desc)

    def test_register_validation(self) -> None:
        """登记校验：重复/缺字段/类别未定义/无语义模板 -> ValueError。"""
        valid = {
            "source_key": "x:new_source",
            "category": "external_a3",
            "kernel_carrier": "CorrectedError.feedback",
            "source_label": "新拒绝源",
            "feedback_template": "该操作被治理边界拒绝（新拒绝源）：{resources}",
        }
        rc.register_rejection_source(valid)
        with self.assertRaises(ValueError):
            rc.register_rejection_source(dict(valid))  # source_key 重复
        with self.assertRaises(ValueError):
            rc.register_rejection_source({k: v for k, v in valid.items() if k != "category"})
        with self.assertRaises(ValueError):
            rc.register_rejection_source(dict(valid, category="unknown_category"))
        with self.assertRaises(ValueError):
            rc.register_rejection_source(
                dict(valid, feedback_template="unknown errors occurred")
            )
        with self.assertRaises(ValueError):
            rc.register_rejection_source("not-a-dict")


# ---- 5. 统一 deny reply 通道（deny_with_classification）U1 落账 ------------------


class TestDenyWithClassification(unittest.TestCase):
    """闭合判据：统一 deny reply 通道组装反馈文本 + 分类落 U1 rationale。"""

    def setUp(self) -> None:
        _reset_registry()

    def test_deny_with_classification_returns_feedback_and_lands_u1(self) -> None:
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        ctx = _context(agent="sub-agent", resource="public/schema/x.json")
        feedback = gate.deny_with_classification(
            ctx, "governance:geass_exclusive", reason="非 Geass 不可写 public"
        )
        # 反馈文本：带治理语义 + 独占裁决归属
        self.assertIn("治理性拒绝", feedback)
        self.assertIn("Geass 独占裁决", feedback)
        self.assertIn("非 Geass 不可写 public", feedback)
        # U1 落账：分类标注 + 理由 + 资源
        self.assertEqual(len(ledger.events), 1)
        evt = ledger.events[0]
        self.assertEqual(evt["event_type"], "permission_裁决")
        self.assertEqual(evt["source"], "规则引擎")
        self.assertEqual(evt["decision"], "deny")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertIn("拒绝分类=治理性拒绝", evt["rationale"])
        self.assertIn("Geass 独占裁决", evt["rationale"])
        self.assertIn("非 Geass 不可写 public", evt["rationale"])
        self.assertIn("public/schema/x.json", evt["rationale"])
        self.assertEqual(evt["checkpoint_ref"], "req-a5")

    def test_deny_with_classification_unknown_source_raises(self) -> None:
        """未登记 source_key -> ValueError（不落账）。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        with self.assertRaises(ValueError):
            gate.deny_with_classification(_context(), "no:such_source")
        self.assertEqual(ledger.events, [])

    def test_deny_with_classification_no_ledger_no_error(self) -> None:
        """未注入 ledger 时仍返回反馈文本（不报错）。"""
        feedback = gate.deny_with_classification(
            _context(), "a3:resource_boundary", resources=["public/x"]
        )
        self.assertIn("治理边界拒绝", feedback)


# ---- 6. evaluate() deny 分类落账 + record_human_decision 分类标注集成 -------------


class TestDenyClassificationIntegration(unittest.TestCase):
    """闭合判据：A3 声明层 deny 经 evaluate 落账带分类标签；EC-7 人类裁决 deny
    带治理性拒绝标注（spec Case 3：两类 rationale 分类可区分）。"""

    def setUp(self) -> None:
        _reset_registry()
        from 模块3_控制面闸门 import a3_declaration as a3

        a3.install_default_declarations()

    def test_evaluate_a3_deny_rationale_carries_classification(self) -> None:
        """A3 声明 deny（sub-agent 写 public）-> rationale 含"外部约束"分类。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        result = gate.evaluate(_context(agent="sub-agent", resource="public/schema/x.json"))
        self.assertEqual(result, "deny")
        evt = ledger.events[-1]
        self.assertEqual(evt["decision"], "deny")
        self.assertIn("拒绝分类=外部约束", evt["rationale"])
        self.assertIn("A3 资源边界声明 deny", evt["rationale"])

    def test_evaluate_deny_rationale_carries_external_a3(self) -> None:
        """evaluate 自动归类（spec Case 3）：subagent 写 public/.anchors 的
        deny 落账 rationale 均含"外部约束（A3）"分类——反馈语义"带理由继续判断"。
        独占裁决归属经显式通道（deny_with_classification + source_key）落账，
        见 TestExclusiveArbitration。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.evaluate(_context(agent="sub-agent", resource="public/schema/x.json"))
        gate.evaluate(_context(agent="other-agent", resource=".anchors/S2_step1.json"))
        for evt in ledger.events:
            self.assertEqual(evt["decision"], "deny")
            self.assertIn("拒绝分类=外部约束", evt["rationale"])
            self.assertIn("A3 资源边界声明 deny", evt["rationale"])

    def test_a3_vs_ec7_human_rationale_distinguishable(self) -> None:
        """spec Case 3：A3 外部约束 deny 与 EC-7 人类裁决 deny 的 rationale 可区分。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.evaluate(_context(agent="sub-agent", resource="public/schema/x.json"))
        gate.record_human_decision(
            _context(agent="eureka", resource="public/schema/x.json"),
            "deny",
            rationale="人类禁止修改契约",
        )
        a3_rationale = ledger.events[0]["rationale"]
        human_rationale = ledger.events[1]["rationale"]
        self.assertIn("拒绝分类=外部约束", a3_rationale)
        self.assertIn("拒绝分类=治理性拒绝", human_rationale)
        self.assertIn("EC-7 人类裁决", human_rationale)
        self.assertIn("人类禁止修改契约", human_rationale)
        self.assertNotEqual(a3_rationale, human_rationale)

    def test_evaluate_allow_rationale_unchanged(self) -> None:
        """allow 落账不追加分类标注（既有格式不变）。

        S3a Task 5（S3A-V-E4-01）：Geass 写 public 声明 allow 已被 E4 升级为 ask
        （Case 5 弹卡），故本用例改用 Geass 读 public（声明 allow、非 write/edit，
        E4 不升级）验证 allow 落账格式。
        """
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.evaluate(_context(agent="Geass", action="read", resource="public/schema/x.json"))
        self.assertEqual(ledger.events[-1]["decision"], "allow")
        self.assertNotIn("拒绝分类", ledger.events[-1]["rationale"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
