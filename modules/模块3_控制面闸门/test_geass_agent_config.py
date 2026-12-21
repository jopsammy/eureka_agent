# -*- coding: utf-8 -*-
"""Geass AgentConfig + 治理提示词语义对齐自测（S3a Task 6 交付物）。

运行方式：在模块目录下执行 `python test_geass_agent_config.py`（标准库 unittest）。

验证范围（对应 tasks.md Task 6 6.4/6.5/6.9 闭合判据）：
1. Geass AgentConfig（agent_config/geass/geass_config.json）结构合法性：
   - 对照 public/interface_stub/U0_kernel_adapter.pyi 的 AgentConfig 形状：
     id/permissions/tools/model 字段齐全、类型正确；
   - permissions 条目为 {agent, action, resource, effect} 四元组，agent 统一
     "geass"，effect/action 枚举合法；
   - 契约写权 + 完整工具能力：public/** 写 allow（prompt 层 s0601/EC-7 前置）；
     run/exec 恢复 allow；.anchors/modules 写 deny、delete deny——
     "只有 Geass 能改 public 契约"与角色隔离的配置层保证；
   - 与声明层对齐：write public/** allow 条目与 DEFAULT_DECLARATIONS 的
     Geass 条目一致。
2. Geass 写权独占（evaluate 层）：非 Geass 写 public/** → deny（* 兜底）；
   Geass 写 public/** → ask（E4 复合判定，Task 5 定案——契约变更是价值节点）。
3. 治理提示词语义对齐（O-3 机械化断言，防关键词堆砌形式主义）：
   - **语义字段结构存在**（主断言）：Geass prompt 含「写 public 契约前必须…」
     约束句（EC-7 人类裁决前置条款）+「未获人类批准绝不写入」条款（批准后
     接管写入机制）+ 结构段落（角色定位/职责边界/写 public 契约前置流程/
     EC-7 人类裁决前置/行为准则）；Homura prompt（v2）含状态写入权唯一归属语义
     （「唯一被授权把声明正式化为锚点状态」/「唯一正式化者」/「执行者不写锚点」——
     「状态写入权是最高权力」的现行等价表述，见 PROMPT_DIFF M1）+ anchor-header
     14 必填字段写入要求 + 两载体（运行态 16 / 文档 header 14）结构段落
     （角色与写面/两种载体/机械头合同/IRPSG/关系录入/push/写后校验/禁止项）。
   - **治理语义关键词辅助**（次级断言）：EC-7 / 契约冻结 / 无知之幕 / 三值 /
     当前不可判定 / supersedes / anchor_validate——仅辅助佐证，不作为通过判据。
4. homura_config 与运行时一致（6.5）：config.model 为合法 provider/model 格式
   （运行时 _spawn_homura 不显式传 model，走内核全局默认）；config.tools 为
   完整治理能力（含 Write/Read/Grep/Glob/RunCommand），仍保留人机信号角色
   边界（不含 AskUserQuestion/NotifyUser）。
"""

import json
import os
import sys
import unittest

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门 as u3  # noqa: E402
import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
import 模块3_控制面闸门.u3_control_plane_gate as gate  # noqa: E402

# ---- 路径解析（以 __file__ 为基座，rules-0 §三 file_pathing） --------------------
_GEASS_DIR = os.path.join(_MODULE_ROOT, "agent_config", "Geass")
_GEASS_CONFIG_PATH = os.path.join(_GEASS_DIR, "Geass_config.json")
_GEASS_PROMPT_PATH = os.path.join(_GEASS_DIR, "Geass_prompt.md")
_HOMURA_DIR = os.path.join(_PACKAGE_ROOT, "模块2_状态投影引擎", "agent_config", "Homura")
_HOMURA_CONFIG_PATH = os.path.join(_HOMURA_DIR, "Homura_config.json")
_HOMURA_PROMPT_PATH = os.path.join(_HOMURA_DIR, "Homura_prompt.md")

# 对照 U0 pyi AgentConfig 形状的必填字段
_AGENT_CONFIG_FIELDS = ("id", "permissions", "tools", "model")
# 对齐 resource_boundary_declaration.schema.json 的枚举
_VALID_EFFECTS = {"allow", "ask", "deny"}
_VALID_ACTIONS = {"read", "write", "delete", "run", "*"}


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _load_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _context(**overrides: str) -> u3.ActionContext:
    """构造 ActionContext（默认对齐核 permission 三元组 + 会话上下文）。"""
    base: u3.ActionContext = {
        "agent": "executor",
        "action": "write",
        "resource": "public/schema/x.json",
        "message": "geass-config-test",
        "session_id": "sess-geass",
        "request_id": "req-geass",
    }
    base.update(overrides)
    return base


# ---- 1. Geass AgentConfig 结构合法性（对照 U0 pyi AgentConfig） ------------------


class TestGeassConfigSchema(unittest.TestCase):
    """闭合判据 6.4/6.9：geass_config.json 结构合法（字段齐全/枚举合法/写权独占）。"""

    def setUp(self) -> None:
        self.config = _load_json(_GEASS_CONFIG_PATH)

    def test_agent_config_shape(self) -> None:
        """对照 U0 pyi AgentConfig：id str / permissions list / tools list /
        model str 字段齐全且类型正确。"""
        for field in _AGENT_CONFIG_FIELDS:
            self.assertIn(field, self.config, f"AgentConfig 缺失必填字段：{field}")
        self.assertIsInstance(self.config["id"], str)
        self.assertTrue(self.config["id"].strip(), "id 不得为空")
        self.assertIsInstance(self.config["permissions"], list)
        self.assertIsInstance(self.config["tools"], list)
        self.assertIsInstance(self.config["model"], str)
        self.assertTrue(self.config["model"].strip(), "model 不得为空")
        # 对齐内核 Model.Ref 语义：provider/model 格式（运行时 _spawn_geass 走内核默认）
        self.assertIn("/", self.config["model"], "model 应为 provider/model 格式")

    def test_permission_entries_valid(self) -> None:
        """permissions 条目为 {agent, action, resource, effect} 四元组：字段
        齐全、effect/action 枚举合法、agent 统一 "Geass"、resource 非空。"""
        permissions = self.config["permissions"]
        self.assertTrue(permissions, "permissions 不得为空")
        for entry in permissions:
            for field in ("agent", "action", "resource", "effect"):
                self.assertIn(field, entry, f"permission 条目缺失字段：{field}")
            self.assertEqual(
                entry["agent"], "Geass", "permissions 条目 agent 应统一为 'Geass'"
            )
            self.assertIn(entry["effect"], _VALID_EFFECTS)
            self.assertIn(entry["action"], _VALID_ACTIONS)
            self.assertTrue(
                isinstance(entry["resource"], str) and entry["resource"].strip(),
                "resource 必须为非空字符串",
            )

    def test_public_write_exclusive(self) -> None:
        """完整工具能力 + 契约安全：Geass 可写 public/**（仍须 prompt 层 s0601/EC-7
        前置），exec/run 恢复；但 .anchors/modules 写仍 deny、delete 仍 deny。"""
        permissions = self.config["permissions"]
        entries = {
            (entry["action"], entry["resource"]): entry["effect"]
            for entry in permissions
        }
        # 允许：public/** 读（比对/版本化用）+ 写（契约写权；prompt 层 s0601/EC-7 前置）
        self.assertEqual(entries[("write", "public/**")], "allow")
        self.assertEqual(entries[("read", "public/**")], "allow")
        # 完整工具能力（2026-10-30 人类 A 裁决 / spec I13）：exec/run 恢复
        self.assertEqual(entries[("run", "*")], "allow")
        self.assertEqual(entries.get(("run", ".anchors/**")), "deny")
        # 角色隔离仍在：不写 .anchors/modules；delete 仍 deny
        self.assertEqual(entries[("write", ".anchors/**")], "deny")
        self.assertEqual(entries[("write", "modules/**")], "deny")
        self.assertEqual(entries[("delete", "*")], "deny")
        # 无矛盾：不存在写 .anchors/modules 的 allow 条目
        self.assertNotEqual(entries.get(("write", ".anchors/**")), "allow")
        self.assertNotEqual(entries.get(("write", "modules/**")), "allow")

    def test_public_write_matches_declaration_layer(self) -> None:
        """与声明层对齐：geass_config write public/** allow 与 DEFAULT_DECLARATIONS
        的 Geass 条目一致（声明 DSL 与 AgentConfig 同真相）。"""
        decl_entry = {
            "agent": "Geass",
            "action": "write",
            "resource": "public/**",
            "effect": "allow",
        }
        self.assertIn(decl_entry, a3.DEFAULT_DECLARATIONS)
        config_entries = {
            (entry["action"], entry["resource"]): entry["effect"]
            for entry in self.config["permissions"]
        }
        self.assertEqual(config_entries[("write", "public/**")], decl_entry["effect"])

    def test_tools_whitelist_contract_scope(self) -> None:
        """完整工具能力（2026-10-30 人类 A 裁决 / spec I13）：Geass 含契约写入与
        exec/终端能力；仍保留人机信号角色边界（不含 AskUserQuestion/NotifyUser）。
        public 写入契约安全由 prompt 层 s0601/EC-7 断言承载，不在 tools 层削权。"""
        tools = self.config["tools"]
        self.assertTrue(tools, "tools 白名单不得为空")
        for required in ("Read", "Write", "SearchReplace", "GetDiagnostics", "RunCommand"):
            self.assertIn(required, tools, f"tools 缺少完整工具能力：{required}")
        for forbidden in ("AskUserQuestion", "NotifyUser"):
            self.assertNotIn(forbidden, tools, f"tools 不应含人机信号工具：{forbidden}")


# ---- 2. Geass 写权独占（evaluate 层：非 Geass deny / Geass ask） -----------------


class TestGeassWriteExclusive(unittest.TestCase):
    """闭合判据 6.9：只有 Geass 能改 public 契约——非 Geass 写 public/** deny；
    Geass 写 public/** → ask（E4 复合判定，Task 5 定案：契约变更是价值节点）。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_non_geass_write_public_denied(self) -> None:
        """非 Geass agent（executor）写 public/** → deny（* 兜底 deny public/**）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="executor", resource="public/schema/x.json")),
            "deny",
        )

    def test_homura_write_public_denied(self) -> None:
        """Homura 写 public/** → deny（契约归 Geass 域，Homura 无 allow 声明）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource="public/schema/x.json")),
            "deny",
        )

    def test_geass_write_public_allowed(self) -> None:
        """Geass 写 public/**（声明 allow）→ 直接 allow（写入权唯一归属 Geass，E4 升级 ask 已废除）。"""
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


# ---- 3. 治理提示词语义对齐（O-3 机械化断言） -------------------------------------


class TestGovernancePromptSemantics(unittest.TestCase):
    """门槛⑦「提示词深度」机械化断言（O-3）：语义字段结构存在（主断言）+
    治理语义关键词辅助（次级断言）。人类 Case 7 负责语义深度终审。"""

    def setUp(self) -> None:
        self.geass_prompt = _load_text(_GEASS_PROMPT_PATH)
        self.homura_prompt = _load_text(_HOMURA_PROMPT_PATH)

    # ---- 3.1 Geass prompt：语义字段结构 --------------------------------------

    def test_geass_prompt_has_ec7_approval_gate_sentence(self) -> None:
        """Geass prompt 含「写 public 契约前必须…」约束句（EC-7 人类裁决前置条款，
        语义字段结构主断言——防关键词堆砌）。"""
        self.assertIn("写 public 契约前必须", self.geass_prompt)
        self.assertIn("EC-7", self.geass_prompt)
        self.assertIn("s0601", self.geass_prompt)
        self.assertIn("人类授权", self.geass_prompt)

    def test_geass_prompt_has_approval_before_write_clause(self) -> None:
        """Geass prompt 含「未获人类批准不执行写入」条款（批准后接管写入机制）。"""
        self.assertIn("未获人类批准", self.geass_prompt)

    def test_geass_prompt_has_structural_sections(self) -> None:
        """Geass prompt 结构段落齐全：角色定位/职责边界/写 public 契约前置流程/
        EC-7 人类裁决前置（流程条）/行为准则。"""
        for section in ("角色定位", "职责边界", "写 public 契约前置流程", "EC-7 人类裁决前置", "行为准则"):
            self.assertIn(section, self.geass_prompt, f"Geass prompt 缺结构段落：{section}")
        # 完整工具能力，但角色边界与契约流程不得删除
        self.assertIn("完整工具能力", self.geass_prompt)
        self.assertIn("不写 `.anchors/`", self.geass_prompt)
        self.assertIn("不写 `modules/`", self.geass_prompt)
        self.assertIn("不删除任何文件", self.geass_prompt)

    def test_geass_prompt_governance_keywords(self) -> None:
        """Geass prompt 治理语义关键词辅助（次级断言，不作为通过判据）：无知之幕 /
        契约冻结 / 决策依据 / 排除 / 软回滚。"""
        for keyword in ("无知之幕", "契约", "决策依据", "排除", "软回滚"):
            self.assertIn(keyword, self.geass_prompt, f"Geass prompt 缺治理关键词：{keyword}")

    # ---- 3.2 Homura prompt：语义字段结构 --------------------------------------

    def test_homura_prompt_has_state_write_supreme_power_clause(self) -> None:
        """Homura prompt 含状态写入权唯一归属语义（v2：唯一正式化者 + 执行者不写锚点，
        「状态写入权是最高权力」条款的现行等价表述，见 PROMPT_DIFF M1）。"""
        self.assertIn("唯一被授权把声明正式化为锚点状态", self.homura_prompt)
        self.assertIn("你是唯一正式化者", self.homura_prompt)
        self.assertIn("执行者（agent/subagent）不写锚点", self.homura_prompt)

    def test_homura_prompt_has_v2_anchor_schema_fields(self) -> None:
        """Homura prompt 按 v2 锚点 schema 写入要求（PROMPT_TEST_PLAN T-FIELD-01/05）：
        anchor-header 14 必填字段全序齐全 + 运行态 16 项交接载体保留 + 字段权威指向 schema。"""
        normalized = " ".join(self.homura_prompt.split())
        self.assertIn(
            "id / subject / claim_type / asserted_status / asserted_by / asserted_at / "
            "generation / supersedes / status / body_hash / evidence / authority / "
            "valid_until / provenance",
            normalized,
            "Homura prompt 缺 anchor-header 14 必填字段全序",
        )
        self.assertIn("16 项运行态交接", self.homura_prompt)
        self.assertIn("anchor_header.schema.json", self.homura_prompt)

    def test_homura_prompt_has_structural_sections(self) -> None:
        """Homura prompt（v2）结构段落齐全：角色与写面/输入与责任分界/两种载体/
        机械头合同/IRPSG 人类投影/关系录入/push 合同/写后校验/禁止项。"""
        for section in (
            "角色与写面", "输入与责任分界", "两种载体（严禁混写）",
            "机械头合同（anchor-header）", "IRPSG 人类投影", "关系录入（relations[]）",
            "push 合同", "写后校验、回滚与留痕", "禁止项与引用",
        ):
            self.assertIn(section, self.homura_prompt, f"Homura prompt 缺结构段落：{section}")

    def test_homura_prompt_governance_keywords(self) -> None:
        """Homura prompt（v2）治理语义关键词辅助（次级断言）：无知之幕 / 三值 /
        当前不可判定 / 软回滚（supersedes 新代）/ 写后校验（anchor_validate）/
        IRPSG 人类投影 / relations 关系录入。"""
        for keyword in (
            "无知之幕", "三值", "当前不可判定", "supersedes",
            "anchor_validate", "IRPSG", "relations[]",
        ):
            self.assertIn(keyword, self.homura_prompt, f"Homura prompt 缺治理关键词：{keyword}")

    def test_homura_prompt_has_write_before_decision(self) -> None:
        """Homura prompt 含写前事实支撑判定语义（v2：每次写入须有事实支撑、缺依据即
        escalate / 保持当前不可判定——T0/T1/T2 细节按 PROMPT_DIFF M6 移除）。"""
        self.assertIn("每次写入须有事实支撑", self.homura_prompt)
        self.assertIn("escalate", self.homura_prompt)
        self.assertIn("当前不可判定", self.homura_prompt)


# ---- 4. homura_config 与运行时一致（6.5） ----------------------------------------


class TestHomuraConfigRuntimeAlignment(unittest.TestCase):
    """闭合判据 6.9：homura_config.json 与运行时一致——model 合法（运行时 _spawn_homura
    不显式传 model，走内核全局默认）；tools 为完整治理能力（含 RunCommand），
    仍保留人机信号角色边界。"""

    def setUp(self) -> None:
        self.config = _load_json(_HOMURA_CONFIG_PATH)

    def test_model_valid_and_runtime_aligned(self) -> None:
        """config.model 为合法 provider/model 格式（运行时 _spawn_homura 不显式传
        model、走内核全局默认——config.model 仅声明期望模型，与运行时策略一致）。"""
        model = self.config["model"]
        self.assertIsInstance(model, str)
        self.assertTrue(model.strip(), "model 不得为空")
        self.assertIn("/", model, "model 应为 provider/model 格式（与内核 Model.Ref 对齐）")
        # 与运行时策略一致：config 声明模型 ≠ 显式传参（_spawn_homura 实测不传 model，
        # 见模块0 test_homura_spawned_on_checkpoint assertNotIn("model", spawn_calls)）

    def test_tools_trimmed_to_anchor_scope(self) -> None:
        """完整工具能力（2026-10-30 人类 A 裁决 / spec I13）：Homura 含锚点写入与
        exec/时间/校验能力（RunCommand）；仍保留人机信号角色边界（不含
        AskUserQuestion/NotifyUser）。"""
        tools = self.config["tools"]
        for required in ("Write", "Read", "Grep", "Glob", "RunCommand"):
            self.assertIn(required, tools, f"tools 缺少完整工具能力：{required}")
        for forbidden in ("AskUserQuestion", "NotifyUser"):
            self.assertNotIn(forbidden, tools, f"tools 不应含人机信号工具：{forbidden}")


if __name__ == "__main__":
    unittest.main(verbosity=2)
