"""H-07a · Stable snapshots and seq watermark.

A snapshot is a *stable, persistable projection* at a sequence watermark
(spec §4.3 / api `Snapshot`).  Requirements:

* **Stable serialisation** — identical snapshot input => byte-identical file.
  Canonical JSON (sorted keys, compact separators, UTF-8), leaves ordered by
  ``(anchor_id, generation)``.
* **Watermark monotonicity** — rewriting an older seq is rejected; rewriting the
  *same* seq with different content is rejected; an identical rewrite is
  idempotent (no byte change).
* **Fail-closed** — malformed JSON, invalid seq/root/state, duplicate leaf
  identities and a root that does not match the leaves all raise
  `SnapshotError`; `load_snapshot` never returns a "best effort" object.

No network, no subprocess, no shared write surface: one file under the caller's
own evidence directory.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

try:  # package / flat import
    from .api import AnchorLeaf, Snapshot, StateVector
except ImportError:  # pragma: no cover
    from api import AnchorLeaf, Snapshot, StateVector  # type: ignore

try:
    from .commitment import is_sha256_digest
    from .merkle import merkle_root
    from .state_vector import StateVectorError, validate_vector
except ImportError:  # pragma: no cover
    from commitment import is_sha256_digest  # type: ignore
    from merkle import merkle_root  # type: ignore
    from state_vector import StateVectorError, validate_vector  # type: ignore


SCHEMA_TAG = "snapshot/v1"

LEAF_FIELDS = (
    "anchor_id",
    "generation",
    "scope",
    "subject_kind",
    "subject_id",
    "claim_type",
    "asserted_status",
    "status",
    "content_hash",
    "body_hash",
    "provenance",
    "asserted_at",
    "claim",
    "evidence",
    "authority",
    "valid_until",
)

_REQUIRED_LEAF_STRINGS = (
    "anchor_id",
    "scope",
    "subject_kind",
    "subject_id",
    "claim_type",
    "asserted_status",
    "status",
    "content_hash",
    "body_hash",
    "provenance",
    "asserted_at",
)


class SnapshotError(ValueError):
    """Raised when a snapshot cannot be validated, stored or loaded."""


# ---------------------------------------------------------------------------
# canonical leaf / snapshot serialisation
# ---------------------------------------------------------------------------


def _plain(value: Any) -> Any:
    if isinstance(value, Mapping):
        return {str(key): _plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(item) for item in value]
    return value


def leaf_to_dict(leaf: AnchorLeaf) -> dict[str, Any]:
    payload = {name: _plain(getattr(leaf, name)) for name in LEAF_FIELDS}
    # evidence is a tuple in the API; canonical form is a list.
    if isinstance(payload.get("evidence"), tuple):  # pragma: no cover - _plain handles it
        payload["evidence"] = list(payload["evidence"])
    return payload


def _leaf_from_dict(raw: Mapping[str, Any]) -> AnchorLeaf:
    if not isinstance(raw, Mapping):
        raise SnapshotError("leaf entry must be a mapping")
    missing = [name for name in _REQUIRED_LEAF_STRINGS if name not in raw]
    if missing:
        raise SnapshotError(f"leaf entry missing {', '.join(missing)}")
    extra = set(raw.keys()) - set(LEAF_FIELDS)
    if extra:
        raise SnapshotError(f"leaf entry has unknown fields: {sorted(extra)}")
    for name in _REQUIRED_LEAF_STRINGS:
        if not isinstance(raw[name], str):
            raise SnapshotError(f"leaf.{name} must be a string")
    generation = raw.get("generation")
    if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
        raise SnapshotError("leaf.generation must be a non-negative int")
    claim = raw.get("claim") or {}
    authority = raw.get("authority") or {}
    valid_until = raw.get("valid_until") or {}
    evidence = raw.get("evidence") or ()
    if not isinstance(claim, Mapping) or not isinstance(authority, Mapping):
        raise SnapshotError("leaf.claim/authority must be mappings")
    if not isinstance(valid_until, Mapping):
        raise SnapshotError("leaf.valid_until must be a mapping")
    if not isinstance(evidence, (list, tuple)):
        raise SnapshotError("leaf.evidence must be a list")
    return AnchorLeaf(
        anchor_id=raw["anchor_id"],
        generation=generation,
        scope=raw["scope"],
        subject_kind=raw["subject_kind"],
        subject_id=raw["subject_id"],
        claim_type=raw["claim_type"],
        asserted_status=raw["asserted_status"],
        status=raw["status"],
        content_hash=raw["content_hash"],
        body_hash=raw["body_hash"],
        provenance=raw["provenance"],
        asserted_at=raw["asserted_at"],
        claim=dict(claim),
        evidence=tuple(dict(entry) if isinstance(entry, Mapping) else entry for entry in evidence),
        authority=dict(authority),
        valid_until=dict(valid_until),
    )


def snapshot_payload(snapshot: Snapshot) -> dict[str, Any]:
    leaves = sorted(snapshot.leaves, key=lambda leaf: (leaf.anchor_id, leaf.generation))
    return {
        "schema": SCHEMA_TAG,
        "seq": snapshot.seq,
        "as_of": snapshot.as_of,
        "root": snapshot.root,
        "state": {
            "I": snapshot.state.intact,
            "V": snapshot.state.valid,
            "C": snapshot.state.complete,
            "S": snapshot.state.settled,
        },
        "leaves": [leaf_to_dict(leaf) for leaf in leaves],
    }


def serialize_snapshot(snapshot: Snapshot) -> bytes:
    _validate_snapshot(snapshot)
    text = json.dumps(
        snapshot_payload(snapshot),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )
    return (text + "\n").encode("utf-8")


def _validate_snapshot(snapshot: Any) -> None:
    if not isinstance(snapshot, Snapshot):
        raise SnapshotError("expected a Snapshot instance")
    seq = snapshot.seq
    if isinstance(seq, bool) or not isinstance(seq, int) or seq < 1:
        raise SnapshotError("snapshot.seq must be an int >= 1")
    if not isinstance(snapshot.as_of, str) or not snapshot.as_of.strip():
        raise SnapshotError("snapshot.as_of must be a non-empty string")
    if not is_sha256_digest(snapshot.root):
        raise SnapshotError("snapshot.root must be a sha256:<64 lowercase hex> digest")
    if not isinstance(snapshot.leaves, (list, tuple)):
        raise SnapshotError("snapshot.leaves must be a sequence")
    identities: set[tuple[str, int]] = set()
    for leaf in snapshot.leaves:
        for name in _REQUIRED_LEAF_STRINGS:
            if not isinstance(getattr(leaf, name, None), str):
                raise SnapshotError(f"leaf.{name} must be a string")
        generation = getattr(leaf, "generation", None)
        if isinstance(generation, bool) or not isinstance(generation, int) or generation < 0:
            raise SnapshotError("leaf.generation must be a non-negative int")
        identity = (leaf.anchor_id, generation)
        if identity in identities:
            raise SnapshotError(f"duplicate leaf identity {identity[0]}@{identity[1]}")
        identities.add(identity)
    try:
        normalized = validate_vector(snapshot.state)
    except StateVectorError as exc:
        raise SnapshotError(f"snapshot.state is invalid: {exc}") from exc
    if normalized != snapshot.state:
        raise SnapshotError(
            "snapshot.state is not in canonical form (expected "
            f"{normalized.as_dict()}, got {snapshot.state.as_dict()})"
        )
    recomputed = merkle_root(
        tuple(sorted(snapshot.leaves, key=lambda leaf: (leaf.anchor_id, leaf.generation)))
    )
    if recomputed != snapshot.root:
        raise SnapshotError("snapshot.root does not match its leaves")


def deserialize_snapshot(data: bytes | str) -> Snapshot:
    if isinstance(data, bytes):
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise SnapshotError(f"snapshot is not valid UTF-8: {exc}") from exc
    elif isinstance(data, str):
        text = data
    else:
        raise SnapshotError("snapshot payload must be bytes or str")
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise SnapshotError(f"snapshot is not valid JSON: {exc}") from exc
    if not isinstance(raw, Mapping):
        raise SnapshotError("snapshot root must be a JSON object")
    if raw.get("schema") != SCHEMA_TAG:
        raise SnapshotError(f"unexpected snapshot schema: {raw.get('schema')!r}")
    expected = {"schema", "seq", "as_of", "root", "state", "leaves"}
    if set(raw.keys()) != expected:
        raise SnapshotError(f"snapshot fields mismatch: {sorted(set(raw.keys()) ^ expected)}")
    state = raw.get("state")
    if not isinstance(state, Mapping) or set(state.keys()) != {"I", "V", "C", "S"}:
        raise SnapshotError("snapshot.state must carry exactly I/V/C/S")
    leaves_raw = raw.get("leaves")
    if not isinstance(leaves_raw, list):
        raise SnapshotError("snapshot.leaves must be a list")
    leaves = tuple(_leaf_from_dict(entry) for entry in leaves_raw)
    try:
        snapshot = Snapshot(
            seq=raw["seq"],
            as_of=raw["as_of"],
            root=raw["root"],
            leaves=leaves,
            state=StateVector(
                intact=state["I"],
                valid=state["V"],
                complete=state["C"],
                settled=state["S"],
            ),
        )
    except TypeError as exc:  # pragma: no cover - defensive
        raise SnapshotError(f"cannot rebuild snapshot: {exc}") from exc
    _validate_snapshot(snapshot)
    return snapshot


# ---------------------------------------------------------------------------
# store
# ---------------------------------------------------------------------------


class SnapshotStore:
    """Implementation of `core.api.SnapshotStore` (structural protocol)."""

    def __init__(self, path: str | Path, *, strict_root: bool = True) -> None:
        self._path = Path(path)
        self._strict_root = strict_root

    @property
    def path(self) -> Path:
        return self._path

    def write_snapshot(self, snapshot: Snapshot) -> None:
        payload = serialize_snapshot(snapshot)
        existing = self._read_raw()
        if existing is not None:
            previous = deserialize_snapshot(existing)
            if snapshot.seq < previous.seq:
                raise SnapshotError(
                    f"refusing to lower watermark {previous.seq} -> {snapshot.seq}"
                )
            if snapshot.seq == previous.seq:
                if existing == payload:
                    return  # idempotent rewrite
                raise SnapshotError(
                    f"conflicting rewrite at seq {snapshot.seq} (immutable watermark)"
                )
        self._path.parent.mkdir(parents=True, exist_ok=True)
        handle = tempfile.NamedTemporaryFile(
            mode="wb",
            dir=str(self._path.parent),
            prefix=f".{self._path.name}.",
            suffix=".tmp",
            delete=False,
        )
        tmp_path = Path(handle.name)
        try:
            with handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(tmp_path, self._path)
        except BaseException:
            try:
                tmp_path.unlink()
            except OSError:  # pragma: no cover - best effort cleanup
                pass
            raise

    def load_snapshot(self) -> Snapshot | None:
        raw = self._read_raw()
        if raw is None:
            return None
        return deserialize_snapshot(raw)

    def read_raw(self) -> bytes | None:
        return self._read_raw()

    def watermark(self) -> int:
        snapshot = self.load_snapshot()
        return snapshot.seq if snapshot is not None else 0

    def _read_raw(self) -> bytes | None:
        try:
            return self._path.read_bytes()
        except FileNotFoundError:
            return None
        except OSError as exc:
            raise SnapshotError(f"cannot read snapshot {self._path}: {exc}") from exc


__all__ = [
    "SCHEMA_TAG",
    "LEAF_FIELDS",
    "SnapshotError",
    "SnapshotStore",
    "serialize_snapshot",
    "deserialize_snapshot",
    "snapshot_payload",
    "leaf_to_dict",
]
