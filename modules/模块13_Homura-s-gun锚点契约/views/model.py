"""H-09 · Graph-ready data model for the five projections.

The model is deliberately UI-agnostic: it carries nodes / typed edges / proof
references / timestamps / owners / state, so a renderer (H-10) can consume it
without re-deriving semantics.  Every node carries an explicit ``ProofRef``
(``claim`` / ``evidence`` / ``root``) so a zero-context reader can follow the
line back to its anchor claim, its evidence refs and the H-07a anchor root.

Nothing in this module hashes, joins or folds: roots and states are handed in
by the H-08 fold (which itself delegates to H-07a).  ``attributes`` never hide
state that the signal layer would need; the flat fields are the contract.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class ProofRef:
    """Proof pointer attached to every node (claim / evidence / anchor root)."""

    claim: str | None = None
    evidence: tuple[str, ...] = ()
    root: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim,
            "evidence": list(self.evidence),
            "root": self.root,
        }


@dataclass(frozen=True)
class GraphNode:
    """One projected object (cluster / anchor / evidence / scope / owner / epoch)."""

    node_id: str
    kind: str
    label: str
    proof: ProofRef = field(default_factory=ProofRef)
    labels: tuple[str, ...] = ()
    color: str | None = None
    impact: int = 0
    brightness: float | None = None
    pulse: bool = False
    owner: str | None = None
    timestamp: str | None = None
    state: Mapping[str, str] | None = None
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.node_id,
            "kind": self.kind,
            "label": self.label,
            "labels": list(self.labels),
            "color": self.color,
            "impact": self.impact,
            "brightness": self.brightness,
            "pulse": self.pulse,
            "owner": self.owner,
            "timestamp": self.timestamp,
            "state": dict(self.state) if self.state else None,
            "proof": self.proof.to_dict(),
            "attributes": dict(self.attributes),
        }


@dataclass(frozen=True)
class GraphEdge:
    """Typed semantic edge (part_of / evidences / owned_by / at_time / ...)."""

    source: str
    target: str
    kind: str
    dashed: bool = False
    attributes: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "target": self.target,
            "kind": self.kind,
            "dashed": self.dashed,
            "attributes": dict(self.attributes),
        }


@dataclass(frozen=True)
class ViewGraph:
    """One ``anchor_view(kind, scope, depth)`` result (graph-ready)."""

    view: str
    scope: str | None
    scope_known: bool | None
    depth: int
    nodes: tuple[GraphNode, ...]
    edges: tuple[GraphEdge, ...]
    root: str | None
    omitted: int
    note: str
    legend: Mapping[str, str]
    budget: int

    @property
    def node_count(self) -> int:
        return len(self.nodes)

    @property
    def edge_count(self) -> int:
        return len(self.edges)

    def node_map(self) -> dict[str, GraphNode]:
        return {node.node_id: node for node in self.nodes}

    def counts_by_kind(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for node in self.nodes:
            counts[node.kind] = counts.get(node.kind, 0) + 1
        return counts

    def render_lines(self) -> tuple[str, ...]:
        """Self-describing lines: every line names kind + claim/evidence/root."""
        lines: list[str] = []
        for node in self.nodes:
            parts = [f"{self.view}/d{self.depth}", node.kind, node.node_id]
            if node.state:
                parts.append(
                    "I={I} V={V} C={C} S={S}".format(**dict(node.state))
                )
            if node.color:
                parts.append(f"color={node.color}")
            parts.append(f"impact={node.impact}")
            if node.brightness is not None:
                parts.append(f"brightness={node.brightness:.2f}")
            if node.pulse:
                parts.append("pulse=hot")
            if node.labels:
                parts.append("labels=" + ",".join(node.labels))
            if node.owner:
                parts.append(f"owner={node.owner}")
            if node.timestamp:
                parts.append(f"at={node.timestamp}")
            parts.append(f"claim={node.proof.claim or '-'}")
            parts.append(
                "evidence=" + (";".join(node.proof.evidence) if node.proof.evidence else "-")
            )
            parts.append(f"root={node.proof.root or '-'}")
            lines.append(" | ".join(parts))
        if self.omitted:
            lines.append(f"还有 {self.omitted} 个对象未展开")
        return tuple(lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "view": self.view,
            "scope": self.scope,
            "scope_known": self.scope_known,
            "depth": self.depth,
            "nodes": [node.to_dict() for node in self.nodes],
            "edges": [edge.to_dict() for edge in self.edges],
            "root": self.root,
            "omitted": self.omitted,
            "note": self.note,
            "legend": dict(self.legend),
            "budget": self.budget,
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "counts_by_kind": self.counts_by_kind(),
            "lines": list(self.render_lines()),
        }


__all__ = ["ProofRef", "GraphNode", "GraphEdge", "ViewGraph"]
