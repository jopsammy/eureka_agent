"""H-09 · Responsibility projection (owner/authority grouping, conflicts highlighted).

Owners come from ``authority.kind:actor`` (claim authority, not the asserted-by
actor).  A cluster is flagged ``conflict=True`` when its state is ``conflict``
or when H-07a reports an I6 uniqueness violation among its active members.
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
        has_conflict,
        leaf_labels,
        leaf_proof,
        legend_for,
        owner_of,
        plan_clusters,
        severity_of_cluster,
        severity_of_state,
    )
    from .model import GraphEdge, GraphNode, ProofRef, ViewGraph
except ImportError:  # pragma: no cover
    from views.common import (  # type: ignore
        anchor_node_id,
        cluster_labels,
        cluster_members,
        coverage_fraction,
        has_conflict,
        leaf_labels,
        leaf_proof,
        legend_for,
        owner_of,
        plan_clusters,
        severity_of_cluster,
        severity_of_state,
    )
    from views.model import GraphEdge, GraphNode, ProofRef, ViewGraph  # type: ignore

try:  # package first, flat fallback
    from ..core import fold as fold_mod
    from ..core import state_vector as sv
except ImportError:  # pragma: no cover - flat mode
    from core import fold as fold_mod  # type: ignore
    from core import state_vector as sv  # type: ignore


def build(
    leaves: Sequence[Any],
    constellation: Any,
    *,
    scope: str | None,
    scope_known: bool | None,
    depth: int,
    budget: int,
    hot_keys: frozenset[str] = frozenset(),
    **_ignored: Any,
) -> ViewGraph:
    root = constellation.root
    members_by_key = cluster_members(leaves, constellation)
    by_owner: dict[str, list[Any]] = {}
    for leaf in leaves:
        by_owner.setdefault(owner_of(leaf), []).append(leaf)
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    folder = sv.StateVectorFolder()
    for owner in sorted(by_owner):
        members = by_owner[owner]
        state = folder.from_leaves(tuple(members))
        nodes.append(
            GraphNode(
                node_id=f"owner:{owner}",
                kind="owner",
                label=owner,
                proof=ProofRef(claim=None, evidence=(), root=root),
                labels=("owner",),
                color=severity_of_state(state.as_dict()),
                impact=len(members),
                brightness=coverage_fraction(members),
                owner=owner,
                state=state.as_dict(),
                attributes={"anchor_count": len(members), "authority": owner.split(":", 1)[0]},
            )
        )
    if depth < 1:
        note = "当前无簇" if not constellation.clusters else "摘要视图：仅责任分组"
        return ViewGraph(
            view="responsibility",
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
        conflict = has_conflict(members, cluster)
        cluster_node = GraphNode(
            node_id=f"cluster:{cluster.key}",
            kind="cluster",
            label=cluster.key,
            proof=ProofRef(claim=None, evidence=(), root=root),
            labels=cluster_labels(cluster, members, hot=hot) + (("conflict",) if conflict else ()),
            color="critical" if conflict else severity_of_cluster(cluster),
            impact=int(cluster.members),
            brightness=coverage_fraction(members),
            pulse=hot,
            state=cluster.state.as_dict(),
            attributes={
                "conflict": conflict,
                "critical": bool(cluster.critical),
                "owners": sorted({owner_of(leaf) for leaf in members}),
            },
        )
        nodes.append(cluster_node)
        for owner in sorted({owner_of(leaf) for leaf in members}):
            edges.append(
                GraphEdge(
                    source=cluster_node.node_id,
                    target=f"owner:{owner}",
                    kind="owned_by",
                    attributes={"conflict": conflict},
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
                labels=leaf_labels(leaf) + (("conflict",) if conflict else ()),
                color="critical" if conflict else severity_of_cluster(cluster),
                impact=1,
                brightness=1.0 if leaf_proof(leaf, root).evidence else 0.0,
                pulse=hot,
                owner=owner_of(leaf),
                timestamp=str(getattr(leaf, "asserted_at", "")) or None,
                attributes={
                    "scope": str(leaf.scope),
                    "claim_type": str(leaf.claim_type),
                    "status": str(leaf.status),
                    "generation": int(leaf.generation),
                },
            )
            nodes.append(node)
            edges.append(
                GraphEdge(source=node.node_id, target=cluster_node.node_id, kind="part_of")
            )
            edges.append(
                GraphEdge(
                    source=node.node_id,
                    target=f"owner:{owner_of(leaf)}",
                    kind="owned_by",
                    attributes={"conflict": conflict},
                )
            )
    note = (
        f"还有 {omitted} 个对象未展开"
        if omitted
        else ("当前无簇" if not constellation.clusters else "全部对象已展开")
    )
    return ViewGraph(
        view="responsibility",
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
