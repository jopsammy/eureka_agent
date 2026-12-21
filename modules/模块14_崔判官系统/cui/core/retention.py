"""Sparse retention planning for ``cui.core/1.0.0``.

All product policy is injected as :class:`RetentionPolicy`; core never
hardcodes P5.  ``keep_last_n_roots`` (GC) and ``keep_versions_per_path``
(retention) are deliberately distinct symbols.
"""

from __future__ import annotations

import datetime as _dt
import time
from dataclasses import dataclass, replace
from typing import Any, Callable, Mapping, Sequence

from ..errors import CuiError

DEFAULT_EMISSION_INTERVAL_S = 60
DEFAULT_HORIZON_DAYS = 90
DEFAULT_KEEP_LAST_N_ROOTS = 256
DEFAULT_KEEP_VERSIONS_PER_PATH = 7
DEFAULT_COMPRESSION_CODEC = "raw"

# URSL G10: receipts and open branches are never GC'd, regardless of age or
# ``keep_last_n_roots``.  The marker is record-driven so retention stays a pure
# policy projection (no product constants hardcoded in core).
PINNED_KEEP_CLASSES = ("receipt", "open_branch")


def _is_pinned(record: Mapping[str, Any]) -> bool:
    if bool(record.get("pinned")) or bool(record.get("open_branch")):
        return True
    if record.get("receipt_id"):
        return True
    keep_class = record.get("keep_class")
    if isinstance(keep_class, str) and keep_class in PINNED_KEEP_CLASSES:
        return True
    keep_classes = record.get("keep_classes")
    if isinstance(keep_classes, (list, tuple, set, frozenset)):
        return any(str(item) in PINNED_KEEP_CLASSES for item in keep_classes)
    return False


def _parse_ts(value: Any) -> float:
    if value is None or value == "":
        return 0.0
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        return _dt.datetime.fromisoformat(text).timestamp()
    except ValueError:
        return 0.0


def _positive_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise CuiError("CUI-E-100", f"{field} must be an int", field=field)
    if value <= 0:
        raise CuiError("CUI-E-100", f"{field} must be > 0", field=field)
    return value


@dataclass(frozen=True)
class RetentionPolicy:
    emission_interval_s: int = DEFAULT_EMISSION_INTERVAL_S
    horizon_days: float = DEFAULT_HORIZON_DAYS
    keep_last_n_roots: int = DEFAULT_KEEP_LAST_N_ROOTS
    keep_versions_per_path: int = DEFAULT_KEEP_VERSIONS_PER_PATH
    compression_codec: str = DEFAULT_COMPRESSION_CODEC

    def __post_init__(self) -> None:
        _positive_int(self.emission_interval_s, "emission_interval_s")
        _positive_int(self.keep_last_n_roots, "keep_last_n_roots")
        _positive_int(self.keep_versions_per_path, "keep_versions_per_path")
        if isinstance(self.horizon_days, bool) or not isinstance(self.horizon_days, (int, float)):
            raise CuiError("CUI-E-100", "horizon_days must be numeric", field="horizon_days")
        if float(self.horizon_days) <= 0:
            raise CuiError("CUI-E-100", "horizon_days must be > 0", field="horizon_days")
        if not isinstance(self.compression_codec, str) or not self.compression_codec:
            raise CuiError("CUI-E-100", "compression_codec must be a string", field="compression_codec")

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any]) -> "RetentionPolicy":
        if not isinstance(value, Mapping):
            raise CuiError("CUI-E-100", "retention policy must be an object", field="retention_policy")
        known = {
            "emission_interval_s",
            "emission_s",
            "horizon_days",
            "keep_last_n_roots",
            "keep_versions_per_path",
            "compression_codec",
        }
        unknown = sorted(set(value) - known)
        if unknown:
            raise CuiError(
                "CUI-E-100",
                "unknown retention policy keys",
                field="retention_policy",
                details={"unknown": unknown},
            )
        emission = value.get("emission_interval_s", value.get("emission_s", DEFAULT_EMISSION_INTERVAL_S))
        return cls(
            emission_interval_s=int(emission),
            horizon_days=float(value.get("horizon_days", DEFAULT_HORIZON_DAYS)),
            keep_last_n_roots=int(value.get("keep_last_n_roots", DEFAULT_KEEP_LAST_N_ROOTS)),
            keep_versions_per_path=int(
                value.get("keep_versions_per_path", DEFAULT_KEEP_VERSIONS_PER_PATH)
            ),
            compression_codec=str(value.get("compression_codec", DEFAULT_COMPRESSION_CODEC)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "emission_interval_s": self.emission_interval_s,
            "horizon_days": float(self.horizon_days),
            "keep_last_n_roots": self.keep_last_n_roots,
            "keep_versions_per_path": self.keep_versions_per_path,
            "compression_codec": self.compression_codec,
        }

    def with_overrides(self, **overrides: Any) -> "RetentionPolicy":
        return replace(self, **overrides)


@dataclass(frozen=True)
class KeepSetPlan:
    keep: tuple[dict[str, Any], ...]
    drop: tuple[dict[str, Any], ...]
    version_drop: tuple[dict[str, Any], ...]
    stats: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "keep": [dict(item) for item in self.keep],
            "drop": [dict(item) for item in self.drop],
            "version_drop": [dict(item) for item in self.version_drop],
            "stats": dict(self.stats),
        }


class RetentionScheduler:
    """Single-flight retention planner; it only defers, never preempts/deletes."""

    def __init__(self, policy: RetentionPolicy, *, clock: Any | None = None) -> None:
        self._policy = policy
        self._clock = clock
        self._running = False
        self._runs = 0
        self._deferred = 0

    @property
    def policy(self) -> RetentionPolicy:
        return self._policy

    @property
    def in_progress(self) -> bool:
        return self._running

    @property
    def runs(self) -> int:
        return self._runs

    @property
    def deferred(self) -> int:
        return self._deferred

    def _now(self, now_epoch: float | None) -> float:
        if now_epoch is not None:
            return float(now_epoch)
        if self._clock is not None:
            return float(self._clock.now_utc().timestamp())
        return time.time()

    def compute_keep_set(
        self,
        checkpoints: Sequence[Mapping[str, Any]],
        now_epoch: float | None = None,
    ) -> KeepSetPlan:
        policy = self._policy
        now = self._now(now_epoch)
        horizon_seconds = float(policy.horizon_days) * 24.0 * 3600.0

        ordered = sorted(
            (dict(item) for item in checkpoints),
            key=lambda item: (
                int(item.get("seq", 0) or 0),
                _parse_ts(item.get("ts") or item.get("created_ts") or item.get("published_ts")),
            ),
        )
        keep_indices: set[int] = set()
        if ordered:
            keep_indices.update(range(max(0, len(ordered) - policy.keep_last_n_roots), len(ordered)))

        pinned_indices: set[int] = set()
        for index, record in enumerate(ordered):
            if _is_pinned(record):
                pinned_indices.add(index)
                keep_indices.add(index)

        for index, record in enumerate(ordered):
            ts = _parse_ts(
                record.get("ts") or record.get("created_ts") or record.get("published_ts")
            )
            age = max(0.0, now - ts) if ts else 0.0
            in_horizon = age <= horizon_seconds
            if in_horizon:
                keep_indices.add(index)
            if in_horizon and record.get("five_timepoint") is not None:
                keep_indices.add(index)

        keep = [ordered[index] for index in sorted(keep_indices)]
        drop = [record for index, record in enumerate(ordered) if index not in keep_indices]

        pinned_seqs = {
            int(ordered[index].get("seq", 0) or 0) for index in pinned_indices
        }
        version_drop = self._version_plan(
            ordered, policy.keep_versions_per_path, pinned_seqs=pinned_seqs
        )
        stats = {
            "total": len(ordered),
            "keep": len(keep),
            "drop": len(drop),
            "version_drop": len(version_drop),
            "pinned": len(pinned_indices),
            "keep_last_n_roots": policy.keep_last_n_roots,
            "keep_versions_per_path": policy.keep_versions_per_path,
            "emission_interval_s": policy.emission_interval_s,
            "horizon_days": float(policy.horizon_days),
            "compression_codec": policy.compression_codec,
        }
        return KeepSetPlan(
            keep=tuple(keep),
            drop=tuple(drop),
            version_drop=tuple(version_drop),
            stats=stats,
        )

    def _version_plan(
        self,
        ordered: Sequence[Mapping[str, Any]],
        keep_versions_per_path: int,
        *,
        pinned_seqs: set[int] | None = None,
    ) -> list[dict[str, Any]]:
        pinned = pinned_seqs or set()
        versions: dict[str, list[int]] = {}
        for record in ordered:
            seq = int(record.get("seq", 0) or 0)
            for path in record.get("paths", ()) or ():
                versions.setdefault(str(path).replace("\\", "/"), []).append(seq)
        out: list[dict[str, Any]] = []
        for path, seqs in versions.items():
            ordered_seqs = sorted(seqs)
            droppable = [seq for seq in ordered_seqs[:-keep_versions_per_path] if seq not in pinned]
            for seq in droppable:
                out.append(
                    {
                        "path": path,
                        "seq": seq,
                        "reason": "keep_versions_per_path",
                        "keep_versions_per_path": keep_versions_per_path,
                    }
                )
        return out

    def run(
        self,
        checkpoints: Sequence[Mapping[str, Any]],
        now_epoch: float | None = None,
        *,
        allow: bool = True,
        on_plan: Callable[[KeepSetPlan], None] | None = None,
    ) -> dict[str, Any]:
        if self._running:
            self._deferred += 1
            return {"deferred": True, "reason": "CUI-E-508 gc_paused", "code": "CUI-E-508"}
        if not allow:
            self._deferred += 1
            return {"deferred": True, "reason": "capacity_or_budget", "code": "CUI-E-508"}

        self._running = True
        self._runs += 1
        try:
            plan = self.compute_keep_set(checkpoints, now_epoch)
            if on_plan is not None:
                on_plan(plan)
            payload = plan.to_dict()
            payload["deferred"] = False
            payload["code"] = None
            return payload
        finally:
            self._running = False


def plan_retention(
    checkpoints: Sequence[Mapping[str, Any]],
    policy: RetentionPolicy,
    *,
    now_epoch: float | None = None,
    clock: Any | None = None,
) -> dict[str, Any]:
    return RetentionScheduler(policy, clock=clock).compute_keep_set(
        checkpoints, now_epoch
    ).to_dict()

# ---------------------------------------------------------------------------
# URSL git-style branch retention grading (P0 repair)
# ---------------------------------------------------------------------------
DEFAULT_GIT_RETENTION = {
    "small_max_checkpoints": 8,
    "small_max_bytes": 16 * 1024 * 1024,
    "medium_max_checkpoints": 32,
    "medium_max_bytes": 128 * 1024 * 1024,
}


@dataclass(frozen=True)
class GitRetentionPolicy:
    small_max_checkpoints: int = 8
    small_max_bytes: int = 16 * 1024 * 1024
    medium_max_checkpoints: int = 32
    medium_max_bytes: int = 128 * 1024 * 1024

    @classmethod
    def from_mapping(cls, value: Mapping[str, Any] | None = None) -> "GitRetentionPolicy":
        data = dict(DEFAULT_GIT_RETENTION)
        if value:
            data.update({key: value[key] for key in data if key in value})
        return cls(
            small_max_checkpoints=int(data["small_max_checkpoints"]),
            small_max_bytes=int(data["small_max_bytes"]),
            medium_max_checkpoints=int(data["medium_max_checkpoints"]),
            medium_max_bytes=int(data["medium_max_bytes"]),
        )

    def to_dict(self) -> dict[str, int]:
        return {
            "small_max_checkpoints": self.small_max_checkpoints,
            "small_max_bytes": self.small_max_bytes,
            "medium_max_checkpoints": self.medium_max_checkpoints,
            "medium_max_bytes": self.medium_max_bytes,
        }


def _parents_of(record: Mapping[str, Any]) -> list[str]:
    parents = record.get("parents")
    if isinstance(parents, (list, tuple)):
        return [str(item) for item in parents if item]
    parent = record.get("parent_root")
    return [str(parent)] if parent else []


def _record_bytes(record: Mapping[str, Any]) -> int:
    for key in ("total_bytes", "object_bytes", "bytes", "size"):
        value = record.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            return int(value)
    return 0


def classify_git_retention(
    checkpoints: Sequence[Mapping[str, Any]],
    policy: GitRetentionPolicy | Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Git-style branch retention grading.

    - linear (no fork): keep everything;
    - fork_small: mark ``cold`` and retain objects;
    - fork_medium: mark ``cold`` and retain receipt + manifest only;
    - fork_large: ``drop`` objects, retain tombstone + receipt refs.
    Receipt / open-branch / pinned checkpoints are never dropped.
    Thresholds are a single point (``DEFAULT_GIT_RETENTION`` / policy).
    """

    settings = (
        policy
        if isinstance(policy, GitRetentionPolicy)
        else GitRetentionPolicy.from_mapping(policy)
    )
    nodes: dict[str, dict[str, Any]] = {}
    for record in checkpoints:
        root = record.get("root")
        if root is None:
            continue
        nodes[str(root)] = dict(record)

    children: dict[str, list[str]] = {root: [] for root in nodes}
    for root, record in nodes.items():
        for parent in _parents_of(record):
            if parent in children:
                children[parent].append(root)

    fork_roots = [root for root, kids in children.items() if len(kids) > 1]
    has_fork = bool(fork_roots)
    if not has_fork:
        return {
            "has_fork": False,
            "tiers": [
                {
                    "head_root": root,
                    "fork_root": None,
                    "keep_class": "linear",
                    "count": len(nodes),
                    "bytes": sum(_record_bytes(item) for item in nodes.values()),
                    "retain_roots": sorted(nodes),
                    "drop_roots": [],
                    "object_drop_roots": [],
                    "tombstones": [],
                }
            ],
            "stats": {"branches": 1, "linear": 1, "cold": 0, "drop": 0},
            "policy": settings.to_dict(),
        }

    leaves = [root for root in nodes if not children.get(root)]
    tiers: list[dict[str, Any]] = []
    all_retain: set[str] = set()
    all_drop: set[str] = set()
    for leaf in leaves:
        chain: list[str] = []
        current = leaf
        fork_root = None
        seen: set[str] = set()
        while current and current not in seen:
            seen.add(current)
            chain.append(current)
            parents = _parents_of(nodes[current])
            if len(parents) != 1:
                fork_root = current if len(parents) > 1 else None
                break
            parent = parents[0]
            if len(children.get(parent, [])) > 1:
                fork_root = parent
                break
            current = parent
        count = len(chain)
        total_bytes = sum(_record_bytes(nodes[root]) for root in chain)
        # Human §9.1 uses OR for the small tier: "≤8 checkpoints OR ≤16MB".
        if count <= settings.small_max_checkpoints or total_bytes <= settings.small_max_bytes:
            keep_class = "cold"
            drop_roots: list[str] = []
            object_drop_roots: list[str] = []
        elif count <= settings.medium_max_checkpoints or total_bytes <= settings.medium_max_bytes:
            keep_class = "cold_manifest"
            drop_roots = []
            object_drop_roots = list(chain)
        else:
            keep_class = "drop"
            drop_roots = list(chain)
            object_drop_roots = list(chain)

        pinned = [
            root
            for root in chain
            if _is_pinned(nodes[root])
        ]
        retain = [root for root in chain if root not in drop_roots or root in pinned]
        drop = [root for root in drop_roots if root not in pinned]
        object_drop = [
            root for root in object_drop_roots if root not in pinned
        ]
        tombstone = [
            {
                "root": root,
                "tombstone": True,
                "receipt_id": nodes[root].get("receipt_id"),
                "keep_class": keep_class,
            }
            for root in drop
        ]
        all_retain.update(retain)
        all_drop.update(drop)
        tiers.append(
            {
                "head_root": leaf,
                "fork_root": fork_root,
                "keep_class": keep_class,
                "count": count,
                "bytes": total_bytes,
                "retain_roots": sorted(retain),
                "drop_roots": sorted(drop),
                "object_drop_roots": sorted(object_drop),
                "tombstones": tombstone,
            }
        )

    return {
        "has_fork": True,
        "tiers": tiers,
        "stats": {
            "branches": len(tiers),
            "linear": 0,
            "cold": sum(1 for tier in tiers if tier["keep_class"].startswith("cold")),
            "drop": sum(1 for tier in tiers if tier["keep_class"] == "drop"),
        },
        "policy": settings.to_dict(),
    }
