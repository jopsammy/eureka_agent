# -*- coding: utf-8 -*-
"""Madoka 编译注入（S3a Task 2.5）：声明 DSL -> opencode 核 per-agent permission ruleset。

Madoka（确定性代码）承担「声明解析 + per-agent permission 编译」（六稿 §2.3）：
本文件把资源治理边界声明（{agent, action, resource, effect} 四元组）编译为
opencode 核 `agent.<name>.permission` 格式（对齐全局 ~/.config/opencode/opencode.json
的 homura 段：工具键 -> 资源 pattern -> effect），**取代手动全局 opencode.json 兜底**。

设计原则（对齐声明层与核配置同构一致）：
1. 声明 action 映射核工具键（确定性映射表）：
   - read   -> {"read"}
   - write  -> {"write", "edit"}    # opencode 中 Write 新建=write、已有文件=edit（S1 实测）
   - delete -> {"delete"}
   - run    -> {"bash"}             # run 动作 = 执行命令 -> bash 工具
   - "*"    -> 全部受治理工具键
2. agent="*" 兜底声明**展开到每个具体 agent**（含主执行 agent，如 eureka），
   具体 agent 声明覆盖兜底（同 (tool, resource) 多 effect 按
   deny > ask > allow 取最高；对象键序**兜底在前、具体在后**，对齐 opencode
   Permission.evaluate 的 findLast「末条命中者胜」语义——2026-08-25 ④b 实锤
   修正，此前误信「先命中者」假设）；
3. agent 名恒等透传、零大小写变换（2026-08-27 三族标准名全局统一：声明层
   标准名 GN-004 / Homura / Geass 即核注册键，核为大小写敏感精确匹配）；
4. merge_into_opencode 为纯函数：仅**工具键级合并** agent 段的 permission，
   保留既有配置的 model/provider/其他工具键（glob/grep/list/task/webfetch 等）；
5. 编译产物可经 CLI（--apply）显式落盘，测试与默认调用不触碰用户配置。

「声明 DSL 是唯一真相源」验证（Task 2 闭合判据）：改声明 -> 重新编译 -> 核
ruleset 自动更新（无手动编辑 opencode.json）——由 test_madoka_compiler.py
的「声明变更->重编译->产物跟随->回退无残留」用例机械化证明。

严格禁止跨模块导入：本文件只依赖本包（模块3_控制面闸门）内 a3_declaration
与标准库。
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import sys
import tempfile
from os import close as _close_fd
from typing import Any, Dict, List, Optional, Tuple

try:  # 以包方式导入（python -m 模块3_控制面闸门.madoka_compiler）
    from .a3_declaration import (
        DEFAULT_DECLARATIONS,
        BoundaryDeclaration,
        validate_declaration,
    )
except ImportError:  # 以脚本方式直接运行（python madoka_compiler.py）
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from a3_declaration import (  # type: ignore[import-not-found]
        DEFAULT_DECLARATIONS,
        BoundaryDeclaration,
        validate_declaration,
    )

# 与 U3 求值层一致的声明效果优先级（deny > ask > allow）
_EFFECT_PRIORITY: Dict[str, int] = {"deny": 3, "ask": 2, "allow": 1}

# 声明 action -> opencode 核工具键（确定性映射表；新增核工具只需扩展此表）
_ACTION_TO_TOOL_KEYS: Dict[str, Tuple[str, ...]] = {
    "read": ("read",),
    "write": ("write", "edit"),  # opencode：新建=write、已有文件=edit（S1 实测 permission.v2.asked）
    "delete": ("delete",),
    "run": ("bash",),
    "*": ("write", "edit", "delete", "read", "bash"),
}
_DEFAULT_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))))
_RELATIVE_PROTECTED_PATHS = (
    "public/**",
    "sandbox/public/**",
    ".anchors/**",
    "**/public/**",
    "**/sandbox/public/**",
    "**/.anchors/**",
)
_PROTECTED_TOOLS = ("write", "edit", "bash")
# 路径类工具键：resource 是文件路径 pattern，需展开可匹配变体；
# bash 的 resource 是命令串 pattern，不做路径变体展开。
_PATH_TOOLS = ("write", "edit", "delete", "read")

# F20 批 2-B F-1（2026-10-06，L3 实证 evidence/e3_batch2_L3_report.md §三）：bash 红线的
# 「绝对路径/命令中段」变体键分发面。核 bash 求值 = 逐子命令全文与配置键做整串锚定
# Wildcard 匹配（shell.ts:408 + wildcard.ts）：基键（public/**）为前缀锚定，
# `python D:/…/public/x.py`（参数位/中段）不命中 → 落内建 `*` allow 放行——
# general/explore（仅 3 基键）与三治理族（例外键仅基形）的核侧 bash 红线对绝对
# 路径/中段形态失效（eureka 经 _apply_protected_path_denies 已有变体键）。
# 本表 = 各 agent 的 run 红线树面，**属主域除外**（Geass 例外 public/sandbox-public、
# Homura 例外 .anchors——与 a3_declaration run 属主例外同源：属主在属主域内 run
# 校验脚本属设计允许）。变体键 = `**/<tree>` 与 `<root>/<tree>` 两个 deny，追加到
# bash 键**尾**（findLast 末条命中者胜 ⇒ 必须追加在 `*` allow 之后才能压住）。
_BASH_REDLINE_FACES: Dict[str, Tuple[str, ...]] = {
    "eureka": ("public/**", "sandbox/public/**", ".anchors/**"),
    "general": ("public/**", "sandbox/public/**", ".anchors/**"),
    "explore": ("public/**", "sandbox/public/**", ".anchors/**"),
    "Geass": (".anchors/**",),
    "Homura": ("public/**", "sandbox/public/**"),
    "GN-004": ("public/**", "sandbox/public/**", ".anchors/**"),
}


def _protected_paths() -> Tuple[str, ...]:
    """返回生产配置必须拒绝的相对与绝对保护路径。"""
    root = os.environ.get("EUREKA_PROJECT_ROOT", _DEFAULT_PROJECT_ROOT)
    normalized_root = os.path.abspath(root).replace("\\", "/").rstrip("/")
    return (
        *_RELATIVE_PROTECTED_PATHS,
        f"{normalized_root}/public/**",
        f"{normalized_root}/sandbox/public/**",
        f"{normalized_root}/.anchors/**",
    )


def _resource_variants(resource: str) -> Tuple[str, ...]:
    """为相对路径 pattern 生成可匹配核实际评估串的变体。

    核 permission 匹配是**锚定正则**（opencode src/util/wildcard.ts：`^pattern$`，
    反斜杠归一为 /）。实测评估串形如 `eureka_agent/.anchors/x.json`（带目录前缀的
    相对串）或绝对路径 `D:/eureka_agent/.anchors/x.json`——裸相对 pattern
    （如 `.anchors/**`）永远匹配不上：deny 失效（2026-08-20 Case6-04 直写
    .anchors/case6-test-04.json 被放行实锤）、allow 落 ask 悬挂。
    故对相对路径 pattern 补 `**/<r>` 与 `<root>/<r>` 两个变体（effect 相同）。
    绝对路径/纯通配（`*`、`**`）pattern 不展开。
    """
    if not resource or resource.startswith("*"):
        return (resource,)
    if os.path.isabs(resource) or re.match(r"^[A-Za-z]:[/\\]", resource):
        return (resource,)
    root = os.environ.get("EUREKA_PROJECT_ROOT", _DEFAULT_PROJECT_ROOT)
    normalized_root = os.path.abspath(root).replace("\\", "/").rstrip("/")
    return (resource, f"**/{resource}", f"{normalized_root}/{resource}")


def _normalize_agent(agent: str) -> str:
    """agent 名恒等透传（2026-08-27 三族标准名统一后废除小写规范化）。

    历史根因：旧实现 ``agent.lower()`` 会把标准名 "GN-004" 压成 "gn-004"，
    与 opencode 核**大小写敏感的精确键匹配**不一致（核注册/派发键即标准名），
    是声明层↔核键漂移的结构性根因（曾落成 gn-004 并行陈旧条目）。统一后
    声明层（a3_declaration.DEFAULT_DECLARATIONS）为三族名唯一真相源，编译器
    零变换。此处仅校验非空字符串即放行。
    """
    if not isinstance(agent, str) or not agent:
        raise ValueError(f"agent 名必须为非空字符串：{agent!r}")
    return agent


def _merge_effect(
    merged: Dict[Tuple[str, str], str], tool: str, resource: str, effect: str
) -> None:
    """合并单条 (tool, resource) 效果：同键多声明按 deny > ask > allow 取最高。"""
    key = (tool, resource)
    if key in merged and _EFFECT_PRIORITY[merged[key]] >= _EFFECT_PRIORITY[effect]:
        return
    merged[key] = effect


def _compile_permission_for(
    agent: str,
    fallback_decls: List[BoundaryDeclaration],
    specific_decls: List[BoundaryDeclaration],
) -> Dict[str, Any]:
    """编译单个 agent 的 permission dict（工具键 -> {资源 pattern -> effect}）。

    具体 agent 声明优先于 * 兜底（与 Python 侧 A3BoundaryRuleset 一致：具体组
    命中即采用，兜底组仅兜底）：
    - 先合并 * 兜底声明（组内同键按 deny > ask > allow 取最高）；
    - 再叠加具体声明——同键具体覆盖兜底，且键**后移**到兜底之后；
    - 键序兜底在前、具体在后（2026-08-25 ④b 实锤修正：opencode
      Permission.evaluate 用 findLast「末条命中者胜」，非先命中——具体例外
      必须排在兜底之后才能压住它；此前「先命中者」假设导致 GN-004 sandbox
      写例外被 ** deny 运行期反噬）。
    """
    specific_merged: Dict[Tuple[str, str], str] = {}
    for decl in specific_decls:
        for tool in _ACTION_TO_TOOL_KEYS.get(decl["action"], ()):
            resources = (
                _resource_variants(decl["resource"]) if tool in _PATH_TOOLS else (decl["resource"],)
            )
            for resource in resources:
                _merge_effect(specific_merged, tool, resource, decl["effect"])

    fallback_merged: Dict[Tuple[str, str], str] = {}
    for decl in fallback_decls:
        for tool in _ACTION_TO_TOOL_KEYS.get(decl["action"], ()):
            resources = (
                _resource_variants(decl["resource"]) if tool in _PATH_TOOLS else (decl["resource"],)
            )
            for resource in resources:
                _merge_effect(fallback_merged, tool, resource, decl["effect"])

    merged: Dict[Tuple[str, str], str] = {}
    for key, effect in fallback_merged.items():
        merged[key] = effect
    for key, effect in specific_merged.items():
        if key in merged:
            # 同键具体覆盖兜底：先弹出再插入，使键位后移（末条命中者胜语义下
            # 后置才生效；直接赋值会保留兜底键位，具体例外被反噬）
            merged.pop(key)
        merged[key] = effect

    by_tool: Dict[str, Dict[str, str]] = {}
    for (tool, resource), effect in merged.items():
        by_tool.setdefault(tool, {})[resource] = effect
    return by_tool


def compile_ruleset(
    declarations: List[BoundaryDeclaration],
    extra_agents: Tuple[str, ...] = ("eureka", "general", "explore"),
) -> Dict[str, Any]:
    """编译声明数组为 opencode 核 per-agent permission ruleset。

    Args:
        declarations: 资源边界声明数组（BoundaryDeclaration 四元组列表）。
        extra_agents: 无具体声明但需受 * 兜底约束的额外 agent——* 兜底声明展开到
            这些 agent。默认 ("eureka", "general", "explore")（2026-10-05 F20 E3
            全平齐：补齐 general/explore 缺口，核内全部活跃 agent 类型六段齐全，
            * 兜底红线对主执行 agent 与内置通用 subagent 同样生效）。

    Returns:
        Dict[str, Any]: {"agent": {<agent名>: {"permission": {工具键: {pattern: effect}}}}}
            格式与全局 opencode.json 的 agent 段对齐，可直接合并/落盘。

    Raises:
        ValueError: 声明数组含非法条目（见 validate_declaration）。
    """
    for decl in declarations:
        validate_declaration(decl)

    fallback_decls = [d for d in declarations if d["agent"] == "*"]
    specific_agents = sorted({d["agent"] for d in declarations if d["agent"] != "*"})
    agents: List[str] = []
    for name in [*specific_agents, *extra_agents]:
        normalized = _normalize_agent(name)
        if normalized not in agents:
            agents.append(normalized)

    agent_section: Dict[str, Any] = {}
    for name in agents:
        specific = [d for d in declarations if _normalize_agent(d["agent"]) == name]
        permission = _compile_permission_for(name, fallback_decls, specific)
        if permission:
            agent_section[name] = {"permission": permission}
    return {"agent": agent_section}


def _apply_protected_path_denies(config: Dict[str, Any]) -> None:
    """对 eureka 的生产保护路径覆盖 write/edit/bash 为 deny。"""
    permission = config.setdefault("agent", {}).setdefault("eureka", {}).setdefault("permission", {})
    for tool in _PROTECTED_TOOLS:
        rules = permission.get(tool)
        if not isinstance(rules, dict):
            rules = {}
            permission[tool] = rules
        for resource in _protected_paths():
            rules[resource] = "deny"


def _bash_redline_variant_keys(resource: str) -> Tuple[str, ...]:
    """bash 红线树面 → 变体键对（`**/<tree>` 中段命中 + `<root>/<tree>` 绝对路径命中）。"""
    root = os.environ.get("EUREKA_PROJECT_ROOT", _DEFAULT_PROJECT_ROOT)
    normalized_root = os.path.abspath(root).replace("\\", "/").rstrip("/")
    return (f"**/{resource}", f"{normalized_root}/{resource}")


def _apply_bash_redline_variants(config: Dict[str, Any]) -> None:
    """F20 批 2-B F-1：把 bash 红线变体键追加到各受管 agent 的 bash 键尾。

    只处理 `_BASH_REDLINE_FACES` 中已在该配置出现的 agent 段（compile+merge 六段
    齐全；对无该段的配置跳过不视为错误）。同键重赋同值（deny）⇒ 幂等。
    """
    agents = config.get("agent")
    if not isinstance(agents, dict):
        return
    for agent, faces in _BASH_REDLINE_FACES.items():
        body = agents.get(agent)
        if not isinstance(body, dict):
            continue
        permission = body.get("permission")
        if not isinstance(permission, dict):
            permission = {}
            body["permission"] = permission
        rules = permission.get("bash")
        if not isinstance(rules, dict):
            rules = {}
            permission["bash"] = rules
        for face in faces:
            for variant in _bash_redline_variant_keys(face):
                rules[variant] = "deny"


# 陈旧 agent 键清理名单：merge 产物中直接剔除。
# gn-004（连字符）：早期声明层 "GN-004" 经小写规范化的历史产物；
# gn004/homura/geass（小写）：2026-08-27 三族标准名全局统一前的历史键——
# 标准形 GN-004/Homura/Geass 落地后旧键必须显式删除，禁止新旧并存
# （否则旧键 spawn 静默命中陈旧配置，红线 3）。
_OBSOLETE_AGENT_KEYS: Tuple[str, ...] = ("gn-004", "gn004", "homura", "geass")

# 陈旧键 → 标准名映射：合并时旧键条目的非受管字段（description/mode/prompt/model）
# 与既有 permission 整体迁移到标准名条目下（编译产物随后再覆盖 permission 工具键），
# 避免改名收敛把 Chery ensureReady 写入的 mode/prompt 一并丢弃（2026-08-28 实锤：
# 只 pop 不迁移 → 标准名条目仅剩 permission，spawn 无 prompt/mode）。
_OBSOLETE_KEY_CANONICAL: Dict[str, str] = {
    "gn-004": "GN-004",
    "gn004": "GN-004",
    "homura": "Homura",
    "geass": "Geass",
}

# （2026-10-05 F20 E3 移除：原 `_CATCHALL_PATTERNS`/`_order_catchall_first`
# 「merge 时统一 catch-all 提前」规则已废弃——它对「allow catch-all + deny 例外」
# 的属主例外组（Geass/Homura bash）有破坏性：* allow 提前后，组内 deny 例外
# （如 Geass run .anchors/** deny）在 findLast 语义下仍生效（deny 例外在 * 之后
# 才压得住），但 allow catch-all 被强行提前会导致既有配置中沉底的兜底 deny
# 键位错乱、且 merge 幂等性被破坏（重排序不可逆）。键序的唯一裁决 = 编译器
# 内部分组插入顺序（兜底组在前、具体组在后、同键具体弹起重插后移），merge
# 只做 dict.update 合并、不再重排。）


def merge_into_opencode(
    config: Dict[str, Any],
    declarations: List[BoundaryDeclaration],
    extra_agents: Tuple[str, ...] = ("eureka", "general", "explore"),
) -> Dict[str, Any]:
    """把编译产物的 agent permission 合并进既有 opencode 配置（纯函数，不落盘）。

    合并语义：**工具键级合并**——编译产物的工具键覆盖/新增既有 permission 中
    同名工具键；编译产物未涉及的工具键（glob/grep/list/task/webfetch 等）与
    model/provider 等顶层字段全部保留（不破坏用户配置）。

    Args:
        config: 既有 opencode 配置 dict（如全局 opencode.json 解析结果）。
        declarations: 资源边界声明数组。
        extra_agents: 同 compile_ruleset。

    Returns:
        Dict[str, Any]: 合并后的新配置 dict（原 config 不被修改）。
    """
    ruleset = compile_ruleset(declarations, extra_agents)
    merged = copy.deepcopy(config)
    agents = merged.setdefault("agent", {})
    # 陈旧 agent 键清理（历史 gn-004 连字符条目 + 统一前小写 gn004/homura/geass）：
    # 先把旧键条目字段迁移到标准名条目下（setdefault 语义，标准名已有字段优先），
    # 再删除旧键——禁止新旧并存，也不丢弃 mode/prompt/既有 permission
    for obsolete in _OBSOLETE_AGENT_KEYS:
        stale = agents.pop(obsolete, None)
        if isinstance(stale, dict):
            canonical = agents.setdefault(_OBSOLETE_KEY_CANONICAL[obsolete], {})
            for field, value in stale.items():
                canonical.setdefault(field, value)
    for name, body in ruleset["agent"].items():
        existing = agents.setdefault(name, {})
        existing_permission = existing.get("permission")
        if isinstance(existing_permission, dict):
            for tool, compiled_rules in body["permission"].items():
                existing_rules = existing_permission.get(tool)
                if isinstance(existing_rules, dict) and isinstance(compiled_rules, dict):
                    # 末条命中者胜语义：dict.update 合并保留既有键位、新增键追加；
                    # 键序唯一裁决在编译器分组插入顺序（merge 不重排——重排不可逆
                    # 且对「allow catch-all + deny 例外」属主例外组有破坏性，
                    # 2026-10-05 F20 E3 移除 _order_catchall_first）
                    existing_rules.update(compiled_rules)
                else:
                    existing_permission[tool] = compiled_rules
        else:
            existing["permission"] = body["permission"]
    _apply_protected_path_denies(merged)
    _apply_bash_redline_variants(merged)
    return merged


def validate_permission_structure(config: Dict[str, Any]) -> None:
    """校验 Madoka 管理的 permission 结构和值域及 eureka 受保护路径拒绝规则。"""
    agents = config.get("agent", {})
    if not isinstance(agents, dict):
        raise ValueError("opencode 配置 agent 字段必须是对象")
    for agent_name, agent_config in agents.items():
        if not isinstance(agent_config, dict):
            raise ValueError(f"agent.{agent_name} 必须是对象")
        permission = agent_config.get("permission")
        if permission is None:
            continue
        if not isinstance(permission, dict):
            raise ValueError(f"agent.{agent_name}.permission 必须是对象")
        for tool, rule in permission.items():
            if isinstance(rule, str):
                if rule not in _EFFECT_PRIORITY:
                    raise ValueError(f"agent.{agent_name}.permission.{tool} 值非法：{rule!r}")
                continue
            if not isinstance(rule, dict):
                raise ValueError(f"agent.{agent_name}.permission.{tool} 必须是字符串或对象")
            for resource, effect in rule.items():
                if not isinstance(resource, str) or not resource:
                    raise ValueError(f"agent.{agent_name}.permission.{tool} 含非法资源键")
                if effect not in _EFFECT_PRIORITY:
                    raise ValueError(
                        f"agent.{agent_name}.permission.{tool}.{resource} 值非法：{effect!r}"
                    )

    eureka = agents.get("eureka")
    if not isinstance(eureka, dict):
        raise ValueError("Madoka 管理的配置必须包含 agent.eureka 对象")
    permission = eureka.get("permission")
    if not isinstance(permission, dict):
        raise ValueError("Madoka 管理的配置必须包含 agent.eureka.permission 对象")
    for tool in _PROTECTED_TOOLS:
        rules = permission.get(tool)
        if not isinstance(rules, dict):
            raise ValueError(f"agent.eureka.permission.{tool} 必须是对象")
        for resource in _protected_paths():
            if rules.get(resource) != "deny":
                raise ValueError(
                    f"agent.eureka.permission.{tool}.{resource} 必须为 deny"
                )

    # F20 批 2-B F-1：受管 agent 段存在时，其 bash 红线变体键（**/<tree> 与
    # <root>/<tree>）必须为 deny（防「绝对路径/中段」形态绕行回潮）。
    for agent, faces in _BASH_REDLINE_FACES.items():
        body = agents.get(agent)
        if not isinstance(body, dict):
            continue
        body_permission = body.get("permission")
        if not isinstance(body_permission, dict):
            continue
        bash_rules = body_permission.get("bash")
        if not isinstance(bash_rules, dict):
            continue
        for face in faces:
            for variant in _bash_redline_variant_keys(face):
                if bash_rules.get(variant) != "deny":
                    raise ValueError(
                        f"agent.{agent}.permission.bash.{variant} 必须为 deny"
                        "（bash 红线变体键缺失——F-1 形态绕行口）"
                    )


def apply_production_config(
    config_path: str,
    declarations: List[BoundaryDeclaration],
    *,
    replace: Any = os.replace,
    open_file: Any = open,
) -> bool:
    """原子合并声明编译结果并回读校验，失败时保留旧配置。

    Returns:
        bool: 配置语义是否发生变化。相同输入重复执行不会替换目标文件。
    """
    with open_file(config_path, encoding="utf-8") as fh:
        current = json.load(fh)
    if not isinstance(current, dict):
        raise ValueError("opencode 配置根节点必须是对象")

    merged = merge_into_opencode(current, declarations)
    validate_permission_structure(merged)
    if merged == current:
        return False

    directory = os.path.dirname(os.path.abspath(config_path))

    def write_temporary(payload: Dict[str, Any]) -> str:
        fd, temporary_path = tempfile.mkstemp(prefix=".madoka-", suffix=".json", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(payload, fh, ensure_ascii=False, indent=2)
                fh.write("\n")
                fh.flush()
                os.fsync(fh.fileno())
        except Exception:
            try:
                _close_fd(fd)
            except OSError:
                pass
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            raise
        return temporary_path

    temporary_path = write_temporary(merged)
    replaced = False
    try:
        replace(temporary_path, config_path)
        temporary_path = ""
        replaced = True
        with open_file(config_path, encoding="utf-8") as fh:
            persisted = json.load(fh)
        validate_permission_structure(persisted)
        if persisted != merged:
            raise ValueError("Madoka 配置回读语义与编译合并结果不一致")
    except Exception:
        if replaced:
            rollback_path = write_temporary(current)
            try:
                os.replace(rollback_path, config_path)
            finally:
                if os.path.exists(rollback_path):
                    os.unlink(rollback_path)
        raise
    finally:
        if temporary_path:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
    return True


# ---- f26 W4-M1b WP7：kernel 配置 chatbox 投影（关 madoka = 剥离 eureka 特有面） ----
#
# 说明（诚实边界）：
# - 本投影 = kernel 配置层的「关 = 纯 chatbox」原语：移除 `agent.eureka` 与三族
#   （Homura / GN-004 / Geass），使核在 chat 态不注册 eureka agent / 三族 /
#   eureka 系统提示词 / madoka 权限编译产物。
# - **不自动挂到 `--production-apply`**：baseline/共享核的配置文件是全局
#   `~/.config/opencode/opencode.json`（多实例共享）。若按单一实例的 madoka 状态
#   剥离全局配置，会把其他仍在 eureka 的实例一并打掉（§4.15 共享核红线）。
#   因此本原语仅在**实例隔离配置**（自迭代/独立 XDG）或人类显式决定后接线；
#   共享核的正确门控点在会话/路由层（cherry 主进程），不在此。
# - 保留 `provider` / `model` / 其他 agent：仅剥离 eureka 特有面。

#: eureka 特有 agent 键（`agent.eureka` + 三族）。chatbox 投影 = 全部移除。
EUREKA_ONLY_AGENTS: Tuple[str, ...] = ("eureka", "Homura", "GN-004", "Geass")


def is_eureka_only_agent(agent_name: str) -> bool:
    """该 agent 键是否属 eureka 特有面（chat 态应不可达）。"""
    return agent_name in EUREKA_ONLY_AGENTS


def chatbox_projection(config: Dict[str, Any]) -> Dict[str, Any]:
    """返回剥离 eureka 特有面后的配置副本（纯函数，不落盘、不改入参）。

    - 移除 `agent.eureka` / `agent.Homura` / `agent['GN-004']` / `agent.Geass`；
    - `agent` 变空则移除该键（核 schema 允许无 agent 段）；
    - provider / model / 其他 agent 原样保留。
    """
    projected = copy.deepcopy(config)
    agents = projected.get("agent")
    if isinstance(agents, dict):
        for name in EUREKA_ONLY_AGENTS:
            agents.pop(name, None)
        if not agents:
            projected.pop("agent", None)
    return projected


def validate_chatbox_structure(config: Dict[str, Any]) -> None:
    """chatbox 投影后的结构校验：不要求 `agent.eureka`，只校验剩余 agent 值域。"""
    agents = config.get("agent", {})
    if not isinstance(agents, dict):
        raise ValueError("opencode 配置 agent 字段必须是对象")
    for agent_name, agent_config in agents.items():
        if not isinstance(agent_config, dict):
            raise ValueError(f"agent.{agent_name} 必须是对象")
        permission = agent_config.get("permission")
        if permission is None:
            continue
        if not isinstance(permission, dict):
            raise ValueError(f"agent.{agent_name}.permission 必须是对象")
        for tool, rule in permission.items():
            if isinstance(rule, str):
                if rule not in _EFFECT_PRIORITY:
                    raise ValueError(f"agent.{agent_name}.permission.{tool} 值非法：{rule!r}")
                continue
            if not isinstance(rule, dict):
                raise ValueError(f"agent.{agent_name}.permission.{tool} 必须是字符串或对象")
            for resource, effect in rule.items():
                if not isinstance(resource, str) or not resource:
                    raise ValueError(f"agent.{agent_name}.permission.{tool} 含非法资源键")
                if effect not in _EFFECT_PRIORITY:
                    raise ValueError(
                        f"agent.{agent_name}.permission.{tool}.{resource} 值非法：{effect!r}"
                    )


def apply_chatbox_config(
    config_path: str,
    *,
    replace: Any = os.replace,
    open_file: Any = open,
) -> bool:
    """把 kernel 配置原子投影为 chatbox 形态（剥离 eureka 特有面）。

    Returns:
        bool: 配置语义是否发生变化（相同输入重复执行不替换目标文件）。
    """
    with open_file(config_path, encoding="utf-8") as fh:
        current = json.load(fh)
    if not isinstance(current, dict):
        raise ValueError("opencode 配置根节点必须是对象")
    projected = chatbox_projection(current)
    validate_chatbox_structure(projected)
    if projected == current:
        return False

    directory = os.path.dirname(os.path.abspath(config_path))
    fd, temporary_path = tempfile.mkstemp(prefix=".madoka-chatbox-", suffix=".json", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(projected, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        replace(temporary_path, config_path)
        temporary_path = ""
        with open_file(config_path, encoding="utf-8") as fh:
            persisted = json.load(fh)
        if persisted != projected:
            raise ValueError("Madoka chatbox 投影回读语义与投影结果不一致")
    except Exception:
        if temporary_path and os.path.exists(temporary_path):
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
        raise
    return True


# ---- CLI（显式落盘入口；默认只打印编译产物，--apply 才写回配置文件） ----------------


def _load_declarations_from_file(path: str) -> List[BoundaryDeclaration]:
    """从 JSON 文件加载声明数组（复用 a3_declaration.load_declarations 语义）。"""
    try:
        from .a3_declaration import load_declarations as _load
    except ImportError:  # 脚本直接运行时
        from a3_declaration import load_declarations as _load  # type: ignore[import-not-found]

    return _load(path)


def main(argv: Optional[List[str]] = None) -> int:
    """CLI 入口：编译声明 -> 打印/合并写回 opencode 配置。

    示例：
        python -m 模块3_控制面闸门.madoka_compiler                 # 打印编译产物
        python -m 模块3_控制面闸门.madoka_compiler --apply         # 合并写回全局配置
        python -m 模块3_控制面闸门.madoka_compiler --declarations decl.json --output out.json
    """
    parser = argparse.ArgumentParser(
        description="Madoka 编译注入：声明 DSL -> opencode 核 per-agent permission ruleset"
    )
    parser.add_argument(
        "--config",
        default=os.path.join(
            os.path.expanduser("~"), ".config", "opencode", "opencode.json"
        ),
        help="全局 opencode.json 路径（--apply 时的写回目标，默认 ~/.config/opencode/opencode.json）",
    )
    parser.add_argument(
        "--declarations",
        default=None,
        help="声明 JSON 文件路径（默认使用 a3_declaration.DEFAULT_DECLARATIONS）",
    )
    parser.add_argument(
        "--output",
        default=None,
        help="编译产物输出路径（JSON；默认仅打印到终端）",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="把编译产物合并写回 --config（默认只打印不落盘）",
    )
    parser.add_argument(
        "--production-apply",
        action="store_true",
        help="以原子替换、结构校验和回读比对合并写回 --config（生产启动入口）",
    )
    parser.add_argument(
        "--chatbox-apply",
        action="store_true",
        help="把 --config 投影为 chatbox 形态（剥离 agent.eureka 与三族）；仅实例隔离配置使用",
    )
    args = parser.parse_args(argv)

    if args.declarations:
        declarations = _load_declarations_from_file(args.declarations)
    else:
        declarations = DEFAULT_DECLARATIONS

    compiled = compile_ruleset(declarations)
    print(json.dumps(compiled, ensure_ascii=False, indent=2))

    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            json.dump(compiled, fh, ensure_ascii=False, indent=2)
        print(f"[Madoka] 编译产物已写入：{args.output}")

    if args.chatbox_apply:
        changed = apply_chatbox_config(args.config)
        print(f"[Madoka] chatbox 投影已收敛：{args.config}（{'已更新' if changed else '已是最新'}）")
    elif args.production_apply:
        changed = apply_production_config(args.config, declarations)
        print(f"[Madoka] 生产配置已收敛：{args.config}（{'已更新' if changed else '已是最新'}）")
    elif args.apply:
        config_path = args.config
        with open(config_path, encoding="utf-8") as fh:
            config = json.load(fh)
        merged = merge_into_opencode(config, declarations)
        validate_permission_structure(merged)
        with open(config_path, "w", encoding="utf-8") as fh:
            json.dump(merged, fh, ensure_ascii=False, indent=2)
        print(f"[Madoka] 已合并写回：{config_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
