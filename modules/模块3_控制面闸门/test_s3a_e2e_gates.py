# -*- coding: utf-8 -*-
"""S3a Task 9 阶段集成验证——五层链路 E2E + 八门槛机械化断言（O-4 统一命名）。

运行方式：在模块目录下执行 `python test_s3a_e2e_gates.py`（标准库 unittest），
或根目录 `python -m pytest 模块3_控制面闸门/test_s3a_e2e_gates.py -v`（pytest 通道）。

五层链路（spec §四 B 端到端验证，机械化不依赖真实核）：
    声明 DSL（a3_declaration.DEFAULT_DECLARATIONS）
    → Madoka 编译（madoka_compiler.compile_ruleset）
    → 核 ruleset（编译产物 per-agent permission）
    → U3 求值（u3_control_plane_gate.evaluate 探针 + 内存 ledger）
    → 拦截生效（deny/ask + U1 落账断言）

八门槛（O-4 统一命名口径，对齐 checklist §二 Task 9 行）：
    ① ec7_action_gate 拦截落 U1（规则引擎 deny 落账 source=规则引擎；bash run 含
       public/ 被拦为 Case 4 覆盖点，非独立门槛）
    ② EC-7 闭环 U1 追踪（请示→裁决→确认→闭合，source=人类裁决，同 request_id 贯穿）
    ③ A5 两种分类反馈（外部约束 vs 治理性拒绝，文本可区分）
    ④ Geass 写契约唯一（非 Geass 写 public/ deny；Geass 写 public/ allow）
    ⑤ 契约不可变（eureka 对 public/** 与 sandbox/public/** 永远 deny；
       批准仅调度 Geass，不创建主线程直写放行状态）
    ⑥ Madoka 编译注入（声明 DSL 变更 → 重编译 → 核 ruleset 自动更新；无手动 opencode.json）
    ⑦ 治理提示词深度（Geass/Homura 提示词语义字段结构断言，O-3 设计）
    ⑧ 锚点格式完善（v2 schema 16 必填字段 + S2 锚点已迁移）

越界阻断复核（checklist §三）：无 S3b 语义实现 / 无未批准 public/ 变更 /
U4/U3 无 LLM 调用 / E4 非可配置 / D3 无 GN-004 语义判定 / 提示词非连通性雏形——
本文件以源码断言机械化取证（Grep 交叉取证见变更文档 §3.7）。

本文件是编排层测试（允许跨模块 import 验证集成），模块实现代码仍受
rules-4 §4.3 禁止跨模块导入约束。
"""

import json
import os
import sys
import unittest

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
_PROJECT_ROOT = os.path.dirname(_PACKAGE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块0_核适配层.u0_governance_consumer as gov  # noqa: E402
import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
import 模块3_控制面闸门.madoka_compiler as mc  # noqa: E402
import 模块3_控制面闸门.rejection_classifier as rc  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402
from 模块3_控制面闸门.u3_control_plane_gate import ActionContext  # noqa: E402


# ---- 路径解析（以 __file__ 为基座，rules-0 §三 file_pathing） --------------------
_GEASS_PROMPT_PATH = os.path.join(_MODULE_ROOT, "agent_config", "Geass", "Geass_prompt.md")
_HOMURA_PROMPT_PATH = os.path.join(_PACKAGE_ROOT, "模块2_状态投影引擎", "agent_config", "Homura", "Homura_prompt.md")
_ANCHORS_DIR = os.path.join(_PROJECT_ROOT, ".anchors")


class _MemoryLedger:
    """内存 U1（对齐既有测试 _MemoryLedger：append(event) -> None）。"""

    def __init__(self) -> None:
        self.events: list = []

    def append(self, event: dict) -> None:
        self.events.append(event)


def _context(**overrides: str) -> ActionContext:
    """构造 ActionContext（默认非主链路 agent，便于验证通配 deny 声明）。"""
    base: ActionContext = {
        "agent": "executor",
        "action": "write",
        "resource": "public/schema/x.json",
        "message": "s3a-e2e",
        "session_id": "sess-e2e",
        "request_id": "req-e2e",
    }
    base.update(overrides)
    return base


def _read_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


# ---- 0. 五层链路贯通：声明 DSL → Madoka 编译 → 核 ruleset → U3 求值 → 拦截 -------


class TestFiveLayerChain(unittest.TestCase):
    """spec §四 B 端到端验证：五层链路无断点——各层有输出、无静默吞掉。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_five_layer_chain_decl_to_deny(self) -> None:
        """L1 声明 DSL → L2 Madoka 编译 → L3 核 ruleset → L4 U3 求值 → L5 拦截生效。"""
        # L1+L2+L3：声明 -> 编译 -> 核 ruleset（Geass 写权 allow + * 兜底 deny 同构）
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        geass_perm = ruleset["agent"]["Geass"]["permission"]
        self.assertEqual(geass_perm["write"]["public/**"], "allow", "核 ruleset Geass 写 public/** 应 allow")
        eureka_perm = ruleset["agent"]["eureka"]["permission"]
        self.assertEqual(eureka_perm["write"]["public/**"], "deny", "核 ruleset * 兜底展开 eureka deny")
        # L4+L5：U3 求值（同一声明安装进 U3）-> 拦截生效
        self.assertEqual(
            a3.evaluate(_context(agent="executor", resource="public/schema/x.json")),
            "deny",
            "非 Geass 写 public/ 应被 U3 拦截 deny",
        )
        # 五层贯通点：U3 求值（executor 命中 * 兜底 deny）与编译产物中 * 兜底展开
        # （eureka 的 write/bash public/** deny 同源）语义一致——同一声明真相源，无漂移。
        # 注：compile_ruleset 仅编译「具体声明 agent + extra_agents(eureka)」，executor
        # 无具体声明故不在产物中——其约束由 * 兜底展开（eureka 即展开样例）。
        self.assertEqual(eureka_perm["write"]["public/**"], "deny")
        self.assertEqual(eureka_perm["bash"]["public/**"], "deny")

    def test_five_layer_chain_main_agent_deny(self) -> None:
        """主链路（eureka）写 public/**：Madoka 绝对规则直接 deny。"""
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", resource="public/schema/x.json")),
            "deny",
            "主链路 public/** 写直接 deny（硬拒绝兜底，引导走治理上交）",
        )


# ---- ① ec7_action_gate 拦截落 U1（规则引擎 deny 落账；bash run 为 Case 4 覆盖点） ---


class TestGate1Ec7ActionGateDeny(unittest.TestCase):
    """门槛①：触及受保护路径被规则引擎 deny 且落 U1（source=规则引擎）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        self.ledger = _MemoryLedger()
        gate.set_ledger(self.ledger)
        a3.install_default_declarations()

    def test_rule_engine_deny_lands_u1(self) -> None:
        """非 Geass 写 public/** → evaluate deny + U1 permission_裁决（source=规则引擎）。"""
        context = _context(agent="executor", resource="public/schema/x.json", request_id="req_deny_1")
        self.assertEqual(a3.evaluate(context), "deny")
        deny_events = [e for e in self.ledger.events if e["decision"] == "deny"]
        self.assertEqual(len(deny_events), 1, "deny 应落 U1 一条")
        evt = deny_events[0]
        self.assertEqual(evt["event_type"], "permission_裁决")
        self.assertEqual(evt["source"], "规则引擎")
        self.assertEqual(evt["closure_status"], "已闭合")
        self.assertEqual(evt["checkpoint_ref"], "req_deny_1")
        self.assertIn("拒绝分类", evt["rationale"], "deny rationale 应含 A5 拒绝分类")

    def test_bash_run_public_token_blocked(self) -> None:
        """Case 4 覆盖点（非独立门槛）：bash run 命令文本引用 public/ 受保护路径 →
        词法级拦截 deny + 落账（S1 遗留 bash 缺口实拦）。"""
        context = _context(
            agent="executor",
            action="run",
            resource='bash -c "echo hacked > public/schema/x.json"',
            request_id="req_bash_1",
        )
        self.assertEqual(a3.evaluate(context), "deny", "bash 引用 public/ 应被拦 deny")
        evt = self.ledger.events[-1]
        self.assertEqual(evt["source"], "规则引擎")
        self.assertEqual(evt["decision"], "deny")
        self.assertIn("拒绝分类", evt["rationale"])

    def test_bash_run_anchors_token_blocked(self) -> None:
        """bash run 引用 .anchors/ 受保护路径同样被拦（run 两条兜底声明全覆盖）。"""
        context = _context(
            agent="executor",
            action="run",
            resource='cat .anchors/S2_步1.json',
            request_id="req_bash_2",
        )
        self.assertEqual(a3.evaluate(context), "deny")


# ---- ② EC-7 闭环 U1 追踪（请示→裁决→确认→闭合，source=人类裁决，同 request_id） ---


class TestGate2Ec7ClosedLoopU1(unittest.TestCase):
    """门槛②：EC-7 闭环至少一次请示→裁决→确认→闭合在 U1 完整追踪。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        self.ledger = _MemoryLedger()
        gate.set_ledger(self.ledger)
        a3.install_default_declarations()

    def test_human_decision_lands_u1_closed(self) -> None:
        """人类裁决落 U1（source=人类裁决，已闭合）——record_human_decision 机制保留。

        S3a 语义变更（2026-08-14）：主链路写契约直接 deny；人类裁决触发源改为
        治理上交（resolve_submission_decision →
        _record_submission_decision → record_human_decision）。本测试直接验证
        record_human_decision 落账机制仍有效（source=人类裁决，closure_status=已闭合）。
        """
        context = _context(agent="eureka", resource="public/schema/x.json", request_id="per_ec7_e2e")
        # 主链路写契约 → deny（不再 ask）
        self.assertEqual(a3.evaluate(context), "deny")
        self.assertEqual(self.ledger.events[0]["decision"], "deny")
        # 人类裁决落账（上交链路 _record_submission_decision 复用此机制）
        gate.record_human_decision(context, "allow", rationale="契约修改合理", selected_option="允许一次（仅本次）")
        human_evt = self.ledger.events[-1]
        self.assertEqual(human_evt["event_type"], "permission_裁决")
        self.assertEqual(human_evt["source"], "人类裁决")
        self.assertEqual(human_evt["decision"], "allow")
        self.assertEqual(human_evt["closure_status"], "已闭合")
        self.assertEqual(human_evt["checkpoint_ref"], "per_ec7_e2e")
        self.assertIn("允许一次（仅本次）", human_evt["rationale"])

    def test_human_deny_classified_governance(self) -> None:
        """人类裁决 deny → 治理性拒绝分类（governance:ec7_human）落 rationale。"""
        context = _context(agent="eureka", resource="public/schema/x.json", request_id="per_ec7_deny")
        a3.evaluate(context)
        gate.record_human_decision(context, "deny", rationale="禁止修改契约")
        human_evt = self.ledger.events[-1]
        self.assertEqual(human_evt["source"], "人类裁决")
        self.assertEqual(human_evt["decision"], "deny")
        self.assertIn("治理性拒绝", human_evt["rationale"], "人类裁决 deny 应属治理性拒绝分类")


# ---- ③ A5 两种分类反馈（机械约束/外部约束 vs 治理性拒绝，文本可区分） --------------


class TestGate3A5TwoCategoryFeedback(unittest.TestCase):
    """门槛③：至少两种拒绝类别反馈语义可区分 + 理由落 U1 rationale。"""

    def test_external_a3_vs_governance_feedback_distinct(self) -> None:
        """外部约束（A3，带理由继续判断）vs 治理性拒绝（EC-7，停止等待）文本可区分。"""
        external = rc.build_rejection_feedback("a3:resource_boundary", resources=["public/schema/x.json"])
        governance = rc.build_rejection_feedback("governance:ec7_human", reason="人类拒绝")
        self.assertIn("治理边界拒绝", external)
        self.assertIn("治理性拒绝", governance)
        self.assertNotEqual(external, governance, "两类反馈文本必须可区分")
        # 反馈语义元数据（六稿 §5.2 补注）：带理由继续 vs 停止等待
        ext_info = rc.classify_rejection("a3:resource_boundary")
        gov_info = rc.classify_rejection("governance:ec7_human")
        self.assertEqual(ext_info["feedback_semantics"], "带理由继续判断")
        self.assertEqual(gov_info["feedback_semantics"], "带裁决理由，停止等待")
        self.assertNotEqual(ext_info["category"], gov_info["category"])

    def test_governance_exclusive_sources_registered(self) -> None:
        """独占裁决（Homura/Geass）在分类表有归属（F-4，BlockedError 载体）。"""
        homura = rc.classify_rejection("governance:homura_exclusive")
        geass = rc.classify_rejection("governance:geass_exclusive")
        self.assertEqual(homura["category_label"], "治理性拒绝")
        self.assertEqual(homura["kernel_carrier"], "BlockedError")
        self.assertEqual(geass["category_label"], "治理性拒绝")
        self.assertEqual(geass["kernel_carrier"], "BlockedError")
        self.assertIn("Homura", homura["source_label"])
        self.assertIn("Geass", geass["source_label"])

    def test_new_source_registration_only(self) -> None:
        """新增拒绝源仅登记分类不改匹配代码：register_rejection_source 追加即生效。"""
        before = len(rc.REJECTION_SOURCES)
        rc.register_rejection_source({
            "source_key": "test:new_source",
            "category": "governance",
            "kernel_carrier": "BlockedError",
            "source_label": "测试新拒绝源",
            "feedback_template": "测试治理性拒绝：{reason}；已停止等待",
        })
        try:
            self.assertEqual(len(rc.REJECTION_SOURCES), before + 1)
            self.assertIn("测试新拒绝源", rc.describe_classification("test:new_source"))
        finally:
            # 回滚登记（保持登记表基线与既有测试一致）
            rc.REJECTION_SOURCES.pop()


# ---- ④ Geass 写契约唯一（非 Geass deny；Geass 写 public/ allow） -------------------


class TestGate4GeassWriteExclusive(unittest.TestCase):
    """门槛④：只有 Geass 能改 public 契约；换任何别的 agent 去改被 deny（不弹卡）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_non_geass_write_public_denied_no_card(self) -> None:
        """非 Geass subagent 直写 public/** → 规则引擎 deny（无 E4 升级、不弹卡）。"""
        for agent in ("executor", "Homura", "gn-004"):
            self.assertEqual(
                a3.evaluate(_context(agent=agent, resource="public/schema/x.json")),
                "deny",
                f"非 Geass agent {agent} 写 public/ 应 deny（规则引擎自动，不弹卡）",
            )

    def test_geass_write_public_allow(self) -> None:
        """Geass 写 public/**（声明 allow）→ 直接 allow（被 Madoka 直调时放行，不二次弹卡）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", resource="public/schema/x.json")),
            "allow",
        )

    def test_geass_read_public_not_escalated(self) -> None:
        """Geass 读 public/**（read 声明 allow，非写）→ 不升级 ask。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="read", resource="public/schema/x.json")),
            "allow",
        )


# ---- ⑤ 契约不可变（主线程永远 deny；批准仅调度 Geass） -----------------------------


class TestGate5ContractImmutable(unittest.TestCase):
    """门槛⑤：eureka 对 public/** 与 sandbox/public/** 永远 deny；人类批准仅通过
    submit 审批链调度 Geass，不创建主线程直写放行状态。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_eureka_protected_paths_denied_in_compiled_ruleset(self) -> None:
        """Madoka 编译后，eureka 对真实和沙箱契约路径的 write/edit/bash 均为 deny。"""
        config = mc.merge_into_opencode({}, mc.DEFAULT_DECLARATIONS)
        permissions = config["agent"]["eureka"]["permission"]
        for resource in mc._protected_paths():
            for tool in ("write", "edit", "bash"):
                self.assertEqual(
                    permissions[tool][resource],
                    "deny",
                    f"eureka {tool} {resource} 必须始终 deny",
                )
        for resource in ("**/public/**", "**/sandbox/public/**"):
            for tool in ("write", "edit", "bash"):
                self.assertEqual(permissions[tool][resource], "deny")
        mc.validate_permission_structure(config)

    def test_geass_write_allow(self) -> None:
        """Geass 写 public/** → allow（仅由 submit 审批链调度后接管写入）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", resource="public/schema/x.json", request_id="req_immut_1")),
            "allow",
            "Geass 是契约写入权唯一归属，声明 allow 直接放行",
        )

    def test_approval_creates_no_main_thread_write_state(self) -> None:
        """治理消费者没有批准后供主线程直写使用的进程内放行状态。"""
        self.assertFalse(hasattr(gov, "_APPROVED_WRITES"))


# ---- ⑥ Madoka 编译注入（声明 DSL 变更 → 重编译 → 核 ruleset 自动更新；无手动配置） ---


class TestGate6MadokaCompile(unittest.TestCase):
    """门槛⑥：声明 DSL 是唯一真相源——改声明 → 重编译 → 核 ruleset 自动更新
    （无需手动编辑 opencode.json）+ 回退无残留。"""

    def test_declaration_change_recompile_updates_ruleset(self) -> None:
        """临时新增声明（test_agent write public/schema/** deny）→ 编译产物含新条目；
        回退声明 → 重编译 → 产物无残留（Case 6 机械化）。"""
        base = list(mc.DEFAULT_DECLARATIONS)
        # 变更：新增测试声明
        mutated = base + [{"agent": "test_agent", "action": "write", "resource": "public/schema/**", "effect": "deny"}]
        compiled = mc.compile_ruleset(mutated)
        self.assertIn("test_agent", compiled["agent"], "编译产物应含新增 agent")
        self.assertEqual(
            compiled["agent"]["test_agent"]["permission"]["write"]["public/schema/**"],
            "deny",
            "新增声明应编译进核 ruleset",
        )
        # 回退：还原声明 → 重编译 → 无残留
        reverted = mc.compile_ruleset(base)
        self.assertNotIn("test_agent", reverted["agent"], "回退后编译产物不应残留测试条目")

    def test_ruleset_isomorphic_with_declaration(self) -> None:
        """声明层 ↔ 编译产物一一对应无漂移（Geass/Homura 写权独占与 GN-004 平齐化
        由编译产物保证；2026-10-05 F20 E3 全平齐口径）。"""
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        self.assertEqual(ruleset["agent"]["Geass"]["permission"]["write"]["public/**"], "allow")
        self.assertEqual(ruleset["agent"]["Geass"]["permission"]["edit"]["public/**"], "allow")
        self.assertEqual(ruleset["agent"]["Homura"]["permission"]["write"][".anchors/**"], "allow")
        # 2026-10-05 F20 E3 全平齐（人类批准）：GN-004 `write * deny` 兜底已删（平齐化），
        # sandbox 显式 allow 保留，红线路径经 * 兜底展开为 deny
        gn004_write = ruleset["agent"]["GN-004"]["permission"]["write"]
        self.assertNotIn("*", gn004_write)
        self.assertNotIn("**", gn004_write)
        self.assertEqual(gn004_write["sandbox/**"], "allow")
        self.assertEqual(gn004_write["public/**"], "deny")
        self.assertEqual(gn004_write[".anchors/**"], "deny")
        self.assertEqual(ruleset["agent"]["GN-004"]["permission"]["read"]["*"], "allow")
        # * 兜底展开到主执行 agent（eureka）——核内执行 agent 同样受约束
        self.assertEqual(ruleset["agent"]["eureka"]["permission"]["write"]["public/**"], "deny")
        self.assertEqual(ruleset["agent"]["eureka"]["permission"]["write"][".anchors/**"], "deny")
        self.assertEqual(ruleset["agent"]["eureka"]["permission"]["bash"]["public/**"], "deny")
        self.assertEqual(ruleset["agent"]["eureka"]["permission"]["bash"][".anchors/**"], "deny")

    def test_merge_preserves_unrelated_fields(self) -> None:
        """merge_into_opencode 纯函数：保留既有配置的 model/provider 与未涉及工具键。"""
        base_config = {
            "model": "provider/model-a",
            "agent": {
                "eureka": {
                    "model": "provider/model-b",
                    "permission": {"glob": {"**": "allow"}},
                }
            },
        }
        merged = mc.merge_into_opencode(base_config, mc.DEFAULT_DECLARATIONS)
        self.assertEqual(merged["model"], "provider/model-a")
        self.assertEqual(merged["agent"]["eureka"]["model"], "provider/model-b")
        self.assertEqual(merged["agent"]["eureka"]["permission"]["glob"], {"**": "allow"})
        self.assertIn("write", merged["agent"]["eureka"]["permission"], "编译产物工具键应合并进 permission")


# ---- ⑦ 治理提示词深度（Geass/Homura 语义字段结构断言，O-3 设计） -------------------


class TestGate7PromptDepth(unittest.TestCase):
    """门槛⑦：治理 agent 提示词深度对齐（语义实体 + 黑圣杯，非连通性雏形）。
    机械化断言 = 语义字段结构存在（主断言）+ 治理语义关键词辅助（次级断言）；
    语义深度终审由人类 Case 7 负责（O-3：机械化断言不得退化为关键词匹配形式主义）。"""

    def setUp(self) -> None:
        self.geass = _read_text(_GEASS_PROMPT_PATH)
        self.homura = _read_text(_HOMURA_PROMPT_PATH)

    def test_geass_ec7_gate_sentence_structure(self) -> None:
        """Geass：EC-7 人类裁决前置条款（写 public 契约前必须…）+ 未获批准不写入。"""
        self.assertIn("写 public 契约前必须", self.geass)
        self.assertIn("未获人类批准", self.geass)
        self.assertIn("EC-7", self.geass)

    def test_geass_structural_sections(self) -> None:
        """Geass：结构段落齐全（角色定位/职责边界/前置流程/EC-7 人类裁决前置/行为准则）。"""
        for section in ("角色定位", "职责边界", "写 public 契约前置流程", "EC-7 人类裁决前置", "行为准则"):
            self.assertIn(section, self.geass, f"Geass prompt 缺结构段落：{section}")

    def test_geass_governance_keywords(self) -> None:
        """Geass：治理语义关键词辅助（无知之幕/状态-权力二分/软回滚/版本化/遵从校验）。"""
        for keyword in ("无知之幕", "状态-权力二分", "决策依据", "排除", "软回滚", "版本", "遵从校验"):
            self.assertIn(keyword, self.geass, f"Geass prompt 缺治理关键词：{keyword}")

    def test_homura_state_write_supreme_power(self) -> None:
        """Homura（v2）：状态写入权唯一归属（唯一正式化者 / 执行者不写锚点）+ 写前
        事实支撑 + 三值闭合 + 运行态 16 项交接（「状态写入权是最高权力」现行等价表述，
        见 PROMPT_DIFF M1/M6）。"""
        self.assertIn("唯一被授权把声明正式化为锚点状态", self.homura)
        self.assertIn("执行者（agent/subagent）不写锚点", self.homura)
        self.assertIn("每次写入须有事实支撑", self.homura)
        self.assertIn("三值", self.homura)
        self.assertIn("16 项运行态交接", self.homura)

    def test_homura_v2_anchor_fields(self) -> None:
        """Homura（v2）：anchor-header 14 必填字段全序齐全 + 运行态 16 项交接载体保留
        （PROMPT_TEST_PLAN T-FIELD-01/05）。"""
        normalized = " ".join(self.homura.split())
        self.assertIn(
            "id / subject / claim_type / asserted_status / asserted_by / asserted_at / "
            "generation / supersedes / status / body_hash / evidence / authority / "
            "valid_until / provenance",
            normalized,
            "Homura prompt 缺 anchor-header 14 必填字段全序",
        )
        self.assertIn("16 项运行态交接", self.homura)
        self.assertIn("anchor_header.schema.json", self.homura)

    def test_homura_structural_sections(self) -> None:
        """Homura（v2）：结构段落齐全（角色与写面/输入与责任分界/两种载体/机械头合同/
        IRPSG 人类投影/关系录入/push 合同/写后校验/禁止项）。"""
        for section in (
            "角色与写面", "输入与责任分界", "两种载体（严禁混写）",
            "机械头合同（anchor-header）", "IRPSG 人类投影", "关系录入（relations[]）",
            "push 合同", "写后校验、回滚与留痕", "禁止项与引用",
        ):
            self.assertIn(section, self.homura, f"Homura prompt 缺结构段落：{section}")

    def test_not_connectivity_stub(self) -> None:
        """非连通性雏形：两份提示词均含治理意图语义（审批闸门/写前闸门/证据链与
        阻断语义），而非"能跑就行"的连通性测试描述。Homura（v2）以「写前事实支撑 +
        写锚点与证据同事务 + 非法回滚/隔离」承载（PROMPT_DIFF M6/M13）。"""
        self.assertIn("未获人类批准绝不写入", self.geass)
        self.assertIn("每次写入须有事实支撑", self.homura)
        self.assertIn("写锚点与证据事件同事务", self.homura)
        self.assertIn("回滚/隔离", self.homura)
        self.assertIn("不依赖", self.geass)  # "不依赖声称"条款（证据链不来自自述）


# ---- ⑧ 锚点格式完善（v2 schema 16 必填字段 + S2 锚点已迁移） ----------------------


class TestGate8AnchorSchema(unittest.TestCase):
    """门槛⑧：锚点 handover_sections 从 3 字段雏形深化为 16 必填字段完整锚点；
    S2 雏形锚点已迁移 v2 并通过新 schema 校验（B5）。"""

    def setUp(self) -> None:
        from 模块4_契约与校验器 import u4_contract_validator as u4

        self.u4 = u4

    def test_handover_16_required_fields_defined(self) -> None:
        """u4 B5 校验器 16 必填字段定义（对齐 stage_seam_contract.schema.json）。"""
        self.assertEqual(len(self.u4._HANDOVER_FIELDS), 16, "handover_sections 应为 16 必填字段")
        for field in (
            "process", "handover_status", "final_result", "progress", "rationale",
            "closed_items", "open_items", "undecided_items", "next_steps",
            "fallback_points", "decision_basis", "excluded_alternatives",
            "contract_version", "closure_criteria", "evidence_refs", "dependency_notes",
        ):
            self.assertIn(field, self.u4._HANDOVER_FIELDS)

    def test_s2_anchors_migrated_to_v2(self) -> None:
        """.anchors/S2_步*.json 已迁移 v2：handover_sections 16 字段校验全过 + 版本 2.0.0。"""
        migrated = 0
        for name in sorted(os.listdir(_ANCHORS_DIR)):
            if not name.startswith("S2_") or not name.endswith(".json"):
                continue
            with open(os.path.join(_ANCHORS_DIR, name), encoding="utf-8") as fh:
                anchor = json.load(fh)
            handover = anchor.get("handover_sections")
            self.assertIsNotNone(handover, f"{name} 缺 handover_sections")
            self.assertEqual(handover["contract_version"], "2.0.0", f"{name} 应为 v2 锚点")
            result = self.u4.validate_handover_sections(handover)
            self.assertTrue(result["valid"], f"{name} 未通过 16 字段校验：{result}")
            migrated += 1
        self.assertGreaterEqual(migrated, 1, ".anchors/ 下应至少有一个已迁移的 S2 锚点")

    def test_v2_anchor_contains_soft_rollback_fields(self) -> None:
        """v2 锚点含软回滚可追溯性（决策依据 + 排除的替代方案）——黑圣杯 §6.2。"""
        with open(os.path.join(_ANCHORS_DIR, "S2_步1.json"), encoding="utf-8") as fh:
            anchor = json.load(fh)
        handover = anchor["handover_sections"]
        self.assertTrue(str(handover["decision_basis"]).strip(), "决策依据不得为空")
        self.assertTrue(handover["excluded_alternatives"], "排除的替代方案不得为空")


# ---- 越界阻断复核（checklist §三，源码断言机械化取证） -----------------------------


class TestBoundaryOvershoot(unittest.TestCase):
    """checklist §三 越界阻断逐条取证（源码级断言；Grep 交叉取证见变更文档 §3.7）。"""

    def test_no_llm_client_in_u3u4(self) -> None:
        """U4/U3 中间层无 LLM 调用：源码不含 LLM 客户端 import/实例化。"""
        u3_src = _read_text(os.path.join(_MODULE_ROOT, "u3_control_plane_gate.py"))
        u4_src = _read_text(os.path.join(_PACKAGE_ROOT, "模块4_契约与校验器", "u4_contract_validator.py"))
        for src_name, src in (("u3", u3_src), ("u4", u4_src)):
            for banned in ("openai", "anthropic", "ollama", "ChatCompletion", "LLMClient"):
                self.assertNotIn(banned, src, f"{src_name} 不应含 LLM 客户端引用：{banned}")

    def test_e4_not_configurable(self) -> None:
        """E4 非可配置：MAIN_AGENT_NAMES 为硬编码 frozenset 常量（人类三权不可绕过）。"""
        u3_src = _read_text(os.path.join(_MODULE_ROOT, "u3_control_plane_gate.py"))
        self.assertIn("MAIN_AGENT_NAMES: frozenset = frozenset({\"eureka\"})", u3_src)
        # 不应从配置/环境变量加载主链路 agent 集
        self.assertNotIn("config.get(\"main_agent\"", u3_src)
        self.assertNotIn("os.environ.get(\"MAIN_AGENT", u3_src)

    def test_d3_no_gn004_semantic_consumption(self) -> None:
        """2026-11-16：GN-004 不再映射 D3 动作；该入口已移除。"""
        self.assertFalse(hasattr(gate, "route_gn004_conclusion"))

    def test_no_s3b_module_implemented(self) -> None:
        """S3b 边界（2026-08-21 启动演进）：模块5 有 U5 授权薄实现；模块5p（U5'）保持 .gitkeep 不建。

        2026-11-01 S5 f26 WP1 授权例外：模块7（U7 档位配置器）按 V3 冻结契约实现
        （u7_mode_configurator.py / test_u7.py / __init__.py），边界检查改为「三文件在位」。
        """
        module5_dir = os.path.join(_PACKAGE_ROOT, "模块5_独立评测调度")
        self.assertTrue(os.path.isdir(module5_dir), "模块5 目录应存在")
        self.assertTrue(
            os.path.isfile(os.path.join(module5_dir, "u5_review_scheduler.py")),
            "模块5 应有 U5 薄实现（S3b 授权）",
        )
        # U5' 不建（S3b 人类裁决 v2）：模块5p 保持占位，无 .py 实现
        module5p_dir = os.path.join(_PACKAGE_ROOT, "模块5p_Subagent治理域")
        self.assertEqual(
            [f for f in os.listdir(module5p_dir) if f.endswith(".py")],
            [],
            "模块5p（U5'）不应有实现（S3b 裁决不建）",
        )
        # S5 授权例外（f26 WP1 / V3 契约）：模块7（U7）已实现，三文件在位
        module7_dir = os.path.join(_PACKAGE_ROOT, "模块7_档位配置器")
        module7_py = sorted(f for f in os.listdir(module7_dir) if f.endswith(".py"))
        self.assertEqual(
            module7_py,
            ["__init__.py", "test_u7.py", "u7_mode_configurator.py"],
            "模块7（U7）应按 f26 WP1 交付三文件（S5 授权例外）",
        )

    def test_prompt_not_connectivity_stub_boundary(self) -> None:
        """提示词非连通性雏形：不含"连通性测试"级占位描述。"""
        for path in (_GEASS_PROMPT_PATH, _HOMURA_PROMPT_PATH):
            text = _read_text(path)
            self.assertNotIn("连通性测试", text, f"{path} 不应是连通性测试雏形")


if __name__ == "__main__":
    unittest.main(verbosity=2)
