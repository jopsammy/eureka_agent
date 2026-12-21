"""Checkpoint publication for ``cui.core/1.0.0``.

The publisher owns tree publication ordering (dirty deltas -> root ->
registry -> 32-byte ROOT) and ``seq`` idempotency.  ``trigger_id`` is opaque:
core never enumerates the host's five timepoints.  Legacy ``five_timepoint``
records are read-only compatibility.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Mapping, Sequence

from ..constants import CORE_VERSION
from ..errors import CuiError
from ..ports import CasPort, ClockPort, StoragePort, TreePort
from ..types import CheckpointRef, RootRef

FIVE_TIMEPOINT_LEGACY_KEY = "five_timepoint"


def _normalize_path(path: str) -> str:
    value = str(path).replace("\\", "/")
    while value.startswith("./"):
        value = value[2:]
    return value


def _coerce_deltas(deltas: Sequence[Any] | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in deltas or ():
        if isinstance(item, str):
            out.append({"path": _normalize_path(item), "kind": "change"})
        elif isinstance(item, Mapping):
            entry = dict(item)
            if "path" not in entry:
                raise CuiError("CUI-E-100", "delta.path is required", field="delta.path")
            entry["path"] = _normalize_path(str(entry["path"]))
            entry.setdefault("kind", "change")
            out.append(entry)
        else:
            raise CuiError("CUI-E-100", "delta must be a path or an object", field="delta")
    return out


def _digest32(root: str) -> bytes:
    value = str(root)
    if value.startswith("sha256:"):
        value = value.split(":", 1)[1]
    if len(value) == 64:
        try:
            raw = bytes.fromhex(value)
        except ValueError:
            raw = b""
        if len(raw) == 32:
            return raw
    return hashlib.sha256(str(root).encode("utf-8")).digest()


def _coerce_root(result: Any, fallback_generation: int) -> RootRef:
    if isinstance(result, RootRef):
        generation = result.generation or fallback_generation
        return RootRef(
            root_hash=str(result.root_hash),
            root_oid=str(result.root_oid),
            generation=generation,
            shard_manifest_oid=result.shard_manifest_oid,
            root_struct_version=result.root_struct_version,
            hash_alg_id=result.hash_alg_id,
            serialization_version=result.serialization_version,
            shard_tree_format_version=result.shard_tree_format_version,
            shard_count=result.shard_count,
            shard_merkle_root=result.shard_merkle_root,
            total_entry_count=result.total_entry_count,
            total_bytes=result.total_bytes,
        )
    if isinstance(result, str):
        return RootRef(root_hash=result, root_oid=result, generation=fallback_generation)
    if isinstance(result, Mapping):
        nested = result.get("root_ref")
        if isinstance(nested, RootRef):
            return _coerce_root(nested, fallback_generation)
        root_hash = result.get("root_hash") or result.get("root") or result.get("root_oid")
        if isinstance(root_hash, RootRef):
            return _coerce_root(root_hash, fallback_generation)
        root_oid = result.get("root_oid") or root_hash
        if root_hash is None:
            raise CuiError("CUI-E-304", "tree apply returned no root", field="root")
        generation = int(result.get("generation", fallback_generation) or fallback_generation)
        return RootRef(
            root_hash=str(root_hash),
            root_oid=str(root_oid),
            generation=generation,
            shard_manifest_oid=result.get("manifest_oid") or result.get("shard_manifest_oid"),
            shard_tree_format_version=int(
                result.get("shard_tree_format_version", 1) or 1
            ),
            total_entry_count=int(result.get("total_entry_count", 0) or 0),
            total_bytes=int(result.get("total_bytes", 0) or 0),
        )
    for attr in ("root_hash", "root", "root_oid"):
        value = getattr(result, attr, None)
        if value is not None:
            return RootRef(root_hash=str(value), root_oid=str(value), generation=fallback_generation)
    raise CuiError("CUI-E-304", "tree apply returned an unsupported root", field="root")


@dataclass(frozen=True)
class PublishOutcome:
    ref: CheckpointRef
    status: str
    record: Mapping[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {"ref": self.ref.full(), "status": self.status, "record": dict(self.record)}


class CheckpointPublisher:
    """Publish dirty deltas into a tree root and a 32-byte ROOT pointer."""

    def __init__(
        self,
        tree: TreePort,
        cas: CasPort,
        storage: StoragePort,
        clock: ClockPort,
        *,
        hash_port: Any | None = None,
        journal: Any | None = None,
    ) -> None:
        self._tree = tree
        self._cas = cas
        self._storage = storage
        self._clock = clock
        self._hash_port = hash_port
        self._journal = journal
        self._root_ref: RootRef | None = None
        self._seq = 0
        self._generation = 0
        self._coverage: str | None = None
        self._manifest_oid: str | None = None
        self._branch_id = "main"
        self.last_outcome: PublishOutcome | None = None
        self._by_seq: dict[int, dict[str, Any]] = {}
        self._by_node: dict[tuple[int, str], dict[str, Any]] = {}
        self._dag: list[dict[str, Any]] = []
        self.diverged: list[dict[str, Any]] = []

    # ------------------------------------------------------------- accessors
    @property
    def seq(self) -> int:
        return self._seq

    @property
    def generation(self) -> int:
        return self._generation

    @property
    def root_ref(self) -> RootRef | None:
        return self._root_ref

    @property
    def manifest_oid(self) -> str | None:
        return self._manifest_oid

    @property
    def coverage(self) -> str | None:
        return self._coverage

    def current_ref(self) -> CheckpointRef:
        if self._root_ref is None:
            raise CuiError("CUI-E-304", "no published checkpoint root", field="root")
        return CheckpointRef(
            root=self._root_ref.root_hash,
            seq=self._seq,
            manifest_oid=self._manifest_oid,
            coverage=self._coverage,  # type: ignore[arg-type]
        )

    def checkpoint_ref(self) -> CheckpointRef:
        return self.current_ref()

    def five_timepoint_legacy(self, record: Mapping[str, Any]) -> str | None:
        """Read-only compatibility for old records; never written by core."""

        value = record.get(FIVE_TIMEPOINT_LEGACY_KEY)
        return None if value is None else str(value)

    # ---------------------------------------------------------------- publish
    def publish(
        self,
        deltas: Sequence[Any] | None = None,
        *,
        trigger_id: str | None = None,
        coverage: str | None = None,
        seq: int | None = None,
        session_id: str | None = None,
        parents: Sequence[str] | None = None,
        supersedes: str | None = None,
        branch_id: str | None = None,
        allow_same_seq_branch: bool = False,
        marker_fields: Mapping[str, Any] | None = None,
        trace_fields: Mapping[str, Any] | None = None,
        sync: bool = True,
    ) -> CheckpointRef:
        normalized = _coerce_deltas(deltas)
        if coverage is not None and coverage not in ("complete", "partial", "undecidable"):
            raise CuiError("CUI-E-100", "invalid coverage", field="coverage")

        next_generation = self._generation + 1
        try:
            applied = self._tree.apply(self._root_ref, normalized)
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-209", f"tree apply failed: {exc}") from exc

        root_ref = _coerce_root(applied, next_generation)
        if root_ref.generation <= self._generation:
            root_ref = RootRef(
                root_hash=root_ref.root_hash,
                root_oid=root_ref.root_oid,
                generation=next_generation,
                shard_manifest_oid=root_ref.shard_manifest_oid,
                root_struct_version=root_ref.root_struct_version,
                hash_alg_id=root_ref.hash_alg_id,
                serialization_version=root_ref.serialization_version,
                shard_tree_format_version=root_ref.shard_tree_format_version,
                shard_count=root_ref.shard_count,
                shard_merkle_root=root_ref.shard_merkle_root,
                total_entry_count=root_ref.total_entry_count,
                total_bytes=root_ref.total_bytes,
            )

        parent_roots = (
            [str(item) for item in parents]
            if parents is not None
            else ([self._root_ref.root_hash] if self._root_ref is not None else [])
        )
        supersedes_root = (
            str(supersedes)
            if supersedes is not None
            else (self._root_ref.root_hash if self._root_ref is not None else None)
        )
        branch = str(branch_id or self._branch_id)

        target_seq = self._seq + 1 if seq is None else int(seq)
        if target_seq <= 0:
            raise CuiError("CUI-E-100", "seq must be >= 1", field="seq")

        existing = self._by_seq.get(target_seq)
        if existing is not None:
            if str(existing.get("root")) == root_ref.root_hash:
                ref = CheckpointRef(
                    root=str(existing.get("root")),
                    seq=target_seq,
                    manifest_oid=existing.get("manifest_oid"),
                    coverage=existing.get("coverage"),  # type: ignore[arg-type]
                )
                self.last_outcome = PublishOutcome(ref=ref, status="noop", record=existing)
                return ref
            if not allow_same_seq_branch:
                record = {
                    "v": CORE_VERSION,
                    "kind": "checkpoint",
                    "seq": target_seq,
                    "root": root_ref.root_hash,
                    "parent_root": existing.get("root"),
                    "manifest_oid": root_ref.root_oid,
                    "coverage": coverage or "partial",
                    "trigger": trigger_id or "",
                    "session_id": session_id,
                    "generation": root_ref.generation,
                    "ts": self._clock.now_utc().isoformat(),
                }
                self.diverged.append(record)
                raise CuiError(
                    "CUI-E-303",
                    "checkpoint seq diverged for the same sequence",
                    details={
                        "seq": target_seq,
                        "existing_root": existing.get("root"),
                        "new_root": root_ref.root_hash,
                    },
                )
            # URSL G7: an explicitly requested branch node may share a seq with
            # the main line.  Keep both; never overwrite the registry/head.
            branch_record = self._build_record(
                seq=target_seq,
                root_ref=root_ref,
                parent_roots=parent_roots,
                supersedes_root=supersedes_root,
                branch=branch,
                coverage=coverage,
                trigger_id=trigger_id,
                session_id=session_id,
                marker_fields=marker_fields,
                trace_fields=trace_fields,
            )
            self._register_node(branch_record)
            self._append_journal(branch_record, kind="checkpoint_branch")
            ref = CheckpointRef(
                root=root_ref.root_hash,
                seq=target_seq,
                manifest_oid=root_ref.root_oid,
                coverage=branch_record["coverage"],  # type: ignore[arg-type]
            )
            self.last_outcome = PublishOutcome(
                ref=ref, status="branch", record=branch_record
            )
            return ref

        record = self._build_record(
            seq=target_seq,
            root_ref=root_ref,
            parent_roots=parent_roots,
            supersedes_root=supersedes_root,
            branch=branch,
            coverage=coverage,
            trigger_id=trigger_id,
            session_id=session_id,
            marker_fields=marker_fields,
            trace_fields=trace_fields,
        )
        digest = hashlib.sha256(
            _canonical_checkpoint(record)
        ).hexdigest()
        stored = dict(record)
        stored["digest"] = digest

        try:
            self._storage.publish_checkpoint(stored)
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-308", f"publish_checkpoint failed: {exc}") from exc

        try:
            self._storage.write_root(bytes.fromhex(digest))
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-201", f"write_root failed: {exc}") from exc

        # WP-09 §3.2c: ``sync=False`` lets the caller fold this checkpoint and
        # the reverse-delta append into a single commit boundary (one fsync).
        if sync:
            try:
                self._storage.fsync_journal()
            except CuiError:
                raise
            except Exception as exc:  # pragma: no cover - defensive port boundary
                raise CuiError("CUI-E-201", f"checkpoint fsync failed: {exc}") from exc

        self._root_ref = root_ref
        self._seq = target_seq
        self._generation = root_ref.generation
        self._coverage = str(record["coverage"])
        self._manifest_oid = root_ref.root_oid
        self._branch_id = branch
        self._by_seq[target_seq] = stored
        self._register_node(stored)
        ref = CheckpointRef(
            root=root_ref.root_hash,
            seq=target_seq,
            manifest_oid=root_ref.root_oid,
            coverage=record["coverage"],  # type: ignore[arg-type]
        )
        self.last_outcome = PublishOutcome(ref=ref, status="published", record=stored)
        return ref

    # -------------------------------------------------------------- DAG (G7)
    def _build_record(
        self,
        *,
        seq: int,
        root_ref: RootRef,
        parent_roots: Sequence[str],
        supersedes_root: str | None,
        branch: str,
        coverage: str | None,
        trigger_id: str | None,
        session_id: str | None,
        marker_fields: Mapping[str, Any] | None = None,
        trace_fields: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        record = {
            "v": CORE_VERSION,
            "kind": "checkpoint",
            "seq": seq,
            "root": root_ref.root_hash,
            "parent_root": parent_roots[-1] if parent_roots else None,
            "parents": list(parent_roots),
            "supersedes": supersedes_root,
            "branch_id": branch,
            "manifest_oid": root_ref.root_oid,
            "coverage": coverage or "partial",
            "trigger": trigger_id or "",
            "session_id": session_id,
            "generation": root_ref.generation,
            "total_bytes": int(getattr(root_ref, "total_bytes", 0) or 0),
            "total_entries": int(getattr(root_ref, "total_entry_count", 0) or 0),
            "ts": self._clock.now_utc().isoformat(),
        }
        # f38-b W64 (F1 arm): per-checkpoint provenance (arm_id / decision_rule /
        # seed / propensity) is persisted so the arm decision is auditable from the
        # stored record, not only from the in-memory PublishResult.  Opt-in: the
        # S0/S2/S3 paths pass ``trace_fields=None`` and stay byte-for-byte unchanged.
        if trace_fields is not None:
            for key, value in dict(trace_fields).items():
                record[key] = value
        # URSL G10 producer: receipt/open-branch/keep-class markers must be
        # materialized in the checkpoint record so retention can pin them.
        for key in ("receipt_id", "open_branch", "keep_class", "keep_classes", "quarantine", "undo_key"):
            if marker_fields is not None and key in marker_fields:
                record[key] = marker_fields[key]
        return record

    def _register_node(self, record: Mapping[str, Any]) -> None:
        key = (int(record.get("seq", 0) or 0), str(record.get("root", "")))
        if key in self._by_node:
            return
        stored = dict(record)
        self._by_node[key] = stored
        self._dag.append(stored)

    def _append_journal(self, record: Mapping[str, Any], *, kind: str) -> None:
        if self._journal is None:
            return
        payload = dict(record)
        payload["kind"] = kind
        payload["idempotency_key"] = f"{kind}:{record.get('seq')}:{record.get('root')}"
        try:
            self._journal.append(payload, sync=True)
        except CuiError:
            raise
        except Exception as exc:  # pragma: no cover - defensive port boundary
            raise CuiError("CUI-E-308", f"journal append failed: {exc}") from exc

    def load_records(self, records: Sequence[Mapping[str, Any]]) -> None:
        """Populate the DAG from a checkpoint registry replay."""

        for record in records:
            self._register_node(record)
            seq = int(record.get("seq", 0) or 0)
            if seq > 0 and seq not in self._by_seq:
                self._by_seq[seq] = dict(record)

    def load_journal(self, records: Sequence[Mapping[str, Any]]) -> None:
        """Populate branch nodes that only live in the append-only journal."""

        for record in records:
            if str(record.get("kind", "")) not in ("checkpoint", "checkpoint_branch"):
                continue
            if record.get("seq") is None or not record.get("root"):
                continue
            self._register_node(record)

    def dag(self) -> tuple[dict[str, Any], ...]:
        return tuple(
            dict(item)
            for item in sorted(
                self._dag,
                key=lambda item: (
                    int(item.get("seq", 0) or 0),
                    str(item.get("root", "")),
                ),
            )
        )

    def node(self, seq: int, root: str) -> dict[str, Any] | None:
        item = self._by_node.get((int(seq), str(root)))
        return dict(item) if item is not None else None

    def parents_of(self, seq: int, root: str) -> tuple[str, ...]:
        item = self.node(seq, root)
        if item is None:
            return ()
        parents = item.get("parents")
        if isinstance(parents, (list, tuple)):
            return tuple(str(value) for value in parents)
        parent = item.get("parent_root")
        return (str(parent),) if parent else ()

    def children_of(self, root: str) -> tuple[dict[str, Any], ...]:
        target = str(root)
        return tuple(
            dict(item)
            for item in self.dag()
            if target in self.parents_of(int(item.get("seq", 0) or 0), str(item.get("root", "")))
        )

    def heads(self) -> tuple[dict[str, Any], ...]:
        nodes = list(self.dag())
        excluded: set[tuple[int, str]] = set()
        for child in nodes:
            child_seq = int(child.get("seq", 0) or 0)
            refs = list(
                self.parents_of(child_seq, str(child.get("root", "")))
            )
            if child.get("supersedes"):
                refs.append(str(child.get("supersedes")))
            for ref_root in refs:
                candidates = [
                    item
                    for item in nodes
                    if str(item.get("root", "")) == ref_root
                    and int(item.get("seq", 0) or 0) < child_seq
                ]
                if candidates:
                    parent = max(candidates, key=lambda item: int(item.get("seq", 0) or 0))
                    excluded.add(
                        (
                            int(parent.get("seq", 0) or 0),
                            str(parent.get("root", "")),
                        )
                    )
        return tuple(
            dict(item)
            for item in nodes
            if (
                int(item.get("seq", 0) or 0),
                str(item.get("root", "")),
            )
            not in excluded
        )

    def records(self) -> tuple[dict[str, Any], ...]:
        return tuple(dict(self._by_seq[seq]) for seq in sorted(self._by_seq))


def _canonical_checkpoint(record: Mapping[str, Any]) -> bytes:
    from .journal import canonical_json

    return canonical_json({key: value for key, value in record.items() if key != "digest"})
