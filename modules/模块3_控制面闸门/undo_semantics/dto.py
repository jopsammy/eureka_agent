# -*- coding: utf-8 -*-
"""URSL 语义对象（设计级 DTO；纯值对象，无 IO）。

定位
    `spec.md §四` 的代码投影。七个语义 DTO 只在此定义一次；其余模块只消费，
    不另立第二定义。

边界
    - 不 import ``cui.core`` / ``cui.adapters``（UM-1 / UM-3 / UM-4）。
    - 不做存储、哈希、回滚；只承载字段与结构校验。
    - 视图对象（``CheckpointNode`` / ``ChangeRecord`` / ``CheckpointView``）是
      编译器输入适配层，不是 URSL 对外语义契约。
"""

from __future__ import annotations

from collections.abc import Mapping as MappingABC
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import Any, Mapping, Optional, Tuple


INTENT_VERSION = "eureka.undo.intent/1"
PLAN_VERSION = "eureka.undo.plan/1"
RECEIPT_VERSION = "eureka.undo.receipt/1"
BLOCKED_VERSION = "eureka.undo.blocked/1"
RESTORE_INTENT_VERSION = "eureka.restore.intent/1"
RESTORE_RECEIPT_VERSION = "eureka.restore.receipt/1"
RECOVERY_INTENT_VERSION = "eureka.recovery.intent/1"
RECOVERY_PLAN_VERSION = "eureka.recovery.plan/1"
RECOVERY_RECEIPT_VERSION = "eureka.recovery.receipt/1"
EXECUTION_REQUEST_VERSION = "cui.undo.request/1"
UNDO_ENVELOPE_VERSION = "cui.undo/1.0.0"

SEMANTIC_VERSION = "1.0.0"


class UndoKind(str, Enum):
    ACTION = "action"
    COGNITIVE = "cognitive"
    REDO = "redo"
    SPARSE = "sparse"
    TERMINAL = "terminal"


class ScopeKind(str, Enum):
    ACTION = "action"
    TURN = "turn"
    CHECKPOINT = "checkpoint"
    SELECTION = "selection"


class Actor(str, Enum):
    HUMAN = "human"
    AGENT = "agent"
    SYSTEM = "system"


class Mode(str, Enum):
    IN_PLACE = "in_place"
    BRANCH = "branch"


class Coverage(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNDECIDABLE = "undecidable"


class Verdict(str, Enum):
    COMPLETE = "complete"
    PARTIAL = "partial"
    UNDECIDABLE = "undecidable"


class LegStatus(str, Enum):
    OK = "ok"
    PARTIAL = "partial"
    FAILED = "failed"


class ReceiptStatus(str, Enum):
    APPLIED = "applied"
    NOOP = "noop"
    CONFIRMED = "confirmed"


class CognitiveConfirmation(str, Enum):
    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    CONFIRMED = "confirmed"
    REJECTED = "rejected"


class ResidualKind(str, Enum):
    EXT = "EXT"
    COG = "COG"
    OBS = "OBS"
    COST = "COST"
    AUDIT = "AUDIT"


class Disposition(str, Enum):
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    IN_SCOPE_UNRESOLVED = "IN_SCOPE_UNRESOLVED"


class BlockedReason(str, Enum):
    NO_SAFE_CHECKPOINT = "no_safe_checkpoint"
    NO_SCOPE_DOMINANCE = "no_scope_dominance"
    AMBIGUOUS_TARGET = "ambiguous_target"
    INVALID_CONFIRMATION = "invalid_confirmation"
    NO_SELECTION_PATHS = "no_selection_paths"
    NO_PREVIOUS_TURN = "no_previous_turn"
    NO_ACTION_TARGET = "no_action_target"
    RECEIPT_NOT_FOUND = "receipt_not_found"
    NO_REDO_TARGET = "no_redo_target"
    CROSS_BRANCH_REQUIRES_BRANCH = "cross_branch_requires_branch"
    NO_CAPABILITY = "no_capability"
    CAPABILITY_USED = "capability_used"
    CONTROL_VERSION_UNSUPPORTED = "control_version_unsupported"
    RECOVERY_IN_PROGRESS = "recovery_in_progress"
    WRITE_LOCKED = "write_locked"


RECOVERY_REASONS = ("health", "invariant", "incident", "operator")
RECOVERY_AUTHORITIES = ("guard", "operator", "agent", "human")
RECOVERY_QUARANTINE_LEVELS = ("none", "branch", "full")

# Nesting is closed: the schema uses additionalProperties:false, so the DTO must
# reject unknown nested keys instead of silently carrying them.
SCOPE_KEYS = frozenset({"kind", "ref", "paths"})
UNDO_POLICY_KEYS = frozenset(
    {"version", "mode", "allow_partial", "confirmation", "max_latency_ms", "priority"}
)
RECOVERY_POLICY_KEYS = frozenset(
    {"version", "allow_partial", "max_latency_ms", "rto_target_ms"}
)
RESTORE_POLICY_KEYS = frozenset({"allow_partial", "max_latency_ms"})


UNDO_KINDS = tuple(k.value for k in UndoKind)
SCOPE_KINDS = tuple(k.value for k in ScopeKind)
ACTORS = tuple(k.value for k in Actor)
MODES = tuple(k.value for k in Mode)
COVERAGES = tuple(k.value for k in Coverage)
VERDICTS = tuple(k.value for k in Verdict)
LEG_STATUSES = tuple(k.value for k in LegStatus)
RECEIPT_STATUSES = tuple(k.value for k in ReceiptStatus)
COGNITIVE_CONFIRMATIONS = tuple(k.value for k in CognitiveConfirmation)
RESIDUAL_KINDS = tuple(k.value for k in ResidualKind)
DISPOSITIONS = tuple(k.value for k in Disposition)
BLOCKED_REASONS = tuple(k.value for k in BlockedReason)
LEG_NAMES = ("session", "artifact")


def _require_text(name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} 必须是非空字符串，实际 {value!r}")
    return value


def _require_sequence(name: str, value: Any) -> Tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str) or not isinstance(value, (list, tuple)):
        raise ValueError(f"{name} 必须是字符串列表")
    return tuple(_require_text(f"{name}[]", item) for item in value)


def _mapping(value: Any) -> Mapping[str, Any]:
    if isinstance(value, MappingABC):
        return value
    raise ValueError(f"期望 Mapping，实际 {type(value).__name__}")


@dataclass(frozen=True)
class Residual:
    kind: str
    disposition: str
    ref: str
    description: str
    compensable: bool
    proposed_compensation: Optional[Mapping[str, Any]] = None

    def __post_init__(self) -> None:
        if self.kind not in RESIDUAL_KINDS:
            raise ValueError(f"非法 Residual.kind: {self.kind!r}")
        if self.disposition not in DISPOSITIONS:
            raise ValueError(f"非法 Residual.disposition: {self.disposition!r}")
        _require_text("Residual.ref", self.ref)
        _require_text("Residual.description", self.description)
        if not isinstance(self.compensable, bool):
            raise ValueError("Residual.compensable 必须是 bool")
        if self.proposed_compensation is not None:
            if not self.compensable:
                raise ValueError("proposed_compensation 仅在 compensable=true 时允许")
            _mapping(self.proposed_compensation)
        if self.kind == ResidualKind.AUDIT.value and self.disposition != Disposition.OUT_OF_SCOPE.value:
            raise ValueError("AUDIT 只能 disposition=OUT_OF_SCOPE")

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "disposition": self.disposition,
            "ref": self.ref,
            "description": self.description,
            "compensable": self.compensable,
            "proposed_compensation": (
                dict(self.proposed_compensation)
                if self.proposed_compensation is not None
                else None
            ),
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "Residual":
        data = _mapping(data)
        return cls(
            kind=data.get("kind"),  # type: ignore[arg-type]
            disposition=data.get("disposition"),  # type: ignore[arg-type]
            ref=data.get("ref"),  # type: ignore[arg-type]
            description=data.get("description"),  # type: ignore[arg-type]
            compensable=data.get("compensable"),  # type: ignore[arg-type]
            proposed_compensation=data.get("proposed_compensation"),
        )


@dataclass(frozen=True)
class UndoIntent:
    v: str
    request_id: str
    actor: str
    session_id: str
    kind: str
    scope: Mapping[str, Any]
    policy: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.v != INTENT_VERSION:
            raise ValueError(f"UndoIntent.v 必须是 {INTENT_VERSION}，实际 {self.v!r}")
        _require_text("UndoIntent.request_id", self.request_id)
        _require_text("UndoIntent.session_id", self.session_id)
        if self.actor not in ACTORS:
            raise ValueError(f"非法 actor: {self.actor!r}")
        if self.kind not in UNDO_KINDS:
            raise ValueError(f"非法 kind: {self.kind!r}")
        scope = _mapping(self.scope)
        policy = _mapping(self.policy)
        unknown_scope = sorted(set(scope) - SCOPE_KEYS)
        if unknown_scope:
            raise ValueError(f"UndoIntent.scope 含未知字段: {unknown_scope}")
        unknown_policy = sorted(set(policy) - UNDO_POLICY_KEYS)
        if unknown_policy:
            raise ValueError(f"UndoIntent.policy 含未知字段: {unknown_policy}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "actor": self.actor,
            "session_id": self.session_id,
            "kind": self.kind,
            "scope": dict(self.scope),
            "policy": dict(self.policy),
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "UndoIntent":
        data = _mapping(data)
        allowed = {"v", "request_id", "actor", "session_id", "kind", "scope", "policy"}
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise ValueError(f"UndoIntent 含未知字段: {unknown}")
        missing = [k for k in allowed if k not in data]
        if missing:
            raise ValueError(f"UndoIntent 缺字段: {sorted(missing)}")
        return cls(
            v=data["v"],
            request_id=data["request_id"],
            actor=data["actor"],
            session_id=data["session_id"],
            kind=data["kind"],
            scope=data["scope"],
            policy=data["policy"],
        )


@dataclass(frozen=True)
class UndoPlan:
    v: str
    request_id: str
    session_id: str
    legs: Mapping[str, Tuple[str, ...]]
    target: Mapping[str, Any]
    reversible: Tuple[str, ...]
    dependencies: Tuple[str, ...]
    out_of_scope: Tuple[Residual, ...]
    expected_post_image: Mapping[str, str]
    capability_id: str
    mode: str
    confirmation_required: bool
    confirmation_scope: Tuple[str, ...]
    meta: Mapping[str, Any] = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.v != PLAN_VERSION:
            raise ValueError(f"UndoPlan.v 必须是 {PLAN_VERSION}")
        _require_text("UndoPlan.capability_id", self.capability_id)
        if self.mode not in MODES:
            raise ValueError(f"非法 plan.mode: {self.mode!r}")
        target = _mapping(self.target)
        if target.get("coverage") not in COVERAGES:
            raise ValueError(f"非法 target.coverage: {target.get('coverage')!r}")
        if not isinstance(target.get("seq"), int) or not isinstance(target.get("root"), str):
            raise ValueError("target 必须含 seq:int / root:str")
        legs = _mapping(self.legs)
        if set(legs) != set(LEG_NAMES):
            raise ValueError(f"legs 必须恰含 {LEG_NAMES}")
        leg_sets: dict[str, set[str]] = {}
        for name in LEG_NAMES:
            sequence = _require_sequence(f"legs.{name}", legs[name])
            leg_sets[name] = set(sequence)
        if leg_sets["session"] & leg_sets["artifact"]:
            raise ValueError("legs.session 与 legs.artifact 不得相交")
        required = set(self.reversible) | set(self.dependencies)
        covered = leg_sets["session"] | leg_sets["artifact"]
        if covered != required:
            raise ValueError(
                "legs 必须覆盖 R ∪ D(R) 且不得多出："
                f"missing={sorted(required - covered)} extra={sorted(covered - required)}"
            )
        for residual in self.out_of_scope:
            if residual.disposition != Disposition.OUT_OF_SCOPE.value:
                raise ValueError("UndoPlan.out_of_scope 元素必须 disposition=OUT_OF_SCOPE")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "legs": {name: list(self.legs[name]) for name in LEG_NAMES},
            "target": dict(self.target),
            "reversible": list(self.reversible),
            "dependencies": list(self.dependencies),
            "out_of_scope": [r.to_dict() for r in self.out_of_scope],
            "expected_post_image": dict(self.expected_post_image),
            "capability_id": self.capability_id,
            "mode": self.mode,
            "confirmation_required": self.confirmation_required,
            "confirmation_scope": list(self.confirmation_scope),
        }

    def to_execution_request(
        self,
        *,
        receipt_id: Optional[str] = None,
        request_intent_key: Optional[str] = None,
        undo_key: Optional[str] = None,
        capability_key: Optional[str] = None,
        cognitive: Optional[Mapping[str, Any]] = None,
    ) -> dict[str, Any]:
        """把已编译计划封成执行信封（P2a → F38）。

        F38 只执行 ``plan``；键与认知投影由 P2a 计算并随信封传递，避免
        F38 再次做语义编译（P0-4）。
        """
        return {
            "v": EXECUTION_REQUEST_VERSION,
            "profile": "undo",
            "plan": self.to_dict(),
            "request_intent_key": (
                request_intent_key
                if request_intent_key is not None
                else self.meta.get("request_intent_key")
            ),
            "undo_key": (
                undo_key if undo_key is not None else self.meta.get("undo_key")
            ),
            "capability_key": (
                capability_key
                if capability_key is not None
                else self.meta.get("capability_key")
            ),
            "cognitive": dict(
                cognitive
                if cognitive is not None
                else (self.meta.get("cognitive") or {})
            ),
            "undecidable": list(self.meta.get("undecidable") or ()),
            "session_ops": [dict(op) for op in (self.meta.get("session_ops") or ())],
            "receipt_id": receipt_id,
            "priority": self.meta.get("priority", "normal"),
        }

    @property
    def scope_ref(self) -> Optional[str]:
        return self.meta.get("resolved_scope_ref")

    @property
    def request_intent_key(self) -> Optional[str]:
        return self.meta.get("request_intent_key")

    @property
    def undo_key(self) -> Optional[str]:
        return self.meta.get("undo_key")

    @property
    def capability_key(self) -> Optional[str]:
        return self.meta.get("capability_key")

    @property
    def cognitive(self) -> Mapping[str, Any]:
        value = self.meta.get("cognitive")
        return value if isinstance(value, MappingABC) else {}


@dataclass(frozen=True)
class UndoReceipt:
    v: str
    receipt_id: str
    request_id: str
    request_intent_key: str
    undo_key: str
    capability_key: Optional[str]
    capability_id: Optional[str]
    session_id: str
    target: Mapping[str, Any]
    applied: Tuple[str, ...]
    conflict: Tuple[Mapping[str, Any], ...]
    skipped: Tuple[Mapping[str, Any], ...]
    legs: Mapping[str, Any]
    residuals: Tuple[Residual, ...]
    out_of_scope: Tuple[Residual, ...]
    undecidable: Tuple[str, ...]
    verdict: str
    new_ref: Optional[Mapping[str, Any]]
    cognitive: Mapping[str, Any]
    redo_ref: Optional[Mapping[str, Any]]
    status: str
    confirmation_of: Optional[str]
    original_receipt_id: Optional[str]
    ts: str
    cancelled: bool = False
    preempted: bool = False
    coverage: Optional[str] = None

    def __post_init__(self) -> None:
        if self.v != RECEIPT_VERSION:
            raise ValueError(f"UndoReceipt.v 必须是 {RECEIPT_VERSION}")
        _require_text("UndoReceipt.receipt_id", self.receipt_id)
        _require_text("UndoReceipt.request_id", self.request_id)
        _require_text("UndoReceipt.ts", self.ts)
        if self.verdict not in VERDICTS:
            raise ValueError(f"非法 verdict: {self.verdict!r}")
        if self.status not in RECEIPT_STATUSES:
            raise ValueError(f"非法 status: {self.status!r}")
        if not isinstance(self.cancelled, bool):
            raise ValueError("UndoReceipt.cancelled 必须是 bool")
        if not isinstance(self.preempted, bool):
            raise ValueError("UndoReceipt.preempted 必须是 bool")
        if self.coverage is not None and self.coverage not in COVERAGES:
            raise ValueError(f"非法 receipt.coverage: {self.coverage!r}")
        target = _mapping(self.target)
        if target.get("coverage") not in COVERAGES:
            raise ValueError(f"非法 receipt.target.coverage: {target.get('coverage')!r}")
        for residual in self.residuals:
            if residual.disposition != Disposition.IN_SCOPE_UNRESOLVED.value:
                raise ValueError("receipt.residuals 元素必须 disposition=IN_SCOPE_UNRESOLVED")
        for residual in self.out_of_scope:
            if residual.disposition != Disposition.OUT_OF_SCOPE.value:
                raise ValueError("receipt.out_of_scope 元素必须 disposition=OUT_OF_SCOPE")
        confirmation = _mapping(self.cognitive).get("confirmation")
        if confirmation not in COGNITIVE_CONFIRMATIONS:
            raise ValueError(f"非法 cognitive.confirmation: {confirmation!r}")
        for name in LEG_NAMES:
            leg = _mapping(self.legs)[name]
            if _mapping(leg).get("status") not in LEG_STATUSES:
                raise ValueError(f"legs.{name}.status 非法：{leg.get('status')!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "receipt_id": self.receipt_id,
            "request_id": self.request_id,
            "request_intent_key": self.request_intent_key,
            "undo_key": self.undo_key,
            "capability_key": self.capability_key,
            "capability_id": self.capability_id,
            "session_id": self.session_id,
            "target": dict(self.target),
            "applied": list(self.applied),
            "conflict": [dict(item) for item in self.conflict],
            "skipped": [dict(item) for item in self.skipped],
            "legs": {
                name: {
                    "applied": list(self.legs[name]["applied"]),
                    "conflict": [dict(x) for x in self.legs[name]["conflict"]],
                    "skipped": [dict(x) for x in self.legs[name]["skipped"]],
                    "status": self.legs[name]["status"],
                }
                for name in LEG_NAMES
            },
            "residuals": [r.to_dict() for r in self.residuals],
            "out_of_scope": [r.to_dict() for r in self.out_of_scope],
            "undecidable": list(self.undecidable),
            "verdict": self.verdict,
            "new_ref": dict(self.new_ref) if self.new_ref is not None else None,
            "cognitive": dict(self.cognitive),
            "redo_ref": dict(self.redo_ref) if self.redo_ref is not None else None,
            "status": self.status,
            "confirmation_of": self.confirmation_of,
            "original_receipt_id": self.original_receipt_id,
            "ts": self.ts,
            "cancelled": self.cancelled,
            "preempted": self.preempted,
            "coverage": self.coverage,
        }

    def copy_with(self, **changes: Any) -> "UndoReceipt":
        return replace(self, **changes)


@dataclass(frozen=True)
class RestoreIntent:
    v: str
    request_id: str
    actor: str
    checkpoint_ref: Mapping[str, Any]
    policy: Mapping[str, Any]
    session_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.v != RESTORE_INTENT_VERSION:
            raise ValueError(f"RestoreIntent.v 必须是 {RESTORE_INTENT_VERSION}")
        _require_text("RestoreIntent.request_id", self.request_id)
        if self.actor != Actor.SYSTEM.value:
            raise ValueError("RestoreIntent.actor 必须是 system")
        ref = _mapping(self.checkpoint_ref)
        if not isinstance(ref.get("seq"), int) or not isinstance(ref.get("root"), str):
            raise ValueError("RestoreIntent.checkpoint_ref 必须含 seq:int / root:str")
        policy = _mapping(self.policy)
        unknown_policy = sorted(set(policy) - RESTORE_POLICY_KEYS)
        if unknown_policy:
            raise ValueError(f"RestoreIntent.policy 含未知字段: {unknown_policy}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "actor": self.actor,
            "session_id": self.session_id,
            "checkpoint_ref": dict(self.checkpoint_ref),
            "policy": dict(self.policy),
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "RestoreIntent":
        data = _mapping(data)
        if "mode" in data:
            raise ValueError("RestoreIntent 无 mode 字段；restore 即类型本身")
        if "kind" in data:
            raise ValueError("RestoreIntent 无 kind 字段；不得复用 UndoIntent")
        missing = [k for k in ("v", "request_id", "actor", "checkpoint_ref", "policy") if k not in data]
        if missing:
            raise ValueError(f"RestoreIntent 缺字段: {missing}")
        return cls(
            v=data["v"],
            request_id=data["request_id"],
            actor=data["actor"],
            session_id=data.get("session_id"),
            checkpoint_ref=data["checkpoint_ref"],
            policy=data["policy"],
        )


@dataclass(frozen=True)
class RestoreReceipt:
    v: str
    request_id: str
    checkpoint_ref: Mapping[str, Any]
    applied: Tuple[str, ...]
    conflict: Tuple[Mapping[str, Any], ...]
    coverage: str
    status: str
    ts: str
    skipped: Tuple[Mapping[str, Any], ...] = ()

    def __post_init__(self) -> None:
        if self.v != RESTORE_RECEIPT_VERSION:
            raise ValueError(f"RestoreReceipt.v 必须是 {RESTORE_RECEIPT_VERSION}")
        _require_text("RestoreReceipt.request_id", self.request_id)
        _require_text("RestoreReceipt.ts", self.ts)
        ref = _mapping(self.checkpoint_ref)
        if not isinstance(ref.get("seq"), int) or not isinstance(ref.get("root"), str):
            raise ValueError("RestoreReceipt.checkpoint_ref 必须含 seq:int / root:str")
        if self.coverage not in COVERAGES:
            raise ValueError(f"非法 RestoreReceipt.coverage: {self.coverage!r}")
        if self.status not in ("applied", "failed"):
            raise ValueError(f"非法 RestoreReceipt.status: {self.status!r}")
        for forbidden in ("verdict", "out_of_scope", "redo_ref"):
            if hasattr(self, forbidden):
                raise ValueError(f"RestoreReceipt 不得含 {forbidden}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "checkpoint_ref": dict(self.checkpoint_ref),
            "applied": list(self.applied),
            "conflict": [dict(item) for item in self.conflict],
            "coverage": self.coverage,
            "status": self.status,
            "ts": self.ts,
            "skipped": [dict(item) for item in self.skipped],
        }


@dataclass(frozen=True)
class BlockedOutcome:
    v: str
    request_id: str
    status: str
    reason: str
    evidence: Mapping[str, Any]
    ts: str
    session_id: Optional[str] = None

    def __post_init__(self) -> None:
        if self.v != BLOCKED_VERSION:
            raise ValueError(f"BlockedOutcome.v 必须是 {BLOCKED_VERSION}")
        _require_text("BlockedOutcome.request_id", self.request_id)
        _require_text("BlockedOutcome.ts", self.ts)
        if self.status != "blocked":
            raise ValueError("BlockedOutcome.status 必须是 blocked")
        if self.reason not in BLOCKED_REASONS:
            raise ValueError(f"非法 BlockedOutcome.reason: {self.reason!r}")
        _mapping(self.evidence)

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "status": self.status,
            "reason": self.reason,
            "evidence": dict(self.evidence),
            "ts": self.ts,
        }


@dataclass(frozen=True)
class CheckpointNode:
    seq: int
    root: str
    branch_id: str = "main"
    parents: Tuple[str, ...] = ()
    coverage: str = "partial"
    covered: Optional[Tuple[str, ...]] = None

    def __post_init__(self) -> None:
        if not isinstance(self.seq, int) or self.seq < 0:
            raise ValueError("CheckpointNode.seq 必须是非负 int")
        _require_text("CheckpointNode.root", self.root)
        _require_text("CheckpointNode.branch_id", self.branch_id)
        if self.coverage not in COVERAGES:
            raise ValueError(f"非法 CheckpointNode.coverage: {self.coverage!r}")
        if self.covered is not None:
            _require_sequence("CheckpointNode.covered", list(self.covered))


@dataclass(frozen=True)
class ObjectDeps:
    content_refs: Tuple[str, ...] = ()
    index_depends_on: Tuple[str, ...] = ()
    leg: str = "artifact"
    post_image: Optional[str] = None

    def __post_init__(self) -> None:
        _require_sequence("ObjectDeps.content_refs", list(self.content_refs))
        _require_sequence("ObjectDeps.index_depends_on", list(self.index_depends_on))
        if self.leg not in LEG_NAMES:
            raise ValueError(f"非法 ObjectDeps.leg: {self.leg!r}")


@dataclass(frozen=True)
class ChangeRecord:
    seq: int
    root: str
    object_ref: str
    branch_id: str = "main"
    effect: str = "reversible"
    residual_kind: str = "EXT"
    description: str = ""
    compensable: bool = False
    proposed_compensation: Optional[Mapping[str, Any]] = None
    capability: str = "revert"
    leg: str = "session"
    before_image: Optional[str] = None
    post_image: Optional[str] = None
    action_id: Optional[str] = None
    turn_id: Optional[str] = None
    lower_bound_seq: Optional[int] = None
    tombstone: bool = False
    decision_refs: Tuple[str, ...] = ()
    anchor_refs: Tuple[str, ...] = ()
    contract_refs: Tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.seq, int) or self.seq < 0:
            raise ValueError("ChangeRecord.seq 必须是非负 int")
        _require_text("ChangeRecord.root", self.root)
        _require_text("ChangeRecord.object_ref", self.object_ref)
        _require_text("ChangeRecord.branch_id", self.branch_id)
        if self.effect not in ("reversible", "irreversible", "unknown"):
            raise ValueError(f"非法 ChangeRecord.effect: {self.effect!r}")
        if self.residual_kind not in RESIDUAL_KINDS:
            raise ValueError(f"非法 ChangeRecord.residual_kind: {self.residual_kind!r}")
        if self.leg not in LEG_NAMES:
            raise ValueError(f"非法 ChangeRecord.leg: {self.leg!r}")
        if self.lower_bound_seq is not None and not isinstance(self.lower_bound_seq, int):
            raise ValueError("ChangeRecord.lower_bound_seq 必须是 int")
        _require_sequence("ChangeRecord.decision_refs", list(self.decision_refs))
        _require_sequence("ChangeRecord.anchor_refs", list(self.anchor_refs))
        _require_sequence("ChangeRecord.contract_refs", list(self.contract_refs))


@dataclass(frozen=True)
class TurnRecord:
    turn_id: str
    start_seq: int
    end_seq: int
    checkpoint_seq: Optional[int] = None

    def __post_init__(self) -> None:
        _require_text("TurnRecord.turn_id", self.turn_id)
        if not isinstance(self.start_seq, int) or not isinstance(self.end_seq, int):
            raise ValueError("TurnRecord.start_seq/end_seq 必须是 int")
        if self.checkpoint_seq is not None and not isinstance(self.checkpoint_seq, int):
            raise ValueError("TurnRecord.checkpoint_seq 必须是 int")


@dataclass(frozen=True)
class CheckpointView:
    head: Mapping[str, Any]
    checkpoints: Tuple[CheckpointNode, ...]
    changes: Tuple[ChangeRecord, ...] = ()
    objects: Mapping[str, ObjectDeps] = field(default_factory=dict)
    turns: Tuple[TurnRecord, ...] = ()
    last_completed_turn: Optional[str] = None
    receipts: Mapping[str, Mapping[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        head = _mapping(self.head)
        if not isinstance(head.get("seq"), int) or not isinstance(head.get("root"), str):
            raise ValueError("view.head 必须含 seq:int / root:str")
        if not isinstance(self.checkpoints, tuple):
            raise ValueError("view.checkpoints 必须是元组")
        if not isinstance(self.changes, tuple):
            raise ValueError("view.changes 必须是元组")

    def node_for(self, root: str, seq: Optional[int] = None) -> Optional[CheckpointNode]:
        matches = [n for n in self.checkpoints if n.root == root and (seq is None or n.seq == seq)]
        if not matches:
            return None
        matches.sort(key=lambda n: n.seq, reverse=True)
        return matches[0]

    def turn(self, turn_id: str) -> Optional[TurnRecord]:
        for record in self.turns:
            if record.turn_id == turn_id:
                return record
        return None

    def last_turn(self) -> Optional[TurnRecord]:
        if self.last_completed_turn is not None:
            found = self.turn(self.last_completed_turn)
            if found is not None:
                return found
        if not self.turns:
            return None
        return max(self.turns, key=lambda t: (t.end_seq, t.turn_id))


@dataclass(frozen=True)
class DependencyView:
    """Recovery ``safe(τ)`` oracle 的依赖视图（纯值对象；无 IO）。

    成功谓词 = 依赖模块不变量/契约通过 + 无 in-flight + 事件账本一致 +
    coverage 完整 + 灾后探针通过。任一为假即不是安全点（fail-closed）。
    """

    invariants_ok: bool = True
    in_flight: bool = False
    ledger_consistent: bool = True
    coverage_complete: bool = True
    probe_ok: bool = True
    evidence: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "DependencyView":
        value = _mapping(value)
        return cls(
            invariants_ok=bool(value.get("invariants_ok", True)),
            in_flight=bool(value.get("in_flight", False)),
            ledger_consistent=bool(value.get("ledger_consistent", True)),
            coverage_complete=bool(value.get("coverage_complete", True)),
            probe_ok=bool(value.get("probe_ok", True)),
            evidence=dict(value.get("evidence") or {}),
        )

    def safe_flags(self) -> bool:
        return (
            self.invariants_ok
            and not self.in_flight
            and self.ledger_consistent
            and self.coverage_complete
            and self.probe_ok
        )


@dataclass(frozen=True)
class RecoveryIntent:
    """Recovery profile 输入（不是 UndoIntent；目标由系统/操作者显式给出）。"""

    v: str
    request_id: str
    actor: str
    session_id: str
    reason: str
    authority: str
    target: Any  # "last_safe" | {"seq": int, "root": str}
    quarantine: bool
    policy: Mapping[str, Any]

    def __post_init__(self) -> None:
        if self.v != RECOVERY_INTENT_VERSION:
            raise ValueError(f"RecoveryIntent.v 必须是 {RECOVERY_INTENT_VERSION}")
        _require_text("RecoveryIntent.request_id", self.request_id)
        _require_text("RecoveryIntent.session_id", self.session_id)
        if self.actor not in ACTORS:
            raise ValueError(f"非法 RecoveryIntent.actor: {self.actor!r}")
        if self.reason not in RECOVERY_REASONS:
            raise ValueError(f"非法 RecoveryIntent.reason: {self.reason!r}")
        if self.authority not in RECOVERY_AUTHORITIES:
            raise ValueError(f"非法 RecoveryIntent.authority: {self.authority!r}")
        if not isinstance(self.quarantine, bool):
            raise ValueError("RecoveryIntent.quarantine 必须是 bool")
        if self.target != "last_safe":
            target = _mapping(self.target)
            if not isinstance(target.get("seq"), int) or not isinstance(target.get("root"), str):
                raise ValueError("RecoveryIntent.target 必须是 last_safe 或 {seq, root}")
        policy = _mapping(self.policy)
        unknown_policy = sorted(set(policy) - RECOVERY_POLICY_KEYS)
        if unknown_policy:
            raise ValueError(f"RecoveryIntent.policy 含未知字段: {unknown_policy}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "actor": self.actor,
            "session_id": self.session_id,
            "reason": self.reason,
            "authority": self.authority,
            "target": (
                self.target if self.target == "last_safe" else dict(self.target)
            ),
            "quarantine": self.quarantine,
            "policy": dict(self.policy),
        }

    @classmethod
    def from_mapping(cls, data: Mapping[str, Any]) -> "RecoveryIntent":
        data = _mapping(data)
        allowed = {
            "v",
            "request_id",
            "actor",
            "session_id",
            "reason",
            "authority",
            "target",
            "quarantine",
            "policy",
        }
        unknown = sorted(set(data) - allowed)
        if unknown:
            raise ValueError(f"RecoveryIntent 含未知字段: {unknown}")
        missing = [key for key in ("v", "request_id", "actor", "session_id", "reason", "authority", "target") if key not in data]
        if missing:
            raise ValueError(f"RecoveryIntent 缺字段: {missing}")
        return cls(
            v=data["v"],
            request_id=data["request_id"],
            actor=data["actor"],
            session_id=data["session_id"],
            reason=data["reason"],
            authority=data["authority"],
            target=data["target"],
            quarantine=bool(data.get("quarantine", False)),
            policy=data.get("policy") or {},
        )


@dataclass(frozen=True)
class RecoveryPlan:
    """Recovery profile 计划；执行字段与 UndoPlan 同构，附加 recovery 元数据。"""

    v: str
    request_id: str
    session_id: str
    legs: Mapping[str, Tuple[str, ...]]
    target: Mapping[str, Any]
    reversible: Tuple[str, ...]
    dependencies: Tuple[str, ...]
    out_of_scope: Tuple[Residual, ...]
    expected_post_image: Mapping[str, str]
    capability_id: str
    mode: str
    confirmation_required: bool
    confirmation_scope: Tuple[str, ...]
    recovery: Mapping[str, Any]
    meta: Mapping[str, Any] = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.v != RECOVERY_PLAN_VERSION:
            raise ValueError(f"RecoveryPlan.v 必须是 {RECOVERY_PLAN_VERSION}")
        _require_text("RecoveryPlan.capability_id", self.capability_id)
        if self.mode not in MODES:
            raise ValueError(f"非法 RecoveryPlan.mode: {self.mode!r}")
        target = _mapping(self.target)
        if target.get("coverage") not in COVERAGES:
            raise ValueError(f"非法 RecoveryPlan.target.coverage: {target.get('coverage')!r}")
        if not isinstance(target.get("seq"), int) or not isinstance(target.get("root"), str):
            raise ValueError("RecoveryPlan.target 必须含 seq:int / root:str")
        legs = _mapping(self.legs)
        if set(legs) != set(LEG_NAMES):
            raise ValueError(f"RecoveryPlan.legs 必须恰含 {LEG_NAMES}")
        leg_sets: dict[str, set[str]] = {}
        for name in LEG_NAMES:
            sequence = _require_sequence(f"legs.{name}", legs[name])
            leg_sets[name] = set(sequence)
        if leg_sets["session"] & leg_sets["artifact"]:
            raise ValueError("RecoveryPlan.legs.session 与 legs.artifact 不得相交")
        required = set(self.reversible) | set(self.dependencies)
        covered = leg_sets["session"] | leg_sets["artifact"]
        if covered != required:
            raise ValueError(
                "RecoveryPlan.legs 必须覆盖 R ∪ D(R) 且不得多出："
                f"missing={sorted(required - covered)} extra={sorted(covered - required)}"
            )
        for residual in self.out_of_scope:
            if residual.disposition != Disposition.OUT_OF_SCOPE.value:
                raise ValueError("RecoveryPlan.out_of_scope 元素必须 disposition=OUT_OF_SCOPE")
        recovery = _mapping(self.recovery)
        if recovery.get("reason") not in RECOVERY_REASONS:
            raise ValueError("RecoveryPlan.recovery.reason 非法")
        if not isinstance(recovery.get("quarantine"), bool):
            raise ValueError("RecoveryPlan.recovery.quarantine 必须是 bool")

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "request_id": self.request_id,
            "session_id": self.session_id,
            "legs": {name: list(self.legs[name]) for name in LEG_NAMES},
            "target": dict(self.target),
            "reversible": list(self.reversible),
            "dependencies": list(self.dependencies),
            "out_of_scope": [r.to_dict() for r in self.out_of_scope],
            "expected_post_image": dict(self.expected_post_image),
            "capability_id": self.capability_id,
            "mode": self.mode,
            "confirmation_required": self.confirmation_required,
            "confirmation_scope": list(self.confirmation_scope),
            "recovery": {
                "reason": self.recovery.get("reason"),
                "authority": self.recovery.get("authority"),
                "quarantine": bool(self.recovery.get("quarantine", False)),
                "target_selector": self.recovery.get("target_selector", "last_safe"),
                "rto_target_ms": self.recovery.get("rto_target_ms"),
            },
        }

    def to_execution_request(
        self,
        *,
        receipt_id: Optional[str] = None,
        request_intent_key: Optional[str] = None,
        recovery_key: Optional[str] = None,
        capability_key: Optional[str] = None,
    ) -> dict[str, Any]:
        return {
            "v": EXECUTION_REQUEST_VERSION,
            "profile": "recovery",
            "plan": self.to_dict(),
            "request_intent_key": (
                request_intent_key
                if request_intent_key is not None
                else self.meta.get("request_intent_key")
            ),
            "undo_key": (
                recovery_key if recovery_key is not None else self.meta.get("recovery_key")
            ),
            "capability_key": (
                capability_key
                if capability_key is not None
                else self.meta.get("capability_key")
            ),
            "cognitive": {},
            "undecidable": list(self.meta.get("undecidable") or ()),
            "session_ops": [dict(op) for op in (self.meta.get("session_ops") or ())],
            "receipt_id": receipt_id,
        }

    @property
    def request_intent_key(self) -> Optional[str]:
        return self.meta.get("request_intent_key")

    @property
    def recovery_key(self) -> Optional[str]:
        return self.meta.get("recovery_key")


@dataclass(frozen=True)
class RecoveryReceipt:
    """Recovery 面收据（系统/事故）；与 UndoReceipt 类型分离。"""

    v: str
    receipt_id: str
    request_id: str
    request_intent_key: str
    recovery_key: str
    session_id: str
    target: Mapping[str, Any]
    applied: Tuple[str, ...]
    conflict: Tuple[Mapping[str, Any], ...]
    skipped: Tuple[Mapping[str, Any], ...]
    coverage: str
    quarantine: Mapping[str, Any]
    rto_ms: Optional[int]
    sa: Optional[float]
    verdict: str
    status: str
    ts: str
    cancelled: bool = False
    preempted: bool = False

    def __post_init__(self) -> None:
        if self.v != RECOVERY_RECEIPT_VERSION:
            raise ValueError(f"RecoveryReceipt.v 必须是 {RECOVERY_RECEIPT_VERSION}")
        _require_text("RecoveryReceipt.receipt_id", self.receipt_id)
        _require_text("RecoveryReceipt.request_id", self.request_id)
        _require_text("RecoveryReceipt.ts", self.ts)
        if self.verdict not in VERDICTS:
            raise ValueError(f"非法 RecoveryReceipt.verdict: {self.verdict!r}")
        if self.status not in ("applied", "noop", "failed"):
            raise ValueError(f"非法 RecoveryReceipt.status: {self.status!r}")
        if self.coverage not in COVERAGES:
            raise ValueError(f"非法 RecoveryReceipt.coverage: {self.coverage!r}")
        if not isinstance(self.cancelled, bool):
            raise ValueError("RecoveryReceipt.cancelled 必须是 bool")
        if not isinstance(self.preempted, bool):
            raise ValueError("RecoveryReceipt.preempted 必须是 bool")
        target = _mapping(self.target)
        if target.get("coverage") not in COVERAGES:
            raise ValueError("RecoveryReceipt.target.coverage 非法")
        _mapping(self.quarantine)

    def to_dict(self) -> dict[str, Any]:
        return {
            "v": self.v,
            "receipt_id": self.receipt_id,
            "request_id": self.request_id,
            "request_intent_key": self.request_intent_key,
            "recovery_key": self.recovery_key,
            "session_id": self.session_id,
            "target": dict(self.target),
            "applied": list(self.applied),
            "conflict": [dict(item) for item in self.conflict],
            "skipped": [dict(item) for item in self.skipped],
            "coverage": self.coverage,
            "quarantine": dict(self.quarantine),
            "rto_ms": self.rto_ms,
            "sa": self.sa,
            "verdict": self.verdict,
            "status": self.status,
            "ts": self.ts,
            "cancelled": self.cancelled,
            "preempted": self.preempted,
        }


def _coerce_node(value: Any) -> CheckpointNode:
    if isinstance(value, CheckpointNode):
        return value
    value = _mapping(value)
    covered = value.get("covered")
    return CheckpointNode(
        seq=value.get("seq"),  # type: ignore[arg-type]
        root=value.get("root"),  # type: ignore[arg-type]
        branch_id=value.get("branch_id", "main"),
        parents=tuple(value.get("parents") or ()),
        coverage=value.get("coverage", "partial"),
        covered=tuple(covered) if covered is not None else None,
    )


def _coerce_change(value: Any) -> ChangeRecord:
    if isinstance(value, ChangeRecord):
        return value
    value = _mapping(value)
    return ChangeRecord(
        seq=value.get("seq"),  # type: ignore[arg-type]
        root=value.get("root"),  # type: ignore[arg-type]
        object_ref=value.get("object_ref") or value.get("path") or value.get("object"),  # type: ignore[arg-type]
        branch_id=value.get("branch_id", "main"),
        effect=value.get("effect", "reversible"),
        residual_kind=value.get("residual_kind", value.get("kind", "EXT")),
        description=value.get("description", ""),
        compensable=bool(value.get("compensable", False)),
        proposed_compensation=value.get("proposed_compensation"),
        capability=value.get("capability", "revert"),
        leg=value.get("leg", "session"),
        before_image=value.get("before_image"),
        post_image=value.get("post_image"),
        action_id=value.get("action_id"),
        turn_id=value.get("turn_id"),
        lower_bound_seq=value.get("lower_bound_seq"),
        tombstone=bool(value.get("tombstone", False)),
        decision_refs=tuple(value.get("decision_refs") or ()),
        anchor_refs=tuple(value.get("anchor_refs") or ()),
        contract_refs=tuple(value.get("contract_refs") or ()),
    )


def _coerce_deps(value: Any) -> ObjectDeps:
    if isinstance(value, ObjectDeps):
        return value
    value = _mapping(value)
    return ObjectDeps(
        content_refs=tuple(value.get("content_refs") or ()),
        index_depends_on=tuple(value.get("index_depends_on") or ()),
        leg=value.get("leg", "artifact"),
        post_image=value.get("post_image"),
    )


def _coerce_turn(value: Any) -> TurnRecord:
    if isinstance(value, TurnRecord):
        return value
    value = _mapping(value)
    return TurnRecord(
        turn_id=value.get("turn_id"),  # type: ignore[arg-type]
        start_seq=value.get("start_seq"),  # type: ignore[arg-type]
        end_seq=value.get("end_seq"),  # type: ignore[arg-type]
        checkpoint_seq=value.get("checkpoint_seq"),
    )


def coerce_view(value: Any) -> CheckpointView:
    """把 Mapping / CheckpointView 统一成不可变视图（编译器唯一输入形态）。"""
    if isinstance(value, CheckpointView):
        return value
    value = _mapping(value)
    head = _mapping(value.get("head"))
    checkpoints = tuple(_coerce_node(item) for item in value.get("checkpoints") or ())
    changes = tuple(_coerce_change(item) for item in value.get("changes") or ())
    raw_objects = value.get("objects") or {}
    objects = {str(k): _coerce_deps(v) for k, v in _mapping(raw_objects).items()}
    turns = tuple(_coerce_turn(item) for item in value.get("turns") or ())
    receipts = {
        str(k): dict(_mapping(v))
        for k, v in _mapping(value.get("receipts") or {}).items()
    }
    return CheckpointView(
        head=head,
        checkpoints=checkpoints,
        changes=changes,
        objects=objects,
        turns=turns,
        last_completed_turn=value.get("last_completed_turn"),
        receipts=receipts,
    )
