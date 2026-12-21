# -*- coding: utf-8 -*-
"""URSL 收据编译（纯函数；无 IO）。

职责
    把「计划 + 执行结果」编译成三值诚实的 ``UndoReceipt``：
    - ``complete``：COVERED 面全部做到位；
    - ``partial``：COVERED 面存在未完成/冲突/跳过/守卫失败/确认未定；
    - ``undecidable``：证据不足（优先于 partial）。
    ``OUT_OF_SCOPE`` 永不参与 verdict 判定，只单列呈现。

边界
    - 不执行补偿、不写 journal、不读时钟；``ts`` 由调用方传入。
    - 不 import ``cui.core`` / ``cui.adapters``。
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass, field
from typing import Any, Mapping, Optional, Tuple, Union

from .compiler import DETERMINISTIC_TS
from .dto import (
    COGNITIVE_CONFIRMATIONS,
    LEG_NAMES,
    LEG_STATUSES,
    RECEIPT_STATUSES,
    RECEIPT_VERSION,
    RECOVERY_RECEIPT_VERSION,
    Disposition,
    RecoveryPlan,
    RecoveryReceipt,
    Residual,
    UndoPlan,
    UndoReceipt,
)


class ReceiptError(ValueError):
    """收据编译失败（字段矛盾 / 分列混用）。"""


# Execution results may be partial/cancelled (F38 cancellation fence).  The
# receipt status remains applied/noop/confirmed; cancellation is expressed by
# ``cancelled`` + ``verdict=partial`` so a cancel never masquerades as complete.
EXECUTION_STATUSES = RECEIPT_STATUSES + ("partial", "cancelled")


@dataclass(frozen=True)
class LegOutcome:
    applied: Tuple[str, ...] = ()
    conflict: Tuple[Mapping[str, Any], ...] = ()
    skipped: Tuple[Mapping[str, Any], ...] = ()
    status: str = "ok"

    def __post_init__(self) -> None:
        if self.status not in LEG_STATUSES:
            raise ReceiptError(f"非法 leg.status: {self.status!r}")
        for item in self.conflict:
            if not isinstance(item, MappingABC):
                raise ReceiptError("leg.conflict 元素必须是对象")
        for item in self.skipped:
            if not isinstance(item, MappingABC):
                raise ReceiptError("leg.skipped 元素必须是对象")

    def to_dict(self) -> dict[str, Any]:
        return {
            "applied": list(self.applied),
            "conflict": [dict(x) for x in self.conflict],
            "skipped": [dict(x) for x in self.skipped],
            "status": self.status,
        }


@dataclass(frozen=True)
class ExecutionResult:
    session: LegOutcome
    artifact: LegOutcome
    residuals: Tuple[Residual, ...] = ()
    out_of_scope: Optional[Tuple[Residual, ...]] = None
    undecidable: Tuple[str, ...] = ()
    verify_passed: bool = True
    new_ref: Optional[Mapping[str, Any]] = None
    redo_ref: Optional[Mapping[str, Any]] = None
    cognitive: Optional[Mapping[str, Any]] = None
    capability_key: Optional[str] = None
    status: str = "applied"
    confirmation_of: Optional[str] = None
    original_receipt_id: Optional[str] = None
    ts: str = ""
    cancelled: bool = False
    preempted: bool = False
    coverage: Optional[str] = None

    def __post_init__(self) -> None:
        if self.status not in EXECUTION_STATUSES:
            raise ReceiptError(f"非法 result.status: {self.status!r}")
        if not isinstance(self.cancelled, bool):
            raise ReceiptError("result.cancelled 必须是 bool")
        if not isinstance(self.preempted, bool):
            raise ReceiptError("result.preempted 必须是 bool")
        if self.coverage is not None and self.coverage not in ("complete", "partial", "undecidable"):
            raise ReceiptError(f"非法 result.coverage: {self.coverage!r}")


def _sha(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _aggregate(
    rows: Tuple[Tuple[str, ...], ...],
) -> Tuple[str, ...]:
    seen: list[str] = []
    for row in rows:
        for item in row:
            if item not in seen:
                seen.append(item)
    return tuple(seen)


def _check_residuals(residuals: Tuple[Residual, ...], disposition: str, field_name: str) -> None:
    for residual in residuals:
        if residual.disposition != disposition:
            raise ReceiptError(
                f"{field_name} 元素 disposition 必须是 {disposition}，"
                f"实际 {residual.disposition!r}"
            )


def _dedupe_residuals(residuals: Tuple[Residual, ...]) -> Tuple[Residual, ...]:
    seen: dict[tuple[str, str], Residual] = {}
    for residual in residuals:
        seen.setdefault((residual.kind, residual.ref), residual)
    return tuple(seen[key] for key in sorted(seen))


def _merge_out_of_scope(
    planned: Tuple[Residual, ...],
    executed: Optional[Tuple[Residual, ...]],
) -> Tuple[Residual, ...]:
    """P0-3: plan 的 ``out_of_scope`` 不可被 execution_result 覆盖/清空，只可追加。"""

    merged = list(planned)
    if executed:
        merged.extend(executed)
    return _dedupe_residuals(tuple(merged))


def _missing_applied_residuals(
    required: Tuple[str, ...],
    applied: Tuple[str, ...],
) -> Tuple[Residual, ...]:
    """P0-2: ``applied`` 必须覆盖 ``R ∪ D(R)``；缺口登记为 in-scope 未完成。"""

    applied_set = set(applied)
    return tuple(
        Residual(
            kind="OBS",
            disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
            ref=obj,
            description="execution result did not apply required object",
            compensable=False,
        )
        for obj in required
        if obj not in applied_set
    )


def _unexpected_applied_residuals(
    required: Tuple[str, ...],
    applied: Tuple[str, ...],
) -> Tuple[Residual, ...]:
    """The receipt must not accept objects outside ``R ∪ D(R)``.

    An execution that reports extra objects has done work the plan did not
    authorise; failing closed keeps the receipt honest (never a ghost complete).
    """

    required_set = set(required)
    return tuple(
        Residual(
            kind="OBS",
            disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
            ref=obj,
            description="execution applied an object outside R ∪ D(R)",
            compensable=False,
        )
        for obj in tuple(dict.fromkeys(applied))
        if obj not in required_set
    )


def _misplaced_leg_residuals(
    plan: UndoPlan,
    session_applied: Tuple[str, ...],
    artifact_applied: Tuple[str, ...],
) -> Tuple[Residual, ...]:
    """P2b-1: an object must be applied in the leg declared by the plan.

    The top-level ``applied`` union alone is not enough: a session object
    reported under the artifact leg (or vice versa) is a routing failure and
    must keep the receipt out of ``complete``.
    """

    residuals: list[Residual] = []
    session_set = set(session_applied)
    artifact_set = set(artifact_applied)
    for leg_name, applied_leg, declared, foreign_applied in (
        (
            "session",
            session_applied,
            plan.legs.get("session", ()),
            artifact_set,
        ),
        (
            "artifact",
            artifact_applied,
            plan.legs.get("artifact", ()),
            session_set,
        ),
    ):
        applied_set = set(applied_leg)
        for obj in declared:
            if obj not in applied_set:
                residuals.append(
                    Residual(
                        kind="OBS",
                        disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
                        ref=obj,
                        description=(
                            f"object not applied in its declared {leg_name} leg"
                        ),
                        compensable=False,
                    )
                )
        # An object declared for this leg must not be reported under the other
        # leg as well (duplicate cross-leg reporting is a routing failure).
        for obj in declared:
            if obj in foreign_applied:
                residuals.append(
                    Residual(
                        kind="OBS",
                        disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
                        ref=obj,
                        description=(
                            f"object reported in the other leg too ({leg_name})"
                        ),
                        compensable=False,
                    )
                )
    return _dedupe_residuals(tuple(residuals))


def _compute_verdict(
    *,
    target_coverage: str,
    conflict: Tuple[Mapping[str, Any], ...],
    skipped: Tuple[Mapping[str, Any], ...],
    residuals: Tuple[Residual, ...],
    undecidable: Tuple[str, ...],
    session_status: str,
    artifact_status: str,
    confirmation: str,
    verify_passed: bool = True,
    cancelled: bool = False,
    execution_partial: bool = False,
) -> str:
    if target_coverage == "undecidable" or undecidable:
        return "undecidable"
    if cancelled or execution_partial:
        return "partial"
    if (
        conflict
        or skipped
        or residuals
        or not verify_passed
        or target_coverage == "partial"
        or session_status != "ok"
        or artifact_status != "ok"
        or confirmation not in ("not_required", "confirmed")
    ):
        return "partial"
    return "complete"


def _has_partial_evidence(pending: UndoReceipt) -> bool:
    """Fail-closed: pending receipts must carry every non-confirmation partial signal.

    ``confirm(accept)`` only removes the confirmation-pending cause.  Cancellation
    (passed separately), mechanism coverage and non-ok legs are independent
    evidence and must keep the confirmed receipt non-complete.

    ``preempted`` is an **audit attribute** ("this execution preempted another"),
    not partial evidence: a successful preemption with every required object
    applied may legitimately become ``complete`` after ``accept``.  The
    ``coverage`` field is the single partial-evidence source shared by
    ``apply_plan_result`` / ``confirm_receipt`` / ``undo_receipt.schema.json``.
    """
    legs = pending.legs if isinstance(pending.legs, MappingABC) else {}
    leg_not_ok = any(
        not isinstance(legs.get(name), MappingABC)
        or legs[name].get("status") != "ok"
        for name in LEG_NAMES
    )
    return bool(
        pending.coverage in ("partial", "undecidable")
        or leg_not_ok
    )


def _coerce_result(result: Union[ExecutionResult, Mapping[str, Any]]) -> ExecutionResult:
    if isinstance(result, ExecutionResult):
        return result
    if not isinstance(result, MappingABC):
        raise ReceiptError("execution_result 必须是 ExecutionResult 或 Mapping")
    legs = result.get("legs") if isinstance(result.get("legs"), MappingABC) else {}
    session = result.get("session") or legs.get("session") or {}
    artifact = result.get("artifact") or legs.get("artifact") or {}
    residuals = tuple(
        item if isinstance(item, Residual) else Residual.from_mapping(item)
        for item in (result.get("residuals") or ())
    )
    raw_out = result.get("out_of_scope")
    out_of_scope = (
        tuple(
            item if isinstance(item, Residual) else Residual.from_mapping(item)
            for item in raw_out
        )
        if raw_out is not None
        else None
    )
    return ExecutionResult(
        session=LegOutcome(
            applied=tuple(session.get("applied") or ()),
            conflict=tuple(session.get("conflict") or ()),
            skipped=tuple(session.get("skipped") or ()),
            status=session.get("status", "ok"),
        ),
        artifact=LegOutcome(
            applied=tuple(artifact.get("applied") or ()),
            conflict=tuple(artifact.get("conflict") or ()),
            skipped=tuple(artifact.get("skipped") or ()),
            status=artifact.get("status", "ok"),
        ),
        residuals=residuals,
        out_of_scope=out_of_scope,
        undecidable=tuple(result.get("undecidable") or ()),
        verify_passed=bool(result.get("verify_passed", True)),
        new_ref=result.get("new_ref"),
        redo_ref=result.get("redo_ref"),
        cognitive=result.get("cognitive"),
        capability_key=result.get("capability_key"),
        status=result.get("status", "applied"),
        confirmation_of=result.get("confirmation_of"),
        original_receipt_id=result.get("original_receipt_id"),
        ts=result.get("ts", ""),
        cancelled=bool(result.get("cancelled", False)),
        preempted=bool(result.get("preempted", False)),
        coverage=result.get("coverage"),
    )


def apply_plan_result(
    plan: UndoPlan,
    execution_result: Union[ExecutionResult, Mapping[str, Any]],
    *,
    receipt_id: Optional[str] = None,
    request_id: Optional[str] = None,
    ts: Optional[str] = None,
) -> UndoReceipt:
    """把执行结果编译为 ``UndoReceipt``（唯一 verdict 计算点）。"""
    if not isinstance(plan, UndoPlan):
        raise ReceiptError("plan 必须是 UndoPlan")
    result = _coerce_result(execution_result)
    resolved_ts = ts or result.ts or DETERMINISTIC_TS
    if not isinstance(resolved_ts, str) or not resolved_ts.strip():
        raise ReceiptError("ts 必须是非空字符串")

    residuals = tuple(result.residuals)
    out_of_scope = _merge_out_of_scope(plan.out_of_scope, result.out_of_scope)

    cognitive = dict(plan.meta.get("cognitive") or {})
    if result.cognitive is not None:
        cognitive.update(dict(result.cognitive))
    cognitive.setdefault("decision_refs", [])
    cognitive.setdefault("anchor_refs", [])
    cognitive.setdefault("contract_refs", [])
    cognitive.setdefault("superseded_decisions", [])
    cognitive.setdefault(
        "confirmation",
        "pending" if plan.confirmation_required else "not_required",
    )
    if cognitive["confirmation"] not in COGNITIVE_CONFIRMATIONS:
        raise ReceiptError(f"非法 cognitive.confirmation: {cognitive['confirmation']!r}")

    session = result.session.to_dict()
    artifact = result.artifact.to_dict()
    applied = _aggregate((result.session.applied, result.artifact.applied))
    conflict = tuple(list(result.session.conflict) + list(result.artifact.conflict))
    skipped = tuple(list(result.session.skipped) + list(result.artifact.skipped))
    undecidable = tuple(
        sorted(set(result.undecidable) | set(plan.meta.get("undecidable") or ()))
    )

    # P0-2: empty/partial execution must never be reported as complete.
    required = tuple(dict.fromkeys((*plan.reversible, *plan.dependencies)))
    residuals = _dedupe_residuals(
        residuals
        + _missing_applied_residuals(required, applied)
        + _unexpected_applied_residuals(required, applied)
        + _misplaced_leg_residuals(
            plan, result.session.applied, result.artifact.applied
        )
    )
    if not result.verify_passed:
        # spec §4.3: verify_failed is an IN_SCOPE_UNRESOLVED residual. Persist it
        # so a later confirm(accept) cannot recompute a cancelled/partial receipt
        # into a fake complete.
        residuals = _dedupe_residuals(
            residuals
            + (
                Residual(
                    kind="OBS",
                    disposition=Disposition.IN_SCOPE_UNRESOLVED.value,
                    ref="verify_all",
                    description="verify_all(R ∪ D(R)) failed",
                    compensable=False,
                ),
            )
        )
    _check_residuals(residuals, Disposition.IN_SCOPE_UNRESOLVED.value, "residuals")
    _check_residuals(out_of_scope, Disposition.OUT_OF_SCOPE.value, "out_of_scope")

    target = {
        "seq": plan.target["seq"],
        "root": plan.target["root"],
        "coverage": plan.target["coverage"],
    }
    execution_status = str(result.status)
    cancelled = bool(result.cancelled) or execution_status == "cancelled"
    # P1-2: ``coverage ∈ {partial, undecidable}`` is partial evidence in its own
    # right (mechanism layer), independent of cancellation.  Same source as
    # ``confirm_receipt`` (``_has_partial_evidence``) and the receipt schema.
    execution_partial = (
        execution_status in ("partial", "cancelled")
        or result.coverage in ("partial", "undecidable")
    )
    # P1-1: ``status="partial"`` must be persisted as partial evidence.  F38
    # already reports coverage=partial for cancelled runs, but a direct caller
    # may omit it; without this normalization ``confirm(accept)`` would recompute
    # a fake ``complete``.  ``coverage`` is the single persisted partial-evidence
    # source (P1-2), so a partial/cancelled execution can never keep
    # ``coverage=complete``.
    receipt_coverage = result.coverage
    if execution_partial and receipt_coverage not in ("partial", "undecidable"):
        receipt_coverage = "partial"
    receipt_status = (
        "noop"
        if execution_status == "noop"
        else ("confirmed" if execution_status == "confirmed" else "applied")
    )
    verdict = _compute_verdict(
        target_coverage=target["coverage"],
        conflict=conflict,
        skipped=skipped,
        residuals=residuals,
        undecidable=undecidable,
        session_status=session["status"],
        artifact_status=artifact["status"],
        confirmation=cognitive["confirmation"],
        verify_passed=result.verify_passed,
        cancelled=cancelled,
        execution_partial=execution_partial,
    )

    request_intent_key = str(plan.meta.get("request_intent_key", ""))
    undo_key = str(plan.meta.get("undo_key", ""))
    final_receipt_id = receipt_id or "rcpt_" + _sha(
        {
            "undo_key": undo_key,
            "status": result.status,
            "ts": resolved_ts,
            "verdict": verdict,
        }
    )[:24]

    return UndoReceipt(
        v=RECEIPT_VERSION,
        receipt_id=final_receipt_id,
        request_id=request_id or plan.request_id,
        request_intent_key=request_intent_key,
        undo_key=undo_key,
        capability_key=result.capability_key
        if result.capability_key is not None
        else plan.capability_key,
        capability_id=plan.capability_id,
        session_id=plan.session_id,
        target=target,
        applied=applied,
        conflict=conflict,
        skipped=skipped,
        legs={name: dict(session if name == "session" else artifact) for name in LEG_NAMES},
        residuals=residuals,
        out_of_scope=out_of_scope,
        undecidable=undecidable,
        verdict=verdict,
        new_ref=dict(result.new_ref) if result.new_ref is not None else None,
        cognitive=cognitive,
        redo_ref=dict(result.redo_ref) if result.redo_ref is not None else None,
        status=receipt_status,
        confirmation_of=result.confirmation_of,
        original_receipt_id=result.original_receipt_id,
        ts=resolved_ts,
        cancelled=cancelled,
        preempted=bool(result.preempted),
        coverage=receipt_coverage,
    )


def build_noop_receipt(
    original: UndoReceipt,
    *,
    request_id: str,
    receipt_id: Optional[str] = None,
    ts: Optional[str] = None,
) -> UndoReceipt:
    """幂等命中：返回首次 receipt 的 ``noop`` 副本，不产生第二次副作用。"""
    if not isinstance(original, UndoReceipt):
        raise ReceiptError("original 必须是 UndoReceipt")
    resolved_ts = ts or DETERMINISTIC_TS
    first_id = (
        original.original_receipt_id
        if original.status in ("noop", "confirmed") and original.original_receipt_id
        else original.receipt_id
    )
    final_receipt_id = receipt_id or "rcpt_" + _sha(
        {"original": first_id, "request_id": request_id, "ts": resolved_ts, "noop": True}
    )[:24]
    return original.copy_with(
        receipt_id=final_receipt_id,
        request_id=request_id,
        status="noop",
        original_receipt_id=first_id,
        ts=resolved_ts,
    )


def confirm_receipt(
    pending: UndoReceipt,
    decision: str,
    *,
    receipt_id: Optional[str] = None,
    ts: Optional[str] = None,
) -> UndoReceipt:
    """锚点/契约确认状态机：append-only 新 receipt，不原地更新 pending。

    ``decision ∈ {accept, reject}``。
    """
    if decision not in ("accept", "reject"):
        raise ReceiptError(f"非法 decision: {decision!r}")
    if not isinstance(pending, UndoReceipt):
        raise ReceiptError("pending 必须是 UndoReceipt")
    if pending.cognitive.get("confirmation") != "pending":
        raise ReceiptError("仅 pending receipt 可确认/拒绝")
    resolved_ts = ts or DETERMINISTIC_TS
    confirmation = "confirmed" if decision == "accept" else "rejected"
    cognitive = dict(pending.cognitive)
    cognitive["confirmation"] = confirmation

    if pending.verdict == "undecidable":
        verdict = "undecidable"
    elif decision == "reject":
        verdict = "partial"
    else:
        verdict = _compute_verdict(
            target_coverage=pending.target["coverage"],
            conflict=pending.conflict,
            skipped=pending.skipped,
            residuals=pending.residuals,
            undecidable=pending.undecidable,
            session_status=pending.legs["session"]["status"],
            artifact_status=pending.legs["artifact"]["status"],
            confirmation=confirmation,
            cancelled=bool(pending.cancelled),
            execution_partial=_has_partial_evidence(pending),
        )

    final_receipt_id = receipt_id or "rcpt_" + _sha(
        {
            "pending": pending.receipt_id,
            "decision": decision,
            "ts": resolved_ts,
        }
    )[:24]
    return pending.copy_with(
        receipt_id=final_receipt_id,
        status="confirmed",
        confirmation_of=pending.receipt_id,
        original_receipt_id=pending.receipt_id,
        cognitive=cognitive,
        verdict=verdict,
        ts=resolved_ts,
    )


def apply_recovery_result(
    plan: RecoveryPlan,
    execution_result: Union[ExecutionResult, Mapping[str, Any]],
    *,
    receipt_id: Optional[str] = None,
    request_id: Optional[str] = None,
    rto_ms: Optional[int] = None,
    sa: Optional[float] = None,
    ts: Optional[str] = None,
) -> RecoveryReceipt:
    """把 RecoveryPlan + 执行结果编译为 ``RecoveryReceipt``（系统面）。"""

    if not isinstance(plan, RecoveryPlan):
        raise ReceiptError("plan 必须是 RecoveryPlan")
    raw = execution_result if isinstance(execution_result, MappingABC) else {}
    result = _coerce_result(execution_result)
    resolved_ts = ts or result.ts or DETERMINISTIC_TS
    if not isinstance(resolved_ts, str) or not resolved_ts.strip():
        raise ReceiptError("ts 必须是非空字符串")

    required = tuple(dict.fromkeys((*plan.reversible, *plan.dependencies)))
    applied = _aggregate((result.session.applied, result.artifact.applied))
    conflict = tuple(list(result.session.conflict) + list(result.artifact.conflict))
    skipped = tuple(list(result.session.skipped) + list(result.artifact.skipped))
    residuals = _dedupe_residuals(
        tuple(result.residuals) + _missing_applied_residuals(required, applied)
    )
    undecidable = tuple(
        sorted(set(result.undecidable) | set(plan.meta.get("undecidable") or ()))
    )
    _check_residuals(residuals, Disposition.IN_SCOPE_UNRESOLVED.value, "residuals")

    target_coverage = str(plan.target.get("coverage"))
    execution_status = str(result.status)
    cancelled = bool(result.cancelled) or execution_status in ("partial", "cancelled")
    if target_coverage == "undecidable" or undecidable:
        coverage = "undecidable"
        verdict = "undecidable"
    elif cancelled:
        coverage = "partial"
        verdict = "partial"
    elif (
        not conflict
        and not skipped
        and not residuals
        and target_coverage == "complete"
        and result.session.status == "ok"
        and result.artifact.status == "ok"
    ):
        coverage = "complete"
        verdict = "complete"
    else:
        coverage = "partial"
        verdict = "partial"

    quarantine = {
        "applied": bool(plan.recovery.get("quarantine", False)),
        "branch_id": str(raw.get("quarantine_branch") or plan.mode),
        "checkpoints": list(raw.get("quarantine_checkpoints") or ()),
    }
    resolved_rto = rto_ms
    if resolved_rto is None and raw.get("rto_ms") is not None:
        resolved_rto = int(raw["rto_ms"])
    resolved_sa = sa
    if resolved_sa is None and raw.get("sa") is not None:
        resolved_sa = float(raw["sa"])
    final_receipt_id = receipt_id or "rec_" + _sha(
        {
            "recovery_key": plan.meta.get("recovery_key", ""),
            "status": result.status,
            "ts": resolved_ts,
            "verdict": verdict,
        }
    )[:24]

    return RecoveryReceipt(
        v=RECOVERY_RECEIPT_VERSION,
        receipt_id=final_receipt_id,
        request_id=request_id or plan.request_id,
        request_intent_key=str(plan.meta.get("request_intent_key", "")),
        recovery_key=str(plan.meta.get("recovery_key", "")),
        session_id=plan.session_id,
        target={
            "seq": plan.target["seq"],
            "root": plan.target["root"],
            "coverage": plan.target["coverage"],
        },
        applied=applied,
        conflict=conflict,
        skipped=skipped,
        coverage=coverage,
        quarantine=quarantine,
        rto_ms=resolved_rto,
        sa=resolved_sa,
        verdict=verdict,
        status="noop" if result.status == "noop" else "applied",
        ts=resolved_ts,
        cancelled=cancelled,
        preempted=bool(result.preempted),
    )
