"""H-09 · Task projection (scope DAG + roll-up).

One node per scope that actually appears in the active leaf set; ``part_of``
edges follow the H-04 registry partial order (never a guessed string prefix),
and each scope node carries the roll-up state computed by H-07a
``StateVectorFolder.from_leaves`` over the anchors within that scope.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

try:  # package / flat import
    from .common import (
        anchor_node_id,
        cluster_labels,
        cluster_members,
        coverage_fraction,
        leaf_labels,
        leaf_proof,
        legend_for,
        owner_of,
        plan_clusters,
        severity_of_state,
    )
    from .model import GraphEdge, GraphNode, ProofRef, ViewGraph
except ImportError:  # pragma: no cover
    from views.common import (  # type: ignore
        anchor_node_id,
        cluster_labels,
        cluster_members,
        coverage_fraction,
        leaf_labels,
        leaf_proof,
        legend_for,
        owner_of,
        plan_clusters,
        severity_of_state,
    )
    from views.model import GraphEdge, GraphNode, ProofRef, ViewGraph  # type: ignore

try:  # package first, flat fallback
    from ..core import fold as fold_mod
    from ..core import state_vector as sv
except ImportError:  # pragma: no cover - flat mode
    from core import fold as fold_mod  # type: ignore
    from core import state_vector as sv  # type: ignore


def _rollup(leaves: Sequence[Any]) -> Any:
    return sv.StateVectorFolder().from_leaves(tuple(leaves))


def _parent_edges(scope_names: Sequence[str], order: Any | None) -> list[tuple[str, str]]:
    """Direct ``part_of`` edges inside the DAG of scopes present in the view."""
    if order is None or len(scope_names) < 2:
        return []

    def within(child: str, parent: str) -> bool:
        try:
            return bool(order.is_within(child, parent))
        except Exception:  # noqa: BLE001 - unregistered scope: no jurisdiction edge
            return False

    edges: list[tuple[str, str]] = []
    names = list(scope_names)
    for child in names:
        for parent in names:
            if child == parent or not within(child, parent):
                continue
            intermediate = any(
                other not in (child, parent)
                and within(child, other)
                and within(other, parent)
                for other in names
            )
            if not intermediate:
                edges.append((child, parent))
    return edges


def build(
    leaves: Sequence[Any],
    constellation: Any,
    *,
    scope: str | None,
    scope_known: bool | None,
    depth: int,
    budget: int,
    hot_keys: frozenset[str] = frozenset(),
    order: Any | None = None,
    **_ignored: Any,
) -> ViewGraph:
    root = constellation.root
    members_by_key = cluster_members(leaves, constellation)
    by_scope: dict[str, list[Any]] = {}
    for leaf in leaves:
        by_scope.setdefault(str(leaf.scope), []).append(leaf)
    scope_names = sorted(by_scope)
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    live_edges = _parent_edges(scope_names, order)
    edge_targets: dict[str, set[str]] = {}
    for child, parent in live_edges:
        edge_targets.setdefault(child, set()).add(parent)
    for name in scope_names:
        members = by_scope[name]
        state = _rollup(members)
        known = None if order is None else bool(order.known(name))
        record = {
            "scope": name,
            "registered": known,
            "anchor_count": len(members),
            "children": sorted(child for child, parent in live_edges if parent == name),
        }
        nodes.append(
            GraphNode(
                node_id=f"scope:{name}",
                kind="scope",
                label=name,
                proof=ProofRef(claim=None, evidence=(), root=root),
                labels=("legacy",) if all(
                    str(getattr(m, "status", "")).strip().lower()
                    in {"archived", "superseded", "retracted"}
                    for m in members
                ) else ("active",),
                color="unknown" if known is False else severity_of_state(state.as_dict()),
                impact=len(members),
                brightness=coverage_fraction(members),
                pulse=any(
                    constellation.format.key(name, getattr(m, "claim_type", "")) in hot_keys
                    for m in members
                ),
                state=state.as_dict(),
                attributes=record,
            )
        )
        for parent in sorted(edge_targets.get(name, ())):
            edges.append(
                GraphEdge(
                    source=f"scope:{name}",
                    target=f"scope:{parent}",
                    kind="part_of",
                )
            )
    if depth < 1:
        note = "当前无簇" if not constellation.clusters else "摘要视图：仅范围节点"
        return ViewGraph(
            view="task",
            scope=scope,
            scope_known=scope_known,
            depth=depth,
            nodes=tuple(nodes),
            edges=tuple(edges),
            root=root,
            omitted=0,
            note=note,
            legend=legend_for(depth),
            budget=budget,
        )

    shown, omitted, _truncation = plan_clusters(list(constellation.clusters), budget)
    for cluster in shown:
        members = members_by_key.get(cluster.key, ())
        hot = cluster.key in hot_keys
        cluster_node = GraphNode(
            node_id=f"cluster:{cluster.key}",
            kind="cluster",
            label=cluster.key,
            proof=ProofRef(claim=None, evidence=(), root=root),
            labels=cluster_labels(cluster, members, hot=hot),
            color=severity_of_state(cluster.state.as_dict()),
            impact=int(cluster.members),
            brightness=coverage_fraction(members),
            pulse=hot,
            state=cluster.state.as_dict(),
            attributes={
                "critical": bool(cluster.critical),
                "critical_reasons": list(cluster.critical_reasons),
                "scope_node": f"scope:{cluster.scope}",
            },
        )
        nodes.append(cluster_node)
        if f"scope:{cluster.scope}" in {node.node_id for node in nodes}:
            edges.append(
                GraphEdge(
                    source=cluster_node.node_id,
                    target=f"scope:{cluster.scope}",
                    kind="refines",
                )
            )
        if depth < 2:
            continue
        ordered = sorted(members, key=fold_mod.identity_of)
        slice_ = ordered[:budget]
        omitted += max(0, len(ordered) - len(slice_))
        for leaf in slice_:
            node = GraphNode(
                node_id=anchor_node_id(leaf),
                kind="anchor",
                label=str(leaf.anchor_id),
                proof=leaf_proof(leaf, root),
                labels=leaf_labels(leaf),
                color=severity_of_state(cluster.state.as_dict()),
                impact=1,
                brightness=1.0 if leaf_proof(leaf, root).evidence else 0.0,
                pulse=hot,
                owner=owner_of(leaf),
                timestamp=str(getattr(leaf, "asserted_at", "")) or None,
                attributes={
                    "scope": str(leaf.scope),
                    "claim_type": str(leaf.claim_type),
                    "status": str(leaf.status),
                    "asserted_status": str(leaf.asserted_status),
                    "generation": int(leaf.generation),
                },
            )
            nodes.append(node)
            edges.append(
                GraphEdge(source=node.node_id, target=cluster_node.node_id, kind="part_of")
            )
    note = (
        f"还有 {omitted} 个对象未展开"
        if omitted
        else ("当前无簇" if not constellation.clusters else "全部对象已展开")
    )
    return ViewGraph(
        view="task",
        scope=scope,
        scope_known=scope_known,
        depth=depth,
        nodes=tuple(nodes),
        edges=tuple(edges),
        root=root,
        omitted=omitted,
        note=note,
        legend=legend_for(depth),
        budget=budget,
    )


__all__ = ["build"]
