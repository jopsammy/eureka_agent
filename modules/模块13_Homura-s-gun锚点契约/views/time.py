"""H-09 · Time projection (timeline + rollback epochs).

Timestamps are the anchors' ``asserted_at`` (claim time, not decision time);
ordering is ``(asserted_at, anchor_id, generation)`` so the timeline is stable
and replayable.  Rollback epochs are supplied by the caller (H-07b) - this view
never invents rollback events.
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
        severity_of_cluster,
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
        severity_of_cluster,
    )
    from views.model import GraphEdge, GraphNode, ProofRef, ViewGraph  # type: ignore

try:  # package first, flat fallback
    from ..core import fold as fold_mod
except ImportError:  # pragma: no cover - flat mode
    from core import fold as fold_mod  # type: ignore


def _ts(leaf: Any) -> str:
    value = getattr(leaf, "asserted_at", "")
    return str(value) if value else ""


def _epoch_node(epoch: Any, root: str | None) -> GraphNode:
    epoch_id = f"epoch:{epoch.epoch}"
    return GraphNode(
        node_id=epoch_id,
        kind="rollback_epoch",
        label=f"rollback-epoch-{epoch.epoch}",
        proof=ProofRef(
            claim=f"{epoch.target_anchor_id}@{epoch.target_generation}",
            evidence=(),
            root=root,
        ),
        labels=("rollback",),
        color="critical",
        impact=1,
        timestamp=str(epoch.created_at) or None,
        attributes={
            "epoch": int(epoch.epoch),
            "reason": str(epoch.reason),
            "target_anchor_id": str(epoch.target_anchor_id),
            "target_generation": int(epoch.target_generation),
        },
    )


def build(
    leaves: Sequence[Any],
    constellation: Any,
    *,
    scope: str | None,
    scope_known: bool | None,
    depth: int,
    budget: int,
    hot_keys: frozenset[str] = frozenset(),
    rollback_epochs: Sequence[Any] = (),
    **_ignored: Any,
) -> ViewGraph:
    root = constellation.root
    members_by_key = cluster_members(leaves, constellation)
    shown, omitted, _truncation = plan_clusters(list(constellation.clusters), budget)
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    timeline: list[tuple[str, str]] = []

    for epoch in rollback_epochs:
        nodes.append(_epoch_node(epoch, root))

    ordered_clusters = sorted(
        shown,
        key=lambda cluster: (
            max((_ts(leaf) for leaf in members_by_key.get(cluster.key, ())), default=""),
            cluster.key,
        ),
    )
    for cluster in ordered_clusters:
        members = members_by_key.get(cluster.key, ())
        hot = cluster.key in hot_keys
        stamps = sorted(_ts(leaf) for leaf in members if _ts(leaf))
        nodes.append(
            GraphNode(
                node_id=f"cluster:{cluster.key}",
                kind="cluster",
                label=cluster.key,
                proof=ProofRef(claim=None, evidence=(), root=root),
                labels=cluster_labels(cluster, members, hot=hot),
                color=severity_of_cluster(cluster),
                impact=int(cluster.members),
                brightness=coverage_fraction(members),
                pulse=hot,
                timestamp=stamps[-1] if stamps else None,
                state=cluster.state.as_dict(),
                attributes={
                    "first_asserted_at": stamps[0] if stamps else None,
                    "last_asserted_at": stamps[-1] if stamps else None,
                    "critical": bool(cluster.critical),
                },
            )
        )
        if depth < 1:
            continue
        ordered = sorted(
            members,
            key=lambda leaf: (_ts(leaf), str(getattr(leaf, "anchor_id", "")), int(leaf.generation)),
        )
        slice_ = ordered[:budget]
        omitted += max(0, len(ordered) - len(slice_))
        for leaf in slice_:
            node_id = anchor_node_id(leaf)
            node = GraphNode(
                node_id=node_id,
                kind="anchor",
                label=str(leaf.anchor_id),
                proof=leaf_proof(leaf, root),
                labels=leaf_labels(leaf),
                color=severity_of_cluster(cluster),
                impact=1,
                brightness=1.0 if leaf_proof(leaf, root).evidence else 0.0,
                pulse=hot,
                owner=owner_of(leaf),
                timestamp=_ts(leaf) or None,
                attributes={
                    "scope": str(leaf.scope),
                    "claim_type": str(leaf.claim_type),
                    "status": str(leaf.status),
                    "generation": int(leaf.generation),
                    "claim_time": _ts(leaf) or None,
                },
            )
            nodes.append(node)
            edges.append(
                GraphEdge(source=node_id, target=f"cluster:{cluster.key}", kind="part_of")
            )
            timeline.append((_ts(leaf), node_id))

    timeline.sort(key=lambda item: (item[0] or "\uffff", item[1]))
    for previous, current in zip(timeline, timeline[1:]):
        edges.append(GraphEdge(source=previous[1], target=current[1], kind="at_time"))

    present = {node.node_id for node in nodes}
    for epoch in rollback_epochs:
        epoch_id = f"epoch:{epoch.epoch}"
        target = f"anchor:{epoch.target_anchor_id}@{epoch.target_generation}"
        if target in present:
            edges.append(GraphEdge(source=epoch_id, target=target, kind="rollback"))
        else:
            resolved_id = f"anchor-ref:{epoch.target_anchor_id}@{epoch.target_generation}"
            if resolved_id not in present:
                nodes.append(
                    GraphNode(
                        node_id=resolved_id,
                        kind="anchor_ref",
                        label=str(epoch.target_anchor_id),
                        proof=ProofRef(
                            claim=f"{epoch.target_anchor_id}@{epoch.target_generation}",
                            evidence=(),
                            root=root,
                        ),
                        labels=("rollback", "unresolved"),
                        color="unknown",
                        attributes={"resolved": False},
                    )
                )
                present.add(resolved_id)
            edges.append(GraphEdge(source=epoch_id, target=resolved_id, kind="rollback"))

    note = (
        f"还有 {omitted} 个对象未展开"
        if omitted
        else ("当前无簇" if not constellation.clusters else "全部对象已展开")
    )
    return ViewGraph(
        view="time",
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
