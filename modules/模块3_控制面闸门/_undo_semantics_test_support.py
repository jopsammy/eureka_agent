# -*- coding: utf-8 -*-
"""URSL P2a-1 测试夹具（非生产代码；不参与 pytest 收集）。"""

from __future__ import annotations

import os
import sys
from typing import Any, Mapping, Optional

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
if _PACKAGE_ROOT not in sys.path:
    sys.path.insert(0, _PACKAGE_ROOT)

from 模块3_控制面闸门.undo_semantics import (  # noqa: E402
    BlockedOutcome,
    ExecutionResult,
    LegOutcome,
    Residual,
    UndoIntent,
    UndoPlan,
    UndoReceipt,
    apply_plan_result,
    compile_intent,
)

TS = "2026-11-05T00:00:00+00:00"


def cp(
    seq: int,
    root: str,
    *,
    coverage: str = "complete",
    covered: Optional[list[str]] = None,
    branch_id: str = "main",
    parents: tuple[str, ...] = (),
) -> dict[str, Any]:
    return {
        "seq": seq,
        "root": root,
        "branch_id": branch_id,
        "parents": list(parents),
        "coverage": coverage,
        "covered": covered,
    }


def change(
    seq: int,
    root: str,
    object_ref: str,
    *,
    capability: str = "part.update",
    leg: str = "session",
    effect: str = "reversible",
    residual_kind: str = "EXT",
    description: str = "",
    action_id: Optional[str] = None,
    turn_id: Optional[str] = None,
    branch_id: str = "main",
    before_image: Optional[str] = None,
    post_image: Optional[str] = None,
    lower_bound_seq: Optional[int] = None,
    tombstone: bool = False,
    compensable: bool = False,
    proposed_compensation: Optional[Mapping[str, Any]] = None,
    decision_refs: Optional[list[str]] = None,
    anchor_refs: Optional[list[str]] = None,
    contract_refs: Optional[list[str]] = None,
) -> dict[str, Any]:
    return {
        "seq": seq,
        "root": root,
        "object_ref": object_ref,
        "branch_id": branch_id,
        "effect": effect,
        "residual_kind": residual_kind,
        "description": description,
        "compensable": compensable,
        "proposed_compensation": proposed_compensation,
        "capability": capability,
        "leg": leg,
        "before_image": before_image,
        "post_image": post_image,
        "action_id": action_id,
        "turn_id": turn_id,
        "lower_bound_seq": lower_bound_seq,
        "tombstone": tombstone,
        "decision_refs": list(decision_refs or []),
        "anchor_refs": list(anchor_refs or []),
        "contract_refs": list(contract_refs or []),
    }


def turn(turn_id: str, start_seq: int, end_seq: int, checkpoint_seq: Optional[int] = None) -> dict[str, Any]:
    return {
        "turn_id": turn_id,
        "start_seq": start_seq,
        "end_seq": end_seq,
        "checkpoint_seq": checkpoint_seq,
    }


def view(
    *,
    head_seq: int = 20,
    head_root: str = "h20",
    head_branch: str = "main",
    checkpoints: Optional[list[Mapping[str, Any]]] = None,
    changes: Optional[list[Mapping[str, Any]]] = None,
    objects: Optional[Mapping[str, Any]] = None,
    turns: Optional[list[Mapping[str, Any]]] = None,
    last_completed_turn: Optional[str] = None,
    receipts: Optional[Mapping[str, Any]] = None,
) -> dict[str, Any]:
    return {
        "head": {"seq": head_seq, "root": head_root, "branch_id": head_branch},
        "checkpoints": list(checkpoints or []),
        "changes": list(changes or []),
        "objects": dict(objects or {}),
        "turns": list(turns or []),
        "last_completed_turn": last_completed_turn,
        "receipts": dict(receipts or {}),
    }


def intent(
    *,
    kind: str = "action",
    scope_kind: str = "action",
    ref: Any = "act1",
    paths: Optional[list[str]] = None,
    actor: str = "human",
    session_id: str = "ses_1",
    request_id: str = "req_1",
    policy: Optional[Mapping[str, Any]] = None,
) -> UndoIntent:
    base_policy = {"version": "p1", "confirmation": "none"}
    if policy:
        base_policy.update(dict(policy))
    return UndoIntent(
        v="eureka.undo.intent/1",
        request_id=request_id,
        actor=actor,
        session_id=session_id,
        kind=kind,
        scope={"kind": scope_kind, "ref": ref, "paths": paths},
        policy=base_policy,
    )


def compile_plan(
    intent_obj: UndoIntent,
    view_obj: Mapping[str, Any],
    *,
    capability_matrix: Optional[Mapping[str, Any]] = None,
):
    return compile_intent(
        intent_obj,
        capability_matrix=capability_matrix,
        checkpoint_view=view_obj,
        ts=TS,
    )


def receipt(
    plan: UndoPlan,
    *,
    session_applied: tuple[str, ...] = (),
    artifact_applied: tuple[str, ...] = (),
    session_status: str = "ok",
    artifact_status: str = "ok",
    session_conflict: tuple[Mapping[str, Any], ...] = (),
    session_skipped: tuple[Mapping[str, Any], ...] = (),
    artifact_conflict: tuple[Mapping[str, Any], ...] = (),
    artifact_skipped: tuple[Mapping[str, Any], ...] = (),
    residuals: tuple[Residual, ...] = (),
    out_of_scope: Optional[tuple[Residual, ...]] = None,
    undecidable: tuple[str, ...] = (),
    verify_passed: bool = True,
    cognitive: Optional[Mapping[str, Any]] = None,
    new_ref: Optional[Mapping[str, Any]] = None,
    redo_ref: Optional[Mapping[str, Any]] = None,
    status: str = "applied",
    cancelled: bool = False,
    preempted: bool = False,
    coverage: Optional[str] = None,
) -> UndoReceipt:
    result = ExecutionResult(
        session=LegOutcome(
            applied=session_applied,
            conflict=session_conflict,
            skipped=session_skipped,
            status=session_status,
        ),
        artifact=LegOutcome(
            applied=artifact_applied,
            conflict=artifact_conflict,
            skipped=artifact_skipped,
            status=artifact_status,
        ),
        residuals=residuals,
        out_of_scope=out_of_scope,
        undecidable=undecidable,
        verify_passed=verify_passed,
        new_ref=new_ref,
        redo_ref=redo_ref,
        cognitive=cognitive,
        status=status,
        ts="2026-11-05T00:00:01+00:00",
        cancelled=cancelled,
        preempted=preempted,
        coverage=coverage,
    )
    return apply_plan_result(plan, result, ts="2026-11-05T00:00:01+00:00")


def assert_blocked(case, result, reason: str) -> BlockedOutcome:
    case.assertIsInstance(result, BlockedOutcome)
    case.assertEqual(result.reason, reason)
    return result
