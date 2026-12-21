"""Explicit retired-carrier manifest (f37 drift repair, WP2b single owner).

Why this module exists
----------------------
``F701_eureka-prokaryon@v2`` was replaced by ``@v3`` but must **not** be edited
in place (spec 5.1 M4b: byte-frozen retired carrier).  The v2 claims still say
``status=declared`` and ``state_vector`` has no ``supersedes`` chain resolver,
so without an explicit manifest the retired document would keep counting as an
active claim and collide with ``@v3`` on the same I6 key.  The manifest is the
only place that states "this carrier is retired"; both ``core.state_vector``
and ``core.fold`` consult it through :func:`is_retired_leaf`.

Discipline (spec 5.1 / 2.5)
---------------------------
* **Explicit, never a pattern.**  Every entry names one document path, its
  successor, the original hash, the reason and the as-of date.  There is no
  glob, suffix or prefix matching anywhere in this module.
* **Single point.**  ``RETIRED_CARRIERS`` is defined and read only here; every
  consumer imports the function, never the table.  A retired hit is
  informational (``AH-RETIRED-MANIFEST``) and is never a block/violation.
* **Paths outside the manifest are untouched.**  A leaf that merely resembles
  a manifest entry (other ``anchor_id`` or other ``generation``) keeps the
  normal judgement.
* **Read-only.**  Nothing here writes ``.anchors``; the retired file stays
  byte-identical.

Leaf-side projection
--------------------
``core.api.AnchorLeaf`` deliberately carries no carrier path (frozen contract,
no shape change allowed by WP2b).  Therefore each entry also lists the exact
``(anchor_id, generation)`` identities of its claims, transcribed from the
same document.  Matching order is:

1. carrier path carried by the leaf (``claim.carrier_path`` /
   ``claim.document_path`` / ``claim.source_path`` / ``claim.path``) — this is
   what the validator side sees;
2. else the explicit identity tuple above (leaf side).

Both branches compare against the same single manifest entry, so there is still
exactly one definition point and no second source of "retired" truth.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

# ``core/`` -> module dir -> ``modules/`` -> repository root
REPO_ROOT: Final = Path(__file__).resolve().parents[3]

CARRIER_PATH_KEYS: Final = ("carrier_path", "document_path", "source_path", "path")


@dataclass(frozen=True)
class RetiredCarrier:
    """One explicitly retired carrier document (never a pattern)."""

    path: str
    successor_path: str
    successor_generation: int
    original_sha256: str
    original_body_hash: str
    reason: str
    as_of: str
    identities: tuple[tuple[str, int], ...]

    def matches_path(self, candidate: object) -> bool:
        return normalize_path(candidate) == normalize_path(self.path)

    def matches_leaf(self, leaf: object) -> bool:
        carrier = leaf_carrier_path(leaf)
        if carrier is not None:
            return self.matches_path(carrier)
        identity = (str(getattr(leaf, "anchor_id", "")), int(getattr(leaf, "generation", 0)))
        return identity in self.identities

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "successor_path": self.successor_path,
            "successor_generation": self.successor_generation,
            "original_sha256": self.original_sha256,
            "original_body_hash": self.original_body_hash,
            "reason": self.reason,
            "as_of": self.as_of,
            "identities": [list(item) for item in self.identities],
        }


RETIRED_CARRIERS: Final = (
    RetiredCarrier(
        path=".eureka/.anchors/specs/F701_eureka-prokaryon@v2/F701_ANCHOR.md",
        successor_path=".eureka/.anchors/specs/F701_eureka-prokaryon@v3/F701_ANCHOR.md",
        successor_generation=2,
        original_sha256="1657001b6f59729c63a9e2858dd4b912031aec555b5cd629a232328efd446af2",
        original_body_hash="sha256:9dbc2a0b3d9046d0c398e27da76360552632e23e0ab170079a36e11d15eecca5",
        reason=(
            "F701@v2 replaced by F701@v3 (generation=2, supersedes -> v2 claim ids). "
            "The v2 document is byte-frozen (M4b: do not edit status in place); its "
            "claims stay status=declared, so state_vector/fold must exclude them "
            "explicitly. AH entry point records the hit as AH-RETIRED-MANIFEST (info)."
        ),
        as_of="2026-11-11",
        identities=(
            ("F701.eureka-prokaryon.status.snapshot", 1),
            ("F701.eureka-prokaryon.anchor-block.v2", 1),
        ),
    ),
)


def normalize_path(value: object) -> str:
    """Canonical comparison form: repo-relative POSIX path, case-folded.

    Absolute paths under :data:`REPO_ROOT` are rebased; separators are
    normalized; no wildcard or suffix logic is applied.
    """
    text = str(value or "").strip().replace("\\", "/")
    while text.startswith("./"):
        text = text[2:]
    if not text:
        return ""
    candidate = Path(text)
    if candidate.is_absolute():
        try:
            text = candidate.resolve().relative_to(REPO_ROOT).as_posix()
        except (ValueError, OSError):
            text = candidate.as_posix()
    return text.casefold()


def entries() -> tuple[RetiredCarrier, ...]:
    """Return the frozen manifest (the single definition point)."""
    return RETIRED_CARRIERS


def by_path(path: object, *, manifest: Iterable[RetiredCarrier] | None = None) -> RetiredCarrier | None:
    """Return the manifest entry for ``path`` (``None`` when not retired)."""
    for entry in RETIRED_CARRIERS if manifest is None else manifest:
        if entry.matches_path(path):
            return entry
    return None


def leaf_carrier_path(leaf: object) -> str | None:
    """Return the carrier path carried by a leaf, if the source supplies one."""
    claim = getattr(leaf, "claim", None)
    if not isinstance(claim, Mapping):
        return None
    for key in CARRIER_PATH_KEYS:
        value = claim.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def match_leaf(leaf: object, *, manifest: Iterable[RetiredCarrier] | None = None) -> RetiredCarrier | None:
    """Return the manifest entry that retires ``leaf`` (``None`` = judged normally).

    ``manifest`` is a keyword-only audit/dry-run override; production call
    sites never pass it (the default is the single frozen table).
    """
    for entry in RETIRED_CARRIERS if manifest is None else manifest:
        if entry.matches_leaf(leaf):
            return entry
    return None


def is_retired_leaf(leaf: object, *, manifest: Iterable[RetiredCarrier] | None = None) -> bool:
    """True only for leaves that hit an explicit manifest entry."""
    return match_leaf(leaf, manifest=manifest) is not None


def describe() -> dict[str, Any]:
    """Evidence-friendly snapshot of the manifest (count, paths, source file)."""
    return {
        "module": __file__,
        "repo_root": str(REPO_ROOT),
        "entry_count": len(RETIRED_CARRIERS),
        "entries": [entry.to_dict() for entry in RETIRED_CARRIERS],
    }


__all__ = [
    "REPO_ROOT",
    "CARRIER_PATH_KEYS",
    "RetiredCarrier",
    "RETIRED_CARRIERS",
    "normalize_path",
    "entries",
    "by_path",
    "leaf_carrier_path",
    "match_leaf",
    "is_retired_leaf",
    "describe",
]
