"""H-07a · Merkle DAG (content-addressed, append-only, inclusion proofs).

Leaf payload is exactly the spec §5.2 tuple ``(content_hash, generation,
scope, status)``.  The tree is the RFC 6962 construction:

* ``leaf_hash(x) = sha256(0x00 || canonical_leaf_bytes(x))``
* ``node_hash(l, r) = sha256(0x01 || l || r)``
* ``MTH(D[n])`` splits at ``k = largest power of two < n``.

Consequences (all exercised by the H-07a harness):

* leaf / internal hashes are domain-separated, so a promoted odd node cannot
  be confused with a leaf and odd nodes are **carried up unchanged** (no
  ``hash(x || x)`` duplication weakness);
* appending is the only mutation; ``(anchor_id, generation)`` is immutable;
  re-adding the identical leaf is idempotent;
* proofs verify against the current root; wrong root, wrong proof and wrong
  leaf all fail closed.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping, Sequence
from typing import Any

try:  # package / flat import
    from .api import AnchorLeaf
except ImportError:  # pragma: no cover
    from api import AnchorLeaf  # type: ignore

try:
    from .commitment import is_sha256_digest
except ImportError:  # pragma: no cover
    from commitment import is_sha256_digest  # type: ignore


LEAF_PREFIX = b"\x00"
NODE_PREFIX = b"\x01"
HASH_PREFIX = "sha256:"
EMPTY_ROOT = HASH_PREFIX + hashlib.sha256(b"").hexdigest()


class MerkleError(ValueError):
    """Raised on malformed leaves, unknown identities or proof misuse."""


def _require_leaf(leaf: Any) -> None:
    for name in ("anchor_id", "scope", "status"):
        value = getattr(leaf, name, None)
        if not isinstance(value, str) or not value.strip():
            raise MerkleError(f"leaf.{name} must be a non-empty string")
    generation = getattr(leaf, "generation", None)
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise MerkleError("leaf.generation must be a non-negative int")
    digest = getattr(leaf, "content_hash", None)
    if not is_sha256_digest(digest):
        raise MerkleError("leaf.content_hash must be a sha256:<64 lowercase hex> digest")


def leaf_payload(leaf: AnchorLeaf) -> dict[str, Any]:
    _require_leaf(leaf)
    return {
        "content_hash": leaf.content_hash,
        "generation": leaf.generation,
        "scope": leaf.scope,
        "status": leaf.status,
    }


def leaf_payload_bytes(leaf: AnchorLeaf) -> bytes:
    return json.dumps(
        leaf_payload(leaf),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    ).encode("utf-8")


def leaf_hash(leaf: AnchorLeaf) -> str:
    return HASH_PREFIX + hashlib.sha256(LEAF_PREFIX + leaf_payload_bytes(leaf)).hexdigest()


def node_hash(left: str, right: str) -> str:
    if not is_sha256_digest(left) or not is_sha256_digest(right):
        raise MerkleError("node operands must be sha256 digests")
    material = NODE_PREFIX + left.encode("utf-8") + right.encode("utf-8")
    return HASH_PREFIX + hashlib.sha256(material).hexdigest()


def _split_point(count: int) -> int:
    return 1 << ((count - 1).bit_length() - 1)


def _mth(hashes: Sequence[str]) -> str:
    """RFC 6962 Merkle tree hash over an ordered sequence of leaf hashes."""
    count = len(hashes)
    if count == 0:
        return EMPTY_ROOT
    if count == 1:
        return hashes[0]
    k = _split_point(count)
    return node_hash(_mth(hashes[:k]), _mth(hashes[k:]))


def _audit_path(hashes: Sequence[str], index: int) -> list[dict[str, str]]:
    count = len(hashes)
    if count <= 1:
        return []
    k = _split_point(count)
    if index < k:
        rest = _audit_path(hashes[:k], index)
        rest.append({"side": "right", "hash": _mth(hashes[k:])})
        return rest
    rest = _audit_path(hashes[k:], index - k)
    rest.append({"side": "left", "hash": _mth(hashes[:k])})
    return rest


def merkle_root(leaves: Sequence[AnchorLeaf]) -> str:
    """Root for an ordered leaf sequence (used by snapshot validation)."""
    return _mth([leaf_hash(leaf) for leaf in leaves])


def verify_inclusion(
    leaf: AnchorLeaf,
    proof: Sequence[Mapping[str, str]],
    expected_root: str,
) -> bool:
    """Recompute a root from ``leaf`` + ``proof`` and compare (fail-closed)."""
    try:
        _require_leaf(leaf)
        if not is_sha256_digest(expected_root):
            return False
        if isinstance(proof, (str, bytes)) or not isinstance(proof, Sequence):
            return False
        current = leaf_hash(leaf)
        for step in proof:
            if not isinstance(step, Mapping):
                return False
            if set(step.keys()) != {"side", "hash"}:
                return False
            side = step["side"]
            sibling = step["hash"]
            if side not in ("left", "right") or not is_sha256_digest(sibling):
                return False
            current = node_hash(current, sibling) if side == "right" else node_hash(sibling, current)
        return hmac.compare_digest(current, expected_root)
    except (MerkleError, TypeError, ValueError):
        return False


class MerkleDAG:
    """Implementation of `core.api.MerkleDAG` (structural protocol)."""

    def __init__(self) -> None:
        self._leaves: list[AnchorLeaf] = []
        self._hashes: list[str] = []
        self._by_identity: dict[tuple[str, int], str] = {}
        self._root = EMPTY_ROOT

    # -- append only -----------------------------------------------------
    def add_leaf(self, leaf: AnchorLeaf) -> str:
        digest = leaf_hash(leaf)
        identity = (leaf.anchor_id, leaf.generation)
        previous = self._by_identity.get(identity)
        if previous is not None:
            if hmac.compare_digest(previous, digest):
                return digest  # idempotent re-add of the same generation
            raise MerkleError(
                f"immutable generation violated for {identity[0]}@{identity[1]}"
            )
        self._leaves.append(leaf)
        self._hashes.append(digest)
        self._by_identity[identity] = digest
        self._root = _mth(self._hashes)
        return digest

    # -- queries ---------------------------------------------------------
    def root(self) -> str:
        return self._root

    def size(self) -> int:
        return len(self._leaves)

    def __len__(self) -> int:  # pragma: no cover - trivial
        return len(self._leaves)

    def leaves(self) -> tuple[AnchorLeaf, ...]:
        return tuple(self._leaves)

    def contains(self, anchor_id: str, generation: int) -> bool:
        return (anchor_id, generation) in self._by_identity

    def commit_of(self, anchor_id: str, generation: int) -> str:
        try:
            return self._by_identity[(anchor_id, generation)]
        except KeyError as exc:
            raise MerkleError(f"unknown leaf {anchor_id}@{generation}") from exc

    # -- proofs ----------------------------------------------------------
    def prove(self, anchor_id: str, generation: int) -> list[dict[str, str]]:
        try:
            digest = self._by_identity[(anchor_id, generation)]
        except KeyError as exc:
            raise MerkleError(f"unknown leaf {anchor_id}@{generation}") from exc
        index = self._hashes.index(digest)
        return _audit_path(self._hashes, index)

    def verify_proof(
        self, leaf: AnchorLeaf, proof: Sequence[Mapping[str, str]]
    ) -> bool:
        return verify_inclusion(leaf, proof, self._root)


__all__ = [
    "LEAF_PREFIX",
    "NODE_PREFIX",
    "HASH_PREFIX",
    "EMPTY_ROOT",
    "MerkleError",
    "MerkleDAG",
    "leaf_hash",
    "node_hash",
    "leaf_payload",
    "leaf_payload_bytes",
    "merkle_root",
    "verify_inclusion",
]
