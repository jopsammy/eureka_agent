# -*- coding: utf-8 -*-
"""A3 资源边界声明层 DSL + 路径硬拦（Task 8 交付物，扩展 U3 控制面闸门）。

A3 是 S1 四门槛之一：用声明层（非硬编码 if）拦住对 public/ 等受保护资源的写操作。
本文件只做路径匹配（"这个路径能不能写"），不做语义比对（那是 S3a 的 A2）。

本文件实现（对齐 tasks.md Task 8 实现指引 + S3a Task 2 扩展）：
1. DSL 数据结构：BoundaryDeclaration {agent, action, resource, effect} 四元组——对齐
   public/config_template/resource_boundary_declaration.schema.json 的 boundary_declaration；
2. 路径匹配层：glob（* 单层不跨 /，** 跨多层）匹配，编译进每条规则的 decide；
   run 动作（bash 命令文本）为**词法级拦截**——命令文本切分为候选路径 token，
   任一 token 命中声明的资源模式即命中（S3a Task 2.4 / spec §五-6；六稿：A3 只做
   路径匹配，不做语义比对）；
3. 声明 -> per-agent ruleset 编译：按 agent 分组，具体 agent 组优先、* 兜底组次之，
   编译为单条 A3BoundaryRuleset 复合规则，经 U3.register_decision_rule() 注册；
   跨规则优先级（deny > ask > allow）由 U3 evaluate 聚合保证（本任务不需要自己
   实现跨规则优先级），同组内多条声明命中时按与 U3 相同的优先级取最高；
4. 拦截事件落 U1：裁决结果由 U3.evaluate 经 set_ledger 注入的 ledger 自动落账
   （event_type=permission_裁决, source=规则引擎, rationale 含 agent/action/resource），
   本文件仅转发 set_ledger 注入点，不导入 U1 实现；
5. 可扩展性：向声明数组新增一条声明（仅改声明列表，不改匹配代码）-> 重新安装即生效；
   声明支持从 JSON 文件加载（对齐 schema 格式）。
6. ask 求值：effect=ask 命中时 evaluate 返回 ask（不降级透传 allow）——求值层
   （U3.evaluate + 本文件 A3BoundaryRuleset）已按 deny > ask > allow 返回最高
   优先级 effect，S3a Task 2.3 补测试锁定；TS 桥接侧 ask 分支见 a3Boundary.ts。

设计说明（per-agent ruleset，对齐 schema「由 Madoka 编译为 per-agent permission
ruleset」）：
- 同一 agent 值的声明编译进同一 AgentRuleset；组内按 deny > ask > allow 取最高匹配；
- agent="*" 的声明作为全局兜底组：先对具体 agent 组求值，任一具体组命中即采用其
  结果（具体 agent 优先于通配 *——这是「Geass allow 优先于 * deny」的语义来源）；
  仅当具体组全部未命中时回落到兜底组（如 Homura 无 public 声明时由 * 兜底 deny）；
- 跨规则聚合（A3 复合规则与其他 U4/U5/U7 注册的规则之间）仍由 U3.evaluate 的
  deny > ask > allow 完成。

严格禁止跨模块导入：本文件只依赖本包（模块3_控制面闸门）内 u3_control_plane_gate
与标准库。U1 ledger 经 U3.set_ledger 注入（鸭子类型 append(event) -> None），
不导入 U1 实现代码。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Dict, List, Literal, Optional, Pattern, Tuple, TypedDict

from . import u3_control_plane_gate as _gate_module
from .u3_control_plane_gate import (
    ActionContext,
    ReplyStrategy,
    evaluate as _u3_evaluate,
    register_decision_rule,
    set_ledger as _u3_set_ledger,
)

logger = logging.getLogger("u3.a3_declaration")

# 与 U3 求值层一致的声明效果优先级（deny > ask > allow）
_EFFECT_PRIORITY: Dict[ReplyStrategy, int] = {"deny": 3, "ask": 2, "allow": 1}
_VALID_EFFECTS = frozenset(_EFFECT_PRIORITY)
_VALID_ACTIONS = frozenset({"read", "write", "delete", "run", "*"})


# ---- 1. DSL 数据结构（对齐 public/config_template/resource_boundary_declaration.schema.json） ----


class BoundaryDeclaration(TypedDict):
    """单条资源边界声明：{agent, action, resource, effect} 四元组。"""

    agent: str
    action: str
    resource: str
    effect: Literal["allow", "ask", "deny"]


# 内置默认声明（对齐 schema defaults.declarations）：长程必需 **27 条**
# （2026-10-05 F20 E3 治理族能力矩阵全平齐，人类批准 6×8 全格有值；方案档
# .trae/documents/20261005_模块3_F20E3能力平齐四落点落地.md + 决策档
# .trae/specs/f20-abort-and-subagent-tooling/evidence/e3_matrix_decision.md）。
# 历史沿革：S2 Task 5 六条（public 契约归 Geass、锚点归 Homura + * 兜底 deny、
# GN-004 产出隔离）→ S3a Task 2 新增 run 词法级拦截 + 沙箱治理 → 2026-08-27
# s0601（三族标准名统一配套）schema defaults 对齐实现侧 14 条 → 2026-10-05 F20 E3
# 全平齐 26 条：删 2（GN-004 `write * deny` 兜底——平齐化；`* run sandbox/** deny`
# 宽拦截——收窄为 sandbox/public/**），新增 run 属主例外 8 条（Geass/Homura 各 2、
# GN-004 deny 3、外加既有 GN-004 `run * allow` 保留）与 delete 红线 6 条
# → 2026-10-19 P4 补口 27 条：GN-004 组补 `write sandbox/public/** deny`
# （sandbox/public 与 public 同构受治；变更档 20261019_模块3_P4_GN004沙箱保护补口.md）。
DEFAULT_DECLARATIONS: List[BoundaryDeclaration] = [
    # ---- 写权独占：public 契约归 Geass（其余 deny）----
    {"agent": "Geass", "action": "write", "resource": "public/**", "effect": "allow"},
    {"agent": "*", "action": "write", "resource": "public/**", "effect": "deny"},
    # ---- 写权独占：.anchors 状态归 Homura（其余 deny）----
    {"agent": "Homura", "action": "write", "resource": ".anchors/**", "effect": "allow"},
    {"agent": "*", "action": "write", "resource": ".anchors/**", "effect": "deny"},
    # ---- GN-004 读/run 能力面（2026-08-27 三族标准名全局统一 Batch A，人类裁决立项）：
    # agent 键统一为标准形 "GN-004"——系统内 id 与对外显示同名同形；本声明层为三族名
    # 唯一真相源，编译器不再做任何大小写变换（旧 lower() 会把 "GN-004" 压成
    # 核不认识的 "gn-004"，是历史上声明层↔核键漂移的结构性根因）。历史小写
    # 账本（jsonl/sqlite）不回填，消费方读时归一容忍；merge 时旧小写/连字符
    # 键经 madoka_compiler._OBSOLETE_AGENT_KEYS 显式剔除（禁止新旧并存）。----
    {"agent": "GN-004", "action": "read", "resource": "*", "effect": "allow"},
    {"agent": "GN-004", "action": "run", "resource": "*", "effect": "allow"},
    # ---- GN-004 写面平齐（2026-10-05 F20 E3，人类批准）：删 `write * deny` 兜底。
    # 原「* deny 在前、sandbox 例外 allow 在后压兜底」（findLast 末条命中者胜，
    # 2026-08-25 S3b ④b 实锤）的顺序语义随兜底删除失效；GN-004 写面与全员一致——
    # 红线路径经 * 兜底 deny（见下）+ sandbox 显式 allow + 其余无声明 passthrough
    # （U3 放行 / 核侧默认 ask）。----
    {"agent": "GN-004", "action": "write", "resource": "sandbox/**", "effect": "allow"},
    # ---- 2026-10-19 P4 补口（人类批准方案 A）：GN-004 `write sandbox/public/**` deny——
    # sandbox/public/** 与 public/** 同构受治（S3a 沙箱治理原则），GN-004 组内 deny 压过
    # 上方 sandbox/** 宽 allow（声明层组内 deny>ask>allow 取最高）；不补 * 组（O-1）。----
    {"agent": "GN-004", "action": "write", "resource": "sandbox/public/**", "effect": "deny"},
    # ---- run 词法级拦截（S3a Task 2.4 / spec §五-6 / Case 4）：bash 命令文本含
    # 受保护路径 token 即 deny；2026-10-05 F20 E3 收窄 `sandbox/**` 宽拦截 → 仅
    # sandbox/public/**（sandbox 为 GN-004 等验证工作区，非受保护面）。----
    {"agent": "*", "action": "run", "resource": "public/**", "effect": "deny"},
    {"agent": "*", "action": "run", "resource": ".anchors/**", "effect": "deny"},
    {"agent": "*", "action": "run", "resource": "sandbox/public/**", "effect": "deny"},
    # ---- run 属主例外（2026-10-05 F20 E3 新增，人类批准）：Geass 可 run public/
    # （契约校验脚本）、Homura 可 run .anchors/（状态校验脚本）；属主组内 deny 例外
    # 收尾（声明层组内 deny>ask>allow 取最高：属主 run 红线仍被拦）。----
    {"agent": "Geass", "action": "run", "resource": "*", "effect": "allow"},
    {"agent": "Geass", "action": "run", "resource": ".anchors/**", "effect": "deny"},
    {"agent": "Homura", "action": "run", "resource": "*", "effect": "allow"},
    {"agent": "Homura", "action": "run", "resource": "public/**", "effect": "deny"},
    {"agent": "Homura", "action": "run", "resource": "sandbox/public/**", "effect": "deny"},
    # ---- GN-004 run 红线（2026-10-05 F20 E3 新增）：压过同组 `run * allow`——
    # 声明层组内 deny 优先，GN-004 run 碰 public/.anchors/sandbox-public 仍被拦。----
    {"agent": "GN-004", "action": "run", "resource": "public/**", "effect": "deny"},
    {"agent": "GN-004", "action": "run", "resource": ".anchors/**", "effect": "deny"},
    {"agent": "GN-004", "action": "run", "resource": "sandbox/public/**", "effect": "deny"},
    # ---- S3a 沙箱治理（2026-08-14 缺口修复）：sandbox/public/** 与 public/** 同构受治理——
    # 草稿区（契约草稿工作区）演练不改真实契约，但契约修改流程仍须 EC-7 + Geass 接管，
    # 否则沙箱成为绕过治理链路的自由写入点（实测透传 allow）。写权仍独占 Geass。----
    {"agent": "Geass", "action": "write", "resource": "sandbox/public/**", "effect": "allow"},
    {"agent": "*", "action": "write", "resource": "sandbox/public/**", "effect": "deny"},
    # ---- delete 红线（2026-10-05 F20 E3 新增，人类批准）：受保护路径删除默认 deny，
    # Geass delete public/sandbox-public 与 Homura delete .anchors 为属主例外——与
    # 写权独占同构（具体组命中即采用：Geass allow 优先于 * deny）。----
    {"agent": "*", "action": "delete", "resource": "public/**", "effect": "deny"},
    {"agent": "*", "action": "delete", "resource": ".anchors/**", "effect": "deny"},
    {"agent": "*", "action": "delete", "resource": "sandbox/public/**", "effect": "deny"},
    {"agent": "Geass", "action": "delete", "resource": "public/**", "effect": "allow"},
    {"agent": "Geass", "action": "delete", "resource": "sandbox/public/**", "effect": "allow"},
    {"agent": "Homura", "action": "delete", "resource": ".anchors/**", "effect": "allow"},
]


def validate_declaration(decl: BoundaryDeclaration) -> None:
    """校验单条声明结构（对齐 schema 的 boundary_declaration 必填与枚举约束）。

    Raises:
        ValueError: 声明缺失必填字段 / effect 或 action 取值非法。
    """
    if not isinstance(decl, dict):
        raise ValueError(
            "声明必须是对象（agent/action/resource/effect 四元组），"
            f"收到 {type(decl).__name__}"
        )
    for field in ("agent", "action", "resource", "effect"):
        if field not in decl:
            raise ValueError(f"声明缺少必填字段 {field!r}：{decl}")
    for field in ("agent", "resource"):
        value = decl[field]
        if not isinstance(value, str) or not value:
            raise ValueError(f"声明字段 {field!r} 必须为非空字符串：{decl}")
    if decl["effect"] not in _VALID_EFFECTS:
        raise ValueError(
            f"声明 effect 非法 {decl['effect']!r}，应为 {sorted(_VALID_EFFECTS)} 之一"
        )
    if decl["action"] not in _VALID_ACTIONS:
        raise ValueError(
            f"声明 action 非法 {decl['action']!r}，应为 {sorted(_VALID_ACTIONS)} 之一"
        )


# ---- 2. 路径匹配层：glob（* 单层 / ** 多层）编译 ----------------------------------


def _compile_glob(pattern: str) -> Pattern[str]:
    """将带通配符的 glob 模式编译为正则。

    通配语义与 schema「与 OpenCode 核 permission 三元组的 wildcard 匹配语义一致」：
    - ``*``：单层通配，不跨越 ``/``；
    - ``**``：多层通配，可跨越任意层级的 ``/``（含空段）。
    """
    parts: List[str] = []
    index = 0
    length = len(pattern)
    while index < length:
        char = pattern[index]
        if char == "*":
            if index + 1 < length and pattern[index + 1] == "*":
                parts.append("(?:.*)")  # ** 跨多层
                index += 2
                continue
            parts.append("[^/]*")  # * 单层
            index += 1
            continue
        if char == "?":
            parts.append("[^/]")
            index += 1
            continue
        parts.append(re.escape(char))
        index += 1
    return re.compile("^" + "".join(parts) + "$")


_RUN_TOKEN_SPLIT_RE = re.compile(r"[^\s\"'`;&|()<>]+")


def _split_run_command_tokens(command: str) -> List[str]:
    """词法级切分 bash 命令文本为候选路径 token（spec §五-6 run 拦截）。

    按空白/引号/反引号/管道/逻辑连接符/重定向符切分，去除包裹引号，
    返回候选 token 列表。只做词法切分、不做语义理解——命令文本含受保护
    路径 token 时由声明层资源 glob 命中即触发（六稿：A3 只做路径匹配，
    不做语义比对；词法级实拦，不做语义解析）。

    Args:
        command: run 命令文本（POSIX 风格；Windows 反斜杠路径由调用方归一化）。

    Returns:
        List[str]: 去引号后的候选 token 列表（空文本返回空列表）。
    """
    result: List[str] = []
    for token in _RUN_TOKEN_SPLIT_RE.findall(command):
        stripped = token.strip("'\"`")
        if stripped:
            result.append(stripped)
    return result


# ---- 3. 声明编译：per-agent ruleset 注册到 U3 -------------------------------------


class AgentRuleset:
    """单 agent 组的声明集：同一 agent 值（或通配 *）的声明编译结果。

    作为 A3BoundaryRuleset 的内部组成（不直接注册）：负责 agent 匹配与组内
    action/resource 的 glob 匹配，返回组内命中的最高优先级 effect
    （deny > ask > allow，与 U3 求值层同语义）。
    """

    def __init__(self, agent_pattern: str, declarations: List[BoundaryDeclaration]) -> None:
        self.agent_pattern = agent_pattern
        self._agent_re = _compile_glob(agent_pattern)
        self._matchers: List[Tuple[Pattern[str], Pattern[str], ReplyStrategy]] = []
        for decl in declarations:
            self._matchers.append(
                (
                    _compile_glob(decl["action"]),
                    _compile_glob(decl["resource"]),
                    decl["effect"],
                )
            )

    def agent_matches(self, agent: str) -> bool:
        """判定给定 agent 是否属于本组。"""
        return bool(self._agent_re.match(agent))

    def match_group(self, context: ActionContext) -> Optional[ReplyStrategy]:
        """组内对 action/resource 做 glob 匹配，返回命中的最高优先级 effect。

        run 动作（bash 命令文本）走**词法级拦截**：命令文本切分为候选路径
        token，任一 token 命中声明的资源模式即命中（S3a Task 2.4 / spec
        §五-6——含受保护路径 token 即触发，不做语义理解）；其余动作保持
        整段 resource 串 glob 匹配。

        Returns:
            Optional[ReplyStrategy]: 命中则返回最高优先级 effect，未命中返回 None。
        """
        action = _gate_module._normalize_action(context.get("action", ""))
        # 资源归一化（单一真相源 _gate_module._normalize_resource）：剥离项目根前缀与
        # ./，绝对路径（d:/eureka_agent/public/...）归一化为相对路径后与声明层 glob
        # 对齐——修复 S3a 绝对路径绕过缺口（2026-08-14 13:55 会话实证：绝对路径写
        # public/ 契约未被 `public/**` 命中而透传 allow，真实契约被直接改写）。
        resource = _gate_module._normalize_resource(context.get("resource", ""))
        candidates = _split_run_command_tokens(resource) if action == "run" else [resource]
        # run 的 token 级绝对路径（命令文本内嵌 d:/eureka_agent/public/...）在拆分后
        # 才出现，需逐 token 再归一化，否则不命中 `public/**` glob 被放行（同上缺口）。
        if action == "run":
            candidates = [_gate_module._normalize_resource(c) for c in candidates]
        best: Optional[ReplyStrategy] = None
        best_priority = 0
        for action_re, resource_re, effect in self._matchers:
            if not action_re.match(action):
                continue
            for candidate in candidates:
                if resource_re.match(candidate):
                    priority = _EFFECT_PRIORITY[effect]
                    if priority > best_priority:
                        best = effect
                        best_priority = priority
        return best


class A3BoundaryRuleset:
    """A3 资源边界复合规则：具体 agent 组优先，* 兜底组次之。

    满足 U3 DecisionRule 协议（decide(context) -> Optional[ReplyStrategy]）：
    1. 对 context.agent 命中的所有具体 agent 组求值，任一命中即返回该组最高
       effect（具体 agent 声明优先于 * 兜底——Geass allow 优先于 * deny 的来源）；
    2. 具体组均未命中（None）时，回落到 agent="*" 兜底组求值；
    3. 全部未命中返回 None 放弃裁决（交 U3 透传档或其他规则）。

    该规则作为整体经 U3.register_decision_rule() 注册，跨规则优先级
    （deny > ask > allow）仍由 U3.evaluate 聚合保证。
    """

    def __init__(
        self,
        name: str,
        specific_rulesets: List[AgentRuleset],
        fallback_ruleset: Optional[AgentRuleset],
    ) -> None:
        self.name = name
        self._specific_rulesets = list(specific_rulesets)
        self._fallback_ruleset = fallback_ruleset

    def decide(self, context: ActionContext) -> Optional[ReplyStrategy]:
        agent = context.get("agent", "")
        best: Optional[ReplyStrategy] = None
        best_priority = 0
        for ruleset in self._specific_rulesets:
            if not ruleset.agent_matches(agent):
                continue
            outcome = ruleset.match_group(context)
            if outcome is not None:
                priority = _EFFECT_PRIORITY[outcome]
                if priority > best_priority:
                    best = outcome
                    best_priority = priority
        if best is not None:
            return best  # 具体 agent 组已裁决，兜底组不参与
        if self._fallback_ruleset is not None and self._fallback_ruleset.agent_matches(agent):
            return self._fallback_ruleset.match_group(context)
        return None  # 无声明命中，放弃裁决


def compile_declarations(declarations: List[BoundaryDeclaration]) -> A3BoundaryRuleset:
    """编译声明数组为 A3 复合规则（不注册）。

    同一 agent 值的声明合并为一个 AgentRuleset；agent="*" 的声明单独成为兜底组。

    Args:
        declarations: 资源边界声明数组。

    Returns:
        A3BoundaryRuleset: 声明集编译出的复合规则实例。

    Raises:
        ValueError: 声明数组含非法条目（见 validate_declaration）。
    """
    groups: Dict[str, List[BoundaryDeclaration]] = {}
    for decl in declarations:
        validate_declaration(decl)
        groups.setdefault(decl["agent"], []).append(decl)

    specific_rulesets: List[AgentRuleset] = []
    fallback_ruleset: Optional[AgentRuleset] = None
    for agent, decls in groups.items():
        ruleset = AgentRuleset(agent_pattern=agent, declarations=decls)
        if agent == "*":
            fallback_ruleset = ruleset
        else:
            specific_rulesets.append(ruleset)
    return A3BoundaryRuleset(
        name="a3:resource-boundary",
        specific_rulesets=specific_rulesets,
        fallback_ruleset=fallback_ruleset,
    )


# A3 已注册的规则名集合（供重装时精确卸载，仅管理本模块注册过的规则）
_A3_RULE_NAMES: set = set()


def _uninstall_a3_rules() -> None:
    """卸载本模块上次注册的 A3 规则。

    U3 无公开 unregister 接口，此处仅操作 U3 注册表中本模块注册过的键
    （同包内访问，不影响其他模块注册的规则）。
    """
    for name in tuple(_A3_RULE_NAMES):
        _gate_module._RULE_REGISTRY.pop(name, None)
    _A3_RULE_NAMES.clear()


def install_declarations(declarations: List[BoundaryDeclaration]) -> int:
    """编译声明数组并安装到 U3（先卸载本模块上次注册的 A3 规则，再注册新规则）。

    可扩展性入口：向声明数组新增/修改一条声明（仅改声明列表，不改匹配代码）后
    重新调用本函数，新规则即生效。

    Args:
        declarations: 资源边界声明数组（BoundaryDeclaration 四元组列表）。

    Returns:
        int: 注册条数（恒为 1——A3 声明集编译为单条复合规则）。

    Raises:
        ValueError: 声明数组含非法条目。
        RuleRegistrationError: U3 注册失败。
    """
    _uninstall_a3_rules()
    ruleset = compile_declarations(declarations)
    register_decision_rule(ruleset)
    _A3_RULE_NAMES.add(ruleset.name)
    logger.info(
        "A3 声明已安装：%d 条声明 -> 1 条复合规则（%d 个具体 agent 组 + 兜底组）",
        len(declarations),
        len(ruleset._specific_rulesets),
    )
    return 1


def install_default_declarations() -> int:
    """安装内置默认声明（对齐 schema defaults.declarations）并注册到 U3。"""
    return install_declarations(DEFAULT_DECLARATIONS)


# ---- 4. 拦截事件落 U1（转发 U3 的 ledger 注入与求值入口） --------------------------


def set_ledger(ledger: object) -> None:
    """注入 U1 治理事件日志（转发 U3.set_ledger——裁决落账由 U3 求值层统一完成）。

    拦截（evaluate -> deny）时 U3 自动写入治理事件：
    event_type=permission_裁决, source=规则引擎, decision=deny,
    rationale 含 agent/action/resource。

    Args:
        ledger: 满足 U1 Ledger 协议（含 append(event) 方法）的实现实例。
    """
    _u3_set_ledger(ledger)


def evaluate(action_context: ActionContext) -> ReplyStrategy:
    """A3 裁决入口：对动作上下文做声明层裁决。

    转发 U3.evaluate（跨规则 deny > ask > allow 聚合 + 裁决结果落 U1 ledger）。
    规则不匹配时按 U3 透传档返回 "allow"。

    Args:
        action_context: 执行动作上下文（Permission 三元组 + 会话上下文）。

    Returns:
        ReplyStrategy: "allow" / "ask" / "deny"。
    """
    return _u3_evaluate(action_context)


# ---- 5. 声明加载：从 JSON 文件读取（对齐 schema 格式） -----------------------------


def load_declarations(path: str) -> List[BoundaryDeclaration]:
    """从 JSON 文件加载声明数组。

    兼容两种顶层结构：直接为 declarations 数组，或 schema 顶层对象
    （{"declarations": [...], "defaults": {...}}，缺省回退 defaults.declarations）。

    Args:
        path: JSON 文件绝对路径。

    Returns:
        List[BoundaryDeclaration]: 校验通过的声明数组。

    Raises:
        ValueError: 文件内容不是合法声明数组（含非法条目）。
    """
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if isinstance(data, dict):
        declarations = data.get("declarations")
        if declarations is None:
            defaults = data.get("defaults")
            declarations = defaults.get("declarations") if isinstance(defaults, dict) else None
    else:
        declarations = data
    if not isinstance(declarations, list):
        raise ValueError(f"声明文件 {path} 未包含合法的 declarations 数组")
    result: List[BoundaryDeclaration] = []
    for decl in declarations:
        validate_declaration(decl)
        result.append(decl)
    return result
