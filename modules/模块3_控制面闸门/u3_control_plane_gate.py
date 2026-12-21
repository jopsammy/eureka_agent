# -*- coding: utf-8 -*-
"""U3 控制面闸门——reply 通道决策入口（S1 主权：透传档全 allow）。

U3 是治理层唯一"干预执行"的 Unit：经 reply 通道注入阻塞决策（六稿 §4.2 U3）。
S1 阶段实现"主权"——所有 permission 请求由 U3 裁决（透传档全 allow），并预留
五类挂载点接口供 S2/S3 插入。A3 声明层匹配逻辑（Task 8）不在本文件实现，
资源边界声明数据格式见 public/config_template/resource_boundary_declaration.schema.json。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
U1 的 ledger 由外部编排层经 set_ledger() 注入：本文件仅依赖 U1 契约接口的形状
（append(event) -> None），不导入 U1 实现代码（rules-4 §4.3 禁止模块间导入）。

五类挂载点（对齐 tasks.md Task 5 §实现指引 3）：
    (1) 事件投影管道挂载点  register_event_handler()              —— S1 仅定义接口，S2 供 U2 Projector 接入事件流
    (2) Reply 决策通道       register_decision_rule() + evaluate() —— S1 已实现，供 U4/U5/U7 注入决策规则
    (3) 治理事件日志挂载点   set_ledger() + evaluate() 内落账      —— S1 已实现，裁决结果落 U1
    (4) 校验器注册位        register_validator()                  —— S1 仅定义接口，S2 供 U4 校验器插入
    (5) Subagent 调度位+信号 register_subagent_handler()/register_signal_handler() —— S1 仅定义接口，S2 供 U5/U5'/U6 插入

调用链（供 U0 事件流驱动）：
    U0 收到 permission.v2.asked -> U3.evaluate(context) -> 最高优先级决策
    -> U0 reply_permission 发送（本 Task 验证 evaluate 产出策略正确，发送链路在集成验证）
    -> 裁决结果落 U1（经注入 ledger，event_type=permission_裁决, source=规则引擎）
"""

from __future__ import annotations

import logging
import os
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional, Protocol, TypedDict

from .exceptions import EvaluationError, RuleRegistrationError

logger = logging.getLogger("u3.control_plane_gate")

# ---- 类型定义（与 public/interface_stub/U3_control_plane_gate.pyi 对齐） -------


ReplyStrategy = Literal["allow", "ask", "deny"]


class ActionContext(TypedDict, total=False):
    """执行动作上下文（对齐核 permission 三元组 + 会话上下文）。"""

    agent: str
    action: str
    resource: str
    message: str
    session_id: str
    request_id: str


class DecisionRule(Protocol):
    """决策规则：给定动作上下文，返回 reply 策略或放弃裁决（None）。"""

    def decide(self, context: ActionContext) -> Optional[ReplyStrategy]:
        ...


class GovernanceEvent(TypedDict):
    """治理事件日志条目（U3 侧同名定义，字段与 U1_governance_ledger.pyi 对齐）。"""

    event_type: Literal["permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"]
    checkpoint_ref: str
    decision: str
    rationale: str
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"]
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"]
    id: str
    timestamp: str  # ISO 8601


class Ledger(Protocol):
    """U1 治理事件日志契约接口（鸭子类型：仅依赖 append 方法形状）。"""

    def append(self, event: GovernanceEvent) -> None:
        ...


class EventHandler(Protocol):
    """事件投影管道挂载点协议：消费 U3 侧治理/裁决事件（供 U2 Projector 接入）。"""

    def handle_event(self, event: GovernanceEvent) -> None:
        ...


class Validator(Protocol):
    """校验器协议：对裁决结果做二次校验（供 U4 校验器插入）。"""

    def validate(self, context: ActionContext, decision: ReplyStrategy) -> Optional[str]:
        ...


class SubagentHandler(Protocol):
    """Subagent 调度处理器协议（供 U5/U5' 后续接入）。"""

    def handle_subagent(self, config: Any) -> Any:
        ...


class SignalHandler(Protocol):
    """信号出口处理器协议（供 U6 后续接入）。"""

    def handle_signal(self, signal: Any) -> None:
        ...


# ---- 优先级表（deny > ask > allow，由求值层强制） ------------------------------

_PRIORITY: Dict[ReplyStrategy, int] = {"deny": 3, "ask": 2, "allow": 1}

# ---- 进程级注册表（模块级单例，S2/S3 可演进为持久化配置） -----------------------

_RULE_REGISTRY: Dict[str, DecisionRule] = {}
_EVENT_HANDLERS: List[EventHandler] = []
_VALIDATORS: List[Validator] = []
_SUBAGENT_HANDLERS: List[SubagentHandler] = []
_SIGNAL_HANDLERS: List[SignalHandler] = []
_LEDGER: Optional[Ledger] = None

# ---- f26 WP2：档位注入点（默认值 = S1 透传档现状，零行为变化） ----------------
# _DEFAULT_REPLY：无规则命中时的默认裁决（U7 档位 permission_default 的注入点）。
# _EC7_ENABLED：EC-7 提呈总开关（U7 档位 ec7_enabled 的注入点）；关闭时不再产生
# ask 挂起（deny 不受影响、审查庭不受影响——I1/I12）。
_DEFAULT_REPLY: ReplyStrategy = "allow"
_EC7_ENABLED: bool = True


def set_default_reply(strategy: ReplyStrategy) -> None:
    """设置无规则命中时的默认裁决（U7 → U3 档位注入点）。

    Raises:
        EvaluationError: strategy 不是 allow/ask/deny 之一。
    """
    global _DEFAULT_REPLY
    if strategy not in _PRIORITY:
        raise EvaluationError(
            f"非法默认裁决 {strategy!r}，应为 {list(_PRIORITY)} 之一"
        )
    _DEFAULT_REPLY = strategy


def get_default_reply() -> ReplyStrategy:
    """当前默认裁决（未注入档位时 = \"allow\"，即透传档现状）。"""
    return _DEFAULT_REPLY


def set_ec7_enabled(enabled: bool) -> None:
    """设置 EC-7 提呈总开关（U7 档位 ec7_enabled 的注入点）。"""
    global _EC7_ENABLED
    if not isinstance(enabled, bool):
        raise EvaluationError(f"ec7_enabled 必须是布尔值，实际 {type(enabled).__name__}")
    _EC7_ENABLED = enabled


def is_ec7_enabled() -> bool:
    """EC-7 提呈是否开启（未注入档位时 = True，即现状）。"""
    return _EC7_ENABLED


def reset_mode_overrides() -> None:
    """恢复档位注入默认值（测试/回退用：默认 allow + EC-7 开）。"""
    global _DEFAULT_REPLY, _EC7_ENABLED
    _DEFAULT_REPLY = "allow"
    _EC7_ENABLED = True


def _rule_key(rule: DecisionRule) -> str:
    """解析决策规则唯一标识：优先取实例 name 属性，缺省回退到类名。"""
    name = getattr(rule, "name", None)
    if isinstance(name, str) and name:
        return name
    return type(rule).__name__


def _build_ledger_event(
    context: ActionContext,
    decision: ReplyStrategy,
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"] = "规则引擎",
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"] = "已闭合",
    rationale_extra: str = "",
) -> GovernanceEvent:
    """构造落 U1 的治理事件（event_type=permission_裁决，source/闭合状态可指定）。

    S3a Task 3（EC-7 请示闸门）：ask 挂起事件 source=规则引擎、closure_status=未闭合；
    人类裁决事件 source=人类裁决、closure_status=已闭合——复用既有事件枚举
    （Task 1 定案：不新增事件枚举），语义经 decision/rationale/closure_status 描述。
    """
    rationale = (
        f"U3 裁决：agent={context.get('agent', '')!r} "
        f"action={context.get('action', '')!r} "
        f"resource={context.get('resource', '')!r} -> {decision}"
    )
    if rationale_extra:
        rationale = f"{rationale}；{rationale_extra}"
    return GovernanceEvent(
        event_type="permission_裁决",
        checkpoint_ref=context.get("request_id")
        or context.get("session_id")
        or "U3-evaluate",
        decision=decision,
        rationale=rationale,
        source=source,
        closure_status=closure_status,
        id=uuid.uuid4().hex,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


def _write_to_ledger(
    context: ActionContext,
    decision: ReplyStrategy,
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"] = "规则引擎",
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"] = "已闭合",
    rationale_extra: str = "",
) -> None:
    """将本次裁决写入注入的 U1 ledger；ledger 失败仅告警，不阻断裁决结果。"""
    event = _build_ledger_event(
        context,
        decision,
        source=source,
        closure_status=closure_status,
        rationale_extra=rationale_extra,
    )
    try:
        _LEDGER.append(event)  # type: ignore[union-attr]  # 调用方已判 _LEDGER 非空
    except Exception as exc:  # ledger 记录失败不应影响权限裁决本身
        logger.warning("U1 ledger 写入失败（裁决结果 %s 未落账）：%s", decision, exc)


# ---- (2) Reply 决策通道挂载点：register_decision_rule + evaluate ---------------


def register_decision_rule(rule: DecisionRule) -> None:
    """注册决策规则（deny > ask > allow 优先级由求值层保证）。

    本接口是五类挂载点中的 (2) Reply 决策通道挂载点——供 U4/U5/U7 注入决策规则：
    U4 契约校验器 / U5 审查调度 / U7 档位配置可在此注册规则参与裁决；
    A3 声明层（Task 8）编译出的声明规则同样经此注册。

    Args:
        rule: 满足 DecisionRule 协议（含可调用 decide 方法）的规则实例。

    Raises:
        RuleRegistrationError: 注册失败（缺 decide 方法 / 同名二次注册）。
    """
    if not callable(getattr(rule, "decide", None)):
        raise RuleRegistrationError(
            f"决策规则类型不合法：'{type(rule).__name__}' 缺少可调用的 decide 方法，"
            "不满足 DecisionRule 协议"
        )
    key = _rule_key(rule)
    if key in _RULE_REGISTRY:
        raise RuleRegistrationError(
            f"决策规则重名注册被拒绝：'{key}' 已存在于注册表"
        )
    _RULE_REGISTRY[key] = rule
    logger.info("决策规则已注册：%s（当前共 %d 条）", key, len(_RULE_REGISTRY))


def evaluate(action_context: ActionContext) -> ReplyStrategy:
    """对动作上下文求值，产出 reply 策略（allow/ask/deny）。

    S1 透传策略：无规则命中时默认返回 "allow"（透传档，所有 permission 请求放行）。
    f26 WP2 起该默认值可经 set_default_reply() 由 U7 档位注入（常规档 = "ask"）；
    EC-7 总开关可经 set_ec7_enabled() 关闭（狂奔档），关闭后 ask 降级为 allow。
    命中多条规则时按优先级 deny > ask > allow 返回最高优先级决策。
    裁决结果经注入的 ledger 落 U1（event_type=permission_裁决, source=规则引擎）。

    Args:
        action_context: 执行动作上下文（Permission 三元组 + 会话上下文）。

    Returns:
        ReplyStrategy: "allow" / "ask" / "deny"。

    Raises:
        EvaluationError: 求值失败（规则执行异常 / 规则返回非法策略值）。
    """
    # N2 U3 自报（f9-blackbox 存量 U-2 补埋，2026-09-21）：闸门求值被调用
    # （桥接消费链 permission.v2.asked -> evaluate）= U3 真实活动；延迟
    # import + 静默降级（观测面故障不得阻断闸门）。
    try:
        from 模块0_核适配层.u0_http_bridge import touch_unit
        touch_unit("U3")
    except Exception:
        pass
    best: Optional[ReplyStrategy] = None
    best_priority = 0
    declared_hit = False  # S3a Task 5：是否有声明规则命中（区分声明 allow 与透传 allow）
    for rule in tuple(_RULE_REGISTRY.values()):
        key = _rule_key(rule)
        try:
            outcome = rule.decide(action_context)
        except Exception as exc:  # 规则执行异常视为硬错误
            raise EvaluationError(
                f"决策规则 '{key}' 求值异常：{type(exc).__name__}: {exc}"
            ) from exc
        if outcome is None:
            continue  # 规则放弃裁决（不适用此 context）
        declared_hit = True
        if outcome not in _PRIORITY:
            raise EvaluationError(
                f"决策规则 '{key}' 返回非法策略值 {outcome!r}，"
                f"应为 {list(_PRIORITY)} 之一"
            )
        if _PRIORITY[outcome] > best_priority:
            best = outcome
            best_priority = _PRIORITY[outcome]

    if best is None:
        best = _DEFAULT_REPLY  # S1 透传档默认 "allow"；f26 WP2 档位可注入 "ask"

    # f26 WP2：EC-7 总开关关闭（狂奔/疯狂档）时不再产生 ask 挂起；deny 不受影响
    # （审查庭仍在岗，I1/I12）。默认 _EC7_ENABLED=True，对本调用无行为变化。
    if best == "ask" and not _EC7_ENABLED:
        best = "allow"

    # S3a 语义变更（2026-08-14 人类裁决）：废除 E4「升级 ask」——Madoka 规则绝对。
    # 主线程 / 普通 subagent 直接写契约（public/**、sandbox/public/**）或锚点
    # （.anchors/**）应命中声明层 deny 直接拒绝（硬拒绝兜底，反馈引导走
    # governance_submit 上交），**不再升级 ask 弹卡放行**。旧 E4 语义「人类批准后
    # reply once 放行主线程自己写」是错实现——人类裁决批准的是「变更意图」，不是
    # 「允许主线程写入」；契约/锚点写入权唯一归属 Geass / Homura（哪怕从草稿复制
    # 到正式文件，也必须由治理代理执行）。删除 E4 升级后：主链路写契约 → deny；
    # Geass 写契约 → 声明 allow（被 Madoka 直调时直接放行，不二次弹卡）。

    # (3) 治理事件日志挂载点：裁决结果落 U1（经 set_ledger 注入的 ledger）
    if _LEDGER is not None:
        # EC-7 请示挂起事件：source=规则引擎, closure_status=未闭合（待人类裁决）
        if best == "ask":
            _write_to_ledger(
                action_context,
                best,
                closure_status="未闭合",
                rationale_extra="EC-7 请示挂起，等待人类裁决（结构化选项已组装）",
            )
        elif best == "deny":
            # S3a Task 4（A5 拒绝理由分类）：deny 时 rationale 携带拒绝分类标签
            # （含 Homura/Geass 独占裁决归属）——拒绝不是单一事件，理由分类可查
            # （spec §三 步骤 4 / Case 3）。自动归类按拒绝源登记表 match 谓词
            # 扫描（数据驱动：新增拒绝源只登记分类，不改本求值代码）。
            from . import rejection_classifier

            _write_to_ledger(
                action_context,
                best,
                rationale_extra=rejection_classifier.describe_classification(
                    rejection_classifier.classify_denied_context(action_context)
                ),
            )
        else:
            _write_to_ledger(action_context, best)

    return best


# ---- (3) 治理事件日志挂载点：set_ledger ----------------------------------------


def set_ledger(ledger: Ledger) -> None:
    """注入 U1 治理事件日志实现（治理事件日志挂载点）。

    本接口是五类挂载点中的 (3)——权限裁决结果经 evaluate() 落 U1：
    event_type=permission_裁决，source=规则引擎，decision=allow/ask/deny。
    U3 不导入 U1 实现代码（禁止跨模块导入），由外部编排层将 U1 实例注入本接口。

    Args:
        ledger: 满足 Ledger 协议（含 append(event) 方法）的 U1 实现实例。

    Raises:
        RuleRegistrationError: 注入对象缺少可调用的 append 方法，不满足 Ledger 协议。
    """
    global _LEDGER
    if not callable(getattr(ledger, "append", None)):
        raise RuleRegistrationError(
            f"ledger 类型不合法：'{type(ledger).__name__}' 缺少可调用的 append 方法，"
            "不满足 U1 Ledger 协议"
        )
    _LEDGER = ledger
    logger.info("U1 ledger 已注入：%s", type(ledger).__name__)


# ---- (1) 事件投影管道挂载点：register_event_handler ----------------------------


def register_event_handler(handler: EventHandler) -> None:
    """注册事件处理器（事件投影管道挂载点）。

    本接口是五类挂载点中的 (1)——供 U2 Projector 后续接入事件流：
    投影器经本接口注册后，可消费 U3 侧产出的治理/裁决事件，投影"做到哪了"。
    S1 仅定义接口签名并存储注册（投影管道分发逻辑属 S2 填肉范围，本文件不实现）。

    Args:
        handler: 满足 EventHandler 协议（含 handle_event(event) 方法）的处理器。

    Raises:
        RuleRegistrationError: 注册对象缺少可调用的 handle_event 方法。
    """
    if not callable(getattr(handler, "handle_event", None)):
        raise RuleRegistrationError(
            f"事件处理器类型不合法：'{type(handler).__name__}' 缺少可调用的 "
            "handle_event 方法，不满足 EventHandler 协议"
        )
    _EVENT_HANDLERS.append(handler)
    logger.info(
        "事件处理器已注册：%s（当前共 %d 个）",
        type(handler).__name__,
        len(_EVENT_HANDLERS),
    )


# ---- (4) 校验器注册位：register_validator --------------------------------------


def register_validator(validator: Validator) -> None:
    """注册校验器（校验器注册位）。

    本接口是五类挂载点中的 (4)——供 U4 后续校验器插入：U4 校验器经本接口注册后，
    可在 evaluate 产出决策后进行二次校验（S2 填肉后接入求值链路）。
    S1 仅定义接口签名并存储注册，不执行校验逻辑。

    Args:
        validator: 满足 Validator 协议（含 validate(context, decision) 方法）的校验器。

    Raises:
        RuleRegistrationError: 注册对象缺少可调用的 validate 方法。
    """
    if not callable(getattr(validator, "validate", None)):
        raise RuleRegistrationError(
            f"校验器类型不合法：'{type(validator).__name__}' 缺少可调用的 validate "
            "方法，不满足 Validator 协议"
        )
    _VALIDATORS.append(validator)
    logger.info("校验器已注册：%s（当前共 %d 个）", type(validator).__name__, len(_VALIDATORS))


# ---- (5) Subagent 调度位 + 信号出口 --------------------------------------------


def register_subagent_handler(handler: SubagentHandler) -> None:
    """注册 Subagent 调度处理器（Subagent 调度位）。

    本接口是五类挂载点中的 (5) 前半——供 U5/U5' 后续插入：U5 审查调度 / U5' 治理
    subagent 调度经本接口注册后，U3 可将需要拉起 subagent 的裁决路径交给该处理器。
    S1 仅定义接口签名并存储注册，调度逻辑属 S2 填肉范围。

    Args:
        handler: 满足 SubagentHandler 协议（含 handle_subagent(config) 方法）的处理器。

    Raises:
        RuleRegistrationError: 注册对象缺少可调用的 handle_subagent 方法。
    """
    if not callable(getattr(handler, "handle_subagent", None)):
        raise RuleRegistrationError(
            f"subagent 处理器类型不合法：'{type(handler).__name__}' 缺少可调用的 "
            "handle_subagent 方法，不满足 SubagentHandler 协议"
        )
    _SUBAGENT_HANDLERS.append(handler)
    logger.info(
        "subagent 处理器已注册：%s（当前共 %d 个）",
        type(handler).__name__,
        len(_SUBAGENT_HANDLERS),
    )


def register_signal_handler(handler: SignalHandler) -> None:
    """注册信号出口处理器（信号出口）。

    本接口是五类挂载点中的 (5) 后半——供 U6 后续插入：U6 人类信号网关经本接口
    注册后，U3 可将需要升级人类裁决的信号（EC-6/EC-7 协议）交给 U6 出口。
    S1 仅定义接口签名并存储注册，信号出口逻辑属 S2 填肉范围。

    Args:
        handler: 满足 SignalHandler 协议（含 handle_signal(signal) 方法）的处理器。

    Raises:
        RuleRegistrationError: 注册对象缺少可调用的 handle_signal 方法。
    """
    if not callable(getattr(handler, "handle_signal", None)):
        raise RuleRegistrationError(
            f"信号处理器类型不合法：'{type(handler).__name__}' 缺少可调用的 "
            "handle_signal 方法，不满足 SignalHandler 协议"
        )
    _SIGNAL_HANDLERS.append(handler)
    logger.info("信号处理器已注册：%s（当前共 %d 个）", type(handler).__name__, len(_SIGNAL_HANDLERS))


# ---- S3a Task 3：EC-7 请示闸门（C2）——ask 触发源 + 结构化选项 + 人类裁决落账 --------
# ---- S3a Task 5（E4 复合判定，[V] S3A-V-E4-01 人类裁决定案）：----------------------
# 作用域 = 「agent∈主链路（主会话 agent）∨ public/** 写声明 allow」的写入（无论声明
# 结果升级 ask——Geass 直写 public/ 声明 allow 也弹卡，Case 5 机械化可达成）；求值
# 顺序 = 声明层先行 → E4 升级后置；subagent（非主链路且非 Geass-allow）直写 public/**
# 命中声明 deny 直接拒绝（无升级、不弹卡）。与 TS EurekaAgentService.isE4Escalation
# 同构（双进程判定一致性，Task 3 变更文档 §4.5 预留的接续点）。

# 主会话 agent 名集合（E4 硬编码进 U3 路由，非可配置项——人类三权不可绕过；
# G-2 简单判定已由 Task 5 人类裁决定案升级为复合判定，见 _is_e4_escalation）。
MAIN_AGENT_NAMES: frozenset = frozenset({"eureka"})

# EC-7 请示覆盖的写动作集合（新建 write / 已有文件 edit——对齐 TS a3Boundary edit 声明）
_EC7_WRITE_ACTIONS: frozenset = frozenset({"write", "edit"})

# 核工具动作名 → 声明层动作词表（read/write/delete/run）的别名映射（2026-08-14
# 缺口修复）：opencode 核 permission 请求的 action 是工具名（bash/edit/create），
# 声明层用语义动作（run/write）——不归一化则声明永不命中：bash 绕过 write/edit
# 拦截（Case 4 红线）、subagent 用 edit 直写 public/** 漏过 `* write public/** deny`。
_ACTION_ALIASES: Dict[str, str] = {
    "bash": "run",        # run 声明（词法级拦截）覆盖 bash 工具
    "edit": "write",      # Write 新建=write / 已有文件=edit（S1 实测）→ 统一 write
    "create": "write",    # 其他核实现的新建语义
    "delete": "delete",
    "mkdir": "write",
    "rename": "write",
    "chmod": "write",
    "move": "write",
    "cp": "write",
    "mv": "write",
}


def _normalize_action(action: Any) -> str:
    """核工具动作名归一化到声明词表；未映射的（read/glob/grep/webfetch 等）原样返回。

    归一化只做工具名 → 语义动作的别名映射（bash→run、edit→write），不改变
    read/webfetch 等已与声明词表对齐或不受治理的 action。
    """
    raw = str(action or "")
    return _ACTION_ALIASES.get(raw, raw)

# 项目根目录（用于剥离绝对路径前缀，修复 S3a 绝对路径绕过缺口——2026-08-14 会话实证）
_PROJECT_ROOT: str = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
)


def _normalize_resource(resource: str) -> str:
    """资源路径归一化：反斜杠->正斜杠、剥离项目根前缀与 ./。

    供声明层 glob 与 E4 作用域匹配（单一真相源，a3_declaration 复用）。
    修复 S3a 缺口（2026-08-14 13:55 会话实证）：opencode 核 permission 请求的
    resource 可能是绝对路径（d:/eureka_agent/public/...），若不剥离项目根前缀，
    声明层 `public/**` 不命中 -> 透传 allow -> 真实契约被直接改写（Case 1 红线触发）。
    归一化到项目相对路径后与声明层 glob 对齐。
    """
    res = str(resource).replace("\\", "/")
    root = _PROJECT_ROOT.replace("\\", "/")
    if res.lower().startswith(root.lower()):
        res = res[len(root):].lstrip("/")
    if res.startswith("./"):
        res = res[2:]
    return res


def _is_public_resource(resource: str) -> bool:
    """resource 是否命中 public/** 或 sandbox/public/**（归一化后前缀匹配）。

    sandbox/public/**（契约草稿工作区）与 public/** 同构受治理（2026-08-14 缺口
    修复）：草稿区演练不改真实契约，但写前仍需 EC-7 人类裁决 + Geass 接管，否则
    沙箱成为绕过 E4 的自由写入点。
    """
    res = _normalize_resource(resource)
    return (
        res == "public"
        or res.startswith("public/")
        or res == "sandbox/public"
        or res.startswith("sandbox/public/")
    )


def _is_main_agent(context: ActionContext) -> bool:
    """agent 是否主会话 agent（E4 复合判定第一分支：agent∈主链路）。"""
    return str(context.get("agent") or "").strip() in MAIN_AGENT_NAMES


def _is_public_write(context: ActionContext) -> bool:
    """动作是否为 public/** 写入（write/edit，E4 作用域边界）。"""
    action = _normalize_action(context.get("action") or "")
    return action in _EC7_WRITE_ACTIONS and _is_public_resource(
        str(context.get("resource") or "")
    )


def _is_e4_escalation(
    context: ActionContext,
    declared_outcome: Optional[ReplyStrategy] = None,
    declared_hit: bool = False,
) -> bool:
    """E4 复合判定：命中「agent∈主链路 ∨ public/** 写声明 allow」的写入则升级 ask。

    人类裁决定案（S3A-V-E4-01）：主执行链路 public/** 写入无论声明结果升级 ask；
    非主链路 agent 仅当声明规则命中且产出 allow（Geass 直写 public/ 场景）才升级；
    subagent 直写（声明 * deny）回落声明 deny 直接拒绝（无升级、不弹卡）。

    Args:
        context: 执行动作上下文（Permission 三元组 + 会话上下文）。
        declared_outcome: 声明层聚合结果（None 表示无规则命中/透传档）。
        declared_hit: 是否有声明规则命中——区分「声明 allow」与「透传 allow」：
            透传档 allow（无规则命中）不升级，保持既有行为。

    Returns:
        bool: True 表示命中 E4 复合判定作用域（应升级 ask）。
    """
    if not _is_public_write(context):
        return False
    if _is_main_agent(context):
        return True
    return bool(declared_hit and declared_outcome == "allow")


class Ec7Option(TypedDict):
    """EC-7 请示的结构化选项（对齐 U6_human_signal_gateway.pyi 的 Ec7Option）。"""

    label: str
    impact: str
    risk: str


class Ec7Question(TypedDict):
    """EC-7 结构化选择题（2-4 个选项，禁止抛回开放填空题）。

    S4.5 T8 副本对齐（契约 2.0.0）：question_id（None——U6 publish 入口生成，调用方
    不负责）/ session_id（UI 归属寻址）/ submission_id（permission_ask 场景恒 None——
    寻址由 question_card payload.request_id 承载，防键错配，T1 修-2）。本类型为 U6
    pyi 的对齐副本（U3 禁止跨模块导入契约实现），漂移须随契约变更同步（s0601）。
    """

    options: list[Ec7Option]
    context_summary: str
    deadline_if_any: Optional[str]
    question_id: Optional[str]
    session_id: str
    submission_id: Optional[str]


def build_ec7_options(context: ActionContext) -> Ec7Question:
    """组装 EC-7 结构化选择题（2-4 选项 + 影响范围 + 风险评估）。

    对齐 U6 pyi 2.0.0：Ec7Option{label, impact, risk} / Ec7Question{options,
    context_summary, deadline_if_any, question_id, session_id, submission_id}。选项语义
    映射核 permission reply 三值：once=允许一次 / always=始终允许 / reject=拒绝
    （人类裁决后由 reply 端点生效）。S4.5 T8 起 question 经 U6 question_card
    （source=permission_ask）投递，不再手拼 question.v2.asked 事件。

    Args:
        context: 执行动作上下文（ask 命中，供影响范围描述）。

    Returns:
        Ec7Question: 4 个结构化选项（含影响范围 + 风险评估）+ 上下文摘要 +
        2.0.0 寻址字段（question_id=None 由 U6 入口生成 / session_id 取上下文 /
        submission_id=None——permission 场景寻址由 payload.request_id 承载）。
    """
    agent = str(context.get("agent") or "?")
    action = str(context.get("action") or "?")
    resource = str(context.get("resource") or "?")
    target = f"{action} {resource}"
    options: list[Ec7Option] = [
        {
            "label": "允许一次（仅本次）",
            "impact": f"本次操作将执行：{target}（仅此一次放行）",
            "risk": "仅本次放行；后续同类型操作仍会再次请示",
        },
        {
            "label": "始终允许",
            "impact": f"本次及后续同类操作（{action} {resource} 匹配范围）不再请示，直接执行",
            "risk": "放权面扩大：受保护资源后续写入不再经人工闸门",
        },
        {
            "label": "拒绝并告知理由",
            "impact": "操作不执行，agent 收到拒绝理由后调整策略（CorrectedError 反馈）",
            "risk": "低（操作未执行）；若操作确属必要需人工重新发起",
        },
        {
            "label": "挂起稍后决定",
            "impact": "操作保持挂起，核等待期间不继续执行该动作",
            "risk": "会话等待超时可能导致请求取消",
        },
    ]
    return Ec7Question(
        options=options,
        context_summary=(
            f"EC-7 请示：agent={agent} 请求执行 {target}，需人工裁决"
            f"（request_id={context.get('request_id') or '?'}）"
        ),
        deadline_if_any=None,
        question_id=None,
        session_id=str(context.get("session_id") or ""),
        submission_id=None,
    )


# S4.5 T8（2026-09-01）：format_ask_payload（手拼 question.v2.asked 呈现事件）已随
# A8 姊妹通道迁移废除——permission ask 请示统一经 U6 question_card（source=
# permission_ask，request_id=per_ 前缀寻址）投递，question.v2.asked 生产注入零残留。


_VALID_CLOSURE_STATUSES = ("已闭合", "未闭合", "当前不可判定")
_VALID_DECISION_SOURCES = ("人类裁决", "规则引擎", "GN-004", "系统自动")


def record_human_decision(
    context: ActionContext,
    decision: ReplyStrategy,
    rationale: str = "",
    selected_option: Optional[str] = None,
    *,
    closure_status: Optional[str] = None,
    source: Optional[str] = None,
) -> None:
    """裁决结果落 U1（EC-7 闭环：裁决→确认→闭合，默认 source=人类裁决）。

    复用既有 event_type=permission_裁决（Task 1 定案：不新增事件枚举），语义经
    decision/rationale/closure_status 描述。permission 路径缺省
    closure_status=已闭合（人类裁决为终态）、source=人类裁决。

    P5（2026-10-19，人类裁定 EC-7 ③=A）：新增可选 `closure_status` / `source`，
    供 **anchor 域批准留痕** 使用——closure_status 取批准信封的 handover_status
    （三值同源，不硬编码已闭合）；source 按 actor 如实记（human→人类裁决；
    madoka/skip 免裁决→规则引擎，不得伪造人类授权）。permission 路径零改动。

    Args:
        context: 原始 ask 挂起的动作上下文（桥接 _PENDING_ASK 登记）。
        decision: 裁决结果（allow=批准 / deny=拒绝，映射 reply 端点三值）。
        rationale: 人类裁决理由/备注（可选）。
        selected_option: 人类选中的选项 label（写入 rationale 供闭环追踪）。
        closure_status: 可选闭合态（缺省已闭合）；anchor 域传 handover_status。
        source: 可选治理来源（缺省人类裁决）；免裁决 madoka 路径传规则引擎。

    Raises:
        ValueError: decision 不是 allow/deny / closure_status 非三值 / source 非法。
    """
    if decision not in _PRIORITY or decision == "ask":
        raise ValueError(f"人类裁决 decision 非法 {decision!r}（应为 allow/deny）")
    if closure_status is not None and closure_status not in _VALID_CLOSURE_STATUSES:
        raise ValueError(
            f"closure_status 非法 {closure_status!r}（须为三值闭合态之一）"
        )
    if source is not None and source not in _VALID_DECISION_SOURCES:
        raise ValueError(f"source 非法 {source!r}（不在治理来源枚举内）")
    extra = f"人类裁决选中：{selected_option}" if selected_option else ""
    if rationale:
        extra = f"{extra}；理由：{rationale}" if extra else f"理由：{rationale}"
    # S3a Task 4（A5）：人类裁决 deny 属治理性拒绝（EC-7 人类裁决）——rationale
    # 携带分类标注（spec Case 3：EC-7 人类裁决 deny 与 A3 外部约束 deny 可区分）。
    if decision == "deny":
        from . import rejection_classifier

        classification = rejection_classifier.describe_classification("governance:ec7_human")
        extra = f"{classification}；{extra}" if extra else classification
    if _LEDGER is not None:
        _write_to_ledger(
            context,
            decision,
            source=source or "人类裁决",
            closure_status=closure_status or "已闭合",
            rationale_extra=extra,
        )


# ---- S3a Task 4：A5 拒绝理由分类 + 反馈路由（统一 deny reply 通道） ---------------------


def deny_with_classification(
    context: ActionContext,
    source_key: str,
    reason: str = "",
    resources: Optional[List[str]] = None,
) -> str:
    """统一 deny reply 通道（A5）：按拒绝源分类组装反馈文本 + 分类落 U1 rationale。

    与 Task 3 已建通路衔接：U1 落账复用 _write_to_ledger（event_type=permission_裁决,
    source=规则引擎, decision=deny, closure_status=已闭合，不新增事件枚举），rationale
    追加分类标注（拒绝分类 + 拒绝源，含 Homura/Geass 独占裁决归属）。返回值即 reply
    reject 的 message（内核经 CorrectedError.feedback 透传给 agent，模型收到理由后
    按类别语义继续判断或停止等待）——**绝不允许 "unknown errors" 类无语义反馈**
    （红线 4）。

    Args:
        context: 执行动作上下文（Permission 三元组 + 会话上下文）。
        source_key: 拒绝源分类键（rejection_classifier 登记表，如
            "a3:resource_boundary" / "governance:ec7_human" /
            "governance:homura_exclusive" / "governance:geass_exclusive"）。
        reason: 拒绝/裁决理由（可选，落入反馈文本与 U1 rationale）。
        resources: 被拒资源列表（可选，外部约束类反馈文本使用）。

    Returns:
        str: 组装好的拒绝反馈文本（带治理语义，可直接作为 reply reject message）。

    Raises:
        ValueError: source_key 未在拒绝源分类登记表登记。
    """
    from . import rejection_classifier

    feedback = rejection_classifier.build_rejection_feedback(source_key, reason, resources)
    extra = rejection_classifier.describe_classification(source_key)
    if reason:
        extra = f"{extra}；理由：{reason}"
    if resources:
        extra = f"{extra}；资源：{', '.join(resources)}"
    if _LEDGER is not None:
        _write_to_ledger(context, "deny", rationale_extra=extra)
    logger.info("U3 统一 deny reply：source_key=%s feedback=%r", source_key, feedback)
    return feedback


# ---- S3a Task 5：D3 结论路由表（结论 → 治理动作，纯映射可独立调用） -----------------
#
# 对齐清册 D3（三态结论路由）与六稿 §7.3 步骤 2：GN-004 结论经治理域阻断机制生效。
# 2026-11-16 语义切薄：GN-004 不再映射为治理动作（断 loop / 送人 / 放行）。
# 旧 `route_gn004_conclusion` 已移除；GN-004 只做独立观察与反馈，不触发 D3 路由。

D3RouteAction = Literal["break_loop", "escalate_human", "allow_through"]

# EC-7 人类裁决结论接入：人类裁决 allow/deny 二值 -> D3 路由动作。
# 该路由只服务人类裁决，不消费 GN-004。
_HUMAN_DECISION_ROUTE: Dict[str, D3RouteAction] = {
    # 人类批准（allow，source=人类裁决，闭环已闭合）-> 通过放行（等价 D3「通过」）
    "allow": "allow_through",
    # 人类拒绝（deny，A5 governance:ec7_human 分类）-> HARD_BLOCK 语义断 loop
    # （操作不执行，agent 收到拒绝理由后停止/调整）
    "deny": "break_loop",
}


def route_human_decision(decision: str) -> D3RouteAction:
    """EC-7 人类裁决（allow/deny 二值）-> D3 路由动作（GN-004 观察项 2 机械化落实）。

    Args:
        decision: EC-7 人类裁决结果（"allow" 批准 / "deny" 拒绝）。

    Returns:
        D3RouteAction: "allow_through"（批准放行）/ "break_loop"（拒绝断 loop）。

    Raises:
        ValueError: decision 不是 allow/deny（SOFT_BLOCK 无 S3a 输入源，S3b 承接）。
    """
    if decision not in _HUMAN_DECISION_ROUTE:
        raise ValueError(
            f"EC-7 人类裁决 decision {decision!r} 非法，应为 allow/deny"
            "（SOFT_BLOCK 无 S3a 输入源，S3b 承接）"
        )
    return _HUMAN_DECISION_ROUTE[decision]
