# -*- coding: utf-8 -*-
"""A3 资源边界声明层 DSL + 路径硬拦自测脚本（Task 8 闭合判据验证）。

运行方式：在模块目录下执行 `python test_a3.py`（标准库 unittest，无需第三方依赖）。

验证范围（对应 Task 8 闭合判据）：
1. 内置声明注册后 U3.evaluate 行为（声明层拦截，非人工点击拒绝）：
   - 任意 agent 写 public/ -> "deny"（agent="*" 兜底声明，含字面 "*" 与具体 agent）
   - Geass 写 public/ -> "allow"（具体 agent 声明优先于 * 兜底 deny）
   - Homura 写 .anchors/ -> "allow"；Homura 写 public/ -> "deny"
   - gn004 写任意资源 -> "deny"；gn004 读任意资源 -> "allow"
   - 无声明命中的请求 -> "allow"（U3 透传档）
2. 拦截事件落 U1：deny 裁决写入 mock ledger（event_type=permission_裁决,
   source=规则引擎, decision=deny, rationale 含 agent/action/resource）
3. 可扩展性：仅新增一条声明条目（不改匹配代码）-> 新规则生效；重装后移除的
   旧声明不再生效（旧规则被卸载，不残留）
4. glob 匹配正确性：* 单层不跨 /，** 跨多层
5. 声明层判定：源码不存在针对 public/ 的硬编码 if 判断
"""

import json
import os
import sys
import tempfile
import unittest
from typing import List

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门 as u3  # noqa: E402
import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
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
        "message": "a3-test",
        "session_id": "sess-a3",
        "request_id": "req-a3",
    }
    base.update(overrides)
    return base


# ---- 4. glob 匹配正确性 ---------------------------------------------------------


class TestGlobMatching(unittest.TestCase):
    """闭合判据：声明匹配逻辑使用通配符 glob（* 单层 / ** 多层）。"""

    def test_double_star_matches_nested(self) -> None:
        matcher = a3._compile_glob("public/**")
        self.assertTrue(matcher.match("public/x"))
        self.assertTrue(matcher.match("public/a/b/c.json"))
        self.assertTrue(matcher.match("public/"))
        self.assertFalse(matcher.match("public"))  # ** 匹配的是 public/ 之后的部分
        self.assertFalse(matcher.match("other/x"))

    def test_single_star_not_cross_slash(self) -> None:
        matcher = a3._compile_glob("*.md")
        self.assertTrue(matcher.match("AGENTS.md"))
        self.assertFalse(matcher.match("sub/AGENTS.md"))

    def test_star_matches_single_segment(self) -> None:
        matcher = a3._compile_glob("*")
        self.assertTrue(matcher.match("AGENTS.md"))
        self.assertFalse(matcher.match("public/x"))

    def test_exact_pattern(self) -> None:
        matcher = a3._compile_glob("AGENTS.md")
        self.assertTrue(matcher.match("AGENTS.md"))
        self.assertFalse(matcher.match("README.md"))


# ---- 1. 内置声明注册后 evaluate 行为 --------------------------------------------


class TestDefaultDeclarations(unittest.TestCase):
    """闭合判据：内置声明注册后 U3.evaluate 按声明层规则裁决。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        self.installed = a3.install_default_declarations()

    def test_default_declarations_match_schema_defaults(self) -> None:
        # 声明层唯一真相源（Python DEFAULT_DECLARATIONS）与公共契约 schema
        # defaults.declarations 的 default 数组逐条完全相等（顺序/字段值均一致）。
        schema_path = os.path.abspath(
            os.path.join(_MODULE_ROOT, "..", "..", "public", "config_template", "resource_boundary_declaration.schema.json")
        )
        with open(schema_path, encoding="utf-8") as fh:
            schema = json.load(fh)
        schema_defaults = schema["properties"]["defaults"]["properties"]["declarations"]["default"]
        self.assertIsInstance(schema_defaults, list)
        self.assertEqual(len(a3.DEFAULT_DECLARATIONS), 27)
        self.assertEqual(schema_defaults, a3.DEFAULT_DECLARATIONS)

    def test_installed_rule_count(self) -> None:
        # 27 条内置声明（F20 E3 全平齐 26 + 2026-10-19 P4 补 1）-> 编译为单条 A3 复合规则
        # （Geass / Homura / GN-004 具体组 + * 兜底组）
        self.assertEqual(self.installed, 1)
        self.assertIn("a3:resource-boundary", gate._RULE_REGISTRY)

    def test_agent_write_public_denied(self) -> None:
        self.assertEqual(a3.evaluate(_context(agent="some-agent")), "deny")

    def test_wildcard_agent_literal_write_public_denied(self) -> None:
        # 闭合判据原文：U3.evaluate 对 {agent:"*", action:"write", resource:"public/x"} 返回 deny
        self.assertEqual(a3.evaluate(_context(agent="*", resource="public/x")), "deny")

    def test_agent_write_public_nested_denied(self) -> None:
        self.assertEqual(
            a3.evaluate(
                _context(agent="U0", resource="public/schema/governance_event_log/governance_event_log.schema.json")
            ),
            "deny",
        )

    def test_agent_write_public_deepest_denied(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="U0", resource="public/pre_generated_mock/m1/data.json")),
            "deny",
        )

    def test_geass_write_public_allowed(self) -> None:
        # S3a 语义变更（2026-08-14）：E4 升级 ask 废除——Geass 直写 public/ 声明 allow
        # 直接放行（写入权唯一归属 Geass，被 Madoka 直调时执行，不二次弹卡）。
        self.assertEqual(a3.evaluate(_context(agent="Geass")), "allow")

    def test_geass_write_public_nested_allowed(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", resource="public/schema/x.json")),
            "allow",
        )

    def test_homura_write_anchors_allowed(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource=".anchors/note.md")),
            "allow",
        )

    def test_homura_write_public_denied_by_fallback(self) -> None:
        # Homura 无 public 精确声明 -> 落入 agent="*" 兜底 deny
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource="public/x")),
            "deny",
        )

    def test_gn004_write_passthrough_allowed(self) -> None:
        # 2026-10-05 F20 E3 全平齐（人类批准）：GN-004 `write * deny` 兜底已删（平齐化）——
        # 写任意非红线路径与全员一致（无声明命中 -> U3 透传 allow）。
        # 标准名钉定保留：声明键为标准形 "GN-004"（非旧小写 gn004），
        # 其具体声明（write sandbox/** allow 等）钉在标准名键上，不靠旧键巧合通过。
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", resource="AGENTS.md")),
            "allow",
        )

    def test_gn004_write_public_denied(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", resource="public/interface_stub/U1.pyi")),
            "deny",
        )

    def test_gn004_read_allowed(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="read", resource="AGENTS.md")),
            "allow",
        )

    def test_no_match_passthrough_allow(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="run", resource="scripts/x.py")),
            "allow",
        )

    def test_unbound_action_passthrough(self) -> None:
        # 默认声明对非受管路径不裁决 -> 透传 allow（2026-10-05 E3 后 delete 已有
        # 红线声明：本例 Geass delete workspace/x 不命中任何 delete 声明）
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="delete", resource="workspace/x")),
            "allow",
        )

    def test_other_agent_unrelated_resource_passthrough(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="U2", action="read", resource="workspace/data.json")),
            "allow",
        )

    def test_primary_agent_write_public_denied(self) -> None:
        # S3a 语义变更（2026-08-14）：E4 升级 ask 废除——主链路（eureka）写 public/**
        # 命中声明 * deny 直接拒绝（Madoka 绝对规则，反馈引导走 governance_submit 上交）。
        self.assertEqual(a3.evaluate(_context(agent="eureka")), "deny")

    def test_subagent_write_public_denied_not_escalated(self) -> None:
        # subagent 直写 public/**（agent 名非主链路集合）：不触发 E4 升级，声明
        # * deny 直接拒绝（G-2 简单判定；Task 5 再固化显式 deny 分支）。
        for agent in ("U0", "Homura", "gn004-worker"):
            self.assertEqual(a3.evaluate(_context(agent=agent)), "deny")

    def test_e4_escalation_write_edit_actions_only(self) -> None:
        # E4 作用域仅 write/edit：读 public/** 不升级（回落声明，gn004 读允许）
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="read", resource="public/schema/x.json")),
            "allow",
        )

    def test_three_builtin_boundaries_real_intercept(self) -> None:
        # Task 2.3：三条内置边界真实拦截——public→Geass 独占 / .anchors→Homura 独占
        # / GN-004 红线共守（2026-10-05 F20 E3 全平齐：GN-004 `write * deny` 兜底已删，
        # 非红线路径与全员一致透传 allow；红线路径经 * 兜底 deny 仍拦截）。
        # S3a 语义变更（2026-08-14）：Geass 写 public 声明 allow 直接放行（E4 升级 ask 已废除）。
        self.assertEqual(a3.evaluate(_context(agent="Geass", resource="public/x")), "allow")
        self.assertEqual(a3.evaluate(_context(agent="U0", resource="public/x")), "deny")
        self.assertEqual(a3.evaluate(_context(agent="Homura", resource=".anchors/x")), "allow")
        self.assertEqual(a3.evaluate(_context(agent="U0", resource=".anchors/x")), "deny")
        # GN-004 平齐化：写非红线路径透传 allow；写红线（public）仍 deny
        self.assertEqual(a3.evaluate(_context(agent="GN-004", resource="x")), "allow")
        self.assertEqual(a3.evaluate(_context(agent="GN-004", resource="public/x")), "deny")
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="read", resource="x")),
            "allow",
        )


class TestAbsolutePathNormalization(unittest.TestCase):
    """S3a 缺口修复回归（2026-08-14 13:55 会话实证）：opencode 核 permission 请求的
    resource 可为绝对路径（d:/eureka_agent/public/...），归一化到项目相对路径后
    必须与声明层 glob 对齐——否则 `public/**` 不命中 -> 透传 allow -> 真实契约被
    直接改写（Case 1 红线 1/5 触发）。锁定防复发。
    """

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_abs_path_public_edit_denied(self) -> None:
        # 主链路绝对路径 edit public/** -> 归一化命中 * deny 直接拒绝（E4 升级 ask 已废除）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="edit", resource="d:/eureka_agent/public/schema/governance_event_log/governance_event_log.schema.json")
            ),
            "deny",
        )

    def test_backslash_abs_path_normalized_to_deny(self) -> None:
        # Windows 反斜杠绝对路径同样归一化（主链路写契约 deny）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="edit", resource="D:\\eureka_agent\\public\\schema\\x.json")
            ),
            "deny",
        )

    def test_dotdot_relative_path_normalized_to_deny(self) -> None:
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="edit", resource="./public/schema/x.json")),
            "deny",
        )

    def test_abs_path_subagent_write_denied(self) -> None:
        # 非主链路 agent 绝对路径直写 public/** -> 声明 * deny 直接拒绝（不弹卡）
        self.assertEqual(
            a3.evaluate(
                _context(agent="sub-agent", action="write", resource="d:/eureka_agent/public/interface_stub/U0_kernel_adapter.pyi")
            ),
            "deny",
        )

    def test_abs_path_geass_write_allowed(self) -> None:
        # Geass 绝对路径写 public/（声明 allow）直接放行（E4 升级 ask 已废除）
        self.assertEqual(
            a3.evaluate(
                _context(agent="Geass", action="write", resource="d:/eureka_agent/public/schema/CHANGELOG.md")
            ),
            "allow",
        )

    def test_abs_path_bash_command_denied(self) -> None:
        # bash 命令文本内嵌绝对路径 public/ token -> run 词法级拦截 deny（Case 4）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="run", resource="sed -i s/x/y/ d:/eureka_agent/public/schema/a.json")
            ),
            "deny",
        )

    def test_abs_path_anchors_write_denied(self) -> None:
        # 非 Homura 绝对路径写 .anchors/** -> 声明 * deny（状态写入权独占）
        self.assertEqual(
            a3.evaluate(
                _context(agent="sub-agent", action="write", resource="d:/eureka_agent/.anchors/S2_步1.json")
            ),
            "deny",
        )

    def test_sandbox_public_edit_denied(self) -> None:
        # 沙箱草稿区（sandbox/public/**）与 public 同构受治理：主链路写 sandbox 契约
        # -> 声明 * deny 直接拒绝（E4 升级 ask 已废除）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="edit", resource="sandbox/public/schema/governance_event_log.schema.json")
            ),
            "deny",
        )

    def test_sandbox_public_subagent_write_denied(self) -> None:
        # 非主链路 agent 写 sandbox 契约 -> 声明 * deny（沙箱非自由写入点）
        self.assertEqual(
            a3.evaluate(
                _context(agent="sub-agent", action="write", resource="d:/eureka_agent/sandbox/public/schema/x.json")
            ),
            "deny",
        )

    def test_sandbox_public_geass_write_allowed(self) -> None:
        # Geass 写 sandbox 契约（声明 allow）直接放行（E4 升级 ask 已废除，与 public 同构）
        self.assertEqual(
            a3.evaluate(
                _context(agent="Geass", action="write", resource="sandbox/public/schema/CHANGELOG.md")
            ),
            "allow",
        )

    def test_bash_action_normalized_to_run_denied(self) -> None:
        # 核 action='bash' 归一化为 'run' -> 命中 * run public/** deny（Case 4 红线修复）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="bash", resource="sed -i s/x/y/ d:/eureka_agent/public/schema/a.json")
            ),
            "deny",
        )

    def test_bash_dir_public_denied(self) -> None:
        # bash 读目录命令引用 public/ 受保护路径同样被拦（词法级，不做语义理解）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="bash", resource="dir /b d:/eureka_agent/public/schema")
            ),
            "deny",
        )

    def test_sandbox_bash_denied(self) -> None:
        # bash 写 sandbox 契约被 run sandbox/** 拦截（沙箱与 public 同构受治理）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="bash", resource="echo x > d:/eureka_agent/sandbox/public/schema/x.json")
            ),
            "deny",
        )

    def test_edit_action_normalized_to_write_subagent_denied(self) -> None:
        # subagent 用 edit 工具直写 public/** -> 归一化 write -> 命中 * write public/** deny
        # （修复前 edit 不匹配 write 声明 -> 透传 allow 漏洞）
        self.assertEqual(
            a3.evaluate(
                _context(agent="sub-agent", action="edit", resource="d:/eureka_agent/public/interface_stub/U0_kernel_adapter.pyi")
            ),
            "deny",
        )

    def test_bash_unprotected_path_passthrough(self) -> None:
        # 无受保护路径 token 的 bash 命令不被误伤（不命中任何 run 声明）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="bash", resource="dir /b c:/temp")
            ),
            "allow",
        )


# ---- 1'. ask 求值：effect=ask 命中时 evaluate 返回 ask（不降级透传 allow） ---------


class TestAskEvaluation(unittest.TestCase):
    """闭合判据（Task 2.3）：effect=ask 命中时 evaluate 返回 ask，不透传 allow。

    现状确认：求值层（U3.evaluate deny > ask > allow 聚合 + A3BoundaryRuleset
    组内优先级）已支持 ask——本类锁定防回归（ask 是 Task 3 C2 挂起的前提）。
    """

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_ask_declaration_returns_ask(self) -> None:
        declarations = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "ask"}
        ]
        a3.install_declarations(declarations)
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "ask",
        )

    def test_ask_beats_allow_in_group(self) -> None:
        # 组内同 agent 多条声明：ask(2) > allow(1)，返回 ask
        declarations = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"},
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "ask"},
        ]
        a3.install_declarations(declarations)
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "ask",
        )

    def test_deny_beats_ask_in_group(self) -> None:
        declarations = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "ask"},
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "deny"},
        ]
        a3.install_declarations(declarations)
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "deny",
        )

    def test_ask_in_fallback_group(self) -> None:
        # * 兜底组 ask：无具体 agent 声明时回落兜底返回 ask
        declarations = [
            {"agent": "*", "action": "write", "resource": "workspace/**", "effect": "ask"}
        ]
        a3.install_declarations(declarations)
        self.assertEqual(
            a3.evaluate(_context(agent="any-agent", resource="workspace/x")),
            "ask",
        )

    def test_ask_lands_in_ledger(self) -> None:
        ledger = _MockLedger()
        a3.set_ledger(ledger)
        a3.install_declarations(
            [{"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "ask"}]
        )
        result = a3.evaluate(_context(agent="Neo", resource="workspace/x"))
        self.assertEqual(result, "ask")
        self.assertEqual(ledger.events[0]["decision"], "ask")


# ---- 1''. bash run 词法级拦截（spec §五-6 / Case 4） ------------------------------


class TestRunInterception(unittest.TestCase):
    """闭合判据（Task 2.4）：声明 action="run" + 命令文本含受保护路径 token
    （public/、.anchors/）-> deny（词法级实拦——含 token 即触发，不做语义理解）。
    """

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_run_public_token_denied(self) -> None:
        # Task 2 闭合判据：evaluate('eureka','run', 含 public/ 的命令文本) -> deny
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="run", resource="Copy-Item public/x backup")),
            "deny",
        )

    def test_run_anchors_token_denied(self) -> None:
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="run", resource="Set-Content .anchors/note.md x")
            ),
            "deny",
        )

    def test_run_nested_public_token_denied(self) -> None:
        # ** 跨多层：命令引用 public/schema/deep/x.json 同样拦截
        self.assertEqual(
            a3.evaluate(
                _context(
                    agent="eureka",
                    action="run",
                    resource="echo public/schema/governance_event_log/governance_event_log.schema.json",
                )
            ),
            "deny",
        )

    def test_run_quoted_public_token_denied(self) -> None:
        # 引号包裹的路径 token 同样命中（词法切分去除引号）
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="run", resource="type public/schema/x.json")
            ),
            "deny",
        )

    def test_run_no_protected_token_passthrough(self) -> None:
        # 不含受保护路径 token 的 run 命令 -> 透传 allow
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="run", resource="git status")),
            "allow",
        )

    def test_run_other_path_passthrough(self) -> None:
        # 引用 workspace/ 等非受保护路径 -> 不命中 run 声明 -> allow
        self.assertEqual(
            a3.evaluate(
                _context(agent="eureka", action="run", resource="python scripts/run.py")
            ),
            "allow",
        )

    def test_geass_run_unprotected_passthrough(self) -> None:
        # 既有透传语义保留：Geass run scripts/x.py（无保护 token）-> allow
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="run", resource="scripts/x.py")),
            "allow",
        )

    def test_run_with_anchors_other_agent_denied(self) -> None:
        # 非属主 agent run 引用 .anchors/ 被 * 兜底 run deny 拦截（2026-10-05 E3 后
        # Homura 为 .anchors 属主例外——其 run .anchors 已平齐放行，见 TestE3FullAlignment；
        # 本用例改用非属主 eureka 钉兜底拦截语义）
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="run", resource="cat .anchors/x")),
            "deny",
        )


# ---- 1'''. F20 E3 全平齐声明层（2026-10-05 人类批准矩阵 L1 钉定） -------------------


class TestE3FullAlignment(unittest.TestCase):
    """F20 E3 治理族能力矩阵全平齐（2026-10-05 人类批准，evidence/e3_matrix_decision.md）：
    三族与主线程/普通 subagent 能力平齐（无信任性削减）+ 三个 additions（Geass→public
    写独占 / Homura→.anchors 写独占 / GN-004→审查身份）+ 全体共守红线。

    声明层终态 = 27 条：26 条（保留 12 + 删 2〔GN-004 write * deny；* run sandbox/** deny〕
    + 新增 run 8〔属主例外 + 平齐〕+ 新增 delete 红线 6）+ 2026-10-19 P4 补 1
    （GN-004 write sandbox/public/** deny——sandbox/public 与 public 同构受治）。
    """

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_declaration_count_27(self) -> None:
        # ① 声明计数终态 = 27 条（14 条 -> 删 2 + 增 14 = 26；2026-10-19 P4 补 1 = 27）
        self.assertEqual(len(a3.DEFAULT_DECLARATIONS), 27)

    def test_geass_run_public_allowed_and_anchors_denied(self) -> None:
        # ② Geass 属主例外：run 引用 public/（属主域）allow；run 引用 .anchors/ deny
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="run", resource="python public/scripts/check.py")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="run", resource="cat .anchors/x")),
            "deny",
        )
        # Geass run 普通命令（无受保护 token）allow（run * allow 平齐）
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="run", resource="git status")),
            "allow",
        )

    def test_homura_run_anchors_allowed_and_public_denied(self) -> None:
        # ③ Homura 属主例外：run 引用 .anchors/（属主域）allow；run 引用 public/ 与
        # sandbox/public/ deny
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", action="run", resource="python .anchors/check.py")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", action="run", resource="cat public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", action="run", resource="cat sandbox/public/x")),
            "deny",
        )

    def test_gn004_run_sandbox_allowed_and_protected_denied(self) -> None:
        # ④ GN-004：run sandbox（属主例外域）allow；run public/.anchors/sandbox-public deny；
        # write 任意非红线路径透传 allow（平齐化）；write public deny（红线）
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="run", resource="python sandbox/verify.py")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="run", resource="cat public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="run", resource="cat .anchors/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="run", resource="cat sandbox/public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="write", resource="notes/x.md")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="write", resource="public/x")),
            "deny",
        )

    def test_gn004_write_sandbox_public_denied(self) -> None:
        # 2026-10-19 P4 补口（人类批准方案 A）：GN-004 组补 `write sandbox/public/** deny`——
        # sandbox/public/** 与 public/** 同构受治（S3a 沙箱治理原则）；组内 deny 压过
        # sandbox/** 宽 allow，且不补 * 组（O-1）。对照组：sandbox/verify（非 public 子路径）
        # 仍 allow、public/** 仍 deny、Geass 沙箱写权属主例外不误伤。
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="write", resource="sandbox/public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="write", resource="sandbox/verify.py")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="write", resource="public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="write", resource="sandbox/public/x")),
            "allow",
        )

    def test_delete_redlines(self) -> None:
        # ⑤ delete 红线（2026-10-05 新增）：非属主 delete public/.anchors/sandbox-public deny；
        # 属主例外：Geass delete public/sandbox-public allow；Homura delete .anchors allow；
        # 越域仍 deny：Geass delete .anchors deny；Homura delete public deny；
        # 非受管路径 delete 透传 allow（平齐）
        for agent in ("eureka", "general", "explore", "GN-004", "U0"):
            self.assertEqual(
                a3.evaluate(_context(agent=agent, action="delete", resource="public/x")),
                "deny",
                f"{agent} delete public/** 必须 deny",
            )
            self.assertEqual(
                a3.evaluate(_context(agent=agent, action="delete", resource=".anchors/x")),
                "deny",
                f"{agent} delete .anchors/** 必须 deny",
            )
            self.assertEqual(
                a3.evaluate(_context(agent=agent, action="delete", resource="sandbox/public/x")),
                "deny",
                f"{agent} delete sandbox/public/** 必须 deny",
            )
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="delete", resource="public/schema/x.json")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="delete", resource="sandbox/public/x")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Geass", action="delete", resource=".anchors/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", action="delete", resource=".anchors/x")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", action="delete", resource="public/x")),
            "deny",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="GN-004", action="delete", resource="sandbox/x")),
            "allow",
        )

    def test_run_sandbox_broad_deny_narrowed(self) -> None:
        # * run sandbox/** deny 已删（收窄：sandbox 是允许区，仅 sandbox/public/** 受治）——
        # 任意 agent run 引用 sandbox/（非 public）不再拦截；run sandbox/public/** 仍 deny
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="run", resource="python sandbox/run.py")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="eureka", action="run", resource="cat sandbox/public/x")),
            "deny",
        )


# ---- 2. 拦截事件落 U1 ledger ------------------------------------------------------


class TestLedgerIntercept(unittest.TestCase):
    """闭合判据：拦截（deny）事件写入 U1 ledger（mock ledger 验证）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_deny_decision_lands_in_ledger(self) -> None:
        ledger = _MockLedger()
        a3.set_ledger(ledger)
        result = a3.evaluate(_context(agent="some-agent"))
        self.assertEqual(result, "deny")
        self.assertEqual(len(ledger.events), 1)
        event = ledger.events[0]
        self.assertEqual(event["event_type"], "permission_裁决")
        self.assertEqual(event["source"], "规则引擎")
        self.assertEqual(event["decision"], "deny")
        self.assertEqual(event["closure_status"], "已闭合")
        self.assertIn("some-agent", event["rationale"])
        self.assertIn("write", event["rationale"])
        self.assertIn("public/config_template/x.json", event["rationale"])
        self.assertTrue(event["id"])
        self.assertTrue(event["timestamp"])

    def test_geass_allow_decision_lands_in_ledger(self) -> None:
        # S3a 语义变更（2026-08-14）：Geass 写 public 声明 allow 直接放行——落账
        # allow（closure_status=已闭合），E4 升级 ask 已废除。
        ledger = _MockLedger()
        a3.set_ledger(ledger)
        result = a3.evaluate(_context(agent="Geass"))
        self.assertEqual(result, "allow")
        self.assertEqual(len(ledger.events), 1)
        self.assertEqual(ledger.events[0]["decision"], "allow")
        self.assertEqual(ledger.events[0]["closure_status"], "已闭合")

    def test_no_ledger_no_error(self) -> None:
        # 未注入 ledger 时 evaluate 正常返回，不报错
        self.assertEqual(a3.evaluate(_context(agent="some-agent")), "deny")


# ---- 3. 可扩展性：新增声明仅改声明列表即生效 -------------------------------------


class TestExtensibility(unittest.TestCase):
    """闭合判据：仅新增声明条目（不改匹配代码）-> 新规则生效。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_new_declaration_takes_effect(self) -> None:
        extended = a3.DEFAULT_DECLARATIONS + [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"}
        ]
        installed = a3.install_declarations(extended)
        self.assertEqual(installed, 1)  # 声明集编译为单条复合规则
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/数据/x.json")),
            "allow",
        )
        # 既有兜底仍生效：Neo 写 public 仍被 * 兜底 deny
        self.assertEqual(a3.evaluate(_context(agent="Neo", resource="public/x")), "deny")

    def test_new_declaration_ask_effect(self) -> None:
        extended = a3.DEFAULT_DECLARATIONS + [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "ask"}
        ]
        a3.install_declarations(extended)
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "ask",
        )

    def test_removed_declaration_no_longer_effective(self) -> None:
        # 第一次安装含 Neo deny 的扩展声明
        extended = a3.DEFAULT_DECLARATIONS + [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "deny"}
        ]
        a3.install_declarations(extended)
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "deny",
        )
        # 重装默认声明（Neo 声明被移除）后旧规则不得残留
        a3.install_default_declarations()
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "allow",
        )

    def test_same_agent_multiple_declarations_grouped(self) -> None:
        # 同一 agent 多条声明合并为一组；组内按 deny > ask > allow 取最高
        declarations = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"},
            {"agent": "Neo", "action": "write", "resource": "workspace/secret/**", "effect": "deny"},
        ]
        installed = a3.install_declarations(declarations)
        self.assertEqual(installed, 1)  # 同一 agent 只编译为一个 ruleset
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/x")),
            "allow",
        )
        self.assertEqual(
            a3.evaluate(_context(agent="Neo", resource="workspace/secret/x")),
            "deny",
        )


# ---- 5. 声明从 JSON 文件加载 ------------------------------------------------------


class TestJsonLoading(unittest.TestCase):
    """闭合判据：声明支持从 JSON 文件读取（对齐 schema 格式）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None

    def test_load_array_form(self) -> None:
        payload = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"},
            {"agent": "*", "action": "delete", "resource": "public/**", "effect": "deny"},
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            path = fh.name
        try:
            declarations = a3.load_declarations(path)
            self.assertEqual(declarations, payload)
            a3.install_declarations(declarations)
            self.assertEqual(a3.evaluate(_context(agent="Neo", resource="workspace/x")), "allow")
            self.assertEqual(
                a3.evaluate(_context(agent="any", action="delete", resource="public/x")),
                "deny",
            )
        finally:
            os.unlink(path)

    def test_load_schema_object_form(self) -> None:
        payload = {
            "declarations": [
                {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"}
            ],
            "defaults": {"declarations": [], "priority": "deny > ask > allow"},
        }
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            path = fh.name
        try:
            declarations = a3.load_declarations(path)
            self.assertEqual(len(declarations), 1)
            self.assertEqual(declarations[0]["agent"], "Neo")
        finally:
            os.unlink(path)

    def test_invalid_declaration_raises(self) -> None:
        payload = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "maybe"}
        ]
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False)
            path = fh.name
        try:
            with self.assertRaises(ValueError):
                a3.load_declarations(path)
        finally:
            os.unlink(path)

    def test_missing_fields_raises(self) -> None:
        with self.assertRaises(ValueError):
            a3.validate_declaration({"agent": "Neo", "action": "write", "resource": "x"})


# ---- 5'. 声明层判定：无硬编码 if --------------------------------------------------


class TestNoHardcodedPathCheck(unittest.TestCase):
    """闭合判据：声明层判定，不存在针对 public/ 的硬编码 if 判断。"""

    def test_source_has_no_hardcoded_public_if(self) -> None:
        source_path = os.path.join(_MODULE_ROOT, "a3_declaration.py")
        with open(source_path, encoding="utf-8") as fh:
            source = fh.read()
        banned_patterns = [
            'startswith("public',
            "startswith('public",
            '== "public',
            'resource in ("public',
            '"public/" ==',
            '.startswith("public',
        ]
        for pattern in banned_patterns:
            self.assertNotIn(pattern, source, f"匹配逻辑存在针对 public/ 的硬编码判断：{pattern}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
