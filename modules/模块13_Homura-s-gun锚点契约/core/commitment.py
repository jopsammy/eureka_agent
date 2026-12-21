"""H-07a · Canonical claim commitment (`content_hash`).

Contract (spec §5.2 hash semantics table):

* `content_hash` is computed on the **canonical claim fields** only.
* It excludes document body (`body_hash`) and timestamps (`asserted_at`,
  `authority.decided_at`, wall-clock `valid_until.time`, and any nested
  timestamp-keyed value).
* It is a notary-derived value: it never appears inside the declaration block.
* Same canonical claim -> same digest (idempotent); any semantic claim change
  -> different digest.

Errors are fail-closed: `build()` raises `CommitmentError` on malformed input,
`verify()` returns ``False`` instead of silently approving.
"""

from __future__ import annotations

import hashlib
import hmac
import json
from collections.abc import Mapping, Sequence
from typing import Any

try:  # package import (`core.commitment`) or flat import (`commitment`)
    from .api import AnchorLeaf
except ImportError:  # pragma: no cover - flat import path
    from api import AnchorLeaf  # type: ignore


SCHEMA_TAG = "anchor/v1"
HASH_PREFIX = "sha256:"

# Top-level fields that never enter the commitment.
EXCLUDED_TOP_LEVEL = frozenset(
    {
        "body_hash",
        "content_hash",
        "asserted_at",
        "basis_key",
        "created_at",
        "updated_at",
        "closed_at",
        "anchor_root",
    }
)

# P2-13: timestamp exclusion is a **path whitelist**, not a recursive key
# blacklist.  Only these explicit locations are dropped from the commitment:
# an arbitrary claim field literally named ``time``/``ts`` is claim content and
# is preserved.
TIMESTAMP_PATHS = (
    ("authority", "decided_at"),
    ("valid_until", "time"),
)

# Legacy name kept for import compatibility; it lists the leaf keys addressed
# by ``TIMESTAMP_PATHS`` and is **not** applied recursively any more.
TIMESTAMP_KEYS = frozenset({"asserted_at", "decided_at", "time"})

_REQUIRED_STR_FIELDS = (
    "anchor_id",
    "scope",
    "subject_kind",
    "subject_id",
    "claim_type",
    "asserted_status",
    "status",
    "provenance",
)


class CommitmentError(ValueError):
    """Raised when a leaf cannot be canonicalised into a commitment."""


def _require_leaf(leaf: Any) -> None:
    missing = [name for name in _REQUIRED_STR_FIELDS if not hasattr(leaf, name)]
    if missing:
        raise CommitmentError(f"not an AnchorLeaf: missing {', '.join(missing)}")
    for name in _REQUIRED_STR_FIELDS:
        value = getattr(leaf, name)
        if not isinstance(value, str) or not value.strip():
            raise CommitmentError(f"leaf.{name} must be a non-empty string")
    generation = getattr(leaf, "generation", None)
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise CommitmentError("leaf.generation must be a non-negative int")


def _clean(value: Any) -> Any:
    """Recursively normalise JSON-ish data (no key filtering)."""
    if value is None or isinstance(value, (bool, int)):
        return value
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            raise CommitmentError("non-finite float is not canonicalisable")
        return value
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        out: dict[str, Any] = {}
        for key in value:
            if not isinstance(key, str):
                raise CommitmentError("mapping keys must be strings")
            out[key] = _clean(value[key])
        return out
    if isinstance(value, (list, tuple)):
        return [_clean(item) for item in value]
    raise CommitmentError(f"unsupported value type: {type(value).__name__}")


def _strip_key(mapping: dict[str, Any], key: str) -> dict[str, Any]:
    if key not in mapping:
        return mapping
    return {name: value for name, value in mapping.items() if name != key}


def _canonical_evidence(evidence: Any) -> list[Any]:
    if evidence is None:
        return []
    if isinstance(evidence, (str, bytes)) or not isinstance(evidence, Sequence):
        raise CommitmentError("leaf.evidence must be a sequence of mappings")
    cleaned: list[Any] = []
    for entry in evidence:
        if not isinstance(entry, Mapping):
            raise CommitmentError("each evidence entry must be a mapping")
        cleaned.append(_clean(entry))
    cleaned.sort(
        key=lambda item: json.dumps(
            item, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
    )
    return cleaned


def canonical_claim_fields(leaf: AnchorLeaf) -> dict[str, Any]:
    """Return the canonical, body/timestamp-free claim projection."""
    _require_leaf(leaf)
    claim = _clean(getattr(leaf, "claim", {}) or {})
    authority = _clean(getattr(leaf, "authority", {}) or {})
    valid_until = _clean(getattr(leaf, "valid_until", {}) or {})
    if not isinstance(claim, dict) or not isinstance(authority, dict) or not isinstance(valid_until, dict):
        raise CommitmentError("claim/authority/valid_until must be mappings")
    authority = _strip_key(authority, "decided_at")
    valid_until = _strip_key(valid_until, "time")
    return {
        "schema": SCHEMA_TAG,
        "id": leaf.anchor_id,
        "generation": leaf.generation,
        "scope": leaf.scope,
        "subject": {"kind": leaf.subject_kind, "id": leaf.subject_id},
        "claim_type": leaf.claim_type,
        "asserted_status": leaf.asserted_status,
        "status": leaf.status,
        "provenance": leaf.provenance,
        "claim": claim,
        "evidence": _canonical_evidence(getattr(leaf, "evidence", ())),
        "authority": authority,
        "valid_until": valid_until,
    }


def canonical_bytes(leaf: AnchorLeaf) -> bytes:
    """Stable UTF-8 encoding of the canonical claim projection."""
    payload = canonical_claim_fields(leaf)
    try:
        text = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive
        raise CommitmentError(f"cannot serialise canonical claim: {exc}") from exc
    return text.encode("utf-8")


def content_hash(leaf: AnchorLeaf) -> str:
    """`content_hash` = `sha256:<hex>` over canonical claim fields."""
    return HASH_PREFIX + hashlib.sha256(canonical_bytes(leaf)).hexdigest()


def is_sha256_digest(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith(HASH_PREFIX):
        return False
    body = value[len(HASH_PREFIX) :]
    return len(body) == 64 and all(ch in "0123456789abcdef" for ch in body)


class CommitmentBuilder:
    """Implementation of `core.api.CommitmentBuilder` (structural protocol)."""

    def build(self, leaf: AnchorLeaf) -> str:
        return content_hash(leaf)

    def verify(self, leaf: AnchorLeaf, commitment: str) -> bool:
        if not isinstance(commitment, str) or not commitment:
            return False
        try:
            expected = self.build(leaf)
        except CommitmentError:
            return False
        return hmac.compare_digest(expected, commitment)


# Convenience module-level protocol implementations (single, stateless builder).
_DEFAULT = CommitmentBuilder()


def build(leaf: AnchorLeaf) -> str:
    return _DEFAULT.build(leaf)


def verify(leaf: AnchorLeaf, commitment: str) -> bool:
    return _DEFAULT.verify(leaf, commitment)


__all__ = [
    "SCHEMA_TAG",
    "HASH_PREFIX",
    "EXCLUDED_TOP_LEVEL",
    "TIMESTAMP_KEYS",
    "TIMESTAMP_PATHS",
    "CommitmentError",
    "CommitmentBuilder",
    "canonical_claim_fields",
    "canonical_bytes",
    "content_hash",
    "is_sha256_digest",
    "build",
    "verify",
]
