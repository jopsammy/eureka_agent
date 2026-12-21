# -*- coding: utf-8 -*-
"""模块2_状态投影引擎（U2）——消费治理事件流投影出"做到哪了"的语义状态，只读不干预。

S1 骨架：投影器注册表（register_projector / feed_event）、query/rebuild stub。
S2 Task 1 填肉（B1 状态断面投影）：StateProjectionProjector 投影器实现 +
query_current_cross_section 聚合查询 + rebuild_history 日志回放重建 + set_ledger
U1 日志注入点。对外暴露：投影器注册表、断面查询/历史重建、U1 日志注入、3 个
异常类与类型定义（与 public/interface_stub/U2_state_projection.pyi 对齐）。
S2 Task 2 填肉（B2 checkpoint 边界显式检测）：detect_spec_plan_start /
detect_plan_step_complete 两种信号检测 + signal_to_event 信号→事件转换 +
emit_checkpoint_signal 信号输出（投影管线 + U1 落账）+ append_event_to_ledger
落账辅助。信号格式对齐 stage_seam_contract.schema.json 的 checkpoint_signal
definition。
S2 Task 5 填肉（写入前判定）：produce_write_before_decision（Homura 写状态
前判定事件流是否有对应 agent 操作支撑此次写入）+ WriteBeforeDecision 类型，
经 __init__.py 导出公开 API。

严格禁止跨模块导入——本包只依赖 public/interface_stub/ 契约（类型标注）与标准库。
"""

from .exceptions import (
    CheckpointNotFoundError,
    ProjectionNotReadyError,
    ProjectorRegistrationError,
)
from .u2_checkpoint_detection import (
    CheckpointSignal,
    detect_plan_step_complete,
    detect_spec_plan_start,
    emit_checkpoint_signal,
    reset_checkpoint_round,
    signal_to_event,
)
from .u2_closure_validation import (
    CLOSURE_CLOSED,
    CLOSURE_OPEN,
    CLOSURE_UNDECIDED,
    ClosureValidationResult,
    Gn004ReviewConclusion,
    HandoverValidationResult,
    evaluate_and_validate,
    evaluate_closure,
    log_handover_incomplete,
    validate_handover_sections,
)
from .u2_plan_landed import (
    ANCHOR_FILES,
    PLAN_LANDED_EVENT,
    TRIGGER_BLOCKED,
    TRIGGER_NONE,
    TRIGGER_T1_FULL,
    TRIGGER_T1_LITE,
    PlanLandedDetector,
    check_c3_structure,
    compute_plan_fingerprint,
    evaluate_plan_landed,
    resolve_task_dir,
)
from .u2_state_projection import (
    CheckpointStatus,
    ClosureCriteria,
    CrossSection,
    FinalResult,
    GovernanceEvent,
    HandoverSections,
    Ledger,
    Projector,
    StateProjectionProjector,
    append_event_to_ledger,
    feed_event,
    query_current_cross_section,
    rebuild_history,
    register_projector,
    set_ledger,
)
from .u2_upgrade_reconcile import (
    ReconcileResult,
    WriteBeforeDecision,
    check_undecidable_upgrade,
    produce_write_before_decision,
    reconcile_anchors,
    set_gateway,
)

__all__ = [
    # 类型
    "GovernanceEvent",
    "PLAN_LANDED_EVENT",
    "TRIGGER_T1_FULL",
    "TRIGGER_T1_LITE",
    "TRIGGER_NONE",
    "TRIGGER_BLOCKED",
    "ANCHOR_FILES",
    "PlanLandedDetector",
    "evaluate_plan_landed",
    "compute_plan_fingerprint",
    "check_c3_structure",
    "resolve_task_dir",
    "HandoverSections",
    "FinalResult",
    "ClosureCriteria",
    "CheckpointStatus",
    "CrossSection",
    "Projector",
    "Ledger",
    "CheckpointSignal",
    "Gn004ReviewConclusion",
    "HandoverValidationResult",
    "ClosureValidationResult",
    # 三值闭合枚举（B3）
    "CLOSURE_CLOSED",
    "CLOSURE_OPEN",
    "CLOSURE_UNDECIDED",
    # 异常
    "ProjectorRegistrationError",
    "CheckpointNotFoundError",
    "ProjectionNotReadyError",
    # 公开 API（B1 投影）
    "StateProjectionProjector",
    "register_projector",
    "feed_event",
    "query_current_cross_section",
    "rebuild_history",
    "set_ledger",
    "append_event_to_ledger",
    # 公开 API（B2 checkpoint 边界显式检测）
    "detect_spec_plan_start",
    "detect_plan_step_complete",
    "signal_to_event",
    "emit_checkpoint_signal",
    "reset_checkpoint_round",
    # 公开 API（B3 三值闭合判定 + B5 三段交接校验）
    "evaluate_closure",
    "validate_handover_sections",
    "log_handover_incomplete",
    "evaluate_and_validate",
    # 公开 API（B8 不可判定升级 + B7 锚点三方对账 + Task 5 写入前判定）
    "set_gateway",
    "check_undecidable_upgrade",
    "reconcile_anchors",
    "ReconcileResult",
    "produce_write_before_decision",
    "WriteBeforeDecision",
]
