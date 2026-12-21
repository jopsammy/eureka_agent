# -*- coding: utf-8 -*-
"""U3 控制面闸门自测脚本（Task 5 闭合判据验证：S1 主权透传档 + 五类挂载点）。

运行方式：在模块目录下执行 `python test_u3.py`（标准库 unittest，无需第三方依赖）。

验证范围（对应 Task 5 闭合判据）：
1. 透传档下所有 permission 请求 evaluate -> "allow"（无规则 / 规则全放弃）
2. 注册规则后 evaluate 按优先级返回
3. 优先级 deny > ask > allow 在求值层正确（deny+allow -> deny；ask+allow -> ask；
   deny+ask+allow -> deny）
4. 五类挂载点接口签名已定义（register_decision_rule / register_event_handler /
   set_ledger / register_validator / register_subagent_handler / register_signal_handler，
   均含说明用途与后续插入者的 docstring）
5. 权限裁决结果写入 U1（mock ledger：event_type=permission_裁决, source=规则引擎）
6. 补充：重名/缺方法注册抛 RuleRegistrationError；规则执行异常抛 EvaluationError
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
import 模块3_控制面闸门.madoka_orchestrator as mo  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402


# ---- Mock 对象 ----------------------------------------------------------------


class _FixedRule:
    """固定返回指定策略的决策规则（name 属性用于重名检测）。"""

    def __init__(self, name: str, outcome: Optional[u3.ReplyStrategy]) -> None:
        self.name = name
        self.outcome = outcome

    def decide(self, context: u3.ActionContext) -> Optional[u3.ReplyStrategy]:
        return self.outcome


class _NoDecide:
    """故意不实现 decide 的非法规则（用于类型校验测试）。"""

    def __init__(self) -> None:
        self.name = "broken"


class _ExplodingRule:
    """decide 执行时抛异常的规则（用于 EvaluationError 测试）。"""

    def __init__(self, name: str) -> None:
        self.name = name

    def decide(self, context: u3.ActionContext) -> Optional[u3.ReplyStrategy]:
        raise RuntimeError("boom")


class _MockLedger:
    """满足 Ledger 协议的 mock：记录 append 收到的全部事件。"""

    def __init__(self) -> None:
        self.events: List[dict] = []

    def append(self, event: dict) -> None:
        self.events.append(event)


def _context(**overrides: str) -> u3.ActionContext:
    """构造 ActionContext（默认对齐核 permission 三元组 + 会话上下文）。"""
    base: u3.ActionContext = {
        "agent": "test-agent",
        "action": "read",
        "resource": "test-resource",
        "message": "test-message",
        "session_id": "sess-1",
        "request_id": "req-1",
    }
    base.update(overrides)
    return base


# ---- 1. 透传档 -----------------------------------------------------------------


class TestTransparentPassThrough(unittest.TestCase):
    """闭合判据：透传档下所有 permission 请求 evaluate -> 'allow'。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_no_rule_returns_allow(self) -> None:
        for ctx in (_context(), _context(action="write", resource="public/x")):
            self.assertEqual(gate.evaluate(ctx), "allow")

    def test_all_rules_abstain_returns_allow(self) -> None:
        gate.register_decision_rule(_FixedRule("abstain-1", None))
        gate.register_decision_rule(_FixedRule("abstain-2", None))
        self.assertEqual(gate.evaluate(_context()), "allow")

    def test_allow_rule_returns_allow(self) -> None:
        gate.register_decision_rule(_FixedRule("allow-all", "allow"))
        self.assertEqual(gate.evaluate(_context()), "allow")


# ---- 2. 优先级 -----------------------------------------------------------------


class TestPriority(unittest.TestCase):
    """闭合判据：优先级 deny > ask > allow 在求值层正确。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_deny_beats_allow(self) -> None:
        gate.register_decision_rule(_FixedRule("r-allow", "allow"))
        gate.register_decision_rule(_FixedRule("r-deny", "deny"))
        self.assertEqual(gate.evaluate(_context()), "deny")

    def test_ask_beats_allow(self) -> None:
        gate.register_decision_rule(_FixedRule("r-allow", "allow"))
        gate.register_decision_rule(_FixedRule("r-ask", "ask"))
        self.assertEqual(gate.evaluate(_context()), "ask")

    def test_ask_rule_returns_ask(self) -> None:
        # S3a Task 2.3：effect=ask 命中时 evaluate 返回 ask（不降级透传 allow）
        gate.register_decision_rule(_FixedRule("r-ask-only", "ask"))
        self.assertEqual(gate.evaluate(_context()), "ask")

    def test_deny_beats_ask_and_allow(self) -> None:
        gate.register_decision_rule(_FixedRule("r-allow", "allow"))
        gate.register_decision_rule(_FixedRule("r-ask", "ask"))
        gate.register_decision_rule(_FixedRule("r-deny", "deny"))
        self.assertEqual(gate.evaluate(_context()), "deny")

    def test_same_priority_deny(self) -> None:
        gate.register_decision_rule(_FixedRule("r-deny-1", "deny"))
        gate.register_decision_rule(_FixedRule("r-deny-2", "deny"))
        self.assertEqual(gate.evaluate(_context()), "deny")


# ---- 3. 注册与异常 -------------------------------------------------------------


class TestRegistration(unittest.TestCase):
    """闭合判据：注册入表、重名抛错、类型不合法抛错、求值异常抛错。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._EVENT_HANDLERS.clear()
        gate._VALIDATORS.clear()
        gate._SUBAGENT_HANDLERS.clear()
        gate._SIGNAL_HANDLERS.clear()
        gate._LEDGER = None

    def test_duplicate_name_raises(self) -> None:
        gate.register_decision_rule(_FixedRule("dup", "allow"))
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_decision_rule(_FixedRule("dup", "deny"))

    def test_no_decide_method_raises(self) -> None:
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_decision_rule(_NoDecide())

    def test_rule_execution_error_raises_evaluation_error(self) -> None:
        gate.register_decision_rule(_ExplodingRule("boom"))
        with self.assertRaises(u3.EvaluationError):
            gate.evaluate(_context())


# ---- 4. 五类挂载点 -------------------------------------------------------------


class TestMountPoints(unittest.TestCase):
    """闭合判据：五类挂载点接口签名已定义（含 docstring 说明用途与后续插入者）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._EVENT_HANDLERS.clear()
        gate._VALIDATORS.clear()
        gate._SUBAGENT_HANDLERS.clear()
        gate._SIGNAL_HANDLERS.clear()
        gate._LEDGER = None

    def test_mount_point_signatures_exist(self) -> None:
        expected = {
            # (1) 事件投影管道挂载点（供 U2 Projector 接入）
            "register_event_handler",
            # (2) Reply 决策通道挂载点（供 U4/U5/U7 注入决策规则）
            "register_decision_rule",
            "evaluate",
            # (3) 治理事件日志挂载点（裁决落 U1）
            "set_ledger",
            # (4) 校验器注册位（供 U4 校验器插入）
            "register_validator",
            # (5) Subagent 调度位 + 信号出口（供 U5/U5'/U6 插入）
            "register_subagent_handler",
            "register_signal_handler",
        }
        for name in expected:
            self.assertTrue(callable(getattr(u3, name, None)), f"挂载点缺失：{name}")

    def test_mount_point_docstrings_present(self) -> None:
        for name in (
            "register_event_handler",
            "register_decision_rule",
            "set_ledger",
            "register_validator",
            "register_subagent_handler",
            "register_signal_handler",
        ):
            doc = getattr(gate, name).__doc__ or ""
            self.assertTrue(doc.strip(), f"挂载点缺少 docstring：{name}")

    def test_event_handler_register_and_store(self) -> None:
        class _Handler:
            def __init__(self) -> None:
                self.events: List[dict] = []

            def handle_event(self, event: dict) -> None:
                self.events.append(event)

        handler = _Handler()
        gate.register_event_handler(handler)
        self.assertIn(handler, gate._EVENT_HANDLERS)

    def test_validator_register_and_store(self) -> None:
        class _Validator:
            def validate(self, context: dict, decision: str) -> None:
                return None

        validator = _Validator()
        gate.register_validator(validator)
        self.assertIn(validator, gate._VALIDATORS)

    def test_subagent_and_signal_register_and_store(self) -> None:
        class _SubagentHandler:
            def handle_subagent(self, config: dict) -> None:
                return None

        class _SignalHandler:
            def handle_signal(self, signal: dict) -> None:
                return None

        subagent_handler = _SubagentHandler()
        signal_handler = _SignalHandler()
        gate.register_subagent_handler(subagent_handler)
        gate.register_signal_handler(signal_handler)
        self.assertIn(subagent_handler, gate._SUBAGENT_HANDLERS)
        self.assertIn(signal_handler, gate._SIGNAL_HANDLERS)

    def test_invalid_mount_point_handlers_rejected(self) -> None:
        class _Broken:
            pass

        broken = _Broken()
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_event_handler(broken)
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_validator(broken)
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_subagent_handler(broken)
        with self.assertRaises(u3.RuleRegistrationError):
            gate.register_signal_handler(broken)


# ---- 5. 裁决落 U1 ledger -------------------------------------------------------


class TestLedger(unittest.TestCase):
    """闭合判据：权限裁决结果写入 U1（event_type=permission_裁决, source=规则引擎）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_no_ledger_no_error(self) -> None:
        """未注入 ledger 时 evaluate 正常返回，不报错。"""
        self.assertEqual(gate.evaluate(_context()), "allow")

    def test_allow_decision_lands_in_ledger(self) -> None:
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        result = gate.evaluate(_context())
        self.assertEqual(result, "allow")
        self.assertEqual(len(ledger.events), 1)
        evt = ledger.events[0]
        self.assertEqual(evt["event_type"], "permission_裁决")
        self.assertEqual(evt["source"], "规则引擎")
        self.assertEqual(evt["decision"], "allow")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertTrue(evt["id"])
        self.assertTrue(evt["timestamp"])

    def test_deny_decision_lands_in_ledger(self) -> None:
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.register_decision_rule(_FixedRule("r-deny", "deny"))
        result = gate.evaluate(_context())
        self.assertEqual(result, "deny")
        self.assertEqual(len(ledger.events), 1)
        self.assertEqual(ledger.events[0]["decision"], "deny")

    def test_checkpoint_ref_from_request_id(self) -> None:
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.evaluate(_context(request_id="req-42"))
        self.assertEqual(ledger.events[0]["checkpoint_ref"], "req-42")

    def test_invalid_ledger_rejected(self) -> None:
        class _Broken:
            pass

        with self.assertRaises(u3.RuleRegistrationError):
            gate.set_ledger(_Broken())


# ---- 6. S3a Task 3：EC-7 请示闸门（E4 升级 + 结构化选项 + 人类裁决落账） ------------


class TestEc7AskGate(unittest.TestCase):
    """S3a Task 3 闭合判据：ask 触发源（E4 升级 / 声明 ask）-> 挂起 -> 结构化选项
    （2-4 选项 + 影响范围 + 风险评估）-> 人类裁决落 U1（source=人类裁决，已闭合）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    # ---- E4 升级（默认 ask 源） ------------------------------------------------

    def test_main_agent_public_write_pass_through_no_escalation(self) -> None:
        """主链路（eureka）写 public/**：透传档（无规则命中）不再升级 ask（E4 废除）。"""
        self.assertEqual(
            gate.evaluate(_context(agent="eureka", action="write", resource="public/x.json")),
            "allow",
        )

    def test_e4_upgrade_not_for_non_main_agent(self) -> None:
        """非主链路 agent 写 public/** 不升级（透传档 allow / 声明 deny 由规则决定）。"""
        self.assertEqual(
            gate.evaluate(_context(agent="some-agent", action="write", resource="public/x.json")),
            "allow",
        )

    def test_e4_upgrade_not_for_read_action(self) -> None:
        """E4 作用域仅 write/edit：读 public/** 不升级。"""
        self.assertEqual(
            gate.evaluate(_context(agent="eureka", action="read", resource="public/x.json")),
            "allow",
        )

    def test_e4_upgrade_not_for_non_public_resource(self) -> None:
        """E4 作用域仅 public/**：写 workspace/ 不升级。"""
        self.assertEqual(
            gate.evaluate(_context(agent="eureka", action="write", resource="workspace/x.json")),
            "allow",
        )

    def test_declared_ask_lands_unclosed_in_ledger(self) -> None:
        """声明 effect=ask 命中落 U1：source=规则引擎, closure_status=未闭合（ask 落账机制保留）。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.register_decision_rule(_FixedRule("r-ask", "ask"))
        result = gate.evaluate(_context(agent="eureka", action="write", resource="public/x.json"))
        self.assertEqual(result, "ask")
        self.assertEqual(len(ledger.events), 1)
        evt = ledger.events[0]
        self.assertEqual(evt["event_type"], "permission_裁决")
        self.assertEqual(evt["source"], "规则引擎")
        self.assertEqual(evt["decision"], "ask")
        self.assertEqual(evt["closure_status"], "未闭合")
        self.assertIn("EC-7 请示挂起", evt["rationale"])

    # ---- 声明 effect=ask（开放扩展位，Task 2 求值锁定） -------------------------

    def test_declared_ask_returns_ask(self) -> None:
        """声明 effect=ask 命中时 evaluate 返回 ask（不降级透传 allow）。"""
        gate.register_decision_rule(_FixedRule("r-ask", "ask"))
        self.assertEqual(gate.evaluate(_context()), "ask")

    # ---- build_ec7_options：结构化选项（2-4 选项 + 影响范围 + 风险评估） ---------

    def test_build_ec7_options_shape(self) -> None:
        """结构化选项：2-4 个选项，每项含 label/impact/risk，附 context_summary。"""
        ctx = _context(agent="eureka", action="write", resource="public/schema/x.json", request_id="req-ec7")
        question = gate.build_ec7_options(ctx)
        self.assertIsInstance(question, dict)
        options = question["options"]
        self.assertTrue(2 <= len(options) <= 4, f"选项数应在 2-4 之间，实际 {len(options)}")
        for opt in options:
            self.assertTrue(opt["label"], "选项必须含非空 label")
            self.assertTrue(opt["impact"], "选项必须含影响范围 impact")
            self.assertTrue(opt["risk"], "选项必须含风险评估 risk")
        summary = question["context_summary"]
        self.assertIn("eureka", summary)
        self.assertIn("public/schema/x.json", summary)
        self.assertIn("req-ec7", summary)
        self.assertIsNone(question["deadline_if_any"])

    def test_build_ec7_options_labels_cover_reply_three_values(self) -> None:
        """选项语义覆盖核 reply 三值：允许一次（once）/ 始终允许（always）/ 拒绝（reject）。"""
        question = gate.build_ec7_options(_context())
        labels = [opt["label"] for opt in question["options"]]
        self.assertTrue(any("允许一次" in label for label in labels))
        self.assertTrue(any("始终允许" in label for label in labels))
        self.assertTrue(any("拒绝" in label for label in labels))

    # ---- build_ec7_options 寻址字段（S4.5 T8 A3：2.0.0 新契约） -----------------

    def test_build_ec7_options_addressing_fields(self) -> None:
        """S4.5 T8 新契约（替代已删除的 test_format_ask_payload_shape——
        format_ask_payload 已随 A8 姊妹通道迁移废除，permission ask 请示统一经
        U6 question_card（source=permission_ask，request_id 寻址）投递）。
        本用例钉 Ec7Question 2.0.0 寻址字段口径：
        - question_id=None：调用方传 None，由 U6 publish 入口生成（uuid4）——
          调用方不负责生成，渲染卡与决策回传永远同键；
        - session_id 必传：取自上下文（UiSignal 层 fail-closed 拦截空值）；
        - submission_id 恒 None：permission 场景寻址由 question_card payload.request_id
          承载（防键错配）；governance 场景（madoka build_submission_question）
          submission_id 非空——source 二分形字段分工锚定。
        """
        ctx = _context(
            agent="eureka", action="write", resource="public/schema/x.json",
            request_id="req-ec7", session_id="sess-ec7",
        )
        question = gate.build_ec7_options(ctx)
        self.assertIsNone(
            question["question_id"],
            "调用方传 None：question_id 由 U6 publish 入口生成，调用方不负责",
        )
        self.assertEqual(
            question["session_id"], "sess-ec7",
            "session_id 必传（UI 归属寻址键，取自上下文）",
        )
        self.assertIsNone(
            question["submission_id"],
            "permission 场景 submission_id 恒 None（寻址由 payload.request_id 承载，防键错配）",
        )
        # governance 场景对照（source 二分形另一支）：madoka build_submission_question
        # 产出 submission_id 非空——U6 question_card 分形校验要求 governance 分支
        # submission_id 非空 / permission 分支必须为 None（u6_human_signal_gateway
        # _validate_question_card_payload）。
        gov_question = mo.build_submission_question(
            {
                "submission_type": "contract",
                "submission_id": "sub_gov_1",
                "initiator": "eureka",
                "target": "public/schema/x.json",
                "what": "契约变更演示",
                "why": "2.0.0 寻址字段断言",
                "excluded_alternatives": [],
                "contract": {"semver": "1.0.0->1.1.0", "impact": "下游适配"},
            },
            session_id="sess-ec7",
        )
        self.assertIsNone(
            gov_question["question_id"],
            "governance 场景 question_id 同样由 U6 入口生成（调用方传 None）",
        )
        self.assertEqual(gov_question["session_id"], "sess-ec7")
        self.assertEqual(
            gov_question["submission_id"], "sub_gov_1",
            "governance 场景 submission_id 非空（分形校验 required，寻址主键）",
        )

    # ---- record_human_decision：人类裁决落 U1（source=人类裁决，已闭合） ---------

    def test_human_decision_allow_lands_closed(self) -> None:
        """人类批准（allow）落 U1：source=人类裁决, closure_status=已闭合，选项 label 入 rationale。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        ctx = _context(agent="eureka", request_id="req-ec7")
        gate.record_human_decision(ctx, "allow", rationale="契约修改合理", selected_option="允许一次（仅本次）")
        self.assertEqual(len(ledger.events), 1)
        evt = ledger.events[0]
        self.assertEqual(evt["event_type"], "permission_裁决")
        self.assertEqual(evt["source"], "人类裁决")
        self.assertEqual(evt["decision"], "allow")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertIn("允许一次（仅本次）", evt["rationale"])
        self.assertIn("契约修改合理", evt["rationale"])

    def test_human_decision_deny_lands_closed(self) -> None:
        """人类拒绝（deny）落 U1：source=人类裁决, closure_status=已闭合。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.record_human_decision(_context(request_id="req-ec7"), "deny", rationale="禁止修改契约")
        evt = ledger.events[0]
        self.assertEqual(evt["source"], "人类裁决")
        self.assertEqual(evt["decision"], "deny")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertIn("禁止修改契约", evt["rationale"])

    def test_human_decision_invalid_raises(self) -> None:
        """ask 不能作为人类裁决结果（裁决必须 allow/deny）。"""
        with self.assertRaises(ValueError):
            gate.record_human_decision(_context(), "ask")

    def test_human_decision_no_ledger_no_error(self) -> None:
        """未注入 ledger 时 record_human_decision 不报错（静默跳过）。"""
        gate.record_human_decision(_context(), "allow")


# ---- 7. S3a Task 5：D3 结论路由表 + E4 复合判定 ------------------------------------


class TestD3RouteTable(unittest.TestCase):
    """2026-11-16：GN-004 不再映射为治理动作；仅保留 EC-7 人类裁决 allow/deny 路由。"""

    def test_human_allow_routes_allow_through(self) -> None:
        """EC-7 人类裁决 allow -> allow_through（观察项 2：批准放行，闭环已闭合）。"""
        self.assertEqual(gate.route_human_decision("allow"), "allow_through")

    def test_human_deny_routes_break_loop(self) -> None:
        """EC-7 人类裁决 deny -> break_loop（观察项 2：拒绝断 loop，HARD_BLOCK 语义）。"""
        self.assertEqual(gate.route_human_decision("deny"), "break_loop")

    def test_human_decision_ask_rejected(self) -> None:
        """EC-7 人类裁决仅 allow/deny 二值：ask 不是人类裁决结果（SOFT_BLOCK 无 S3a 输入源）。"""
        with self.assertRaises(ValueError) as cm:
            gate.route_human_decision("ask")
        self.assertIn("S3b", str(cm.exception))


class TestE4Composite(unittest.TestCase):
    """S3a Task 5 E4 复合判定（[V] S3A-V-E4-01 人类裁决定案）：

    作用域 = 「agent∈主链路 ∨ public/** 写声明 allow」的写入 -> 无论声明结果升级 ask；
    subagent（非主链路且非 Geass-allow）直写 public/** -> 声明 deny 直接拒绝（无升级、
    不弹卡）；透传档 allow（无规则命中）不升级（声明 allow ≠ 透传 allow）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_geass_public_write_declared_allow_no_escalation(self) -> None:
        """Geass 直写 public/（声明 allow）-> 直接 allow（写入权唯一归属 Geass，E4 废除后不升级）。"""
        gate.register_decision_rule(_FixedRule("r-geass-allow", "allow"))
        self.assertEqual(
            gate.evaluate(_context(agent="Geass", action="write", resource="public/schema/x.json")),
            "allow",
        )

    def test_subagent_public_write_declared_deny_rejected_no_card(self) -> None:
        """subagent（非主链路非 Geass）直写 public/**（声明 * deny）-> 直接 deny 不弹卡。"""
        gate.register_decision_rule(_FixedRule("r-wildcard-deny", "deny"))
        self.assertEqual(
            gate.evaluate(_context(agent="sub-x", action="write", resource="public/x.json")),
            "deny",
        )

    def test_main_agent_public_write_declared_deny_no_escalation(self) -> None:
        """主链路（eureka）写 public/**（声明 deny）-> 直接 deny（Madoka 绝对规则，E4 废除后不升级 ask）。"""
        ledger = _MockLedger()
        gate.set_ledger(ledger)
        gate.register_decision_rule(_FixedRule("r-deny", "deny"))
        self.assertEqual(
            gate.evaluate(_context(agent="eureka", action="write", resource="public/x.json")),
            "deny",
        )
        self.assertEqual(len(ledger.events), 1)
        evt = ledger.events[0]
        self.assertEqual(evt["decision"], "deny")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertIn("拒绝分类", evt["rationale"])

    def test_main_agent_public_write_declared_allow_no_escalation(self) -> None:
        """主链路（eureka）写 public/**（声明 allow）-> 保持 allow（E4 废除后不再升级 ask）。"""
        gate.register_decision_rule(_FixedRule("r-allow", "allow"))
        self.assertEqual(
            gate.evaluate(_context(agent="eureka", action="write", resource="public/x.json")),
            "allow",
        )

    def test_subagent_public_write_pass_through_not_escalated(self) -> None:
        """非主链路透传档（无规则命中）写 public/** -> allow 不升级（声明 allow ≠ 透传 allow）。"""
        self.assertEqual(
            gate.evaluate(_context(agent="some-agent", action="write", resource="public/x.json")),
            "allow",
        )

    def test_subagent_public_write_declared_ask_kept(self) -> None:
        """subagent 写 public/** 声明 ask -> ask 保持（声明层 ask 直接返回，E4 不覆盖）。"""
        gate.register_decision_rule(_FixedRule("r-ask", "ask"))
        self.assertEqual(
            gate.evaluate(_context(agent="sub-x", action="write", resource="public/x.json")),
            "ask",
        )

    def test_geass_read_public_not_escalated(self) -> None:
        """Geass read public/** -> 不升级（E4 作用域仅 write/edit）。"""
        gate.register_decision_rule(_FixedRule("r-geass-allow", "allow"))
        self.assertEqual(
            gate.evaluate(_context(agent="Geass", action="read", resource="public/x.json")),
            "allow",
        )

    def test_geass_write_workspace_not_escalated(self) -> None:
        """Geass 写 workspace/（声明 allow）-> 不升级（E4 作用域仅 public/**）。"""
        gate.register_decision_rule(_FixedRule("r-geass-allow", "allow"))
        self.assertEqual(
            gate.evaluate(_context(agent="Geass", action="write", resource="workspace/x.json")),
            "allow",
        )

    def test_geass_write_public_edit_declared_allow_no_escalation(self) -> None:
        """Geass edit public/**（声明 allow）-> 保持 allow（E4 废除后不再升级 ask）。"""
        gate.register_decision_rule(_FixedRule("r-geass-allow", "allow"))
        self.assertEqual(
            gate.evaluate(_context(agent="Geass", action="edit", resource="public/schema/x.json")),
            "allow",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
