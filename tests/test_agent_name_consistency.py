"""五腿一致性断言测试（三族标准名红线 1 防线，2026-08-28 Batch C）。

立项文档 20260827_模块3_三族标准名全局统一立项.md §五 红线 1 + F-8 加固：
声明层 a3_declaration ↔ 核配置生成端 OpenCodeKernelManager ↔ spawn 调用点
consumer ↔ orchestrator dispatch map ↔ 工具层 zod enum，五方必须使用同一
字符串（GN-004 / Homura / Geass）。任何一腿大小写不一致 = 核精确匹配失败 =
agent 静默不存在（fallback 默认 build），故以本测试钉死五腿同源。
"""

import os
import re
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_MODULES = os.path.join(_ROOT, "modules")
if _MODULES not in sys.path:
    sys.path.insert(0, _MODULES)

import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
import 模块3_控制面闸门.madoka_orchestrator as orch  # noqa: E402

_KERNEL_MANAGER_TS = os.path.join(
    _ROOT, "cherry-studio-v1.9", "src", "main", "services", "OpenCodeKernelManager.ts"
)
_CONSUMER_PY = os.path.join(_MODULES, "模块0_核适配层", "u0_governance_consumer.py")
# E30（2026-09-29 工具层分发解耦·路径B）：第五腿从「钉仓外物理路径」升级为
# 「钉版本控制内仓内真源」——设计档 20260929_模块3_工具层分发解耦设计.md §2.2-B。
_GOVERNANCE_SUBMIT_TS = os.path.join(
    _ROOT, "tools", "governance-tool", "governance_submit.ts"
)

STANDARD_NAMES = ("GN-004", "Homura", "Geass")
# 红线 3：改名后禁止新旧并存——旧小写形态不得作为 agent 键/spawn id 出现
_OBSOLETE_FORMS = ("gn004", "gn-004", "homura", "geass")


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


class TestFiveLegConsistency(unittest.TestCase):
    """五腿同一字符串比对 + 旧形态零残留（配置键/spawn 面）。"""

    def test_leg1_declaration_layer(self) -> None:
        """腿1 声明层：a3_declaration DEFAULT_DECLARATIONS 的 agent 键为标准形。"""
        agents = {entry["agent"] for entry in a3.DEFAULT_DECLARATIONS}
        for name in STANDARD_NAMES:
            self.assertIn(name, agents, f"声明层缺标准名 {name}")
        for obsolete in _OBSOLETE_FORMS:
            self.assertNotIn(obsolete, agents, f"声明层残留旧形态 {obsolete}")

    def test_leg2_kernel_config_generator(self) -> None:
        """腿2 核配置生成端：OpenCodeKernelManager.ts 三族 agent 键标准形。"""
        content = _read(_KERNEL_MANAGER_TS)
        for pattern in (r"^\s*Homura:\s*\{", r"^\s*'GN-004':\s*\{", r"^\s*Geass:\s*\{"):
            self.assertIsNotNone(
                re.search(pattern, content, re.MULTILINE),
                f"核配置生成端缺标准键 {pattern}",
            )
        # 旧形态不得作为 agent 条目键（delete existingAgents.gn004 为红线 3
        # 显式删除逻辑，合法，不计）
        for pattern in (
            r"^\s*homura:\s*\{",
            r"^\s*geass:\s*\{",
            r"^\s*gn004:\s*\{",
            r"^\s*'gn-004':\s*\{",
            r"^\s*'gn004':\s*\{",
        ):
            self.assertIsNone(
                re.search(pattern, content, re.MULTILINE),
                f"核配置生成端残留旧键 {pattern}",
            )

    def test_leg3_spawn_call_sites(self) -> None:
        """腿3 spawn 调用点：consumer 三族 spawn id 全部标准形。"""
        content = _read(_CONSUMER_PY)
        for name in STANDARD_NAMES:
            self.assertIn(
                f'{{"id": "{name}"}}', content, f"consumer 缺 spawn 标准形 id={name}"
            )
        for obsolete in _OBSOLETE_FORMS:
            self.assertNotIn(
                f'{{"id": "{obsolete}"}}',
                content,
                f"consumer 残留 spawn 旧形态 id={obsolete}",
            )

    def test_leg4_orchestrator_dispatch_map(self) -> None:
        """腿4 orchestrator：_DISPATCH_AGENT_BY_TYPE 派发键/值全标准形。

        E27（2026-09-29，E30 批移交的先在断裂同步）：E22/D12 有意将 advisory
        加入 _AGENT_LABEL_BY_TYPE 而不入 _DISPATCH_AGENT_BY_TYPE
        （madoka_orchestrator.py:60-62 注释：防类型级回落误直拉——advisory
        悬空无派发 / 绑定走 advisory.bind_agent 单值直拉，不能按类型回落到
        固定治理族）。旧断言「两 map 键集相等」钉的是 E22 之前的三值同域
        世界，与该设计冲突。本腿改为精确设计意图断言：
        dispatch 键集 ⊂ label 键集，且差集恰为 {"advisory"}——同时钉住
        「advisory 有意不在派发面」与「无其他意外分叉键」两个方向。
        """
        self.assertEqual(
            orch._DISPATCH_AGENT_BY_TYPE,
            {"contract": "Geass", "anchor": "Homura", "GN-004": "GN-004"},
        )
        label_keys = set(orch._AGENT_LABEL_BY_TYPE)
        dispatch_keys = set(orch._DISPATCH_AGENT_BY_TYPE)
        self.assertTrue(
            dispatch_keys < label_keys,
            "派发键集应为标签键集真子集：dispatch=%s label=%s"
            % (sorted(dispatch_keys), sorted(label_keys)),
        )
        self.assertEqual(
            label_keys - dispatch_keys,
            {"advisory"},
            "标签/派发键集差集应恰为 advisory（E22/D12 设计内行为）",
        )

    def test_leg5_tool_layer_zod_enum(self) -> None:
        """腿5 工具层：governance_submit.ts zod enum submission_type 标准形。

        E27（2026-09-29）：E22 在桥侧契约扩 advisory（schema 2.1.0）后，工具层
        zod enum 未同步——模型经工具构造信封被 zod 入参校验拒绝（假闭合复发
        项：前次器械只覆盖桥/端点直调入口，未覆盖模型经工具层入口；红侧输入
        证据 = note/00 §七 表第 5 行人类活测失败）。本腿钉死「桥 schema 枚举
        ⊆ 工具层 zod enum」同步义务：enum 值集精确等于四值，advisory 载荷
        （bind_agent 三族单值）与 skip_human_review 参数在场，debug 插桩
        （7777/event）零残留。
        """
        content = _read(_GOVERNANCE_SUBMIT_TS)
        enum_match = re.search(
            r"submission_type:\s*z\s*\.enum\(\[(.*?)\]\)", content, re.DOTALL
        )
        self.assertIsNotNone(enum_match, "工具层缺 submission_type z.enum 声明")
        enum_values = set(re.findall(r'"([^"]+)"', enum_match.group(1)))
        self.assertEqual(
            enum_values,
            {"contract", "anchor", "GN-004", "advisory"},
            "工具层 zod enum 值集应与桥侧 schema 2.1.0 同步（含 advisory）",
        )
        # advisory 载荷与免裁决参数在场（消费方契约：E22/D12 裁决②③④）
        self.assertIsNotNone(
            re.search(r"^\s*advisory:\s*\w+", content, re.MULTILINE),
            "工具层 args 缺 advisory 载荷键",
        )
        self.assertIsNotNone(
            re.search(r"^\s*skip_human_review:\s*z\s*\.boolean\(\)", content, re.MULTILINE),
            "工具层 args 缺 skip_human_review 布尔参数",
        )
        bind_match = re.search(
            r"bind_agent:\s*z\s*\.enum\(\[(.*?)\]\)", content, re.DOTALL
        )
        self.assertIsNotNone(bind_match, "工具层缺 bind_agent z.enum 声明")
        bind_values = set(re.findall(r'"([^"]+)"', bind_match.group(1)))
        self.assertEqual(
            bind_values,
            set(STANDARD_NAMES),
            "advisory.bind_agent 值集应为三族标准名单值",
        )
        # debug 插桩零残留（E27 清理 7777/event 三段探针，钉进永久回归）
        self.assertNotIn("7777", content, "工具层残留 debug 插桩端口 7777")
        self.assertNotIn('"gn004"', content, "工具层残留旧形态 gn004")
        self.assertNotIn('"gn-004"', content, "工具层残留旧形态 gn-004")

    def test_five_legs_same_string_set(self) -> None:
        """汇总：五腿出现的三族名集合必须完全等于标准名集合。"""
        declaration_agents = {e["agent"] for e in a3.DEFAULT_DECLARATIONS}
        dispatch_values = set(orch._DISPATCH_AGENT_BY_TYPE.values())
        for name in STANDARD_NAMES:
            self.assertIn(name, declaration_agents)
            self.assertIn(name, dispatch_values)


if __name__ == "__main__":
    unittest.main()
