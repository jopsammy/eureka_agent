# -*- coding: utf-8 -*-
"""URSL P2c bridge routing kernel (``/api/session/:sid/undo|recovery``).

Boundary
    This module is the **bridge-side composition root**.  It turns the
    ``UndoIntent`` / ``RecoveryIntent`` posted by the renderer into a compiled
    plan, executes the plan through an injected ``PlanTransport`` / executor and
    compiles the receipt back.  It owns **no** semantics:

    - compilation and receipt verdicts stay in :mod:`undo_semantics.compiler` /
      :mod:`undo_semantics.receipt` (single owner);
    - rollback stays in F38 ``cui.control`` (single owner);
    - the transport only moves envelopes (V-URSL-3 C hybrid).

    The route strings below are the exact paths the P2c renderer calls
    (``useMessageOperations.ts``): ``POST /api/session/<sid>/undo`` and
    ``POST /api/session/<sid>/recovery``.  Registering them in
    ``u0_http_bridge`` is a thin consumer patch owned by the f28 WP2 surface;
    this kernel is what that patch calls.
"""

from __future__ import annotations

import re
import uuid
from typing import Any, Callable, Mapping, Optional, Tuple, Union

from .compiler import DETERMINISTIC_TS, compile_intent, compile_recovery
from .dto import (
    BlockedOutcome,
    CheckpointView,
    RecoveryIntent,
    RecoveryReceipt,
    UndoIntent,
    UndoReceipt,
)
from .receipt import apply_plan_result, apply_recovery_result
from .state import ReceiptIndex, ReceiptLike

BRIDGE_UNDO_PATH = "/api/session/{session_id}/undo"
BRIDGE_RECOVERY_PATH = "/api/session/{session_id}/recovery"
BRIDGE_ACTION_UNDO = "undo"
BRIDGE_ACTION_RECOVERY = "recovery"

#: ``(action, template)`` pairs; the parser is the single bridge contract.
BRIDGE_ROUTES: Tuple[Tuple[str, str], ...] = (
    (BRIDGE_ACTION_UNDO, BRIDGE_UNDO_PATH),
    (BRIDGE_ACTION_RECOVERY, BRIDGE_RECOVERY_PATH),
)

_ROUTE_RE = re.compile(
    r"^/api/session/(?P<session>[^/]+)/(?P<action>undo|recovery)$"
)


class BridgeRouteError(ValueError):
    """Unknown path / method / malformed session id."""


def parse_bridge_path(method: str, path: str) -> Tuple[str, str]:
    """Return ``(action, session_id)`` for a bridge request.

    Only ``POST`` is accepted; anything else is a routing error (405/404 at the
    HTTP layer).  Query strings are ignored.
    """

    if not isinstance(method, str) or method.upper() != "POST":
        raise BridgeRouteError(f"unsupported method: {method!r}")
    if not isinstance(path, str):
        raise BridgeRouteError(f"invalid path: {path!r}")
    clean = path.split("?", 1)[0].rstrip("/") or "/"
    match = _ROUTE_RE.match(clean)
    if match is None:
        raise BridgeRouteError(f"unknown bridge path: {path!r}")
    session_id = match.group("session")
    if not session_id:
        raise BridgeRouteError("session_id 不得为空")
    return match.group("action"), session_id


def bridge_path_for(action: str, session_id: str) -> str:
    """Inverse of :func:`parse_bridge_path` (single source for the templates)."""

    if action == BRIDGE_ACTION_UNDO:
        return BRIDGE_UNDO_PATH.format(session_id=session_id)
    if action == BRIDGE_ACTION_RECOVERY:
        return BRIDGE_RECOVERY_PATH.format(session_id=session_id)
    raise BridgeRouteError(f"unknown bridge action: {action!r}")


Executor = Callable[[Mapping[str, Any]], Mapping[str, Any]]
ViewProvider = Callable[[str], Union[CheckpointView, Mapping[str, Any]]]
Clock = Callable[[], str]
IdFactory = Callable[[str], str]


def _failed_execution(exc: BaseException) -> dict[str, Any]:
    """Failure isolation: an executor crash becomes an honest ``partial``.

    Neither leg is reported as ``ok`` and the exception is recorded as an
    ``IN_SCOPE_UNRESOLVED`` residual, so the receipt can never be ``complete``.
    """

    detail = f"{type(exc).__name__}: {exc}"
    failed_leg = {
        "applied": [],
        "conflict": [],
        "skipped": [],
        "status": "failed",
    }
    return {
        "status": "partial",
        "legs": {"session": dict(failed_leg), "artifact": dict(failed_leg)},
        "residuals": [
            {
                "kind": "OBS",
                "disposition": "IN_SCOPE_UNRESOLVED",
                "ref": "executor",
                "description": f"executor failure: {detail}",
                "compensable": False,
                "proposed_compensation": None,
            }
        ],
        "verify_passed": False,
    }


class UrsLBridgeRouter:
    """Route ``undo`` / ``recovery`` intents through compile -> execute -> receipt."""

    def __init__(
        self,
        *,
        executor: Executor,
        view_provider: Optional[ViewProvider] = None,
        checkpoint_view: Optional[Union[CheckpointView, Mapping[str, Any]]] = None,
        capability_matrix: Optional[Mapping[str, Any]] = None,
        receipt_index: Optional[ReceiptIndex] = None,
        clock: Optional[Clock] = None,
        id_factory: Optional[IdFactory] = None,
        dependency_view: Optional[Any] = None,
        safe_oracle: Optional[Any] = None,
    ) -> None:
        if not callable(executor):
            raise BridgeRouteError("executor 必须可调用")
        if view_provider is None and checkpoint_view is None:
            raise BridgeRouteError("必须提供 view_provider 或 checkpoint_view")
        self._executor = executor
        self._view_provider = view_provider
        self._checkpoint_view = checkpoint_view
        self._capability_matrix = capability_matrix
        self._index = receipt_index if receipt_index is not None else ReceiptIndex()
        self._clock = clock or (lambda: DETERMINISTIC_TS)
        self._id_factory = id_factory or (lambda prefix: f"{prefix}_{uuid.uuid4().hex}")
        self._dependency_view = dependency_view
        self._safe_oracle = safe_oracle

    @property
    def receipt_index(self) -> ReceiptIndex:
        return self._index

    # -- routing ---------------------------------------------------------

    def handle(
        self, method: str, path: str, body: Any
    ) -> Tuple[int, Mapping[str, Any]]:
        """Handle one bridge request; never raises a product exception."""

        try:
            action, session_id = parse_bridge_path(method, path)
        except BridgeRouteError as exc:
            return 404, {"error": str(exc)}

        if not isinstance(body, Mapping):
            return 400, {"error": "request body 必须是 JSON 对象"}
        if str(body.get("session_id") or "") not in ("", session_id):
            return 400, {
                "error": "intent.session_id 与路径 session_id 不一致",
                "path_session_id": session_id,
                "intent_session_id": body.get("session_id"),
            }

        try:
            if action == BRIDGE_ACTION_UNDO:
                return 200, self.undo(session_id, body)
            return 200, self.recovery(session_id, body)
        except (ValueError, TypeError) as exc:
            # Malformed envelope / illegal intent: honest 400, never a fake
            # receipt and never a stack trace leaked upstream.
            return 400, {"error": f"{type(exc).__name__}: {exc}"}

    # -- undo ------------------------------------------------------------

    def undo(self, session_id: str, intent_mapping: Mapping[str, Any]) -> dict[str, Any]:
        intent = UndoIntent.from_mapping(intent_mapping)
        view = self._view(session_id)
        plan = compile_intent(
            intent,
            capability_matrix=self._capability_matrix,
            checkpoint_view=view,
            ts=self._clock(),
        )
        if isinstance(plan, BlockedOutcome):
            return plan.to_dict()

        request_key = str(plan.request_intent_key or "")
        first = self._index.lookup(request_key) if request_key else None
        if first is not None:
            noop = self._index.noop_for(
                request_key,
                request_id=intent.request_id,
                receipt_id=self._id_factory("rcpt"),
                ts=self._clock(),
            )
            self._index.record(noop)
            return self._as_dict(noop)

        receipt_id = self._id_factory("rcpt")
        request = plan.to_execution_request(receipt_id=receipt_id)
        result = self._execute(request)
        receipt = apply_plan_result(
            plan, result, receipt_id=receipt_id, ts=str(result.get("ts") or self._clock())
        )
        self._index.record(receipt)
        return receipt.to_dict()

    # -- recovery --------------------------------------------------------

    def recovery(
        self, session_id: str, intent_mapping: Mapping[str, Any]
    ) -> dict[str, Any]:
        intent = RecoveryIntent.from_mapping(intent_mapping)
        view = self._view(session_id)
        plan = compile_recovery(
            intent,
            capability_matrix=self._capability_matrix,
            checkpoint_view=view,
            dependency_view=self._dependency_view,
            safe_oracle=self._safe_oracle,
            ts=self._clock(),
        )
        if isinstance(plan, BlockedOutcome):
            return plan.to_dict()

        request_key = str(plan.request_intent_key or "")
        first = self._index.lookup(request_key) if request_key else None
        if first is not None:
            noop = self._index.noop_for(
                request_key,
                request_id=intent.request_id,
                receipt_id=self._id_factory("rec"),
                ts=self._clock(),
            )
            self._index.record(noop)
            return self._as_dict(noop)

        receipt_id = self._id_factory("rec")
        request = plan.to_execution_request(receipt_id=receipt_id)
        result = self._execute(request)
        receipt = apply_recovery_result(
            plan, result, receipt_id=receipt_id, ts=str(result.get("ts") or self._clock())
        )
        self._index.record(receipt)
        return receipt.to_dict()

    # -- helpers ---------------------------------------------------------

    def _view(self, session_id: str) -> Union[CheckpointView, Mapping[str, Any]]:
        if self._view_provider is not None:
            view = self._view_provider(session_id)
        else:
            view = self._checkpoint_view
        if view is None:
            raise BridgeRouteError(f"session {session_id} 缺少 checkpoint view")
        return view

    def _execute(self, request: Mapping[str, Any]) -> Mapping[str, Any]:
        try:
            result = self._executor(request)
        except Exception as exc:  # noqa: BLE001 - failure isolation at the boundary
            return _failed_execution(exc)
        if not isinstance(result, Mapping):
            return _failed_execution(
                TypeError(f"executor returned {type(result).__name__}, not Mapping")
            )
        return result

    @staticmethod
    def _as_dict(receipt: ReceiptLike) -> dict[str, Any]:
        return receipt.to_dict()


__all__ = [
    "BRIDGE_ACTION_RECOVERY",
    "BRIDGE_ACTION_UNDO",
    "BRIDGE_RECOVERY_PATH",
    "BRIDGE_ROUTES",
    "BRIDGE_UNDO_PATH",
    "BridgeRouteError",
    "UrsLBridgeRouter",
    "bridge_path_for",
    "parse_bridge_path",
]
