# U5 独立评测调度——接口存根
# @version 2.0.0（2026-11-16 人类授权：删除 GN-004 审查结论/结论路由）
# GN-004 语义切薄：不再有“审查结论”对象；U5 仅保留触发检测与去身份化上下文组装。
# 契约来源：六稿 §4.2 U5 / S0引导文档 §步2.2 / S0 spec「接口契约冻结」Requirement「接口契约冻结」。

from typing import AsyncIterator, Literal, Optional, TypedDict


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


class ReviewContext:
    """去身份化（无知之幕）审查上下文。"""

    target_checkpoint_ref: str
    anonymized_context: str
    evidence_refs: list[str]
    review_scope: list[str]


class TriggerDetectionError(Exception):
    """触发检测失败（事件流中断/解析失败）。"""


class ReviewContextAssemblyError(Exception):
    """去身份化上下文组装失败（材料缺失/隔离不完整）。"""


def detect_trigger(event_stream: AsyncIterator[Event]) -> Optional[Trigger]:
    """消费 Madoka submission 事件流，检测第三类上交（submission_type=gn004）；无触发返回 None。

    Raises:
        TriggerDetectionError: 检测失败（事件流中断/解析失败）。
    """
    ...


def assemble_review_context(trigger: Trigger) -> ReviewContext:
    """依据触发信号组装去身份化（无知之幕）审查上下文。

    Raises:
        ReviewContextAssemblyError: 组装失败。
    """
    ...



