"""Small value objects shared by core, ports and adapters."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Mapping

Coverage = Literal["complete", "partial", "undecidable"]
Attribution = Literal["in_band", "out_of_band", "unknown"]
CapLevel = Literal["full", "partial", "none"]

Oid = str
Hex64 = str


@dataclass(frozen=True)
class RootRef:
    root_hash: str
    root_oid: str
    generation: int = 0
    shard_manifest_oid: str | None = None
    root_struct_version: int = 2
    hash_alg_id: str = "sha256"
    serialization_version: int = 1
    shard_tree_format_version: int = 1
    shard_count: int = 256
    shard_merkle_root: str = ""
    total_entry_count: int = 0
    total_bytes: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "root_hash": self.root_hash,
            "root_oid": self.root_oid,
            "generation": self.generation,
            "shard_manifest_oid": self.shard_manifest_oid or self.root_oid,
            "root_struct_version": self.root_struct_version,
            "hash_alg_id": self.hash_alg_id,
            "serialization_version": self.serialization_version,
            "shard_tree_format_version": self.shard_tree_format_version,
            "shard_count": self.shard_count,
            "shard_merkle_root": self.shard_merkle_root,
            "total_entry_count": self.total_entry_count,
            "total_bytes": self.total_bytes,
        }


@dataclass(frozen=True)
class CheckpointRef:
    root: str
    seq: int
    manifest_oid: str | None = None
    coverage: Coverage | None = None

    def full(self) -> dict[str, Any]:
        return {
            "root": self.root,
            "seq": self.seq,
            "manifest_oid": self.manifest_oid,
            "coverage": self.coverage,
        }

    def projection(self) -> dict[str, Any]:
        return {"root": self.root, "seq": self.seq}


@dataclass(frozen=True)
class Capability:
    capability_id: str
    root: str
    paths: tuple[str, ...]
    expires_at: float
    used: bool = False


@dataclass(frozen=True)
class BlobRef:
    oid: Oid
    content_oid: Oid
    size_stored: int


@dataclass(frozen=True)
class BlobStat:
    oid: Oid
    content_oid: Oid
    size_stored: int
    codec: str = "raw"
    tombstoned: bool = False


@dataclass(frozen=True)
class JournalAppend:
    offset: int
    seq: int
    hash: str
    idempotent: bool = False


@dataclass(frozen=True)
class ScopePolicy:
    includes: tuple[str, ...] = ("",)
    excludes: tuple[str, ...] = ()
    protected: tuple[str, ...] = ()
    max_entries: int = 1_000_000


@dataclass
class HostEvent:
    v: str = "cui.signals/1.0.0"
    event_id: str = ""
    event_type: str = "fs.changed"
    ts: str = ""
    monotonic_ns: int = 0
    source: str = "host"
    source_seq: int = 0
    session_id: str | None = None
    action_id: str | None = None
    workspace_id: str = ""
    project_id: str = ""
    tool: str | None = None
    target_decl: Mapping[str, Any] | None = None
    cap: Mapping[str, CapLevel] = field(default_factory=dict)
    coverage: Coverage = "partial"
    completeness: float = 1.0
    trace_id: str = ""
    idempotency_key: str = ""
    attribution: Attribution = "unknown"
    payload: Mapping[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        out = dict(self.__dict__)
        out["target_decl"] = dict(self.target_decl or {})
        out["cap"] = dict(self.cap)
        out["payload"] = dict(self.payload)
        return out


@dataclass(frozen=True)
class SettingsView:
    schema_version: str
    rpo_preset: str
    D_hours: float
    theta: Mapping[str, float]
    five_timepoints: tuple[str, ...]
    coverage_display: str
    clamp_log: tuple[Mapping[str, Any], ...]
    updated_ts: str
    retention_policy: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "rpo_preset": self.rpo_preset,
            "D_hours": self.D_hours,
            "theta": dict(self.theta),
            "five_timepoints": list(self.five_timepoints),
            "coverage_display": self.coverage_display,
            "clamp_log": [dict(x) for x in self.clamp_log],
            "updated_ts": self.updated_ts,
            "retention_policy": dict(self.retention_policy),
        }


def empty_cap() -> dict[str, CapLevel]:
    return {name: "none" for name in (
        "watcher", "pre_image", "verify", "cmd_text",
        "privilege", "target_decl", "boundary", "cost_probe",
    )}
