"""H-09 · Constellation projection (default gem view, graph-ready).

Clusters are stars, anchors are gems: ``color`` = state severity, ``impact`` =
member count, ``brightness`` = coverage, ``pulse`` = changed since last ack.
The cluster set and critical predicate come from H-08 ``core.fold`` - this
module never re-clusters, re-joins or re-hashes.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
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
    shown, omitted, _truncation = plan_clusters(list(constellation.clusters), budget)
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    for cluster in shown:
        members = members_by_key.get(cluster.key, ())
        hot = cluster.key in hot_keys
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
                state=cluster.state.as_dict(),
                attributes={
                    "critical": bool(cluster.critical),
                    "critical_reasons": list(cluster.critical_reasons),
                    "quarantined": int(cluster.quarantined),
                    "unknown_scope": bool(cluster.unknown_scope),
                },
            )
        )
        if depth < 1:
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
                color=severity_of_cluster(cluster),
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
                }
                if depth >= 2
                else {"scope": str(leaf.scope)},
            )
            nodes.append(node)
            edges.append(
                GraphEdge(
                    source=node.node_id,
                    target=f"cluster:{cluster.key}",
                    kind="part_of",
                )
            )
    note = (
        f"还有 {omitted} 个对象未展开"
        if omitted
        else ("当前无簇" if not constellation.clusters else "全部对象已展开")
    )
    if depth >= 1:
        edges.extend(build_relation_edges(leaves))
    return ViewGraph(
        view="constellation",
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


def _leaf_relations(leaf: Any) -> tuple[Mapping[str, Any], ...]:
    """Declared claim relations of one leaf (v1 leaves have none)."""
    claim = getattr(leaf, "claim", None)
    if not isinstance(claim, Mapping):
        return ()
    relations = claim.get("relations")
    if not isinstance(relations, (list, tuple)):
        return ()
    return tuple(item for item in relations if isinstance(item, Mapping))


def build_relation_edges(leaves: Sequence[Any]) -> tuple[GraphEdge, ...]:
    """anchor<->anchor edges derived from declared claim relations (v2 only).

    Only the six finite relation types are projected as edges; derived edge
    kinds (``part_of`` / ``at_time`` / ``owned_by`` / ``evidences`` /
    ``shares_source``) are never produced here.  ``dashed`` /
    ``attributes.unresolved`` are the *effective* unresolved state: an explicit
    ``unresolved`` marker or a target outside the current reader set.  v1
    leaves carry no ``relations`` so the 44-document geometry is unchanged.
    """
    known: dict[str, int] = {}
    for leaf in sorted(leaves, key=fold_mod.identity_of):
        anchor_id = str(getattr(leaf, "anchor_id", ""))
        generation = int(getattr(leaf, "generation", 0) or 0)
        known[anchor_id] = max(known.get(anchor_id, generation), generation)
    edges: list[GraphEdge] = []
    seen: set[tuple[str, int, str, str, int, bool]] = set()
    for leaf in sorted(leaves, key=fold_mod.identity_of):
        source = str(getattr(leaf, "anchor_id", ""))
        source_generation = int(getattr(leaf, "generation", 0) or 0)
        for relation in _leaf_relations(leaf):
            relation_type = relation.get("type")
            target = relation.get("target")
            if not isinstance(relation_type, str) or not relation_type:
                continue
            if not isinstance(target, str) or not target:
                continue
            if target == source:  # defensive: validator already rejects self-reference
                continue
            target_generation = relation.get("target_generation")
            if (
                isinstance(target_generation, int)
                and not isinstance(target_generation, bool)
                and target_generation >= 1
            ):
                edge_generation = target_generation
            elif target in known:
                edge_generation = known[target]
            else:
                edge_generation = 0
            unresolved = relation.get("unresolved") is True or target not in known
            key = (source, source_generation, relation_type, target, edge_generation, unresolved)
            if key in seen:
                continue
            seen.add(key)
            edges.append(
                GraphEdge(
                    source=f"anchor:{source}@{source_generation}",
                    target=f"anchor:{target}@{edge_generation}",
                    kind=relation_type,
                    dashed=unresolved,
                    attributes={"relation": True, "unresolved": unresolved},
                )
            )
    return tuple(edges)


__all__ = ["build", "build_relation_edges"]
