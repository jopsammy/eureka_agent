"""H-08 · Constellation fold (``scope x claim_type`` clustering, bounded lattice).

The fold is the projection between the notary layer (H-07) and the signal layer
(H-09).  It does **not** introduce new truth: every cluster state is computed by
``core.state_vector.StateVectorFolder.from_leaves`` (H-07a) over the **active
leaf set** handed in by the caller (INTERFACES.md W4 addendum P2-7), and the
optional anchor root is taken from ``core.merkle.MerkleDAG`` (P2-6).  No second
root algorithm and no second join implementation exist here.

Guarantees:

* **Cluster set is derived, never enumerated.** ``cluster_set == {derive(leaf)
  for leaf in active_leaves}``; there is no hardcoded 5..8 cluster count.  An
  empty input yields zero clusters; an unknown scope (or an unregistered
  ``claim_type``) is surfaced and flagged as critical instead of crashing or
  being silently hidden.
* **Bounded lattice fold.** Per-cluster ``(I, V, C, S)`` is H-07a's
  associative / commutative / idempotent join; this module never re-implements
  it.
* **Critical clusters are never dropped.** The critical predicate is derived
  from ``claim_type`` / ``status`` / explicit key markers / lattice severity /
  registry membership.  If the detail budget is exceeded, critical clusters are
  still shown and the card states ``还有 K 个`` explicitly.
* **Cold clusters are count-only.** Only delta (hot) clusters and critical
  clusters are detailed; everything else contributes to a count plus the
  explicit remainder sentence.
* **Deterministic.** Same input -> same clusters (canonical key order), same
  card (canonical critical-then-hot order), same root (canonical
  ``(anchor_id, generation)`` order via H-07a).
"""

from __future__ import annotations

import functools
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:  # package / flat import
    import yaml
except ImportError:  # pragma: no cover - PyYAML is a hard dependency of H-02/H-04
    yaml = None  # type: ignore

try:  # package / flat import
    from .api import CLAIM_TYPES, AnchorLeaf, StateVector
    from .merkle import MerkleDAG, merkle_root
    from .retired_carriers import is_retired_leaf
    from .scope_order import ScopeOrder
    from .state_vector import (
        BOTTOM,
        C_LEVELS,
        I_LEVELS,
        INACTIVE_STATUSES,
        S_LEVELS,
        V_LEVELS,
        StateVectorFolder,
        is_excluded,
    )
except ImportError:  # pragma: no cover
    from api import CLAIM_TYPES, AnchorLeaf, StateVector  # type: ignore
    from merkle import MerkleDAG, merkle_root  # type: ignore
    from retired_carriers import is_retired_leaf  # type: ignore
    from scope_order import ScopeOrder  # type: ignore
    from state_vector import (  # type: ignore
        BOTTOM,
        C_LEVELS,
        I_LEVELS,
        INACTIVE_STATUSES,
        S_LEVELS,
        V_LEVELS,
        StateVectorFolder,
        is_excluded,
    )


DEFAULT_SEPARATOR = "::"
DEFAULT_TEMPLATE = "{scope}::{claim_type}"
DEFAULT_BUDGET = 10
DEFAULT_REGISTRY = Path(__file__).with_name("scopes.yaml")

CRITICAL_CLAIM_FLAGS = ("critical", "irreversible", "safety", "key")
QUARANTINED_STATUS = "quarantined"
MAX_LEAVES_PER_FOLD = 1_000_000

_FOLDER = StateVectorFolder()


class FoldError(ValueError):
    """Raised on malformed fold input or an inconsistent fold projection."""


@dataclass(frozen=True)
class ClusterFormat:
    """``cluster_key`` definition read from H-04's registry (read-only)."""

    template: str = DEFAULT_TEMPLATE
    separator: str = DEFAULT_SEPARATOR
    source: str = "default"

    def key(self, scope: Any, claim_type: Any) -> str:
        scope_text = "" if scope is None else str(scope)
        type_text = "" if claim_type is None else str(claim_type)
        return self.template.replace("{scope}", scope_text).replace(
            "{claim_type}", type_text
        )


def load_cluster_format(registry: str | Path | None = None) -> ClusterFormat:
    """Read ``cluster_key`` from ``core/scopes.yaml``; fall back to ``::``.

    The registry is read-only and owned by H-04; this function never writes it
    and never copies the scope list.  A missing registry or a malformed
    ``cluster_key`` block degrades to the spec default instead of crashing.
    """
    path = Path(registry) if registry is not None else DEFAULT_REGISTRY
    if yaml is None:
        return ClusterFormat(source=f"default (PyYAML unavailable: {path.name})")
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - fail open to the spec default
        return ClusterFormat(source=f"default (registry unreadable: {exc})")
    if not isinstance(data, Mapping):
        return ClusterFormat(source=f"default (registry not a mapping: {path.name})")
    block = data.get("cluster_key")
    if not isinstance(block, Mapping):
        return ClusterFormat(source=f"default (no cluster_key block: {path.name})")
    separator = block.get("separator")
    template = block.get("format")
    if not isinstance(separator, str) or not separator:
        separator = DEFAULT_SEPARATOR
    if not isinstance(template, str) or "{scope}" not in template or "{claim_type}" not in template:
        template = DEFAULT_TEMPLATE
    return ClusterFormat(template=template, separator=separator, source=str(path))


@functools.lru_cache(maxsize=4)
def _scope_order_cached(registry: str) -> ScopeOrder | None:
    try:
        return ScopeOrder.from_registry(registry)
    except Exception:  # noqa: BLE001 - registry absence must not break folding
        return None


def scope_order(registry: str | Path | None = None) -> ScopeOrder | None:
    path = Path(registry) if registry is not None else DEFAULT_REGISTRY
    return _scope_order_cached(str(path))


def scope_known(scope: Any, registry: str | Path | None = None) -> bool | None:
    """``True``/``False`` when the registry is readable, ``None`` when it is not."""
    order = scope_order(registry)
    if order is None:
        return None
    try:
        return order.known("" if scope is None else str(scope))
    except Exception:  # noqa: BLE001 - unknown/malformed scope is just "not known"
        return False


def identity_of(leaf: AnchorLeaf) -> tuple[str, int]:
    return (str(getattr(leaf, "anchor_id", "")), int(getattr(leaf, "generation", 0)))


def leaf_fingerprint(leaf: AnchorLeaf) -> tuple[str, str, str, str]:
    """State-determining fingerprint used for hot/cold delta (no new hash)."""
    return (
        str(getattr(leaf, "content_hash", "")),
        str(getattr(leaf, "status", "")),
        str(getattr(leaf, "asserted_status", "")),
        str(getattr(leaf, "provenance", "")),
    )


@dataclass(frozen=True)
class Selection:
    """Result of projecting the caller's leaf set onto the fold input domain."""

    leaves: tuple[AnchorLeaf, ...]
    excluded: int
    inactive: int
    duplicates: int

    @property
    def leaf_count(self) -> int:
        return len(self.leaves)


def select_leaves(leaves: Iterable[AnchorLeaf]) -> Selection:
    """Active leaf set: drop I5 exclusions, inactive generations, duplicates.

    The caller hands in the *active* leaf set (P2-7).  Old generations and
    quarantined claims must not silently disappear, therefore quarantined
    leaves stay in the selection (they contribute nothing to ``V``/``S`` via
    H-07a) and are counted/marked as critical.  Duplicate identities are
    idempotent when identical and fail closed when they disagree.

    Explicitly retired carriers (``core.retired_carriers.RETIRED_CARRIERS``,
    f37 drift repair WP2b) are dropped and counted in ``inactive``: the
    ``Selection`` shape is frozen, and a retired carrier is inactive by
    definition.  The manifest hit itself stays observable through
    ``retired_carriers.match_leaf``.
    """
    if isinstance(leaves, (str, bytes)) or not isinstance(leaves, Iterable):
        raise FoldError("leaves must be an iterable of AnchorLeaf")
    selected: list[AnchorLeaf] = []
    seen: dict[tuple[str, int], tuple[str, str, str, str]] = {}
    excluded = 0
    inactive = 0
    duplicates = 0
    for leaf in leaves:
        if not isinstance(leaf, AnchorLeaf):
            raise FoldError("leaf must be an AnchorLeaf")
        if is_excluded(leaf):
            excluded += 1
            continue
        if is_retired_leaf(leaf):
            inactive += 1
            continue
        if str(getattr(leaf, "status", "")) in INACTIVE_STATUSES:
            inactive += 1
            continue
        identity = identity_of(leaf)
        fingerprint = leaf_fingerprint(leaf)
        previous = seen.get(identity)
        if previous is not None:
            if previous != fingerprint:
                raise FoldError(
                    f"duplicate identity {identity[0]}@{identity[1]} with different content"
                )
            duplicates += 1
            continue
        seen[identity] = fingerprint
        selected.append(leaf)
        if len(selected) > MAX_LEAVES_PER_FOLD:
            raise FoldError(f"leaf set too large: more than {MAX_LEAVES_PER_FOLD}")
    selected.sort(key=identity_of)
    return Selection(
        leaves=tuple(selected),
        excluded=excluded,
        inactive=inactive,
        duplicates=duplicates,
    )


@dataclass(frozen=True)
class Cluster:
    """One ``scope x claim_type`` cell with its H-07a state vector."""

    key: str
    scope: str
    claim_type: str
    members: int
    state: StateVector
    critical: bool
    critical_reasons: tuple[str, ...]
    scope_known: bool | None
    authority_ok: bool
    authority_kinds: tuple[str, ...]
    quarantined: int
    status_counts: tuple[tuple[str, int], ...]

    @property
    def unknown_scope(self) -> bool:
        return self.scope_known is False

    @property
    def nominal(self) -> bool:
        """A cluster is nominal only when it carries no critical reason."""
        return not self.critical

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "scope": self.scope,
            "claim_type": self.claim_type,
            "members": self.members,
            "state": self.state.as_dict(),
            "critical": self.critical,
            "critical_reasons": list(self.critical_reasons),
            "nominal": self.nominal,
            "scope_known": self.scope_known,
            "unknown_scope": self.unknown_scope,
            "authority_ok": self.authority_ok,
            "authority_kinds": list(self.authority_kinds),
            "quarantined": self.quarantined,
            "status_counts": {name: count for name, count in self.status_counts},
        }


AUTHORITY_GATED_CLAIM_TYPES = frozenset({"closure", "evidence"})
AUTHORITY_ALLOWED = frozenset({"human", "gn004"})


def _authority_kinds(members: Sequence[AnchorLeaf]) -> tuple[str, ...]:
    kinds: set[str] = set()
    for leaf in members:
        authority = getattr(leaf, "authority", None)
        kind = authority.get("kind") if isinstance(authority, Mapping) else None
        kinds.add(str(kind) if kind is not None else "missing")
    return tuple(sorted(kinds))


def _authority_ok(claim_type: str, members: Sequence[AnchorLeaf]) -> bool:
    """I3: closure/evidence claims need human or gn004 authority.

    ``none`` / ``system_auto`` / ``rule_engine`` (and a missing authority) can
    never make a closure/evidence claim nominal — regardless of how H-07a maps
    ``asserted_status`` into ``V``/``S``.
    """
    if claim_type not in AUTHORITY_GATED_CLAIM_TYPES:
        return True
    return all(kind in AUTHORITY_ALLOWED for kind in _authority_kinds(members))


def _critical_reasons(
    scope: str,
    claim_type: str,
    state: StateVector,
    members: Sequence[AnchorLeaf],
    scope_known: bool | None,
    authority_ok: bool,
) -> tuple[str, ...]:
    """Deterministic critical predicate (claim_type / status / authority / markers).

    ``closure`` is critical while it still blocks closure (not simultaneously
    ``settled`` and ``valid``); ``counter`` claims are always critical (counter
    evidence is a safety surface).  Closure/evidence with insufficient
    authority (I3), explicit key markers, integrity damage, refuted evidence,
    conflicts, quarantine and unregistered/unavailable scope or claim_type are
    critical as well.
    """
    reasons: list[str] = []
    if claim_type == "closure" and not (
        state.settled == "settled" and state.valid == "valid"
    ):
        reasons.append("claim_type:closure-unsettled")
    elif claim_type == "counter":
        reasons.append("claim_type:counter")
    if claim_type not in CLAIM_TYPES:
        reasons.append("claim_type:unregistered")
    if scope_known is False:
        reasons.append("scope:unregistered")
    elif scope_known is None:
        reasons.append("scope:registry_unavailable")
    if not authority_ok:
        reasons.append("authority:insufficient")
    flags: set[str] = set()
    for leaf in members:
        claim = getattr(leaf, "claim", None)
        if isinstance(claim, Mapping):
            for flag in CRITICAL_CLAIM_FLAGS:
                if claim.get(flag) is True:
                    flags.add(flag)
        if str(getattr(leaf, "status", "")).lower() == QUARANTINED_STATUS:
            flags.add("quarantined")
    reasons.extend(f"key_flag:{flag}" for flag in sorted(flags))
    if state.intact == "tampered":
        reasons.append("I:tampered")
    if state.valid.startswith("invalid"):
        reasons.append("V:invalid")
    if state.settled.startswith("conflict"):
        reasons.append("S:conflict")
    return tuple(reasons)


def project_cluster(
    key: str,
    scope: str,
    claim_type: str,
    members: Sequence[AnchorLeaf],
    *,
    scope_known: bool | None,
) -> Cluster:
    """Fold one cluster with H-07a's folder (single source of ``(I,V,C,S)``)."""
    unique = select_leaves(members).leaves
    state = _FOLDER.from_leaves(unique)
    status_counts: dict[str, int] = {}
    quarantined = 0
    for leaf in unique:
        status = str(getattr(leaf, "status", ""))
        status_counts[status] = status_counts.get(status, 0) + 1
        if status == QUARANTINED_STATUS:
            quarantined += 1
    authority_ok = _authority_ok(claim_type, unique)
    reasons = _critical_reasons(
        scope, claim_type, state, unique, scope_known, authority_ok
    )
    return Cluster(
        key=key,
        scope=scope,
        claim_type=claim_type,
        members=len(unique),
        state=state,
        critical=bool(reasons),
        critical_reasons=reasons,
        scope_known=scope_known,
        authority_ok=authority_ok,
        authority_kinds=_authority_kinds(unique),
        quarantined=quarantined,
        status_counts=tuple(sorted(status_counts.items())),
    )


def group_leaves(
    leaves: Sequence[AnchorLeaf], fmt: ClusterFormat | None = None
) -> dict[str, tuple[str, str, tuple[AnchorLeaf, ...]]]:
    active = fmt if fmt is not None else load_cluster_format()
    grouped: dict[str, list[AnchorLeaf]] = {}
    for leaf in leaves:
        scope = str(getattr(leaf, "scope", ""))
        claim_type = str(getattr(leaf, "claim_type", ""))
        grouped.setdefault(active.key(scope, claim_type), []).append(leaf)
    shape: dict[str, tuple[str, str, tuple[AnchorLeaf, ...]]] = {}
    for key in sorted(grouped):
        members = grouped[key]
        shape[key] = (
            str(getattr(members[0], "scope", "")),
            str(getattr(members[0], "claim_type", "")),
            tuple(members),
        )
    return shape


@dataclass(frozen=True)
class Constellation:
    """Full fold projection: every cluster is present, in canonical key order."""

    clusters: tuple[Cluster, ...]
    state: StateVector
    leaf_count: int
    excluded: int
    inactive: int
    duplicates: int
    epoch: int
    seq: int | None
    root: str | None
    proof_ref: Mapping[str, Any] | None
    format: ClusterFormat

    @property
    def cluster_count(self) -> int:
        return len(self.clusters)

    def cluster_map(self) -> dict[str, Cluster]:
        return {cluster.key: cluster for cluster in self.clusters}

    def to_dict(self) -> dict[str, Any]:
        return {
            "clusters": [cluster.to_dict() for cluster in self.clusters],
            "cluster_count": self.cluster_count,
            "leaf_count": self.leaf_count,
            "excluded": self.excluded,
            "inactive": self.inactive,
            "duplicates": self.duplicates,
            "state": self.state.as_dict(),
            "epoch": self.epoch,
            "seq": self.seq,
            "root": self.root,
            "proof_ref": dict(self.proof_ref) if self.proof_ref else None,
            "cluster_format": {
                "template": self.format.template,
                "separator": self.format.separator,
                "source": self.format.source,
            },
        }


def _root_ref(leaves: Sequence[AnchorLeaf]) -> tuple[str, dict[str, Any]]:
    """Anchor root built by H-07a ``MerkleDAG`` (P2-6: no second algorithm)."""
    dag = MerkleDAG()
    ordered = sorted(leaves, key=identity_of)
    for leaf in ordered:
        dag.add_leaf(leaf)
    root = dag.root()
    recomputed = merkle_root(ordered)
    if recomputed != root:
        raise FoldError("MerkleDAG root diverged from core.merkle.merkle_root")
    return root, {
        "kind": "anchor-root",
        "source": "core.merkle.MerkleDAG",
        "leaf_payload": ["content_hash", "generation", "scope", "status"],
        "ordering": "anchor_id,generation",
        "size": len(ordered),
        "root": root,
    }


def assemble_constellation(
    clusters: Mapping[str, Cluster],
    selection: Selection,
    fmt: ClusterFormat,
    *,
    epoch: int = 0,
    seq: int | None = None,
    include_root: bool = False,
) -> Constellation:
    ordered = tuple(clusters[key] for key in sorted(clusters))
    state = _FOLDER.from_leaves(selection.leaves) if selection.leaves else BOTTOM
    root: str | None = None
    proof_ref: Mapping[str, Any] | None = None
    if include_root:
        root, proof_ref = _root_ref(selection.leaves)
    elif not selection.leaves:
        root = None
    return Constellation(
        clusters=ordered,
        state=state,
        leaf_count=selection.leaf_count,
        excluded=selection.excluded,
        inactive=selection.inactive,
        duplicates=selection.duplicates,
        epoch=epoch,
        seq=seq,
        root=root,
        proof_ref=proof_ref,
        format=fmt,
    )


def fold_constellation(
    leaves: Iterable[AnchorLeaf],
    *,
    fmt: ClusterFormat | None = None,
    epoch: int = 0,
    seq: int | None = None,
    include_root: bool = False,
    registry: str | Path | None = None,
) -> Constellation:
    """Pure full fold: same leaves -> identical constellation."""
    active = fmt if fmt is not None else load_cluster_format(registry)
    selection = select_leaves(leaves)
    clusters: dict[str, Cluster] = {}
    scope_cache: dict[str, bool | None] = {}
    for key, (scope, claim_type, members) in group_leaves(selection.leaves, active).items():
        if scope not in scope_cache:
            scope_cache[scope] = scope_known(scope, registry)
        clusters[key] = project_cluster(
            key, scope, claim_type, members, scope_known=scope_cache[scope]
        )
    return assemble_constellation(
        clusters, selection, active, epoch=epoch, seq=seq, include_root=include_root
    )


@dataclass(frozen=True)
class ClusterDelta:
    """One cluster that changed relative to the ack baseline."""

    key: str
    change: str
    added: int
    removed: int
    updated: int
    before: StateVector | None
    after: StateVector | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "change": self.change,
            "added": self.added,
            "removed": self.removed,
            "updated": self.updated,
            "before": self.before.as_dict() if self.before else None,
            "after": self.after.as_dict() if self.after else None,
        }


def diff_fingerprints(
    before: Mapping[str, Mapping[tuple[str, int], tuple[str, str, str, str]]],
    after: Mapping[str, Mapping[tuple[str, int], tuple[str, str, str, str]]],
    *,
    before_states: Mapping[str, StateVector] | None = None,
    after_states: Mapping[str, StateVector] | None = None,
) -> tuple[ClusterDelta, ...]:
    """Structural delta between two per-cluster fingerprint maps (canonical)."""
    deltas: list[ClusterDelta] = []
    for key in sorted(set(before) | set(after)):
        old = before.get(key, {})
        new = after.get(key, {})
        added = len(set(new) - set(old))
        removed = len(set(old) - set(new))
        updated = sum(1 for identity in set(old) & set(new) if old[identity] != new[identity])
        if not (added or removed or updated):
            continue
        if key not in before:
            change = "added"
        elif key not in after:
            change = "removed"
        else:
            change = "changed"
        deltas.append(
            ClusterDelta(
                key=key,
                change=change,
                added=added,
                removed=removed,
                updated=updated,
                before=(before_states or {}).get(key),
                after=(after_states or {}).get(key),
            )
        )
    return tuple(deltas)


def severity_score(state: StateVector) -> int:
    """Deterministic severity ordering for hot detail (uses H-07a level tables)."""
    def rank(raw: str, levels: Sequence[str]) -> int:
        base = str(raw).split("(", 1)[0]
        try:
            return levels.index(base)
        except ValueError:
            return 0

    return (
        rank(state.intact, I_LEVELS) * 1000
        + rank(state.valid, V_LEVELS) * 100
        + rank(state.settled, S_LEVELS) * 10
        + rank(state.complete, C_LEVELS)
    )


@dataclass(frozen=True)
class ClusterCard:
    cluster: Cluster
    hot: bool
    delta: ClusterDelta | None

    def to_dict(self) -> dict[str, Any]:
        payload = self.cluster.to_dict()
        payload["hot"] = self.hot
        payload["delta"] = self.delta.to_dict() if self.delta else None
        return payload


@dataclass(frozen=True)
class ConstellationCard:
    """O(1) card: bounded detail lines + root/proof reference + explicit remainder."""

    epoch: int
    seq: int | None
    state: StateVector
    total_clusters: int
    total_leaves: int
    shown: tuple[ClusterCard, ...]
    omitted: int
    note: str
    truncation: str
    hot_count: int
    cold_count: int
    critical_count: int
    delta: tuple[ClusterDelta, ...]
    root: str | None
    proof_ref: Mapping[str, Any] | None
    budget: int
    status: str

    @property
    def shown_count(self) -> int:
        return len(self.shown)

    @property
    def nominal(self) -> bool:
        """The card is nominal only when no critical cluster exists (no OK bait)."""
        return self.status == "nominal"

    @property
    def line_count(self) -> int:
        return len(self.shown) + 1

    def to_dict(self) -> dict[str, Any]:
        return {
            "epoch": self.epoch,
            "seq": self.seq,
            "state": self.state.as_dict(),
            "total_clusters": self.total_clusters,
            "total_leaves": self.total_leaves,
            "shown": [item.to_dict() for item in self.shown],
            "shown_count": self.shown_count,
            "omitted": self.omitted,
            "note": self.note,
            "status": self.status,
            "nominal": self.nominal,
            "truncation": self.truncation,
            "hot_count": self.hot_count,
            "cold_count": self.cold_count,
            "critical_count": self.critical_count,
            "delta": [item.to_dict() for item in self.delta],
            "root": self.root,
            "proof_ref": dict(self.proof_ref) if self.proof_ref else None,
            "budget": self.budget,
            "line_count": self.line_count,
        }


def build_card(
    constellation: Constellation,
    delta: Sequence[ClusterDelta] = (),
    *,
    budget: int = DEFAULT_BUDGET,
) -> ConstellationCard:
    """Assemble the bounded card; critical clusters bypass the budget.

    Hot semantics (single definition): a cluster is **hot** iff it has a delta
    since the last ack, critical or not.  ``hot_count`` is the number of such
    clusters and each shown ``ClusterCard.hot`` uses exactly the same predicate
    (``hot_count + cold_count == total_clusters``).  Critical clusters are
    always shown; only the remaining budget is filled with non-critical hot
    clusters.
    """
    if isinstance(budget, bool) or not isinstance(budget, int) or budget < 0:
        raise FoldError("budget must be a non-negative int")
    clusters = constellation.clusters
    delta_by_key = {item.key: item for item in delta}
    critical = [cluster for cluster in clusters if cluster.critical]
    hot_detail = [
        cluster
        for cluster in clusters
        if not cluster.critical and cluster.key in delta_by_key
    ]
    hot_detail.sort(key=lambda cluster: (-severity_score(cluster.state), cluster.key))
    shown: list[ClusterCard] = [
        ClusterCard(cluster=cluster, hot=cluster.key in delta_by_key, delta=delta_by_key.get(cluster.key))
        for cluster in critical
    ]
    remaining = max(0, budget - len(shown))
    if remaining and hot_detail:
        for cluster in hot_detail[:remaining]:
            shown.append(
                ClusterCard(cluster=cluster, hot=True, delta=delta_by_key.get(cluster.key))
            )
    omitted = len(clusters) - len(shown)
    if omitted > 0:
        note = f"还有 {omitted} 个簇未展开"
    elif clusters:
        note = "全部簇已展开"
    else:
        note = "当前无簇"
    if len(critical) > budget:
        truncation = "critical_over_budget"
    elif omitted > 0:
        truncation = "budget"
    else:
        truncation = "none"
    hot_count = sum(1 for cluster in clusters if cluster.key in delta_by_key)
    cold_count = len(clusters) - hot_count
    status = "attention" if critical else "nominal"
    return ConstellationCard(
        epoch=constellation.epoch,
        seq=constellation.seq,
        state=constellation.state,
        total_clusters=constellation.cluster_count,
        total_leaves=constellation.leaf_count,
        shown=tuple(shown),
        omitted=omitted,
        note=note,
        truncation=truncation,
        hot_count=hot_count,
        cold_count=cold_count,
        critical_count=len(critical),
        delta=tuple(delta),
        root=constellation.root,
        proof_ref=constellation.proof_ref,
        budget=budget,
        status=status,
    )


def render_card(card: ConstellationCard) -> tuple[str, ...]:
    """Deterministic text lines for one push (H-09 formats meaning/action).

    A card with any critical cluster renders ``status=attention`` — there is no
    ``OK``/nominal line to mistake for a pass (I3/I8).
    """
    lines: list[str] = []
    for item in card.shown:
        cluster = item.cluster
        marks = []
        if cluster.critical:
            marks.append("critical")
        if item.hot:
            marks.append("hot")
        if not marks:
            marks.append("cold")
        line = (
            f"{cluster.key} | anchors={cluster.members} "
            f"I={cluster.state.intact} V={cluster.state.valid} "
            f"C={cluster.state.complete} S={cluster.state.settled} "
            f"| {','.join(marks)}"
        )
        if not cluster.authority_ok:
            line += " | authority=insufficient"
        if cluster.quarantined:
            line += f" | quarantined={cluster.quarantined}"
        lines.append(line)
    lines.append(f"status={card.status} | {card.note}")
    return tuple(lines)


__all__ = [
    "DEFAULT_SEPARATOR",
    "DEFAULT_TEMPLATE",
    "DEFAULT_BUDGET",
    "CRITICAL_CLAIM_FLAGS",
    "AUTHORITY_GATED_CLAIM_TYPES",
    "AUTHORITY_ALLOWED",
    "FoldError",
    "ClusterFormat",
    "Selection",
    "Cluster",
    "Constellation",
    "ClusterDelta",
    "ClusterCard",
    "ConstellationCard",
    "load_cluster_format",
    "scope_order",
    "scope_known",
    "identity_of",
    "leaf_fingerprint",
    "select_leaves",
    "project_cluster",
    "group_leaves",
    "assemble_constellation",
    "fold_constellation",
    "diff_fingerprints",
    "severity_score",
    "build_card",
    "render_card",
]


