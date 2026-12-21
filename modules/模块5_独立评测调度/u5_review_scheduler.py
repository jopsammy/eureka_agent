# -*- coding: utf-8 -*-
"""U5 独立评测调度——模块5 首次启用（S3b Task 3 薄实现）。

契约来源：public/interface_stub/U5_review_scheduler.pyi（@version 1.1.0，语义重释）。

语义重释（2026-08-21 s0601 批准，非核 SSE 观测完成声明）：
- Event = Madoka submission 事件（消费 Madoka 治理上交事件流，检测第三类上交）；
- detect_trigger = 消费 Madoka submission 事件流，检测 submission_type=gn004 的
  第三类上交；无触发返回 None；事件流中断/解析失败抛 TriggerDetectionError；
- route_conclusion = 四值结论（HARD_BLOCK / SOFT_BLOCK / 警示放行 / 通过）全部
  作为信息回传申请方 + 落 U1，无机械行为（无 interrupt / 无升级）。

无知之幕（论文 §4.6 第三层）：assemble_review_context 剥除 initiator / 执行者
标识 / 执行轨迹 / 交互历史，只保留产出物引用 / 契约锚点对照 / 闭合信号证据 /
功能描述。功能描述为中性化转述（强制议题 I-7），非 what/why 原文透传。

命名中性化：本模块调度面（函数/类型/字段名）严格匹配 pyi 冻结契约原文；新增
代码不引入 review/审查 语义词。落账 U1 时引用的 event_type/source 字符串值是
governance_event_log.schema.json 的既有契约枚举值（数据值，非调度面命名）。

严格禁止跨模块导入：本包只依赖标准库。U1 落账经 set_ledger 注入（鸭子类型
append），结论回传申请方经 set_conclusion_sink 注入（鸭子类型 callable）。二者
均为薄实现阶段的解耦注入点，U5 不 import 任何其它模块实现。
"""

from __future__ import annotations

import asyncio
import logging
import uuid as uuid_mod
from dataclasses import dataclass
from datetime import datetime
from typing import AsyncIterator, Literal, Optional, TypedDict

logger = logging.getLogger("u5.scheduler")

# ---- 类型定义（与 public/interface_stub/U5_review_scheduler.pyi 对齐） -------------


class Event(TypedDict, total=False):
    """Madoka submission 事件（U5 消费 Madoka 治理上交事件流，检测第三类上交）。"""

    type: str
    sessionID: str
    requestID: str


class Trigger(TypedDict):
    """checkpoint 触发信号（与 public/schema/stage_seam_contract.schema.json 字段一致）。"""

    stage_id: str
    step_id: str
    boundary_type: Literal["spec_plan_start", "plan_step_complete"]
    timestamp: str


class Gn004Conclusion(TypedDict):
    """GN-004 结论（四值 + 证据 + 影响项，对齐 gn004_review_conclusion definition）。"""

    conclusion: Literal["HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过"]
    evidence: list[str]
    affected_items: list[str]


@dataclass
class ReviewContext:
    """去身份化（无知之幕）上下文。"""

    target_checkpoint_ref: str
    anonymized_context: str
    evidence_refs: list[str]
    review_scope: list[str]


# ---- 异常（与 pyi 声明一致） -------------------------------------------------------


class TriggerDetectionError(Exception):
    """触发检测失败（事件流中断/解析失败）。"""


class ReviewContextAssemblyError(Exception):
    """去身份化上下文组装失败（材料缺失/隔离不完整）。"""


class ConclusionRoutingError(Exception):
    """结论路由失败（路由目标不可达）。"""


# ---- 常量 -------------------------------------------------------------------------

# 第三类上交的 submission_type 枚举值（governance_submission.schema.json 第三枚举值，
# 2026-08-27 标准名统一 2.0.0 MAJOR：gn004 → GN-004）
_GN004_SUBMISSION_TYPE = "GN-004"

# 读时归一（2026-08-28 影响面 9）：账本历史事件不回填，消费方读取时把统一前的
# 旧 submission_type 归一到标准名再比对（红线 3 禁新旧并存指配置键，不指历史账本）。
_LEGACY_SUBMISSION_TYPE_ALIASES = {"gn004": _GN004_SUBMISSION_TYPE, "gn-004": _GN004_SUBMISSION_TYPE}

# I-3 强制议题：Trigger.boundary_type 固定填 plan_step_complete
_TRIGGER_BOUNDARY_TYPE: Literal["spec_plan_start", "plan_step_complete"] = "plan_step_complete"

# 四值结论集合（对齐 stage_seam_contract.schema.json gn004_review_conclusion.conclusion）
_VALID_CONCLUSIONS: tuple = ("HARD_BLOCK", "SOFT_BLOCK", "警示放行", "通过")

# 契约锚点对照范围（无知之幕保留项之一，中性命名，不含身份字段）
_REVIEW_SCOPE: list[str] = ["产出物引用对照", "契约锚点对照", "闭合信号证据核验"]


# ---- 注入点（薄实现解耦，禁止跨模块导入） ------------------------------------------


class _LedgerProtocol:
    """U1 治理事件日志协议（鸭子类型 append，对齐 U4/U6 set_ledger 惯例）。"""

    def append(self, event: dict) -> None:
        ...


_LEDGER: Optional[_LedgerProtocol] = None
_CONCLUSION_SINK: Optional[object] = None


def set_ledger(ledger: object) -> None:
    """注入 U1 治理事件日志（结论落账目标，鸭子类型 append，不导入 U1 实现）。

    与 模块4 u4_contract_validator.set_ledger / 模块6 u6_human_signal_gateway.set_ledger
    注入惯例一致：由外部编排层将 U1 实例注入本接口，U5 不跨模块 import。传 None 可解除注入。

    Args:
        ledger: 满足 append(event) -> None 协议的 U1 实现实例，或 None。

    Raises:
        ValueError: 注入对象缺少可调用的 append 方法。
    """
    global _LEDGER
    if ledger is not None and not callable(getattr(ledger, "append", None)):
        raise ValueError(
            f"ledger 类型不合法：'{type(ledger).__name__}' 缺少可调用的 append 方法，"
            "不满足 U1 Ledger 协议"
        )
    _LEDGER = ledger  # type: ignore[assignment]
    logger.info(
        "U1 治理事件日志已注入：%s",
        type(ledger).__name__ if ledger is not None else "None",
    )


def set_conclusion_sink(sink: object) -> None:
    """注入结论回传目标（信息回传申请方的通道，鸭子类型 callable，不导入实现）。

    由外部编排层将申请方消息流回传函数注入本接口，U5 不跨模块 import。传 None 可解除注入。

    Args:
        sink: 可调用对象（接收 Gn004Conclusion dict，返回 None），或 None。

    Raises:
        ValueError: 注入对象不可调用。
    """
    global _CONCLUSION_SINK
    if sink is not None and not callable(sink):
        raise ValueError(
            f"conclusion sink 类型不合法：'{type(sink).__name__}' 不可调用"
        )
    _CONCLUSION_SINK = sink
    logger.info(
        "结论回传目标已注入：%s",
        type(sink).__name__ if sink is not None else "None",
    )


# ---- 内部工具 ---------------------------------------------------------------------


def _now_iso8601() -> str:
    """返回含时区的 ISO 8601 时间戳（对齐 schema 的 format: date-time）。"""
    return datetime.now().astimezone().isoformat()


def _pluck(event: dict, key: str, default: str = "") -> str:
    """从 submission 事件中取字符串字段（兼容顶层 / data / payload 三种嵌套位置）。

    宽松处理：字段缺失或非字符串时返回 default（不抛异常）。用于 target/trace_id/
    timestamp 等非关键字段提取。
    """
    for container in (event, event.get("data"), event.get("payload")):
        if isinstance(container, dict) and key in container:
            value = container[key]
            if isinstance(value, str):
                return value
    return default


def _extract_submission_type(event: dict) -> Optional[str]:
    """从 submission 事件中提取 submission_type（顶层 / data / payload 嵌套）。

    Raises:
        TriggerDetectionError: submission_type 字段存在但类型非字符串（解析失败）。
    """
    for container in (event, event.get("data"), event.get("payload")):
        if isinstance(container, dict) and "submission_type" in container:
            value = container["submission_type"]
            if not isinstance(value, str):
                raise TriggerDetectionError(
                    f"submission_type 字段类型非法：{value!r}（须为字符串）"
                )
            return value
    return None


def _derive_stage_step(target: str, trace_id: str) -> tuple[str, str]:
    """由 submission 的 target/trace_id 派生 stage_id/step_id（强制议题 I-3）。

    派生规则（确定性）：
    - 优先取 trace_id（关联任务/步骤标识），为空则取 target；
    - 派生源含冒号（半角或全角）→ 冒号前为 stage_id、冒号后为 step_id；
    - 派生源不含冒号 → stage_id 与 step_id 均取派生源（保证非空）。
    """
    source = (trace_id or "").strip() or (target or "").strip()
    if ":" in source:
        stage_id, step_id = source.split(":", 1)
    elif "：" in source:
        stage_id, step_id = source.split("：", 1)
    else:
        stage_id, step_id = source, source
    return stage_id.strip(), step_id.strip()


def _build_trigger(event: dict) -> Trigger:
    """由检测到的第三类上交事件构造 Trigger（I-3 填充口径）。"""
    target = _pluck(event, "target")
    trace_id = _pluck(event, "trace_id")
    stage_id, step_id = _derive_stage_step(target, trace_id)
    timestamp = _pluck(event, "timestamp") or _now_iso8601()
    return Trigger(
        stage_id=stage_id,
        step_id=step_id,
        boundary_type=_TRIGGER_BOUNDARY_TYPE,
        timestamp=timestamp,
    )


def _collect_events(event_stream: AsyncIterator[Event]) -> list:
    """消费事件流并收集为列表（兼容 async iterator 与同步 iterable）。

    Raises:
        TriggerDetectionError: 事件流消费中断（迭代抛异常 / 不可迭代）。
    """
    if hasattr(event_stream, "__aiter__"):
        async def _drain() -> list:
            items = []
            async for item in event_stream:
                items.append(item)
            return items

        try:
            return asyncio.run(_drain())
        except Exception as exc:  # noqa: BLE001 - 薄实现：任何消费异常统一映射
            raise TriggerDetectionError(f"事件流消费中断: {exc}") from exc

    try:
        return list(event_stream)  # type: ignore[arg-type]
    except Exception as exc:  # noqa: BLE001
        raise TriggerDetectionError(f"事件流消费中断: {exc}") from exc


# 2026-11-16：GN-004 语义切薄——不再产出 U1 `审查_结论`。
# 结论只作为“观察反馈”回传申请方；事务快照在 U0 保留原始文本，U1 不落语义对象。


def _build_anonymized_context(stage_id: str, step_id: str, boundary_type: str) -> str:
    """构造功能描述（中性化转述，I-7：非 what/why 原文透传，不含身份字段）。"""
    return (
        f"针对 {stage_id} 阶段 {step_id} 步骤"
        f"（边界类型 {boundary_type}）的产出物完成状态进行独立核验。"
    )


def _validate_conclusion(conclusion: Gn004Conclusion) -> None:
    """校验结论符合 gn004_review_conclusion 结构（纯 Python，不加载 schema）。

    Raises:
        ConclusionRoutingError: 结论结构非法（非 dict / 四值越界 / 字段类型非法）。
    """
    if not isinstance(conclusion, dict):
        raise ConclusionRoutingError(
            f"结论必须是 dict（实际类型: {type(conclusion).__name__}）"
        )
    value = conclusion.get("conclusion")
    if value not in _VALID_CONCLUSIONS:
        raise ConclusionRoutingError(
            f"结论值非法: {value!r}（须为 HARD_BLOCK/SOFT_BLOCK/警示放行/通过 之一）"
        )
    evidence = conclusion.get("evidence")
    affected = conclusion.get("affected_items")
    if not isinstance(evidence, list) or not all(isinstance(x, str) for x in evidence):
        raise ConclusionRoutingError("evidence 必须是字符串列表")
    if not isinstance(affected, list) or not all(isinstance(x, str) for x in affected):
        raise ConclusionRoutingError("affected_items 必须是字符串列表")


# ---- 对外接口（签名与 U5_review_scheduler.pyi 严格一致） ----------------------------


def detect_trigger(event_stream: AsyncIterator[Event]) -> Optional[Trigger]:
    """消费 Madoka submission 事件流，检测第三类上交（submission_type=gn004）。

    逐事件读取 submission_type（顶层 / data / payload 嵌套），命中 gn004 即构造
    Trigger 返回（boundary_type 固定 plan_step_complete，stage_id/step_id 由
    target/trace_id 派生）；遍历完无触发返回 None。

    Args:
        event_stream: Madoka submission 事件流（async iterator 或同步 iterable）。

    Returns:
        Optional[Trigger]: 检测到第三类上交时返回触发信号，否则 None。

    Raises:
        TriggerDetectionError: 事件流消费中断 / 事件非 dict / submission_type 类型非法。
    """
    events = _collect_events(event_stream)
    for event in events:
        if not isinstance(event, dict):
            raise TriggerDetectionError(f"事件解析失败：非 dict 事件 {event!r}")
        submission_type = _extract_submission_type(event)
        # 读时归一：历史事件的旧名（gn004/gn-004）归一到标准名再比对
        submission_type = _LEGACY_SUBMISSION_TYPE_ALIASES.get(submission_type, submission_type)
        if submission_type == _GN004_SUBMISSION_TYPE:
            return _build_trigger(event)
    return None


def assemble_review_context(trigger: Trigger) -> ReviewContext:
    """依据触发信号组装去身份化（无知之幕）上下文。

    只从 Trigger 的 stage_id/step_id/boundary_type 派生，剥除 initiator / 执行者
    标识 / 执行轨迹 / 交互历史，保留产出物引用（target_checkpoint_ref）/ 契约锚点
    对照（review_scope）/ 闭合信号证据（evidence_refs）/ 功能描述（anonymized_context，
    中性化转述）。

    Args:
        trigger: checkpoint 触发信号（stage_id/step_id 必填非空）。

    Returns:
        ReviewContext: 去身份化上下文。

    Raises:
        ReviewContextAssemblyError: 材料缺失（trigger 非 dict / stage_id 或 step_id 为空）。
    """
    if not isinstance(trigger, dict):
        raise ReviewContextAssemblyError(
            f"触发信号必须是 dict（实际类型: {type(trigger).__name__}）"
        )
    stage_id = str(trigger.get("stage_id") or "").strip()
    step_id = str(trigger.get("step_id") or "").strip()
    boundary_type = str(trigger.get("boundary_type") or "").strip()
    if not stage_id or not step_id:
        raise ReviewContextAssemblyError(
            f"材料缺失：stage_id={stage_id!r} step_id={step_id!r}（二者均须非空）"
        )

    checkpoint_ref = f"{stage_id}:{step_id}"
    return ReviewContext(
        target_checkpoint_ref=checkpoint_ref,
        anonymized_context=_build_anonymized_context(stage_id, step_id, boundary_type),
        evidence_refs=[checkpoint_ref],
        review_scope=list(_REVIEW_SCOPE),
    )


def route_conclusion(conclusion: Gn004Conclusion) -> None:
    """把 GN-004 观察反馈回传申请方；不再落 U1 `审查_结论`。

    2026-11-16 语义切薄：GN-004 是观察者，不授权、不闭合、不生效；本函数只做
    “反馈回传”，不写 U1、不产语义对象、不参与任何闭合判定。保留此入口仅为
    兼容既有注入点；调用方不应再期待 `审查_结论` 事件。

    Args:
        conclusion: GN-004 反馈（conclusion 四值 + evidence + affected_items）。

    Raises:
        ConclusionRoutingError: 结论结构非法 / 回传目标不可达或执行失败。
    """
    _validate_conclusion(conclusion)

    sink = _CONCLUSION_SINK
    if sink is None:
        raise ConclusionRoutingError("反馈回传目标未注入")

    try:
        sink(conclusion)  # type: ignore[operator]
    except Exception as exc:  # noqa: BLE001
        raise ConclusionRoutingError(f"结论回传失败: {exc}") from exc
