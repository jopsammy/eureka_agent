# -*- coding: utf-8 -*-
"""URSL 语义编译器（纯函数 / 状态机；无 IO）。

编译流水线
    ``intent → τ → W(τ,head) → R/D(R)/X → legs → plan``

边界
    - 只产出 ``UndoPlan`` / ``BlockedOutcome``；不执行存储、不哈希文件、不回滚。
    - 不 import ``cui.core`` / ``cui.adapters``；机制调用由 F38 ``cui.control`` 承载。
    - 时间戳不读系统时钟：``ts`` 由调用方传入（缺省使用确定性哨兵，便于纯函数复算）。
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping as MappingABC
from dataclasses import dataclass
from typing import Any, Mapping, Optional, Tuple, Union

from .. import capability_keys
from .dto import (
    ACTORS,
    BLOCKED_VERSION,
    COGNITIVE_CONFIRMATIONS,
    INTENT_VERSION,
    MODES,
    PLAN_VERSION,
    RECOVERY_INTENT_VERSION,
    RECOVERY_PLAN_VERSION,
    RECOVERY_REASONS,
    RECOVERY_AUTHORITIES,
    SCOPE_KINDS,
    UNDO_KINDS,
    BlockedOutcome,
    BlockedReason,
    ChangeRecord,
    CheckpointNode,
    CheckpointView,
    DependencyView,
    Disposition,
    Mode,
    RecoveryIntent,
    RecoveryPlan,
    Residual,
    ScopeKind,
    UndoIntent,
    UndoKind,
    UndoPlan,
    coerce_view,
)
from .mapping import (
    build_capability_matrix,
    effective_mode,
    normalize_matrix,
    validate_capability_matrix,
)
from .residue import classify_irreversible


DETERMINISTIC_TS = "1970-01-01T00:00:00+00:00"


class IntentError(ValueError):
    """非法意图输入（静态拒绝；与语义 BlockedOutcome 区分）。"""


@dataclass(frozen=True)
class _ScopeResolution:
    scope_kind: str
    resolved_scope_ref: str
    lower_bound: int
    selected_paths: Tuple[str, ...]
    paths_provided: bool = False
    explicit_node: Optional[CheckpointNode] = None
    turn_id: Optional[str] = None
    target_change: Optional[ChangeRecord] = None
    #: redo has no user selection: the window is every change after ``redo_ref``.
    unscoped: bool = False


def _sha(value: Any) -> str:
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def request_intent_key(
    intent: UndoIntent,
    resolved_scope_ref: str,
    *,
    paths: Optional[Tuple[str, ...]] = None,
    mode: Optional[str] = None,
) -> str:
    policy = intent.policy
    scope = intent.scope
    return _sha(
        {
            "session_id": intent.session_id,
            "kind": intent.kind,
            "scope_kind": scope.get("kind", ScopeKind.TURN.value),
            "resolved_scope_ref": resolved_scope_ref,
            "paths": sorted(paths if paths is not None else (scope.get("paths") or ())),
            "policy_version": policy.get("version"),
            "policy_mode": mode if mode is not None else policy.get("mode"),
            "allow_partial": bool(policy.get("allow_partial", False)),
            "confirmation": policy.get("confirmation", "none"),
            "actor": intent.actor,
        }
    )


def undo_key(
    session_id: str,
    target: Mapping[str, Any],
    reversible: Tuple[str, ...],
    request_key: str,
) -> str:
    return _sha(
        {
            "session_id": session_id,
            "target_root": target.get("root"),
            "target_seq": target.get("seq"),
            "reversible": sorted(reversible),
            "request_intent_key": request_key,
        }
    )


def _blocked(
    intent: Union[UndoIntent, RecoveryIntent],
    reason: str,
    evidence: Mapping[str, Any],
    ts: str,
) -> BlockedOutcome:
    return BlockedOutcome(
        v=BLOCKED_VERSION,
        request_id=intent.request_id,
        session_id=intent.session_id,
        status="blocked",
        reason=reason,
        evidence=dict(evidence),
        ts=ts,
    )


def _as_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise IntentError(f"{name} 必须是 int")
    return value


def _paths_of(scope: Mapping[str, Any]) -> tuple[Tuple[str, ...], bool]:
    """返回 ``(paths, provided)``。

    ``provided`` 区分「未提供」（作用域由 kind/ref 推导）与「显式空选区」
    （空选区 = 无操作，不得扩大为全窗口；P0-1）。
    """
    raw = scope.get("paths")
    if raw is None:
        return (), False
    if isinstance(raw, str) or not isinstance(raw, (list, tuple)):
        raise IntentError("scope.paths 必须是字符串列表或 null")
    paths = tuple(str(item) for item in raw)
    if any(not item.strip() for item in paths):
        raise IntentError("scope.paths 不得含空字符串")
    return paths, True


def _validate_precheck(
    intent: UndoIntent,
    view: CheckpointView,
    ts: str,
) -> Optional[BlockedOutcome]:
    if intent.v != INTENT_VERSION:
        return _blocked(
            intent,
            BlockedReason.CONTROL_VERSION_UNSUPPORTED.value,
            {"expected": INTENT_VERSION, "actual": intent.v},
            ts,
        )
    if intent.kind not in UNDO_KINDS:
        raise IntentError(f"非法 kind: {intent.kind!r}")
    if intent.actor not in ACTORS:
        raise IntentError(f"非法 actor: {intent.actor!r}")

    scope = intent.scope
    scope_kind = scope.get("kind", ScopeKind.TURN.value)
    if scope_kind not in SCOPE_KINDS:
        raise IntentError(f"非法 scope.kind: {scope_kind!r}")
    ref = scope.get("ref")
    paths, _paths_provided = _paths_of(scope)

    policy = intent.policy
    version = policy.get("version")
    if not isinstance(version, str) or not version.strip():
        raise IntentError("policy.version 必填且非空")
    mode = policy.get("mode")
    if mode is not None and mode not in MODES:
        raise IntentError(f"非法 policy.mode: {mode!r}（restore 只属于 RestoreIntent）")
    allow_partial = policy.get("allow_partial", False)
    if not isinstance(allow_partial, bool):
        raise IntentError("policy.allow_partial 必须是 bool")
    if allow_partial and intent.actor != "human":
        raise IntentError("allow_partial=true 仅允许 actor=human")
    max_latency_ms = policy.get("max_latency_ms", 0)
    if not isinstance(max_latency_ms, int) or isinstance(max_latency_ms, bool) or max_latency_ms < 0:
        raise IntentError("policy.max_latency_ms 必须是非负 int")
    confirmation = policy.get("confirmation", "none")
    if confirmation not in ("none", "on_anchor", "on_public"):
        raise IntentError(f"非法 policy.confirmation: {confirmation!r}")
    priority = policy.get("priority", "normal")
    if priority not in ("normal", "preempt"):
        raise IntentError(f"非法 policy.priority: {priority!r}")

    if scope_kind == ScopeKind.SELECTION.value:
        if ref is not None:
            raise IntentError("selection.ref 必须为 null（唯一真相 = scope.paths）")
        if not paths:
            return _blocked(
                intent,
                BlockedReason.NO_SELECTION_PATHS.value,
                {"scope_kind": scope_kind},
                ts,
            )
    elif scope_kind == ScopeKind.CHECKPOINT.value:
        if not isinstance(ref, MappingABC):
            raise IntentError("checkpoint.ref 必须是 {seq, root} 对象")
        _as_int(ref.get("seq"), "checkpoint.ref.seq")
        if not isinstance(ref.get("root"), str) or not ref.get("root").strip():
            raise IntentError("checkpoint.ref.root 必须是非空字符串")
    else:
        if ref is not None and not isinstance(ref, str):
            raise IntentError(f"{scope_kind}.ref 必须是字符串")

    if intent.kind == UndoKind.REDO.value:
        if scope_kind != ScopeKind.ACTION.value:
            raise IntentError("redo 只允许 scope.kind=action（ref=receipt_id）")
        if not isinstance(ref, str) or not ref.strip():
            return _blocked(
                intent,
                BlockedReason.NO_REDO_TARGET.value,
                {"scope_kind": scope_kind},
                ts,
            )
        receipt = view.receipts.get(ref)
        if receipt is None:
            return _blocked(
                intent,
                BlockedReason.RECEIPT_NOT_FOUND.value,
                {"receipt_id": ref},
                ts,
            )
        redo_ref = receipt.get("redo_ref")
        if not isinstance(redo_ref, MappingABC):
            return _blocked(
                intent,
                BlockedReason.NO_REDO_TARGET.value,
                {"receipt_id": ref, "redo_ref": redo_ref},
                ts,
            )
        _as_int(redo_ref.get("seq"), "receipt.redo_ref.seq")
        if not isinstance(redo_ref.get("root"), str):
            raise IntentError("receipt.redo_ref.root 必须是字符串")

    return None


def _resolve_scope(
    intent: UndoIntent,
    view: CheckpointView,
    ts: str,
) -> Union[_ScopeResolution, BlockedOutcome]:
    scope = intent.scope
    scope_kind = scope.get("kind", ScopeKind.TURN.value)
    ref = scope.get("ref")
    paths, paths_provided = _paths_of(scope)
    head = view.head
    head_seq = int(head["seq"])
    head_branch = str(head.get("branch_id", "main"))

    if intent.kind == UndoKind.REDO.value:
        receipt = view.receipts[str(ref)]
        redo_ref = receipt["redo_ref"]
        node = view.node_for(str(redo_ref["root"]), int(redo_ref["seq"]))
        if node is None:
            return _blocked(
                intent,
                BlockedReason.NO_SAFE_CHECKPOINT.value,
                {"redo_ref": dict(redo_ref), "reason": "redo target checkpoint missing"},
                ts,
            )
        return _ScopeResolution(
            scope_kind=scope_kind,
            resolved_scope_ref=str(ref),
            lower_bound=node.seq,
            selected_paths=(),
            explicit_node=node,
            unscoped=True,
        )

    if scope_kind == ScopeKind.ACTION.value:
        if not isinstance(ref, str) or not ref.strip():
            return _blocked(intent, BlockedReason.NO_ACTION_TARGET.value, {"ref": ref}, ts)
        by_action = [c for c in view.changes if c.action_id == ref]
        matches = by_action or [c for c in view.changes if c.object_ref == ref]
        if not matches:
            return _blocked(
                intent,
                BlockedReason.NO_ACTION_TARGET.value,
                {"ref": ref, "available_actions": sorted({c.action_id for c in view.changes if c.action_id})},
                ts,
            )
        target_change = max(matches, key=lambda c: (c.seq, c.root))
        # P0-1: 显式 paths 是作用域上界；不得把动作命中的对象再并入而扩大选区。
        selected = (
            set(paths) if paths_provided else {c.object_ref for c in matches}
        )
        lower = min(
            c.lower_bound_seq if c.lower_bound_seq is not None else c.seq
            for c in matches
        )
        return _ScopeResolution(
            scope_kind=scope_kind,
            resolved_scope_ref=ref,
            lower_bound=lower,
            selected_paths=tuple(sorted(selected)),
            paths_provided=paths_provided,
            target_change=target_change,
        )

    if scope_kind == ScopeKind.TURN.value:
        turn = view.turn(ref) if isinstance(ref, str) else view.last_turn()
        if turn is None:
            return _blocked(
                intent,
                BlockedReason.NO_PREVIOUS_TURN.value,
                {"ref": ref, "turns": [t.turn_id for t in view.turns]},
                ts,
            )
        lower = turn.checkpoint_seq if turn.checkpoint_seq is not None else turn.start_seq
        turn_changes = [
            c
            for c in view.changes
            if c.turn_id == turn.turn_id
            or (turn.start_seq <= c.seq <= turn.end_seq)
        ]
        selected = {c.object_ref for c in turn_changes}
        if paths_provided:
            selected &= set(paths)
        return _ScopeResolution(
            scope_kind=scope_kind,
            resolved_scope_ref=turn.turn_id,
            lower_bound=lower,
            selected_paths=tuple(sorted(selected)),
            paths_provided=paths_provided,
            turn_id=turn.turn_id,
        )

    if scope_kind == ScopeKind.CHECKPOINT.value:
        ref_map = ref
        node = view.node_for(str(ref_map["root"]), int(ref_map["seq"]))
        if node is None:
            return _blocked(
                intent,
                BlockedReason.NO_SCOPE_DOMINANCE.value,
                {"checkpoint_ref": dict(ref_map), "reason": "checkpoint not found"},
                ts,
            )
        mode = intent.policy.get("mode")
        if node.branch_id != head_branch and mode != Mode.BRANCH.value:
            return _blocked(
                intent,
                BlockedReason.CROSS_BRANCH_REQUIRES_BRANCH.value,
                {"target_branch": node.branch_id, "head_branch": head_branch, "mode": mode},
                ts,
            )
        window = [
            c
            for c in view.changes
            if c.branch_id == node.branch_id and c.seq > node.seq
        ]
        if node.branch_id == head_branch:
            window = [c for c in window if c.seq <= head_seq]
        selected = {c.object_ref for c in window}
        if paths_provided:
            selected &= set(paths)
        return _ScopeResolution(
            scope_kind=scope_kind,
            resolved_scope_ref=f"{node.root}@{node.seq}",
            lower_bound=node.seq,
            selected_paths=tuple(sorted(selected)),
            paths_provided=paths_provided,
            explicit_node=node,
        )

    matching = [
        c
        for c in view.changes
        if c.object_ref in set(paths) and c.branch_id == head_branch and c.seq <= head_seq
    ]
    lower = min((c.seq for c in matching), default=head_seq)
    return _ScopeResolution(
        scope_kind=scope_kind,
        resolved_scope_ref=",".join(sorted(paths)),
        lower_bound=lower,
        selected_paths=tuple(sorted(paths)),
        paths_provided=True,
    )


def _safe(node: CheckpointNode, intent: UndoIntent) -> bool:
    if node.coverage == "complete":
        return True
    if (
        node.coverage == "partial"
        and bool(intent.policy.get("allow_partial", False))
        and intent.actor == "human"
    ):
        return True
    return False


def _dominates(node: CheckpointNode, required: Tuple[str, ...]) -> bool:
    if not required:
        return True
    if node.covered is None:
        return False
    return set(required).issubset(set(node.covered))


def _ancestors(view: CheckpointView) -> Tuple[CheckpointNode, ...]:
    head = view.head
    head_root = str(head["root"])
    head_seq = int(head["seq"])
    head_branch = str(head.get("branch_id", "main"))
    head_node = view.node_for(head_root, head_seq)
    if head_node is None:
        head_node = CheckpointNode(
            seq=head_seq,
            root=head_root,
            branch_id=head_branch,
            coverage="complete",
            covered=None,
        )

    if head_node.parents:
        found: dict[Tuple[str, int, str], CheckpointNode] = {}
        stack = [head_node]
        while stack:
            node = stack.pop()
            key = (node.root, node.seq, node.branch_id)
            if key in found:
                continue
            found[key] = node
            for parent_root in node.parents:
                parent = view.node_for(parent_root)
                if parent is not None and parent_root != node.root:
                    stack.append(parent)
        return tuple(found[key] for key in sorted(found, key=lambda k: (k[1], k[0], k[2])))

    nodes = [
        n
        for n in view.checkpoints
        if n.branch_id == head_branch and n.seq <= head_seq
    ]
    nodes.append(head_node)
    unique: dict[Tuple[str, int, str], CheckpointNode] = {
        (n.root, n.seq, n.branch_id): n for n in nodes
    }
    return tuple(unique[key] for key in sorted(unique, key=lambda k: (k[1], k[0], k[2])))


def _select_target(
    intent: UndoIntent,
    view: CheckpointView,
    resolution: _ScopeResolution,
    ts: str,
) -> Union[CheckpointNode, BlockedOutcome]:
    if resolution.explicit_node is not None:
        node = resolution.explicit_node
        if not _dominates(node, resolution.selected_paths):
            return _blocked(
                intent,
                BlockedReason.NO_SCOPE_DOMINANCE.value,
                {
                    "target": {"root": node.root, "seq": node.seq},
                    "required": list(resolution.selected_paths),
                    "covered": list(node.covered or ()),
                },
                ts,
            )
        return node

    candidates = [
        n
        for n in _ancestors(view)
        if n.seq <= resolution.lower_bound
        and _safe(n, intent)
        and _dominates(n, resolution.selected_paths)
    ]
    if not candidates:
        return _blocked(
            intent,
            BlockedReason.NO_SAFE_CHECKPOINT.value,
            {
                "lower_bound": resolution.lower_bound,
                "required": list(resolution.selected_paths),
                "candidates": [
                    {
                        "root": n.root,
                        "seq": n.seq,
                        "coverage": n.coverage,
                        "covered": list(n.covered) if n.covered is not None else None,
                    }
                    for n in _ancestors(view)
                    if n.seq <= resolution.lower_bound
                ],
            },
            ts,
        )

    max_seq = max(n.seq for n in candidates)
    top = [n for n in candidates if n.seq == max_seq]
    if len(top) > 1:
        head_branch = str(view.head.get("branch_id", "main"))
        same_branch = [n for n in top if n.branch_id == head_branch]
        pool = same_branch or top
        min_root = min(n.root for n in pool)
        top = [n for n in pool if n.root == min_root]
        if len(top) > 1:
            return _blocked(
                intent,
                BlockedReason.AMBIGUOUS_TARGET.value,
                {"seq": max_seq, "roots": sorted({n.root for n in top})},
                ts,
            )
    return top[0]


def _window_changes(
    view: CheckpointView,
    tau: CheckpointNode,
    resolution: _ScopeResolution,
) -> Tuple[ChangeRecord, ...]:
    branch = tau.branch_id
    head = view.head
    head_branch = str(head.get("branch_id", "main"))
    head_seq = int(head["seq"])
    selected = set(resolution.selected_paths)
    # P0-1: 显式空选区 = 无操作，不得扩大为全窗口。
    if resolution.paths_provided and not selected:
        return ()
    rows = []
    for change in view.changes:
        if change.branch_id != branch:
            continue
        if change.seq <= tau.seq:
            continue
        if branch == head_branch and change.seq > head_seq:
            continue
        # R ⊆ scope(I)：始终按解析出的作用域集过滤（不再用 `if selected`
        # 让空集退化为“不过滤”）。redo 无用户选区，窗口 = redo_ref 之后的全部变更。
        if not resolution.unscoped and change.object_ref not in selected:
            continue
        rows.append(change)
    return tuple(sorted(rows, key=lambda c: (c.seq, c.root, c.object_ref)))


def _latest_changes(
    view: CheckpointView,
    tau: CheckpointNode,
) -> Mapping[str, ChangeRecord]:
    head = view.head
    head_branch = str(head.get("branch_id", "main"))
    head_seq = int(head["seq"])
    latest: dict[str, ChangeRecord] = {}
    for change in view.changes:
        if change.branch_id != tau.branch_id or change.seq <= tau.seq:
            continue
        if tau.branch_id == head_branch and change.seq > head_seq:
            continue
        current = latest.get(change.object_ref)
        if current is None or (change.seq, change.root) >= (current.seq, current.root):
            latest[change.object_ref] = change
    return latest


def _dependency_closure(
    view: CheckpointView,
    reversible: Tuple[str, ...],
) -> Tuple[str, ...]:
    root_set = set(reversible)
    all_objects = set(view.objects) | {c.object_ref for c in view.changes}
    closure: set[str] = set()
    while True:
        additions: set[str] = set()
        for obj in all_objects - root_set - closure:
            deps = view.objects.get(obj)
            if deps is None:
                continue
            refs = set(deps.content_refs) | set(deps.index_depends_on)
            if refs & (root_set | closure):
                additions.add(obj)
        if not additions:
            break
        closure |= additions
    return tuple(sorted(closure))


def _dedupe_residuals(residuals: list[Residual]) -> Tuple[Residual, ...]:
    seen: dict[tuple[str, str], Residual] = {}
    for residual in residuals:
        key = (residual.kind, residual.ref)
        if key not in seen:
            seen[key] = residual
    return tuple(seen[key] for key in sorted(seen))


def _dedupe(items: list[str]) -> Tuple[str, ...]:
    seen: list[str] = []
    for item in items:
        if item not in seen:
            seen.append(item)
    return tuple(seen)


#: P2b: capabilities whose undo marks the resource abandoned (never delete).
P2B_ABANDON_CAPABILITIES: frozenset[str] = frozenset({"fork", "branch"})

#: P2b: capabilities whose undo is a tombstone restore (terminal semantics).
P2B_TERMINAL_CAPABILITIES: frozenset[str] = frozenset(
    {"session.delete", "message.delete", "part.delete"}
)


def _session_op_for(change: ChangeRecord) -> Optional[str]:
    """Map a session-leg change to the declared operation F38 should execute."""

    capability = change.capability
    if capability in P2B_ABANDON_CAPABILITIES:
        return "abandon"
    if capability in P2B_TERMINAL_CAPABILITIES:
        # No tombstone -> the change is already undecidable (never guess).
        return "restore_tombstone" if change.tombstone else None
    if capability == "compact":
        return "reexpand"
    return "restore_message"


def _session_operations(
    latest: Mapping[str, ChangeRecord],
    objects: Tuple[str, ...],
    target_change: Optional[ChangeRecord],
) -> Tuple[dict[str, Any], ...]:
    """Derive declared session-leg operations (P2b mapping, no second compiler).

    The compiler owns the semantics; F38 only executes what is declared here.
    Artifact-leg objects never produce session ops.
    """

    ops: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for obj in objects:
        change = latest.get(obj)
        if change is None and target_change is not None and target_change.object_ref == obj:
            change = target_change
        if change is None or change.leg != "session":
            continue
        op = _session_op_for(change)
        if op is None:
            continue
        key = (op, change.object_ref)
        if key in seen:
            continue
        seen.add(key)
        entry: dict[str, Any] = {
            "op": op,
            "ref": change.object_ref,
            "capability": change.capability,
            "leg": "session",
        }
        if op == "reexpand":
            # U11 / §6.3: the summary is superseded; the original stays
            # re-expandable (refs are declared here for the executor).
            entry["summary_superseded"] = True
            if change.post_image:
                entry["summary_ref"] = change.post_image
            if change.before_image:
                entry["original_ref"] = change.before_image
            entry["original_ref_available"] = bool(change.before_image)
        ops.append(entry)
    return tuple(sorted(ops, key=lambda item: (item["op"], item["ref"])))


def _compact_out_of_scope(intent: UndoIntent) -> Tuple[Residual, ...]:
    """H-4: compact undo can re-expand the projection, but model context is gone."""

    prefix = f"compact:{intent.session_id}"
    return (
        Residual(
            kind="OBS",
            disposition=Disposition.OUT_OF_SCOPE.value,
            ref=f"{prefix}:model_context",
            description="压缩后模型上下文不可回（OUT_OF_SCOPE OBS，不阻断）",
            compensable=False,
        ),
        Residual(
            kind="COST",
            disposition=Disposition.OUT_OF_SCOPE.value,
            ref=f"{prefix}:cost",
            description="已消耗的压缩成本不可回（OUT_OF_SCOPE COST，不阻断）",
            compensable=False,
        ),
    )


def _cognitive_refs(
    window: Tuple[ChangeRecord, ...],
) -> tuple[Tuple[str, ...], Tuple[str, ...], Tuple[str, ...]]:
    decisions: list[str] = []
    anchors: list[str] = []
    contracts: list[str] = []
    for change in window:
        decisions.extend(change.decision_refs)
        anchors.extend(change.anchor_refs)
        contracts.extend(change.contract_refs)
    return _dedupe(decisions), _dedupe(anchors), _dedupe(contracts)


def _resolve_confirmation(
    intent: UndoIntent,
    window: Tuple[ChangeRecord, ...],
    ts: str,
) -> Union[tuple[bool, Tuple[str, ...], str, dict[str, Any]], BlockedOutcome]:
    decisions, anchors, contracts = _cognitive_refs(window)
    confirmation = intent.policy.get("confirmation", "none")
    if confirmation == "none" and (anchors or contracts):
        return _blocked(
            intent,
            BlockedReason.INVALID_CONFIRMATION.value,
            {
                "confirmation": confirmation,
                "anchor_refs": list(anchors),
                "contract_refs": list(contracts),
            },
            ts,
        )
    if contracts and confirmation != "on_public":
        return _blocked(
            intent,
            BlockedReason.INVALID_CONFIRMATION.value,
            {"confirmation": confirmation, "contract_refs": list(contracts)},
            ts,
        )
    if confirmation == "on_public" and contracts:
        state = "pending"
    elif confirmation == "on_anchor" and anchors:
        state = "pending"
    else:
        state = "not_required"
    if state == "pending" and state not in COGNITIVE_CONFIRMATIONS:
        return _blocked(
            intent,
            BlockedReason.INVALID_CONFIRMATION.value,
            {"confirmation": confirmation},
            ts,
        )
    required = state == "pending"
    scope = anchors + contracts
    cognitive = {
        "decision_refs": list(decisions),
        "anchor_refs": list(anchors),
        "contract_refs": list(contracts),
        "superseded_decisions": (
            list(decisions) if intent.kind == UndoKind.COGNITIVE.value else []
        ),
        "confirmation": state,
    }
    return required, scope, state, cognitive


def compile_intent(
    intent: Union[UndoIntent, Mapping[str, Any]],
    capability_matrix: Optional[Mapping[str, Any]] = None,
    checkpoint_view: Optional[Union[CheckpointView, Mapping[str, Any]]] = None,
    *,
    ts: str = DETERMINISTIC_TS,
) -> Union[UndoPlan, BlockedOutcome]:
    """把撤销意图编译为 ``UndoPlan``，或在语义上不可编译时返回 ``BlockedOutcome``。

    ``ts`` 由调用方传入；缺省为确定性哨兵（便于纯函数复算），生产调用应传真实时间。
    """
    if not isinstance(intent, UndoIntent):
        intent = UndoIntent.from_mapping(intent)
    if not isinstance(ts, str) or not ts.strip():
        raise IntentError("ts 必须是非空字符串")
    if checkpoint_view is None:
        raise IntentError("checkpoint_view 不能为空")
    view = coerce_view(checkpoint_view)
    matrix = normalize_matrix(capability_matrix) if capability_matrix is not None else build_capability_matrix()
    validate_capability_matrix(matrix)

    blocked = _validate_precheck(intent, view, ts)
    if blocked is not None:
        return blocked

    resolution = _resolve_scope(intent, view, ts)
    if isinstance(resolution, BlockedOutcome):
        return resolution

    tau = _select_target(intent, view, resolution, ts)
    if isinstance(tau, BlockedOutcome):
        return tau

    window = _window_changes(view, tau, resolution)
    reversible: set[str] = set()
    out_of_scope: list[Residual] = []
    undecidable: list[str] = []
    for change in window:
        mapping = matrix[change.capability]
        # Terminal semantics come first: without a tombstone the object cannot
        # be restored, regardless of how its external effect is classified.
        # With a tombstone it IS restorable even when an external irreversible
        # effect is recorded (the latter stays OUT_OF_SCOPE, never blocks).
        if mapping.reversibility == "tombstone_required":
            if not change.tombstone:
                undecidable.append(change.object_ref)
                continue
            if change.effect == "unknown":
                undecidable.append(change.object_ref)
                continue
            reversible.add(change.object_ref)
            if change.effect == "irreversible":
                out_of_scope.append(classify_irreversible(change))
            continue
        if change.effect == "irreversible":
            out_of_scope.append(classify_irreversible(change))
            continue
        if change.effect == "unknown":
            undecidable.append(change.object_ref)
            continue
        reversible.add(change.object_ref)

    # P0-1 invariant: R ⊆ scope(I).  ``_window_changes`` already filters, but
    # keep a defensive intersection so future window changes cannot widen it.
    scope_set = set(resolution.selected_paths)
    if scope_set:
        reversible &= scope_set
    elif resolution.paths_provided:
        reversible = set()

    reversible_tuple = tuple(sorted(reversible))
    dependencies = _dependency_closure(view, reversible_tuple)
    out_of_scope_tuple = _dedupe_residuals(out_of_scope)
    undecidable_tuple = tuple(sorted(set(undecidable)))

    confirmation_result = _resolve_confirmation(intent, window, ts)
    if isinstance(confirmation_result, BlockedOutcome):
        return confirmation_result
    confirmation_required, confirmation_scope, confirmation_state, cognitive = confirmation_result

    latest = _latest_changes(view, tau)
    expected_post_image: dict[str, str] = {}
    for obj in sorted(set(reversible_tuple) | set(dependencies)):
        change = latest.get(obj)
        if change is not None and change.post_image:
            expected_post_image[obj] = change.post_image
            continue
        deps = view.objects.get(obj)
        if deps is not None and deps.post_image:
            expected_post_image[obj] = deps.post_image

    legs: dict[str, list[str]] = {"session": [], "artifact": []}
    idempotency_by_object: dict[str, str] = {}
    for obj in sorted(set(reversible_tuple) | set(dependencies)):
        change = latest.get(obj)
        if change is not None:
            leg = change.leg
            idempotency_by_object[obj] = matrix[change.capability].idempotency
        elif obj in view.objects:
            leg = view.objects[obj].leg
        else:
            leg = "artifact"
        legs[leg].append(obj)

    caps = {latest[obj].capability for obj in reversible_tuple if obj in latest}
    if not caps and resolution.target_change is not None:
        caps = {resolution.target_change.capability}
    single_capability = next(iter(caps)) if len(caps) == 1 else None

    # P2b / H-4: compact undo re-expands the projection; the model context and
    # the already-spent cost stay OUT_OF_SCOPE and never degrade the verdict.
    if "compact" in caps:
        present_kinds = {residual.kind for residual in out_of_scope}
        extras = [
            residual
            for residual in _compact_out_of_scope(intent)
            if residual.kind not in present_kinds
        ]
        if extras:
            out_of_scope.extend(extras)
            out_of_scope_tuple = _dedupe_residuals(out_of_scope)

    # P2b: declare session-leg operations (abandon / tombstone / re-expand /
    # message restore).  Artifact objects never produce session ops.
    scoped_objects = tuple(sorted(set(reversible_tuple) | set(dependencies)))
    session_ops = _session_operations(latest, scoped_objects, resolution.target_change)

    policy_mode = intent.policy.get("mode")
    if policy_mode is not None:
        mode = policy_mode
    elif intent.kind == UndoKind.ACTION.value and caps & set(capability_keys.CREATIVE_CAPABILITIES):
        mode = Mode.BRANCH.value
    else:
        mode = effective_mode(intent.kind, single_capability)

    target_coverage = tau.coverage
    target_reason = "explicit_checkpoint" if resolution.explicit_node is not None else "auto_latest_safe_ancestor"
    if intent.kind == UndoKind.REDO.value:
        target_reason = "redo_target"
    if undecidable_tuple:
        target_reason = "evidence_gap"
    elif (
        tau.coverage == "partial"
        and bool(intent.policy.get("allow_partial", False))
        and intent.actor == "human"
    ):
        target_reason = "partial_accepted"

    target = {
        "seq": tau.seq,
        "root": tau.root,
        "coverage": target_coverage,
        "reason": target_reason,
    }

    request_key = request_intent_key(
        intent,
        resolution.resolved_scope_ref,
        paths=resolution.selected_paths,
    )
    ukey = undo_key(intent.session_id, target, reversible_tuple, request_key)
    capability_id = "undo:" + _sha(
        {
            "session_id": intent.session_id,
            "kind": intent.kind,
            "target_root": tau.root,
            "target_seq": tau.seq,
            "reversible": list(reversible_tuple),
            "mode": mode,
        }
    )[:32]

    capability_key: Optional[str] = None
    if single_capability is not None:
        request_id = intent.request_id if single_capability in capability_keys.CREATIVE_CAPABILITIES else None
        try:
            capability_key = capability_keys.idempotency_key(
                single_capability,
                intent.session_id,
                reversible_tuple,
                request_id,
            )
        except ValueError:
            capability_key = None

    legs_by_idempotency: dict[str, list[str]] = {}
    for obj in sorted(set(reversible_tuple) | set(dependencies)):
        cls = idempotency_by_object.get(obj, "unknown")
        legs_by_idempotency.setdefault(cls, []).append(obj)

    meta = {
        "resolved_scope_ref": resolution.resolved_scope_ref,
        "request_intent_key": request_key,
        "undo_key": ukey,
        "capability_key": capability_key,
        "capability_key_missing": capability_key is None,
        "capability": single_capability,
        "idempotency_by_object": idempotency_by_object,
        "idempotency_classes": {
            cap: matrix[cap].idempotency for cap in sorted(caps)
        },
        "legs_by_idempotency": {
            key: tuple(value) for key, value in sorted(legs_by_idempotency.items())
        },
        "leg_assignments": {
            obj: ("session" if obj in legs["session"] else "artifact")
            for obj in sorted(set(reversible_tuple) | set(dependencies))
        },
        "undecidable": undecidable_tuple,
        "session_ops": session_ops,
        "cognitive": cognitive,
        "confirmation_state": confirmation_state,
        "mode_source": "policy" if policy_mode is not None else "kind_default",
        "priority": str(intent.policy.get("priority", "normal")),
        "target_reason": target_reason,
        "window": [
            {
                "seq": c.seq,
                "root": c.root,
                "object_ref": c.object_ref,
                "capability": c.capability,
                "effect": c.effect,
            }
            for c in window
        ],
    }

    return UndoPlan(
        v=PLAN_VERSION,
        request_id=intent.request_id,
        session_id=intent.session_id,
        legs={name: tuple(legs[name]) for name in ("session", "artifact")},
        target=target,
        reversible=reversible_tuple,
        dependencies=dependencies,
        out_of_scope=out_of_scope_tuple,
        expected_post_image=expected_post_image,
        capability_id=capability_id,
        mode=mode,
        confirmation_required=confirmation_required,
        confirmation_scope=confirmation_scope,
        meta=meta,
    )


# ---------------------------------------------------------------------------
# Recovery profile (P2a-1 P0-3)
# ---------------------------------------------------------------------------
def default_safe(
    node: CheckpointNode,
    dependency_view: Optional[DependencyView] = None,
) -> bool:
    """``safe(τ)`` oracle 默认实现（纯逻辑；接受依赖视图）。

    安全 = 检查点自身 coverage 完整 **且** 依赖视图全部通过：
    不变量/契约通过、无 in-flight、事件账本一致、coverage 完整、灾后探针通过。
    任何一项为假即不是安全点（Recovery fail-closed）。
    """
    if node.coverage != "complete":
        return False
    if dependency_view is None:
        return True
    return dependency_view.safe_flags()


def recovery_intent_key(
    intent: RecoveryIntent,
    resolved_target: Mapping[str, Any],
) -> str:
    return _sha(
        {
            "session_id": intent.session_id,
            "reason": intent.reason,
            "authority": intent.authority,
            "actor": intent.actor,
            "target_selector": intent.target,
            "target_seq": resolved_target.get("seq"),
            "target_root": resolved_target.get("root"),
            "quarantine": intent.quarantine,
            "policy_version": intent.policy.get("version"),
            "allow_partial": bool(intent.policy.get("allow_partial", False)),
        }
    )


def recovery_key(
    session_id: str,
    target: Mapping[str, Any],
    reversible: Tuple[str, ...],
    request_key: str,
) -> str:
    return _sha(
        {
            "session_id": session_id,
            "target_root": target.get("root"),
            "target_seq": target.get("seq"),
            "reversible": sorted(reversible),
            "request_intent_key": request_key,
        }
    )


def _recovery_window(
    view: CheckpointView,
    tau: CheckpointNode,
) -> Tuple[ChangeRecord, ...]:
    head = view.head
    head_branch = str(head.get("branch_id", "main"))
    head_seq = int(head["seq"])
    rows = []
    for change in view.changes:
        if change.branch_id != tau.branch_id:
            continue
        if change.seq <= tau.seq:
            continue
        if tau.branch_id == head_branch and change.seq > head_seq:
            continue
        rows.append(change)
    return tuple(sorted(rows, key=lambda c: (c.seq, c.root, c.object_ref)))


def compile_recovery(
    intent: Union[RecoveryIntent, Mapping[str, Any]],
    capability_matrix: Optional[Mapping[str, Any]] = None,
    checkpoint_view: Optional[Union[CheckpointView, Mapping[str, Any]]] = None,
    *,
    dependency_view: Optional[Union[DependencyView, Mapping[str, Any]]] = None,
    safe_oracle: Optional[Any] = None,
    ts: str = DETERMINISTIC_TS,
) -> Union[RecoveryPlan, BlockedOutcome]:
    """把 Recovery 意图编译为 ``RecoveryPlan``。

    - ``target=last_safe``：沿 DAG 回溯到最近的 ``safe(τ)``；
    - ``target={seq, root}``：显式目标，仍必须 ``safe(τ)``（除非人类
      ``allow_partial`` 显式接受 partial，与 undo 的显式豁免一致）；
    - scope = 受影响闭包（τ 之后变更对象 + 依赖闭包）；
    - ``quarantine`` 标记随计划传递；不内置风险分级。
    """
    if not isinstance(intent, RecoveryIntent):
        intent = RecoveryIntent.from_mapping(intent)
    if not isinstance(ts, str) or not ts.strip():
        raise IntentError("ts 必须是非空字符串")
    if checkpoint_view is None:
        raise IntentError("checkpoint_view 不能为空")
    view = coerce_view(checkpoint_view)
    matrix = normalize_matrix(capability_matrix) if capability_matrix is not None else build_capability_matrix()
    validate_capability_matrix(matrix)
    if dependency_view is None:
        deps = None
    elif isinstance(dependency_view, DependencyView):
        deps = dependency_view
    else:
        deps = DependencyView.from_mapping(dependency_view)
    oracle = safe_oracle or default_safe

    if intent.v != RECOVERY_INTENT_VERSION:
        return _blocked(
            intent,
            BlockedReason.CONTROL_VERSION_UNSUPPORTED.value,
            {"expected": RECOVERY_INTENT_VERSION, "actual": intent.v},
            ts,
        )
    if intent.reason not in RECOVERY_REASONS:
        raise IntentError(f"非法 recovery.reason: {intent.reason!r}")
    if intent.authority not in RECOVERY_AUTHORITIES:
        raise IntentError(f"非法 recovery.authority: {intent.authority!r}")

    head = view.head
    head_seq = int(head["seq"])
    head_branch = str(head.get("branch_id", "main"))
    allow_partial = bool(intent.policy.get("allow_partial", False))
    if allow_partial and intent.actor != "human":
        raise IntentError("allow_partial=true 仅允许 actor=human")

    target_selector = intent.target
    if target_selector == "last_safe":
        candidates = [
            node
            for node in _ancestors(view)
            if node.seq <= head_seq and bool(oracle(node, deps))
        ]
        if not candidates:
            return _blocked(
                intent,
                BlockedReason.NO_SAFE_CHECKPOINT.value,
                {
                    "target_selector": "last_safe",
                    "head": {"root": head.get("root"), "seq": head_seq},
                    "dependency_view": (
                        {
                            "invariants_ok": deps.invariants_ok,
                            "in_flight": deps.in_flight,
                            "ledger_consistent": deps.ledger_consistent,
                            "coverage_complete": deps.coverage_complete,
                            "probe_ok": deps.probe_ok,
                        }
                        if deps is not None
                        else None
                    ),
                },
                ts,
            )
        tau = max(candidates, key=lambda node: (node.seq, node.root))
        top = [node for node in candidates if node.seq == tau.seq]
        if len(top) > 1:
            same_branch = [node for node in top if node.branch_id == head_branch]
            pool = same_branch or top
            min_root = min(node.root for node in pool)
            top = [node for node in pool if node.root == min_root]
            if len(top) > 1:
                return _blocked(
                    intent,
                    BlockedReason.AMBIGUOUS_TARGET.value,
                    {"seq": tau.seq, "roots": sorted({node.root for node in top})},
                    ts,
                )
            tau = top[0]
    else:
        ref = intent.target
        node = view.node_for(str(ref["root"]), int(ref["seq"]))
        if node is None:
            return _blocked(
                intent,
                BlockedReason.NO_SAFE_CHECKPOINT.value,
                {"checkpoint_ref": dict(ref), "reason": "checkpoint not found"},
                ts,
            )
        safe_ok = bool(oracle(node, deps))
        if not safe_ok and not (allow_partial and intent.actor == "human"):
            return _blocked(
                intent,
                BlockedReason.NO_SAFE_CHECKPOINT.value,
                {"checkpoint_ref": dict(ref), "coverage": node.coverage},
                ts,
            )
        tau = node

    if tau.branch_id != head_branch and not intent.quarantine:
        return _blocked(
            intent,
            BlockedReason.CROSS_BRANCH_REQUIRES_BRANCH.value,
            {"target_branch": tau.branch_id, "head_branch": head_branch},
            ts,
        )

    window = _recovery_window(view, tau)
    reversible: set[str] = set()
    out_of_scope: list[Residual] = []
    undecidable: list[str] = []
    for change in window:
        mapping = matrix[change.capability]
        # Terminal semantics come first: without a tombstone the object cannot
        # be restored, regardless of how its external effect is classified.
        # With a tombstone it IS restorable even when an external irreversible
        # effect is recorded (the latter stays OUT_OF_SCOPE, never blocks).
        if mapping.reversibility == "tombstone_required":
            if not change.tombstone:
                undecidable.append(change.object_ref)
                continue
            if change.effect == "unknown":
                undecidable.append(change.object_ref)
                continue
            reversible.add(change.object_ref)
            if change.effect == "irreversible":
                out_of_scope.append(classify_irreversible(change))
            continue
        if change.effect == "irreversible":
            out_of_scope.append(classify_irreversible(change))
            continue
        if change.effect == "unknown":
            undecidable.append(change.object_ref)
            continue
        reversible.add(change.object_ref)

    reversible_tuple = tuple(sorted(reversible))
    dependencies = _dependency_closure(view, reversible_tuple)
    out_of_scope_tuple = _dedupe_residuals(out_of_scope)
    undecidable_tuple = tuple(sorted(set(undecidable)))

    latest = _latest_changes(view, tau)
    expected_post_image: dict[str, str] = {}
    for obj in sorted(set(reversible_tuple) | set(dependencies)):
        change = latest.get(obj)
        if change is not None and change.post_image:
            expected_post_image[obj] = change.post_image
            continue
        deps_obj = view.objects.get(obj)
        if deps_obj is not None and deps_obj.post_image:
            expected_post_image[obj] = deps_obj.post_image

    legs: dict[str, list[str]] = {"session": [], "artifact": []}
    for obj in sorted(set(reversible_tuple) | set(dependencies)):
        change = latest.get(obj)
        if change is not None:
            leg = change.leg
        elif obj in view.objects:
            leg = view.objects[obj].leg
        else:
            leg = "artifact"
        legs[leg].append(obj)

    caps = {latest[obj].capability for obj in reversible_tuple if obj in latest}
    single_capability = next(iter(caps)) if len(caps) == 1 else None
    mode = (
        Mode.BRANCH.value
        if intent.quarantine or tau.branch_id != head_branch
        else Mode.IN_PLACE.value
    )
    target = {
        "seq": tau.seq,
        "root": tau.root,
        "coverage": tau.coverage,
        "reason": (
            "last_safe"
            if target_selector == "last_safe"
            else "explicit_checkpoint"
        ),
    }
    if undecidable_tuple:
        target["reason"] = "evidence_gap"
    elif allow_partial and tau.coverage == "partial" and intent.actor == "human":
        target["reason"] = "partial_accepted"

    request_key = recovery_intent_key(intent, target)
    rkey = recovery_key(intent.session_id, target, reversible_tuple, request_key)
    capability_id = "recovery:" + _sha(
        {
            "session_id": intent.session_id,
            "reason": intent.reason,
            "authority": intent.authority,
            "target_root": tau.root,
            "target_seq": tau.seq,
            "reversible": list(reversible_tuple),
            "quarantine": intent.quarantine,
        }
    )[:32]

    recovery_meta = {
        "reason": intent.reason,
        "authority": intent.authority,
        "quarantine": intent.quarantine,
        "target_selector": target_selector if target_selector == "last_safe" else "checkpoint_ref",
        "rto_target_ms": intent.policy.get("rto_target_ms"),
    }
    meta = {
        "resolved_target": dict(target),
        "request_intent_key": request_key,
        "recovery_key": rkey,
        "capability": single_capability,
        "undecidable": undecidable_tuple,
        "window": [
            {
                "seq": c.seq,
                "root": c.root,
                "object_ref": c.object_ref,
                "capability": c.capability,
                "effect": c.effect,
            }
            for c in window
        ],
        "dependency_view": (
            {
                "invariants_ok": deps.invariants_ok,
                "in_flight": deps.in_flight,
                "ledger_consistent": deps.ledger_consistent,
                "coverage_complete": deps.coverage_complete,
                "probe_ok": deps.probe_ok,
            }
            if deps is not None
            else None
        ),
    }

    return RecoveryPlan(
        v=RECOVERY_PLAN_VERSION,
        request_id=intent.request_id,
        session_id=intent.session_id,
        legs={name: tuple(legs[name]) for name in ("session", "artifact")},
        target=target,
        reversible=reversible_tuple,
        dependencies=dependencies,
        out_of_scope=out_of_scope_tuple,
        expected_post_image=expected_post_image,
        capability_id=capability_id,
        mode=mode,
        confirmation_required=False,
        confirmation_scope=(),
        recovery=recovery_meta,
        meta=meta,
    )
