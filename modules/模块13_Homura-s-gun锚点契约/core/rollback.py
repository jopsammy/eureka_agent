"""Rollback epoch evaluator (H-07b).

A rollback never rewrites history and never changes the authority ranking.  It
invalidates a target claim plus its reverse evidence-dependency closure: each
affected claim must be re-verified as a *new generation* whose ``supersedes``
points at the generation that was rolled back.

Fail-closed contract:
  * malformed epochs raise ``RollbackError``;
  * duplicate or out-of-order epochs raise ``RollbackError``;
  * a target that is not present at the requested generation raises;
  * no ledger / file writes happen here (pure transformation).
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from datetime import datetime, timezone
from typing import Iterable, Mapping, Sequence

from .api import AUTHORITY_ORDER, AnchorLeaf, RollbackEpoch
from .commitment import CommitmentBuilder, CommitmentError


class RollbackError(ValueError):
    """Raised on illegal rollback operations (fail-closed)."""


_COMMITMENTS = CommitmentBuilder()


def _parse_ts(value: object, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise RollbackError(f"invalid_{field}")
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise RollbackError(f"invalid_{field}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _normalize_ref(value: object) -> str:
    text = str(value).strip()
    for prefix in ("anchor://", "anchor:", "claim://", "claim:"):
        if text.startswith(prefix):
            text = text[len(prefix) :]
            break
    return text.split("@", 1)[0].strip()


def _dependency_refs(leaf: AnchorLeaf) -> set[str]:
    refs: set[str] = set()
    claim = leaf.claim or {}
    declared = claim.get("depends_on")
    if isinstance(declared, str):
        refs.add(_normalize_ref(declared))
    elif isinstance(declared, Mapping):
        for key in ("anchor_id", "id", "ref", "target"):
            if key in declared:
                refs.add(_normalize_ref(declared[key]))
                break
        else:
            refs.update(_normalize_ref(item) for item in declared.values())
    elif isinstance(declared, Sequence) and not isinstance(declared, (str, bytes)):
        for item in declared:
            if isinstance(item, str):
                refs.add(_normalize_ref(item))
            elif isinstance(item, Mapping):
                for key in ("anchor_id", "id", "ref", "target"):
                    if key in item:
                        refs.add(_normalize_ref(item[key]))
                        break
    for evidence in leaf.evidence or ():
        if isinstance(evidence, Mapping):
            for key in ("anchor_id", "ref", "target"):
                if key in evidence:
                    refs.add(_normalize_ref(evidence[key]))
                    break
    refs.discard("")
    return refs


class RollbackEngine:
    """Stateful rollback epoch registry implementing ``RollbackEvaluator``."""

    def __init__(self) -> None:
        self._applied: dict[int, RollbackEpoch] = {}
        self._last_epoch = 0
        self._history: dict[int, tuple[str, ...]] = {}

    # ------------------------------------------------------------------
    # queries
    # ------------------------------------------------------------------

    def affected(self, epoch: RollbackEpoch, leaves: Sequence[AnchorLeaf]) -> list[str]:
        materialized = tuple(leaves)
        self._validate_epoch(epoch)
        self._require_target(epoch, materialized)

        known = {leaf.anchor_id for leaf in materialized}
        closure: set[str] = {epoch.target_anchor_id}
        frontier: set[str] = {epoch.target_anchor_id}
        guard = 0
        while frontier:
            guard += 1
            if guard > len(materialized) + 1:
                raise RollbackError("dependency_cycle")
            next_wave: set[str] = set()
            for leaf in materialized:
                if leaf.anchor_id in closure:
                    continue
                if _dependency_refs(leaf) & frontier:
                    next_wave.add(leaf.anchor_id)
            closure |= next_wave
            frontier = next_wave
        closure &= known
        return sorted(closure)

    def applied_epochs(self) -> tuple[int, ...]:
        return tuple(sorted(self._applied))

    def watermark(self) -> int:
        return self._last_epoch

    def history(self, epoch: int) -> tuple[str, ...] | None:
        return self._history.get(epoch)

    # ------------------------------------------------------------------
    # transformation
    # ------------------------------------------------------------------

    def apply_epoch(
        self, epoch: RollbackEpoch, leaves: Sequence[AnchorLeaf]
    ) -> list[AnchorLeaf]:
        materialized = list(leaves)
        self._validate_epoch(epoch)
        if epoch.epoch in self._applied:
            raise RollbackError("duplicate_epoch")
        if epoch.epoch <= self._last_epoch:
            raise RollbackError("out_of_order_epoch")
        self._require_target(epoch, materialized)

        affected_ids = set(self.affected(epoch, materialized))
        current_generation: dict[str, int] = {}
        for leaf in materialized:
            current_generation[leaf.anchor_id] = max(
                current_generation.get(leaf.anchor_id, 0), leaf.generation
            )
        transformed: list[AnchorLeaf] = []
        for leaf in materialized:
            if leaf.anchor_id not in affected_ids:
                transformed.append(leaf)
                continue
            if leaf.generation != current_generation[leaf.anchor_id]:
                transformed.append(leaf)
                continue
            new_claim = dict(leaf.claim or {})
            new_claim["supersedes"] = {
                "anchor_id": leaf.anchor_id,
                "generation": leaf.generation,
            }
            new_claim["rollback_epoch"] = epoch.epoch
            rolled = replace(
                leaf,
                generation=leaf.generation + 1,
                asserted_status="unknown",
                status="unknown",
                claim=new_claim,
                content_hash="",
            )
            try:
                digest = _COMMITMENTS.build(rolled)
            except CommitmentError as exc:
                raise RollbackError(f"commitment_failed:{exc}") from exc
            transformed.append(replace(rolled, content_hash=digest))

        self._applied[epoch.epoch] = epoch
        self._last_epoch = epoch.epoch
        self._history[epoch.epoch] = tuple(sorted(affected_ids))
        return transformed

    # ------------------------------------------------------------------
    # internal
    # ------------------------------------------------------------------

    def _validate_epoch(self, epoch: object) -> None:
        if not isinstance(epoch, RollbackEpoch):
            raise RollbackError("invalid_epoch")
        if type(epoch.epoch) is not int or epoch.epoch < 1:
            raise RollbackError("invalid_epoch_number")
        if not isinstance(epoch.target_anchor_id, str) or not epoch.target_anchor_id.strip():
            raise RollbackError("invalid_target_anchor")
        if type(epoch.target_generation) is not int or epoch.target_generation < 1:
            raise RollbackError("invalid_target_generation")
        if not isinstance(epoch.reason, str) or not epoch.reason.strip():
            raise RollbackError("invalid_reason")
        _parse_ts(epoch.created_at, "created_at")

    def _require_target(
        self, epoch: RollbackEpoch, leaves: Sequence[AnchorLeaf]
    ) -> None:
        found = False
        latest = 0
        for leaf in leaves:
            if leaf.anchor_id != epoch.target_anchor_id:
                continue
            latest = max(latest, leaf.generation)
            if leaf.generation == epoch.target_generation:
                found = True
        if not found:
            raise RollbackError("target_not_found")
        if epoch.target_generation != latest:
            raise RollbackError("stale_target_generation")


def affected_dependency_index(
    leaves: Iterable[AnchorLeaf],
) -> dict[str, tuple[str, ...]]:
    """Read-only reverse dependency index (anchor id -> dependents)."""

    index: dict[str, list[str]] = defaultdict(list)
    for leaf in leaves:
        for ref in _dependency_refs(leaf):
            index[ref].append(leaf.anchor_id)
    return {key: tuple(sorted(set(value))) for key, value in index.items()}


assert AUTHORITY_ORDER == ("human", "gn004", "rule_engine", "system_auto")


__all__ = [
    "RollbackError",
    "RollbackEngine",
    "affected_dependency_index",
]
