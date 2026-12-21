"""H-09 · LeafProvider bridge (W1-C3): D2 anchor rows -> ``AnchorLeaf``.

The HSG push boundary folds ``AnchorLeaf`` values.  Production composition used
to feed it ``leaves=()`` (an empty fold that reads like "no anchors").  This
module converts the real D2 ``candidate_rows()`` shape into leaves so the fold
sees the same rows the D2 reader validates.

Contract (GROUP_CONTRACT §3, frozen):

* ``subject_kind="document"``, ``subject_id=row["path"]``;
* ``asserted_status=status=row["status"]``;
* ``content_hash=body_hash=row["body_hash"]``;
* ``provenance``: ``declared->declared / imported->structured /
  inferred->heuristic / legacy->heuristic / unknown->heuristic``;
* ``asserted_at`` = ``row["asserted_at"]`` when present, else current UTC ISO;
* ``claim={}`` / ``evidence=()`` / ``authority={}`` — authority is **never**
  fabricated (a missing authority folds to ``critical``, which is the
  conservative direction).

Illegal rows (missing ``anchor_id`` / ``path`` / ``body_hash`` / ``status``)
raise :class:`SignalError` explicitly.  They are never skipped and never
back-filled with a default, because that would manufacture "no anchors".
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Iterable, Mapping

try:  # package / flat import
    from ..core.api import AnchorLeaf
    from .common import SignalError
except ImportError:  # pragma: no cover - flat import (module13 root on sys.path)
    from core.api import AnchorLeaf  # type: ignore
    from signal_api.common import SignalError  # type: ignore


_REQUIRED_FIELDS = ("anchor_id", "path", "body_hash", "status")

_PROVENANCE_MAP = {
    "declared": "declared",
    "structured": "structured",
    "imported": "structured",
    "heuristic": "heuristic",
    "inferred": "heuristic",
    "legacy": "heuristic",
    "llm": "llm",
    "unknown": "heuristic",
}
_PROVENANCE_FALLBACK = "heuristic"


def _now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def _required_text(row: Mapping[str, Any], field: str, index: int) -> str:
    if field not in row:
        raise SignalError(f"anchor row #{index} is missing required field {field!r}")
    text = _text(row.get(field)).strip()
    if not text:
        raise SignalError(f"anchor row #{index} has an empty {field!r}")
    return text


def _generation(row: Mapping[str, Any], index: int) -> int:
    raw = row.get("generation")
    if raw is None or raw == "":
        return 1
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise SignalError(f"anchor row #{index} has a non-integer generation: {raw!r}") from exc


def _provenance(row: Mapping[str, Any]) -> str:
    raw = row.get("provenance")
    if raw is None or raw == "":
        raw = row.get("origin")
    key = _text(raw).strip().lower() or "unknown"
    return _PROVENANCE_MAP.get(key, _PROVENANCE_FALLBACK)


def from_anchor_records(rows: Iterable[Mapping[str, Any]]) -> tuple[AnchorLeaf, ...]:
    """Convert D2 anchor rows into ``AnchorLeaf`` values (order preserved)."""

    leaves: list[AnchorLeaf] = []
    for index, row in enumerate(rows or ()):
        if not isinstance(row, Mapping):
            raise SignalError(f"anchor row #{index} is not a mapping: {type(row).__name__}")
        anchor_id = _required_text(row, "anchor_id", index)
        path = _required_text(row, "path", index)
        body_hash = _required_text(row, "body_hash", index)
        status = _required_text(row, "status", index)
        asserted_at = _text(row.get("asserted_at")).strip() or _now_iso()
        claim_type = _text(row.get("claim_type")).strip() or "custom"
        scope = _text(row.get("scope")).strip() or "unscoped"
        leaves.append(
            AnchorLeaf(
                anchor_id=anchor_id,
                generation=_generation(row, index),
                scope=scope,
                subject_kind="document",
                subject_id=path,
                claim_type=claim_type,
                asserted_status=status,
                status=status,
                content_hash=body_hash,
                body_hash=body_hash,
                provenance=_provenance(row),
                asserted_at=asserted_at,
                claim={},
                evidence=(),
                authority={},
            )
        )
    return tuple(leaves)


__all__ = ["from_anchor_records"]
