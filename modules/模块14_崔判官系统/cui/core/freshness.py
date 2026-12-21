"""Change-source freshness state machine (``cui.core/2.0.0``, f37 WP-05).

The tracker owns the explicit eight-state lifecycle of the change source
(``lifecycle-plan.md`` §2.1):

* ``INITIALIZING`` -- first index build, no usable generation on disk yet.
* ``FRESH``        -- persistent source + armed + all shards complete +
  reconcile covered + lag 0 + overflow 0 + no stop/missed window + no blind
  spot + no integrity/quarantine/homura fault.
* ``STALE``        -- any overflow / lag / stop window / rebaseline required.
* ``DEGRADED``     -- usable but structurally incomplete: watcher-only,
  read-only, blind spot, shards incomplete, no reconcile coverage, torn tail,
  or a stopped Homura (C-AD-8).
* ``UNKNOWN``      -- no source / not armed / closed.
* ``REBUILDING``   -- a previous generation exists, a new one is being built.
* ``QUARANTINED``  -- integrity self-check failed; the generation is isolated.
* ``DRAINING``     -- safe shutdown / hand-off; no new deltas are taken.

Design rules (f37 ``gap-plan.md`` §1.4 / ``lifecycle-plan.md`` §2.2):

* ``classify()`` only computes a *candidate* target from the snapshot fields;
  it never reads the current state and never assigns.  Every write goes
  through ``transition(current, target, evidence)`` which is guarded by the
  40-entry whitelist.  The 16 explicit illegal pairs and any out-of-table
  target are rejected and audited in ``blocked_transitions`` (I-9).
* Recovery must travel through ``REBUILDING``: ``STALE -> FRESH`` and
  ``STALE -> DEGRADED`` are blocked, and ``QUARANTINED`` may only leave via
  ``REBUILDING`` / ``INITIALIZING`` / ``DRAINING`` — **every** one of those
  exits requires a non-blank ``evidence["authorized_by"]`` (strict B-1,
  ``GROUP_CONTRACT_STRICT.md`` §1.2).  An authorized exit also clears the
  quarantine / integrity markers and arms the matching in-progress op so that
  the landed state and ``classify()`` agree.
* ``watcher-only`` can **never** become ``FRESH`` (persistent is required).
* A ``count == 0`` read is only an overflow when the *caller* observed the
  RDCW ``TRUE + zero bytes`` form.  A plain empty poll is not an overflow.
* Illegal / unknown ops are surfaced as explicit issues, never guessed.

The four-value constants (``FRESHNESS_VALUES``) and the legacy ``signal``
kind names are kept for compatibility; the raw four-value matrix now recovers
through ``REBUILDING`` instead of a silent ``STALE -> FRESH`` wash-out.

This module is standard-library only (plus ``..errors``); the core must never
import an adapter.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from ..errors import CuiError

FRESH = "FRESH"
STALE = "STALE"
DEGRADED = "DEGRADED"
UNKNOWN = "UNKNOWN"
INITIALIZING = "INITIALIZING"
REBUILDING = "REBUILDING"
QUARANTINED = "QUARANTINED"
DRAINING = "DRAINING"

FRESHNESS_VALUES = (FRESH, STALE, DEGRADED, UNKNOWN)

STATES = (INITIALIZING, FRESH, STALE, DEGRADED, UNKNOWN, REBUILDING, QUARANTINED, DRAINING)

TRANSITION_TABLE_VERSION = "lifecycle-8state-1.0.0"

LEGAL_TRANSITIONS: dict[str, tuple[str, ...]] = {
    INITIALIZING: (FRESH, DEGRADED, STALE, UNKNOWN, QUARANTINED, DRAINING),
    FRESH: (STALE, DEGRADED, UNKNOWN, REBUILDING, QUARANTINED, DRAINING),
    STALE: (REBUILDING, UNKNOWN, QUARANTINED, DRAINING),
    DEGRADED: (FRESH, STALE, REBUILDING, UNKNOWN, QUARANTINED, DRAINING),
    UNKNOWN: (INITIALIZING, REBUILDING, DEGRADED, QUARANTINED, DRAINING),
    REBUILDING: (FRESH, DEGRADED, STALE, QUARANTINED, UNKNOWN, DRAINING),
    QUARANTINED: (REBUILDING, INITIALIZING, DRAINING),
    DRAINING: (INITIALIZING, REBUILDING, DEGRADED, UNKNOWN),
}

ALL_TRANSITIONS: tuple[tuple[str, str], ...] = tuple(
    (source, target) for source in STATES for target in STATES if source != target
)

_LEGAL_PAIRS: frozenset[tuple[str, str]] = frozenset(
    (source, target) for source, targets in LEGAL_TRANSITIONS.items() for target in targets
)

# Authorized QUARANTINED exits arm the op that makes ``classify()`` agree with
# the landed state (B-1): REBUILDING -> rebaseline, INITIALIZING -> cold_init,
# DRAINING -> drain.
_QUARANTINE_EXIT_OPS = {
    REBUILDING: "rebaseline",
    INITIALIZING: "cold_init",
    DRAINING: "drain",
}

ILLEGAL_TRANSITIONS: frozenset[tuple[str, str]] = frozenset(
    pair for pair in ALL_TRANSITIONS if pair not in _LEGAL_PAIRS
)


def transition_table() -> list[dict[str, Any]]:
    """Return the full 56-row transition table as ``{from,to,allowed}`` rows."""

    return [
        {"from": source, "to": target, "allowed": (source, target) in _LEGAL_PAIRS}
        for source, target in ALL_TRANSITIONS
    ]


# Canonical source kinds.
SOURCE_PERSISTENT = "persistent"
SOURCE_WATCHER = "watcher"
SOURCE_GIT = "git"
SOURCE_NONE = "none"

# Target directory-event vocabulary (GAP-D1 single change schema).
OP_ADD = "add"
OP_MODIFY = "modify"
OP_DELETE = "delete"
OP_RENAME = "rename"
NORMALIZED_OPS = (OP_ADD, OP_MODIFY, OP_DELETE, OP_RENAME)

# Source vocabularies -> canonical op.
_OP_ALIASES = {
    # add family (CUI ``add``, HTM1 ``add``, watcher ``add``)
    "add": OP_ADD,
    "added": OP_ADD,
    "create": OP_ADD,
    "created": OP_ADD,
    "new": OP_ADD,
    # CUI models a newly observed symlink as a new entry.
    "symlink": OP_ADD,
    # modify family (CUI ``change``, HTM1 ``modify``)
    "change": OP_MODIFY,
    "changed": OP_MODIFY,
    "modify": OP_MODIFY,
    "modified": OP_MODIFY,
    "write": OP_MODIFY,
    "written": OP_MODIFY,
    "update": OP_MODIFY,
    "updated": OP_MODIFY,
    # delete family (CUI ``unlink``, HTM1 ``delete``)
    "unlink": OP_DELETE,
    "unlinked": OP_DELETE,
    "delete": OP_DELETE,
    "deleted": OP_DELETE,
    "remove": OP_DELETE,
    "removed": OP_DELETE,
    # rename family
    "rename": OP_RENAME,
    "renamed": OP_RENAME,
    "rename_old": OP_RENAME,
    "rename_new": OP_RENAME,
    "move": OP_RENAME,
    "moved": OP_RENAME,
}

_PERSISTENT_KINDS = {
    "persistent",
    "usn",
    "ledger",
    "journal",
    "durable",
    "sqlite",
    "replay",
    "scripted",
}
_WATCHER_KINDS = {
    "watcher",
    "watcher_only",
    "watcher-only",
    "rdcw",
    "rdcw_only",
    "rdcw-only",
}
_GIT_KINDS = {"git", "git_only", "git-only"}
_NONE_KINDS = {"", "none", "null", "disabled", "off", "unknown"}

_ARMED_STATES = {"ready", "running", "armed", "active", "ok"}


def canonical_source_kind(value: Any) -> str:
    """Normalize a raw source label to ``persistent|watcher|git|<text>|none``."""

    if value is None:
        return SOURCE_NONE
    text = str(value).strip().lower()
    if text in _NONE_KINDS:
        return SOURCE_NONE
    if text in _PERSISTENT_KINDS:
        return SOURCE_PERSISTENT
    if text in _WATCHER_KINDS:
        return SOURCE_WATCHER
    if text in _GIT_KINDS:
        return SOURCE_GIT
    return text


def normalize_op(op: Any) -> str | None:
    """Return the canonical op or ``None`` when the op must not be guessed."""

    if op is None:
        return None
    text = str(op).strip().lower()
    if not text:
        return None
    return _OP_ALIASES.get(text)


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _authorized_by_value(evidence: Any) -> str | None:
    """Return a non-blank ``authorized_by`` string from a mapping, else ``None``."""

    if not isinstance(evidence, Mapping):
        return None
    value = evidence.get("authorized_by")
    if isinstance(value, str) and value.strip():
        return value
    return None


_OP_VOCAB = {
    "cold_init": "cold_init",
    "cold-init": "cold_init",
    "coldinit": "cold_init",
    "init": "cold_init",
    "initialize": "cold_init",
    "initializing": "cold_init",
    "rebaseline": "rebaseline",
    "rebase": "rebaseline",
    "rebuild": "rebaseline",
    "rebuilding": "rebaseline",
    "repair": "rebaseline",
    "drain": "drain",
    "draining": "drain",
    "none": "none",
    "idle": "none",
}


def normalize_op_in_progress(value: Any) -> str:
    """Normalize ``op_in_progress`` to ``cold_init|rebaseline|drain|none``."""

    if value is None:
        return "none"
    text = str(value).strip().lower()
    if not text:
        return "none"
    return _OP_VOCAB.get(text, text)


def classify(snapshot: Mapping[str, Any]) -> str:
    """Compute the candidate state from snapshot fields (never reads current).

    The candidate is *not* a state write: callers must pass it through
    :meth:`FreshnessTracker.transition`, which only accepts the 40 legal
    pairs.  Priority order follows ``GROUP_CONTRACT_EXT_8STATE.md`` §3.4.
    """

    if not isinstance(snapshot, Mapping):
        return DEGRADED
    get = snapshot.get

    integrity = str(get("integrity") or "").strip().lower()
    if bool(get("quarantine_flag")) or integrity == "corrupt":
        return QUARANTINED

    op = normalize_op_in_progress(get("op_in_progress"))
    if op == "drain":
        return DRAINING

    source_kind = str(get("source_kind") or SOURCE_NONE).strip().lower()
    if bool(get("closed")) or not bool(get("armed")) or source_kind in ("", SOURCE_NONE):
        return UNKNOWN

    if op == "cold_init":
        return INITIALIZING

    if op == "rebaseline":
        return REBUILDING

    if get("index_present") is False:
        return INITIALIZING

    if (
        _as_int(get("overflow_count")) > 0
        or _as_int(get("lag")) > 0
        or _as_int(get("stop_missed")) > 0
        or bool(get("rebaseline_required"))
    ):
        return STALE

    blind = get("blind_spots")
    if isinstance(blind, str):
        has_blind = bool(blind.strip())
    else:
        try:
            has_blind = bool(list(blind)) if blind is not None else False
        except TypeError:
            has_blind = False

    if (
        bool(get("homura_down"))
        or source_kind == SOURCE_WATCHER
        or bool(get("read_only"))
        or has_blind
    ):
        return DEGRADED

    if integrity == "torn_tail":
        return DEGRADED

    if bool(get("shards_incomplete")):
        return DEGRADED

    if not bool(get("shards_complete")) or not bool(get("reconcile_covered")):
        return DEGRADED

    lag = get("lag")
    if lag is None or _as_int(lag) != 0 or not bool(get("persistent")):
        return DEGRADED

    return FRESH


@dataclass(frozen=True)
class ReconcileBudget:
    """Periodic reconcile budget (Q11/Q12: 20k files / 64MiB / 15-20s / 300s).

    ``plan_slices`` must cover *every* file/byte and keep each slice inside the
    per-slice file/byte budget.  The per-slice wall is clamped to
    ``[slice_seconds_min, slice_seconds_max]``; ``round_seconds`` bounds the
    whole round (informational — a round that exceeds it must be split by the
    caller rather than silently accepted).
    """

    max_files: int = 20_000
    max_bytes: int = 64 * 1024 * 1024
    slice_seconds_min: float = 15.0
    slice_seconds_max: float = 20.0
    round_seconds: float = 300.0

    def __post_init__(self) -> None:
        if int(self.max_files) <= 0:
            raise CuiError("CUI-E-100", "max_files must be > 0", field="max_files")
        if int(self.max_bytes) <= 0:
            raise CuiError("CUI-E-100", "max_bytes must be > 0", field="max_bytes")
        if float(self.slice_seconds_min) < 0 or float(self.slice_seconds_max) < 0:
            raise CuiError("CUI-E-100", "slice seconds must be >= 0", field="slice_seconds")
        if float(self.slice_seconds_min) > float(self.slice_seconds_max):
            raise CuiError(
                "CUI-E-100",
                "slice_seconds_min must be <= slice_seconds_max",
                field="slice_seconds",
            )
        if float(self.round_seconds) <= 0:
            raise CuiError("CUI-E-100", "round_seconds must be > 0", field="round_seconds")

    def plan_slices(self, total_files: int, total_bytes: int) -> list[dict[str, Any]]:
        """Split the total work into slices that fully cover it."""

        files = max(0, _as_int(total_files))
        nbytes = max(0, _as_int(total_bytes))
        if files == 0 and nbytes == 0:
            return []
        by_files = math.ceil(files / int(self.max_files)) if files else 0
        by_bytes = math.ceil(nbytes / int(self.max_bytes)) if nbytes else 0
        count = max(1, by_files, by_bytes)

        base_files, rem_files = divmod(files, count)
        base_bytes, rem_bytes = divmod(nbytes, count)
        slice_seconds = float(self.slice_seconds_max)
        plan: list[dict[str, Any]] = []
        for index in range(count):
            plan.append(
                {
                    "index": index,
                    "files": base_files + (1 if index < rem_files else 0),
                    "bytes": base_bytes + (1 if index < rem_bytes else 0),
                    "slice_seconds": slice_seconds,
                }
            )
        return plan

    def plan_round(self, total_files: int, total_bytes: int) -> dict[str, Any]:
        """Return the slice plan plus a round-level budget verdict."""

        slices = self.plan_slices(total_files, total_bytes)
        estimated = float(len(slices)) * float(self.slice_seconds_max)
        within = estimated <= float(self.round_seconds)
        return {
            "budget": {
                "max_files": int(self.max_files),
                "max_bytes": int(self.max_bytes),
                "slice_seconds_min": float(self.slice_seconds_min),
                "slice_seconds_max": float(self.slice_seconds_max),
                "round_seconds": float(self.round_seconds),
            },
            "slices": slices,
            "slice_count": len(slices),
            "covers_files": sum(int(item["files"]) for item in slices) == max(0, _as_int(total_files)),
            "covers_bytes": sum(int(item["bytes"]) for item in slices) == max(0, _as_int(total_bytes)),
            "max_slice_files": max((int(item["files"]) for item in slices), default=0),
            "max_slice_bytes": max((int(item["bytes"]) for item in slices), default=0),
            "within_slice_budget": all(
                int(item["files"]) <= int(self.max_files)
                and int(item["bytes"]) <= int(self.max_bytes)
                and float(self.slice_seconds_min)
                <= float(item["slice_seconds"])
                <= float(self.slice_seconds_max)
                for item in slices
            ),
            "round_seconds_estimate": estimated,
            "round_within_budget": within,
        }


class FreshnessTracker:
    """Explicit eight-state freshness for one change source."""

    def __init__(self, *, budget: ReconcileBudget | None = None) -> None:
        self._budget = budget or ReconcileBudget()
        self._state = UNKNOWN
        self._state_since = time.time()
        self._state_reason = "no_source"
        self._evidence_ref: Any = None
        self._reasons: list[str] = ["no_source", "unarmed"]
        self._transitions: list[dict[str, Any]] = []
        self._blocked_transitions: list[dict[str, Any]] = []

        self._source_kind = SOURCE_NONE
        self._armed = False
        self._persistent = False
        self._shards_complete = False
        self._shards_incomplete = False
        self._shard_complete_ratio: float | None = None
        self._reconcile_covered = False
        self._lag: int | None = None
        self._overflow_count = 0
        self._rebaseline_required = False
        self._stop_missed = 0
        self._read_only = False
        self._blind_spots: set[str] = set()
        self._closed = False

        self._integrity: str | None = None
        self._quarantine_flag = False
        self._op_in_progress = "none"
        self._index_present: bool | None = None

        self._homura_down = False
        self._homura_missed = 0
        self._homura_coverage: Any = None

        self._expected = 0
        self._observed = 0
        self._op_counts: dict[str, int] = {}
        self._dir_events = 0
        self._issues: list[dict[str, Any]] = []
        self._last_overflow: Mapping[str, Any] | None = None
        self._reconcile_plan: list[dict[str, Any]] = []

    # ----------------------------------------------------------- properties
    @property
    def state(self) -> str:
        return self._state

    @property
    def state_since(self) -> float:
        return self._state_since

    @property
    def state_reason(self) -> str:
        return self._state_reason

    @property
    def evidence_ref(self) -> Any:
        return self._evidence_ref

    @property
    def reasons(self) -> list[str]:
        return list(self._reasons)

    @property
    def transitions(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._transitions]

    @property
    def blocked_transitions(self) -> list[dict[str, Any]]:
        return [dict(item) for item in self._blocked_transitions]

    @property
    def blocked_count(self) -> int:
        return len(self._blocked_transitions)

    @property
    def transition_table_version(self) -> str:
        return TRANSITION_TABLE_VERSION

    def legal_targets(self) -> tuple[str, ...]:
        """The legal targets of the current state (40-entry whitelist slice)."""

        return tuple(LEGAL_TRANSITIONS.get(self._state, ()))

    def illegal_targets(self) -> tuple[str, ...]:
        """The targets that ``transition`` would reject from the current state."""

        legal = set(self.legal_targets())
        return tuple(target for target in STATES if target != self._state and target not in legal)

    # -------------------------------------------------------- transition
    def transition(self, target: str, evidence: Mapping[str, Any] | None = None) -> str:
        """The single state write point: only exact legal ``(from, to)`` pairs land.

        ``target`` must be one of the eight ``STATES`` strings, matched
        **exactly** (case-sensitive, no surrounding whitespace).  Whitespace /
        case variants (``" fresh "``, ``"fresh"``, ``"DRAIN"``), the empty
        string and non-string values are out-of-table and are audited as
        ``table_out`` without writing the state.  Only an exact same-state
        target is a no-op.

        Gates:

        * **Every** ``QUARANTINED -> *`` legal exit (``REBUILDING``,
          ``INITIALIZING``, ``DRAINING``) requires ``evidence["authorized_by"]``
          to be a non-blank string; otherwise ``authorized_by_required``.
          Isolation markers are only released on the authorized path, and the
          exit arms ``op_in_progress`` (``rebaseline`` / ``cold_init`` /
          ``drain``) so the landed state and ``classify()`` agree.
        * ``DEGRADED -> FRESH`` requires the five-field evidence gate; a call
          **without** evidence is blocked too
          (``degraded_fresh_evidence_required``).  The automatic
          ``_recompute`` path supplies ``_state_fields()`` under
          ``evidence["fields"]`` and therefore satisfies the gate.

        History: the earlier contract accepted ``str(target).strip().upper()``
        and let a ``DEGRADED -> FRESH`` call without evidence pass on the plain
        whitelist.  Both behaviours are superseded by
        ``GROUP_CONTRACT_STRICT.md`` (2026-11-16); the old description is kept
        only as a historical note.
        """

        previous = self._state
        if not isinstance(target, str) or target not in STATES:
            display = target if isinstance(target, str) else repr(target)
            return self._record_blocked(previous, display, evidence, "table_out")
        name = target
        if name == previous:
            return self._state
        if (previous, name) not in _LEGAL_PAIRS:
            return self._record_blocked(previous, name, evidence, "illegal")
        if previous == QUARANTINED:
            if _authorized_by_value(evidence) is None:
                return self._record_blocked(
                    previous, name, evidence, "authorized_by_required"
                )
        if (previous, name) == (DEGRADED, FRESH):
            if not isinstance(evidence, Mapping) or not self._degraded_fresh_evidence_ok(
                evidence
            ):
                return self._record_blocked(
                    previous, name, evidence, "degraded_fresh_evidence_required"
                )

        if previous == QUARANTINED:
            # Authorized exit: the isolation no longer holds, and the target's
            # in-progress op keeps ``classify()`` aligned with the new state.
            self._quarantine_flag = False
            self._integrity = None
            op = _QUARANTINE_EXIT_OPS.get(name)
            if op is not None:
                self._op_in_progress = op

        self._state = name
        self._state_since = time.time()
        reason = None
        if isinstance(evidence, Mapping):
            reason = evidence.get("reason")
        self._state_reason = str(reason) if reason else "transition"
        self._evidence_ref = dict(evidence) if isinstance(evidence, Mapping) else evidence
        self._transitions.append(
            {
                "from": previous,
                "to": name,
                "reason": list(self._reasons),
                "state_reason": self._state_reason,
                "evidence": self._evidence_ref,
                "ts": self._state_since,
            }
        )
        if len(self._transitions) > 1024:
            del self._transitions[: len(self._transitions) - 1024]
        return self._state

    def _record_blocked(
        self,
        previous: str,
        target: str,
        evidence: Mapping[str, Any] | None,
        reason: str,
    ) -> str:
        self._state_reason = "transition_blocked"
        self._evidence_ref = dict(evidence) if isinstance(evidence, Mapping) else evidence
        self._blocked_transitions.append(
            {
                "from": previous,
                "to": target,
                "state": self._state,
                "reason": reason,
                "evidence": self._evidence_ref,
                "ts": time.time(),
            }
        )
        if len(self._blocked_transitions) > 1024:
            del self._blocked_transitions[: len(self._blocked_transitions) - 1024]
        return self._state

    @staticmethod
    def _degraded_fresh_evidence_ok(evidence: Mapping[str, Any]) -> bool:
        """``DEGRADED -> FRESH`` gate: source upgrade + full coverage reconcile.

        Every one of the five evidence keys must be **present**: ``persistent``,
        ``shards_complete``, ``reconcile_covered``, ``lag``, ``source_kind``,
        ``read_only`` and ``blind_spots``.  A missing ``source_kind`` /
        ``read_only`` / ``blind_spots`` key is not treated as "clear" — it is
        blocked (``degraded_fresh_evidence_required``).  The automatic
        ``_recompute`` path always passes ``_state_fields()`` which contains all
        of them.
        """

        fields = evidence.get("fields")
        if not isinstance(fields, Mapping):
            fields = evidence
        if fields.get("persistent") is not True:
            return False
        if fields.get("shards_complete") is not True:
            return False
        if fields.get("reconcile_covered") is not True:
            return False
        lag = fields.get("lag")
        if lag is None or _as_int(lag) != 0:
            return False
        if "source_kind" not in fields:
            return False
        if canonical_source_kind(fields.get("source_kind")) == SOURCE_WATCHER:
            return False
        if "read_only" not in fields:
            return False
        if fields.get("read_only"):
            return False
        if "blind_spots" not in fields:
            return False
        blind = fields.get("blind_spots")
        if isinstance(blind, str):
            return not blind.strip()
        try:
            return not list(blind)
        except TypeError:
            return False

    def classify(self, snapshot: Mapping[str, Any] | None = None) -> str:
        """Return the candidate state without writing it."""

        return classify(snapshot if isinstance(snapshot, Mapping) else self._state_fields())

    def _state_fields(self) -> dict[str, Any]:
        return {
            "source_kind": self._source_kind,
            "armed": self._armed,
            "persistent": self._persistent,
            "shards_complete": self._shards_complete,
            "shards_incomplete": self._shards_incomplete,
            "shard_complete_ratio": self._shard_complete_ratio,
            "reconcile_covered": self._reconcile_covered,
            "lag": self._lag,
            "overflow_count": self._overflow_count,
            "rebaseline_required": self._rebaseline_required,
            "stop_missed": self._stop_missed,
            "read_only": self._read_only,
            "blind_spots": sorted(self._blind_spots),
            "closed": self._closed,
            "integrity": self._integrity,
            "quarantine_flag": self._quarantine_flag,
            "op_in_progress": self._op_in_progress,
            "index_present": self._index_present,
            "homura_down": self._homura_down,
        }

    @property
    def expected(self) -> int:
        return self._expected

    @property
    def observed(self) -> int:
        return self._observed

    @property
    def capture_ratio(self) -> float | None:
        if self._expected <= 0:
            return None
        return float(self._observed) / float(self._expected)

    @property
    def budget(self) -> ReconcileBudget:
        return self._budget

    # --------------------------------------------------------- source state
    def on_attach(self, source_status: Any = None) -> str:
        """Infer ``source_kind/armed/persistent`` from a source ``status()``.

        ``source_status`` may be ``None`` (no source), a mapping (the adapter
        ``status()`` payload), or a bare source label string.
        """

        status: Mapping[str, Any] = {}
        if isinstance(source_status, Mapping):
            status = source_status
        elif isinstance(source_status, str):
            status = {"source": source_status}

        raw_kind = status.get("source_kind")
        if raw_kind is None:
            raw_kind = status.get("source")
        kind = canonical_source_kind(raw_kind)
        self._source_kind = kind

        persistent = status.get("persistent")
        if persistent is None:
            persistent = kind == SOURCE_PERSISTENT
        self._persistent = bool(persistent)

        armed = status.get("armed")
        if armed is None:
            state = str(status.get("state") or "").strip().lower()
            if state:
                armed = state in _ARMED_STATES
            else:
                # A source with no explicit state is armed only when it models
                # a durable/replayable ledger; a bare watcher label is armed by
                # the caller via ``freshness_signal("source", ...)``.
                armed = kind == SOURCE_PERSISTENT
        self._armed = bool(armed) and kind != SOURCE_NONE and not self._closed

        read_only = status.get("read_only", status.get("readonly"))
        if read_only is not None:
            self._read_only = bool(read_only)

        blind = status.get("blind_spot_flags", status.get("blind_spots"))
        if blind is not None:
            if isinstance(blind, str):
                self._blind_spots = {blind} if blind else set()
            else:
                try:
                    self._blind_spots = {str(item) for item in blind}
                except TypeError:
                    self._blind_spots = set()

        shards = status.get("shards_complete")
        if shards is None:
            ratio = status.get("shard_complete_ratio")
            if ratio is not None:
                try:
                    shards = float(ratio) >= 1.0
                except (TypeError, ValueError):
                    shards = None
        if shards is not None:
            self._shards_complete = bool(shards)

        self._recompute()
        return self._state

    def on_close(self) -> str:
        """Safe shutdown: freshness becomes ``UNKNOWN`` / unarmed."""

        self._closed = True
        self._armed = False
        self._source_kind = SOURCE_NONE
        self._op_in_progress = "none"
        self._recompute()
        return self._state

    # ------------------------------------------------------ failure signals
    def on_overflow(self, evidence: Any = None) -> str:
        """Record an overflow (STALE + rebaseline required).

        ``count == 0`` semantics: a *normal empty poll* must not be counted as
        an overflow.  When ``evidence`` is a mapping, it is only an overflow
        when the caller reported the RDCW ``TRUE + zero bytes`` form
        (``read_ok/read_returned/returned is True`` and ``bytes/count == 0``)
        or explicitly set ``overflow/is_overflow is True``.  ``evidence=None``
        means the caller already classified it as an overflow.
        """

        counted = self._is_zero_byte_overflow(evidence)
        if not counted:
            self._issues.append(
                {
                    "kind": "overflow_ignored",
                    "reason": "not_true_zero_byte",
                    "evidence": dict(evidence) if isinstance(evidence, Mapping) else str(evidence),
                }
            )
            self._recompute()
            return self._state
        self._overflow_count += 1
        self._rebaseline_required = True
        self._last_overflow = dict(evidence) if isinstance(evidence, Mapping) else None
        self._recompute()
        return self._state

    @staticmethod
    def _is_zero_byte_overflow(evidence: Any) -> bool:
        if evidence is None:
            return True
        if not isinstance(evidence, Mapping):
            return True
        explicit = evidence.get("overflow", evidence.get("is_overflow"))
        if explicit is False:
            return False
        if explicit is True:
            return True
        read_ok = evidence.get(
            "read_ok", evidence.get("read_returned", evidence.get("returned"))
        )
        zero = evidence.get(
            "bytes",
            evidence.get("bytes_read", evidence.get("count", evidence.get("lp_bytes"))),
        )
        if read_ok is True and zero is not None and _as_int(zero, default=-1) == 0:
            return True
        # A normal empty batch / a non-true read is not the zero-byte overflow.
        return False

    def on_stop_window(self, missed: int = 50) -> str:
        """A stop window was observed; ``missed`` changes may be lost."""

        self._stop_missed += max(0, _as_int(missed))
        self._recompute()
        return self._state

    def on_rebaseline(self) -> str:
        """Start a rebaseline: candidate ``REBUILDING``, stale markers cleared."""

        self._op_in_progress = "rebaseline"
        self._rebaseline_required = True
        self._overflow_count = 0
        self._stop_missed = 0
        self._recompute()
        return self._state

    def on_reconcile(
        self,
        covered: Any,
        lag: int = 0,
        slices: Any = None,
    ) -> str:
        """Record a periodic reconcile round.

        ``covered`` may be a bool, a covered-slice count, or an iterable of
        covered slice indices.  ``covered=True`` is only honoured when *every*
        planned slice is covered (when the slice count is known).
        """

        total = self._slice_total(slices, covered)
        all_covered = self._coverage_complete(covered, total)
        self._reconcile_covered = all_covered
        self._lag = max(0, _as_int(lag))
        self._reconcile_plan = self._normalize_slices(slices)
        if all_covered and self._lag == 0:
            self._rebaseline_required = False
            self._stop_missed = 0
            if self._op_in_progress != "drain":
                self._op_in_progress = "none"
        self._recompute()
        return self._state

    @staticmethod
    def _normalize_slices(slices: Any) -> list[dict[str, Any]]:
        if slices is None:
            return []
        if isinstance(slices, Mapping):
            raw = slices.get("slices", [])
        elif isinstance(slices, (list, tuple)):
            raw = list(slices)
        else:
            return []
        out: list[dict[str, Any]] = []
        for index, item in enumerate(raw):
            if isinstance(item, Mapping):
                out.append(dict(item))
            else:
                out.append({"index": index, "value": item})
        return out

    @staticmethod
    def _slice_total(slices: Any, covered: Any) -> int | None:
        if slices is None:
            if isinstance(covered, bool):
                return None
            if isinstance(covered, int):
                return None
            if isinstance(covered, Iterable) and not isinstance(covered, (str, bytes, Mapping)):
                try:
                    items = list(covered)
                except TypeError:
                    return None
                return len(items)
            return None
        if isinstance(slices, bool):
            return None
        if isinstance(slices, int):
            return max(0, int(slices))
        if isinstance(slices, Mapping):
            total = slices.get("total", slices.get("slice_count"))
            if total is not None:
                return max(0, _as_int(total))
            raw = slices.get("slices")
            if isinstance(raw, (list, tuple)):
                return len(raw)
            return None
        if isinstance(slices, (list, tuple)):
            return len(slices)
        return None

    @staticmethod
    def _coverage_complete(covered: Any, total: int | None) -> bool:
        if isinstance(covered, bool):
            return covered
        if covered is None:
            return False
        if isinstance(covered, int):
            if total is None:
                return covered > 0
            return total > 0 and covered >= total
        if isinstance(covered, Mapping):
            items = list(covered.keys())
        elif isinstance(covered, Iterable) and not isinstance(covered, (str, bytes)):
            items = list(covered)
        else:
            return False
        if total is None:
            return bool(items)
        seen: set[int] = set()
        for item in items:
            if isinstance(item, bool):
                continue
            try:
                seen.add(int(item))
            except (TypeError, ValueError):
                return False
        return total > 0 and len(seen) >= total and all(0 <= i < total for i in seen)

    def on_shards(self, payload: Any = None) -> str:
        """Update shard completeness (``complete=True`` only when all complete)."""

        complete: Any = None
        if isinstance(payload, bool):
            complete = payload
        elif isinstance(payload, Mapping):
            complete = payload.get("complete", payload.get("shards_complete"))
            if complete is None:
                ratio = payload.get("shard_complete_ratio")
                if ratio is not None:
                    try:
                        complete = float(ratio) >= 1.0
                    except (TypeError, ValueError):
                        complete = None
            if complete is None:
                status = payload.get("shard_status")
                if isinstance(status, Mapping) and status:
                    complete = all(str(value).lower() == "complete" for value in status.values())
                elif isinstance(status, Iterable) and not isinstance(status, (str, bytes)):
                    values = list(status)
                    complete = bool(values) and all(
                        str(value).lower() == "complete" for value in values
                    )
        if complete is not None:
            self._shards_complete = bool(complete)
            self._shards_incomplete = not self._shards_complete
        self._recompute()
        return self._state

    # ------------------------------------------------ lifecycle (8-state)
    def on_integrity(self, result: Any) -> str:
        """Integrity verdict: ``corrupt`` -> QUARANTINED, ``torn_tail`` -> DEGRADED.

        ``ok`` only clears a ``torn_tail`` marker; a ``corrupt`` marker is
        released exclusively by :meth:`on_repair` (I-10 isolation is never
        auto-released).
        """

        value = result
        if isinstance(result, Mapping):
            value = result.get("integrity", result.get("result", result.get("status")))
        text = str(value or "").strip().lower()
        if text in ("corrupt", "corruption", "broken", "invalid"):
            self._integrity = "corrupt"
        elif text in ("torn_tail", "torn-tail", "torn", "tail_torn"):
            self._integrity = "torn_tail"
        elif text in ("ok", "good", "clean", "valid"):
            if self._integrity == "torn_tail":
                self._integrity = None
        else:
            self._issues.append(
                {
                    "kind": "unknown_integrity",
                    "result": dict(result) if isinstance(result, Mapping) else str(result),
                }
            )
        self._recompute(self._evidence_mapping(result))
        return self._state

    def on_index(self, payload: Any = None) -> str:
        """Index progress: ``cold_init`` -> INITIALIZING, completion clears ops."""

        data: Mapping[str, Any]
        if isinstance(payload, Mapping):
            data = payload
        elif isinstance(payload, bool):
            data = {"index_present": payload}
        else:
            data = {}

        if "op_in_progress" in data:
            self._op_in_progress = normalize_op_in_progress(data.get("op_in_progress"))

        if "index_present" in data:
            self._index_present = bool(data.get("index_present"))

        ratio = data.get("shard_complete_ratio", data.get("ratio"))
        if ratio is not None:
            try:
                value = float(ratio)
            except (TypeError, ValueError):
                value = None
            if value is not None:
                self._shard_complete_ratio = value
                self._shards_complete = value >= 1.0
                self._shards_incomplete = not self._shards_complete
                if self._shards_complete and self._op_in_progress != "drain":
                    self._op_in_progress = "none"

        self._recompute(self._evidence_mapping(payload))
        return self._state

    def on_quarantine(self, evidence: Any = None) -> str:
        """Explicit isolation (integrity / generation / duplicate-root fault)."""

        self._quarantine_flag = True
        self._recompute(self._evidence_mapping(evidence))
        return self._state

    def on_draining(self, evidence: Any = None) -> str:
        """Safe shutdown / hand-off: candidate ``DRAINING``, no new deltas.

        From ``QUARANTINED`` this is an authorized lifecycle exit: it goes
        through :meth:`transition` (``QUARANTINED -> DRAINING``), so a missing
        ``authorized_by`` is blocked as ``authorized_by_required`` and the
        in-progress op is **not** touched beforehand.  Every other state keeps
        the legacy behaviour (arm ``drain`` and recompute).
        """

        mapping = self._evidence_mapping(evidence)
        if self._state == QUARANTINED:
            return self.transition(DRAINING, mapping)

        self._op_in_progress = "drain"
        self._recompute(mapping)
        return self._state

    def on_repair(
        self, evidence: Any = None, *, authorized_by: Any = None
    ) -> str:
        """Authorized repair of an isolated generation: candidate ``REBUILDING``.

        Authorization is mandatory (I-10).  It is taken from
        ``evidence["authorized_by"]`` or the ``authorized_by`` keyword and must
        be a non-blank string.  Repair is only meaningful for an isolated
        generation: when the tracker is **not** ``QUARANTINED`` the call is
        audited as ``repair_requires_quarantined`` and no marker is cleared.
        When the authorization is missing on a ``QUARANTINED`` tracker the
        isolation markers are likewise **not** cleared: the call is audited as
        ``authorized_by_required`` and the current state is returned unchanged.
        With a valid authorization the state travels through
        :meth:`transition` (``QUARANTINED -> REBUILDING``) with the
        authorization carried in the evidence; **only after** that transition
        lands are the stale markers cleared (the isolation markers are released
        by ``transition`` itself).  If the transition is blocked, no marker is
        cleared and the current state is returned unchanged.  This ordering
        keeps an unarmed tracker (``classify() == UNKNOWN``) consistent: the
        repair either fully lands as ``REBUILDING`` or leaves ``QUARANTINED``
        untouched.
        """

        if self._state != QUARANTINED:
            return self._record_blocked(
                self._state, REBUILDING, evidence, "repair_requires_quarantined"
            )

        mapping = self._evidence_mapping(evidence)
        auth = authorized_by
        if auth is None and isinstance(mapping, Mapping):
            auth = mapping.get("authorized_by")
        if not isinstance(auth, str) or not auth.strip():
            return self._record_blocked(
                self._state, REBUILDING, evidence, "authorized_by_required"
            )

        merged: dict[str, Any] = dict(mapping) if isinstance(mapping, Mapping) else {}
        merged["authorized_by"] = auth

        # Transition first: it gates the authorized exit and releases the
        # quarantine / integrity markers plus ``op_in_progress``.  Never clear
        # anything before the state write has actually landed.
        result = self.transition(REBUILDING, merged)
        if result != REBUILDING:
            return result

        self._rebaseline_required = False
        self._overflow_count = 0
        self._stop_missed = 0
        self._reasons = self._build_reasons(REBUILDING)
        return self._state

    def on_homura_stop(self, missed: int = 0, coverage: Any = None) -> str:
        """Homura stopped: candidate ``DEGRADED`` (C-AD-8), never FRESH."""

        self._homura_down = True
        self._homura_missed = max(0, _as_int(missed))
        self._homura_coverage = coverage
        self._recompute()
        return self._state

    def on_homura_resume(self) -> str:
        """Homura resumed: ``DEGRADED -> FRESH`` when the rest still holds."""

        self._homura_down = False
        self._homura_missed = 0
        self._homura_coverage = None
        self._recompute()
        return self._state

    # ------------------------------------------------------------ events
    def expect(self, count: int) -> "FreshnessTracker":
        """Declare how many events make a full capture."""

        self._expected = max(0, _as_int(count))
        return self

    def observe_event(self, event: Any) -> str:
        """Observe one host event; classify directory ops, do not guess."""

        payload = getattr(event, "payload", None)
        if not isinstance(payload, Mapping):
            payload = {}
        raw_op = payload.get("op")
        if raw_op is None:
            raw_op = payload.get("action", payload.get("op_name", payload.get("kind")))
        path = payload.get("path")
        if path is None:
            path = payload.get("target")

        self._observed += 1

        if self._is_dir_event(payload, path):
            self._dir_events += 1

        if raw_op is None:
            self._issues.append(
                {
                    "kind": "missing_op",
                    "path": str(path) if path is not None else None,
                    "observation": self._observed,
                }
            )
            return self._state

        op = normalize_op(raw_op)
        if op is None:
            self._issues.append(
                {
                    "kind": "unknown_op",
                    "op": raw_op,
                    "path": str(path) if path is not None else None,
                    "observation": self._observed,
                }
            )
            return self._state

        if op == OP_RENAME:
            source = payload.get(
                "from",
                payload.get(
                    "src",
                    payload.get("old_path", payload.get("old", payload.get("from_path"))),
                ),
            )
            if source is None or str(source).strip() == "":
                self._issues.append(
                    {
                        "kind": "rename_missing_from",
                        "op": raw_op,
                        "path": str(path) if path is not None else None,
                        "observation": self._observed,
                    }
                )
                return self._state

        self._op_counts[op] = self._op_counts.get(op, 0) + 1
        return self._state

    @staticmethod
    def _is_dir_event(payload: Mapping[str, Any], path: Any) -> bool:
        flag = payload.get("is_dir", payload.get("is_directory"))
        if flag is not None:
            return bool(flag)
        kind = str(payload.get("object_type") or payload.get("type") or "").lower()
        if kind in ("dir", "directory"):
            return True
        return isinstance(path, str) and path.endswith("/")

    # ------------------------------------------------------------- signal
    def signal(self, kind: str, payload: Any = None) -> str:
        """Single external signal entry (used by ``Runtime.freshness_signal``)."""

        name = str(kind or "").strip().lower()
        if name in ("overflow", "rdcw_overflow"):
            return self.on_overflow(payload)
        if name in ("reconcile", "reconcile_round"):
            data = payload if isinstance(payload, Mapping) else {}
            return self.on_reconcile(
                data.get("covered", False),
                data.get("lag", 0),
                data.get("slices"),
            )
        if name in ("stop", "stop_window", "downtime"):
            missed = payload.get("missed", 50) if isinstance(payload, Mapping) else (payload if payload is not None else 50)
            return self.on_stop_window(_as_int(missed, default=0))
        if name in ("rebaseline", "rebuild"):
            return self.on_rebaseline()
        if name in ("source", "attach"):
            return self.on_attach(payload)
        if name in ("shards", "shard", "shards_complete"):
            return self.on_shards(payload)
        if name == "drain":
            raise CuiError(
                "CUI-E-100",
                "drain is not a lifecycle target; use DRAINING",
                field="kind",
            )
        if name == "close":
            return self.on_close()
        if name in ("homura_stop", "homura_down"):
            data = payload if isinstance(payload, Mapping) else {}
            return self.on_homura_stop(
                data.get("missed", 0),
                data.get("coverage"),
            )
        if name in ("homura_resume", "homura_up"):
            return self.on_homura_resume()
        if name in ("integrity", "integrity_result"):
            return self.on_integrity(payload)
        if name in ("index", "index_progress"):
            return self.on_index(payload)
        if name in ("quarantine", "isolate"):
            return self.on_quarantine(payload)
        if name == "draining":
            return self.on_draining(payload)
        if name in ("repair", "repaired"):
            return self.on_repair(payload)
        if name in ("lifecycle", "transition"):
            data = payload if isinstance(payload, Mapping) else {}
            target = data.get("target", payload if isinstance(payload, str) else None)
            evidence = data.get("evidence")
            return self.transition(target, evidence if isinstance(evidence, Mapping) else None)
        raise CuiError(
            "CUI-E-100",
            f"unknown freshness signal kind: {kind!r}",
            field="kind",
        )

    # ------------------------------------------------------------ compute
    def _is_watcher_only(self) -> bool:
        return self._source_kind == SOURCE_WATCHER

    def _compute_state(self) -> str:
        return classify(self._state_fields())

    def _build_reasons(self, state: str) -> list[str]:
        reasons: list[str] = []
        if self._closed:
            reasons.append("closed")
        if self._source_kind == SOURCE_NONE:
            reasons.append("no_source")
        if not self._armed:
            reasons.append("unarmed")
        if self._integrity == "corrupt":
            reasons.append("integrity_corrupt")
        if self._quarantine_flag:
            reasons.append("quarantined")
        if self._op_in_progress == "drain":
            reasons.append("draining")
        elif self._op_in_progress == "cold_init":
            reasons.append("cold_init")
        elif self._op_in_progress == "rebaseline":
            reasons.append("rebuilding")
        if self._overflow_count > 0:
            reasons.append("overflow")
        if self._rebaseline_required:
            reasons.append("rebaseline_required")
        if self._lag is not None and self._lag > 0:
            reasons.append("lag_positive")
        if self._stop_missed > 0:
            reasons.append("stop_window_missed")
        if self._homura_down:
            reasons.append("homura_down")
        if self._source_kind == SOURCE_WATCHER:
            reasons.append("watcher_only")
        if self._armed and not self._persistent and self._source_kind != SOURCE_NONE:
            reasons.append("not_persistent")
        if self._read_only:
            reasons.append("read_only")
        if self._blind_spots:
            reasons.append("blind_spot")
        if self._integrity == "torn_tail":
            reasons.append("integrity_torn_tail")
        if self._index_present is False:
            reasons.append("no_index")
        if self._armed:
            if self._shards_incomplete or not self._shards_complete:
                reasons.append("shards_incomplete")
            if not self._reconcile_covered:
                reasons.append("reconcile_uncovered")
        if state == FRESH:
            reasons = []
        return reasons

    def _recompute(self, evidence: Mapping[str, Any] | None = None) -> str:
        candidate = self._compute_state()
        candidate_reasons = self._build_reasons(candidate)
        reason = ",".join(candidate_reasons) if candidate_reasons else "all_clear"
        if candidate != self._state:
            payload: dict[str, Any] = {
                "reason": reason,
                "candidate": candidate,
                "reasons": list(candidate_reasons),
                "fields": self._state_fields(),
            }
            if evidence is not None:
                payload["caller"] = dict(evidence)
            if isinstance(evidence, Mapping):
                auth = evidence.get("authorized_by")
                if isinstance(auth, str) and auth.strip():
                    payload["authorized_by"] = auth
            result = self.transition(candidate, payload)
            if result == candidate:
                self._reasons = candidate_reasons
            else:
                blocked_reasons = self._build_reasons(self._state)
                if not blocked_reasons:
                    blocked_reasons = [f"transition_blocked:{candidate}"]
                self._reasons = blocked_reasons
        else:
            self._reasons = candidate_reasons
            self._state_reason = reason
            if evidence is not None:
                self._evidence_ref = dict(evidence)
        return self._state

    @staticmethod
    def _evidence_mapping(value: Any) -> Mapping[str, Any] | None:
        if value is None:
            return None
        if isinstance(value, Mapping):
            return dict(value)
        return {"value": value}

    # ----------------------------------------------------------- snapshot
    def snapshot(self) -> dict[str, Any]:
        return {
            "state": self._state,
            "state_since": self._state_since,
            "state_reason": self._state_reason,
            "evidence_ref": dict(self._evidence_ref) if isinstance(self._evidence_ref, Mapping) else self._evidence_ref,
            "reasons": list(self._reasons),
            "source_kind": self._source_kind,
            "armed": self._armed,
            "persistent": self._persistent,
            "shards_complete": self._shards_complete,
            "shards_incomplete": self._shards_incomplete,
            "shard_complete_ratio": self._shard_complete_ratio,
            "reconcile_covered": self._reconcile_covered,
            "lag": self._lag,
            "overflow_count": self._overflow_count,
            "rebaseline_required": self._rebaseline_required,
            "stop_missed": self._stop_missed,
            "read_only": self._read_only,
            "blind_spots": sorted(self._blind_spots),
            "closed": self._closed,
            "integrity": self._integrity,
            "quarantine_flag": self._quarantine_flag,
            "op_in_progress": self._op_in_progress,
            "index_present": self._index_present,
            "homura_down": self._homura_down,
            "homura_missed": self._homura_missed,
            "homura_coverage": self._homura_coverage,
            "expected": self._expected,
            "observed": self._observed,
            "capture_ratio": self.capture_ratio,
            "op_counts": dict(self._op_counts),
            "dir_events": self._dir_events,
            "issues": [dict(item) for item in self._issues],
            "issue_count": len(self._issues),
            "last_overflow": dict(self._last_overflow) if self._last_overflow else None,
            "reconcile_slices": [dict(item) for item in self._reconcile_plan],
            "transitions": [dict(item) for item in self._transitions],
            "legal_targets": list(self.legal_targets()),
            "illegal_targets": list(self.illegal_targets()),
            "blocked_transitions": self.blocked_transitions,
            "blocked_count": self.blocked_count,
            "transition_table_version": TRANSITION_TABLE_VERSION,
            "budget": {
                "max_files": int(self._budget.max_files),
                "max_bytes": int(self._budget.max_bytes),
                "slice_seconds_min": float(self._budget.slice_seconds_min),
                "slice_seconds_max": float(self._budget.slice_seconds_max),
                "round_seconds": float(self._budget.round_seconds),
            },
        }


__all__ = [
    "FRESH",
    "STALE",
    "DEGRADED",
    "UNKNOWN",
    "INITIALIZING",
    "REBUILDING",
    "QUARANTINED",
    "DRAINING",
    "FRESHNESS_VALUES",
    "STATES",
    "LEGAL_TRANSITIONS",
    "ILLEGAL_TRANSITIONS",
    "ALL_TRANSITIONS",
    "TRANSITION_TABLE_VERSION",
    "transition_table",
    "classify",
    "normalize_op_in_progress",
    "SOURCE_PERSISTENT",
    "SOURCE_WATCHER",
    "SOURCE_GIT",
    "SOURCE_NONE",
    "OP_ADD",
    "OP_MODIFY",
    "OP_DELETE",
    "OP_RENAME",
    "NORMALIZED_OPS",
    "ReconcileBudget",
    "FreshnessTracker",
    "canonical_source_kind",
    "normalize_op",
]
