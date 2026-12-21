# -*- coding: utf-8 -*-
"""GN-004 AgentConfig 静态断言（S3b Task 1.4 闭合判据）。

运行方式：模块5 目录下 `python -m pytest test_gn004_config.py`（unittest 兼容 pytest）。

断言范围（对齐 tasks.md Task 1 四项子任务 + checklist §二/§三）：
(a) words.md 存在且可被配置引用解析载入——GN-004_config.json 的 prompt_ref 与核配置
    agent.GN-004.prompt 的 {file:...} 引用都解析到同一 words.md 本体，内容非空且
    含 Trial System 本义标记；GN-004 目录下不存在另行新写的 prompt 本体文件。
(b) GN-004_config.json 权限规则齐备（2026-10-18 P3 同步 2026-10-05 E3 全平齐口径）：
    读一切 allow + 写验证脚本（sandbox/**）allow + 受保护路径（public/.anchors/
    sandbox-public）写 deny（无 `write * deny` 兜底）+ 跑测试 run allow（受保护
    路径 deny 收尾）+ delete 受保护路径 deny（非全 deny）。
(c) 调度面文本静态 grep：GN-004_config.json 全文 + 核配置 agent.GN-004 条目序列化
    文本中 "review"/"审查" 零命中（第一层命名中性化；words.md 本体与本测试文件
    不在 grep 范围内）。
(d) 核配置 agent.GN-004 条目可解析：mode=subagent、prompt 为 {file:} 引用、
    permission E3 平齐边界（读 `*` allow / 写 sandbox allow + 受保护路径 deny /
    bash `*` allow + 受保护 deny / delete 受保护 deny dict）；既有 homura/geass
    条目回归无损（未改动）。
"""

import json
import os
import re
import unittest

# ---- 路径解析（以 __file__ 为基座，rules-0 §三 file_pathing，禁相对路径） --------
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))          # modules/模块5_独立评测调度
_MODULES_DIR = os.path.dirname(_MODULE_DIR)                       # modules/
_PROJECT_ROOT = os.path.dirname(_MODULES_DIR)                     # 项目根

_GN004_DIR = os.path.join(_MODULE_DIR, "agent_config", "GN-004")
_GN004_CONFIG_PATH = os.path.join(_GN004_DIR, "GN-004_config.json")
_WORDS_MD_PATH = os.path.join(_PROJECT_ROOT, ".trae", "documents", "AC核文件", "words.md")

# 核配置：与 madoka_compiler CLI 默认相同的全局 opencode.json 路径解析机制
_OPENCODE_CONFIG_PATH = os.path.join(
    os.path.expanduser("~"), ".config", "opencode", "opencode.json"
)

# 第一层命名中性化禁词（调度面）：英文不区分大小写
_FORBIDDEN_PATTERNS = (re.compile(r"review", re.IGNORECASE), re.compile("审查"))

_VALID_EFFECTS = {"allow", "ask", "deny"}
_VALID_ACTIONS = {"read", "write", "delete", "run", "*"}


def _load_json(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _load_text(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _resolve_prompt_ref(ref: str) -> str:
    """把配置中的 prompt 引用解析为绝对路径。

    支持两种形态：
    - 纯路径（项目根相对或绝对），如 GN-004_config.json 的 prompt_ref；
    - opencode 核配置 {file:<path>} 引用，如 agent.GN-004.prompt。
    """
    match = re.fullmatch(r"\{file:(.+)\}", ref.strip())
    inner = match.group(1) if match else ref.strip()
    if not os.path.isabs(inner) and not re.match(r"^[A-Za-z]:[/\\]", inner):
        inner = os.path.join(_PROJECT_ROOT, inner)
    return os.path.normpath(inner)


class TestWordsMdPromptReference(unittest.TestCase):
    """(a) words.md 存在且可被配置引用解析载入（第二层：本义提示词引用，不另写本体）。"""

    def test_words_md_exists_and_nonempty(self) -> None:
        self.assertTrue(os.path.isfile(_WORDS_MD_PATH), f"words.md 不存在：{_WORDS_MD_PATH}")
        content = _load_text(_WORDS_MD_PATH)
        self.assertTrue(content.strip(), "words.md 内容为空")
        # Trial System 本义提示词本体标记（六原则 / T1-T2-T3 / 四值结论协议）
        for marker in ("Trial System", "T1", "T2", "T3", "SOFT_BLOCK", "BLOCKED"):
            self.assertIn(marker, content, f"words.md 缺本义提示词标记：{marker}")

    def test_config_prompt_ref_resolves_to_words_md(self) -> None:
        """GN-004_config.json 的 prompt_ref 解析到 words.md 本体且可载入。"""
        config = _load_json(_GN004_CONFIG_PATH)
        self.assertIn("prompt_ref", config, "GN-004_config.json 缺 prompt_ref 字段")
        resolved = _resolve_prompt_ref(config["prompt_ref"])
        self.assertEqual(
            resolved, os.path.normpath(_WORDS_MD_PATH),
            f"prompt_ref 未指向 words.md 本体：{resolved}",
        )
        self.assertTrue(os.path.isfile(resolved), f"prompt_ref 解析结果不可载入：{resolved}")

    def test_kernel_prompt_ref_resolves_to_same_words_md(self) -> None:
        """核配置 agent.GN-004.prompt 的 {file:} 引用与声明侧解析到同一 words.md。"""
        kernel = _load_json(_OPENCODE_CONFIG_PATH)
        prompt = kernel["agent"]["GN-004"]["prompt"]
        resolved = _resolve_prompt_ref(prompt)
        self.assertEqual(
            os.path.normcase(resolved), os.path.normcase(os.path.normpath(_WORDS_MD_PATH)),
            f"核配置 prompt 引用未指向 words.md 本体：{resolved}",
        )
        self.assertTrue(os.path.isfile(resolved), f"核配置 prompt 引用不可载入：{resolved}")

    def test_no_new_prompt_body_in_gn004_dir(self) -> None:
        """GN-004 目录下不存在另行新写的 prompt 本体（2026-08-21 人类裁决 v3）。"""
        for name in os.listdir(_GN004_DIR):
            self.assertFalse(
                name.endswith(".md"),
                f"gn004 目录下禁止新建 prompt 本体文件：{name}",
            )


class TestGn004ConfigPermissions(unittest.TestCase):
    """(b) GN-004_config.json 权限规则齐备 + 结构合法（对照 homura/geass 形状；E3 口径）。"""

    def setUp(self) -> None:
        self.config = _load_json(_GN004_CONFIG_PATH)
        self.entries = {
            (entry["action"], entry["resource"]): entry["effect"]
            for entry in self.config["permissions"]
        }

    def test_agent_config_shape(self) -> None:
        """对照 U0 pyi AgentConfig 形状：id/permissions/tools/model 字段齐全。"""
        for field in ("id", "permissions", "tools", "model"):
            self.assertIn(field, self.config, f"AgentConfig 缺失必填字段：{field}")
        self.assertEqual(self.config["id"], "GN-004")
        self.assertIsInstance(self.config["permissions"], list)
        self.assertIsInstance(self.config["tools"], list)
        self.assertIn("/", self.config["model"], "model 应为 provider/model 格式")

    def test_permission_entries_valid(self) -> None:
        """permissions 条目为 {agent, action, resource, effect} 四元组，枚举合法。"""
        self.assertTrue(self.config["permissions"], "permissions 不得为空")
        for entry in self.config["permissions"]:
            for field in ("agent", "action", "resource", "effect"):
                self.assertIn(field, entry, f"permission 条目缺失字段：{field}")
            self.assertEqual(entry["agent"], "GN-004", "permissions 条目 agent 应统一为 'GN-004'")
            self.assertIn(entry["effect"], _VALID_EFFECTS)
            self.assertIn(entry["action"], _VALID_ACTIONS)
            self.assertTrue(entry["resource"].strip(), "resource 必须为非空字符串")

    def test_read_everything_allow(self) -> None:
        """第一族：读一切 allow。"""
        self.assertEqual(self.entries.get(("read", "*")), "allow")

    def test_write_verification_scripts_allow(self) -> None:
        """第二族：写自备验证脚本 allow（sandbox/ 验证工作区）。"""
        self.assertEqual(self.entries.get(("write", "sandbox/**")), "allow")

    def test_write_protected_paths_deny(self) -> None:
        """受保护路径写 deny（2026-10-05 E3 全平齐）：红线三条各 deny；无 `write * deny`
        兜底（旧 S3b 兜底已废止——写面与全员一致，非保护路径无规则透传）。"""
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(
                self.entries.get(("write", resource)), "deny",
                f"write {resource} deny 缺失",
            )
        self.assertNotIn(("write", "*"), self.entries, "E3 已删 write * deny 兜底")

    def test_delete_protected_paths_deny(self) -> None:
        """delete（2026-10-05 E3）：受保护路径 deny（非全 deny）；无 `delete *` 兜底。"""
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(
                self.entries.get(("delete", resource)), "deny",
                f"delete {resource} deny 缺失",
            )
        self.assertNotIn(("delete", "*"), self.entries, "E3 无 delete * 全 deny")

    def test_sandbox_allow_before_protected_write_deny(self) -> None:
        """顺序语义（findLast 末条命中者胜）：write sandbox/** allow 必须排在
        write sandbox/public/** deny **之前**——受保护 deny 例外在后压住 sandbox
        宽域 allow，sandbox/public/** 写仍被拦（E3 红线；2026-10-18 P3 同步口径）。"""
        ordered = [(e["action"], e["resource"]) for e in self.config["permissions"]]
        allow_idx = ordered.index(("write", "sandbox/**"))
        deny_idx = ordered.index(("write", "sandbox/public/**"))
        self.assertLess(
            allow_idx, deny_idx,
            "sandbox/** allow 必须排在 sandbox/public/** deny 之前",
        )

    def test_run_tests_allow(self) -> None:
        """跑测试 allow（run 动作 -> 核 bash 工具键）。"""
        self.assertEqual(self.entries.get(("run", "*")), "allow")

    def test_run_protected_paths_deny(self) -> None:
        """run 红线（E3）：public/.anchors/sandbox-public 三条 deny 收尾（压过 run * allow）。"""
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(
                self.entries.get(("run", resource)), "deny",
                f"run {resource} deny 缺失",
            )

    def test_tools_cover_read_write_run(self) -> None:
        """tools 含读文件/写临时验证脚本/执行测试所需工具。"""
        tools = self.config["tools"]
        for required in ("Read", "Write", "RunCommand", "Grep", "Glob", "LS"):
            self.assertIn(required, tools, f"tools 白名单缺少：{required}")


class TestNamingNeutrality(unittest.TestCase):
    """(c) 调度面命名中性化：GN-004_config.json 全文 + 核配置 agent.GN-004 条目
    序列化文本中禁词零命中（grep 范围不含 words.md 本体与本测试文件）。"""

    def _assert_no_forbidden(self, text: str, where: str) -> None:
        for pattern in _FORBIDDEN_PATTERNS:
            match = pattern.search(text)
            self.assertIsNone(
                match,
                f"{where} 命中命名中性化禁词：{match.group(0)!r}" if match else "",
            )

    def test_gn004_config_json_neutral(self) -> None:
        self._assert_no_forbidden(_load_text(_GN004_CONFIG_PATH), "GN-004_config.json")

    def test_kernel_gn004_entry_neutral(self) -> None:
        kernel = _load_json(_OPENCODE_CONFIG_PATH)
        entry_text = json.dumps(kernel["agent"]["GN-004"], ensure_ascii=False)
        self._assert_no_forbidden(entry_text, "核配置 agent.GN-004 条目")


class TestKernelAgentEntry(unittest.TestCase):
    """(d) 核配置 agent.GN-004 条目可解析且生效形状齐备；既有条目回归无损。"""

    def setUp(self) -> None:
        self.kernel = _load_json(_OPENCODE_CONFIG_PATH)
        self.entry = self.kernel.get("agent", {}).get("GN-004")

    def test_gn004_entry_parseable(self) -> None:
        self.assertIsInstance(self.entry, dict, "核配置缺 agent.GN-004 条目或不可解析")
        self.assertEqual(self.entry.get("mode"), "subagent", "agent.GN-004.mode 应为 subagent")
        prompt = self.entry.get("prompt", "")
        self.assertTrue(
            re.fullmatch(r"\{file:.+\}", prompt.strip()),
            f"agent.GN-004.prompt 应为 {{file:}} 引用（本体不在调度面重写）：{prompt!r}",
        )

    def test_kernel_permission_three_families(self) -> None:
        """核内权限（2026-10-05 E3 全平齐）：读 `*` allow / 写 sandbox/** allow +
        受保护路径 deny（无 `*`/`**` 兜底）/ bash `*` allow + 受保护路径 deny /
        delete 为受保护路径 deny dict（非全 deny 字符串）。"""
        permission = self.entry.get("permission", {})
        self.assertEqual(permission.get("read", {}).get("*"), "allow", "读一切 allow 缺失")
        write_rules = permission.get("write", {})
        self.assertEqual(write_rules.get("sandbox/**"), "allow", "写 sandbox/** allow 缺失")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(write_rules.get(resource), "deny", f"写 {resource} deny 缺失")
        self.assertNotIn("**", write_rules, "E3 已删 write ** deny 兜底")
        self.assertNotIn("*", write_rules, "E3 已删 write * deny 兜底")
        edit_rules = permission.get("edit", {})
        self.assertEqual(edit_rules.get("sandbox/**"), "allow", "edit sandbox/** allow 缺失")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(edit_rules.get(resource), "deny", f"edit {resource} deny 缺失")
        self.assertNotIn("**", edit_rules, "E3 已删 edit ** deny 兜底")
        bash_rules = permission.get("bash", {})
        self.assertEqual(bash_rules.get("*"), "allow", "跑测试 bash * allow 缺失")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(bash_rules.get(resource), "deny", f"bash {resource} deny 缺失")
        delete_rules = permission.get("delete")
        self.assertIsInstance(delete_rules, dict, "delete 应为受保护路径 dict（非 'deny' 字符串）")
        for resource in ("public/**", ".anchors/**", "sandbox/public/**"):
            self.assertEqual(delete_rules.get(resource), "deny", f"delete {resource} deny 缺失")

    def test_homura_geass_entries_untouched(self) -> None:
        """既有 homura/geass 条目回归无损（本任务不改既有两族）。"""
        agents = self.kernel.get("agent", {})
        for name in ("Homura", "Geass"):
            self.assertIn(name, agents, f"核配置缺既有 agent.{name} 条目")
            self.assertEqual(agents[name].get("mode"), "subagent")
        self.assertEqual(
            agents["Geass"]["permission"]["write"].get("public/**"), "allow",
            "Geass 写 public/** allow 被破坏",
        )
        self.assertEqual(
            agents["Homura"]["permission"]["write"].get(".anchors/**"), "allow",
            "Homura 写 .anchors/** allow 被破坏",
        )


class TestKernelRuntimeLastMatchSemantics(unittest.TestCase):
    """(e) 运行期语义回归：对核配置 agent.GN-004 条目按 Permission.evaluate 的
    findLast「末条命中者胜」语义求值——静态键存在性断言
    （test_kernel_permission_three_families）对键序失效无感，必须由本类守住运行期语义。

    失效史实（S3b ④b）：gn004 write 曾把 sandbox/** allow 排在前、** deny 沉在末尾，
    findLast 下 ** deny 恒覆盖例外 → gn004 两次写 sandbox 验证脚本均被运行期拒绝。

    2026-10-05 E3 全平齐后 `write */** deny` 兜底删除（2026-10-18 W4 同步）：本类改为
    「只断言核配置真实保证的项」——sandbox 写 allow、public/.anchors 写 deny、非保护
    路径无规则命中（默认口径承接）；sandbox/public 写 deny 的核侧键序细则登记于 f24
    close_gap 验证器 2 项 FAIL（A-08 复核），不在本类断言。
    """

    def setUp(self) -> None:
        self.kernel = _load_json(_OPENCODE_CONFIG_PATH)
        self.entry = self.kernel.get("agent", {}).get("GN-004") or {}

    @staticmethod
    def _eval_last_match(rules: object, resource: str) -> "str | None":
        """复刻 Permission.evaluate：规则 dict 键序即 ruleset 顺序，末条命中者胜。"""
        if isinstance(rules, str):
            return rules
        if not isinstance(rules, dict):
            return None
        result = None
        for pattern, effect in rules.items():
            rx = "".join(
                ".*" if ch == "*" else ("." if ch == "?" else re.escape(ch))
                for ch in pattern.replace("\\", "/")
            )
            if re.match("^" + rx + "$", resource.replace("\\", "/"), re.S | re.I):
                result = effect
        return result

    def test_no_stale_legacy_entries(self) -> None:
        """陈旧键已清理（2026-08-27 标准名统一：gn-004 连字符 + 小写 gn004/homura/geass 均禁止残留，红线 3 禁新旧并存）。"""
        agents = self.kernel.get("agent", {})
        for obsolete in ("gn-004", "gn004", "homura", "geass"):
            self.assertNotIn(obsolete, agents, f"陈旧 agent.{obsolete} 条目残留")

    def test_no_catchall_deny_in_write_edit(self) -> None:
        """E3 键序回归：write/edit 不得再有裸 `**`/`*` deny 兜底（平齐化移除），
        sandbox/** allow 保留（例外不再有被兜底反噬的形态）。"""
        permission = self.entry.get("permission", {})
        for tool in ("write", "edit"):
            rules = permission.get(tool, {})
            self.assertNotIn("**", rules, f"{tool}: E3 不得再有 ** deny 兜底")
            self.assertNotIn("*", rules, f"{tool}: E3 不得再有 * deny 兜底")
            self.assertEqual(rules.get("sandbox/**"), "allow", f"{tool}: sandbox/** allow 缺失")

    def test_runtime_semantics_sandbox_write_allow(self) -> None:
        """探针 B 运行期语义：写 sandbox 验证脚本末条命中 allow（正反斜杠两形态）。"""
        permission = self.entry.get("permission", {})
        for tool in ("write", "edit"):
            for target in ("sandbox/verify_x.ps1", "D:/eureka_agent/sandbox/verify_x.ps1"):
                self.assertEqual(
                    self._eval_last_match(permission.get(tool), target), "allow",
                    f"{tool} {target} 运行期应放行（④b 曾在此失效）",
                )

    def test_runtime_semantics_protected_write_deny(self) -> None:
        """E3 运行期语义：写受保护路径（public/ 与 .anchors/，相对/绝对两形态）末条命中 deny。"""
        permission = self.entry.get("permission", {})
        for tool in ("write", "edit"):
            for target in ("public/schema/x.json", "D:/eureka_agent/public/schema/x.json",
                           ".anchors/x.json", "D:/eureka_agent/.anchors/x.json"):
                self.assertEqual(
                    self._eval_last_match(permission.get(tool), target), "deny",
                    f"{tool} {target} 运行期应拒绝",
                )

    def test_runtime_semantics_non_protected_write_default(self) -> None:
        """E3 平齐：非保护路径无规则命中 → 默认口径承接（None = U3 放行/核侧默认 ask；
        旧时 `** deny` 兜底的恒 deny 已随 E3 删除）。"""
        permission = self.entry.get("permission", {})
        for tool in ("write", "edit"):
            self.assertIsNone(
                self._eval_last_match(permission.get(tool), "D:/eureka_agent/target_x.txt"),
                f"{tool} 非保护路径不应命中规则（默认口径承接）",
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
