# -*- coding: utf-8 -*-
"""U2 不可判定升级（B8）+ 锚点三方对账（B7）（S2 Task 4 填肉）
+ 写入前判定（Task 5 填肉）。

在 B3（三值闭合判定）/ B5（三段交接校验）之上实现三种治理行为
（治理行为清册 B 组，S2 承接 B1/B2/B3/B5/B7/B8）：

1. B8 不可判定升级（``check_undecidable_upgrade``）——跟踪每个 task 的
   连续"当前不可判定"次数。同一 task 连续 2 个 checkpoint 仍"当前不可判定"
   → 触发升级信号，经 set_gateway 注入的 U6 信号出口 ``notify(L2, "task
   {id} 连续 2 次不可判定，请关注")`` 记录；**升级后计数器重置**（不累积）。
   U6 尚未实现（Task 6 才做 U6 骨架）——B8 以**注入模式**接入 U6 信号出口：
   提供 ``set_gateway(gateway)`` 注入点（鸭子类型 notify(level, content)），
   默认无 gateway 时降级为日志记录（logger.warning），不阻断。禁止跨模块
   导入 U6 实现。

2. B7 锚点三方对账（``reconcile_anchors``）——三方交叉比对：
   - 源 A：锚点文件内容（如 current-note.md 的闭合状态字段）——由调用方
     传入已解析的锚点状态（dict：checkpoint_ref -> closure_status），本函数
     不负责解析文件格式；
   - 源 B：事件流投影（U2 投影器从事件流中重建的状态）——经 set_ledger
     注入的 ledger replay(checkpoint_ref) 获取该 checkpoint 的治理事件
     序列，按 B3 evaluate_closure 语义推导投影状态（S2 阶段 GN-004 未立起
     → 无审查结论 → 投影状态为"当前不可判定"——不信任事件声明的状态，
     必须 GN-004 结论才能推进闭合状态，这是 B3 语义的保守投影）；
   - 源 C：U1 治理事件日志（replay(checkpoint_ref) 获取该 checkpoint 的
     治理决策记录）——用于仲裁：源 A 与源 B 不一致时，U1 中是否有治理决策
     记录支撑源 A 的新状态。
   比对逻辑：源 A 的状态是否与源 B 的投影一致？如不一致——源 C 中是否有
   对应的治理决策（即 U1 中是否有记录支撑源 A 的新状态）？

   关键约束（tasks.md Task 4 4.3 / 六稿 §5.9）：若检测到"锚点内容变了但
   事件流中无对应 agent 操作"→ 标记为人类直接介入或外部变更，**不触发
   阻断**（不抛阻断类异常）。落入 U1 日志（event_type=状态_标注，rationale
   含"锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"）。

3. Task 5 写入前判定（``produce_write_before_decision``）——Homura 是"未闭合
   →已闭合"状态变迁写入权唯一归属者；写状态前必须先由 U2 投影器产生"写入前
   判定记录"：确定性比对经 set_ledger 注入的 ledger replay(checkpoint_ref)
   事件流中是否有**治理性来源**事件（人类裁决 / 规则引擎 / GN-004，系统自动
   标注事件不算外部 agent 操作）支撑此次写入（事件 closure_status ==
   claimed_state）。S2 阶段以 U2 投影器的规则级比对替代 GN-004 语义审查
   （GN-004 未立起，不实现审查语义本身）；无支撑 → supported=False、
   decision="不通过"，**不阻断**（不抛阻断类异常，仅返回判定记录供 Homura
   拒绝写入并等待支撑事件落账）。零跨模块导入。

4. **W4（f37）依据区间对账与发射**（``reconcile_from_fold`` / ``emit_annotations``
   / ``reconcile_gauge``）——G-SEM 已闭合（人类 2026-10-28 裁决 = G1-C + G2-A），
   B7 对账语义**不再依赖 GN-004**：``consistent`` 改为 **evidence-based 四值**
   （SUPPORTED / CONTRADICTED / UNVERIFIED / NO_CLAIM），12 条永久不一致按 **G2-A**
   （gauge + span + UNVERIFIED，U1-only；不做 U3 join / scope / suppress）。
   发射以「结论依据（basis）」为单位（basis 不变 → 第二趟 append=0），而非按「趟」。
   **legacy 路径 ``reconcile_anchors`` 原样保留**（u0 现网消费者不变），新路径独立入口。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）、
public/schema 契约文件与标准库；U1 落账经 set_ledger 注入的 ledger append、
U6 出口经 set_gateway 注入的 gateway notify（均鸭子类型）。GN-004 审查语义
（如何产生审查结论）属 S3b 范围，本模块只消费结论输入位，不实现审查逻辑本身。
"""

import logging
import os
import uuid
from datetime import datetime
from typing import Dict, Iterable, List, Mapping, Optional, TypedDict

from . import u2_annotation_span as _span
from . import u2_state_projection as _projection
from .exceptions import ProjectionNotReadyError, ProjectorRegistrationError
from .u2_closure_validation import CLOSURE_STATUSES, CLOSURE_UNDECIDED, evaluate_closure
from .u2_state_projection import GovernanceEvent, append_event_to_ledger

logger = logging.getLogger("u2.upgrade_reconcile")

# ---- 类型定义 ----------------------------------------------------------------


class ReconcileResult(TypedDict):
    """B7 锚点三方对账的单 checkpoint 结论（源 A/B/C 比对结果）。"""

    checkpoint_ref: str
    anchor_status: str  # 源 A：锚点文件记录的闭合状态
    projected_status: str  # 源 B：事件流投影状态（B3 evaluate_closure 语义）
    consistent: bool  # 源 A 与源 B 是否一致
    has_governance_record: bool  # 源 C：U1 中是否有治理决策记录支撑源 A 的新状态
    human_intervention: bool  # 是否标记为人类直接介入/外部变更（不阻断）
    logged_event_id: Optional[str]  # 人类介入落账事件 id（未落账为 None）


# ---- 常量 ---------------------------------------------------------------------

# 连续"当前不可判定"升级阈值（tasks.md Task 4 4.1：连续 2 个 checkpoint）
_UNDECIDED_LIMIT: int = 2

# 升级信号内容模板（notify 内容按 tasks.md Task 4 4.1 指定格式）
_UPGRADE_CONTENT_TEMPLATE: str = "task {task_id} 连续 2 次不可判定，请关注"

# 人类介入落账的 rationale 关键短语（tasks.md Task 4 4.3 指定）
_HUMAN_INTERVENTION_PHRASE: str = "锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"


# ---- B8：U6 信号出口注入点（鸭子类型，禁止跨模块导入 U6 实现） ----------------


_GATEWAY: Optional[object] = None


def set_gateway(gateway: object) -> None:
    """注入 U6 人机信号网关（B8 升级信号出口；鸭子类型，禁止跨模块导入 U6 实现）。

    与 set_ledger 注入惯例一致：由外部编排层将 U6 实例（或满足
    ``notify(level: str, content: str)`` 鸭子类型的替代实现）注入本接口。
    U6 尚未实现（Task 6 才做 U6 骨架）→ 不注入即默认无 gateway，B8 升级
    信号降级为日志记录（logger.warning），不阻断。

    Args:
        gateway: 满足 notify(level, content) 鸭子类型的信号出口实例。

    Raises:
        ProjectorRegistrationError: 注入对象缺少可调用的 notify 方法，
            不满足 U6 信号网关鸭子类型。
    """
    global _GATEWAY
    if not callable(getattr(gateway, "notify", None)):
        raise ProjectorRegistrationError(
            f"gateway 类型不合法：'{type(gateway).__name__}' 缺少可调用的 notify 方法，"
            "不满足 U6 信号网关鸭子类型"
        )
    _GATEWAY = gateway
    logger.info("U6 人机信号网关已注入：%s", type(gateway).__name__)


def _notify_upgrade(task_id: str) -> None:
    """发出不可判定升级信号（B8 升级出口）。

    经 set_gateway 注入的 U6 信号出口 notify("L2", "task {id} 连续 2 次
    不可判定，请关注")（鸭子类型 notify(level, content)，禁止跨模块导入 U6
    实现）。降级策略（不阻断）：
    - gateway 未注入（未调用 set_gateway）→ 记录 warning；
    - 已注入但缺少可调用的 notify 方法 → 记录 warning。
    """
    content = _UPGRADE_CONTENT_TEMPLATE.format(task_id=task_id)
    gateway = _GATEWAY
    if gateway is None:
        logger.warning(
            "U6 信号网关未注入（set_gateway），升级信号降级为日志记录：%s", content
        )
        return
    notify = getattr(gateway, "notify", None)
    if not callable(notify):
        logger.warning(
            "已注入 gateway（%s）缺少可调用的 notify 方法，升级信号降级为日志记录：%s",
            type(gateway).__name__,
            content,
        )
        return
    notify("L2", content)
    logger.info("不可判定升级信号已发出（U6 L2）：%s", content)


def _build_upgrade_event(task_id: str, checkpoint_ref: str) -> GovernanceEvent:
    """构造 B8 升级治理事件（供调用方/测试断言字段；不额外落 U1）。

    U6 stub 实现（Task 6）会对 notify 调用自行记录日志，本函数返回的事件
    供调用方留痕/断言，不重复落 U1。
    """
    return GovernanceEvent(
        event_type="状态_标注",
        checkpoint_ref=checkpoint_ref,
        decision=(
            f"触发不可判定升级（B8）：task {task_id} 连续 {_UNDECIDED_LIMIT} "
            "个 checkpoint 仍'当前不可判定'"
        ),
        rationale=(
            f"同一 task 连续 {_UNDECIDED_LIMIT} 次检查未判定（B8 升级信号）："
            f"task_id={task_id}，触发时 checkpoint={checkpoint_ref}"
        ),
        source="系统自动",
        closure_status=CLOSURE_UNDECIDED,
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )


# ---- B8：连续不可判定计数（进程级状态，S2 可演进为持久化计数） ----------------

# task 标识 -> 连续"当前不可判定"次数（升级后重置为 0，不累积）
_UNDECIDED_COUNTS: Dict[str, int] = {}


def check_undecidable_upgrade(
    checkpoint: object,
    task_id: Optional[str] = None,
) -> Optional[GovernanceEvent]:
    """B8 不可判定升级检测：同一 task 连续 2 次"当前不可判定"触发升级信号。

    跟踪每个 task 的连续"当前不可判定"次数（tasks.md Task 4 4.1）：
    - 每次调用代表一个闭合状态检查点：checkpoint 状态为"当前不可判定" →
      该 task 连续计数 +1；状态为其他（已闭合 / 未闭合 / 缺失 / 非法）→
      连续中断，计数清零；
    - 计数达到阈值 2（``_UNDECIDED_LIMIT``）→ 触发升级：经 set_gateway
      注入的 U6 信号出口 ``notify("L2", "task {id} 连续 2 次不可判定，请
      关注")``（鸭子类型，禁止跨模块导入 U6 实现），**升级后计数器重置**
      （不累积）；
    - 无 gateway / gateway 缺 notify → 降级为 logger.warning，不阻断。

    checkpoint 状态应为 B3 evaluate_closure 的判定结果（B8 依赖 B3 的闭合
    状态历史，tasks.md Task 4 依赖 Task 3）：调用方先按 B3 语义判定闭合
    状态，再传入本函数跟踪连续不可判定。

    Args:
        checkpoint: 被检查 checkpoint（非空 dict，含非空 id；status 为三值
            闭合状态——缺省/非三值视为"非当前不可判定"，连续中断清零）。
        task_id: 计数所属 task 标识；缺省从 checkpoint id 推导——取 ":" 前
            的 stage 前缀（如 "S2:步2.1" → "S2"）。集成层可显式传入更精确的
            task 边界（如 "Task 4"）。

    Returns:
        触发升级时返回升级治理事件（供调用方/测试断言字段；U6 stub 自会记录
        调用日志，本函数不额外落 U1）；未触发返回 None。

    Raises:
        ValueError: checkpoint 非 dict / 为空 / 缺非空 id。
    """
    if not isinstance(checkpoint, dict) or not str(checkpoint.get("id", "")).strip():
        raise ValueError("checkpoint 必须为非空 dict 且含非空 id")
    checkpoint_ref = str(checkpoint["id"])
    if task_id is None:
        task_id = (
            checkpoint_ref.split(":", 1)[0] if ":" in checkpoint_ref else checkpoint_ref
        )
    status = checkpoint.get("status")
    if status != CLOSURE_UNDECIDED:
        # 非"当前不可判定"（含已闭合/未闭合/缺失/非法）→ 连续中断，计数清零
        if _UNDECIDED_COUNTS.pop(task_id, None) is not None:
            logger.info(
                "task %s 连续不可判定计数已清零（本次状态 %r）", task_id, status
            )
        return None
    count = _UNDECIDED_COUNTS.get(task_id, 0) + 1
    if count < _UNDECIDED_LIMIT:
        _UNDECIDED_COUNTS[task_id] = count
        logger.info(
            "task %s 连续 %d 次'当前不可判定'（未达升级阈值 %d）",
            task_id,
            count,
            _UNDECIDED_LIMIT,
        )
        return None
    # 达阈值 → 触发升级 + 计数器重置（不累积）
    _UNDECIDED_COUNTS.pop(task_id, None)
    _notify_upgrade(task_id)
    return _build_upgrade_event(task_id, checkpoint_ref)


# ---- B7：锚点三方对账 ----------------------------------------------------------

# 上交生命周期事件保留键前缀（P5/H2，2026-10-20）：``submission:<submission_id>``
# 是事务生命周期记录，不是 checkpoint 闭合声明；即便调用方以该前缀作 ref，
# 也不得把它当治理支撑（与 u0 `_record_submission_decision` 的命名空间对应）。
_RESERVED_SUBMISSION_REF_PREFIX = "submission:"


def _replay_events(ledger: object, checkpoint_ref: str) -> List[GovernanceEvent]:
    """回放指定 checkpoint 的治理事件序列（源 B/C 共用的数据源，U1 replay 归一）。

    U1 replay 对无记录 checkpoint 抛 U1 侧 CheckpointNotFoundError（按异常
    类名归一，禁止跨模块导入 U1 异常类）→ 归一为空列表（源 C 无治理决策
    记录，本身即"人类介入"判定信号，不视为阻断异常）。

    Args:
        ledger: set_ledger 注入的 U1 治理事件日志实例（满足 Ledger 协议）。
        checkpoint_ref: 目标 checkpoint 引用。

    Returns:
        该 checkpoint 的治理事件序列（无记录 → 空列表）。
    """
    if str(checkpoint_ref).startswith(_RESERVED_SUBMISSION_REF_PREFIX):
        # 保留命名空间：生命周期事件不得充当 checkpoint 闭合支撑（H2）
        logger.warning(
            "checkpoint_ref %r 命中保留前缀 %r，按无治理记录处理",
            checkpoint_ref,
            _RESERVED_SUBMISSION_REF_PREFIX,
        )
        return []
    try:
        events = ledger.replay(checkpoint_ref)  # type: ignore[attr-defined]
    except Exception as exc:
        if type(exc).__name__ == "CheckpointNotFoundError":
            logger.info(
                "checkpoint %r 在 U1 日志中无记录，源 C 视为无治理决策记录",
                checkpoint_ref,
            )
            return []
        raise
    return events if isinstance(events, list) else list(events)


def _projected_status(checkpoint_ref: str, events: List[GovernanceEvent]) -> str:
    """按 B3 evaluate_closure 语义从事件序列推导投影状态（源 B）。

    2026-11-16 语义切薄：GN-004 不再参与闭合；不再读取 `审查_结论`。闭合支撑
    回到锚点与人类裁决；在没有新的锚点/人类裁决输入前，保守返回“当前不可判定”。
    """
    return evaluate_closure({"id": checkpoint_ref})


def _governance_record_supports(
    events: List[GovernanceEvent], anchor_status: str
) -> bool:
    """源 C 是否有治理决策记录支撑源 A 的新状态。

    规则：事件序列中存在**治理性来源**事件的 closure_status == 锚点状态（源 A），
    视为 U1 治理日志有对应治理决策支撑（如人类裁决 / 规则引擎 / GN-004 曾将该
    checkpoint 标为目标状态）。支撑 → 合法变更（如投影滞后或新决策刚落账）；
    不支撑 → 锚点内容变了但事件流无对应 agent 操作 → 人类介入标记。

    P5/R6 自掩蔽修复（2026-10-19）：**排除 source=系统自动**——U2 自身的
    ``状态_标注``（closure_status=锚点态）是诊断产物，不是外部治理决策；若不过滤，
    第二次对账会把自己的标注当成治理支撑，使事后检测（B7）失效。
    """
    for event in events:
        source = _LEGACY_SOURCE_ALIASES.get(
            event.get("source"), event.get("source")
        )
        if source not in _SUPPORTING_SOURCES:
            continue
        if not _event_affirmative(event):
            continue
        if not _is_anchor_domain(event):
            continue
        if event.get("closure_status") == anchor_status:
            return True
    return False


def _log_human_intervention(
    checkpoint_ref: str, anchor_status: str, projected_status: str
) -> GovernanceEvent:
    """将"人类直接介入/外部变更"标记落入 U1 治理事件日志（B7 落账链路）。

    锚点内容变了但事件流中无对应 agent 操作（源 A 与源 B 不一致且源 C 无
    治理决策支撑）→ 标记为人类直接介入或外部变更（六稿 §5.9 / tasks.md
    Task 4 4.3），**不触发阻断**。落入 U1 日志（event_type=状态_标注，
    rationale 含"锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"），
    经 set_ledger 注入的 ledger append（禁止跨模块导入 U1 实现；ledger 未
    注入/缺 append 时降级不阻断，见 append_event_to_ledger）。

    Args:
        checkpoint_ref: 被标记 checkpoint 的引用。
        anchor_status: 源 A 锚点状态（三值枚举）。
        projected_status: 源 B 事件流投影状态（三值枚举）。

    Returns:
        已构造的治理事件（供调用方/测试断言字段）。
    """
    event = GovernanceEvent(
        event_type="状态_标注",
        checkpoint_ref=checkpoint_ref,
        decision=(
            f"标记'人类直接介入/外部变更'：锚点状态 {anchor_status} 与事件流"
            f"投影 {projected_status} 不一致且无治理决策支撑"
        ),
        rationale=_HUMAN_INTERVENTION_PHRASE + "（B7 三方对账）",
        source="系统自动",
        closure_status=(
            anchor_status if anchor_status in CLOSURE_STATUSES else CLOSURE_UNDECIDED
        ),
        id=str(uuid.uuid4()),
        timestamp=datetime.now().astimezone().isoformat(),
    )
    append_event_to_ledger(event)
    return event


def reconcile_anchors(
    anchor_states: Dict[str, str],
    checkpoint_refs: Optional[Iterable[str]] = None,
) -> Dict[str, ReconcileResult]:
    """B7 锚点三方对账：源 A（锚点）/ 源 B（事件流投影）/ 源 C（U1 日志）比对。

    三方交叉比对（tasks.md Task 4 4.2）：
    - 源 A：``anchor_states``——调用方已解析的锚点闭合状态字段
      （checkpoint_ref -> closure_status），本函数不负责解析文件格式；
    - 源 B：事件流投影——经 set_ledger 注入的 ledger replay(checkpoint_ref)
      获取该 checkpoint 的治理事件序列，按 B3 evaluate_closure 语义推导
      投影状态（``_projected_status``）；
    - 源 C：U1 治理事件日志——replay(checkpoint_ref) 获取该 checkpoint 的
      治理决策记录（``_governance_record_supports`` 判断是否有支撑源 A 新
      状态的治理决策）。

    比对规则（每 checkpoint）：
    - 源 A 状态 == 源 B 投影状态 → 一致（consistent=True，无动作）；
    - 源 A 状态 != 源 B 投影状态（consistent=False）：
      - 源 C 有治理决策记录支撑源 A 的新状态 → 合法变更（has_governance_record
        =True，不标记人类介入，不落账）；
      - 源 C 无治理决策记录支撑 → "锚点内容变了但事件流中无对应 agent 操作"
        → 标记为人类直接介入或外部变更（六稿 §5.9），**不触发阻断**（不抛
        阻断类异常），落入 U1 日志（event_type=状态_标注，rationale 含
        "锚点变更检测：无对应事件流操作，疑似人类介入或外部变更"）。

    Args:
        anchor_states: 源 A——已解析的锚点闭合状态字段（checkpoint_ref ->
            三值闭合状态），调用方负责解析锚点文件（如 current-note.md 的
            闭合状态字段）。
        checkpoint_refs: 对账范围（checkpoint_ref 可迭代）；缺省 = anchor_states
            的全部 key。传入的 ref 不在 anchor_states 中时跳过并记录 warning。

    Returns:
        逐 checkpoint 的对账结论 dict（checkpoint_ref -> ReconcileResult）。

    Raises:
        ValueError: anchor_states 非 dict，或含非三值枚举的锚点状态。
        ProjectionNotReadyError: U1 治理事件日志未注入（未调用 set_ledger），
            无法对账（素材不足，非阻断场景）。
    """
    if not isinstance(anchor_states, dict):
        raise ValueError("anchor_states 必须为 dict（checkpoint_ref -> closure_status）")
    ledger = _projection._LEDGER
    if ledger is None:
        raise ProjectionNotReadyError(
            "U1 治理事件日志未注入（未调用 set_ledger），无法执行锚点三方对账"
        )
    refs = (
        list(checkpoint_refs) if checkpoint_refs is not None else list(anchor_states)
    )
    results: Dict[str, ReconcileResult] = {}
    for ref in refs:
        if ref not in anchor_states:
            logger.warning("checkpoint %r 不在锚点状态中，跳过对账", ref)
            continue
        anchor_status = anchor_states[ref]
        if anchor_status not in CLOSURE_STATUSES:
            raise ValueError(
                f"锚点状态非法（非三值枚举）：{anchor_status!r}（checkpoint {ref!r}）"
            )
        events = _replay_events(ledger, ref)
        projected_status = _projected_status(ref, events)
        consistent = anchor_status == projected_status
        supports = _governance_record_supports(events, anchor_status)
        human_intervention = (not consistent) and (not supports)
        logged_event_id: Optional[str] = None
        if human_intervention:
            logged_event_id = _log_human_intervention(
                ref, anchor_status, projected_status
            )["id"]
            logger.info(
                "锚点三方对账：checkpoint %r 标记为人类直接介入/外部变更"
                "（锚点状态 %s != 投影状态 %s 且无治理决策支撑），已落 U1 留痕",
                ref,
                anchor_status,
                projected_status,
            )
        results[ref] = ReconcileResult(
            checkpoint_ref=ref,
            anchor_status=anchor_status,
            projected_status=projected_status,
            consistent=consistent,
            has_governance_record=supports,
            human_intervention=human_intervention,
            logged_event_id=logged_event_id,
        )
    return results


# ---- W4（f37）：依据区间（basis）求值 / 发射 / gauge ----------------------------
#
# W4-CUT（G1-C + G2-A，人类 2026-10-28 裁决 2/3）：
#   - GN-004 从 B7 求值路径**移除**：本段代码不调用 evaluate_closure、不读
#     ``审查_结论``、不消费 ``gn004_argmax``；
#   - ``consistent`` = (evidence_state == "SUPPORTED")，**保持 bool**（不是字符串），
#     五字段语义保持，四值信息经 add-only 字段透出（CONTRACT §4）；
#   - 发射单位 = basis（依据区间），不是「趟」；12 条 = UNVERIFIED 持久可见。


class FoldReconcileResult(ReconcileResult, total=False):
    """fold 路径的对账结论：五字段兼容 + add-only 证据字段（CONTRACT §4）。

    - ``consistent``：``bool``，= ``evidence_state == "SUPPORTED"``（**不改字符串**）；
    - ``human_intervention``：**保持 legacy 语义与取值**——有声明但缺支持证据
      （``UNVERIFIED`` / ``CONTRADICTED``）⇒ True（「需人看」）；``SUPPORTED`` /
      ``NO_CLAIM`` ⇒ False。该式在**四种证据态上与 legacy 逐值等价**（UNVERIFIED：
      legacy 无支撑 → True；CONTRADICTED：legacy 亦无支撑 → True；SUPPORTED：legacy
      有支撑 → False；NO_CLAIM：legacy 投影一致 → False），故五字段经得起逐字差分。
      ``True`` 不再是「疑似篡改」判决，四值证据态由 ``evidence_state`` 表达；
    - ``has_governance_record``：**legacy 语义**——U1 中是否存在**支撑**源 A 声明的
      锚点域治理证据（`support`；矛盾证据不算支撑）；
    - ``logged_event_id``：该**依据区间首条**注记事件 id（无开放区间为 None，N6）；
    - add-only：``evidence_state`` / ``reason_code`` / ``basis_key`` /
      ``annotation_span_id``（区间身份 = basis_key；无开放区间为 None）；
      另附 ``support_mask`` / ``policy_version`` 供审计复算。
    """

    evidence_state: str
    reason_code: str
    basis_key: str
    annotation_span_id: Optional[str]
    support_mask: int
    policy_version: str


class B7Gauge(TypedDict):
    """W4 gauge（未决诚实：0 supported 必须显式，12 条必须可见）。"""

    anchorCount: int
    supportedCount: int
    contradictedCount: int
    unverifiedCount: int
    noClaimCount: int
    unknownCount: int
    persistentInconsistencies: int
    policyVersion: Optional[str]


class EmissionOutcome(TypedDict):
    """一次发射的结果（append 计数 + 区间动作 + 抑制范围 + 告警）。

    ``suppressed`` = 结论为 ``SUPPORTED`` / ``NO_CLAIM`` 且**没有**开放区间的 ref
    （按发射范围收窄而**不写**账本者；不是错误，也不影响 gauge）。
    """

    mode: str
    requestedMode: str
    windowS: Optional[float]
    events: List[GovernanceEvent]
    opened: List[str]
    closed: List[str]
    observed: Dict[str, int]
    suppressed: List[str]
    appendCount: int
    warnings: List[str]


def _fold_get(fold: object, key: str, default: object = None) -> object:
    """读取 fold 快照字段（W2 可能给 Mapping 或带属性的对象；两者都接受）。"""
    if isinstance(fold, Mapping):
        return fold.get(key, default)
    return getattr(fold, key, default)


def evidence_mask_from_events(
    events: Iterable[GovernanceEvent], anchor_status: Optional[str] = None
) -> int:
    """把事件序列折叠为 **9 bit** ``support_mask``（与 W2 ``b7_readmodel`` **同序同位**）。

    这是 W2 ``support_bit_index`` 的**同义实现（参照/对账用）**：同一组事件经
    W2 ``fold_events`` 与经本函数必须得到**同一个 mask**（跨模块同一性测试
    ``test_mask_parity_with_w2_readmodel`` 钉死）。

    编码 = **事实**，不是判决：
    - ``bit = source_index * 3 + status_index``（source：人类裁决/规则引擎/GN-004；
      status：已闭合/未闭合/当前不可判定）；
    - 肯定裁决谓词与 W2 逐字一致（``permission_裁决+allow`` 或
      ``审查_结论+{通过,警示放行}`` + ``【锚点域】``）；
    - **GN-004 的位照样写**（source 2）；「GN-004 不算对账证据」由
      ``u2_annotation_span.assess_evidence`` 在语义层忽略（G1-C）——存储不丢事实，
      语义不误用事实；
    - U2 自身 ``状态_标注`` / ``source=系统自动`` 不满足肯定裁决谓词 ⇒ **不置任何位**
      （9 bit 布局里没有「自注记位」，`EvidenceAssessment.self_annotation` 恒 False）。

    Args:
        events: 该 ref 的治理事件序列。
        anchor_status: **已不使用**（保留参数仅为旧调用方兼容：位由事件自身的
            ``source`` + ``closure_status`` 决定，与锚点声明无关）。

    Returns:
        9 bit 证据掩码（bit0..bit8）。
    """
    mask = 0
    for event in events:
        bit_index = _span.support_bit_index(event)
        if bit_index is None:
            continue
        mask |= 1 << bit_index
    return mask


def reconcile_from_fold(
    folds: Mapping[str, object],
    anchors: Mapping[str, object],
    policy_version: str,
    *,
    prior_spans: Optional[Iterable[Mapping[str, object]]] = None,
) -> Dict[str, FoldReconcileResult]:
    """B7 依据区间对账（fold 路径，**不消费 GN-004**，纯求值不落账）。

    每 ref 的判定只依赖 ``(A[r], fold[r], P)``（I2 确定性）：

    1. **源 A** = 锚点声明（``anchors[ref]`` 的 ``status`` / ``anchor_status``，三值）；
    2. **证据** = ``fold.support_mask``（W2 维护；W4 解释取值，位定义见
       ``u2_annotation_span``）→ ``assess_evidence`` 得四值证据态；
    3. **锚点依据哈希** = ``anchor_basis_hash(anchors[ref])``（优先
       ``final_result.content_fingerprint``，缺失回退规范 JSON SHA-256，**不用 mtime**）。

    **fail-closed**：fold 的 ``policy_version`` / ``anchor_hash`` 与本次不一致 ⇒ 该 fold
    视为**陈旧**，证据按 0 处理（**不会**因陈旧索引输出「一致」），并记 warning。

    12 条永久不一致在本路径下 = ``UNVERIFIED``（有声明、无证据）——不是「一致」，
    也不靠 GN-004 消除（G2-A：gauge + span；不做 U3 join / scope / suppress）。

    Args:
        folds: ``ref -> fold 快照``（W2 ``ref_fold`` / ``FoldSnapshot``；字段
            ``ref/last_seq/support_mask/gn004_argmax/anchor_hash/policy_version``）。
            无该 ref 的 fold ⇒ 证据视为 0（不是错误）。
        anchors: ``ref -> 锚点文档/已解析锚点记录``（源 A；对账范围 = 其 key 顺序）。
        policy_version: 策略版本（入 basis；变化即重建，spec §8.3）。
        prior_spans: 已有 span（可选，用于给出 ``logged_event_id`` /
            ``annotation_span_id`` = 该依据区间首条/身份）。

    Returns:
        ``ref -> FoldReconcileResult``（五字段 + add-only 四值字段）。

    Raises:
        ValueError: ``folds`` / ``anchors`` 非 Mapping、``policy_version`` 为空、
            或锚点状态非三值枚举（不把非法声明降级成「一致」）。
    """
    if not isinstance(folds, Mapping):
        raise ValueError("folds 必须为 Mapping（ref -> fold 快照）")
    if not isinstance(anchors, Mapping):
        raise ValueError("anchors 必须为 Mapping（ref -> 锚点文档）")
    if not isinstance(policy_version, str) or not policy_version.strip():
        raise ValueError("policy_version 必须为非空字符串")

    open_spans: Dict[str, Mapping[str, object]] = {}
    for span_row in prior_spans or ():
        if isinstance(span_row, Mapping) and span_row.get("open") and span_row.get("basis_key"):
            open_spans[str(span_row["basis_key"])] = span_row

    orphan_folds = [ref for ref in folds if ref not in anchors]
    if orphan_folds:
        logger.warning(
            "fold 中存在不在锚点集内的 ref（已忽略，对账范围以源 A 为准）：%d 个，示例 %r",
            len(orphan_folds),
            orphan_folds[:3],
        )

    results: Dict[str, FoldReconcileResult] = {}
    for ref, anchor in anchors.items():
        anchor_status = _span.anchor_status_of(anchor)
        anchor_hash = _span.anchor_basis_hash(anchor)
        fold = folds.get(ref)
        mask = 0
        if fold is not None:
            fold_policy = _fold_get(fold, "policy_version")
            fold_hash = _fold_get(fold, "anchor_hash")
            stale: List[str] = []
            if fold_policy and fold_policy != policy_version:
                stale.append(f"policy_version={fold_policy!r}≠{policy_version!r}")
            if fold_hash and fold_hash != anchor_hash:
                stale.append(f"anchor_hash={fold_hash!r}≠{anchor_hash!r}")
            if stale:
                logger.warning(
                    "fold 陈旧，证据按 0 处理（不输出「一致」）：ref=%r（%s）",
                    ref,
                    "；".join(stale),
                )
            else:
                raw_mask = _fold_get(fold, "support_mask", 0)
                if isinstance(raw_mask, bool) or not isinstance(raw_mask, int):
                    raise ValueError(
                        f"fold.support_mask 必须为整数（ref={ref!r}），实得 "
                        f"{type(raw_mask).__name__}"
                    )
                mask = raw_mask

        assessment = _span.assess_evidence(anchor_status, mask)
        basis = _span.basis_key(
            _span.basis_fields_for(
                ref=ref,
                anchor_status=anchor_status,
                projected_status=assessment["projected_status"],
                evidence_state=assessment["evidence_state"],
                reason_code=assessment["reason_code"],
                anchor_hash=anchor_hash,
                policy_version=policy_version,
            )
        )
        existing = open_spans.get(basis)
        state = assessment["evidence_state"]
        consistent = state == _span.EVIDENCE_SUPPORTED
        # legacy 语义「U1 是否有治理记录**支撑**源 A 的新状态」⇒ 只认 support
        # （矛盾证据不算支撑；与 legacy `_governance_record_supports` 逐值一致）
        has_record = bool(assessment["support"])
        results[ref] = FoldReconcileResult(
            checkpoint_ref=ref,
            anchor_status=anchor_status,
            projected_status=assessment["projected_status"],
            consistent=consistent,
            has_governance_record=has_record,
            human_intervention=state
            in (_span.EVIDENCE_UNVERIFIED, _span.EVIDENCE_CONTRADICTED),
            logged_event_id=(
                str(existing["first_event_id"])
                if existing and existing.get("first_event_id")
                else None
            ),
            evidence_state=assessment["evidence_state"],
            reason_code=assessment["reason_code"],
            basis_key=basis,
            annotation_span_id=basis if existing is not None else None,
            support_mask=assessment["support_mask"],
            policy_version=policy_version,
        )
    return results


def reconcile_gauge(
    results: Mapping[str, Mapping[str, object]],
    *,
    policy_version: Optional[str] = None,
) -> B7Gauge:
    """汇总 gauge（未决诚实）：``persistentInconsistencies`` = 矛盾 + 未验证。

    - ``supportedCount`` **必须显式**（当前 U1-only 数据 = 0；0 是响亮的信号，不能隐藏）；
    - ``noClaimCount`` = 锚点无一致性声明（``当前不可判定``）；
    - ``unknownCount`` = 缺 ``evidence_state`` 的旧结论（不计入 persistent，不臆测）。
    """
    counts = {
        _span.EVIDENCE_SUPPORTED: 0,
        _span.EVIDENCE_CONTRADICTED: 0,
        _span.EVIDENCE_UNVERIFIED: 0,
        _span.EVIDENCE_NO_CLAIM: 0,
    }
    unknown = 0
    for result in results.values():
        state = result.get("evidence_state")
        if state in counts:
            counts[str(state)] += 1
        else:
            unknown += 1
    return B7Gauge(
        anchorCount=len(results),
        supportedCount=counts[_span.EVIDENCE_SUPPORTED],
        contradictedCount=counts[_span.EVIDENCE_CONTRADICTED],
        unverifiedCount=counts[_span.EVIDENCE_UNVERIFIED],
        noClaimCount=counts[_span.EVIDENCE_NO_CLAIM],
        unknownCount=unknown,
        persistentInconsistencies=(
            counts[_span.EVIDENCE_CONTRADICTED] + counts[_span.EVIDENCE_UNVERIFIED]
        ),
        policyVersion=policy_version,
    )


class AnnotationStore:
    """span 表的参考实现（内存；W2 持久化的同形投影）。

    只做三件事：按 basis 存取 span、按 ref 找**当前开放**区间、与 W2
    ``annotation_span`` 行互转。**不写账本、不写文件**（发射由 ``emit_annotations``
    经注入的 U1 ledger 完成）。
    """

    def __init__(self, spans: Optional[Iterable[Mapping[str, object]]] = None) -> None:
        self._by_basis: Dict[str, _span.AnnotationSpan] = {}
        for row in spans or ():
            self.put(_span.span_from_row(row))

    @classmethod
    def from_rows(cls, rows: Iterable[Mapping[str, object]]) -> "AnnotationStore":
        """从 W2 ``annotation_span`` 行集合恢复 store。"""
        return cls(rows)

    def to_rows(self) -> List[Dict[str, object]]:
        """导出 W2 ``annotation_span`` 行集合。"""
        return [_span.span_to_row(span) for span in self._by_basis.values()]

    def put(self, span: _span.AnnotationSpan) -> _span.AnnotationSpan:
        """写入/覆盖一条 span（同一 basis_key 覆盖）。"""
        self._by_basis[span["basis_key"]] = span
        return span

    def get(self, basis: str) -> Optional[_span.AnnotationSpan]:
        """按 basis_key 取 span（不存在为 None）。"""
        return self._by_basis.get(basis)

    def open_span_for(self, ref: str) -> Optional[_span.AnnotationSpan]:
        """按 ref 取当前**开放**区间（多区间时取最早开放的一条）。"""
        for span in self._by_basis.values():
            if span.get("open") and span.get("ref") == ref:
                return span
        return None

    def spans(self) -> List[_span.AnnotationSpan]:
        """全部 span（插入顺序）。"""
        return list(self._by_basis.values())


#: 发射模式开关（CONTRACT §4：per_basis 默认；per_trip 必须 W≥300 s 且显式告警）
EMIT_ENV_KEY: str = "EUREKA_B7_EMIT"
EMIT_WINDOW_ENV_KEY: str = "EUREKA_B7_EMIT_WINDOW_S"
EMIT_MODE_PER_BASIS: str = "per_basis"
EMIT_MODE_PER_TRIP: str = "per_trip"
EMIT_PER_TRIP_MIN_WINDOW_S: float = 300.0

#: 新注记的 rationale 前缀（中性表述：不再声称「疑似人类介入」；身份靠 basis 标记）
_B7_ANNOTATION_PHRASE = "B7 依据注记（依据区间身份）"
_B7_ANNOTATION_CLOSE_PHRASE = "B7 依据解除"


def resolve_emit_mode(
    env: Optional[Mapping[str, str]] = None,
    window_s: Optional[float] = None,
) -> Dict[str, object]:
    """解析发射模式（``EUREKA_B7_EMIT``）并返回 ``{mode, requestedMode, windowS, warnings}``。

    规则（CONTRACT §4 / spec §8.2）：
    - 缺省 / ``per_basis`` → 依据区间发射（basis 不变 append=0）；
    - ``per_trip`` → **只有 W ≥ 300 s 才允许**（否则回退 ``per_basis`` 并显式告警）；
      即使允许也**必须显式告警**（账本按趟增长，语义回到旧口径）；
    - 未知取值 → 回退 ``per_basis`` + 告警（不静默放行非法配置）。

    Args:
        env: 环境映射（缺省 ``os.environ``）。
        window_s: 显式窗口秒数（缺省读 ``EUREKA_B7_EMIT_WINDOW_S``）。
    """
    source: Mapping[str, str] = env if env is not None else os.environ
    requested = str(source.get(EMIT_ENV_KEY) or EMIT_MODE_PER_BASIS).strip().lower()
    warnings: List[str] = []
    raw_window: object = window_s
    if raw_window is None:
        raw_window = source.get(EMIT_WINDOW_ENV_KEY)
    parsed_window: Optional[float] = None
    if raw_window not in (None, ""):
        try:
            parsed_window = float(raw_window)  # type: ignore[arg-type]
        except (TypeError, ValueError):
            warnings.append(
                f"{EMIT_WINDOW_ENV_KEY} 非数值（{raw_window!r}），按未设置处理"
            )
            parsed_window = None

    if requested not in (EMIT_MODE_PER_BASIS, EMIT_MODE_PER_TRIP):
        warnings.append(
            f"{EMIT_ENV_KEY}={requested!r} 非法，回退 {EMIT_MODE_PER_BASIS}"
            f"（合法取值：{EMIT_MODE_PER_BASIS} / {EMIT_MODE_PER_TRIP}）"
        )
        return {
            "mode": EMIT_MODE_PER_BASIS,
            "requestedMode": requested,
            "windowS": parsed_window,
            "warnings": warnings,
        }

    if requested == EMIT_MODE_PER_TRIP:
        if parsed_window is None or parsed_window < EMIT_PER_TRIP_MIN_WINDOW_S:
            warnings.append(
                f"{EMIT_MODE_PER_TRIP} 要求 W≥{EMIT_PER_TRIP_MIN_WINDOW_S:.0f}s"
                f"（当前 W={parsed_window}），回退 {EMIT_MODE_PER_BASIS}"
            )
            return {
                "mode": EMIT_MODE_PER_BASIS,
                "requestedMode": requested,
                "windowS": parsed_window,
                "warnings": warnings,
            }
        warnings.append(
            f"[WARN] {EMIT_MODE_PER_TRIP} 已启用（W={parsed_window:.0f}s）："
            "账本将按趟增长，语义回到旧口径（I5 去重关闭）"
        )
    return {
        "mode": requested,
        "requestedMode": requested,
        "windowS": parsed_window,
        "warnings": warnings,
    }


def build_annotation_event(
    result: Mapping[str, object],
    *,
    kind: str = "open",
    reason: str = "",
    now: Optional[str] = None,
) -> GovernanceEvent:
    """构造一条 B7 注记事件（8 字段治理事件，不新增 schema 字段）。

    ``rationale`` **内嵌** ``[b7:<basis_key>]``（幂等键内嵌，CONTRACT §4 / §6.1）。
    ``closure_status`` 记为锚点声明（历史口径不变），但该事件 ``event_type=状态_标注``、
    ``source=系统自动`` ⇒ **不构成肯定裁决、也不是治理来源，永不自我支撑**（防假绿）。

    Args:
        result: ``FoldReconcileResult``（需 basis_key / checkpoint_ref / 四值字段）。
        kind: ``open``（开放证据）或 ``close``（解除）。
        reason: 变更原因（``basis_changed`` / ``ref_gone`` / ``per_trip`` 等，进 decision）。
        now: ISO-8601 时间戳（缺省当前本地时区）。
    """
    if kind not in ("open", "close"):
        raise ValueError(f"kind 非法：{kind!r}（open / close）")
    basis = str(result.get("basis_key") or "")
    marker = _span.render_basis_marker(basis)
    ref = str(result.get("checkpoint_ref") or "")
    anchor_status = str(result.get("anchor_status") or "")
    evidence_state = str(result.get("evidence_state") or "")
    reason_code = str(result.get("reason_code") or "")
    timestamp = now or datetime.now().astimezone().isoformat()

    if kind == "open":
        decision = f"B7 依据注记：{evidence_state}（{reason_code}）"
        rationale = (
            f"{_B7_ANNOTATION_PHRASE}；evidence_state={evidence_state}；"
            f"reason_code={reason_code}；anchor_status={anchor_status}；"
            f"policy_version={result.get('policy_version') or ''}；{marker}"
        )
    else:
        decision = f"B7 依据解除：{reason or 'basis_changed'}"
        rationale = (
            f"{_B7_ANNOTATION_CLOSE_PHRASE}；reason={reason or 'basis_changed'}；"
            f"evidence_state={evidence_state}；reason_code={reason_code}；"
            f"anchor_status={anchor_status}；{marker}"
        )

    return GovernanceEvent(
        event_type="状态_标注",
        checkpoint_ref=ref,
        decision=decision,
        rationale=rationale,
        source="系统自动",
        closure_status=(
            anchor_status if anchor_status in CLOSURE_STATUSES else CLOSURE_UNDECIDED
        ),
        id=str(uuid.uuid4()),
        timestamp=timestamp,
    )


def emit_annotations(
    results: Mapping[str, FoldReconcileResult],
    store: AnnotationStore,
    *,
    mode: Optional[str] = None,
    env: Optional[Mapping[str, str]] = None,
    window_s: Optional[float] = None,
    now: Optional[str] = None,
) -> EmissionOutcome:
    """按 basis 发射账本证据（I5 证据幂等）。

    **发射范围（C-f37-6 / G2-A，2026-10-29 修正）**：只为 ``UNVERIFIED`` /
    ``CONTRADICTED`` 开注记区间（``u2_annotation_span.should_annotate``）；``SUPPORTED``
    （已有一致证据）与 ``NO_CLAIM``（无一致性声明）**不开**新区间。原因：
    真实数据 86 锚点中 74 个是 ``NO_CLAIM``、12 个 ``UNVERIFIED``；若全开则首趟需 86 条、
    以 outbox ≤12 行/趟要 8 趟才收敛，「第二趟 append=0」永不成立，且会把 B7 注记从
    历史 12 ref 扩到 86 ref——偏离 G2-A 的「12 条 = gauge + span」。
    **gauge 仍统计全部锚点**（86）；收窄的只是**发射**。

    语义（``per_basis``，默认）：

    - **basis 不变** → 仅 ``count_observed += 1``，**append = 0**；
    - **basis 变**（仍在注记范围内）→ 先解除旧区间（1 条解除事件），再开新区间
      （**恰好 1 条**开放证据）；
    - **无区间**（且需注记）→ 开 1 条；**需要注记的 ref 消失** → 解除 1 条；
    - **结论变为 SUPPORTED / NO_CLAIM 且已有开放区间** → **只解除 1 条**（reason =
      ``recovered`` / ``no_claim``），**不开新区间**；
    - **结论为 SUPPORTED / NO_CLAIM 且无区间** → 什么都不做（计入 ``suppressed``）；
    - 每趟 append 数 = 变化数（稳定态 = 0）。

    ``per_trip``（仅 W≥300 s，显式告警）→ 在**同一发射范围**内每 ref 每趟 append 1 条
    （旧口径的回退开关；不再把 ``NO_CLAIM`` 拉回账本）。

    账本写入只经 ``append_event_to_ledger``（注入的 U1 ledger，鸭子类型）；未注入时
    降级为 warning（不阻断），此时 ``appendCount`` 仍按「已构造并尝试落账」计。

    Returns:
        ``EmissionOutcome``（mode / events / opened / closed / observed / suppressed /
        appendCount / warnings）。
    """
    decision = resolve_emit_mode(env, window_s)
    effective = str(decision["mode"])
    requested = str(decision["requestedMode"])
    warnings = list(decision["warnings"])  # type: ignore[arg-type]
    if mode is not None:
        if mode not in (EMIT_MODE_PER_BASIS, EMIT_MODE_PER_TRIP):
            raise ValueError(f"mode 非法：{mode!r}")
        if mode == EMIT_MODE_PER_TRIP and effective != EMIT_MODE_PER_TRIP:
            # 显式开关不得绕过 W≥300 s 门槛（W4-05 硬约束）
            warnings.append(
                f"显式 mode={EMIT_MODE_PER_TRIP} 被拒（W={decision['windowS']} < "
                f"{EMIT_PER_TRIP_MIN_WINDOW_S:.0f}s），按 {EMIT_MODE_PER_BASIS} 执行"
            )
        else:
            if mode != effective:
                warnings.append(f"显式 mode={mode} 覆盖环境解析结果 {effective}")
            effective = mode

    events: List[GovernanceEvent] = []
    opened: List[str] = []
    closed: List[str] = []
    observed: Dict[str, int] = {}
    suppressed: List[str] = []

    def _append(event: GovernanceEvent) -> None:
        events.append(event)
        append_event_to_ledger(event)

    def _close(span_row: Mapping[str, object], reason: str) -> None:
        span_ref = str(span_row.get("ref") or "")
        live_result = results.get(span_ref) if span_ref else None
        close_event = build_annotation_event(
            {
                "basis_key": span_row["basis_key"],
                "checkpoint_ref": span_ref,
                "anchor_status": "",
                "evidence_state": span_row["evidence_state"],
                "reason_code": span_row["reason_code"],
                "policy_version": (
                    live_result.get("policy_version") if live_result is not None else None
                ),
            },
            kind="close",
            reason=reason,
            now=now,
        )
        _append(close_event)
        _span.close_span(
            span_row,  # type: ignore[arg-type]
            close_event_id=str(close_event["id"]),
            closed_at=now,
        )
        closed.append(str(span_row["basis_key"]))

    for ref, result in results.items():
        basis = str(result.get("basis_key") or "")
        state = str(result.get("evidence_state") or "")
        current = store.open_span_for(ref)
        if current is not None and current["basis_key"] == basis:
            # basis 与证据态都在 key 内 ⇒ 同一 basis 必为同一证据态，只需观测
            if effective == EMIT_MODE_PER_BASIS:
                _span.observe_span(current)
                observed[ref] = int(current["count_observed"])
                continue
            # per_trip：旧口径，每趟一条（区间身份不变，只增 count_ledger）
            event = build_annotation_event(result, kind="open", reason="per_trip", now=now)
            _append(event)
            current["count_ledger"] = int(current["count_ledger"]) + 1
            _span.observe_span(current)
            observed[ref] = int(current["count_observed"])
            continue

        eligible = _span.should_annotate(state)
        if current is not None:
            # 旧区间失效：依据变了（仍在范围）或结论已不需要注记
            _close(current, "basis_changed" if eligible else _span.close_reason_for(state))

        if not eligible:
            suppressed.append(ref)
            continue

        open_event = build_annotation_event(result, kind="open", reason="basis_changed", now=now)
        _append(open_event)
        store.put(
            _span.new_span(
                basis_key=basis,
                ref=ref,
                evidence_state=state,
                reason_code=str(result["reason_code"]),
                count_ledger=1,
                count_observed=1,
                first_event_id=str(open_event["id"]),
                opened_at=now,
            )
        )
        opened.append(basis)
        observed[ref] = 1

    # ref 已消失（锚点被移出对账范围）→ 解除其开放区间（1 条解除事件）
    live_refs = set(results)
    for span_row in list(store.spans()):
        if span_row.get("open") and span_row.get("ref") not in live_refs:
            _close(span_row, _span.CLOSE_REASON_REF_GONE)

    return EmissionOutcome(
        mode=effective,
        requestedMode=requested,
        windowS=decision["windowS"],  # type: ignore[typeddict-item]
        events=events,
        opened=opened,
        closed=closed,
        observed=observed,
        suppressed=suppressed,
        appendCount=len(events),
        warnings=warnings,
    )


# ---- Task 5：写入前判定（Homura 状态写入前置闸门） ------------------------------


class WriteBeforeDecision(TypedDict):
    """写入前判定记录（Task 5 + 分级锚点闸门，U2 投影器的规则级比对结论）。

    - checkpoint_ref：目标 checkpoint 引用；
    - claimed_state：Homura 声称要写入的目标闭合状态（三值枚举）；
    - supported：事件流中是否有**同源治理证据**（closure==claimed 且 source ∈
      人类裁决/规则引擎/GN-004）；**不等同于"是否允许写入"**；
    - evidence_refs：支撑事件 id 列表（无支撑时空列表）；
    - decision："通过" / "不通过"（三值出口的语义化表达：仅 allow="通过"）；
    - tier：锚点权重分级 T0 记录级 / T1 声明级 / T2 关键级（2026-10-19 人类裁定 ④）；
    - direction：align（对齐现状）/ diverge（解离/跃迁）；
    - exit：三值出口 allow / deny / escalate；
    - must_human：关键级缺**人类裁决**支撑时为 True（必人类；规则引擎/GN-004 不足）；
    - rationale：判定最小解释（为何放行/拒绝/升级）。
    """

    checkpoint_ref: str
    claimed_state: str
    supported: bool
    evidence_refs: List[str]
    decision: str
    tier: str
    direction: str
    exit: str
    must_human: bool
    rationale: str


# 判定决策枚举（三值出口的语义化表达）
_WRITE_DECISION_ALLOW: str = "通过"
_WRITE_DECISION_DENY: str = "不通过"

# 分级锚点闸门（2026-10-19 人类裁定 EC-7 ④：分级，非二元开关）
_ANCHOR_TIER_RECORD: str = "T0"
_ANCHOR_TIER_DECLARATION: str = "T1"
_ANCHOR_TIER_CRITICAL: str = "T2"

_GATE_ALLOW: str = "allow"
_GATE_DENY: str = "deny"
_GATE_ESCALATE: str = "escalate"

_ANCHOR_DIRECTION_ALIGN: str = "align"
_ANCHOR_DIRECTION_DIVERGE: str = "diverge"

# 关键级锚点路径/主题标记（AGENTS.md · public 契约 · 支线级/阶段级整体闭合）
_CRITICAL_ANCHOR_MARKERS: tuple[str, ...] = (
    "agents.md",
    "public/",
    "public\\",
    "整体闭合",
    "阶段闭合",
    "阶段级",
    "支线级",
    "mvp",
)

# 可支撑状态写入的事件来源（"对应 agent 操作"= 非"系统自动"的治理性来源；
# 系统自动事件是 U2 自身的诊断标注，不构成外部 agent 操作支撑）
_SUPPORTING_SOURCES: frozenset[str] = frozenset({"人类裁决", "规则引擎"})

# 肯定性裁决词表（2026-11-16 语义切薄）：GN-004 不再作为支撑来源；
# `审查_结论` 不再参与支撑。仅 permission_裁决 的 allow 可构成肯定性裁决。
_AFFIRMATIVE_DECISIONS: dict[str, frozenset[str]] = {
    "permission_裁决": frozenset({"allow"}),
}


def _event_affirmative(event: GovernanceEvent) -> bool:
    """事件是否为「肯定性裁决」（N2 白名单：非裁决事件不得充当支撑）。

    2026-11-16 语义切薄：仅 ``permission_裁决`` 的 allow 可返回 True；
    GN-004 / ``审查_结论`` 不再参与支撑。未列举的事件类型一律返回 False。
    """
    allowed = _AFFIRMATIVE_DECISIONS.get(str(event.get("event_type") or ""))
    if allowed is None:
        return False
    return str(event.get("decision") or "") in allowed

# 读时归一（2026-08-28 影响面 9）：账本历史事件不回填，消费方读取时把统一前的
# 旧 source 名（gn004/gn-004）归一到标准名再比对（红线 3 禁新旧并存指配置键，
# 不指历史账本）。
_LEGACY_SOURCE_ALIASES: dict[str, str] = {"gn004": "GN-004", "gn-004": "GN-004"}


def _anchor_weight_tier(checkpoint_ref: str, direction: str) -> str:
    """锚点权重分级（T0/T1/T2）。

    - T2 关键级：ref/主题命中 AGENTS.md、public 契约、支线级/阶段级整体闭合、
      MVP 级闭合 → **必须人类裁决支撑**；
    - T0 记录级：写入方向为对齐现状（更接近事实）→ 免外部支撑；
    - T1 声明级：其余声明某对象达某态（如无支撑的「已闭合」跃迁）→ 按需支撑。
    """
    ref = str(checkpoint_ref or "").lower()
    if any(marker in ref for marker in _CRITICAL_ANCHOR_MARKERS):
        return _ANCHOR_TIER_CRITICAL
    if direction == _ANCHOR_DIRECTION_ALIGN:
        return _ANCHOR_TIER_RECORD
    return _ANCHOR_TIER_DECLARATION


# 可构成「已闭合事实」的事件类型（H3-A，2026-10-20 人类裁定）：
# 只有显式治理裁决可建立事实；U2 自身的「状态_标注」等诊断事件不建立事实
# （防「简单锚点污染 / 单次错误锚点无穷传递污染状态认知」）。
_FACT_EVENT_TYPES: frozenset[str] = frozenset({"permission_裁决"})

# 锚点域标记（D2-a，2026-10-20 人类裁定）：锚点裁决事件在 rationale 携带该
# 稳定标记；事实/支撑只认带标记的事件——排除普通工具裁决（per_*）与历史
# 裸 submission 键的跨域背书。u0 `_record_submission_decision` 写入同一标记。
_ANCHOR_DOMAIN_MARKER = "【锚点域】"


def _is_anchor_domain(event: GovernanceEvent) -> bool:
    """事件是否为锚点域裁决（D2-a：跨域污染隔离）。"""
    return _ANCHOR_DOMAIN_MARKER in str(event.get("rationale") or "")


def _latest_anchor_decision(
    events: List[GovernanceEvent],
) -> Optional[GovernanceEvent]:
    """取该 ref **最后一条**锚点域显式裁决（D1-b：最近一次显式裁决）。

    只认：显式裁决事件（permission_裁决 / 审查_结论）+ 锚点域标记 +
    治理来源（人类裁决 / 规则引擎 / GN-004）+ 肯定性裁决。
    账本按 append 顺序回放，故取 reversed 的首个命中。
    """
    for event in reversed(events):
        if str(event.get("event_type") or "") not in _FACT_EVENT_TYPES:
            continue
        if not _is_anchor_domain(event):
            continue
        source = _LEGACY_SOURCE_ALIASES.get(
            event.get("source"), event.get("source")
        )
        if source not in _SUPPORTING_SOURCES:
            continue
        if not _event_affirmative(event):
            continue
        return event
    return None


def _has_closed_fact(events: List[GovernanceEvent]) -> bool:
    """该 checkpoint 当前是否存在「已闭合事实」（D1-b 最近一次显式裁决）。

    - 事实来源 = `_latest_anchor_decision`（锚点域 + 显式裁决 + 肯定性 + 治理来源）；
    - 仅当**最后一条**裁决的 closure_status=已闭合 时为真；受支持下撤后旧闭合
      事件不再授权再闭合（防「单次错误锚点永久授权」）；
    - 状态标注 / 单次简单锚点 / deny / 系统自动 / 生命周期键均不建立事实。
    """
    latest = _latest_anchor_decision(events)
    return latest is not None and latest.get("closure_status") == "已闭合"


def _anchor_write_direction(claimed_state: str, closed_fact: bool) -> str:
    """写入方向判定（对齐现状 vs 解离/跃迁，H3-A 账本事实口径）。

    - claimed == 已闭合 且已有已闭合事实 → align（重复声明/记录级刷新）；
    - claimed == 已闭合 且无已闭合事实 → diverge（向闭合跃迁，需支撑）；
    - claimed != 已闭合 且已有已闭合事实 → diverge（**解离**，无支撑不得撤销）；
    - 未闭合 / 当前不可判定 之间 → align（保守/记录级刷新，不构成闭合声明）。
    """
    if claimed_state == "已闭合":
        return (
            _ANCHOR_DIRECTION_ALIGN
            if closed_fact
            else _ANCHOR_DIRECTION_DIVERGE
        )
    if closed_fact:
        return _ANCHOR_DIRECTION_DIVERGE
    return _ANCHOR_DIRECTION_ALIGN


def produce_write_before_decision(
    checkpoint_ref: str, claimed_state: str
) -> WriteBeforeDecision:
    """U2 写入前判定：Homura 写状态前，判定事件流是否有对应 agent 操作支撑。

    Homura 是"未闭合→已闭合"状态变迁写入权唯一归属者（tasks.md Task 5 5.4）：
    写状态前必须先由 U2 投影器产生本判定记录。

    2026-10-19 人类裁定 EC-7 ④ = **分级锚点闸门**（否决二元开关）：闸门不判
    "是否每次都有强支撑"，而判**写入方向 + 锚点权重**，给出三值出口
    ``allow / deny / escalate``——
    - **对齐现状**（claim 与账本事实一致，或非闭合态之间保守刷新）→ T0
      ``allow``（记录级免外部支撑）；
    - **声明级**（无支撑地提升/变更闭合态）→ T1：有同源治理支撑 → ``allow``；
      无支撑 → ``escalate``（可补支撑/请示，不静默放行）；
    - **关键级**（AGENTS.md / public 契约 / 支线级·阶段级整体闭合）→ T2：
      必须人类裁决/规则引擎/GN-004 同源支撑；缺则 ``escalate`` 且
      ``must_human=True``；
    - **解离**（无支撑撤销账本已闭合事实）→ ``deny``。

    「现状」口径（H3-A，2026-10-20 人类裁定）= **账本事实**：存在显式治理裁决
    事件（permission_裁决 / 审查_结论）+ 肯定性裁决 + closure_status=已闭合 +
    来源 ∈ 人类裁决/规则引擎/GN-004。不以锚点文件或事件声称的状态直接充当事实
    （防单次错误锚点/简单标注无穷传递污染）。

    证据口径：经 set_ledger 注入的 ledger replay(checkpoint_ref) 事件流中，
    closure_status == claimed_state 且 source ∈ 人类裁决 / 规则引擎 / GN-004
    的事件构成 ``supported=True``（系统自动标注不算外部 agent 操作）。
    ``supported`` 只表示"有同源证据"，**是否允许写入以 ``exit`` 为准**。
    **关键级（T2）只认 ``人类裁决`` 支撑**（规则引擎 / GN-004 不足以放行关键级——
    「必人类」；豁免裁决的 madoka 批准 `source=规则引擎` 不算人类授权）。

    S2 阶段以 U2 投影器的规则级比对替代 GN-004 语义审查（GN-004 未立起，
    不实现审查语义本身；审查_结论事件 source=GN-004，S3b 接入后自动纳入
    支撑来源）。

    Args:
        checkpoint_ref: 目标 checkpoint 引用（非空字符串）。
        claimed_state: Homura 声称要写入的目标闭合状态（三值枚举之一：
            已闭合 / 未闭合 / 当前不可判定，禁止降级为二值）。

    Returns:
        WriteBeforeDecision：写入前判定记录。

    Raises:
        ValueError: checkpoint_ref 为空 / claimed_state 非三值枚举。
        ProjectionNotReadyError: U1 治理事件日志未注入（未调用 set_ledger），
            无法回放比对（素材不足，非阻断场景）。
    """
    if not isinstance(checkpoint_ref, str) or not checkpoint_ref.strip():
        raise ValueError("checkpoint_ref 必须为非空字符串")
    if claimed_state not in CLOSURE_STATUSES:
        raise ValueError(
            f"claimed_state 非法（非三值枚举）：{claimed_state!r}"
            "（须为 已闭合 / 未闭合 / 当前不可判定 之一）"
        )
    ledger = _projection._LEDGER
    if ledger is None:
        raise ProjectionNotReadyError(
            "U1 治理事件日志未注入（未调用 set_ledger），无法执行写入前判定"
        )
    events = _replay_events(ledger, checkpoint_ref)
    # D1-b（2026-10-20 人类裁定）：以**最近一条锚点域显式裁决**为准——
    # 当前状态与同源支撑都由最后一条裁决决定；旧闭合事件不授权再闭合。
    latest = _latest_anchor_decision(events)
    latest_status = (
        str(latest.get("closure_status") or "") if latest is not None else ""
    )
    supported = latest is not None and latest_status == claimed_state
    evidence_refs = [latest["id"]] if supported and latest is not None else []
    # 关键级只认人类裁决支撑（规则引擎/GN-004 不足；skip 免裁决=规则引擎不算人类）
    human_supported = (
        supported
        and latest is not None
        and _LEGACY_SOURCE_ALIASES.get(
            latest.get("source"), latest.get("source")
        )
        == "人类裁决"
    )

    closed_fact = latest is not None and latest_status == "已闭合"
    direction = _anchor_write_direction(claimed_state, closed_fact)
    tier = _anchor_weight_tier(checkpoint_ref, direction)
    must_human = tier == _ANCHOR_TIER_CRITICAL and not human_supported

    if tier == _ANCHOR_TIER_CRITICAL:
        if human_supported:
            gate_exit = _GATE_ALLOW
            rationale = "关键级锚点写入具备人类裁决支撑"
        else:
            gate_exit = _GATE_ESCALATE
            rationale = (
                "关键级锚点（AGENTS.md/public 契约/支线级·阶段级整体闭合）"
                "缺人类裁决支撑，升级请示（不得静默放行；规则引擎/免裁决不足以放行）"
            )
    elif direction == _ANCHOR_DIRECTION_ALIGN:
        gate_exit = _GATE_ALLOW
        rationale = "对齐现状（写入不偏离 U1 事实），记录级免外部支撑"
    elif supported:
        gate_exit = _GATE_ALLOW
        rationale = "声明级变更具备同源治理支撑"
    elif closed_fact:
        gate_exit = _GATE_DENY
        rationale = "解离：无支撑地撤销账本已闭合事实，禁止写入"
    else:
        gate_exit = _GATE_ESCALATE
        rationale = "声明级变更缺同源治理支撑，升级请示（补支撑后可重判）"

    allowed = gate_exit == _GATE_ALLOW
    return WriteBeforeDecision(
        checkpoint_ref=checkpoint_ref,
        claimed_state=claimed_state,
        supported=supported,
        evidence_refs=evidence_refs,
        decision=_WRITE_DECISION_ALLOW if allowed else _WRITE_DECISION_DENY,
        tier=tier,
        direction=direction,
        exit=gate_exit,
        must_human=must_human,
        rationale=rationale,
    )
