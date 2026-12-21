"""W3 core interface contract (GL-0 owned; H-07a/H-07b implement).

This module is contracts-only: dataclasses/enums/Protocols, no runtime logic.
Both H-07a and H-07b may import it; neither may edit it (GL-0 owns this file).

Ownership:
  H-07a: commitment.py / merkle.py / scope_order.py / state_vector.py / snapshot.py
  H-07b: tokens.py / rollback.py / valid_until.py
  H-08 (later): core/fold* only
  H-04 (already): core/scopes.yaml
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping, Protocol, Sequence


# ---------------------------------------------------------------------------
# Values / enums (frozen strings; do not rename without GL-0 + spec change)
# ---------------------------------------------------------------------------

I_VALUES = ("intact", "tampered", "unknown")
V_VALUES = ("valid", "suspect", "invalid", "unknown")
C_VALUES = ("complete", "incomplete", "unknown")
S_VALUES = ("settled", "open", "conflict", "unknown")

AUTHORITY_ORDER = ("human", "gn004", "rule_engine", "system_auto")
CLAIM_TYPES = ("closure", "evidence", "coverage", "counter", "craft", "custom")
PROVENANCE_VALUES = ("declared", "structured", "heuristic", "llm")


@dataclass(frozen=True)
class AnchorLeaf:
    """A content-addressed leaf handed to commitment/Merkle/state-vector code."""

    anchor_id: str
    generation: int
    scope: str
    subject_kind: str
    subject_id: str
    claim_type: str
    asserted_status: str
    status: str
    content_hash: str
    body_hash: str
    provenance: str
    asserted_at: str
    claim: Mapping[str, Any] = field(default_factory=dict)
    evidence: tuple[Mapping[str, Any], ...] = ()
    authority: Mapping[str, Any] = field(default_factory=dict)
    valid_until: Mapping[str, Any] = field(default_factory=dict)

    def identity_key(self) -> tuple[str, int]:
        return (self.anchor_id, self.generation)

    def active_key(self) -> tuple[str, str, str, str]:
        """I6 uniqueness key: (scope, subject, claim_type, anchor_id)."""
        return (self.scope, self.subject_kind, self.subject_id, self.claim_type)


@dataclass(frozen=True)
class StateVector:
    """Bounded-lattice state vector; join must be associative/commutative/idempotent."""

    intact: str = "unknown"
    valid: str = "unknown"
    complete: str = "unknown"
    settled: str = "unknown"

    def as_dict(self) -> dict[str, str]:
        return {
            "I": self.intact,
            "V": self.valid,
            "C": self.complete,
            "S": self.settled,
        }


@dataclass(frozen=True)
class Snapshot:
    """Stable, persistable projection snapshot at a seq watermark."""

    seq: int
    as_of: str
    root: str
    leaves: tuple[AnchorLeaf, ...] = ()
    state: StateVector = field(default_factory=StateVector)

    def to_dict(self) -> dict[str, Any]:
        return {
            "seq": self.seq,
            "as_of": self.as_of,
            "root": self.root,
            "state": self.state.as_dict(),
            "leaves": [leaf.__dict__ for leaf in self.leaves],
        }


@dataclass(frozen=True)
class CapabilityToken:
    """Capability token: delegation/revocation/quorum are explicit fields."""

    token_id: str
    actor: str
    capability: str
    scope: str
    evidence_requirement: str = "none"
    expiry: str | None = None
    delegable: bool = False
    revocable: bool = True
    quorum: int = 1
    revoked: bool = False


@dataclass(frozen=True)
class RollbackEpoch:
    """Rollback epoch: never mutates ranking; requires new generation + supersedes."""

    epoch: int
    target_anchor_id: str
    target_generation: int
    reason: str
    created_at: str


@dataclass(frozen=True)
class ValidUntilResult:
    valid: bool
    reason: str
    evaluated_at: str


# ---------------------------------------------------------------------------
# Protocols: H-07a implementation
# ---------------------------------------------------------------------------


class CommitmentBuilder(Protocol):
    def build(self, leaf: AnchorLeaf) -> str: ...
    def verify(self, leaf: AnchorLeaf, commitment: str) -> bool: ...


class MerkleDAG(Protocol):
    def add_leaf(self, leaf: AnchorLeaf) -> str: ...
    def root(self) -> str: ...
    def prove(self, anchor_id: str, generation: int) -> list[dict[str, str]]: ...
    def verify_proof(self, leaf: AnchorLeaf, proof: Sequence[Mapping[str, str]]) -> bool: ...


class ScopeOrder(Protocol):
    def is_within(self, child: str, parent: str) -> bool: ...
    def join(self, left: str, right: str) -> str: ...
    def meet(self, left: str, right: str) -> str: ...


class StateVectorFolder(Protocol):
    def join(self, left: StateVector, right: StateVector) -> StateVector: ...
    def from_leaves(self, leaves: Iterable[AnchorLeaf]) -> StateVector: ...
    def fold(self, vectors: Iterable[StateVector]) -> StateVector: ...


class SnapshotStore(Protocol):
    def write_snapshot(self, snapshot: Snapshot) -> None: ...
    def load_snapshot(self) -> Snapshot | None: ...
    def watermark(self) -> int: ...


# ---------------------------------------------------------------------------
# Protocols: H-07b implementation
# ---------------------------------------------------------------------------


class CapabilityEvaluator(Protocol):
    def issue(self, token: CapabilityToken) -> CapabilityToken: ...
    def delegate(self, token: CapabilityToken, to_actor: str, capability: str) -> CapabilityToken: ...
    def revoke(self, token_id: str, reason: str) -> CapabilityToken: ...
    def check(self, actor: str, capability: str, scope: str, at: str | None = None) -> bool: ...
    def check_with_evidence(
        self,
        actor: str,
        capability: str,
        scope: str,
        evidence_refs: Iterable[str] | None,
        at: str | None = None,
    ) -> bool: ...
    def quorum_ok(self, tokens: Sequence[CapabilityToken], required: int) -> bool: ...


class RollbackEvaluator(Protocol):
    def apply_epoch(self, epoch: RollbackEpoch, leaves: Sequence[AnchorLeaf]) -> list[AnchorLeaf]: ...
    def affected(self, epoch: RollbackEpoch, leaves: Sequence[AnchorLeaf]) -> list[str]: ...


class ValidUntilEvaluator(Protocol):
    def evaluate(self, claim: Mapping[str, Any], context: Mapping[str, Any]) -> ValidUntilResult: ...


__all__ = [
    "I_VALUES", "V_VALUES", "C_VALUES", "S_VALUES",
    "AUTHORITY_ORDER", "CLAIM_TYPES", "PROVENANCE_VALUES",
    "AnchorLeaf", "StateVector", "Snapshot", "CapabilityToken",
    "RollbackEpoch", "ValidUntilResult",
    "CommitmentBuilder", "MerkleDAG", "ScopeOrder", "StateVectorFolder",
    "SnapshotStore", "CapabilityEvaluator", "RollbackEvaluator",
    "ValidUntilEvaluator",
]
