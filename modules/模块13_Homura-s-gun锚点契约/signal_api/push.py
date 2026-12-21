"""H-09 · Push signal (boundary-triggered constellation card).

Boundaries (spec §7.3 / C-HSG-16): session start, session resume, before a
closure claim, before a high-risk action.  Every push is built from H-08's fold
card - this module never re-clusters, re-joins, re-hashes or truncates silently.

Guarantees (all enforced by ``validate_push_card``):

* **I9** - every non-OK item carries template-generated ``meaning`` + ``action``;
* **I10** - every critical cluster of the input constellation is present in the
  items; when clusters are omitted the card says ``还有 K 个`` (missing remainder
  sentence fails closed);
* **OK** - when there is neither a hot nor a critical cluster the card is a
  single ``OK`` line (no fabricated rows);
* **bounded** - default budget 8 => at most 9 lines (8 rows + remainder).  If
  critical clusters exceed the budget the card keeps them anyway and records
  ``over_expected`` + ``over_reason=critical_retention`` instead of hiding it.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:  # package / flat import
    from ..core import fold as fold_mod
    from .common import SignalError, normalize_boundary, normalize_budget
    from .templates import (
        NON_OK_ACTION,
        NON_OK_MEANING,
        OK_ACTION,
        OK_MEANING,
        describe_cluster,
    )
except ImportError:  # pragma: no cover
    from core import fold as fold_mod  # type: ignore
    from signal_api.common import SignalError, normalize_boundary, normalize_budget  # type: ignore
    from signal_api.templates import (  # type: ignore
        NON_OK_ACTION,
        NON_OK_MEANING,
        OK_ACTION,
        OK_MEANING,
        describe_cluster,
    )


DEFAULT_PUSH_BUDGET = 8
LINE_EXPECTATION = 10


@dataclass(frozen=True)
class PushItem:
    key: str
    scope: str
    claim_type: str
    members: int
    state: Mapping[str, str]
    critical: bool
    hot: bool
    severity: str
    condition: str
    meaning: str
    action: str
    authority_ok: bool = True
    delta: Mapping[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "scope": self.scope,
            "claim_type": self.claim_type,
            "members": self.members,
            "state": dict(self.state),
            "critical": self.critical,
            "hot": self.hot,
            "severity": self.severity,
            "condition": self.condition,
            "meaning": self.meaning,
            "action": self.action,
            "authority_ok": self.authority_ok,
            "delta": dict(self.delta) if self.delta else None,
        }


@dataclass(frozen=True)
class PushCard:
    boundary: str
    at: str | None
    ok: bool
    status: str
    lines: tuple[str, ...]
    items: tuple[PushItem, ...]
    total_clusters: int
    total_leaves: int
    state: Mapping[str, str]
    remaining: int
    note: str
    root: str | None
    proof_ref: Mapping[str, Any] | None
    budget: int
    meaning: str
    action: str
    line_count: int
    over_expected: bool
    over_reason: str | None
    authority_insufficient: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "boundary": self.boundary,
            "at": self.at,
            "ok": self.ok,
            "status": self.status,
            "lines": list(self.lines),
            "items": [item.to_dict() for item in self.items],
            "total_clusters": self.total_clusters,
            "total_leaves": self.total_leaves,
            "state": dict(self.state),
            "remaining": self.remaining,
            "note": self.note,
            "root": self.root,
            "proof_ref": dict(self.proof_ref) if self.proof_ref else None,
            "budget": self.budget,
            "meaning": self.meaning,
            "action": self.action,
            "line_count": self.line_count,
            "over_expected": self.over_expected,
            "over_reason": self.over_reason,
            "authority_insufficient": self.authority_insufficient,
        }


@dataclass(frozen=True)
class PushLogEntry:
    boundary: str
    at: str | None
    ok: bool
    status: str
    line_count: int
    total_clusters: int
    remaining: int
    root: str | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "boundary": self.boundary,
            "at": self.at,
            "ok": self.ok,
            "status": self.status,
            "line_count": self.line_count,
            "total_clusters": self.total_clusters,
            "remaining": self.remaining,
            "root": self.root,
        }


class PushLog:
    """In-memory boundary ledger (evidence for A-C8-03; no persistence)."""

    def __init__(self) -> None:
        self._entries: list[PushLogEntry] = []

    def record(self, card: PushCard) -> None:
        self._entries.append(
            PushLogEntry(
                boundary=card.boundary,
                at=card.at,
                ok=card.ok,
                status=card.status,
                line_count=card.line_count,
                total_clusters=card.total_clusters,
                remaining=card.remaining,
                root=card.root,
            )
        )

    def entries(self) -> tuple[PushLogEntry, ...]:
        return tuple(self._entries)

    def boundaries(self) -> tuple[str, ...]:
        return tuple(entry.boundary for entry in self._entries)

    def count(self, boundary: str) -> int:
        return sum(1 for entry in self._entries if entry.boundary == boundary)

    def to_dict(self) -> dict[str, Any]:
        return {
            "entries": [entry.to_dict() for entry in self._entries],
            "count": len(self._entries),
        }


def build_item(cluster_card: Any) -> PushItem:
    cluster = cluster_card.cluster
    description = describe_cluster(cluster, hot=bool(cluster_card.hot))
    return PushItem(
        key=str(cluster.key),
        scope=str(cluster.scope),
        claim_type=str(cluster.claim_type),
        members=int(cluster.members),
        state=cluster.state.as_dict(),
        critical=bool(cluster.critical),
        hot=bool(cluster_card.hot),
        severity=description["severity"],
        condition=description["condition"],
        meaning=description["meaning"],
        action=description["action"],
        authority_ok=bool(getattr(cluster, "authority_ok", True)),
        delta=cluster_card.delta.to_dict() if cluster_card.delta else None,
    )


def item_line(item: PushItem) -> str:
    state = item.state
    authority = "" if item.authority_ok else " | authority=insufficient"
    return (
        f"[{item.severity}] {item.key} | anchors={item.members} | "
        f"I={state['I']} V={state['V']} C={state['C']} S={state['S']}{authority} | "
        f"meaning: {item.meaning} | action: {item.action}"
    )


def validate_push_card(
    card: PushCard,
    *,
    expected_critical_keys: Iterable[str] = (),
    expected_status: str | None = None,
) -> None:
    """Fail closed on any silent truncation / missing meaning-action / fake OK."""
    if card.line_count != len(card.lines):
        raise SignalError("push card line_count != len(lines)")
    if expected_status is not None and card.status != expected_status:
        raise SignalError(
            f"push card status {card.status!r} != H-08 card status {expected_status!r}"
        )
    if card.status != "nominal" and card.ok:
        raise SignalError("push card claims OK while H-08 card status is not nominal")
    if card.ok:
        if card.items:
            raise SignalError("push card claims OK while items exist")
        if len(card.lines) != 1 or not card.lines[0].startswith("OK"):
            raise SignalError("OK push card must be exactly one 'OK' line")
    else:
        if not card.items:
            raise SignalError("non-OK push card without items")
        if len(card.lines) != len(card.items) + (1 if card.remaining else 0):
            raise SignalError("push card lines do not match items + remainder")
    for item in card.items:
        if not item.meaning.strip() or not item.action.strip():
            raise SignalError(f"push item {item.key} missing meaning/action")
        if item.severity not in ("ok", "warn", "critical"):
            raise SignalError(f"push item {item.key} has invalid severity")
        if not item.authority_ok and item.condition != "authority_insufficient":
            raise SignalError(
                f"push item {item.key} has insufficient authority but condition "
                f"{item.condition!r}"
            )
        if item.critical and item.condition == "nominal":
            raise SignalError(
                f"critical cluster {item.key} rendered with nominal meaning/action"
            )
    present = {item.key for item in card.items}
    missing = sorted(set(expected_critical_keys) - present)
    if missing:
        raise SignalError(f"critical clusters silently dropped: {missing}")
    if card.remaining > 0 and "还有" not in card.note:
        raise SignalError("omitted clusters without an explicit '还有 K 个' sentence")
    critical_items = {item.key for item in card.items if item.critical}
    if not critical_items <= present:  # pragma: no cover - present is built from items
        raise SignalError("critical item set mismatch")


def push(
    boundary: str,
    leaves: Iterable[Any] | None = None,
    *,
    constellation: Any | None = None,
    card: Any | None = None,
    delta: Sequence[Any] = (),
    budget: int = DEFAULT_PUSH_BUDGET,
    at: str | None = None,
    log: PushLog | None = None,
    registry: str | Path | None = None,
) -> PushCard:
    """Build one boundary push card (does not recompute H-08's fold).

    ``registry`` (add-only, default ``None``): path to an alternative scope
    registry used by the fold.  ``None`` keeps the legacy behaviour verbatim
    (``core/scopes.yaml`` default), so repo-aware callers can pass their own
    ``<repo>/.eureka/.anchors/scopes.yaml`` without changing existing callers.
    """
    boundary_key = normalize_boundary(boundary)
    budget = normalize_budget(budget)
    if constellation is None:
        if leaves is None:
            raise SignalError("push requires leaves or a pre-built constellation")
        constellation = fold_mod.fold_constellation(
            leaves, include_root=True, registry=registry
        )
    if card is None:
        card = fold_mod.build_card(constellation, tuple(delta), budget=budget)

    items = tuple(build_item(cluster_card) for cluster_card in card.shown)
    expected_critical = tuple(
        cluster.key for cluster in constellation.clusters if cluster.critical
    )
    card_status = str(getattr(card, "status", "nominal"))
    if card_status != "nominal" and not items:
        raise SignalError(
            "H-08 card reports attention without any detailed cluster; refusing to render OK"
        )
    remaining = int(card.omitted)
    if items:
        lines = tuple(item_line(item) for item in items)
        if remaining:
            if "还有" not in card.note:
                raise SignalError("fold card omitted clusters without '还有 K 个'")
            lines = lines + (card.note,)
        meaning = NON_OK_MEANING.format(count=len(items))
        action = NON_OK_ACTION
    else:
        state = card.state.as_dict()
        lines = (
            f"OK | boundary={boundary_key} | status={card_status} "
            f"| clusters={card.total_clusters} leaves={card.total_leaves} "
            f"| I={state['I']} V={state['V']} C={state['C']} S={state['S']}",
        )
        meaning = OK_MEANING
        action = OK_ACTION
    line_count = len(lines)
    over_expected = line_count > LINE_EXPECTATION
    if not over_expected:
        over_reason = None
    elif getattr(card, "truncation", "none") == "critical_over_budget" or int(
        card.critical_count
    ) > budget:
        over_reason = "critical_retention"
    else:
        over_reason = "budget"

    push_card = PushCard(
        boundary=boundary_key,
        at=at,
        ok=(card_status == "nominal") and not items,
        status=card_status,
        lines=lines,
        items=items,
        total_clusters=int(card.total_clusters),
        total_leaves=int(card.total_leaves),
        state=card.state.as_dict(),
        remaining=remaining,
        note=str(card.note),
        root=card.root,
        proof_ref=dict(card.proof_ref) if getattr(card, "proof_ref", None) else None,
        budget=budget,
        meaning=meaning,
        action=action,
        line_count=line_count,
        over_expected=over_expected,
        over_reason=over_reason,
        authority_insufficient=sum(
            1 for item in items if item.condition == "authority_insufficient"
        ),
    )
    validate_push_card(
        push_card,
        expected_critical_keys=expected_critical,
        expected_status=card_status,
    )
    if log is not None:
        log.record(push_card)
    return push_card


__all__ = [
    "DEFAULT_PUSH_BUDGET",
    "LINE_EXPECTATION",
    "PushItem",
    "PushCard",
    "PushLogEntry",
    "PushLog",
    "build_item",
    "item_line",
    "validate_push_card",
    "push",
]
