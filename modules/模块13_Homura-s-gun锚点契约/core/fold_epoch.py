"""H-08 · Epoch / delta engine for the constellation fold.

The engine keeps the fold *incremental*: on every ``update`` only the clusters
whose active member set (identity or state fingerprint) changed are recomputed
through H-07a's folder; untouched clusters are reused from the cache.  This is
the mechanism behind "epoch 增量更新"; the card itself stays O(1) through
``fold.build_card``.

Delta semantics are **since last ack**:

* ``update`` increments the epoch and reports delta against the last
  ``ack()`` baseline (first update, with no ack yet, treats every cluster as
  newly added — the session-start push);
* ``ack()`` moves the baseline to the current fold; afterwards previously hot
  clusters become cold and are only counted;
* ``delta_since_ack()`` is recomputed on demand and never mutates the fold.

Determinism: same leaf set + same ack baseline -> same clusters, same delta,
same card (except the monotonic epoch counter, which is fold state, not input).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:  # package / flat import
    from .api import AnchorLeaf, StateVector
    from .fold import (
        DEFAULT_BUDGET,
        Cluster,
        ClusterDelta,
        ClusterFormat,
        Constellation,
        ConstellationCard,
        FoldError,
        Selection,
        assemble_constellation,
        build_card,
        diff_fingerprints,
        group_leaves,
        leaf_fingerprint,
        load_cluster_format,
        project_cluster,
        scope_known,
        select_leaves,
    )
except ImportError:  # pragma: no cover
    from api import AnchorLeaf, StateVector  # type: ignore
    from fold import (  # type: ignore
        DEFAULT_BUDGET,
        Cluster,
        ClusterDelta,
        ClusterFormat,
        Constellation,
        ConstellationCard,
        FoldError,
        Selection,
        assemble_constellation,
        build_card,
        diff_fingerprints,
        group_leaves,
        leaf_fingerprint,
        load_cluster_format,
        project_cluster,
        scope_known,
        select_leaves,
    )


FingerprintMap = dict[str, dict[tuple[str, int], tuple[str, str, str, str]]]


@dataclass(frozen=True)
class FolderStats:
    """Bookkeeping evidence for the incremental claim (not a product signal)."""

    epoch: int
    ack_epoch: int
    ack_seq: int | None
    seq: int | None
    clusters: int
    leaves: int
    recomputed_clusters: int
    reused_clusters: int
    delta_clusters: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "epoch": self.epoch,
            "ack_epoch": self.ack_epoch,
            "ack_seq": self.ack_seq,
            "seq": self.seq,
            "clusters": self.clusters,
            "leaves": self.leaves,
            "recomputed_clusters": self.recomputed_clusters,
            "reused_clusters": self.reused_clusters,
            "delta_clusters": self.delta_clusters,
        }


def index_leaves(
    leaves: Iterable[AnchorLeaf], fmt: ClusterFormat
) -> tuple[dict[str, dict[tuple[str, int], AnchorLeaf]], FingerprintMap]:
    grouped = group_leaves(tuple(leaves), fmt)
    members: dict[str, dict[tuple[str, int], AnchorLeaf]] = {}
    fingerprints: FingerprintMap = {}
    for key, (_scope, _claim_type, cluster_leaves) in grouped.items():
        member_map: dict[tuple[str, int], AnchorLeaf] = {}
        fingerprint_map: dict[tuple[str, int], tuple[str, str, str, str]] = {}
        for leaf in cluster_leaves:
            identity = (str(leaf.anchor_id), int(leaf.generation))
            member_map[identity] = leaf
            fingerprint_map[identity] = leaf_fingerprint(leaf)
        members[key] = member_map
        fingerprints[key] = fingerprint_map
    return members, fingerprints


class ConstellationFolder:
    """Incremental constellation fold with epoch + ack baseline."""

    def __init__(
        self,
        *,
        fmt: ClusterFormat | None = None,
        budget: int = DEFAULT_BUDGET,
        include_root: bool = True,
        registry: str | Path | None = None,
    ) -> None:
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
            raise FoldError("budget must be a non-negative int")
        self._fmt = fmt if fmt is not None else load_cluster_format(registry)
        self._budget = budget
        self._include_root = bool(include_root)
        self._registry = registry
        self._epoch = 0
        self._seq: int | None = None
        self._clusters: dict[str, Cluster] = {}
        self._fingerprints: FingerprintMap = {}
        self._selected: tuple[AnchorLeaf, ...] = ()
        self._selection_excluded = 0
        self._selection_inactive = 0
        self._selection_duplicates = 0
        self._ack_fingerprints: FingerprintMap = {}
        self._ack_states: dict[str, StateVector] = {}
        self._ack_epoch = 0
        self._ack_seq: int | None = None
        self._last_recomputed = 0
        self._last_reused = 0
        self._scope_cache: dict[str, bool | None] = {}

    @property
    def epoch(self) -> int:
        return self._epoch

    @property
    def ack_epoch(self) -> int:
        return self._ack_epoch

    @property
    def format(self) -> ClusterFormat:
        return self._fmt

    def _scope_state(self, scope: str) -> bool | None:
        if scope not in self._scope_cache:
            self._scope_cache[scope] = scope_known(scope, self._registry)
        return self._scope_cache[scope]

    def _recompute(self, key: str, members: Mapping[tuple[str, int], AnchorLeaf]) -> Cluster:
        ordered = sorted(members.values(), key=lambda leaf: (leaf.anchor_id, leaf.generation))
        scope = str(getattr(ordered[0], "scope", ""))
        claim_type = str(getattr(ordered[0], "claim_type", ""))
        return project_cluster(
            key,
            scope,
            claim_type,
            ordered,
            scope_known=self._scope_state(scope),
        )

    def update(
        self,
        leaves: Iterable[AnchorLeaf],
        *,
        seq: int | None = None,
    ) -> ConstellationCard:
        selection = select_leaves(leaves)
        members, fingerprints = index_leaves(selection.leaves, self._fmt)
        changed = sorted(
            key
            for key in set(members) | set(self._clusters)
            if fingerprints.get(key) != self._fingerprints.get(key)
        )
        for key in changed:
            if key in members:
                self._clusters[key] = self._recompute(key, members[key])
            else:
                self._clusters.pop(key, None)
        self._fingerprints = fingerprints
        self._selected = selection.leaves
        self._selection_excluded = selection.excluded
        self._selection_inactive = selection.inactive
        self._selection_duplicates = selection.duplicates
        self._seq = seq
        self._epoch += 1
        self._last_recomputed = len(changed)
        self._last_reused = len(self._clusters) - len(
            [key for key in changed if key in self._clusters]
        )
        constellation = self.snapshot()
        delta = self.delta_since_ack()
        return build_card(constellation, delta, budget=self._budget)

    def snapshot(self) -> Constellation:
        selection = Selection(
            leaves=self._selected,
            excluded=self._selection_excluded,
            inactive=self._selection_inactive,
            duplicates=self._selection_duplicates,
        )
        return assemble_constellation(
            self._clusters,
            selection,
            self._fmt,
            epoch=self._epoch,
            seq=self._seq,
            include_root=self._include_root,
        )

    def delta_since_ack(self) -> tuple[ClusterDelta, ...]:
        return diff_fingerprints(
            self._ack_fingerprints,
            self._fingerprints,
            before_states=self._ack_states,
            after_states={key: cluster.state for key, cluster in self._clusters.items()},
        )

    def ack(self) -> dict[str, Any]:
        self._ack_fingerprints = {
            key: dict(values) for key, values in self._fingerprints.items()
        }
        self._ack_states = {
            key: cluster.state for key, cluster in self._clusters.items()
        }
        self._ack_epoch = self._epoch
        self._ack_seq = self._seq
        return {
            "ack_epoch": self._ack_epoch,
            "ack_seq": self._ack_seq,
            "clusters": len(self._clusters),
            "leaves": len(self._selected),
        }

    def stats(self) -> FolderStats:
        return FolderStats(
            epoch=self._epoch,
            ack_epoch=self._ack_epoch,
            ack_seq=self._ack_seq,
            seq=self._seq,
            clusters=len(self._clusters),
            leaves=len(self._selected),
            recomputed_clusters=self._last_recomputed,
            reused_clusters=max(0, self._last_reused),
            delta_clusters=len(self.delta_since_ack()),
        )

    def reset(self) -> None:
        self._epoch = 0
        self._seq = None
        self._clusters = {}
        self._fingerprints = {}
        self._selected = ()
        self._selection_excluded = 0
        self._selection_inactive = 0
        self._selection_duplicates = 0
        self._ack_fingerprints = {}
        self._ack_states = {}
        self._ack_epoch = 0
        self._ack_seq = None
        self._last_recomputed = 0
        self._last_reused = 0
        self._scope_cache = {}


def fold_incremental(
    batches: Iterable[Iterable[AnchorLeaf]],
    *,
    fmt: ClusterFormat | None = None,
    budget: int = DEFAULT_BUDGET,
    include_root: bool = True,
    registry: str | Path | None = None,
) -> tuple[ConstellationFolder, ConstellationCard]:
    """Feed cumulative batches (each = full leaf set at that step)."""
    folder = ConstellationFolder(
        fmt=fmt, budget=budget, include_root=include_root, registry=registry
    )
    card: ConstellationCard | None = None
    for batch in batches:
        card = folder.update(batch)
    if card is None:
        card = folder.update(())
    return folder, card


__all__ = [
    "FingerprintMap",
    "FolderStats",
    "ConstellationFolder",
    "index_leaves",
    "fold_incremental",
]
