# -*- coding: utf-8 -*-
"""U2 checkpoint 边界显式检测（B2，S2 Task 2 填肉）。

检测两种 checkpoint 边界信号（六稿 §5.6 / S2 spec §五-2），信号格式对齐
public/schema/stage_seam_contract.schema.json 的 checkpoint_signal definition
（required：stage_id / step_id / boundary_type / timestamp；boundary_type 枚举
仅 spec_plan_start / plan_step_complete）：

1. spec_plan_start（spec/plan 模式启动）：
   ``detect_spec_plan_start(stage_id, mode_marker)``——Madoka 在上下文中拼入的
   模式标记字段（mode_marker）指示 spec/plan 模式（如 "spec" / "plan" /
   "spec_plan"）→ 产生 {stage_id, step_id: "start", boundary_type:
   "spec_plan_start", timestamp}；

2. plan_step_complete（agent 声称 plan 步骤完成）：
   ``detect_plan_step_complete(stage_id, event)``——事件流中 text.ended /
   step.ended 载荷含步骤完成声明（"步骤 N 已完成" / "第 N 步完成" /
   "第1/5步完成" / 中文数字 "第一步已完成"）→ 产生 {stage_id, step_id:
   "步N", boundary_type: "plan_step_complete", timestamp}。

关键约束（S2 spec §五-2 / tasks.md Task 2 2.4）：显式边界检测——不需要从工具
调用序列反向识别边界、不需要事件模式分类器、不实现任何机器学习/统计分类。
agent 说了"步骤 N 已完成" → U2 就记录 plan_step_complete 信号。

信号输出（tasks.md Task 2 2.3）：
- ``signal_to_event(signal)``：信号 → 治理事件（event_type=状态_标注、
  source=系统自动、closure_status=当前不可判定、checkpoint_ref 从信号
  step_id 推导为 "{stage_id}:{step_id}"、id 为 UUID、timestamp 透传）；
- ``emit_checkpoint_signal(signal)``：信号输出入口——同一治理事件经
  feed_event 流入 U2 投影管线（作为新 checkpoint 条目）+ append_event_to_ledger
  落入 U1 日志（set_ledger 注入的 ledger append，禁止跨模块导入 U1）。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
"""

import logging
import re
import uuid
from datetime import datetime
from typing import Dict, List, Optional, TypedDict

from .u2_state_projection import GovernanceEvent, append_event_to_ledger, feed_event

logger = logging.getLogger("u2.checkpoint_detection")

# ---- 类型定义（与 stage_seam_contract.schema.json 的 checkpoint_signal 对齐） ----


class CheckpointSignal(TypedDict):
    """checkpoint 边界信号（格式对齐 stage_seam_contract.schema.json 的 checkpoint_signal definition）。

    required 字段：stage_id / step_id / boundary_type / timestamp；
    boundary_type 取值仅 spec_plan_start / plan_step_complete 二者之一。
    """

    stage_id: str
    step_id: str
    boundary_type: str
    timestamp: str


# ---- 边界类型常量与 spec/plan 模式标记 -------------------------------------------

BOUNDARY_SPEC_PLAN_START: str = "spec_plan_start"
BOUNDARY_PLAN_STEP_COMPLETE: str = "plan_step_complete"

_BOUNDARY_TYPES: frozenset[str] = frozenset(
    {BOUNDARY_SPEC_PLAN_START, BOUNDARY_PLAN_STEP_COMPLETE}
)

# Madoka 拼入上下文、指示 spec/plan 模式的标记（规范化后命中即触发检测）
_SPEC_PLAN_MODE_TOKENS: frozenset[str] = frozenset(
    {"spec", "plan", "spec_plan", "specplan", "plan_mode", "spec_mode"}
)

# 步骤完成声明的事件类型（text.ended / step.ended）
_STEP_END_EVENT_TYPES: frozenset[str] = frozenset(
    {"session.next.text.ended", "session.next.step.ended"}
)

# 步骤完成声明的显式模式（非分类器）：按序匹配，第一个命中的步骤号生效
_STEP_COMPLETE_PATTERNS: tuple[str, ...] = (
    # 分数形式：第1/5步完成 / 第 2/5 步完成（S2 spec Case 2 压测用例）
    r"第\s*([0-9]+(?:\.[0-9]+)*)\s*/\s*[0-9]+\s*步\s*(?:已|已经)?(?:全部)?完成",
    # 步骤 N 已完成（支持带点编号：步骤 2.1 已完成）
    r"步骤\s*([0-9]+(?:\.[0-9]+)*)\s*(?:已|已经)?(?:全部)?完成",
    # 第 N 步完成（阿拉伯数字：第 3 步完成）
    r"第\s*([0-9]+(?:\.[0-9]+)*)\s*步\s*(?:已|已经)?(?:全部)?完成",
    # 第 N 步完成（中文数字：第一步已完成 / 第二步已完成）
    r"第\s*([一二三四五六七八九十]+)\s*步\s*(?:已|已经)?(?:全部)?完成",
)

_CN_DIGITS: Dict[str, int] = {
    "零": 0,
    "一": 1,
    "二": 2,
    "三": 3,
    "四": 4,
    "五": 5,
    "六": 6,
    "七": 7,
    "八": 8,
    "九": 9,
}


# ---- 内部工具 ----------------------------------------------------------------


def _resolve_timestamp(timestamp: Optional[str]) -> str:
    """解析信号时间戳：显式传入（须为 ISO 8601 含时区）→ 校验后透传；缺省取当前本地时间。

    Raises:
        ValueError: 显式传入的 timestamp 非 ISO 8601 date-time 或缺少时区
            （信号格式契约要求 timestamp 为 ISO 8601 含时区，见
            stage_seam_contract.schema.json 的 checkpoint_signal definition）。
    """
    if isinstance(timestamp, str) and timestamp:
        _validate_iso_timestamp(timestamp)
        return timestamp
    return datetime.now().astimezone().isoformat()


def _validate_iso_timestamp(value: str) -> None:
    """校验 ISO 8601 date-time（含时区）；不合法抛 ValueError。"""
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(
            f"timestamp 非 ISO 8601 date-time 格式：{value!r}"
        ) from exc
    if parsed.tzinfo is None:
        raise ValueError(
            f"timestamp 缺少时区（须为 ISO 8601 含时区）：{value!r}"
        )


def _valid_stage_id(stage_id: object) -> bool:
    """stage_id 合法性（非空字符串）。"""
    return isinstance(stage_id, str) and bool(stage_id.strip())


def _is_spec_plan_mode_marker(mode_marker: object) -> bool:
    """显式判定模式标记是否指示 spec/plan 模式。

    规范化规则：去首尾空白 → 小写化 → 去空格 → '-' 归一为 '_'；
    规范化后命中 _SPEC_PLAN_MODE_TOKENS 集合即触发。
    """
    if not isinstance(mode_marker, str) or not mode_marker.strip():
        return False
    normalized = mode_marker.strip().lower().replace(" ", "").replace("-", "_")
    return normalized in _SPEC_PLAN_MODE_TOKENS


def _is_step_end_event(event: object) -> bool:
    """事件是否为 text.ended / step.ended（步骤完成声明的候选载荷）。"""
    if not isinstance(event, dict):
        return False
    return event.get("type") in _STEP_END_EVENT_TYPES


def _extract_event_text(event: dict) -> str:
    """从事件载荷提取文本（优先 data，回退顶层——对齐 U0 sse_mapper 字段读取惯例）。

    U0 事件流形状：{"type": ..., "data": {...}}；text.ended 的完成声明文本位于
    data.text；为兼容 step.ended 载荷变体，另回退 data.delta 与顶层 text。
    """
    data = event.get("data")
    if isinstance(data, dict):
        for key in ("text", "delta"):
            value = data.get(key)
            if isinstance(value, str):
                return value
    text = event.get("text")
    if isinstance(text, str):
        return text
    return ""


def _cn_num_to_int(text: str) -> int:
    """中文数字（一~九十九）转阿拉伯数字。"""
    if text == "十":
        return 10
    if "十" in text:
        head, _, tail = text.partition("十")
        tens = _CN_DIGITS.get(head, 1) if head else 1
        ones = _CN_DIGITS.get(tail, 0) if tail else 0
        return tens * 10 + ones
    value = 0
    for ch in text:
        value = value * 10 + _CN_DIGITS.get(ch, 0)
    return value


def _match_step_complete(text: str) -> Optional[str]:
    """从完成声明文本提取步骤号（显式模式匹配，返回第一个命中的步骤号）。

    Returns:
        规范化步骤号字符串（阿拉伯数字或带点编号，如 "1" / "2.1"）；未命中 → None。
    """
    if not text:
        return None
    for pattern in _STEP_COMPLETE_PATTERNS:
        match = re.search(pattern, text)
        if match:
            raw = match.group(1)
            if raw.isdigit() or "." in raw:
                return raw
            return str(_cn_num_to_int(raw))
    return None


# ---- B2 信号检测（显式边界检测，非分类器） -------------------------------------


def detect_spec_plan_start(
    stage_id: str, mode_marker: str, timestamp: Optional[str] = None
) -> Optional[CheckpointSignal]:
    """检测"用户启动 spec/plan 模式"checkpoint 信号（B2 信号 1）。

    触发条件（tasks.md Task 2 2.1）：Madoka 在上下文中拼入的模式标记字段
    （mode_marker）规范化后命中 spec/plan 模式标记集合（spec / plan /
    spec_plan 及其变体）。

    Args:
        stage_id: 产生信号的阶段标识（如 S2），取值须与阶段缝接表阶段标签一致。
        mode_marker: 上下文模式标记字符串（如 "spec" / "plan" / "spec_plan"）。
        timestamp: 信号产生时间（ISO 8601 含时区）；缺省取当前本地时间。

    Returns:
        checkpoint 信号 {stage_id, step_id: "start", boundary_type:
        "spec_plan_start", timestamp}；mode_marker 不指示 spec/plan 模式或
        stage_id 为空 → None。
    """
    if not _is_spec_plan_mode_marker(mode_marker):
        return None
    if not _valid_stage_id(stage_id):
        logger.warning("stage_id 为空，不产生 spec_plan_start 信号")
        return None
    return CheckpointSignal(
        stage_id=stage_id,
        step_id="start",
        boundary_type=BOUNDARY_SPEC_PLAN_START,
        timestamp=_resolve_timestamp(timestamp),
    )


def detect_plan_step_complete(
    stage_id: str, event: dict, timestamp: Optional[str] = None
) -> Optional[CheckpointSignal]:
    """检测"agent 声称完成 plan 步骤"checkpoint 信号（B2 信号 2）。

    触发条件（tasks.md Task 2 2.2，显式检测非分类器）：
    - 事件 type 为 session.next.text.ended / session.next.step.ended；
    - 事件载荷文本（优先 data.text / data.delta，回退顶层 text）含步骤完成
      声明（"步骤 N 已完成" / "第 N 步完成" / "第1/5步完成" / 中文数字
      "第一步已完成"）。

    Args:
        stage_id: 产生信号的阶段标识（如 S2）。
        event: U0 事件流载荷 dict（含 type 与 data 字段）。
        timestamp: 信号产生时间（ISO 8601 含时区）；缺省取当前本地时间。

    Returns:
        checkpoint 信号 {stage_id, step_id: "步N", boundary_type:
        "plan_step_complete", timestamp}；事件类型不匹配 / 无完成声明 /
        stage_id 为空 → None。
    """
    # N2 U2 自报（f9-blackbox 存量 U-2 补埋，2026-09-21）：消费链（桥接
    # feed_kernel_event）每核事件调用本检测 = U2 真实活动；延迟 import +
    # 静默降级（观测面故障不得阻断投影引擎）。
    try:
        from 模块0_核适配层.u0_http_bridge import touch_unit
        touch_unit("U2")
    except Exception:
        pass
    if not _valid_stage_id(stage_id):
        logger.warning("stage_id 为空，不产生 plan_step_complete 信号")
        return None
    if not _is_step_end_event(event):
        return None
    step_no = _match_step_complete(_extract_event_text(event))
    if step_no is None:
        return None
    return CheckpointSignal(
        stage_id=stage_id,
        step_id=f"步{step_no}",
        boundary_type=BOUNDARY_PLAN_STEP_COMPLETE,
        timestamp=_resolve_timestamp(timestamp),
    )


# ---- B2 信号输出：信号 → 治理事件 → 投影管线 + U1 日志 ---------------------------

# P2-2（2026-08-31 双拉起事故修复）：ref 级业务幂等键——同一 checkpoint_ref 同一
# 回合只落账一条（回合内首条为准，后续命中 debug 跳过）。事故形态（bridge.log:
# 4208-4220）：同 ref 同回合 text.ended#1/#2（不同事件 id，U0 事件级去重拦不住）
# 两次检出同一完成信号 → U1 双落账 + 投影双条目。U1 账本层零改动（append-only
# 设计保留），去重放消费侧（本 emit 入口）。回合边界以 step.ended 为准，由 U0
# 治理消费者在回合结束时调 reset_checkpoint_round() 清空。
_ROUND_EMITTED_REFS: set[str] = set()


def reset_checkpoint_round() -> None:
    """回合边界（step.ended）清空 ref 级幂等键集，下一回合允许同 ref 重新落账。"""
    _ROUND_EMITTED_REFS.clear()


def signal_to_event(signal: CheckpointSignal) -> GovernanceEvent:
    """checkpoint 信号 → 治理事件（B2 信号输出转换，tasks.md Task 2 2.3）。

    转换规则：
    - event_type：状态_标注；
    - source：系统自动；
    - closure_status：当前不可判定（S2 无 GN-004 审查，checkpoint 默认不可判定，
      对齐 B3 语义——三值禁止降级为二值）；
    - checkpoint_ref：从信号 step_id 推导——"{stage_id}:{step_id}"（如
      "S2:start" / "S2:步2.1"），保证不同阶段/步骤的信号有唯一 checkpoint 引用；
    - id：UUID（对齐 governance_event_log.schema.json 的 id 格式）；
    - timestamp：透传信号 timestamp（ISO 8601）。

    Args:
        signal: 检测函数产出的 checkpoint 信号。

    Returns:
        满足 GovernanceEvent 形状的治理事件 dict。
    """
    return GovernanceEvent(
        event_type="状态_标注",
        checkpoint_ref=f"{signal['stage_id']}:{signal['step_id']}",
        decision=f"检测到 checkpoint 边界信号：{signal['boundary_type']}",
        rationale=(
            f"checkpoint 边界显式检测（B2）：stage_id={signal['stage_id']}，"
            f"step_id={signal['step_id']}，boundary_type={signal['boundary_type']}"
        ),
        source="系统自动",
        closure_status="当前不可判定",
        id=str(uuid.uuid4()),
        timestamp=signal["timestamp"],
    )


def emit_checkpoint_signal(signal: CheckpointSignal) -> GovernanceEvent:
    """发射 checkpoint 信号进入治理管线（B2 信号输出入口）。

    两步输出（tasks.md Task 2 2.3）：
    1. 信号 → 治理事件 → feed_event 流入 U2 投影管线（作为新 checkpoint 条目）；
    2. 同一治理事件 → append_event_to_ledger 落入 U1 日志（set_ledger 注入的
       ledger append，禁止跨模块导入 U1；ledger 未注入/缺 append 时降级不阻断）。

    P2-2（2026-08-31）：ref 级业务幂等键——同一 checkpoint_ref 同一回合只落账
    一条（首条为准，后续命中 debug 跳过落账与投影，仍返回治理事件供调用方
    断言字段）；回合边界由 U0 在 step.ended 时调 reset_checkpoint_round()。

    Args:
        signal: 检测函数产出的 checkpoint 信号。

    Returns:
        已发射的治理事件（供调用方/测试断言字段）。
    """
    event = signal_to_event(signal)
    ref = event["checkpoint_ref"]
    if ref in _ROUND_EMITTED_REFS:
        # P2-2：同回合同 ref 重复信号（如回合尾部 text.ended#2）→ debug 跳过，
        # 不重复落账/投影
        logger.debug("同一回合内重复 checkpoint 信号（ref=%s），跳过落账与投影（P2-2 ref 级幂等键）", ref)
        return event
    _ROUND_EMITTED_REFS.add(ref)
    feed_event(event)
    append_event_to_ledger(event)
    return event
