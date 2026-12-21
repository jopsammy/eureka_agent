"""H-09 · Shared vocabulary for the signal layer + five projections.

Single source for: view kinds, depth semantics, push boundaries, the fail-closed
error type, scope filtering, cluster budgeting and the label/coverage helpers.

Everything here is *presentation vocabulary* only.  No root/state algorithm is
implemented: clusters come from H-08 ``core.fold`` and states from H-07a
``core.state_vector`` (fallback: the H-08 cluster state, never a new join).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

try:  # package import first (``模块13_...views.*``), flat fallback (``sys.path=M``)
    from ..core import fold as fold_mod
    from ..core import state_vector as sv
    from ..core.api import AnchorLeaf
except ImportError:  # pragma: no cover - flat mode
    from core import fold as fold_mod  # type: ignore
    from core import state_vector as sv  # type: ignore
    from core.api import AnchorLeaf  # type: ignore


VIEW_KINDS = ("constellation", "task", "evidence", "time", "responsibility")
DEPTHS = (0, 1, 2)
BOUNDARIES = ("session_start", "session_resume", "pre_closure", "pre_high_risk")

DEPTH_LEGEND = {
    0: "摘要：仅簇/分组节点，不含成员明细",
    1: "展开：簇 + 成员引用（受预算约束，超出时说『还有 K 个』）",
    2: "明细：簇 + 每个锚点的证明字段（受预算约束，超出时说『还有 K 个』）",
}

FIELD_LEGEND = {
    "color": "节点状态色：ok=全部可支持 / warn=未验证或未闭合 / critical=关键或受损 / unknown=未知",
    "impact": "影响面（簇成员数或分组规模）",
    "brightness": "覆盖度 0..1（有证据/已支持的比例）",
    "pulse": "true=相对上次确认已变化（hot）；pull 由调用方传入 hot_keys，不自行判定",
    "dashed": "true=证据缺失或调用方标记过期（不猜时效）",
    "proof.claim": "锚点 claim id；簇/分组节点无单一 claim 时为 null",
    "proof.evidence": "证据引用列表（文件/事件 ref）",
    "proof.root": "H-07a MerkleDAG 锚点根（单一来源；本层不另立根）",
    "depth": "0=摘要 / 1=展开 / 2=明细",
}

LEGACY_STATUSES = frozenset({"archived", "superseded", "retracted"})
CONFLICT_SENTINEL = "conflict"


class SignalError(ValueError):
    """Raised on illegal signal API input (fail-closed, precise message)."""


def normalize_kind(kind: Any) -> str:
    if not isinstance(kind, str):
        raise SignalError(f"kind must be a string, got {type(kind).__name__}")
    key = kind.strip().lower()
    if key not in VIEW_KINDS:
        raise SignalError(f"unknown view kind '{kind}'; allowed={list(VIEW_KINDS)}")
    return key


def normalize_depth(depth: Any) -> int:
    if isinstance(depth, bool) or not isinstance(depth, int):
        raise SignalError(f"depth must be 0/1/2, got {type(depth).__name__}")
    if depth not in DEPTHS:
        raise SignalError(f"depth must be 0/1/2, got {depth}")
    return depth


def normalize_boundary(boundary: Any) -> str:
    if not isinstance(boundary, str):
        raise SignalError(f"boundary must be a string, got {type(boundary).__name__}")
    key = boundary.strip().lower()
    if key not in BOUNDARIES:
        raise SignalError(f"unknown push boundary '{boundary}'; allowed={list(BOUNDARIES)}")
    return key


def normalize_budget(budget: Any) -> int:
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise SignalError("budget must be a non-negative int")
    return budget


# ---------------------------------------------------------------------------
# scope filtering
# ---------------------------------------------------------------------------


def scope_filter(
    leaves: Sequence[AnchorLeaf],
    scope: str | None,
    order: Any | None,
) -> tuple[tuple[AnchorLeaf, ...], bool | None]:
    """Filter to anchors *within* ``scope`` (registry partial order).

    ``scope=None`` keeps everything.  A registered scope keeps every anchor
    whose scope is that scope or a descendant (``order.is_within``); this is the
    jurisdiction meaning of "view for this scope", not string prefix guessing.
    An unregistered scope falls back to exact (normalised) scope equality and
    reports ``scope_known=False`` - it never silently widens the result.
    """
    if scope is None:
        return tuple(leaves), None
    if not isinstance(scope, str) or not scope.strip():
        raise SignalError("scope must be a non-empty string or None")
    requested = scope.strip()
    known: bool | None = None
    if order is not None:
        try:
            known = bool(order.known(requested))
        except Exception:  # noqa: BLE001 - unreadable registry is "unknown", not fatal
            known = None
    if known:
        def within(leaf: AnchorLeaf) -> bool:
            try:
                return bool(order.is_within(leaf.scope, requested))
            except Exception:  # noqa: BLE001 - unknown leaf scope is simply out of scope
                return False

        kept = tuple(leaf for leaf in leaves if within(leaf))
        return kept, True
    try:
        try:
            from ..core.scope_order import normalize_scope
        except ImportError:  # pragma: no cover - flat mode
            from core.scope_order import normalize_scope  # type: ignore

        target = normalize_scope(requested)
        kept = tuple(leaf for leaf in leaves if normalize_scope(leaf.scope) == target)
    except Exception:  # noqa: BLE001 - no registry at all: exact string match
        kept = tuple(leaf for leaf in leaves if str(leaf.scope).strip() == requested)
    return kept, known


# ---------------------------------------------------------------------------
# cluster helpers (H-08 is the single source of clusters / critical / state)
# ---------------------------------------------------------------------------


def cluster_members(
    leaves: Sequence[AnchorLeaf], constellation: Any
) -> dict[str, tuple[AnchorLeaf, ...]]:
    """Group the caller-provided active leaves with H-08's own key format."""
    fmt = getattr(constellation, "format", None)
    grouped = fold_mod.group_leaves(tuple(leaves), fmt)
    return {key: members for key, (_scope, _claim_type, members) in grouped.items()}


def plan_clusters(
    clusters: Sequence[Any], budget: int
) -> tuple[tuple[Any, ...], int, str]:
    """Bounded cluster selection: critical clusters bypass the budget."""
    critical = sorted(
        (cluster for cluster in clusters if cluster.critical), key=lambda c: c.key
    )
    rest = sorted(
        (cluster for cluster in clusters if not cluster.critical),
        key=lambda c: (-fold_mod.severity_score(c.state), c.key),
    )
    room = max(0, budget - len(critical))
    shown = tuple(critical + rest[:room])
    omitted = len(clusters) - len(shown)
    if len(critical) > budget:
        truncation = "critical_over_budget"
    elif omitted:
        truncation = "budget"
    else:
        truncation = "none"
    return shown, omitted, truncation


def severity_of_cluster(cluster: Any) -> str:
    state = cluster.state
    if cluster.critical:
        return "critical"
    if (
        str(state.intact) == "unknown"
        or str(state.valid) == "unknown"
        or str(state.settled) == "unknown"
        or str(state.valid).startswith(("suspect", "invalid"))
        or str(state.settled).startswith(("open", "conflict"))
        or str(state.complete).startswith("incomplete")
    ):
        return "warn"
    return "ok"


def severity_of_state(state: Mapping[str, str] | None) -> str:
    if not state:
        return "unknown"
    if state.get("I") == "tampered" or str(state.get("V", "")).startswith("invalid"):
        return "critical"
    if (
        str(state.get("V", "")).startswith("suspect")
        or str(state.get("S", "")).startswith(("open", "conflict"))
        or str(state.get("C", "")).startswith("incomplete")
        or state.get("V") == "unknown"
        or state.get("S") == "unknown"
    ):
        return "warn"
    return "ok"


def coverage_fraction(members: Sequence[AnchorLeaf]) -> float:
    if not members:
        return 0.0
    supported = sum(
        1
        for leaf in members
        if str(getattr(leaf, "asserted_status", "")).strip().lower() in sv.V_VALID_ASSERTIONS
    )
    return round(supported / len(members), 4)


def evidence_coverage(members: Sequence[AnchorLeaf]) -> float:
    if not members:
        return 0.0
    with_evidence = sum(
        1 for leaf in members if tuple(getattr(leaf, "evidence", ()) or ())
    )
    return round(with_evidence / len(members), 4)


def evidence_refs(leaf: AnchorLeaf) -> tuple[str, ...]:
    refs: list[str] = []
    for entry in getattr(leaf, "evidence", ()) or ():
        if isinstance(entry, Mapping):
            ref = entry.get("ref")
            if isinstance(ref, str) and ref.strip():
                refs.append(ref.strip())
    return tuple(refs)


def authority_kind(leaf: AnchorLeaf) -> str:
    authority = getattr(leaf, "authority", None)
    if isinstance(authority, Mapping):
        kind = authority.get("kind")
        if isinstance(kind, str) and kind.strip():
            return kind.strip()
    return "unknown"


def owner_of(leaf: AnchorLeaf) -> str:
    """Owner label: ``authority.kind:actor`` (fallback ``unknown:unknown``)."""
    authority = getattr(leaf, "authority", None)
    if isinstance(authority, Mapping):
        kind = authority.get("kind")
        actor = authority.get("actor")
        if isinstance(kind, str) and kind.strip():
            kind = kind.strip()
            actor_text = actor.strip() if isinstance(actor, str) and actor.strip() else "unknown"
            return f"{kind}:{actor_text}"
    return "unknown:unknown"


def leaf_labels(leaf: AnchorLeaf) -> tuple[str, ...]:
    labels: list[str] = []
    claim_type = str(getattr(leaf, "claim_type", "")).strip()
    if claim_type:
        labels.append(claim_type)
    status = str(getattr(leaf, "status", "")).strip().lower()
    labels.append("legacy" if status in LEGACY_STATUSES else "active")
    authority = authority_kind(leaf)
    if authority != "unknown":
        labels.append(authority)
    return tuple(labels)


def cluster_labels(
    cluster: Any,
    members: Sequence[AnchorLeaf],
    *,
    hot: bool = False,
) -> tuple[str, ...]:
    labels: list[str] = [str(cluster.claim_type)] if str(cluster.claim_type) else []
    statuses = {str(getattr(leaf, "status", "")).strip().lower() for leaf in members}
    labels.append("legacy" if statuses and statuses <= LEGACY_STATUSES else "active")
    authorities = sorted({authority_kind(leaf) for leaf in members} - {"unknown"})
    labels.extend(authorities)
    labels.append("hot" if hot else "cold")
    if cluster.critical:
        labels.append("critical")
    return tuple(dict.fromkeys(labels))


def is_legacy(leaf: AnchorLeaf) -> bool:
    return str(getattr(leaf, "status", "")).strip().lower() in LEGACY_STATUSES


def has_conflict(members: Sequence[AnchorLeaf], cluster: Any | None = None) -> bool:
    if cluster is not None and str(cluster.state.settled).startswith(CONFLICT_SENTINEL):
        return True
    return bool(sv.uniqueness_violations(tuple(members)))


def root_of(constellation: Any) -> str | None:
    return getattr(constellation, "root", None)


def legend_for(depth: int) -> dict[str, str]:
    legend = dict(FIELD_LEGEND)
    legend["depth"] = DEPTH_LEGEND[depth]
    return legend


def leaf_proof(leaf: AnchorLeaf, root: str | None) -> "ProofRef":
    from .model import ProofRef

    return ProofRef(
        claim=str(getattr(leaf, "anchor_id", "")) or None,
        evidence=evidence_refs(leaf),
        root=root,
    )


def anchor_node_id(leaf: AnchorLeaf) -> str:
    return f"anchor:{getattr(leaf, 'anchor_id', '')}@{getattr(leaf, 'generation', 0)}"


__all__ = [
    "VIEW_KINDS",
    "DEPTHS",
    "BOUNDARIES",
    "DEPTH_LEGEND",
    "FIELD_LEGEND",
    "LEGACY_STATUSES",
    "SignalError",
    "normalize_kind",
    "normalize_depth",
    "normalize_boundary",
    "normalize_budget",
    "scope_filter",
    "cluster_members",
    "plan_clusters",
    "severity_of_cluster",
    "severity_of_state",
    "coverage_fraction",
    "evidence_coverage",
    "evidence_refs",
    "authority_kind",
    "owner_of",
    "leaf_labels",
    "cluster_labels",
    "is_legacy",
    "has_conflict",
    "root_of",
    "legend_for",
    "leaf_proof",
    "anchor_node_id",
]
