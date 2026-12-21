# -*- coding: utf-8 -*-
"""URSL undo/recovery execution state machine + append-only receipt index.

Boundary
    Pure in-memory helpers.  This module **does not** recompute verdicts
    (single owner = :mod:`undo_semantics.receipt`) and **does not** execute any
    rollback (single owner = F38 ``cui.control``).  It owns exactly three
    responsibilities:

    1. derive the observable :class:`OperationState` of an ``UndoReceipt`` /
       ``RecoveryReceipt`` / ``BlockedOutcome``;
    2. enforce the legal terminal-state transitions
       (``pending -> confirmed`` / ``pending -> rejected``;
       ``applied -> noop``) and reject every other transition;
    3. keep an **append-only** idempotency index keyed by
       ``request_intent_key`` plus ``undo_key`` / ``recovery_key`` so a repeated
       intent returns the first receipt as ``noop`` without a second side
       effect.

Failure isolation
    ``record`` never overwrites an existing ``receipt_id`` and never lets a
    second *applied* execution reuse the same ``request_intent_key`` or
    ``undo_key``.  A duplicate is reported as :class:`IdempotencyViolation`
    instead of silently corrupting the ledger.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from enum import Enum
from typing import Any, Dict, Mapping, Optional, Union

from .dto import BlockedOutcome, RecoveryReceipt, UndoReceipt
from .receipt import build_noop_receipt, confirm_receipt

ReceiptLike = Union[UndoReceipt, RecoveryReceipt]


class StateError(ValueError):
    """Illegal state-machine operation."""


class TransitionError(StateError):
    """A receipt transition is not allowed by the state machine."""


class IdempotencyViolation(StateError):
    """A second side effect / overwrite was attempted for the same identity."""


class OperationState(str, Enum):
    BLOCKED = "blocked"
    APPLIED = "applied"
    PENDING = "pending"
    NOOP = "noop"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    FAILED = "failed"


#: Explicit action-driven transitions.  Everything absent is rejected.
ALLOWED_TRANSITIONS: Mapping[OperationState, frozenset[OperationState]] = {
    OperationState.APPLIED: frozenset({OperationState.NOOP}),
    OperationState.PENDING: frozenset(
        {OperationState.CONFIRMED, OperationState.REJECTED}
    ),
}

#: States from which no further receipt transition may append.
TERMINAL_STATES: frozenset[OperationState] = frozenset(
    {
        OperationState.BLOCKED,
        OperationState.NOOP,
        OperationState.CONFIRMED,
        OperationState.REJECTED,
        OperationState.CANCELLED,
        OperationState.FAILED,
    }
)


def _cognitive(value: Any) -> Mapping[str, Any]:
    cognitive = getattr(value, "cognitive", None)
    return cognitive if isinstance(cognitive, Mapping) else {}


def state_of(value: Union[ReceiptLike, BlockedOutcome]) -> OperationState:
    """Derive the observable state without recomputing any verdict."""

    if isinstance(value, BlockedOutcome):
        return OperationState.BLOCKED
    status = str(getattr(value, "status", "") or "")
    if status == "noop":
        return OperationState.NOOP
    if status == "confirmed":
        confirmation = _cognitive(value).get("confirmation")
        return (
            OperationState.CONFIRMED
            if confirmation == "confirmed"
            else OperationState.REJECTED
        )
    if status == "failed":
        return OperationState.FAILED
    if bool(getattr(value, "cancelled", False)):
        return OperationState.CANCELLED
    if _cognitive(value).get("confirmation") == "pending":
        return OperationState.PENDING
    return OperationState.APPLIED


def assert_transition(before: OperationState, after: OperationState) -> None:
    """Raise :class:`TransitionError` unless ``before -> after`` is legal."""

    allowed = ALLOWED_TRANSITIONS.get(before, frozenset())
    if after not in allowed:
        raise TransitionError(
            f"illegal receipt transition: {before.value} -> {after.value}"
        )


def _sha(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _undo_key_of(receipt: ReceiptLike) -> Optional[str]:
    undo_key = getattr(receipt, "undo_key", None)
    if isinstance(undo_key, str) and undo_key:
        return undo_key
    recovery_key = getattr(receipt, "recovery_key", None)
    if isinstance(recovery_key, str) and recovery_key:
        return recovery_key
    return None


class ReceiptIndex:
    """Append-only receipt index for idempotency and confirmation state.

    The index intentionally stores the **first applied** receipt per
    ``request_intent_key``.  Later ``confirmed`` / ``noop`` receipts are stored
    by ``receipt_id`` but never replace that anchor, matching spec §4.5.
    """

    def __init__(self) -> None:
        self._by_request: Dict[str, ReceiptLike] = {}
        self._by_receipt: Dict[str, ReceiptLike] = {}
        self._by_undo: Dict[str, str] = {}
        self._pending: Dict[str, ReceiptLike] = {}
        #: pending receipt_id -> the confirmed/rejected receipt that resolved it.
        self._resolved: Dict[str, str] = {}

    def __len__(self) -> int:
        return len(self._by_receipt)

    def record(self, receipt: ReceiptLike) -> ReceiptLike:
        """Append one receipt, enforcing identity uniqueness."""

        receipt_id = str(getattr(receipt, "receipt_id", "") or "")
        if not receipt_id:
            raise StateError("receipt.receipt_id 不得为空")
        if receipt_id in self._by_receipt:
            raise IdempotencyViolation(
                f"append-only 索引不得覆盖既有 receipt_id: {receipt_id}"
            )

        status = str(getattr(receipt, "status", "") or "")
        request_key = str(getattr(receipt, "request_intent_key", "") or "")
        undo_key = _undo_key_of(receipt)

        if status == "applied":
            prior = self._by_request.get(request_key)
            if prior is not None and prior.receipt_id != receipt_id:
                raise IdempotencyViolation(
                    "同一 request_intent_key 不得产生第二次 applied 副作用: "
                    f"{request_key}"
                )
            if undo_key:
                prior_id = self._by_undo.get(undo_key)
                if prior_id is not None and prior_id != receipt_id:
                    raise IdempotencyViolation(
                        f"同一 undo_key 不得产生第二次 applied 副作用: {undo_key}"
                    )
                self._by_undo[undo_key] = receipt_id
            if request_key:
                self._by_request[request_key] = receipt

        self._by_receipt[receipt_id] = receipt
        state = state_of(receipt)
        if state is OperationState.PENDING:
            self._pending[receipt_id] = receipt
        elif state in (OperationState.CONFIRMED, OperationState.REJECTED):
            anchor = str(getattr(receipt, "confirmation_of", "") or "")
            if anchor:
                self._resolved[anchor] = receipt_id
            self._pending.pop(anchor, None)
        return receipt

    def lookup(self, request_intent_key: str) -> Optional[ReceiptLike]:
        return self._by_request.get(str(request_intent_key or ""))

    def receipt(self, receipt_id: str) -> Optional[ReceiptLike]:
        return self._by_receipt.get(str(receipt_id or ""))

    def pending(self, receipt_id: str) -> Optional[ReceiptLike]:
        return self._pending.get(str(receipt_id or ""))

    def noop_for(
        self,
        request_intent_key: str,
        *,
        request_id: str,
        receipt_id: Optional[str] = None,
        ts: Optional[str] = None,
    ) -> ReceiptLike:
        """Return a ``noop`` copy of the first applied receipt (no side effect)."""

        first = self.lookup(request_intent_key)
        if first is None:
            raise StateError(
                f"未找到 request_intent_key 的首次 receipt: {request_intent_key}"
            )
        if isinstance(first, UndoReceipt):
            noop = build_noop_receipt(
                first, request_id=request_id, receipt_id=receipt_id, ts=ts
            )
        else:
            resolved_ts = ts or str(getattr(first, "ts", "") or "")
            resolved_id = receipt_id or "rec_" + _sha(
                {
                    "original": first.receipt_id,
                    "request_id": request_id,
                    "ts": resolved_ts,
                    "noop": True,
                }
            )[:24]
            noop = dataclasses.replace(
                first,
                receipt_id=resolved_id,
                request_id=request_id,
                status="noop",
                ts=resolved_ts,
            )
        assert_transition(state_of(first), state_of(noop))
        return noop

    def confirm(
        self,
        receipt_id: str,
        decision: str,
        *,
        receipt_id_out: Optional[str] = None,
        ts: Optional[str] = None,
    ) -> UndoReceipt:
        """Append a ``confirmed`` / ``rejected`` receipt for a pending receipt.

        The original pending receipt is never mutated (UM-6 append-only).
        """

        pending = self.receipt(receipt_id)
        if pending is None:
            raise StateError(f"receipt_id 不存在: {receipt_id}")
        if receipt_id in self._resolved:
            raise TransitionError(
                f"pending receipt 已被 {self._resolved[receipt_id]} 解决，不得重复确认"
            )
        if not isinstance(pending, UndoReceipt):
            raise StateError("只有 UndoReceipt 支持 pending 确认")
        if state_of(pending) is not OperationState.PENDING:
            raise TransitionError(
                f"只能确认 pending receipt；当前状态 = {state_of(pending).value}"
            )
        confirmed = confirm_receipt(
            pending, decision, receipt_id=receipt_id_out, ts=ts
        )
        assert_transition(state_of(pending), state_of(confirmed))
        self.record(confirmed)
        return confirmed


__all__ = [
    "ALLOWED_TRANSITIONS",
    "IdempotencyViolation",
    "OperationState",
    "ReceiptIndex",
    "ReceiptLike",
    "StateError",
    "TERMINAL_STATES",
    "TransitionError",
    "assert_transition",
    "state_of",
]
