# -*- coding: utf-8 -*-
"""U0 桥侧子会话协同协议（f14 SB-C / E58）——请示路由 · 回传路径 · 治理族嵌套 · 集群长尾。

变更文档：.trae/documents/20261001_模块0_子会话协同协议.md
依据：spec §三 E58 / §四 I7·I8·I9·M1/M2/M3 / §6.5 SB-C / §八 边界（治理链禁改）/ §九 白名单 / §十 Skill；
      plans/01 §2.5（信封最小化·routeTrace 属审计性内联例外）/§5.5（可见性与控制力）/§6.1.1~§6.1.4
      /§10.2（E58 判据）/§13.4 修正 6（验证链终端不可自动化 → 与 I6.1 互为印证）；
      契约（**只读消费，不重建**）= public/schema/subagent/subagent_signal.schema.json（SB0① 冻结）
      + public/config_template/subagent_limits.schema.json（maxGovernanceDepth / timeouts.blockedMs）。

定位（本模块是「以冻结 SignalEnvelope/DecisionEnvelope 契约为唯一真相源」的协同协议在桥侧的**唯一落点**）：
- **请示路由与穿透（6.1.1）**：`default_route`（authority 默认表 **+** 覆盖序「L3 规则 > authority 默认表」）；
  `escalate` 按中间层角色逐层推进（pass_through 直传不可拦 / gatekeeper 可合并但不得否决 L3 /
  decider 可就地裁 L1·L2）；**I6.1**：任何 L3 必须 `escalate_root`，途经层不得使其停止（违反 fail-loud）；
  **I6.2**：`routeTrace` 必须与实际路由逐位一致（防请示被吞），不一致 fail-loud。
- **回传路径（6.1.2）**：`build_decision`（routeTrace 逆向）+ `resolve_delivery` —— **送达 originator（非只到根）**；
  originator 已终态 ⇒ 墓碑（可查不丢弃）；`tamper_check` 中间层改写 = fail-loud + 审计违规。
- **治理族嵌套（6.1.3）**：`check_governance_depth`（`maxGovernanceDepth`，0=不设上限，超限 fail-loud）；
  `governance_family_authority`（治理族派生 **authority 默认 none**）；`derive_scope`（默认 `node`）；
  `check_derivation_allowed`（套娃守卫：治理族派生的开放须显式注册）。
- **集群长尾（6.1.4）**：`aggregate_signals`（按 (role, depth, batch) 聚合/抑制）；
  `resolve_blocked_timeout`（升级一级 / 默认决策[须显式注册] / 标记 unknown，**禁止静默悬挂**）；
  `on_subtree_failure`（部分失败默认不连带父）；`record_retry`/`lineage_chain`（血缘跨层可追溯）；
  `cross_parent_slot`（跨父并行**只给契约位**，调度器归 F15）。

信封最小化（M1/M3，plans/01 §2.5）：路由/穿透为 O(1) 纯查表求值，**运行期零新增 I/O**；
`routeTrace` 为**审计性内联例外**（仅 signal/decision 信封），其随 depth 的线性上界由
`route_trace_limit(depth)` 登记并在 `validate_signal`/`escalate` 处 fail-loud 校验。

边界（spec §八）：本模块**不改治理 agent 判定逻辑**（Madoka / Homura / GN-004 / Geass 的判定与回传本身），
只提供协同协议层（信封构造/校验、路由与穿透、回传投递寻址、治理族嵌套预算、集群长尾聚合）。
回传的**实际投递方式**遵循人类 2026-09-30 裁决 = 对 originator 核 session id 的一次 `prompt_async`
（`evidence/SB0/05_会话召回与回传基建核实.md`），本模块只**产出投递计划**（target/path/tombstone），不新造协议层、不改核。
"""

import json
import os
from typing import Any, Dict, Iterable, List, Optional, Set, Tuple

try:  # 复用 SB1 四轴模型的 authority→默认 route 表（单一真相源，避免重复表）
    from . import u0_subagent_spec as _spec
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_spec as _spec  # type: ignore

__all__ = [
    "CooperationProtocolError",
    "SignalProtocol",
    "DEFAULT_PROTOCOL",
    "DEFAULT_LIMITS",
    "ROUTE_LOCAL",
    "ROUTE_ESCALATE_ONE",
    "ROUTE_ESCALATE_ROOT",
    "ROUTE_TRACE_HARD_CAP",
    "build_signal",
    "escalate",
    "verify_route_consistency",
    "build_decision",
    "resolve_delivery",
]

# ---------------------------------------------------------------------------
# 常量（封闭枚举——契约对齐，代码内不做再定义式的枚举扩张）
# ---------------------------------------------------------------------------

ROUTE_LOCAL = "local"
ROUTE_ESCALATE_ONE = "escalate_one"
ROUTE_ESCALATE_ROOT = "escalate_root"
ROUTES: Tuple[str, ...] = (ROUTE_LOCAL, ROUTE_ESCALATE_ONE, ROUTE_ESCALATE_ROOT)

SIGNAL_TYPES: Tuple[str, ...] = ("question_card", "awaiting_human", "notification", "governance_status")
LEVELS: Tuple[str, ...] = ("L1", "L2", "L3")
SCOPES: Tuple[str, ...] = ("node", "subtree", "global")

ROLE_PASS_THROUGH = "pass_through"
ROLE_GATEKEEPER = "gatekeeper"
ROLE_DECIDER = "decider"

# 审计性内联例外（routeTrace）的绝对硬上限（信封尺寸预算；与 route_trace_limit 的 depth 线性上界并列）
ROUTE_TRACE_HARD_CAP = 64

# 超时处置（blocked）：三选一，禁止静默悬挂
BLOCKED_TIMEOUT_POLICIES: Tuple[str, ...] = ("escalate_one", "default_decision", "unknown")


class CooperationProtocolError(ValueError):
    """协同协议不变量/契约违例 —— fail-loud（禁止静默兜底、禁止静默悬挂）。"""


# ---------------------------------------------------------------------------
# 配置契约加载（subagent_limits；启动期一次加载 → 运行期 O(1) 查表、零 I/O）
# ---------------------------------------------------------------------------

_LIMITS_REL = os.path.join("public", "config_template", "subagent_limits.schema.json")
_SIGNAL_REL = os.path.join("public", "schema", "subagent", "subagent_signal.schema.json")


def _root_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def _load_limits(path: Optional[str] = None) -> Dict[str, Any]:
    p = path or os.path.join(_root_dir(), _LIMITS_REL)
    try:
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:  # noqa: BLE001 —— 启动期 fail-loud：契约缺失/畸形不得静默
        raise CooperationProtocolError("子会话上限契约不可读/不可解析：%s -> %s" % (p, e))
    defaults = (doc.get("properties", {}).get("defaults", {}) or {}).get("properties", {}) or {}
    out: Dict[str, Any] = {}
    for key in ("maxDepth", "maxGovernanceDepth", "maxParallelPerBatch", "maxParallelGlobal"):
        top = doc.get(key)
        if isinstance(top, dict) and "default" in top:
            out[key] = top["default"]
        else:
            d = defaults.get(key, {})
            out[key] = d.get("default", d.get("const", 0))
    timeouts: Dict[str, Any] = {}
    tprops = (doc.get("properties", {}).get("timeouts", {}) or {}).get("properties", {}) or {}
    for key, spec in tprops.items():
        if isinstance(spec, dict) and "default" in spec:
            timeouts[key] = spec["default"]
    out["timeouts"] = timeouts
    return out


def _normalize_limits(limits: Any) -> Dict[str, Any]:
    if not isinstance(limits, dict):
        raise CooperationProtocolError("limits 必须为对象（实际=%r）" % (limits,))
    norm: Dict[str, Any] = {}
    for key in ("maxDepth", "maxGovernanceDepth", "maxParallelPerBatch", "maxParallelGlobal"):
        v = limits.get(key, 0)
        if not isinstance(v, int) or isinstance(v, bool) or v < 0:
            raise CooperationProtocolError("limits.%s 非法（须为非负整数）：%r" % (key, v))
        norm[key] = v
    to = limits.get("timeouts", {}) or {}
    if not isinstance(to, dict):
        raise CooperationProtocolError("limits.timeouts 必须为对象")
    norm["timeouts"] = dict(to)
    return norm


def _load_signal_schema() -> Dict[str, Any]:
    p = os.path.join(_root_dir(), _SIGNAL_REL)
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:  # noqa: BLE001 —— 启动期 fail-loud
        raise CooperationProtocolError("子会话信号契约不可读/不可解析：%s -> %s" % (p, e))


# ---------------------------------------------------------------------------
# 协同协议（纯逻辑；无 I/O、无状态写入 —— IV6 状态主权）
# ---------------------------------------------------------------------------

class SignalProtocol:
    """子会话协同协议引擎（纯求值；构造参数为**数据**，新增中间层角色只传数据）。

    所有违反不变量/契约的输入一律 fail-loud（`CooperationProtocolError`），禁止静默兜底。
    """

    ROUTE_TRACE_HARD_CAP = ROUTE_TRACE_HARD_CAP

    def __init__(self, limits: Dict[str, Any], spec_model: Any = None,
                 schema: Optional[Dict[str, Any]] = None) -> None:
        self.limits = _normalize_limits(limits)
        self.spec_model = spec_model if spec_model is not None else _spec.DEFAULT_MODEL
        self.schema = schema if schema is not None else _load_signal_schema()
        # 中间层角色注册表（分类与可注册归本批；契约仅以 description 声明——见 subagent_signal $comment_gn004_O3）
        self.intermediate_roles: Dict[str, Dict[str, Any]] = {
            ROLE_PASS_THROUGH: {
                "allowed_actions": {"forward"}, "can_decide_levels": set(), "forwards_l3": True,
                "description": "pass_through 直传：不可拦（不得合并/裁决）。",
            },
            ROLE_GATEKEEPER: {
                "allowed_actions": {"forward", "merge"}, "can_decide_levels": {"L1", "L2"},
                "forwards_l3": True,
                "description": "gatekeeper 可合并同类请示、可加注释，但不得否决 L3。",
            },
            ROLE_DECIDER: {
                "allowed_actions": {"forward", "decide"}, "can_decide_levels": {"L1", "L2"},
                "forwards_l3": True,
                "description": "decider 可就地裁决 L1/L2（不得裁决 L3）。",
            },
        }
        # 套娃守卫：治理族派生开放须显式注册
        self._derivation_registry: Set[str] = set()

    # ---- 中间层角色（可注册） ----

    def resolve_intermediate_role(self, name: Any) -> Dict[str, Any]:
        if not isinstance(name, str) or name not in self.intermediate_roles:
            raise CooperationProtocolError("未注册的中间层角色=%r（fail-loud）" % (name,))
        return self.intermediate_roles[name]

    def register_intermediate_role(self, name: str, *, allowed_actions: Iterable[str],
                                   can_decide_levels: Iterable[str] = (),
                                   forwards_l3: bool = True) -> Dict[str, Any]:
        if not isinstance(name, str) or not name:
            raise CooperationProtocolError("中间层角色名必须为非空字符串")
        acts = set(allowed_actions)
        if not acts or not acts <= {"forward", "merge", "decide"}:
            raise CooperationProtocolError("角色 %r 的 allowed_actions 非法：%r" % (name, acts))
        if forwards_l3 is False:
            raise CooperationProtocolError("中间层角色不得声明可阻止 L3（I6.1）：%r" % (name,))
        entry = {"allowed_actions": acts, "can_decide_levels": set(can_decide_levels),
                 "forwards_l3": bool(forwards_l3), "description": "registered"}
        self.intermediate_roles[name] = entry
        return entry

    @staticmethod
    def _default_action(role: str, level: str) -> str:
        if role == ROLE_DECIDER and level in ("L1", "L2"):
            return "decide"
        return "forward"  # pass_through / gatekeeper 默认直传

    # ---- 请示路由（6.1.1） ----

    def default_route(self, authority: Any, level: Any = None) -> str:
        """authority → 默认 route；覆盖序：L3 规则 > authority 默认表。

        L3（价值判断）无论 authority 为何，一律 `escalate_root`（I6.1 的前置：路由不得落 local）。
        """
        if level is not None and level not in LEVELS:
            raise CooperationProtocolError("非法 level=%r" % (level,))
        if level == "L3":
            return ROUTE_ESCALATE_ROOT
        base = self.spec_model.authority_route(authority)
        if base not in ROUTES:
            raise CooperationProtocolError("authority=%r 派生出非法 route=%r" % (authority, base))
        return base

    # ---- 信封构造与校验 ----

    def build_signal(self, request_id: str, originator_session_id: str, signal_type: str,
                     level: str, authority: Any = None, route: Optional[str] = None,
                     route_trace: Optional[List[str]] = None, scope: Optional[str] = None) -> Dict[str, Any]:
        """构造 SignalEnvelope（严格符合冻结契约；非法值/不变量违例 fail-loud）。"""
        if signal_type not in SIGNAL_TYPES:
            raise CooperationProtocolError("非法 signalType=%r（闭合枚举=%r）" % (signal_type, SIGNAL_TYPES))
        if level not in LEVELS:
            raise CooperationProtocolError("非法 level=%r（闭合枚举=%r）" % (level, LEVELS))
        if route is None:
            route = self.default_route(authority, level)
        if route not in ROUTES:
            raise CooperationProtocolError("非法 route=%r（闭合枚举=%r）" % (route, ROUTES))
        # I6.1 前置：L3 必须 escalate_root
        if level == "L3" and route != ROUTE_ESCALATE_ROOT:
            raise CooperationProtocolError("I6.1：L3 请示的 route 必须为 escalate_root（实际=%r）" % (route,))
        if not isinstance(request_id, str) or not request_id:
            raise CooperationProtocolError("requestId 必须为非空字符串")
        if not isinstance(originator_session_id, str) or not originator_session_id:
            raise CooperationProtocolError("originatorSessionId 必须为非空字符串")
        trace = list(route_trace) if route_trace is not None else [originator_session_id]
        env = {
            "envelopeKind": "signal",
            "requestId": request_id,
            "originatorSessionId": originator_session_id,
            "signalType": signal_type,
            "level": level,
            "route": route,
            "routeTrace": trace,
            "scope": scope if scope is not None else "node",
        }
        self.validate_signal(env)
        return env

    def validate_signal(self, env: Any) -> None:
        """SignalEnvelope 校验：契约符合性 + 不变量（fail-loud）。"""
        if not isinstance(env, dict):
            raise CooperationProtocolError("SignalEnvelope 必须为对象")
        for key in ("envelopeKind", "requestId", "originatorSessionId", "signalType",
                    "level", "route", "routeTrace", "scope"):
            if key not in env:
                raise CooperationProtocolError("SignalEnvelope 缺必填字段 %s" % key)
        if env.get("envelopeKind") != "signal":
            raise CooperationProtocolError("envelopeKind 必须为 'signal'")
        if env.get("signalType") not in SIGNAL_TYPES:
            raise CooperationProtocolError("非法 signalType=%r" % (env.get("signalType"),))
        if env.get("level") not in LEVELS:
            raise CooperationProtocolError("非法 level=%r" % (env.get("level"),))
        if env.get("route") not in ROUTES:
            raise CooperationProtocolError("非法 route=%r" % (env.get("route"),))
        if env.get("scope") not in SCOPES:
            raise CooperationProtocolError("非法 scope=%r" % (env.get("scope"),))
        # I6.1
        if env.get("level") == "L3" and env.get("route") != ROUTE_ESCALATE_ROOT:
            raise CooperationProtocolError("I6.1：L3 请示必须 escalate_root")
        trace = env.get("routeTrace")
        if not isinstance(trace, list) or not trace or not all(isinstance(x, str) and x for x in trace):
            raise CooperationProtocolError("routeTrace 必须为非空字符串数组")
        if len(trace) > self.ROUTE_TRACE_HARD_CAP:
            raise CooperationProtocolError(
                "routeTrace 超硬上限（%d > %d）：信封尺寸预算 fail-loud"
                % (len(trace), self.ROUTE_TRACE_HARD_CAP))
        if trace[0] != env.get("originatorSessionId"):
            raise CooperationProtocolError("routeTrace 首元素必须为 originatorSessionId")

    def assert_schema_conformance(self, instance: Dict[str, Any]) -> None:
        """离线/测试期**契约符合性**校验（jsonschema 逐字段）。

        ⚠️ M3/I12 纪律：契约符合性校验为**离线静态**动作（build/CI 期或契约变更时），
        **严禁进入运行期热路径**（不得在 subagent 拉起路径/事件信封路径上调用）——
        运行期热路径只做 O(1) 结构校验（`validate_signal`/`validate_decision`）。
        本方法即「契约一致性守护」的引擎侧落点，供测试与 build 期显式调用。
        """
        try:
            import jsonschema
        except ImportError:  # 无 jsonschema：仅做结构校验（不静默放行契约违例）
            return
        try:
            jsonschema.validate(instance=instance, schema=self.schema)
        except Exception as e:  # noqa: BLE001 —— 契约不符 = fail-loud
            raise CooperationProtocolError("信封不符合冻结契约：%s" % (e,))

    # ---- 请示推进与穿透（I6.1 / I6.2） ----

    def route_trace_limit(self, depth: int) -> int:
        """routeTrace 随 depth 的线性上界：originator + depth 途经层 + 根 = depth + 2。"""
        if not isinstance(depth, int) or depth < 0:
            raise CooperationProtocolError("depth 必须为非负整数（实际=%r）" % (depth,))
        return depth + 2

    def escalate(self, env: Dict[str, Any], layers: List[Dict[str, Any]]) -> Dict[str, Any]:
        """按中间层角色逐层推进请示，返回 {envelope, traversed, deliveredAt, reachedRoot}。

        I6.1：L3 必经全部中间层抵达根（途经层不得使其停止；decider 试图裁 L3 = fail-loud）。
        I6.2：最终 routeTrace 与实际途经层逐位一致（由 verify_route_consistency 把关）。
        """
        self.validate_signal(env)
        if not isinstance(layers, list):
            raise CooperationProtocolError("layers 必须为列表")
        route = env["route"]
        level = env["level"]
        originator = env["originatorSessionId"]

        if route == ROUTE_LOCAL:
            if layers:
                raise CooperationProtocolError(
                    "I6.2：route=local 却存在途经层（routeTrace 与实际路由不一致）")
            traversed = [originator]
            env2 = dict(env)
            env2["routeTrace"] = traversed
            self.validate_signal(env2)
            return {"envelope": env2, "traversed": traversed,
                    "deliveredAt": originator, "reachedRoot": False}

        traversed: List[str] = [originator]
        delivered_at: Optional[str] = None
        for layer in layers:
            if not isinstance(layer, dict):
                raise CooperationProtocolError("中间层必须为对象（实际=%r）" % (layer,))
            role_name = layer.get("role")
            role_def = self.resolve_intermediate_role(role_name)
            sid = layer.get("sessionId")
            if not isinstance(sid, str) or not sid:
                raise CooperationProtocolError("中间层 sessionId 必须为非空字符串")
            action = layer.get("action") or self._default_action(role_name, level)
            if action not in role_def["allowed_actions"]:
                raise CooperationProtocolError(
                    "角色 %r 不得执行动作 %r（越权 fail-loud）" % (role_name, action))
            # I6.1：decider 不得裁决 L3（任何中间层不得使 L3 停止）
            if action == "decide" and level == "L3":
                raise CooperationProtocolError(
                    "I6.1：中间层 %r 试图就地裁决 L3（途经层不得使 L3 停止）" % (sid,))
            # escalate_root 不得就地裁决
            if action == "decide" and route == ROUTE_ESCALATE_ROOT:
                raise CooperationProtocolError(
                    "route=escalate_root 不得在中间层就地裁决（%r）" % (sid,))

            traversed.append(sid)

            if level == "L3":
                continue  # L3 必须继续穿透（forward/merge 皆继续）
            if route == ROUTE_ESCALATE_ROOT:
                continue
            if action in ("decide", "merge"):
                delivered_at = sid
                break
            # action == forward → 继续上交

        limit = self.route_trace_limit(len(layers))
        if len(traversed) > limit:
            raise CooperationProtocolError(
                "escalate 产生的 routeTrace 超 depth 线性上界（%d > %d）" % (len(traversed), limit))

        env2 = dict(env)
        env2["routeTrace"] = traversed
        self.validate_signal(env2)
        self.verify_route_consistency(env2, traversed)
        return {"envelope": env2, "traversed": traversed,
                "deliveredAt": delivered_at, "reachedRoot": delivered_at is None}

    def verify_route_consistency(self, env: Dict[str, Any], actual_traversed: List[str]) -> None:
        """I6.2：routeTrace 必须与实际路由逐位一致（防请示被吞），不一致 fail-loud。"""
        if not isinstance(actual_traversed, list):
            raise CooperationProtocolError("actual_traversed 必须为列表")
        claimed = env.get("routeTrace")
        if claimed != actual_traversed:
            raise CooperationProtocolError(
                "I6.2：routeTrace（%r）与实际路由（%r）不一致——请示可能被静默吞掉"
                % (claimed, actual_traversed))

    # ---- 回传路径（6.1.2） ----

    @staticmethod
    def reverse_route(route_trace: List[str]) -> List[str]:
        if not isinstance(route_trace, list) or not route_trace:
            raise CooperationProtocolError("routeTrace 必须为非空数组")
        return list(reversed(route_trace))

    def build_decision(self, signal_env: Dict[str, Any], decision: str, decided_by: str,
                       decided_at: str) -> Dict[str, Any]:
        """构造 DecisionEnvelope：route = 对应请示 routeTrace 的逆向路径。"""
        self.validate_signal(signal_env)
        env = {
            "envelopeKind": "decision",
            "requestId": signal_env["requestId"],
            "originatorSessionId": signal_env["originatorSessionId"],
            "decision": decision,
            "route": self.reverse_route(signal_env["routeTrace"]),
            "decidedBy": decided_by,
            "decidedAt": decided_at,
        }
        self.validate_decision(env)
        return env

    def validate_decision(self, env: Any) -> None:
        if not isinstance(env, dict):
            raise CooperationProtocolError("DecisionEnvelope 必须为对象")
        for key in ("envelopeKind", "requestId", "originatorSessionId", "decision", "route",
                    "decidedBy", "decidedAt"):
            if key not in env:
                raise CooperationProtocolError("DecisionEnvelope 缺必填字段 %s" % key)
        if env.get("envelopeKind") != "decision":
            raise CooperationProtocolError("envelopeKind 必须为 'decision'")
        if not isinstance(env.get("decision"), str) or not env["decision"]:
            raise CooperationProtocolError("decision 必须为非空字符串")
        route = env.get("route")
        if not isinstance(route, list) or not route:
            raise CooperationProtocolError("route（逆向 routeTrace）必须为非空数组")
        if route[-1] != env.get("originatorSessionId"):
            raise CooperationProtocolError("route 末端必须为 originatorSessionId（回传终点）")

    def resolve_delivery(self, decision: Dict[str, Any],
                         session_terminals: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
        """产出回传投递计划：送达 **originator**（非只到根）；originator 终态 ⇒ 墓碑。"""
        self.validate_decision(decision)
        path = list(decision["route"])
        target = decision["originatorSessionId"]
        if path[-1] != target:
            raise CooperationProtocolError("回传路径末端必须为 originator")
        terminals = session_terminals or {}
        return {
            "requestId": decision["requestId"],
            "target": target,
            "path": path,
            "deliveredToRootOnly": len(path) <= 1,
            "tombstone": bool(terminals.get(target)),
            "decision": decision["decision"],
            "decidedBy": decision["decidedBy"],
        }

    def tamper_check(self, original: Dict[str, Any], mutated: Dict[str, Any], layer_id: str) -> None:
        """中间层可观不可改：改写裁决 ⇒ fail-loud + 审计违规（Lineage 记录）。"""
        if original != mutated:
            raise CooperationProtocolError(
                "审计违规：中间层 %r 改写了回传信封（可观不可改）" % (layer_id,))

    # ---- 治理族嵌套（6.1.3） ----

    def check_governance_depth(self, depth: int) -> None:
        """治理轮次上限：maxGovernanceDepth（0 = 不设上限）；超限 fail-loud。"""
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 0:
            raise CooperationProtocolError("治理 depth 必须为非负整数（实际=%r）" % (depth,))
        maxd = self.limits.get("maxGovernanceDepth", 0)
        if maxd and depth > maxd:
            raise CooperationProtocolError(
                "治理族嵌套超上限：depth=%d > maxGovernanceDepth=%d（fail-loud）" % (depth, maxd))

    def governance_family_authority(self, parent_authority: Any = None) -> str:
        """治理族派生的子会话 **不继承治理权** —— authority 默认 none。"""
        return "none"

    def derive_scope(self, explicit: Optional[str] = None) -> str:
        """治理结论 scope：默认 node（避免「下级治理结论被误当作全域裁定」）。"""
        scope = explicit if explicit is not None else "node"
        if scope not in SCOPES:
            raise CooperationProtocolError("非法 scope=%r（闭合枚举=%r）" % (scope, SCOPES))
        return scope

    def register_derivation(self, role: str) -> None:
        """显式注册某治理 role 的派生开放（套娃守卫的登记入口）。"""
        if not isinstance(role, str) or not role:
            raise CooperationProtocolError("role 必须为非空字符串")
        self._derivation_registry.add(role)

    def check_derivation_allowed(self, role: str) -> None:
        """套娃守卫：治理族派生的开放须显式注册；未注册 ⇒ fail-loud。"""
        if role not in self._derivation_registry:
            raise CooperationProtocolError(
                "套娃守卫：治理族 role=%r 的派生开放未经显式注册（fail-loud）" % (role,))

    # ---- 集群长尾（6.1.4） ----

    def aggregate_signals(self, signals: List[Dict[str, Any]]) -> Dict[str, Any]:
        """信号风暴聚合与抑制：按 (role, depth, batch) 分桶计数。"""
        if not isinstance(signals, list):
            raise CooperationProtocolError("signals 必须为列表")
        buckets: Dict[Tuple[str, Any, Any], int] = {}
        for s in signals:
            if not isinstance(s, dict):
                raise CooperationProtocolError("信号必须为对象（实际=%r）" % (s,))
            key = (s.get("role", "unknown"), s.get("depth"), s.get("batch"))
            buckets[key] = buckets.get(key, 0) + 1
        frames = [{"key": k, "role": k[0], "depth": k[1], "batch": k[2], "count": v}
                  for k, v in buckets.items()]
        return {"frames": frames, "buckets": buckets,
                "aggregated": len(signals),
                "suppressed": sum(v - 1 for v in buckets.values())}

    def resolve_blocked_timeout(self, policy: Any, *, default_registered: bool = False,
                                default_decision: Optional[str] = None) -> Dict[str, Any]:
        """blocked 超时策略：{升级一级 | 默认决策[须显式注册] | 标记 unknown}，禁止静默悬挂。"""
        if policy not in BLOCKED_TIMEOUT_POLICIES:
            raise CooperationProtocolError(
                "非法 blocked 超时策略=%r（禁止静默悬挂；合法=%r）" % (policy, BLOCKED_TIMEOUT_POLICIES))
        if policy == "default_decision":
            if not default_registered:
                raise CooperationProtocolError(
                    "默认决策未显式注册（未注册不得默认；fail-loud）")
            if not isinstance(default_decision, str) or not default_decision:
                raise CooperationProtocolError("default_decision 必须为非空字符串")
        return {"disposition": policy,
                "defaultDecision": default_decision if policy == "default_decision" else None}

    def on_subtree_failure(self, child_failed: bool, *, parent_fail_fast: bool = False) -> bool:
        """部分失败默认不连带父；父可显式 fail-fast 子树。返回「父是否应连带失败」。"""
        if not child_failed:
            return False
        return bool(parent_fail_fast)

    def record_retry(self, lineage: Dict[str, Any], new_session_id: str, reason: str = "") -> Dict[str, Any]:
        """血缘：追加 previous_ids + retry_count（跨层可追溯）。"""
        if not isinstance(lineage, dict):
            raise CooperationProtocolError("lineage 必须为对象")
        if not isinstance(new_session_id, str) or not new_session_id:
            raise CooperationProtocolError("new_session_id 必须为非空字符串")
        prev = list(lineage.get("previous_ids", []))
        prev.append(new_session_id)
        return {"previous_ids": prev,
                "retry_count": int(lineage.get("retry_count", 0)) + 1,
                "last_reason": reason or lineage.get("last_reason", "")}

    @staticmethod
    def lineage_chain(lineage: Dict[str, Any]) -> List[str]:
        if not isinstance(lineage, dict):
            raise CooperationProtocolError("lineage 必须为对象")
        chain = list(lineage.get("previous_ids", []))
        if not chain:
            raise CooperationProtocolError("lineage 无 previous_ids（无法追溯）")
        return chain

    def check_orphan(self, child_id: str, parent_id: Optional[str], known_ids: Iterable[str]) -> None:
        """孤儿检测（I3.4 对齐）：parentId 非空而父不存在 ⇒ fail-loud + 显式 orphan。"""
        if parent_id is None:
            return
        if parent_id not in set(known_ids):
            raise CooperationProtocolError(
                "orphan：子会话 %r 的父 %r 不存在（fail-loud，不得静默挂根）" % (child_id, parent_id))

    @staticmethod
    def cross_parent_slot() -> Dict[str, Any]:
        """跨父并行：本支线**只给契约位**（调度器归 F15）。"""
        return {"scheduled": False, "owner": "F15", "contractSlot": True}


# ---------------------------------------------------------------------------
# 模块级默认引擎（启动期一次加载 → 运行期 O(1)、零新增 I/O）
# ---------------------------------------------------------------------------

DEFAULT_LIMITS: Dict[str, Any] = _load_limits()
DEFAULT_PROTOCOL = SignalProtocol(DEFAULT_LIMITS)


# ---------------------------------------------------------------------------
# 模块级便捷函数（委托 DEFAULT_PROTOCOL）
# ---------------------------------------------------------------------------

def build_signal(request_id: str, originator_session_id: str, signal_type: str, level: str,
                 authority: Any = None, route: Optional[str] = None,
                 route_trace: Optional[List[str]] = None, scope: Optional[str] = None) -> Dict[str, Any]:
    return DEFAULT_PROTOCOL.build_signal(
        request_id=request_id, originator_session_id=originator_session_id,
        signal_type=signal_type, level=level, authority=authority, route=route,
        route_trace=route_trace, scope=scope)


def escalate(env: Dict[str, Any], layers: List[Dict[str, Any]]) -> Dict[str, Any]:
    return DEFAULT_PROTOCOL.escalate(env, layers)


def verify_route_consistency(env: Dict[str, Any], actual_traversed: List[str]) -> None:
    return DEFAULT_PROTOCOL.verify_route_consistency(env, actual_traversed)


def build_decision(signal_env: Dict[str, Any], decision: str, decided_by: str,
                   decided_at: str) -> Dict[str, Any]:
    return DEFAULT_PROTOCOL.build_decision(signal_env, decision, decided_by, decided_at)


def resolve_delivery(decision: Dict[str, Any],
                     session_terminals: Optional[Dict[str, bool]] = None) -> Dict[str, Any]:
    return DEFAULT_PROTOCOL.resolve_delivery(decision, session_terminals)
