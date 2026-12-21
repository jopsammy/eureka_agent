"""H-07a · Bounded-lattice state vector ``(I, V, C, S)``.

Each component is a finite chain (a bounded lattice) with bottom ``unknown``:

* ``I``: unknown < intact < tampered
* ``V``: unknown < valid < suspect < invalid
* ``C``: unknown < complete < incomplete
* ``S``: unknown < settled < open < conflict

Counted values follow the spec notation ``suspect(k) / incomplete(k) /
open(k) / conflict(k)``.  ``join`` keeps the most severe observable and, for
equal severity, the larger ``k`` (``max``) — which makes it associative,
commutative and idempotent by construction.

Additional rules enforced here (spec §二 I5/I6, §六 L-08):

* ``origin=b7`` leaves and self-referential evidence are **excluded** from the
  support set before aggregation — they never move a vector.
* ``status=quarantined`` leaves are isolated (I8): they never contribute a
  ``valid`` signal and never participate in the I6 active set — quarantine is
  never silently treated as OK.
* I6 uniqueness: at most one *active* claim per ``(scope, subject,
  claim_type)``; a violation is surfaced as ``conflict(k)`` on ``S`` **and**
  through ``uniqueness_violations`` / ``assert_i6_unique``.
* Retired carriers (``core.retired_carriers.RETIRED_CARRIERS``, an explicit
  per-path manifest) never join the active set: their documents are byte-frozen
  with ``status=declared`` and there is no ``supersedes`` chain resolver, so the
  manifest is the single exclusion point (f37 drift repair WP2b).

Malformed vectors (unknown enum value, negative/broken count) fail closed with
`StateVectorError`.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping, Sequence
from typing import Any

try:  # package / flat import
    from .api import (
        AnchorLeaf,
        StateVector,
        StateVectorFolder,
    )
    from .retired_carriers import is_retired_leaf
except ImportError:  # pragma: no cover
    from api import AnchorLeaf, StateVector, StateVectorFolder  # type: ignore
    from retired_carriers import is_retired_leaf  # type: ignore


I_LEVELS = ("unknown", "intact", "tampered")
V_LEVELS = ("unknown", "valid", "suspect", "invalid")
C_LEVELS = ("unknown", "complete", "incomplete")
S_LEVELS = ("unknown", "settled", "open", "conflict")

COUNTED = {
    "V": frozenset({"suspect", "invalid"}),
    "C": frozenset({"incomplete"}),
    "S": frozenset({"open", "conflict"}),
}

INACTIVE_STATUSES = frozenset({"superseded", "retracted", "archived"})
QUARANTINED_STATUSES = frozenset({"quarantined"})
ACTIVE_STATUSES = frozenset({"declared", "active", "closed", "reopened"})
INTEGRITY_INTACT = ACTIVE_STATUSES | INACTIVE_STATUSES
TAMPERED_STATUSES = frozenset({"tampered"})

V_VALID_ASSERTIONS = frozenset({"supported", "valid", "ok", "closed", "已闭合", "通过"})
V_SUSPECT_ASSERTIONS = frozenset({"suspect", "unverified", "pending"})
V_INVALID_ASSERTIONS = frozenset({"invalid", "refuted", "rejected", "failed", "failed_"})

S_SETTLED_ASSERTIONS = frozenset({"closed", "settled", "archived", "superseded", "retracted"})
S_OPEN_ASSERTIONS = frozenset({"declared", "active", "reopened", "open"})

_COMPONENT_PATTERN = re.compile(r"^([a-z_]+)(?:\((\d+)\))?$")


class StateVectorError(ValueError):
    """Raised on malformed state vectors or invalid lattice input."""


class I6ViolationError(StateVectorError):
    """Raised when more than one active claim shares an I6 key."""


# ---------------------------------------------------------------------------
# parsing / rendering
# ---------------------------------------------------------------------------


def _levels(component: str) -> tuple[str, ...]:
    return {"I": I_LEVELS, "V": V_LEVELS, "C": C_LEVELS, "S": S_LEVELS}[component]


def _parse(component: str, raw: Any) -> tuple[int, int]:
    levels = _levels(component)
    if not isinstance(raw, str):
        raise StateVectorError(f"{component} must be a string")
    match = _COMPONENT_PATTERN.match(raw.strip())
    if not match or match.group(1) not in levels:
        raise StateVectorError(f"{component} has invalid value '{raw}'")
    base = match.group(1)
    count = int(match.group(2)) if match.group(2) is not None else 0
    if component not in COUNTED and count:
        raise StateVectorError(f"{component} does not carry a count")
    if component in COUNTED and count > 1_000_000:
        raise StateVectorError(f"{component} count out of range")
    return levels.index(base), count


def _render(component: str, severity: int, count: int) -> str:
    base = _levels(component)[severity]
    if component in COUNTED and count > 0:
        return f"{base}({count})"
    return base


def _join_component(component: str, left: Any, right: Any) -> str:
    ls, lk = _parse(component, left)
    rs, rk = _parse(component, right)
    if ls == rs:
        return _render(component, ls, max(lk, rk))
    if ls > rs:
        return _render(component, ls, lk)
    return _render(component, rs, rk)


def normalize_component(component: str, raw: Any) -> str:
    severity, count = _parse(component, raw)
    return _render(component, severity, count)


def validate_vector(vector: Any) -> StateVector:
    if not isinstance(vector, StateVector):
        raise StateVectorError("expected a StateVector instance")
    return StateVector(
        intact=normalize_component("I", vector.intact),
        valid=normalize_component("V", vector.valid),
        complete=normalize_component("C", vector.complete),
        settled=normalize_component("S", vector.settled),
    )


BOTTOM = StateVector(intact="unknown", valid="unknown", complete="unknown", settled="unknown")


# ---------------------------------------------------------------------------
# leaf -> vector
# ---------------------------------------------------------------------------


def _origin_of(leaf: AnchorLeaf) -> Any:
    provenance = getattr(leaf, "provenance", "")
    if isinstance(provenance, str) and provenance.strip().lower() == "b7":
        return "b7"
    claim = getattr(leaf, "claim", {}) or {}
    if isinstance(claim, Mapping):
        origin = claim.get("origin")
        if origin is not None:
            return origin
    authority = getattr(leaf, "authority", {}) or {}
    if isinstance(authority, Mapping) and authority.get("origin") is not None:
        return authority.get("origin")
    return None


def _self_referential(leaf: AnchorLeaf) -> bool:
    anchor_id = getattr(leaf, "anchor_id", "")
    for entry in getattr(leaf, "evidence", ()) or ():
        if not isinstance(entry, Mapping):
            continue
        kind = str(entry.get("kind", "")).lower()
        if kind in {"b7_note", "b7", "self_note"}:
            return True
        ref = entry.get("ref")
        if not isinstance(ref, str):
            continue
        if ref in {
            anchor_id,
            f"anchor:{anchor_id}",
            f"#{anchor_id}",
            f"self:{anchor_id}",
        }:
            return True
    return False


def is_excluded(leaf: AnchorLeaf) -> bool:
    """I5: `origin=b7` and self-referential evidence never join the support set."""
    origin = _origin_of(leaf)
    if isinstance(origin, str) and origin.strip().lower() == "b7":
        return True
    return _self_referential(leaf)


def is_quarantined(leaf: AnchorLeaf) -> bool:
    """I8: a quarantined claim is never silently treated as OK."""
    return str(getattr(leaf, "status", "")).strip().lower() in QUARANTINED_STATUSES


def active_leaves(leaves: Iterable[AnchorLeaf]) -> tuple[AnchorLeaf, ...]:
    """Support set: excludes I5 exclusions, inactive statuses, quarantined
    **and explicitly retired carriers**.

    Quarantined claims are isolated (I8): they contribute nothing to `(I,V,C,S)`
    and never participate in the I6 active set.  Retired carriers hit the
    explicit ``RETIRED_CARRIERS`` manifest (f37 WP2b) and are excluded here —
    their document is byte-frozen with ``status=declared``, so ``status`` alone
    would keep them active.
    """
    return tuple(
        leaf
        for leaf in leaves
        if not is_excluded(leaf)
        and not is_quarantined(leaf)
        and getattr(leaf, "status", "") not in INACTIVE_STATUSES
        and not is_retired_leaf(leaf)
    )


def _missing_completeness(leaf: AnchorLeaf) -> list[str]:
    missing: list[str] = []
    if not getattr(leaf, "body_hash", ""):
        missing.append("body_hash")
    if not getattr(leaf, "content_hash", ""):
        missing.append("content_hash")
    if not getattr(leaf, "asserted_at", ""):
        missing.append("asserted_at")
    if not getattr(leaf, "evidence", ()):
        missing.append("evidence")
    if not getattr(leaf, "authority", {}):
        missing.append("authority")
    if not getattr(leaf, "valid_until", {}):
        missing.append("valid_until")
    return missing


def _leaf_vector(leaf: AnchorLeaf) -> StateVector:
    status = str(getattr(leaf, "status", "")).strip().lower()
    quarantined = status in QUARANTINED_STATUSES
    if status in TAMPERED_STATUSES:
        intact = "tampered"
    elif status in INTEGRITY_INTACT:
        intact = "intact"
    else:
        intact = "unknown"

    asserted = str(getattr(leaf, "asserted_status", "")).strip().lower()
    if quarantined:
        # I8: isolation never yields a valid (closed) signal, even if the
        # asserted status or authority claims otherwise.
        valid = "unknown"
    elif asserted in V_VALID_ASSERTIONS:
        valid = "valid"
    elif asserted in V_SUSPECT_ASSERTIONS:
        valid = "suspect(1)"
    elif asserted in V_INVALID_ASSERTIONS:
        valid = "invalid(1)"
    else:
        valid = "unknown"

    missing = _missing_completeness(leaf)
    complete = "complete" if not missing else f"incomplete({len(missing)})"

    if quarantined:
        settled = "unknown"
    elif status in S_SETTLED_ASSERTIONS:
        settled = "settled"
    elif status in S_OPEN_ASSERTIONS:
        settled = "open(1)"
    else:
        settled = "unknown"

    return StateVector(intact=intact, valid=valid, complete=complete, settled=settled)


def apply_uniqueness(vector: StateVector, leaves: Iterable[AnchorLeaf]) -> StateVector:
    """Fold the I6 uniqueness outcome into the ``S`` component."""
    checked = validate_vector(vector)
    violations = uniqueness_violations(leaves)
    if not violations:
        return checked
    extra = sum(item["count"] - 1 for item in violations)
    return StateVector(
        intact=checked.intact,
        valid=checked.valid,
        complete=checked.complete,
        settled=_join_component("S", checked.settled, f"conflict({extra})"),
    )


def i6_key(leaf: AnchorLeaf) -> tuple[str, str, str, str]:
    """(scope, subject_kind, subject_id, claim_type) — the I6 uniqueness key."""
    return (
        str(leaf.scope),
        str(leaf.subject_kind),
        str(leaf.subject_id),
        str(leaf.claim_type),
    )


def uniqueness_violations(leaves: Iterable[AnchorLeaf]) -> list[dict[str, Any]]:
    """Active claims sharing an I6 key (>1) — deterministic ordering."""
    groups: dict[tuple[str, str, str, str], list[tuple[str, int]]] = {}
    for leaf in active_leaves(leaves):
        groups.setdefault(i6_key(leaf), []).append(
            (str(leaf.anchor_id), int(leaf.generation))
        )
    violations: list[dict[str, Any]] = []
    for key in sorted(groups):
        claims = sorted(groups[key])
        if len(claims) > 1:
            violations.append(
                {
                    "key": list(key),
                    "claims": [{"anchor_id": a, "generation": g} for a, g in claims],
                    "count": len(claims),
                }
            )
    return violations


def assert_i6_unique(leaves: Iterable[AnchorLeaf]) -> None:
    violations = uniqueness_violations(leaves)
    if violations:
        first = violations[0]
        raise I6ViolationError(
            f"I6 uniqueness violated for {first['key']}: {first['count']} active claims"
        )


# ---------------------------------------------------------------------------
# folder implementation
# ---------------------------------------------------------------------------


class StateVectorFolder:
    """Implementation of `core.api.StateVectorFolder` (structural protocol)."""

    def join(self, left: StateVector, right: StateVector) -> StateVector:
        left_checked = validate_vector(left)
        right_checked = validate_vector(right)
        return StateVector(
            intact=_join_component("I", left_checked.intact, right_checked.intact),
            valid=_join_component("V", left_checked.valid, right_checked.valid),
            complete=_join_component("C", left_checked.complete, right_checked.complete),
            settled=_join_component("S", left_checked.settled, right_checked.settled),
        )

    def from_leaves(self, leaves: Iterable[AnchorLeaf]) -> StateVector:
        snapshot = tuple(leaves)
        accumulator = BOTTOM
        for leaf in active_leaves(snapshot):
            accumulator = self.join(accumulator, _leaf_vector(leaf))
        return apply_uniqueness(accumulator, snapshot)

    def fold(self, vectors: Iterable[StateVector]) -> StateVector:
        accumulator = BOTTOM
        for vector in vectors:
            accumulator = self.join(accumulator, vector)
        return accumulator


# ---------------------------------------------------------------------------
# independent replay (differential oracle for fold == replay)
# ---------------------------------------------------------------------------


def replay_state(leaves: Sequence[AnchorLeaf]) -> StateVector:
    """Straight-line replay oracle: scan leaves once, no incremental reuse."""
    intact_rank = 0
    intact_count = 0
    valid_rank = 0
    valid_count = 0
    complete_rank = 0
    complete_count = 0
    settled_rank = 0
    settled_count = 0

    active = active_leaves(leaves)
    for leaf in active:
        vector = _leaf_vector(leaf)
        sev, cnt = _parse("I", vector.intact)
        if sev > intact_rank:
            intact_rank, intact_count = sev, cnt
        elif sev == intact_rank:
            intact_count = max(intact_count, cnt)
        sev, cnt = _parse("V", vector.valid)
        if sev > valid_rank:
            valid_rank, valid_count = sev, cnt
        elif sev == valid_rank:
            valid_count = max(valid_count, cnt)
        sev, cnt = _parse("C", vector.complete)
        if sev > complete_rank:
            complete_rank, complete_count = sev, cnt
        elif sev == complete_rank:
            complete_count = max(complete_count, cnt)
        sev, cnt = _parse("S", vector.settled)
        if sev > settled_rank:
            settled_rank, settled_count = sev, cnt
        elif sev == settled_rank:
            settled_count = max(settled_count, cnt)

    violations = uniqueness_violations(leaves)
    if violations:
        extra = sum(item["count"] - 1 for item in violations)
        sev, cnt = _parse("S", f"conflict({extra})")
        if sev > settled_rank:
            settled_rank, settled_count = sev, cnt
        elif sev == settled_rank:
            settled_count = max(settled_count, cnt)

    return StateVector(
        intact=_render("I", intact_rank, intact_count),
        valid=_render("V", valid_rank, valid_count),
        complete=_render("C", complete_rank, complete_count),
        settled=_render("S", settled_rank, settled_count),
    )


_DEFAULT_FOLDER = StateVectorFolder()


def join(left: StateVector, right: StateVector) -> StateVector:
    return _DEFAULT_FOLDER.join(left, right)


def from_leaves(leaves: Iterable[AnchorLeaf]) -> StateVector:
    return _DEFAULT_FOLDER.from_leaves(leaves)


def fold(vectors: Iterable[StateVector]) -> StateVector:
    return _DEFAULT_FOLDER.fold(vectors)


__all__ = [
    "I_LEVELS",
    "V_LEVELS",
    "C_LEVELS",
    "S_LEVELS",
    "BOTTOM",
    "INACTIVE_STATUSES",
    "QUARANTINED_STATUSES",
    "StateVectorError",
    "I6ViolationError",
    "StateVectorFolder",
    "validate_vector",
    "normalize_component",
    "is_excluded",
    "is_quarantined",
    "active_leaves",
    "i6_key",
    "uniqueness_violations",
    "apply_uniqueness",
    "assert_i6_unique",
    "replay_state",
    "join",
    "from_leaves",
    "fold",
]
