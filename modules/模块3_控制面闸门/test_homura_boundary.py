# -*- coding: utf-8 -*-
"""Homura 资源边界拦截 + Homura AgentConfig 结构合法性自测（S2 Task 5 填肉）。

运行方式：在模块目录下执行 `python test_homura_boundary.py`（标准库 unittest）。

验证范围（对应 tasks.md Task 5 5.3/5.5 闭合判据）：
1. A3 资源边界声明层（Homura 锚点条目 + * deny 兜底）：
   - 非 Homura agent（如 executor）写 .anchors/ 锚点文件 → deny
     （compile_declarations + evaluate 双入口断言）；
   - Homura 写 .anchors/ 锚点文件 → allow（具体 agent 声明优先于 * 兜底 deny）；
   - Homura 写 public/ → deny（* 兜底 public/** deny）；
   - glob ** 跨多层匹配；read 动作未声明 → 透传 allow；
   - DEFAULT_DECLARATIONS 含 Homura 锚点 allow 条目与 * deny 兜底条目（5.3 确认）。
2. Homura AgentConfig（agent_config/homura/homura_config.json）结构合法性：
   - 对照 public/interface_stub/U0_kernel_adapter.pyi 的 AgentConfig 形状：
     id/permissions/tools/model 字段齐全，类型正确；
   - permissions 条目为 {agent, action, resource, effect} 四元组，agent 统一
     "homura"，effect ∈ {allow, ask, deny}，action ∈ {read, write, delete, run, *}；
   - deny/allow 覆盖正确：.anchors/** 可读可写、public/** 与 modules/** 只读
     （write/delete 均为 deny，且不存在写 public/modules 的 allow 矛盾条目）；
   - tools 白名单非空且含基本文件操作工具（Write/Read/Grep/Glob）。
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

# Homura AgentConfig 配置位（模块2_状态投影引擎/agent_config/Homura/）
_HOMURA_CONFIG_PATH = os.path.join(
    _PACKAGE_ROOT,
    "模块2_状态投影引擎",
    "agent_config",
    "Homura",
    "Homura_config.json",
)

# 对照 U0 pyi AgentConfig 形状的必填字段
_AGENT_CONFIG_FIELDS = ("id", "permissions", "tools", "model")
# 对齐 resource_boundary_declaration.schema.json 的枚举
_VALID_EFFECTS = {"allow", "ask", "deny"}
_VALID_ACTIONS = {"read", "write", "delete", "run", "*"}


def _context(**overrides: str) -> u3.ActionContext:
    """构造 ActionContext（默认对齐核 permission 三元组 + 会话上下文）。"""
    base: u3.ActionContext = {
        "agent": "executor",
        "action": "write",
        "resource": ".anchors/task1.md",
        "message": "homura-boundary-test",
        "session_id": "sess-homura",
        "request_id": "req-homura",
    }
    base.update(overrides)
    return base


def _load_homura_config() -> dict:
    """读取 Homura AgentConfig 配置（JSON）。"""
    with open(_HOMURA_CONFIG_PATH, encoding="utf-8") as fh:
        return json.load(fh)


# ---- 1. A3 资源边界声明层：Homura 锚点条目生效 ----------------------------------


class TestHomuraBoundary(unittest.TestCase):
    """闭合判据 5.3/5.5：非 Homura agent 写锚点被 A3 拦截 deny；Homura 放行。"""

    def setUp(self) -> None:
        gate._RULE_REGISTRY.clear()
        gate._LEDGER = None
        a3.install_default_declarations()

    def test_non_homura_write_anchor_denied(self) -> None:
        """非 Homura agent（executor）写 .anchors/task1.md → deny
        （* 兜底 deny .anchors/**）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="executor", resource=".anchors/task1.md")),
            "deny",
        )

    def test_homura_write_anchor_allowed(self) -> None:
        """Homura 写 .anchors/task1.md → allow（具体 agent 声明优先于 * 兜底）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource=".anchors/task1.md")),
            "allow",
        )

    def test_non_homura_write_anchor_nested_denied(self) -> None:
        """glob ** 跨多层：executor 写 .anchors/sub/task2.md → deny。"""
        self.assertEqual(
            a3.evaluate(_context(agent="executor", resource=".anchors/sub/task2.md")),
            "deny",
        )

    def test_homura_write_anchor_nested_allowed(self) -> None:
        """Homura 写 .anchors/sub/task2.md → allow（** 跨多层匹配）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource=".anchors/sub/task2.md")),
            "allow",
        )

    def test_homura_write_public_denied(self) -> None:
        """Homura 写 public/ → deny（* 兜底 public/** deny，Geass 域保护）。"""
        self.assertEqual(
            a3.evaluate(_context(agent="Homura", resource="public/schema/x.json")),
            "deny",
        )

    def test_non_homura_read_anchor_passthrough(self) -> None:
        """read 动作未在声明层约束 → 透传 allow（Homura 只读权限由 AgentConfig
        层声明，A3 只拦 write 边界）。"""
        self.assertEqual(
            a3.evaluate(
                _context(agent="executor", action="read", resource=".anchors/task1.md")
            ),
            "allow",
        )

    def test_compile_declarations_decides_anchor_boundary(self) -> None:
        """compile_declarations 编译出的复合规则 decide() 直接断言（任务 5.5：
        用 compile_declarations + evaluate 双入口验证 Homura 锚点边界）。"""
        ruleset = a3.compile_declarations(a3.DEFAULT_DECLARATIONS)
        self.assertEqual(
            ruleset.decide(_context(agent="executor", resource=".anchors/task1.md")),
            "deny",
        )
        self.assertEqual(
            ruleset.decide(_context(agent="Homura", resource=".anchors/task1.md")),
            "allow",
        )

    def test_default_declarations_contain_homura_anchor_rules(self) -> None:
        """DEFAULT_DECLARATIONS 含 Homura 锚点条目（5.3 确认）：Homura allow
        .anchors/** + * deny .anchors/** 兜底，agent 命名大写 Homura。"""
        declarations = a3.DEFAULT_DECLARATIONS
        self.assertIn(
            {
                "agent": "Homura",
                "action": "write",
                "resource": ".anchors/**",
                "effect": "allow",
            },
            declarations,
        )
        self.assertIn(
            {
                "agent": "*",
                "action": "write",
                "resource": ".anchors/**",
                "effect": "deny",
            },
            declarations,
        )


# ---- 2. Homura AgentConfig 结构合法性（对照 U0 pyi AgentConfig） -----------------


class TestHomuraConfigSchema(unittest.TestCase):
    """闭合判据 5.5：homura_config.json 结构合法（字段齐全/枚举合法/覆盖正确）。"""

    def setUp(self) -> None:
        self.config = _load_homura_config()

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

    def test_permission_entries_valid(self) -> None:
        """permissions 条目为 {agent, action, resource, effect} 四元组：字段
        齐全、effect/action 枚举合法、agent 统一 "Homura"、resource 非空。"""
        permissions = self.config["permissions"]
        self.assertTrue(permissions, "permissions 不得为空")
        for entry in permissions:
            for field in ("agent", "action", "resource", "effect"):
                self.assertIn(field, entry, f"permission 条目缺失字段：{field}")
            self.assertEqual(
                entry["agent"], "Homura", "permissions 条目 agent 应统一为 'Homura'"
            )
            self.assertIn(entry["effect"], _VALID_EFFECTS)
            self.assertIn(entry["action"], _VALID_ACTIONS)
            self.assertTrue(
                isinstance(entry["resource"], str) and entry["resource"].strip(),
                "resource 必须为非空字符串",
            )

    def test_allow_deny_coverage(self) -> None:
        """deny/allow 覆盖正确：.anchors/** 可读可写；public/** 与 modules/**
        只读（write/delete 均 deny，且不存在写 public/modules 的 allow 矛盾）。"""
        permissions = self.config["permissions"]
        entries = {
            (entry["action"], entry["resource"]): entry["effect"]
            for entry in permissions
        }

        # 允许：.anchors/** 读写
        self.assertEqual(entries[("read", ".anchors/**")], "allow")
        self.assertEqual(entries[("write", ".anchors/**")], "allow")
        # 允许：public/** 与 modules/** 只读
        self.assertEqual(entries[("read", "public/**")], "allow")
        self.assertEqual(entries[("read", "modules/**")], "allow")
        # 禁止：public/** 与 modules/** 写/删
        self.assertEqual(entries[("write", "public/**")], "deny")
        self.assertEqual(entries[("write", "modules/**")], "deny")
        self.assertEqual(entries[("delete", "public/**")], "deny")
        self.assertEqual(entries[("delete", "modules/**")], "deny")
        # 无矛盾：不存在写 public/modules 的 allow 条目
        self.assertNotEqual(entries.get(("write", "public/**")), "allow")
        self.assertNotEqual(entries.get(("write", "modules/**")), "allow")

    def test_tools_whitelist(self) -> None:
        """tools 白名单非空且含基本文件操作工具（Write/Read/Grep/Glob）。"""
        tools = self.config["tools"]
        self.assertTrue(tools, "tools 白名单不得为空")
        self.assertIsInstance(tools, list)
        for required in ("Write", "Read", "Grep", "Glob"):
            self.assertIn(required, tools, f"tools 白名单缺少基本文件操作工具：{required}")

    def test_config_json_well_formed(self) -> None:
        """配置文件为合法 JSON 且可解析（json.load 已在 setUp 验证）。"""
        self.assertIsInstance(self.config, dict)


if __name__ == "__main__":
    unittest.main(verbosity=2)
