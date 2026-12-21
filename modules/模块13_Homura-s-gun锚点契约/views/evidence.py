"""H-09 · Evidence projection (anchor - evidence links, dashed = missing/expired).

Structural facts only: a dashed edge means the anchor has **no** evidence ref, or
the caller explicitly marked the anchor as expired (``expired_claims``).  This
module never evaluates ``valid_until`` semantics itself (no guessing); expiry
verdicts belong to H-07b and are passed in by the caller.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

try:  # package / flat import
    from .common import (
        anchor_node_id,
        cluster_labels,
        cluster_members,
        evidence_coverage,
        evidence_refs,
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
        evidence_coverage,
        evidence_refs,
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


def _evidence_entries(leaf: Any) -> list[dict[str, Any]]:
    entries: list[dict[str, Any]] = []
    for entry in getattr(leaf, "evidence", ()) or ():
        if isinstance(entry, Mapping):
            ref = entry.get("ref")
            if isinstance(ref, str) and ref.strip():
                entries.append({"ref": ref.strip(), "kind": entry.get("kind"), "hash": entry.get("hash")})
    return entries


def build(
    leaves: Sequence[Any],
    constellation: Any,
    *,
    scope: str | None,
    scope_known: bool | None,
    depth: int,
    budget: int,
    hot_keys: frozenset[str] = frozenset(),
    expired_claims: frozenset[str] = frozenset(),
    **_ignored: Any,
) -> ViewGraph:
    root = constellation.root
    members_by_key = cluster_members(leaves, constellation)
    shown, omitted, _truncation = plan_clusters(list(constellation.clusters), budget)
    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []
    emitted: set[str] = set()

    def add_evidence_node(node: GraphNode) -> None:
        if node.node_id in emitted:
            return
        emitted.add(node.node_id)
        nodes.append(node)
    for cluster in shown:
        members = members_by_key.get(cluster.key, ())
        hot = cluster.key in hot_keys
        missing = sum(1 for leaf in members if not evidence_refs(leaf))
        expired = sum(
            1 for leaf in members if str(getattr(leaf, "anchor_id", "")) in expired_claims
        )
        nodes.append(
            GraphNode(
                node_id=f"cluster:{cluster.key}",
                kind="cluster",
                label=cluster.key,
                proof=ProofRef(claim=None, evidence=(), root=root),
                labels=cluster_labels(cluster, members, hot=hot),
                color=severity_of_cluster(cluster),
                impact=int(cluster.members),
                brightness=evidence_coverage(members),
                pulse=hot,
                state=cluster.state.as_dict(),
                attributes={
                    "missing_evidence": missing,
                    "expired_evidence": expired,
                    "critical": bool(cluster.critical),
                },
            )
        )
        if depth < 1:
            continue
        ordered = sorted(members, key=fold_mod.identity_of)
        slice_ = ordered[:budget]
        omitted += max(0, len(ordered) - len(slice_))
        for leaf in slice_:
            anchor_id = anchor_node_id(leaf)
            anchor_has_evidence = bool(evidence_refs(leaf))
            expired_leaf = str(getattr(leaf, "anchor_id", "")) in expired_claims
            node = GraphNode(
                node_id=anchor_id,
                kind="anchor",
                label=str(leaf.anchor_id),
                proof=leaf_proof(leaf, root),
                labels=leaf_labels(leaf),
                color=severity_of_cluster(cluster),
                impact=1,
                brightness=1.0 if anchor_has_evidence else 0.0,
                pulse=hot,
                owner=owner_of(leaf),
                timestamp=str(getattr(leaf, "asserted_at", "")) or None,
                attributes={
                    "scope": str(leaf.scope),
                    "claim_type": str(leaf.claim_type),
                    "status": str(leaf.status),
                    "expired": expired_leaf,
                    "valid_until": dict(getattr(leaf, "valid_until", {}) or {})
                    if depth >= 2
                    else None,
                },
            )
            nodes.append(node)
            edges.append(
                GraphEdge(source=node.node_id, target=f"cluster:{cluster.key}", kind="part_of")
            )
            entries = _evidence_entries(leaf)
            if not entries:
                missing_id = f"evidence-missing:{leaf.anchor_id}@{leaf.generation}"
                add_evidence_node(
                    GraphNode(
                        node_id=missing_id,
                        kind="evidence_missing",
                        label="缺少证据",
                        proof=ProofRef(claim=None, evidence=(), root=root),
                        labels=("evidence", "missing"),
                        color="critical",
                        impact=1,
                        brightness=0.0,
                        attributes={"anchor": anchor_id},
                    )
                )
                edges.append(
                    GraphEdge(source=node.node_id, target=missing_id, kind="evidences", dashed=True)
                )
                continue
            for entry in entries:
                evidence_id = f"evidence:{entry['ref']}"
                attributes: dict[str, Any] = {"ref": entry["ref"], "evidence_kind": entry["kind"]}
                if depth >= 2:
                    attributes["hash"] = entry["hash"]
                add_evidence_node(
                    GraphNode(
                        node_id=evidence_id,
                        kind="evidence",
                        label=entry["ref"],
                        proof=ProofRef(claim=None, evidence=(entry["ref"],), root=root),
                        labels=("evidence",),
                        color="ok",
                        impact=1,
                        brightness=1.0,
                        attributes=attributes,
                    )
                )
                edges.append(
                    GraphEdge(
                        source=node.node_id,
                        target=evidence_id,
                        kind="evidences",
                        dashed=expired_leaf,
                        attributes={"expired": expired_leaf},
                    )
                )
    note = (
        f"还有 {omitted} 个对象未展开"
        if omitted
        else ("当前无簇" if not constellation.clusters else "全部对象已展开")
    )
    return ViewGraph(
        view="evidence",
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
