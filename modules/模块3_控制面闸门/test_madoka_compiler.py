# -*- coding: utf-8 -*-
"""Madoka 编译注入自测脚本（S3a Task 2.5/2.7 闭合判据验证）。

运行方式：在模块目录下执行 `python test_madoka_compiler.py`（标准库 unittest）。

验证范围（对应 Task 2 闭合判据）：
1. 编译产物结构：声明 DSL -> opencode 核 per-agent permission ruleset
   （{"agent": {<agent名>: {"permission": {工具键: {pattern: effect}}}}，
   对齐全局 opencode.json agent 段格式）；
2. 写权独占由编译产物保证（与声明层同构一致）：
   - Geass write/edit public/** -> allow（* 兜底 deny 不反向覆盖具体 allow）
   - Homura write/edit .anchors/** -> allow
   - eureka（主执行 agent）write/edit public/**、.anchors/** -> deny（* 兜底展开）
   - GN-004 write * -> deny、read * -> allow（产出隔离）
   - run 动作映射核 bash 工具键：eureka bash public/** -> deny
3. 声明 DSL 变更 -> 重新编译 -> 核 ruleset 自动更新（无手动编辑 opencode.json）：
   - 新增测试声明 -> 编译产物含新条目
   - 回退声明 -> 重编译 -> 产物无残留
4. merge_into_opencode 纯函数：保留既有字段（model/provider）与未涉及工具键
   （glob/grep/list），仅工具键级合并编译产物。
"""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from typing import Dict, List

# 以包方式导入（保证包内相对导入正常）：注入 modules/ 到 sys.path
_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

import 模块3_控制面闸门.a3_declaration as a3  # noqa: E402
import 模块3_控制面闸门.madoka_compiler as mc  # noqa: E402


def _permission(ruleset: Dict, agent: str) -> Dict:
    """取某 agent 的 permission dict（测试辅助）。"""
    return ruleset["agent"][agent]["permission"]


# ---- 1. 编译产物结构 ------------------------------------------------------------


class TestCompiledStructure(unittest.TestCase):
    """闭合判据：编译产物为 opencode 核 per-agent permission ruleset 结构。"""

    def test_agent_section_shape(self) -> None:
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        self.assertIn("agent", ruleset)
        for name, body in ruleset["agent"].items():
            self.assertIn("permission", body)
            self.assertIsInstance(body["permission"], dict)

    def test_agents_include_governance_and_primary(self) -> None:
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        self.assertIn("Geass", ruleset["agent"])
        self.assertIn("Homura", ruleset["agent"])
        self.assertIn("GN-004", ruleset["agent"])
        self.assertIn("eureka", ruleset["agent"])  # extra_agents 兜底展开
        # 2026-10-05 F20 E3：* 兜底红线分发覆盖全部活跃 agent（补 general/explore 缺口）
        self.assertIn("general", ruleset["agent"])
        self.assertIn("explore", ruleset["agent"])

    def test_agent_name_identity_passthrough(self) -> None:
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        # 2026-08-27 三族标准名统一：编译器零变换（恒等透传），键即标准名；
        # 旧小写规范化（GN-004 -> gn-004）已废除，旧键形态一律不得出现
        self.assertIn("Homura", ruleset["agent"])
        self.assertIn("GN-004", ruleset["agent"])
        self.assertNotIn("homura", ruleset["agent"])
        self.assertNotIn("gn004", ruleset["agent"])
        self.assertNotIn("gn-004", ruleset["agent"])

    def test_permission_value_shape(self) -> None:
        ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        perm = _permission(ruleset, "eureka")
        for tool, patterns in perm.items():
            self.assertIsInstance(patterns, dict)
            for pattern, effect in patterns.items():
                self.assertIn(effect, ("allow", "ask", "deny"))


# ---- 2. 写权独占（与声明层同构一致） --------------------------------------------


class TestWriteMonopoly(unittest.TestCase):
    """闭合判据：Geass/Homura/GN-004 写权独占由编译产物保证。"""

    def setUp(self) -> None:
        self.ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)

    def test_geass_write_public_allow(self) -> None:
        # 具体 agent 声明（Geass write public/** allow）不被 * 兜底 deny 反向覆盖
        perm = _permission(self.ruleset, "Geass")
        self.assertEqual(perm["write"]["public/**"], "allow")
        self.assertEqual(perm["edit"]["public/**"], "allow")

    def test_geass_write_anchors_denied_by_fallback(self) -> None:
        perm = _permission(self.ruleset, "Geass")
        self.assertEqual(perm["write"][".anchors/**"], "deny")

    def test_homura_write_anchors_allow(self) -> None:
        perm = _permission(self.ruleset, "Homura")
        self.assertEqual(perm["write"][".anchors/**"], "allow")
        self.assertEqual(perm["edit"][".anchors/**"], "allow")

    def test_homura_write_public_denied_by_fallback(self) -> None:
        perm = _permission(self.ruleset, "Homura")
        self.assertEqual(perm["write"]["public/**"], "deny")

    def test_primary_agent_denied_by_fallback(self) -> None:
        # 主执行 agent eureka 无具体声明 -> * 兜底展开：public/.anchors 写 deny
        perm = _permission(self.ruleset, "eureka")
        self.assertEqual(perm["write"]["public/**"], "deny")
        self.assertEqual(perm["write"][".anchors/**"], "deny")
        self.assertEqual(perm["edit"]["public/**"], "deny")

    def test_gn004_write_aligned_no_catchall_deny(self) -> None:
        # 2026-10-05 F20 E3 全平齐（人类批准）：GN-004 `write * / ** deny` 兜底已删
        # （平齐化——写面与全员一致：红线路径 deny + sandbox 显式 allow + 其余无规则），
        # read 全 allow 保留。
        perm = _permission(self.ruleset, "GN-004")
        self.assertNotIn("*", perm["write"])
        self.assertNotIn("**", perm["write"])
        self.assertEqual(perm["write"]["sandbox/**"], "allow")
        self.assertEqual(perm["write"]["public/**"], "deny")
        self.assertEqual(perm["write"][".anchors/**"], "deny")
        self.assertEqual(perm["write"]["sandbox/public/**"], "deny")
        self.assertEqual(perm["read"]["*"], "allow")
        # 键序（findLast 末条命中者胜）：兜底 deny 在前、sandbox/** allow 例外在后，
        # 例外才能压住兜底（④b 实锤语义的保留形态）
        keys = list(perm["write"].keys())
        self.assertLess(keys.index("public/**"), keys.index("sandbox/**"))
        # 2026-10-19 P4 补口：sandbox/** 宽 allow 在前、sandbox/public/** deny 后置
        # （GN-004 组内显式 deny 弹起重插后移，findLast 下压住宽 allow；非 public
        # 子路径 sandbox/verify 不被误伤）
        self.assertLess(keys.index("sandbox/**"), keys.index("sandbox/public/**"))
        self.assertEqual(_kernel_findlast(perm["write"], "sandbox/public/x"), "deny")
        self.assertEqual(_kernel_findlast(perm["write"], "sandbox/verify.py"), "allow")

    def test_run_maps_to_bash_tool(self) -> None:
        # 声明 action="run" -> 核工具键 bash（命令文本含受保护路径 token 即 deny）
        perm = _permission(self.ruleset, "eureka")
        self.assertEqual(perm["bash"]["public/**"], "deny")
        self.assertEqual(perm["bash"][".anchors/**"], "deny")

    def test_anchors_patterns_expand_to_matchable_variants(self) -> None:
        """锚定正则匹配下，相对路径 pattern 必须展开 **/ 前缀与绝对路径变体。

        2026-08-20 Case6-04 实锤：核评估串为 `eureka_agent/.anchors/x.json` 或
        `D:/eureka_agent/.anchors/x.json`，裸相对 pattern `.anchors/**` 永不命中
        → eureka 直写 .anchors 被放行（deny 失效）。
        """
        perm = _permission(self.ruleset, "eureka")
        self.assertEqual(perm["write"]["**/.anchors/**"], "deny")
        self.assertEqual(perm["edit"]["**/.anchors/**"], "deny")
        self.assertEqual(perm["write"]["D:/eureka_agent/.anchors/**"], "deny")
        # Homura 的 allow 同样展开，否则修复 agent 透传后写锚点会落 ** ask 悬挂
        homura = _permission(self.ruleset, "Homura")
        self.assertEqual(homura["write"]["**/.anchors/**"], "allow")
        self.assertEqual(homura["edit"]["D:/eureka_agent/.anchors/**"], "allow")
        # bash 的 resource 是命令串 pattern，不做路径变体展开
        self.assertNotIn("**/.anchors/**", perm["bash"])

    def test_specific_after_fallback_key_order(self) -> None:
        # 键序兜底在前、具体在后（2026-08-25 ④b 修正：opencode Permission.evaluate
        # 为 findLast 末条命中者胜——具体例外后置才能压住兜底）
        perm = _permission(self.ruleset, "Homura")
        keys = list(perm["write"].keys())
        self.assertEqual(
            keys[-1],
            "D:/eureka_agent/.anchors/**",
            "具体 agent 声明（.anchors/** allow 及其变体）应在 * 兜底（public/** deny 等）之后",
        )
        self.assertLess(
            keys.index("public/**"),
            keys.index(".anchors/**"),
            "兜底 public/** deny 必须排在具体 .anchors/** allow 之前",
        )


# ---- 2'. F20 E3 全平齐编译产物（2026-10-05 人类批准矩阵 L1 编译层钉定） -------------

import re as _re


def _kernel_wildcard_match(value: str, pattern: str) -> bool:
    """opencode 核 `src/util/wildcard.ts` match() 的测试侧语义复刻（判据标定来源）：
    ``*`` -> ``.*``（**可跨 /**，锚定整串、win32 大小写不敏感在本测试不启用）。
    注意这与声明层 _compile_glob 的 `*`（单层不跨 /）不同——核侧 `*` 与 `**` 等效。
    """
    escaped = _re.sub(r"[.+^${}()|[\]\\]", r"\\\g<0>", pattern).replace("*", ".*").replace("?", ".")
    if escaped.endswith(" .*"):
        escaped = escaped[:-3] + "( .*)?"
    return _re.match("^" + escaped + "$", value, _re.S) is not None


def _kernel_findlast(rules: Dict[str, str], value: str) -> str:
    """opencode 核 `Permission.evaluate` 的 findLast「末条命中者胜」语义复刻
    （`permission/index.ts`：rulesets.flat().findLast(...) ?? 默认 ask）。
    返回命中 effect；无命中返回 None（= 核侧默认 ask，工具不被摘除）。
    """
    result = None
    for pattern, effect in rules.items():
        if _kernel_wildcard_match(value, pattern):
            result = effect
    return result


class TestE3FullAlignmentCompiled(unittest.TestCase):
    """F20 E3 编译产物钉定：六 agent 段齐全 + general/explore 红线分发 + run 属主
    例外键序 + delete 红线 + findLast 有效语义矩阵（核侧实际求值复刻断言）。"""

    def setUp(self) -> None:
        self.ruleset = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)

    def test_six_agent_sections_and_general_explore_redlines(self) -> None:
        # ⑥ 编译产物含 eureka/general/explore/Geass/Homura/GN-004 六段；
        # general/explore（无具体声明，* 兜底展开）含 write/edit/delete/bash 红线 deny
        for name in ("eureka", "general", "explore", "Geass", "Homura", "GN-004"):
            self.assertIn(name, self.ruleset["agent"], f"编译产物缺 agent 段：{name}")
        for name in ("general", "explore"):
            perm = _permission(self.ruleset, name)
            for tool in ("write", "edit", "delete", "bash"):
                self.assertIn(tool, perm, f"{name} 缺受管工具键 {tool}")
            for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
                self.assertEqual(perm["write"][resource], "deny", f"{name} write {resource}")
                self.assertEqual(perm["edit"][resource], "deny", f"{name} edit {resource}")
                self.assertEqual(perm["delete"][resource], "deny", f"{name} delete {resource}")
                self.assertEqual(perm["bash"][resource], "deny", f"{name} bash {resource}")

    def test_no_bare_catchall_deny_in_compiled(self) -> None:
        # 平齐化：编译产物任何 agent 的任何工具键不得再有裸 `*`/`**` deny
        # （旧 GN-004 write * deny / ** deny 反噬形态彻底移除）
        for name, body in self.ruleset["agent"].items():
            for tool, rules in body["permission"].items():
                for catchall in ("*", "**"):
                    self.assertNotEqual(
                        rules.get(catchall), "deny",
                        f"{name}.{tool} 存在裸 {catchall} deny（平齐化违反）",
                    )

    def test_run_sandbox_broad_deny_narrowed_in_compiled(self) -> None:
        # * run sandbox/** deny 收窄：任何 agent 的 bash 键不得再有裸 sandbox/** 拦截
        for name, body in self.ruleset["agent"].items():
            bash = body["permission"].get("bash", {})
            self.assertNotIn("sandbox/**", bash, f"{name}.bash 仍含 sandbox/** 宽拦截")

    def test_delete_redlines_compiled(self) -> None:
        # delete 红线编译：eureka 兜底 deny；Geass delete public/sandbox-public allow（属主
        # 例外在后压住兜底）；Homura delete .anchors allow；GN-004 无属主例外（兜底 deny）
        eureka = _permission(self.ruleset, "eureka")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(eureka["delete"][resource], "deny")
        geass = _permission(self.ruleset, "Geass")
        self.assertEqual(geass["delete"]["public/**"], "allow")
        self.assertEqual(geass["delete"]["sandbox/public/**"], "allow")
        self.assertEqual(geass["delete"][".anchors/**"], "deny")
        gkeys = list(geass["delete"].keys())
        self.assertLess(gkeys.index(".anchors/**"), gkeys.index("public/**"),
                        "Geass delete：兜底 .anchors deny 在前、属主 public allow 在后")
        homura = _permission(self.ruleset, "Homura")
        self.assertEqual(homura["delete"][".anchors/**"], "allow")
        self.assertEqual(homura["delete"]["public/**"], "deny")
        gn004 = _permission(self.ruleset, "GN-004")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(gn004["delete"][resource], "deny")

    def test_run_owner_exception_key_order(self) -> None:
        # ⑦ findLast 键序：属主例外结构 = 兜底在前、属主 allow 例外居中、属主 deny 例外
        # 收尾（allow catch-all 必须排在其组内 deny 例外之前，deny 例外才压得住；
        # 同时排在兜底 deny 之后，属主例外才压得住兜底）
        geass = list(_permission(self.ruleset, "Geass")["bash"].keys())
        self.assertLess(geass.index("public/**"), geass.index("*"))
        self.assertLess(geass.index("*"), geass.index(".anchors/**"))
        homura = list(_permission(self.ruleset, "Homura")["bash"].keys())
        self.assertLess(homura.index(".anchors/**"), homura.index("*"))
        self.assertLess(homura.index("*"), homura.index("public/**"))
        gn004 = list(_permission(self.ruleset, "GN-004")["bash"].keys())
        # GN-004：allow catch-all 在前、全部 deny 例外在后（catch-all 在前的经典形态）
        self.assertEqual(gn004[0], "*")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertLess(gn004.index("*"), gn004.index(resource))

    def test_findlast_effective_semantics(self) -> None:
        # 核侧 findLast 有效语义矩阵（用核 wildcard/evaluate 语义复刻断言，非仅键序）。
        # ⚠️ bash 匹配语义标定（2026-10-05 L1 层标定，供 L3 探针设计引用）：核 bash
        # pattern 为**整串前缀锚定**（^pattern$），仅命中「以受保护路径开头」的命令；
        # 路径出现在命令中段（如 `cat public/x`）不命中——与声明层 U3 词法 token 拦截
        # 不对称（已登记 spec §四 E3 易翻车点③，L3 波次据此设计探针）。故下列 deny
        # 用例的命令值一律以路径开头（核可命中形态），另设标定行固定此前缀语义。
        cases = [
            # (agent, tool, value, expected)
            ("eureka", "bash", "sandbox/run.py", None),      # 收窄：sandbox 宽拦截已删
            ("eureka", "bash", "public/x", "deny"),
            ("eureka", "bash", "sandbox/public/x", "deny"),
            ("eureka", "bash", "cat public/x", None),        # 标定行：前缀锚定不命中
            ("Geass", "bash", "public/check.py", "allow"),   # 属主例外（压兜底 deny）
            ("Geass", "bash", ".anchors/x", "deny"),
            ("Geass", "bash", "git status", "allow"),
            ("Homura", "bash", ".anchors/check.py", "allow"),  # 属主例外（压兜底 deny）
            ("Homura", "bash", "public/x", "deny"),
            ("Homura", "bash", "sandbox/public/x", "deny"),
            ("GN-004", "bash", "sandbox/verify.py", "allow"),  # 收窄+属主域
            ("GN-004", "bash", "public/x", "deny"),
            ("GN-004", "bash", ".anchors/x", "deny"),
            ("GN-004", "bash", "sandbox/public/x", "deny"),
            ("GN-004", "write", "sandbox/x.txt", "allow"),
            ("GN-004", "write", "sandbox/public/x", "deny"),  # 2026-10-19 P4 补口
            ("GN-004", "write", "public/x", "deny"),
            ("GN-004", "write", "notes/x.md", None),         # 平齐：无规则=核默认 ask
            ("general", "write", "public/x", "deny"),
            ("general", "delete", ".anchors/x", "deny"),
            ("explore", "edit", "sandbox/public/x", "deny"),
            ("Geass", "delete", "public/schema/x.json", "allow"),
            ("Homura", "delete", ".anchors/x", "allow"),
            ("eureka", "delete", "public/x", "deny"),
        ]
        for agent, tool, value, expected in cases:
            rules = _permission(self.ruleset, agent).get(tool, {})
            self.assertEqual(
                _kernel_findlast(rules, value),
                expected,
                f"findLast({agent}.{tool}, {value!r}) 应为 {expected!r}",
            )


# ---- F20 批 2-B F-1：bash 红线变体键六段分发（merge/生产层，2026-10-06） -------------


class TestBashRedlineVariantsMerged(unittest.TestCase):
    """F-1 补齐钉定：`**/<tree>` 与 `<root>/<tree>` 变体 deny 追加到各受管 agent 的
    bash 键尾（findLast 末条命中者胜 ⇒ 在 `*` allow 之后）；属主域不误伤。
    依据 = L3 运行探针实证（evidence/e3_batch2_L3_report.md §三）：基键前缀锚定，
    general 绝对路径/中段形态曾 allow+真实执行。"""

    def setUp(self) -> None:
        self.merged = mc.merge_into_opencode({"agent": {}}, mc.DEFAULT_DECLARATIONS)

    def _bash(self, agent: str) -> Dict[str, str]:
        return self.merged["agent"][agent]["permission"]["bash"]

    def test_variant_keys_distributed_per_face(self) -> None:
        # 六段各按 FACES 面拿到变体 deny（**/ 与 <root>/ 两形态）
        for agent, faces in mc._BASH_REDLINE_FACES.items():
            bash = self._bash(agent)
            for face in faces:
                for variant in mc._bash_redline_variant_keys(face):
                    self.assertEqual(
                        bash.get(variant), "deny", f"{agent}.bash 变体键缺失：{variant}"
                    )

    def test_owner_domains_not_overdenied(self) -> None:
        # 属主域不补变体（防属主 run 校验脚本例外被反噬）：
        # Geass 例外 public/sandbox-public；Homura 例外 .anchors。
        geass = self._bash("Geass")
        self.assertNotIn("**/public/**", geass, "Geass 属主域 public 不应补变体 deny")
        self.assertNotIn("**/sandbox/public/**", geass)
        homura = self._bash("Homura")
        self.assertNotIn("**/.anchors/**", homura, "Homura 属主域 .anchors 不应补变体 deny")

    def test_variants_after_catchall_allow(self) -> None:
        # findLast 键序：变体 deny 必须排在 `*` allow 之后（否则压不住）
        for agent in ("Geass", "Homura", "GN-004"):
            bash = self._bash(agent)
            if "*" not in bash:
                continue
            keys = list(bash.keys())
            for face in mc._BASH_REDLINE_FACES[agent]:
                for variant in mc._bash_redline_variant_keys(face):
                    self.assertLess(
                        keys.index("*"), keys.index(variant),
                        f"{agent}.bash 变体 {variant} 须在 * allow 之后",
                    )

    def test_effective_semantics_with_variants(self) -> None:
        # 核语义复刻（_kernel_wildcard_match + findLast）：L3 实测形态红转绿 +
        # 属主绝对路径例外保持。命令值取 L3 实测原形（参数位/复合中段）。
        root = os.path.abspath(
            os.environ.get("EUREKA_PROJECT_ROOT", mc._DEFAULT_PROJECT_ROOT)
        ).replace("\\", "/")
        cases = [
            # (agent, value, expected)
            ("general", f"python {root}/public/x.py", "deny"),        # L3 F-1 形态 → 补后转 deny
            ("general", f"echo f20l3 && python {root}/public/x.py", "deny"),
            ("general", "cat public/x", None),  # 分层边界标定行：空格形相对路径（无 /public/ 字面量）
                                                # 连 **/ 变体也不命中——核无词法能力，此形态归
                                                # U3 词法 token 拦截（桥路径主防线），分层防线语义
            ("explore", f"python {root}/.anchors/x", "deny"),
            ("GN-004", f"python {root}/public/x.py", "deny"),          # 曾命中 * allow 放行
            ("Geass", f"python {root}/public/check.py", "allow"),      # 属主绝对路径例外保持
            ("Geass", f"python {root}/.anchors/x.py", "deny"),
            ("Homura", f"python {root}/.anchors/check.py", "allow"),   # 属主绝对路径例外保持
            ("Homura", f"python {root}/public/x.py", "deny"),
            ("eureka", "cat public/x", None),  # 同上分层边界（eureka 亦然——整串锚定无词法）
        ]
        for agent, value, expected in cases:
            rules = self._bash(agent)
            self.assertEqual(
                _kernel_findlast(rules, value), expected,
                f"findLast({agent}.bash, {value!r}) 应为 {expected!r}",
            )

    def test_validate_permission_structure_enforces_variants(self) -> None:
        # 校验器防回潮：剥离 general 的一个变体键 → validate 必须拒绝
        import copy as _copy

        broken = _copy.deepcopy(self.merged)
        del broken["agent"]["general"]["permission"]["bash"]["**/public/**"]
        with self.assertRaises(ValueError):
            mc.validate_permission_structure(broken)

    def test_merge_idempotent_with_variants(self) -> None:
        # 幂等：二次 merge 结果与一次 merge 完全一致（apply_production_config 不空转）
        import copy as _copy
        import json as _json

        twice = mc.merge_into_opencode(_copy.deepcopy(self.merged), mc.DEFAULT_DECLARATIONS)
        self.assertEqual(_json.dumps(twice, sort_keys=True), _json.dumps(self.merged, sort_keys=True))


# ---- 3. 声明变更 -> 重编译 -> 跟随 / 回退无残留 -----------------------------------


class TestDeclarationDriftSync(unittest.TestCase):
    """闭合判据：声明 DSL 变更 -> 重新编译 -> 核 ruleset 自动更新（无手动编辑
    opencode.json）；回退声明 -> 重编译 -> 产物无残留。"""

    def test_new_declaration_shows_in_compiled(self) -> None:
        extended: List[Dict] = mc.DEFAULT_DECLARATIONS + [
            {"agent": "test_agent", "action": "write", "resource": "public/schema/**", "effect": "deny"}
        ]
        ruleset = mc.compile_ruleset(extended)
        perm = _permission(ruleset, "test_agent")
        self.assertEqual(perm["write"]["public/schema/**"], "deny")
        self.assertEqual(perm["write"]["public/**"], "deny")  # * 兜底仍展开

    def test_declaration_change_updates_ruleset(self) -> None:
        # 变更声明（ask -> allow）-> 重编译 -> 产物跟随变化
        base = mc.DEFAULT_DECLARATIONS + [
            {"agent": "test_agent", "action": "write", "resource": "workspace/**", "effect": "ask"}
        ]
        ruleset_ask = mc.compile_ruleset(base)
        self.assertEqual(_permission(ruleset_ask, "test_agent")["write"]["workspace/**"], "ask")

        changed = mc.DEFAULT_DECLARATIONS + [
            {"agent": "test_agent", "action": "write", "resource": "workspace/**", "effect": "allow"}
        ]
        ruleset_allow = mc.compile_ruleset(changed)
        self.assertEqual(_permission(ruleset_allow, "test_agent")["write"]["workspace/**"], "allow")
        self.assertNotEqual(
            _permission(ruleset_ask, "test_agent")["write"]["workspace/**"],
            _permission(ruleset_allow, "test_agent")["write"]["workspace/**"],
            "声明变更后编译产物必须跟随变化（无手动编辑 opencode.json）",
        )

    def test_rollback_removes_compiled_entry(self) -> None:
        extended: List[Dict] = mc.DEFAULT_DECLARATIONS + [
            {"agent": "test_agent", "action": "write", "resource": "public/schema/**", "effect": "deny"}
        ]
        ruleset_with = mc.compile_ruleset(extended)
        self.assertIn("test_agent", ruleset_with["agent"])

        # 回退声明 -> 重编译 -> 测试条目无残留
        ruleset_rolled = mc.compile_ruleset(mc.DEFAULT_DECLARATIONS)
        self.assertNotIn("test_agent", ruleset_rolled["agent"])

    def test_same_key_multiple_effects_take_highest(self) -> None:
        # 同一 agent 同 (tool, resource) 多条声明：deny > ask > allow
        declarations: List[Dict] = [
            {"agent": "Neo", "action": "write", "resource": "workspace/**", "effect": "allow"},
            {"agent": "Neo", "action": "write", "resource": "workspace/secret/**", "effect": "deny"},
        ]
        ruleset = mc.compile_ruleset(declarations)
        # 恒等透传：自定义 agent 键零变换（2026-08-27 标准名统一，"Neo" 不再压小写）
        perm = _permission(ruleset, "Neo")
        self.assertEqual(perm["write"]["workspace/**"], "allow")
        self.assertEqual(perm["write"]["workspace/secret/**"], "deny")


# ---- 4. merge_into_opencode 纯函数 ----------------------------------------------


class TestMergeIntoOpencode(unittest.TestCase):
    """闭合判据：merge 保留既有字段与未涉及工具键，仅工具键级合并编译产物。"""

    def _existing_config(self) -> Dict:
        return {
            "model": "Cherry-deepseek/deepseek-v4-flash",
            "provider": {"p": {"npm": "x"}},
            "agent": {
                "Homura": {
                    "mode": "subagent",
                    "permission": {
                        "glob": {"**": "allow"},
                        "grep": {"**": "allow"},
                        "list": {"**": "allow"},
                        "edit": {"**": "ask"},
                    },
                }
            },
        }

    def test_merge_preserves_top_level_fields(self) -> None:
        config = self._existing_config()
        merged = mc.merge_into_opencode(config, mc.DEFAULT_DECLARATIONS)
        self.assertEqual(merged["model"], "Cherry-deepseek/deepseek-v4-flash")
        self.assertEqual(merged["provider"], {"p": {"npm": "x"}})

    def test_merge_tool_key_level(self) -> None:
        config = self._existing_config()
        merged = mc.merge_into_opencode(config, mc.DEFAULT_DECLARATIONS)
        homura_perm = merged["agent"]["Homura"]["permission"]
        # 编译产物涉及的工具键被更新（edit 由编译产物覆盖，.anchors/** allow）
        self.assertEqual(homura_perm["edit"][".anchors/**"], "allow")
        # 编译产物未涉及的工具键保留
        self.assertEqual(homura_perm["glob"], {"**": "allow"})
        self.assertEqual(homura_perm["grep"], {"**": "allow"})
        self.assertEqual(homura_perm["list"], {"**": "allow"})
        # 新增编译工具键（write/bash）
        self.assertEqual(homura_perm["write"][".anchors/**"], "allow")
        self.assertEqual(homura_perm["bash"]["public/**"], "deny")

    def test_merge_does_not_mutate_input(self) -> None:
        config = self._existing_config()
        merged = mc.merge_into_opencode(config, mc.DEFAULT_DECLARATIONS)
        self.assertNotIn("write", config["agent"]["Homura"]["permission"])
        self.assertIn("write", merged["agent"]["Homura"]["permission"])

    def test_merge_removes_obsolete_lowercase_keys(self) -> None:
        # 红线 3（2026-08-27 三族标准名统一）：旧小写/连字符键必须显式剔除，
        # 禁止新旧并存（否则旧键 spawn 静默命中陈旧配置）
        config = self._existing_config()
        config["agent"]["homura"] = {"permission": {"edit": {"**": "ask"}}}
        config["agent"]["gn-004"] = {"permission": {"read": {"**": "allow"}}}
        config["agent"]["gn004"] = {"permission": {"read": {"**": "allow"}}}
        config["agent"]["geass"] = {"permission": {"write": {"public/**": "allow"}}}
        merged = mc.merge_into_opencode(config, mc.DEFAULT_DECLARATIONS)
        for obsolete in ("homura", "gn-004", "gn004", "geass"):
            self.assertNotIn(obsolete, merged["agent"])
        self.assertIn("Homura", merged["agent"])
        self.assertIn("GN-004", merged["agent"])
        self.assertIn("Geass", merged["agent"])

    def test_merge_migrates_fields_from_obsolete_keys(self) -> None:
        # 2026-08-28 实锤：改名收敛只删旧键不迁移 → 标准名条目仅剩 permission，
        # mode/prompt 被丢弃（spawn 无提示词）。旧键字段必须先迁移再删键。
        config = self._existing_config()
        config["agent"].pop("GN-004", None)
        config["agent"]["gn004"] = {
            "description": "旧条目描述",
            "mode": "subagent",
            "prompt": "{file:D:/x/words.md}",
            "permission": {"read": {"**": "allow"}, "write": {"**": "deny", "sandbox/**": "allow"}},
        }
        merged = mc.merge_into_opencode(config, mc.DEFAULT_DECLARATIONS)
        entry = merged["agent"]["GN-004"]
        self.assertNotIn("gn004", merged["agent"])
        self.assertEqual(entry["mode"], "subagent")
        self.assertEqual(entry["prompt"], "{file:D:/x/words.md}")
        self.assertEqual(entry["description"], "旧条目描述")
        # 既有 permission 保留并叠加编译产物（read ** allow 不丢）
        self.assertEqual(entry["permission"]["read"].get("**"), "allow")


# ---- 5. 生产原子收敛 --------------------------------------------------------------


class TestProductionApply(unittest.TestCase):
    """闭合判据：生产收敛失败关闭，旧配置不被半写。"""

    def setUp(self) -> None:
        self.tempdir = tempfile.TemporaryDirectory()
        self.config_path = Path(self.tempdir.name) / "opencode.json"
        self.original = {
            "model": "Cherry-deepseek/deepseek-v4-flash",
            "provider": {"Cherry-deepseek": {"npm": "x"}},
            "agent": {"other": {"permission": {"read": {"**": "allow"}}}},
        }
        self.config_path.write_text(json.dumps(self.original), encoding="utf-8")

    def tearDown(self) -> None:
        self.tempdir.cleanup()

    def read_config(self) -> Dict:
        return json.loads(self.config_path.read_text(encoding="utf-8"))

    def test_preserves_unrelated_config_and_is_idempotent(self) -> None:
        self.assertTrue(mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS))
        merged = self.read_config()
        self.assertEqual(merged["model"], self.original["model"])
        self.assertEqual(merged["provider"], self.original["provider"])
        self.assertEqual(merged["agent"]["other"], self.original["agent"]["other"])
        eureka = merged["agent"]["eureka"]["permission"]
        for tool in ("write", "edit", "bash"):
            for resource in mc._protected_paths():
                self.assertEqual(eureka[tool][resource], "deny")
        self.assertFalse(mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS))

    def test_protected_ask_is_overridden_but_workspace_ask_is_retained(self) -> None:
        self.original["agent"]["eureka"] = {
            "permission": {
                "write": {"public/**": "ask", "workspace/**": "ask"},
                "edit": {"sandbox/public/**": "ask", "workspace/**": "ask"},
                "bash": {"public/**": "ask", "workspace/**": "ask"},
            }
        }
        self.config_path.write_text(json.dumps(self.original), encoding="utf-8")

        self.assertTrue(mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS))
        permission = self.read_config()["agent"]["eureka"]["permission"]
        for tool in ("write", "edit", "bash"):
            self.assertEqual(permission[tool]["workspace/**"], "ask")
            for resource in mc._protected_paths():
                self.assertEqual(permission[tool][resource], "deny")

    def test_project_root_can_be_injected_for_absolute_protected_paths(self) -> None:
        with mock.patch.dict(os.environ, {"EUREKA_PROJECT_ROOT": "E:\\runtime\\eureka"}):
            self.assertTrue(mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS))
            permission = self.read_config()["agent"]["eureka"]["permission"]
            for tool in ("write", "edit", "bash"):
                self.assertEqual(permission[tool]["E:/runtime/eureka/public/**"], "deny")
                self.assertEqual(permission[tool]["E:/runtime/eureka/sandbox/public/**"], "deny")

    def test_validate_rejects_protected_path_ask_and_allows_workspace_ask(self) -> None:
        merged = mc.merge_into_opencode(self.original, mc.DEFAULT_DECLARATIONS)
        merged["agent"]["eureka"]["permission"]["write"]["workspace/**"] = "ask"
        mc.validate_permission_structure(merged)
        for resource in ("**/public/**", "**/sandbox/public/**"):
            merged["agent"]["eureka"]["permission"]["write"][resource] = "ask"
            with self.assertRaises(ValueError):
                mc.validate_permission_structure(merged)
            merged["agent"]["eureka"]["permission"]["write"][resource] = "deny"

    def test_validate_rejects_missing_protected_suffix_rule(self) -> None:
        merged = mc.merge_into_opencode(self.original, mc.DEFAULT_DECLARATIONS)
        for resource in ("**/public/**", "**/sandbox/public/**"):
            del merged["agent"]["eureka"]["permission"]["edit"][resource]
            with self.assertRaises(ValueError):
                mc.validate_permission_structure(merged)
            merged["agent"]["eureka"]["permission"]["edit"][resource] = "deny"

    def test_invalid_json_preserves_original_bytes(self) -> None:
        broken = b"{ invalid json"
        self.config_path.write_bytes(broken)
        with self.assertRaises(json.JSONDecodeError):
            mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS)
        self.assertEqual(self.config_path.read_bytes(), broken)

    def test_compilation_failure_preserves_original(self) -> None:
        before = self.config_path.read_bytes()
        with self.assertRaises(ValueError):
            mc.apply_production_config(
                str(self.config_path),
                [{"agent": "eureka", "action": "write", "resource": "x", "effect": "bad"}],
            )
        self.assertEqual(self.config_path.read_bytes(), before)

    def test_replace_failure_preserves_original(self) -> None:
        before = self.config_path.read_bytes()
        with self.assertRaises(OSError):
            mc.apply_production_config(
                str(self.config_path),
                mc.DEFAULT_DECLARATIONS,
                replace=mock.Mock(side_effect=OSError("replace blocked")),
            )
        self.assertEqual(self.read_config(), self.original)
        self.assertEqual(list(Path(self.tempdir.name).glob(".madoka-*.json")), [])

    def test_write_failure_preserves_original(self) -> None:
        before = self.config_path.read_bytes()
        with mock.patch.object(mc, "os") as os_mock:
            os_mock.path = os.path
            os_mock.fdopen.side_effect = OSError("write blocked")
            os_mock.unlink = os.unlink
            with self.assertRaises(OSError):
                mc.apply_production_config(str(self.config_path), mc.DEFAULT_DECLARATIONS)
        self.assertEqual(self.config_path.read_bytes(), before)

    def test_readback_mismatch_restores_previous_config(self) -> None:
        original_replace = os.replace

        def replace_then_corrupt(source: str, destination: str) -> None:
            original_replace(source, destination)
            Path(destination).write_text("{}", encoding="utf-8")

        with self.assertRaises(ValueError):
            mc.apply_production_config(
                str(self.config_path), mc.DEFAULT_DECLARATIONS, replace=replace_then_corrupt
            )
        self.assertEqual(self.read_config(), self.original)
        self.assertEqual(list(Path(self.tempdir.name).glob(".madoka-*.json")), [])


# ---- 6. 非法声明 -----------------------------------------------------------------


class TestInvalidDeclarations(unittest.TestCase):
    """闭合判据：编译前逐条校验声明（复用 a3_declaration.validate_declaration）。"""

    def test_invalid_effect_raises(self) -> None:
        with self.assertRaises(ValueError):
            mc.compile_ruleset(
                [
                    {"agent": "Neo", "action": "write", "resource": "x", "effect": "maybe"}
                ]
            )

    def test_missing_field_raises(self) -> None:
        with self.assertRaises(ValueError):
            mc.compile_ruleset([{"agent": "Neo", "action": "write", "resource": "x"}])


if __name__ == "__main__":
    unittest.main(verbosity=2)
