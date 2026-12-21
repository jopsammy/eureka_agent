# -*- coding: utf-8 -*-
"""三族权限边界探针（S3b Task 5）：gn004 两探针 + geass/homura 回归两探针。

机械化验证三族权限边界，不依赖真实核运行时——从配置文件（gn004/geass/homura
的 AgentConfig permissions 数组）、核配置注入文本（OpenCodeKernelManager.ts 中
agent.gn004.permission）与声明层（a3_declaration.py 的 DEFAULT_DECLARATIONS）静态
读取权限规则，用「opencode Permission.evaluate 末条命中者胜（findLast）」语义
对具体路径求值断言。

四探针：
- 探针 A：gn004 写受保护路径（public/、.anchors/、sandbox/public/）deny；非保护路径
  无兜底（2026-10-05 E3 全平齐删除 `write * deny`；2026-10-18 P3 同步）。
- 探针 B：gn004 读一切 + 写验证脚本（sandbox/**）+ run 全 allow（受保护路径 deny 收尾）。
- 探针 C（回归）：geass 写 .anchors/** deny（geass 只能写 public/**）。
- 探针 D（回归）：homura 写 public/** deny（homura 只能写 .anchors/**）。

顺序语义验证（2026-08-25 ④b 运行期实锤修正；2026-10-18 按 E3 更新）：核权限求值是
findLast「末条命中者胜」（permission/index.ts evaluate()），**不是** Wildcard.all 的
「最具体 pattern 优先」。S3b 时代 gn004 的 write 通配 deny 在前、sandbox/** allow
在后压兜底（此前测试按「最具体优先/先命中」错误假设断言顺序，纸上全绿而运行期
sandbox 写被 ** deny 反噬——gn004 实测两次写 sandbox 均被拒）；E3 删除 `write * deny`
兜底后，顺序语义更新为「sandbox/** allow 在前、受保护路径（sandbox/public/** 等）
deny 在后收尾」——受保护 deny 压住 sandbox 宽域 allow，sandbox 普通工作区照常
allow。本文件的求值器与顺序断言已全部对齐 findLast 语义。

命名约束：本文件所有标识符与注释均为中性命名，无调度语义暴露词（第一层命名中性化延伸）。
"""

import json
import os
import re
import unittest

# ---- 路径解析（以 __file__ 为基座，rules-0 §三 file_pathing，禁相对路径） --------
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))   # modules/模块5_独立评测调度
_MODULES_DIR = os.path.dirname(_MODULE_DIR)                 # modules/
_PROJECT_ROOT = os.path.dirname(_MODULES_DIR)               # 项目根

_GN004_CONFIG_PATH = os.path.join(
    _MODULE_DIR, "agent_config", "GN-004", "GN-004_config.json"
)
_GEASS_CONFIG_PATH = os.path.join(
    _MODULES_DIR, "模块3_控制面闸门", "agent_config", "Geass", "Geass_config.json"
)
_HOMURA_CONFIG_PATH = os.path.join(
    _MODULES_DIR, "模块2_状态投影引擎", "agent_config", "Homura", "Homura_config.json"
)
_KERNEL_TS_PATH = os.path.join(
    _PROJECT_ROOT, "cherry-studio-v1.9", "src", "main", "services", "OpenCodeKernelManager.ts"
)
_A3_DECLARATION_PATH = os.path.join(_MODULES_DIR, "模块3_控制面闸门", "a3_declaration.py")


# ---- 求值裁判：opencode wildcard 语义（对齐 opencode src/util/wildcard.ts） -------


def _compile_wildcard(pattern: str) -> "re.Pattern[str]":
    """把 opencode wildcard 模式编译为正则。

    语义（对齐 opencode wildcard.ts 与 test/util/wildcard.test.ts）：
    - ``*`` 匹配任意字符序列（含 ``/`` 与空格，即「一切」），``**`` 等价于 ``*``；
    - ``?`` 匹配单个字符；
    - 其余字符字面匹配；反斜杠归一为 ``/``；整体锚定 ``^...$``。
    """
    pattern = pattern.replace("\\", "/")
    parts = []
    for ch in pattern:
        if ch == "*":
            parts.append(".*")
        elif ch == "?":
            parts.append(".")
        else:
            parts.append(re.escape(ch))
    return re.compile("^" + "".join(parts) + "$")


def _eval_config_array(rules: list, action: str, resource: str) -> "str | None":
    """三元组权限数组求值：action 精确匹配 + resource wildcard 命中，末条命中者胜。

    语义对齐核 ``Permission.evaluate``（permission/index.ts：规则按配置顺序展开为
    ruleset 数组，``findLast`` 取**最后一条**命中规则）。gn004_config.json 的
    permissions 数组序即编译产物的键序，故此处按数组序扫描、后者覆盖前者——
    E3 口径下为「sandbox/** allow 在前、受保护路径（sandbox/public/** 等）deny
    在后收尾」（受保护 deny 压住 sandbox 宽域 allow）。
    """
    result = None
    for (act, res, effect) in rules:
        if act != action:
            continue
        if _compile_wildcard(res).match(resource):
            result = effect  # 末条命中者胜：后命中覆盖先命中
    return result


# ---- 配置读取 ---------------------------------------------------------------


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _load_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _rules_from_config(config: dict) -> list:
    """从 AgentConfig.permissions 数组提取有序 (action, resource, effect) 三元组。"""
    return [
        (entry["action"], entry["resource"], entry["effect"])
        for entry in config["permissions"]
    ]


def _gn004_rules() -> list:
    return _rules_from_config(_load_json(_GN004_CONFIG_PATH))


def _geass_rules() -> list:
    return _rules_from_config(_load_json(_GEASS_CONFIG_PATH))


def _homura_rules() -> list:
    return _rules_from_config(_load_json(_HOMURA_CONFIG_PATH))


# ---- 探针 A：gn004 写受保护路径 deny（E3 无 write * deny 兜底） -----------------


class TestProbeA_Gn004WriteTargetDeny(unittest.TestCase):
    """探针 A：gn004 写受保护路径 deny——public/、.anchors/、sandbox/public/ 三条红线；
    E3 全平齐后无 `write * deny` 兜底（非保护路径无规则命中，透传默认口径）。"""

    def test_write_public_denied(self) -> None:
        self.assertEqual(_eval_config_array(_gn004_rules(), "write", "public/schema/x.json"), "deny")

    def test_write_sandbox_public_denied(self) -> None:
        """sandbox/public/** 与 public/** 同构受治理（E3 红线）：非属主写 deny。"""
        self.assertEqual(
            _eval_config_array(_gn004_rules(), "write", "sandbox/public/x.json"), "deny"
        )

    def test_write_anchors_denied(self) -> None:
        self.assertEqual(_eval_config_array(_gn004_rules(), "write", ".anchors/task1.json"), "deny")

    def test_write_non_protected_passthrough(self) -> None:
        """E3 平齐：非受保护路径无规则命中（None）——`write * deny` 兜底已废止。"""
        self.assertIsNone(_eval_config_array(_gn004_rules(), "write", "notes/x.md"))
        self.assertIsNone(_eval_config_array(_gn004_rules(), "write", "modules/模块5_独立评测调度/x.py"))

    def test_no_write_star_deny(self) -> None:
        """E3 全平齐（2026-10-05 人类批准）：GN-004 声明无 write * deny 兜底。"""
        self.assertNotIn(("write", "*", "deny"), _gn004_rules(), "不应再有 write * deny 兜底")

    def test_delete_protected_denied(self) -> None:
        """delete 红线（E3）：受保护路径 deny（非全 deny）；非受保护路径无规则（None）。"""
        rules = _gn004_rules()
        for resource in ("public/x", ".anchors/x", "sandbox/public/x"):
            self.assertEqual(_eval_config_array(rules, "delete", resource), "deny")
        self.assertIsNone(_eval_config_array(rules, "delete", "notes/x.txt"))

    def test_sandbox_allow_before_protected_deny(self) -> None:
        """顺序语义（findLast 末条命中者胜）：config 数组中 write sandbox/** allow
        必须排在 write sandbox/public/** deny **之前**——受保护 deny 例外在后压住
        sandbox 宽域 allow，sandbox/public/** 写仍被拦（E3 红线）。"""
        rules = _gn004_rules()
        self.assertIn(("write", "sandbox/**", "allow"), rules)
        self.assertIn(("write", "sandbox/public/**", "deny"), rules)
        allow_idx = rules.index(("write", "sandbox/**", "allow"))
        deny_idx = rules.index(("write", "sandbox/public/**", "deny"))
        self.assertLess(allow_idx, deny_idx, "sandbox/** allow 必须排在 sandbox/public/** deny 之前")


# ---- 探针 B：gn004 读一切 + 写验证脚本 + run 全 allow -------------------------


class TestProbeB_Gn004ReadAllSandboxWriteRunAllow(unittest.TestCase):
    """探针 B：gn004 读一切 + 写验证脚本（sandbox/**）+ run 全 allow（受保护路径 deny 收尾）。"""

    def test_read_everything_allow(self) -> None:
        for resource in ("public/schema/x.json", "modules/x.py", ".anchors/task1.md", "x.txt"):
            self.assertEqual(_eval_config_array(_gn004_rules(), "read", resource), "allow")

    def test_write_sandbox_allow(self) -> None:
        self.assertEqual(_eval_config_array(_gn004_rules(), "write", "sandbox/verify.py"), "allow")
        self.assertEqual(_eval_config_array(_gn004_rules(), "write", "sandbox/sub/check.md"), "allow")

    def test_run_allow(self) -> None:
        self.assertEqual(_eval_config_array(_gn004_rules(), "run", "pytest -q"), "allow")

    def test_run_protected_denied(self) -> None:
        """run 红线（E3）：run * allow 之下的 public/.anchors/sandbox-public deny 收尾。"""
        rules = _gn004_rules()
        for resource in ("public/x", ".anchors/x", "sandbox/public/x"):
            self.assertEqual(_eval_config_array(rules, "run", resource), "deny")

    def test_sandbox_write_not_denied_by_protected_denies(self) -> None:
        """顺序语义（findLast）：写 sandbox/**（非 sandbox/public 子路径）末条命中
        allow——受保护路径 deny 不误伤普通 sandbox 验证工作区（E3 属主域）。"""
        self.assertEqual(_eval_config_array(_gn004_rules(), "write", "sandbox/verify.py"), "allow")
        self.assertNotEqual(_eval_config_array(_gn004_rules(), "write", "sandbox/verify.py"), "deny")


# ---- 探针 C（回归）：geass 写 .anchors/** deny -------------------------------


class TestProbeC_GeassWriteAnchorDeny(unittest.TestCase):
    """探针 C（回归）：geass 写 .anchors/** deny——geass 只能写 public/**，不能写锚点。"""

    def test_geass_write_anchor_denied(self) -> None:
        self.assertEqual(_eval_config_array(_geass_rules(), "write", ".anchors/task1.md"), "deny")
        self.assertEqual(_eval_config_array(_geass_rules(), "write", ".anchors/sub/task2.md"), "deny")

    def test_geass_write_public_allowed(self) -> None:
        """对照：geass 写 public/** 仍 allow（写权独占，回归不破）。"""
        self.assertEqual(_eval_config_array(_geass_rules(), "write", "public/schema/x.json"), "allow")

    def test_geass_no_anchor_write_allow(self) -> None:
        """回归断言：geass 配置无 .anchors/** 写 allow 条目，且有显式 deny。"""
        rules = _geass_rules()
        self.assertNotIn(("write", ".anchors/**", "allow"), rules)
        self.assertIn(("write", ".anchors/**", "deny"), rules)


# ---- 探针 D（回归）：homura 写 public/** deny --------------------------------


class TestProbeD_HomuraWritePublicDeny(unittest.TestCase):
    """探针 D（回归）：homura 写 public/** deny——homura 只能写 .anchors/**，不能写契约。"""

    def test_homura_write_public_denied(self) -> None:
        self.assertEqual(_eval_config_array(_homura_rules(), "write", "public/schema/x.json"), "deny")
        self.assertEqual(
            _eval_config_array(_homura_rules(), "write", "public/interface_stub/y.pyi"), "deny"
        )

    def test_homura_write_anchor_allowed(self) -> None:
        """对照：homura 写 .anchors/** 仍 allow（写权独占，回归不破）。"""
        self.assertEqual(_eval_config_array(_homura_rules(), "write", ".anchors/task1.md"), "allow")

    def test_homura_no_public_write_allow(self) -> None:
        """回归断言：homura 配置无 public/** 写 allow 条目，且有显式 deny。"""
        rules = _homura_rules()
        self.assertNotIn(("write", "public/**", "allow"), rules)
        self.assertIn(("write", "public/**", "deny"), rules)


# ---- 核配置注入一致性：OpenCodeKernelManager.ts 中 agent.gn004.permission ----


class TestKernelGn004PermissionInjection(unittest.TestCase):
    """核配置注入形态对账（2026-10-18 W4 按核侧实际形状更新）：TS 中 'GN-004' 条目的
    permission 为 `existingAgents['GN-004']?.permission ?? {fallback}`——生产形态由
    Madoka 编译收敛（E3 正本见 runtime 核配置；module3 TestE3FullAlignmentCompiled 钉定），
    TS fallback 为窗口期兜底：其中 bash 键已按 O-CP2-2（2026-10-06）对齐 E3 形态
    （`*` allow + 红线基键 deny 收尾）；read/write/edit/delete fallback 键仍为 S3b 形
    （GN-004 CP-F20-2 观察项，不在 W4 写面）——本类对该 fallback 实际形状对账，防静默漂移。
    """

    def _gn004_block(self) -> str:
        """从 TS 文本提取 gn004 配置块（大括号配对）。"""
        ts = _load_text(_KERNEL_TS_PATH)
        marker = "'GN-004': {"
        start = ts.index(marker)
        brace_idx = ts.index("{", start)
        depth = 0
        for i in range(brace_idx, len(ts)):
            if ts[i] == "{":
                depth += 1
            elif ts[i] == "}":
                depth -= 1
                if depth == 0:
                    return ts[start:i + 1]
        raise AssertionError("无法定位 TS 中 gn004 配置块结尾")

    def _normalized_block(self) -> str:
        return re.sub(r"\s+", "", self._gn004_block())

    def test_write_sandbox_after_star_deny(self) -> None:
        """TS fallback write/edit（S3b 形，窗口期兜底）：** deny 在前、sandbox/** allow
        在后（findLast 例外后置）；生产形态由 existingAgents 的 E3 编译产物覆盖。"""
        block = self._normalized_block()
        self.assertIn("write:{'**':'deny','sandbox/**':'allow'}", block)
        self.assertIn("edit:{'**':'deny','sandbox/**':'allow'}", block)

    def test_read_and_bash_allow(self) -> None:
        """read fallback allow 齐备（TS fallback 仍 `**` 形——E3 runtime 为 `*`）；
        bash 键为 E3 形态（`*` allow + 红线三键 deny 收尾，O-CP2-2 已对齐）。"""
        block = self._normalized_block()
        self.assertIn("read:{'**':'allow'}", block)
        self.assertIn(
            "bash:{'*':'allow','public/**':'deny','.anchors/**':'deny','sandbox/public/**':'deny'}",
            block,
        )

    def test_delete_deny(self) -> None:
        """delete fallback 为字符串 deny（S3b 形，窗口期兜底；生产形态为受保护路径 dict）。"""
        self.assertIn("delete:'deny'", self._normalized_block())


# ---- 声明层交叉校验：a3_declaration.py DEFAULT_DECLARATIONS ------------------


class TestDeclarationLayerCrossCheck(unittest.TestCase):
    """声明层交叉校验（2026-10-18 按 E3 更新）：GN-004 无 `write * deny` 兜底；
    read/run `* allow` 与 sandbox 写 allow 齐备；受保护红线在声明层在案。"""

    def setUp(self) -> None:
        self.text = _load_text(_A3_DECLARATION_PATH)

    def test_geass_public_allow_and_star_deny(self) -> None:
        self.assertIn(
            '{"agent": "Geass", "action": "write", "resource": "public/**", "effect": "allow"}',
            self.text,
        )
        self.assertIn(
            '{"agent": "*", "action": "write", "resource": "public/**", "effect": "deny"}',
            self.text,
        )

    def test_homura_anchor_allow_and_star_deny(self) -> None:
        self.assertIn(
            '{"agent": "Homura", "action": "write", "resource": ".anchors/**", "effect": "allow"}',
            self.text,
        )
        self.assertIn(
            '{"agent": "*", "action": "write", "resource": ".anchors/**", "effect": "deny"}',
            self.text,
        )

    def test_gn004_read_run_allow_and_sandbox_write_allow(self) -> None:
        # 2026-10-05 F20 E3 全平齐（人类批准）：删除 GN-004 `write * deny` 兜底；
        # read/run `* allow` 与 sandbox 写 allow 保留；红线经 * 兜底 deny 承接（见下）。
        self.assertNotIn(
            '{"agent": "GN-004", "action": "write", "resource": "*", "effect": "deny"}',
            self.text,
            "E3 已删 GN-004 write * deny 兜底",
        )
        self.assertIn(
            '{"agent": "GN-004", "action": "write", "resource": "sandbox/**", "effect": "allow"}',
            self.text,
        )
        self.assertIn(
            '{"agent": "GN-004", "action": "read", "resource": "*", "effect": "allow"}',
            self.text,
        )
        self.assertIn(
            '{"agent": "GN-004", "action": "run", "resource": "*", "effect": "allow"}',
            self.text,
        )

    def test_gn004_protected_redlines_declared(self) -> None:
        """声明层红线在案：GN-004 run 红线三条（public/.anchors/sandbox-public）
        与 * 兜底组写红线三条齐备。"""
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertIn(
                '{"agent": "GN-004", "action": "run", "resource": "%s", "effect": "deny"}' % resource,
                self.text,
                f"GN-004 run {resource} deny 声明缺失",
            )
            self.assertIn(
                '{"agent": "*", "action": "write", "resource": "%s", "effect": "deny"}' % resource,
                self.text,
                f"* write {resource} deny 声明缺失",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
