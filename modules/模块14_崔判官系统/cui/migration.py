"""Legacy WP1/WP2/WP3 migration map and read-only reporters.

The old modules stay in place for one MINOR cycle.  They are read-only inputs:
new writes always go through ``cui.core/1.0.0``.  This module never mutates a
legacy format; ``apply=True`` is rejected instead of silently rewriting.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from .errors import CuiError

KEEP = "KEEP"
REFACTOR = "REFACTOR"
RETIRE = "RETIRE"


@dataclass(frozen=True)
class MigrationEntry:
    source: str
    decision: str
    target: str
    reason: str

    def to_dict(self) -> dict[str, str]:
        return {
            "source": self.source,
            "decision": self.decision,
            "target": self.target,
            "reason": self.reason,
        }


@dataclass(frozen=True)
class MigrationReport:
    kind: str
    source: str
    decision: str
    read_only: bool
    migrated: tuple[dict[str, Any], ...] = ()
    conflicts: tuple[dict[str, Any], ...] = ()
    coverage: str = "partial"
    code: str | None = None
    details: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind,
            "source": self.source,
            "decision": self.decision,
            "read_only": self.read_only,
            "migrated": [dict(item) for item in self.migrated],
            "conflicts": [dict(item) for item in self.conflicts],
            "coverage": self.coverage,
            "code": self.code,
            "details": dict(self.details),
        }


def _entry(source: str, decision: str, target: str, reason: str) -> MigrationEntry:
    return MigrationEntry(source=source, decision=decision, target=target, reason=reason)


MIGRATION_MAP: dict[str, MigrationEntry] = {}


def _register(entries: Sequence[MigrationEntry]) -> None:
    for item in entries:
        MIGRATION_MAP[item.source] = item


_register(
    [
        _entry("__init__.py", RETIRE, "cui/__init__.py", "package marker; rebuilt by the unified package"),
        _entry(
            "cui_contract.py",
            REFACTOR,
            "cui/core/protocol.py + cui/core/errors.py + cui/core/policy.py + cui/core/oid.py",
            "protocol/policy/stats split; error table preserved verbatim",
        ),
        _entry(
            "cui_host.py",
            REFACTOR,
            "cui/ports/host.py + cui/core/policy.py + cui/adapters/eurekaagent/settings.py",
            "host contract and settings persistence separated",
        ),
        _entry("cui_sigma.py", KEEP, "cui/core/stats/sigma.py", "math unchanged"),
        _entry("cui_validation.py", KEEP, "cui/core/validation.py", "validation unchanged"),
        _entry("wp1_evidence.py", REFACTOR, "cui/adapters/test/evidence.py", "evidence helpers unified in testkit"),
        _entry("wp1_aggregate.py", KEEP, "cui/adapters/test/aggregate.py", "aggregation unchanged"),
        _entry("README.md", REFACTOR, "cui/README.md", "documentation refreshed; old README marked legacy"),
        _entry("test_wp1_host.py", KEEP, "legacy-tests", "compatibility shim keeps SettingsStore/cap_eff names"),
        _entry("test_wp1_sigma.py", KEEP, "legacy-tests", "same math exports"),
        _entry("test_wp1_validation.py", KEEP, "legacy-tests", "same validation exports"),
        _entry("test_wp2_checkpoint_rollback.py", KEEP, "legacy-tests", "TrackARuntime shim keeps method/return shape"),
        _entry("test_wp2_evidence.py", KEEP, "legacy-tests", "evidence shim keeps names"),
        _entry("test_wp2_journal_cas.py", KEEP, "legacy-tests", "track_a frame and single-key CAS shims"),
        _entry("test_wp2_scope_coexist.py", KEEP, "legacy-tests", "EXCLUDES/scope_filter and G8 semantics preserved"),
        _entry("test_wp3_cluster.py", KEEP, "legacy-tests", "legacy ClusterCoordinator preserved"),
        _entry("test_wp3_djct.py", KEEP, "legacy-tests", "DJCT shim keeps methods/return shape"),
        _entry("test_wp3_oid_cas.py", KEEP, "legacy-tests", "track_b CAS unchanged"),
        _entry("test_wp3_rd.py", KEEP, "legacy-tests", "track_b rd unchanged"),
        _entry("test_wp3_retention.py", KEEP, "legacy-tests", "track_b retention unchanged"),
        _entry("test_wp3_settings.py", KEEP, "legacy-tests", "EurekaSettings shim keeps persisted payload"),
        _entry("test_wp3_tree_journal.py", KEEP, "legacy-tests", "track_b tree/journal unchanged"),
        _entry("bench/wp3_od.py", KEEP, "cui/bench/od.py", "benchmark logic unchanged"),
        _entry("bench/wp3_zstd.py", KEEP, "cui/bench/zstd.py", "benchmark logic unchanged"),
    ]
)

_TRACK_A = {
    "__init__.py": (RETIRE, "cui/core/__init__.py", "empty package marker"),
    "runtime.py": (
        REFACTOR,
        "cui/core/runtime.py + cui/core/checkpoint.py + cui/core/rollback.py + cui/compat.py",
        "one class split; TrackARuntime facade lives in the composition root",
    ),
    "events.py": (REFACTOR, "cui/core/ingest.py + cui/core/coverage.py", "ingest/classification separated"),
    "five_tp.py": (REFACTOR, "cui/core/five_tp.py", "semantics unchanged; aligned with core checkpoint"),
    "scope.py": (REFACTOR, "cui/core/scope.py + cui/adapters/opencode/scope.py", "normalization in core; host excludes in adapter"),
    "journal.py": (REFACTOR, "cui/core/journal.py", "frame format kept; hash chain added"),
    "lock.py": (REFACTOR, "cui/core/lock.py", "semantics unchanged"),
    "patches.py": (REFACTOR, "cui/core/delta.py + cui/core/rollback.py", "delta build/apply split; guard semantics kept"),
    "checkpoints.py": (REFACTOR, "cui/core/checkpoint_registry.py", "registry unified; ROOT 32B preserved"),
    "tree.py": (RETIRE, "cui/core/migrate/legacy_manifest.py", "flat manifest is read-only migration input"),
    "cas.py": (REFACTOR, "cui/adapters/fs/cas.py", "merged into dual-key CAS; old single-key read path kept"),
    "crc32c.py": (KEEP, "cui/core/crc32c.py", "logic unchanged"),
    "util.py": (REFACTOR, "cui/core/util.py + cui/ports/fs.py + cui/ports/clock.py", "IO/clock moved to ports"),
    "evidence.py": (REFACTOR, "cui/adapters/test/evidence.py", "evidence helpers unified"),
}

for _name, (_decision, _target, _reason) in _TRACK_A.items():
    _register([_entry(f"track_a/{_name}", _decision, _target, _reason)])

_TRACK_B = {
    "__init__.py": (RETIRE, "cui/core/__init__.py", "empty package marker"),
    "djct.py": (REFACTOR, "cui/core/runtime.py + checkpoint/rollback/retention/policy", "facade split; cui.djct is a historical facade"),
    "cas.py": (REFACTOR, "cui/adapters/fs/cas.py + cui/adapters/memory/cas.py", "dual-key CAS adapted to CasPort"),
    "cbor.py": (REFACTOR, "cui/core/cbor.py", "deterministic CBOR kept with canonical v1"),
    "cluster.py": (REFACTOR, "cui/adapters/cluster/coordinator.py", "optional cluster adapter, disabled by default"),
    "manifest.py": (REFACTOR, "cui/core/checkpoint_registry.py + cui/core/root/manifest.py", "registry unified; ROOT authoritative"),
    "oid.py": (REFACTOR, "cui/core/oid.py + cui/ports/hash.py", "rules unchanged; types/port moved"),
    "rd.py": (REFACTOR, "cui/core/stats/rd.py", "logic unchanged"),
    "retention.py": (REFACTOR, "cui/core/retention.py", "logic preserved; SA defined on final root"),
    "settings.py": (REFACTOR, "cui/adapters/eurekaagent/settings.py", "SettingsPort; only theta persisted"),
    "tree.py": (REFACTOR, "cui/core/root/hamt.py + cui/ports/tree.py", "old tree read-only; active FANOUT=32/MAX_DEPTH=13"),
    "journal.py": (REFACTOR, "cui/core/journal.py", "legacy track_b journal/WAL; still imported by test_wp3_tree_journal"),
    "wp3_evidence.py": (REFACTOR, "cui/adapters/test/evidence.py", "evidence helpers unified"),
    "aggregate.py": (KEEP, "cui/adapters/test/aggregate.py", "logic unchanged; paths updated"),
}

for _name, (_decision, _target, _reason) in _TRACK_B.items():
    _register([_entry(f"track_b/{_name}", _decision, _target, _reason)])


def mapping() -> dict[str, MigrationEntry]:
    return dict(MIGRATION_MAP)


def mapping_counts() -> dict[str, int]:
    counts = {KEEP: 0, REFACTOR: 0, RETIRE: 0}
    for item in MIGRATION_MAP.values():
        counts[item.decision] += 1
    counts["total"] = len(MIGRATION_MAP)
    return counts


def _load_source(source: Any) -> Any:
    if isinstance(source, Mapping) or isinstance(source, (list, tuple)):
        return source
    if isinstance(source, (bytes, bytearray, memoryview)):
        try:
            return json.loads(bytes(source).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CuiError("CUI-E-911", f"legacy manifest is not JSON: {exc}", field="source") from exc
    if isinstance(source, (str, os.PathLike)):
        path = os.fspath(source)
        if not os.path.isfile(path):
            raise CuiError("CUI-E-911", "legacy manifest path does not exist", field="source")
        try:
            with open(path, "r", encoding="utf-8") as handle:
                return json.load(handle)
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise CuiError("CUI-E-911", f"legacy manifest read failed: {exc}", field="source") from exc
    raise CuiError("CUI-E-911", "unsupported legacy manifest source", field="source")


def _reject_apply(apply: bool, kind: str) -> None:
    if apply:
        raise CuiError(
            "CUI-E-400",
            f"{kind} is a read-only legacy format",
            field="apply",
            details={"kind": kind},
        )


def _entries_from(value: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw = value.get("entries", value.get("paths", value))
    if isinstance(raw, Mapping):
        out: list[dict[str, Any]] = []
        for path, oid in sorted(raw.items()):
            if str(path).startswith("__"):
                continue
            if isinstance(oid, Mapping):
                oid = (
                    oid.get("content_oid")
                    or oid.get("oid")
                    or oid.get("sha256")
                    or oid.get("object_oid")
                    or ""
                )
            out.append({"path": str(path), "content_oid": _oid_text(oid)})
        return out
    if isinstance(raw, (list, tuple)):
        out: list[dict[str, Any]] = []
        for item in raw:
            if isinstance(item, Mapping):
                out.append(
                    {
                        "path": str(item.get("path", "")),
                        "content_oid": _oid_text(item.get("content_oid") or item.get("oid") or ""),
                    }
                )
        return out
    return []


def _oid_text(value: Any) -> str:
    text = str(value)
    return text[7:] if text.startswith("sha256:") else text


def migrate_flat_manifest(source: Any, *, apply: bool = False) -> MigrationReport:
    """Report a Track A flat ``path -> content_oid`` manifest (read-only)."""

    _reject_apply(apply, "manifest-v0")
    data = _load_source(source)
    if not isinstance(data, Mapping):
        raise CuiError("CUI-E-911", "flat manifest must be an object", field="source")
    root_format = str(data.get("root_format", data.get("format", "manifest-v0")))
    if root_format == "git-tree-oid":
        raise CuiError("CUI-E-915", "git tree roots are not supported", field="root_format")
    if root_format in ("hamt-merkle-v1", "cui.root/1.0.0"):
        entries = _entries_from(data)
        return MigrationReport(
            kind="root_v1",
            source=str(source) if isinstance(source, str) else "<memory>",
            decision=KEEP,
            read_only=True,
            migrated=tuple(entries),
            coverage="complete",
            details={"root_format": root_format, "target": "hamt-merkle-v1"},
        )
    if root_format not in ("manifest-v0", "flat", "cui.trackA/1.0.0"):
        raise CuiError(
            "CUI-E-911",
            "unknown flat manifest format",
            field="root_format",
            details={"root_format": root_format},
        )
    entries = _entries_from(data)
    conflicts: list[dict[str, Any]] = []
    for item in entries:
        oid = item["content_oid"]
        if len(oid) != 64 or any(ch not in "0123456789abcdef" for ch in oid.lower()):
            conflicts.append({"path": item["path"], "reason": "invalid_oid", "code": "CUI-E-109"})
    return MigrationReport(
        kind="flat_manifest",
        source=str(source) if isinstance(source, str) else "<memory>",
        decision=REFACTOR,
        read_only=True,
        migrated=tuple(entries),
        conflicts=tuple(conflicts),
        coverage="undecidable" if conflicts else "partial",
        details={
            "root_format": "manifest-v0",
            "target": "hamt-merkle-v1",
            "read_only_reason": "legacy inputs are not rewritten",
        },
    )


def migrate_tree_v1(source: Any, *, apply: bool = False) -> MigrationReport:
    """Report a Track B ``cui.tree/1.0.0`` tree (read-only)."""

    _reject_apply(apply, "cui.tree/1.0.0")
    data = _load_source(source)
    if not isinstance(data, Mapping):
        raise CuiError("CUI-E-911", "tree v1 source must be an object", field="source")
    is_tree = (
        str(data.get("v", data.get("tree_version", ""))) == "cui.tree/1.0.0"
        or data.get("t") in ("b", "l")
        or "root_tree_oid" in data
        or "manifest_oid" in data
    )
    if not is_tree:
        raise CuiError("CUI-E-911", "unknown tree v1 format", field="source")
    migrated: list[dict[str, Any]] = []
    if "root_tree_oid" in data:
        migrated.append({"root_tree_oid": _oid_text(data["root_tree_oid"])})
    if "manifest_oid" in data:
        migrated.append({"manifest_oid": _oid_text(data["manifest_oid"])})
    if data.get("t") in ("b", "l"):
        migrated.append({"node_type": str(data.get("t")), "tree_version": "cui.tree/1.0.0"})
    return MigrationReport(
        kind="tree_v1",
        source=str(source) if isinstance(source, str) else "<memory>",
        decision=REFACTOR,
        read_only=True,
        migrated=tuple(migrated),
        coverage="partial",
        details={
            "tree_version": "cui.tree/1.0.0",
            "target": "hamt-merkle-v1",
            "read_only_reason": "legacy inputs are not rewritten",
        },
    )


__all__ = [
    "KEEP",
    "MIGRATION_MAP",
    "MigrationEntry",
    "MigrationReport",
    "REFACTOR",
    "RETIRE",
    "mapping",
    "mapping_counts",
    "migrate_flat_manifest",
    "migrate_tree_v1",
]
