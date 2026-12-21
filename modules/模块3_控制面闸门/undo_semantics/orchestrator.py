# -*- coding: utf-8 -*-
"""URSL 组合根（P2a ↔ 执行器）。

职责边界
    - 本模块只做编排：``intent → compile → execution request → executor →
      receipt``；
    - **不 import** F38（``cui.*``）；执行器由调用方以可调用对象注入
      （in-process facade；传输层待 V-URSL-3）。
    - 编译器与收据仍是单一 owner（本包）；F38 只执行计划，不产 verdict。
"""

from __future__ import annotations

import uuid
from typing import Any, Callable, Mapping, Optional, Union

from .compiler import (
    DETERMINISTIC_TS,
    compile_intent,
    compile_recovery,
)
from .dto import (
    BlockedOutcome,
    BlockedReason,
    CheckpointView,
    DependencyView,
    RecoveryIntent,
    RecoveryReceipt,
    UndoIntent,
    UndoReceipt,
)
from .receipt import apply_plan_result, apply_recovery_result

PlanExecutor = Callable[[Mapping[str, Any]], Mapping[str, Any]]


def _blocked_from_executor(
    plan_request: Mapping[str, Any],
    result: Mapping[str, Any],
    ts: str,
    session_id: Optional[str],
) -> BlockedOutcome:
    return BlockedOutcome(
        v="eureka.undo.blocked/1",
        request_id=str(plan_request.get("request_id") or "executor"),
        session_id=session_id,
        status="blocked",
        reason=str(result.get("reason") or BlockedReason.NO_CAPABILITY.value),
        evidence={
            "executor_result": dict(result),
            "plan_request": dict(plan_request),
        },
        ts=ts,
    )


def execute_undo(
    intent: Union[UndoIntent, Mapping[str, Any]],
    checkpoint_view: Union[CheckpointView, Mapping[str, Any]],
    executor: PlanExecutor,
    *,
    capability_matrix: Optional[Mapping[str, Any]] = None,
    ts: str = DETERMINISTIC_TS,
    receipt_id: Optional[str] = None,
) -> Union[UndoReceipt, BlockedOutcome]:
    """Compile an UndoIntent, execute the plan, and compile the receipt."""

    plan = compile_intent(
        intent,
        capability_matrix=capability_matrix,
        checkpoint_view=checkpoint_view,
        ts=ts,
    )
    if isinstance(plan, BlockedOutcome):
        return plan
    resolved_receipt_id = receipt_id or "rcpt_" + uuid.uuid4().hex
    request = plan.to_execution_request(receipt_id=resolved_receipt_id)
    result = executor(request)
    if str(result.get("status")) == "blocked":
        return _blocked_from_executor(request, result, ts, plan.session_id)
    return apply_plan_result(
        plan,
        result,
        receipt_id=resolved_receipt_id,
        ts=str(result.get("ts") or ts),
    )


def execute_recovery(
    intent: Union[RecoveryIntent, Mapping[str, Any]],
    checkpoint_view: Union[CheckpointView, Mapping[str, Any]],
    executor: PlanExecutor,
    *,
    dependency_view: Optional[Union[DependencyView, Mapping[str, Any]]] = None,
    safe_oracle: Optional[Any] = None,
    capability_matrix: Optional[Mapping[str, Any]] = None,
    ts: str = DETERMINISTIC_TS,
    receipt_id: Optional[str] = None,
) -> Union[RecoveryReceipt, BlockedOutcome]:
    """Compile a RecoveryIntent, execute the plan, and compile the receipt."""

    plan = compile_recovery(
        intent,
        capability_matrix=capability_matrix,
        checkpoint_view=checkpoint_view,
        dependency_view=dependency_view,
        safe_oracle=safe_oracle,
        ts=ts,
    )
    if isinstance(plan, BlockedOutcome):
        return plan
    resolved_receipt_id = receipt_id or "rec_" + uuid.uuid4().hex
    request = plan.to_execution_request(receipt_id=resolved_receipt_id)
    result = executor(request)
    if str(result.get("status")) == "blocked":
        return _blocked_from_executor(request, result, ts, plan.session_id)
    return apply_recovery_result(
        plan,
        result,
        receipt_id=resolved_receipt_id,
        ts=str(result.get("ts") or ts),
    )
