# -*- coding: utf-8 -*-
"""HTM1 anchor index (f37 anchor discovery, WP-03).

This module is the **index half** of WP-03 and owns two things only:

* an ``AnchorRecord`` row store with a hot path that never degrades to an
  O(N) scan (``get_anchor`` / ``get_path`` are point lookups, ``range_query``
  is per-shard index access merged across shards -C-AD-2);
* shard bookkeeping for the injection formatter (``shard_states`` /
  ``manifest`` / ``root_hash``), so ``InjectionSegment.coverage`` can be
  derived without inventing a second vocabulary.

Frozen baseline: ``test_reports/f37/drift/anchor-discovery/landing/GL_B/WP03/
GL_B_WP03_GROUP_CONTRACT.md`` section 2 (index API) -signatures and semantics here
are a **transcription** of that baseline, not a redesign.

Backends
--------

* ``MemoryIndex`` -``N <= cache_limit`` (default 1e5), a single implicit
  shard ``hs:00``.  Exceeding the limit raises ``IDX-E-CACHE-LIMIT`` instead
  of silently spilling (GAP-A1).
* ``ShardedIndex`` -``N > cache_limit``; ``S`` independent SQLite files
  ``<data_dir>/shard_<n>.db`` plus a ``router.db`` path router.  Shard key is
  ``hash(anchor_id) % S`` (deterministic), so ``get_anchor`` needs no router
  hop while ``get_path`` is a router primary-key lookup (GAP-A4).
* ``open_index(n_hint, ...)`` -picks the backend from ``n_hint``; the disk
  switch is explicit, never a silent overflow.

``IncrementalMMR`` (C-AD-6; D3+R1 append-only peaks-only, 2026-11-15)
--------------------------------------------------------------------

Append-only Merkle accumulator holding **only the forest of perfect-subtree
peaks** (``[(size, hash)]``, O(log n) entries) rather than every internal level
(the old representation kept ``2n * 32B``, which dominated the 1e6 RSS).
``append`` is a binary-counter merge (O(log n) worst case, O(1) amortised);
``root`` is a right fold over the peaks and is byte-identical to RFC 6962
``_mth``; ``batch_build``/``append_many`` are the same sequence of appends.
There is deliberately **no in-place update**: every add / modify / rename
appends a version leaf and every delete appends a tombstone leaf (D3), so
``update``/``update_many`` raise ``NotImplementedError`` instead of silently
rebuilding history.  This is deliberately *not* ``core/merkle.py`` (that one
recomputes the whole tree per append, i.e. O(n) per append).

Persistence notes (documented decisions, see the WP-03 leaf report)
------------------------------------------------------------------

* each shard persists only ``mmr_peaks(position, size, digest)`` and
  ``mmr_state(leaf_count)`` -- O(log n) rows, written inside the same shard
  transaction as the row changes (crash consistent).  Open is therefore an
  O(log n) load instead of an O(n) replay.  Legacy ``mmr_index`` /
  ``mmr_leaf`` tables from earlier revisions are dropped on open;
* the router DB carries ``idx_router_anchor`` on ``path_router(anchor_id)`` so
  a delete / path change is an index lookup, never a router scan (the delta
  path must not be O(delta * N));
* a leaf is a **change**, not an anchor: the leaf sequence is the change
  history (modify = new version leaf, delete = tombstone leaf), which is what
  makes the MMR append-only and bounded in memory;
* a crash between the SQLite commit and the in-memory MMR write leaves the
  accumulator ahead until reopen (reopen reloads the persisted peaks);
  cross-shard / crash-distributed atomicity is out of scope here (WP-07/WP-08);
* ``ShardedIndex`` keeps a bounded read cache (``cache_limit`` entries and a
  compact-tuple byte budget, 8MB) that is pure acceleration: an evicted row
  is a point query.  Rows are cached as a 10-slot tuple, not as a dict, and
  ``apply_changes`` streams its input in per-shard batches, so neither the
  cache nor a bulk load can materialise the whole corpus.


Hard boundaries: ``public/**`` is read-only (schemas are consumed, never
edited); this module never writes ``.anchors/**``; it does not produce
``InjectionSegment`` (``u0_injection_formatter`` is the single formatter) and
does not consume CUI checkpoints.
"""
from __future__ import annotations

import contextlib
import functools
import hashlib
import json
import os
import pathlib
import sqlite3
import sys
import tempfile
import threading
import time
from collections import OrderedDict
from typing import Any, Iterable, Mapping

SHARD_COUNT_DEFAULT = 8
CACHE_LIMIT_DEFAULT = 100_000
INDEX_VERSION = "1.0.0"

IDX_E_CACHE_LIMIT = "IDX-E-CACHE-LIMIT"
IDX_E_SCHEMA = "IDX-E-SCHEMA"
IDX_E_SHARD = "IDX-E-SHARD"
#: WP-07: explicit busy / stale-write rejections (never a silent overwrite).
IDX_E_BUSY = "IDX-E-BUSY"
IDX_E_CONFLICT = "IDX-E-CONFLICT"

#: SQLite ``busy_timeout`` (ms) for shard / router connections (WP-07).
#: ``ANCHOR_INDEX_BUSY_TIMEOUT_MS``; default 5000ms, invalid -> default.
BUSY_TIMEOUT_ENV = "ANCHOR_INDEX_BUSY_TIMEOUT_MS"
_DEFAULT_BUSY_TIMEOUT_MS = 5000


def _read_busy_timeout_ms() -> int:
    """Read ``ANCHOR_INDEX_BUSY_TIMEOUT_MS`` (default 5000ms)."""

    raw = os.environ.get(BUSY_TIMEOUT_ENV)
    if raw is None:
        return _DEFAULT_BUSY_TIMEOUT_MS
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return _DEFAULT_BUSY_TIMEOUT_MS
    return value if value >= 0 else _DEFAULT_BUSY_TIMEOUT_MS


def _is_busy_error(exc: BaseException) -> bool:
    """True when a SQLite error is lock/busy contention (WP-07)."""

    message = str(exc).lower()
    return "locked" in message or "busy" in message


class _WriterFileLock:
    """Non-blocking, crash-safe single-writer OS file lock (WP-07).

    Minimal self-contained copy (this module must not import across modules).
    A ``ShardedIndex`` holds an exclusive 1-byte advisory OS lock
    (``msvcrt.locking`` on Windows, ``fcntl.flock`` on POSIX) on
    ``<data_dir>/.writer.lock`` for its whole lifetime.  The lock is taken
    non-blocking, so a second writer fails immediately with ``IDX-E-BUSY``
    instead of waiting or interleaving.  The OS releases the lock when the
    process dies, so a crashed writer never wedges the directory.  The lock
    file itself is left in place (unlinking would race a concurrent opener).
    """

    def __init__(self, path: str) -> None:
        self._path = path
        handle = open(path, "a+b")
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            handle.close()
            raise
        self._handle = handle

    def release(self) -> None:
        handle = getattr(self, "_handle", None)
        if handle is None:
            return
        self._handle = None
        try:
            handle.seek(0)
            if os.name == "nt":
                import msvcrt

                msvcrt.locking(handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl

                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        finally:
            try:
                handle.close()
            except OSError:
                pass

#: Soft delete / tombstone feature flag (2026-11-15 human direction).
#: Default **off** = physical delete (the historical behaviour, byte-identical
#: observable results).  Enabled by ``ANCHOR_INDEX_SOFT_DELETE=1|true|on|yes``.
SOFT_DELETE_ENV = "ANCHOR_INDEX_SOFT_DELETE"
_SOFT_DELETE_TRUE = frozenset({"1", "true", "on", "yes"})


def soft_delete_enabled() -> bool:
    """True when ``ANCHOR_INDEX_SOFT_DELETE`` is truthy (default: off)."""
    return os.environ.get(SOFT_DELETE_ENV, "").strip().lower() in _SOFT_DELETE_TRUE

#: anchor_record fields persisted / returned by both backends (frozen order).
ROW_FIELDS = (
    "anchor_id",
    "path",
    "scope",
    "claim_type",
    "status",
    "body_hash",
    "content_oid",
    "generation",
    "origin",
    "source_state",
)

#: shard states accepted by ``set_shard_state`` (reader vocabulary).
SHARD_STATES = (
    "complete",
    "pending",
    "building",
    "partial",
    "failed",
    "timeout",
    "corrupt",
)

#: ``shard_manifest.schema.json`` only legalises five statuses; ``timeout`` /
#: ``corrupt`` are reader states, so the manifest projection maps them onto
#: ``failed`` with a manifest-side error code (never silently to ``complete``).
_MANIFEST_STATUS = {
    "complete": "complete",
    "pending": "pending",
    "building": "building",
    "partial": "partial",
    "failed": "failed",
    "timeout": "failed",
    "corrupt": "failed",
}

#: Manifest-side projection codes.  They are **index projection** codes (the
#: CUI 9xx registry is already occupied by gc/git families), registered as a
#: residual to WP-01/WP-06 rather than pretending a CUI runtime code exists.
MANIFEST_E_FAILED = "CUI-E-920"
MANIFEST_E_TIMEOUT = "CUI-E-921"
MANIFEST_E_CORRUPT = "CUI-E-922"

_MANIFEST_ERROR_CODE = {
    "failed": MANIFEST_E_FAILED,
    "timeout": MANIFEST_E_TIMEOUT,
    "corrupt": MANIFEST_E_CORRUPT,
}

_HASH_LEN = 32
_DIGEST_PREFIX = "sha256:"
_MEMORY_SHARD_ID = "hs:00"

_PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
SCHEMA_DIR = _PROJECT_ROOT / "public" / "schema" / "anchor"

SCHEMAS = {
    "anchor_record": "anchor_record.schema.json",
    "shard_manifest": "shard_manifest.schema.json",
    "injection_segment": "injection_segment.schema.json",
}

_VALIDATORS: dict[str, Any] = {}


class AnchorIndexError(Exception):
    """Explicit index rejection (never a silent fallback)."""

    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, str]:
        return {"code": self.code, "message": self.message}


def _reject(code: str, message: str) -> AnchorIndexError:
    return AnchorIndexError(code, message)


def _serialized(method: Any) -> Any:
    """Serialize a public backend method on the instance's re-entrant lock.

    SQLite connections are opened with ``check_same_thread=False`` (the bridge
    HTTP thread and the governance consumer thread share one persistent index),
    so every public entry point must be serialized; ``RLock`` keeps internal
    re-entry (e.g. ``rows`` -> ``range_query``) safe.
    """

    @functools.wraps(method)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            return method(self, *args, **kwargs)

    return wrapper


# ------------------------------------------------------------------- schemas


def load_schema(name: str) -> dict[str, Any]:
    """Read one real public schema (``NameError``-free, fail closed)."""
    filename = SCHEMAS.get(name)
    if filename is None:
        raise _reject(IDX_E_SCHEMA, f"unknown schema handle: {name!r}")
    source = SCHEMA_DIR / filename
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except OSError as exc:
        raise _reject(IDX_E_SCHEMA, f"cannot read schema {source}: {exc}") from exc


def _inline_refs(node: Any, definitions: dict[str, Any], depth: int = 0) -> Any:
    """Mechanically expand ``#/definitions/*`` refs (no semantic change).

    Only a bare ``{"$ref": ..., "$comment": ...}`` node is expanded - a
    ``$ref`` carrying any other sibling keyword keeps its original shape
    (draft-07 ignores ``$ref`` siblings, and we refuse to guess).  ``$comment``
    is a meta keyword that validators never evaluate, so dropping it only
    trims dispatch work.  This is *not* a second schema: the payload is the
    real file, just with its internal references resolved.
    """
    if depth > 32:
        return node
    if isinstance(node, dict):
        target = node.get("$ref")
        if (
            isinstance(target, str)
            and target.startswith("#/definitions/")
            and set(node) <= {"$ref", "$comment"}
        ):
            name = target.split("/")[-1]
            definition = definitions.get(name)
            if definition is None:
                return node
            return _inline_refs(definition, definitions, depth + 1)
        return {
            key: _inline_refs(value, definitions, depth + 1)
            for key, value in node.items()
            if key != "$comment"
        }
    if isinstance(node, list):
        return [_inline_refs(value, definitions, depth + 1) for value in node]
    return node


def _compiled(name: str, *, inline: bool) -> Any:
    key = (name, inline)
    cached = _VALIDATORS.get(key)
    if cached is not None:
        return cached
    try:
        import jsonschema  # local import: module stays importable without it
    except Exception as exc:  # noqa: BLE001
        raise _reject(IDX_E_SCHEMA, f"jsonschema unavailable: {exc!r}") from exc
    schema = load_schema(name)
    if inline:
        definitions = schema.get("definitions") or {}
        expanded = _inline_refs(schema, definitions)
        if isinstance(expanded, dict):
            expanded.pop("definitions", None)
        schema = expanded
    built = jsonschema.Draft7Validator(schema)
    _VALIDATORS[key] = built
    return built


def validator(name: str) -> Any:
    """Cached ``Draft7Validator`` over the real schema (refs pre-resolved)."""
    return _compiled(name, inline=True)


def raw_validator(name: str) -> Any:
    """Unmodified-schema validator (equivalence proof / diagnostics only)."""
    return _compiled(name, inline=False)


def validate_against(name: str, payload: dict[str, Any]) -> None:
    """Validate ``payload`` against a real public schema; raise ``IDX-E-SCHEMA``."""
    problems = sorted(
        (f"{'/'.join(str(p) for p in err.path) or '<root>'}: {err.message}"
         for err in validator(name).iter_errors(payload)),
    )
    if problems:
        raise _reject(IDX_E_SCHEMA, f"{name} invalid: {problems[:5]}")


# ------------------------------------------------------------------ digesting


def _sha256_hex(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


EMPTY_ROOT = _DIGEST_PREFIX + _sha256_hex(b"")
TOMBSTONE = _DIGEST_PREFIX + _sha256_hex(b"\x00htn1-tombstone")


def leaf_digest(path: str, body_hash: str | None) -> str:
    """MMR leaf digest = ``sha256:`` + sha256(``path`` NUL ``body_hash``)."""
    raw = f"{path}\x00{body_hash if body_hash is not None else ''}".encode("utf-8")
    return _DIGEST_PREFIX + _sha256_hex(raw)


def _digest_bytes(digest: str) -> bytes:
    if not isinstance(digest, str) or not digest.startswith(_DIGEST_PREFIX):
        raise ValueError(f"digest must be 'sha256:<hex>', got {digest!r}")
    body = digest[len(_DIGEST_PREFIX):]
    if len(body) != _HASH_LEN * 2:
        raise ValueError(f"digest must carry {_HASH_LEN * 2} hex chars, got {len(body)}")
    return bytes.fromhex(body)



# ------------------------------------------------------------------------ MMR


class IncrementalMMR:
    """Append-only Merkle accumulator over **peaks** (RFC 6962 shape).

    D3+R1 adjudication (2026-11-15): the accumulator keeps only the forest of
    perfect-subtree peaks -- ``[(size, hash)]`` ordered by position, sizes being
    powers of two -- instead of every internal level (the old representation
    held ``2n * 32B`` and was the bulk of the 1e6 RSS).  Memory is therefore
    ``O(log n)`` (~640B at 1e6) and the index never has to persist per-leaf
    digests.

    * ``append`` = binary-counter merge: the new leaf merges with the trailing
      equal-size peak until sizes differ -> O(log n) worst case, O(1) amortised.
    * ``root`` = right fold over the peaks (``acc = peaks[-1]; acc =
      H(peak_i, acc)``), which is **byte-identical** to RFC 6962 ``MTH`` for the
      same leaf sequence.  The fold is recomputed lazily (O(#peaks) = O(log n))
      only after the peak set changed, so ``root`` is O(1) when called
      repeatedly without mutation.
    * there is deliberately **no in-place update**: every add / modify / rename
      appends a version leaf and every delete appends a tombstone leaf (D3), so
      ``update`` / ``update_many`` fail loudly instead of silently rebuilding
      history.

    Deliberately not ``core/merkle.py`` (that one recomputes the whole tree per
    append, i.e. O(n) per append).
    """

    def __init__(self) -> None:
        self._peaks: list[tuple[int, bytes]] = []
        self._leaf_count = 0
        self._root: str = EMPTY_ROOT
        self._dirty = False

    # -- construction ----------------------------------------------------
    @classmethod
    def from_peaks(
        cls,
        peaks: Iterable[tuple[int, bytes]],
        leaf_count: int | None = None,
    ) -> "IncrementalMMR":
        """Restore an accumulator from persisted ``(size, hash)`` peaks."""
        instance = cls()
        restored: list[tuple[int, bytes]] = []
        total = 0
        for size, digest in peaks:
            size = int(size)
            if size < 1 or size & (size - 1):
                raise ValueError(f"peak size must be a power of two, got {size}")
            if not isinstance(digest, bytes) or len(digest) != _HASH_LEN:
                raise ValueError("peak digest must be 32 raw bytes")
            restored.append((size, digest))
            total += size
        instance._peaks = restored
        instance._leaf_count = total if leaf_count is None else int(leaf_count)
        if instance._leaf_count < total:
            raise ValueError("leaf_count is smaller than the sum of peak sizes")
        instance._root = _fold_peaks(restored)
        instance._dirty = False
        return instance

    # -- public api ------------------------------------------------------
    def __len__(self) -> int:
        return self._leaf_count

    def peaks(self) -> list[tuple[int, bytes]]:
        """Snapshot of ``[(size, hash)]`` (diagnostics / persistence)."""
        return list(self._peaks)

    def append(self, digest: str) -> None:
        node = _digest_bytes(digest)
        size = 1
        peaks = self._peaks
        while peaks and peaks[-1][0] == size:
            _left_size, left = peaks.pop()
            node = _node_hash(left, node)
            size *= 2
        peaks.append((size, node))
        self._leaf_count += 1
        self._dirty = True

    def append_many(self, digests: Iterable[str]) -> None:
        """``k`` appends (the binary counter makes this O(n) amortised)."""
        for digest in digests:
            self.append(digest)

    def batch_build(self, digests: Iterable[str]) -> None:
        self._peaks = []
        self._leaf_count = 0
        self._root = EMPTY_ROOT
        self._dirty = False
        self.append_many(digests)

    def update(self, idx: int, digest: str) -> None:
        raise NotImplementedError(
            "append-only peaks-only MMR: in-place update is not supported "
            "(append a new version leaf instead)"
        )

    def update_many(self, updates: Iterable[tuple[int, str]]) -> None:
        raise NotImplementedError(
            "append-only peaks-only MMR: in-place update is not supported "
            "(append new version leaves instead)"
        )

    def root(self) -> str:
        if self._dirty:
            self._root = _fold_peaks(self._peaks)
            self._dirty = False
        return self._root

    def counts(self) -> list[int]:
        """Peak sizes, largest first (diagnostics; O(log n) entries)."""
        return [size for size, _hash in self._peaks]

    def byte_size(self) -> int:
        """Resident peak-hash payload (O(log n) * 32B; diagnostics)."""
        return _HASH_LEN * len(self._peaks)


def _fold_peaks(peaks: list[tuple[int, bytes]]) -> str:
    """RFC 6962 right fold: ``acc = peaks[-1]; acc = H(peak_i, acc)``."""
    if not peaks:
        return EMPTY_ROOT
    acc = peaks[-1][1]
    for _size, node in reversed(peaks[:-1]):
        acc = _node_hash(node, acc)
    return _DIGEST_PREFIX + acc.hex()


def _node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(left + right).digest()


def _pack_peaks(peaks: Iterable[tuple[int, bytes]]) -> bytes:
    """``[(size, hash)]`` -> ``size:uint32be || hash:32B`` repeated (<=2.3KB)."""
    buffer = bytearray()
    for size, node in peaks:
        buffer.extend(int(size).to_bytes(4, "big"))
        buffer.extend(node)
    return bytes(buffer)


def _unpack_peaks(blob: Any) -> list[tuple[int, bytes]]:
    raw = bytes(blob) if blob is not None else b""
    step = 4 + _HASH_LEN
    if len(raw) % step:
        raise ValueError(f"mmr_state.peaks has a torn record ({len(raw)}B)")
    peaks = []
    for offset in range(0, len(raw), step):
        size = int.from_bytes(raw[offset:offset + 4], "big")
        peaks.append((size, raw[offset + 4:offset + step]))
    return peaks


# ------------------------------------------------------------------ row utils


def _normalize_row(row: Any) -> dict[str, Any]:
    """Project an AnchorRecord-semantics row onto the frozen persisted fields."""
    if not isinstance(row, dict):
        raise _reject(IDX_E_SCHEMA, f"row must be a dict, got {type(row).__name__}")
    anchor_id = row.get("anchor_id")
    path = row.get("path")
    if not isinstance(anchor_id, str) or not anchor_id:
        raise _reject(IDX_E_SCHEMA, "row.anchor_id must be a non-empty string")
    if not isinstance(path, str) or not path:
        raise _reject(IDX_E_SCHEMA, f"row.path must be a non-empty string (anchor {anchor_id})")
    return {name: row.get(name) for name in ROW_FIELDS}


def _row_digest(row: dict[str, Any]) -> str:
    return leaf_digest(row["path"], row.get("body_hash"))


def _packed_bytes(packed: tuple) -> int:
    """Resident bytes of one compact cache entry (measured, not estimated).

    ``sys.getsizeof`` is an implementation-level lower bound, but it counts
    every slot and every string object, which is exactly what dominates a
    row cache -- good enough for an eviction budget that must not lie about
    an order of magnitude.
    """
    total = sys.getsizeof(packed)
    for value in packed:
        total += sys.getsizeof(value)
    return total


def _global_root(shard_roots: list[str]) -> str:
    """Frozen global root: ``sha256:`` + sha256(concatenated shard roots).

    Shared by both backends (``MemoryIndex`` is a one-shard index, so S=1), so
    identical content produces identical roots regardless of backend.
    """
    return _DIGEST_PREFIX + _sha256_hex("".join(shard_roots).encode("utf-8"))


def _assert_state(state: str) -> str:
    if state not in SHARD_STATES:
        raise _reject(
            IDX_E_SHARD,
            f"unknown shard state {state!r}; expected one of {list(SHARD_STATES)}",
        )
    return state


def _watermark_snapshot(counters: dict[str, int]) -> dict[str, int]:
    return {"q_event": int(counters.get("q_event", 0)),
            "q_write": int(counters.get("q_write", 0))}


# -------------------------------------------------------------------- memory


class MemoryIndex:
    """In-memory index for ``N <= cache_limit`` (single implicit shard)."""

    SHARD_ID = _MEMORY_SHARD_ID

    def __init__(self, *, cache_limit: int = CACHE_LIMIT_DEFAULT) -> None:
        limit = int(cache_limit)
        if limit < 1:
            raise _reject(IDX_E_CACHE_LIMIT, f"cache_limit must be >= 1, got {limit}")
        self.cache_limit = limit
        self._rows: dict[str, dict[str, Any]] = {}
        self._paths: dict[str, str] = {}
        self._mmr = IncrementalMMR()
        self._by_scope: dict[str, set[str]] = {}
        self._by_claim: dict[str, set[str]] = {}
        self._by_status: dict[str, set[str]] = {}
        self._shard_state = "complete"
        self._generation = 1
        self._watermark = {"q_event": 0, "q_write": 0}
        self._closed = False

    # -- lifecycle -------------------------------------------------------
    def _ensure_open(self) -> None:
        if self._closed:
            raise _reject(IDX_E_SHARD, "index is closed")

    def close(self) -> None:
        self._closed = True
        self._rows.clear()
        self._paths.clear()
        self._by_scope.clear()
        self._by_claim.clear()
        self._by_status.clear()

    # -- bucket helpers --------------------------------------------------
    def _unbucket(self, row: dict[str, Any]) -> None:
        buckets = (
            (self._by_scope, row.get("scope")),
            (self._by_claim, row.get("claim_type")),
            (self._by_status, row.get("status")),
        )
        for table, key in buckets:
            if isinstance(key, str):
                bucket = table.get(key)
                if bucket is not None:
                    bucket.discard(row["anchor_id"])
                    if not bucket:
                        table.pop(key, None)

    def _bucket(self, row: dict[str, Any]) -> None:
        buckets = (
            (self._by_scope, row.get("scope")),
            (self._by_claim, row.get("claim_type")),
            (self._by_status, row.get("status")),
        )
        for table, key in buckets:
            if isinstance(key, str):
                table.setdefault(key, set()).add(row["anchor_id"])

    # -- writes ----------------------------------------------------------
    def upsert(self, row: dict[str, Any], *, validate: bool = True) -> None:
        self._ensure_open()
        normalized = _normalize_row(row)
        if validate:
            validate_against("anchor_record", normalized)
        anchor_id = normalized["anchor_id"]
        previous = self._rows.get(anchor_id)
        if previous is None and len(self._rows) >= self.cache_limit:
            raise _reject(
                IDX_E_CACHE_LIMIT,
                f"memory index is capped at {self.cache_limit} rows; "
                "use open_index(n_hint > cache_limit) for the sharded backend",
            )
        if previous is not None:
            self._unbucket(previous)
            if previous["path"] != normalized["path"]:
                self._paths.pop(previous["path"], None)
        self._rows[anchor_id] = normalized
        self._paths[normalized["path"]] = anchor_id
        self._bucket(normalized)
        # D3+R1: append-only peaks -- a modify appends a new version leaf.
        self._mmr.append(_row_digest(normalized))
        self._generation += 1
        self._watermark["q_event"] += 1
        self._watermark["q_write"] += 1

    def delete(self, anchor_id: str) -> bool:
        self._ensure_open()
        previous = self._rows.pop(str(anchor_id), None)
        if previous is None:
            return False
        self._paths.pop(previous["path"], None)
        self._unbucket(previous)
        self._mmr.append(TOMBSTONE)  # delete appends a tombstone leaf (history)
        self._generation += 1
        self._watermark["q_event"] += 1
        self._watermark["q_write"] += 1
        return True

    def apply_changes(
        self,
        rows: Iterable[dict[str, Any]],
        deleted_anchor_ids: Iterable[str],
        *,
        validate: bool = False,
    ) -> dict[str, Any]:
        """Apply a delta; sized inputs are refused atomically, streams apply live.

        ``MemoryIndex`` is bounded by ``cache_limit`` by definition, so it can
        never stream an unbounded corpus: a *sized* input is checked before any
        mutation (atomic refusal, GAP-A1), while an unknown-length stream is
        applied row by row and refuses at the row that would cross the cap.
        """
        self._ensure_open()
        if hasattr(rows, "__len__"):
            materialized = [_normalize_row(row) for row in rows]
            if validate:
                for row in materialized:
                    validate_against("anchor_record", row)
            incoming = {
                row["anchor_id"] for row in materialized if row["anchor_id"] not in self._rows
            }
            if len(self._rows) + len(incoming) > self.cache_limit:
                # fail before mutating anything: a half-applied batch is worse
                # than an explicit refusal (switch backend instead)
                raise _reject(
                    IDX_E_CACHE_LIMIT,
                    f"batch would grow the memory index to "
                    f"{len(self._rows) + len(incoming)} rows > cache_limit "
                    f"{self.cache_limit}; use the sharded backend",
                )
            for row in materialized:
                self.upsert(row, validate=False)
            processed = len(materialized)
        else:
            processed = 0
            for raw in rows:
                row = _normalize_row(raw)
                if validate:
                    validate_against("anchor_record", row)
                self.upsert(row, validate=False)  # enforces the cap per row
                processed += 1
        deleted = 0
        for raw in deleted_anchor_ids:
            deleted += 1
            self.delete(str(raw))
        total = processed + deleted
        return {"processed": total, "delta": total, "validated": bool(validate)}

    # -- reads -----------------------------------------------------------
    def get_anchor(self, anchor_id: str) -> dict[str, Any] | None:
        self._ensure_open()
        row = self._rows.get(str(anchor_id))
        return dict(row) if row is not None else None

    def get_path(self, path: str) -> dict[str, Any] | None:
        self._ensure_open()
        anchor_id = self._paths.get(str(path))
        if anchor_id is None:
            return None
        row = self._rows.get(anchor_id)
        return dict(row) if row is not None else None

    def range_query(
        self,
        *,
        scope: str | None = None,
        claim_type: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        self._ensure_open()
        candidates: set[str] | None = None
        for table, key in (
            (self._by_scope, scope),
            (self._by_claim, claim_type),
            (self._by_status, status),
        ):
            if key is None:
                continue
            bucket = table.get(key, set())
            candidates = set(bucket) if candidates is None else candidates & bucket
            if not candidates:
                return []
        ids = self._rows.keys() if candidates is None else candidates
        out = []
        for anchor_id in ids:
            row = self._rows.get(anchor_id)
            if row is None:
                continue
            if scope is not None and row.get("scope") != scope:
                continue
            if claim_type is not None and row.get("claim_type") != claim_type:
                continue
            if status is not None and row.get("status") != status:
                continue
            out.append(dict(row))
        out.sort(key=lambda item: (item.get("path") or "", item["anchor_id"]))
        return out

    # -- shard bookkeeping ----------------------------------------------
    def root_hash(self) -> str:
        self._ensure_open()
        # same global formula as the sharded backend (S=1 implicit shard), so
        # the two backends agree on the root of identical content.
        return _global_root([self._mmr.root()])

    def shard_states(self) -> dict[str, str]:
        return {self.SHARD_ID: self._shard_state}

    def set_shard_state(self, shard_id: str, state: str) -> None:
        self._ensure_open()
        if shard_id != self.SHARD_ID:
            raise _reject(
                IDX_E_SHARD,
                f"memory backend exposes a single shard {self.SHARD_ID!r}, got {shard_id!r}",
            )
        self._shard_state = _assert_state(state)

    def manifest(self) -> list[dict[str, Any]]:
        """One schema-valid ShardManifest entry per shard (per-shard root).

        ``root_hash`` here is the **shard** root; ``root_hash()`` is the global
        combination over all shards (the same formula, S=1, for memory).
        """
        self._ensure_open()
        state = self._shard_state
        status = _MANIFEST_STATUS[state]
        rows = 0 if status == "pending" else len(self._rows)
        max_anchor = max(self._rows) if (self._rows and status != "pending") else None
        entry: dict[str, Any] = {
            "shard_id": self.SHARD_ID,
            "generation": self._generation,
            "rows": rows,
            "max_anchor": max_anchor,
            "status": status,
            "root_hash": self._mmr.root(),
            "input_watermark": _watermark_snapshot(self._watermark),
        }
        code = _MANIFEST_ERROR_CODE.get(state)
        if code is not None:
            entry["error_code"] = code
        validate_against("shard_manifest", entry)
        return [entry]

    def __len__(self) -> int:
        return len(self._rows)


# ------------------------------------------------------------------- sharded

_ROW_COLUMNS = ", ".join(ROW_FIELDS)
_ANCHOR_ID_SLOT = ROW_FIELDS.index("anchor_id")

#: columns that are not covered by a secondary index and are not the primary
#: key: updating only these leaves every b-tree untouched (delta write
#: amplification), which is the common body_hash / source_state change.
_LIGHT_FIELDS = tuple(
    name for name in ROW_FIELDS
    if name not in ("anchor_id", "path", "scope", "claim_type", "status")
)
_UPDATE_LIGHT_SQL = (
    "UPDATE anchors SET %s, row_version = row_version + 1, updated_at = ? "
    "WHERE anchor_id = ?"
) % ", ".join("%s = ?" % name for name in _LIGHT_FIELDS)

#: rows buffered per shard before a batch transaction is flushed (500..2000).
_ROWS_PER_BATCH = 2000

#: router ops buffered before an intermediate router commit (bounds memory
#: during a bulk load while keeping one commit for a small delta).
_ROUTER_PENDING_MAX = 4000

#: SQLite bound-parameter chunk size for ``IN (...)`` statements (conservative:
#: older builds cap variables at 999).
_SQL_VARS = 900

#: product-side read-cache budget.  Independent of ``cache_limit`` (entries):
#: whichever cap is hit first evicts.  Deliberately small -- the cache is pure
#: acceleration and the 1e6 RSS gate is the scarce resource.
_CACHE_BYTE_BUDGET = 8 * 1024 * 1024

#: O2: order the SQL parameter lists of one shard batch by ``anchor_id`` so the
#: page walk is monotone instead of random.  Only the *statement* order changes:
#: version leaves are still appended in input order, so the leaf sequence (and
#: therefore ``root``) is byte-identical to the unsorted path.  This is a
#: diagnostic-visible constant so the perf harness can A/B it; production = True.
SORT_WRITE_BATCHES = True

#: §2.5: order the *deletions* of one delta by ``(shard, anchor_id)`` before
#: splitting into shards (diagnostic-visible so the perf harness can A/B the
#: combined ordering effect; production = True).  Only the statement order
#: changes -- the per-shard tombstone count (hence the leaf sequence) is equal.
SORT_DELETE_GLOBAL = True


def _chunks(items: list[Any], size: int) -> Iterable[list[Any]]:
    for start in range(0, len(items), size):
        yield items[start:start + size]


def _ordered_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """O2 helper: same rows, sorted by primary key (SQL order only)."""
    if not SORT_WRITE_BATCHES or len(rows) < 2:
        return rows
    return sorted(rows, key=lambda row: row["anchor_id"])


def _ordered_ids(anchor_ids: list[str]) -> list[str]:
    if not SORT_WRITE_BATCHES or len(anchor_ids) < 2:
        return anchor_ids
    return sorted(anchor_ids)


class ShardedIndex:
    """SQLite sharded index for ``N > cache_limit`` (``S`` independent files)."""

    def __init__(
        self,
        data_dir: Any,
        *,
        shards: int = SHARD_COUNT_DEFAULT,
        cache_limit: int = CACHE_LIMIT_DEFAULT,
    ) -> None:
        # Thread-safety: the bridge HTTP handler thread (snapshot/segment) and
        # the governance consumer thread (upsert/delete) share one persistent
        # index, so every public method holds this re-entrant lock (see
        # ``_serialized``).  Created before anything else so decorated
        # entry points can always lock.
        self._lock = threading.RLock()
        count = int(shards)
        if count < 1:
            raise _reject(IDX_E_SHARD, f"shards must be >= 1, got {count}")
        limit = int(cache_limit)
        if limit < 1:
            raise _reject(IDX_E_CACHE_LIMIT, f"cache_limit must be >= 1, got {limit}")
        self.data_dir = pathlib.Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        # WP-07: single-writer enforcement.  Take the exclusive OS file lock
        # *after* the directory exists and *before* opening the router/shards;
        # a second writer fails with ``IDX-E-BUSY`` instead of interleaving.
        self._writer_lock = self._acquire_writer_lock()
        try:
            self.shards = count
            self.cache_limit = limit
            self._shard_ids = ["hs:%02d" % index for index in range(count)]
            self._conns: dict[str, sqlite3.Connection] = {}
            self._mmr: dict[str, IncrementalMMR] = {}
            self._counts: dict[str, int] = {}
            self._seq: dict[str, int] = {}
            self._generation: dict[str, int] = {}
            self._watermark: dict[str, dict[str, int]] = {}
            self._states: dict[str, str] = {}
            self._cache: OrderedDict[str, tuple] = OrderedDict()
            self._cache_bytes = 0
            self._cache_byte_budget = _CACHE_BYTE_BUDGET
            self._router_deletes: list[str] = []
            self._router_upserts: list[tuple[str, str]] = []
            self._closed = False
            self._router = self._connect(self.data_dir / "router.db")
            with self._write_txn(self._router):
                self._router.execute(
                    "CREATE TABLE IF NOT EXISTS path_router ("
                    "path TEXT PRIMARY KEY, anchor_id TEXT NOT NULL)"
                )
                self._router.execute(
                    "CREATE INDEX IF NOT EXISTS idx_router_anchor ON path_router(anchor_id)"
                )
            for index in range(count):
                self._open_shard(index)
        except BaseException:
            # A failed init must not leak the writer lock.
            self._release_writer_lock()
            raise

    # -- writer lock (WP-07 single-writer) -------------------------------
    def _acquire_writer_lock(self) -> "_WriterFileLock":
        lock_path = self.data_dir / ".writer.lock"
        try:
            return _WriterFileLock(str(lock_path))
        except OSError as exc:
            raise _reject(
                IDX_E_BUSY, "another writer holds the index writer lock"
            ) from exc

    def _release_writer_lock(self) -> None:
        lock = getattr(self, "_writer_lock", None)
        self._writer_lock = None
        if lock is not None:
            lock.release()

    # -- lifecycle -------------------------------------------------------
    def _connect(self, path: pathlib.Path) -> sqlite3.Connection:
        # WP-07: autocommit mode + an explicit ``BEGIN IMMEDIATE`` per write
        # transaction (``_write_txn``).  ``isolation_level=None`` is required
        # so a bare ``with conn:`` would NOT begin a transaction -- every
        # write block must therefore go through ``_write_txn``.
        timeout_ms = _read_busy_timeout_ms()
        conn = sqlite3.connect(
            str(path),
            timeout=timeout_ms / 1000.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute("PRAGMA cache_size=-16384")
        conn.execute("PRAGMA busy_timeout=%d" % timeout_ms)
        return conn

    @contextlib.contextmanager
    def _write_txn(self, conn: sqlite3.Connection):
        """Explicit write transaction: ``BEGIN IMMEDIATE`` / COMMIT / ROLLBACK.

        ``BEGIN IMMEDIATE`` takes the write lock up front, so a second writer
        either waits (``busy_timeout``) or fails with an explicit
        ``IDX-E-BUSY`` instead of silently interleaving a read-modify-write.
        """

        try:
            conn.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as exc:
            if _is_busy_error(exc):
                raise _reject(IDX_E_BUSY, f"database is busy: {exc}") from exc
            raise _reject(IDX_E_SHARD, f"sqlite begin failed: {exc}") from exc
        except sqlite3.DatabaseError as exc:
            raise _reject(IDX_E_SHARD, f"sqlite begin failed: {exc}") from exc
        try:
            yield conn
        except BaseException:
            try:
                conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        else:
            try:
                conn.execute("COMMIT")
            except sqlite3.OperationalError as exc:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                if _is_busy_error(exc):
                    raise _reject(IDX_E_BUSY, f"database is busy: {exc}") from exc
                raise _reject(IDX_E_SHARD, f"sqlite commit failed: {exc}") from exc
            except sqlite3.DatabaseError as exc:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass
                raise _reject(IDX_E_SHARD, f"sqlite commit failed: {exc}") from exc

    def _open_shard(self, index: int) -> None:
        shard_id = self._shard_ids[index]
        conn = self._connect(self.data_dir / f"shard_{index}.db")
        with self._write_txn(conn):
            conn.execute(
                "CREATE TABLE IF NOT EXISTS anchors ("
                "anchor_id TEXT PRIMARY KEY, path TEXT, scope TEXT, claim_type TEXT, "
                "status TEXT, body_hash TEXT, content_oid TEXT, generation INTEGER, "
                "origin TEXT, source_state TEXT, seq INTEGER, updated_at INTEGER, "
                "deleted INTEGER NOT NULL DEFAULT 0, "
                "row_version INTEGER NOT NULL DEFAULT 0)"
            )
            # idempotent migration for databases created before soft delete
            columns = {row[1] for row in conn.execute("PRAGMA table_info(anchors)")}
            if "deleted" not in columns:
                conn.execute(
                    "ALTER TABLE anchors ADD COLUMN deleted INTEGER NOT NULL DEFAULT 0"
                )
                columns.add("deleted")
            # WP-07: internal row version for optimistic CAS (never in ROW_FIELDS,
            # so the public row projection is unchanged).
            if "row_version" not in columns:
                conn.execute(
                    "ALTER TABLE anchors ADD COLUMN row_version INTEGER NOT NULL DEFAULT 0"
                )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_scope ON anchors(scope, claim_type, status)"
            )
            # idx_path is deliberately absent: path lookups go through
            # router.db (get_path) and range diagnostics go through idx_scope,
            # so a path index would only add a b-tree write per upsert.
            conn.execute("DROP INDEX IF EXISTS idx_path")
            # D3+R1: the MMR is peaks-only.  The whole peak forest + leaf count
            # live in ONE row (the adjudication allows the equivalent single-row
            # form), so a delta writes 1 tiny row per shard instead of ~2n rows.
            # Legacy tables from earlier revisions are dropped on open.
            conn.execute("DROP TABLE IF EXISTS mmr_index")
            conn.execute("DROP TABLE IF EXISTS mmr_leaf")
            conn.execute("DROP TABLE IF EXISTS mmr_peaks")
            conn.execute(
                "CREATE TABLE IF NOT EXISTS mmr_state ("
                "id INTEGER PRIMARY KEY CHECK (id = 1), leaf_count INTEGER NOT NULL, "
                "peaks BLOB NOT NULL)"
            )
        self._conns[shard_id] = conn
        self._states[shard_id] = "complete"
        self._generation[shard_id] = 1
        self._watermark[shard_id] = {"q_event": 0, "q_write": 0}
        row = conn.execute("SELECT COUNT(*) FROM anchors WHERE deleted = 0").fetchone()
        self._counts[shard_id] = int(row[0]) if row else 0
        # O(1) resume of the per-shard sequence counter (rowid order == insert
        # order, so the newest row carries the highest seq; a deleted tail only
        # lowers the counter, and seq carries no uniqueness constraint).
        seq_row = conn.execute("SELECT seq FROM anchors ORDER BY rowid DESC LIMIT 1").fetchone()
        self._seq[shard_id] = int(seq_row[0]) if seq_row and seq_row[0] else 0
        # O(log n) restore: one row (peaks + leaf count), no leaf replay.
        state = conn.execute(
            "SELECT leaf_count, peaks FROM mmr_state WHERE id = 1"
        ).fetchone()
        if state is None and self._counts[shard_id]:
            # legacy DB (pre-D3): no peak row but rows exist.  Rebuild the leaf
            # sequence from the current rows in insertion order and persist it --
            # never silently reset a non-empty shard's commitment to the empty
            # root (history from the in-place-update era is not recoverable).
            with self._write_txn(conn):
                self._mmr[shard_id] = IncrementalMMR()
                rebuilt = (
                    _row_digest({
                        "path": path,
                        "body_hash": body_hash,
                    })
                    for path, body_hash in conn.execute(
                        "SELECT path, body_hash FROM anchors ORDER BY rowid"
                    )
                )
                self._mmr[shard_id].append_many(rebuilt)
                self._persist_peaks(conn, shard_id)
        else:
            self._mmr[shard_id] = IncrementalMMR.from_peaks(
                _unpack_peaks(state[1]) if state else [],
                leaf_count=int(state[0]) if state else None,
            )

    def _ensure_open(self) -> None:
        if self._closed:
            raise _reject(IDX_E_SHARD, "index is closed")

    @_serialized
    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        for conn in self._conns.values():
            try:
                conn.close()
            except sqlite3.Error:
                pass
        self._conns.clear()
        try:
            self._router.close()
        except sqlite3.Error:
            pass
        self._cache.clear()
        self._cache_bytes = 0
        self._release_writer_lock()

    # -- routing ---------------------------------------------------------
    def _shard_index_of(self, anchor_id: str) -> int:
        digest = hashlib.sha256(anchor_id.encode("utf-8")).hexdigest()
        return int(digest[:8], 16) % self.shards

    @_serialized
    def shard_of(self, anchor_id: str) -> str:
        if not isinstance(anchor_id, str) or not anchor_id:
            raise _reject(IDX_E_SHARD, "anchor_id must be a non-empty string")
        return self._shard_ids[self._shard_index_of(anchor_id)]

    def _conn_for(self, shard_id: str) -> sqlite3.Connection:
        conn = self._conns.get(shard_id)
        if conn is None:
            raise _reject(IDX_E_SHARD, f"unknown shard {shard_id!r}")
        return conn

    # -- cache (compact tuples + measured byte budget) --------------------
    def _cache_get(self, anchor_id: str) -> dict[str, Any] | None:
        packed = self._cache.get(anchor_id)
        if packed is None:
            return None
        self._cache.move_to_end(anchor_id)
        return {name: packed[position] for position, name in enumerate(ROW_FIELDS)}

    def _cache_put(self, packed: tuple) -> None:
        anchor_id = packed[_ANCHOR_ID_SLOT]
        previous = self._cache.pop(anchor_id, None)
        if previous is not None:
            self._cache_bytes -= _packed_bytes(previous)
        size = _packed_bytes(packed)
        self._cache[anchor_id] = packed
        self._cache_bytes += size
        while self._cache and (
            len(self._cache) > self.cache_limit or self._cache_bytes > self._cache_byte_budget
        ):
            _, evicted = self._cache.popitem(last=False)
            self._cache_bytes -= _packed_bytes(evicted)

    def _cache_drop(self, anchor_ids: Iterable[str]) -> None:
        for anchor_id in anchor_ids:
            previous = self._cache.pop(anchor_id, None)
            if previous is not None:
                self._cache_bytes -= _packed_bytes(previous)

    # -- writes (batched: one transaction per shard, one router commit) ---
    def _next_seq(self, shard_id: str, count: int = 1) -> int:
        """Reserve ``count`` sequence numbers; returns the first of the block."""
        self._seq[shard_id] = self._seq.get(shard_id, 0) + count
        return self._seq[shard_id] - count + 1

    # router ops are accumulated and committed once per batch (not per shard)
    def _queue_route(self, rows: list[dict[str, Any]], *, moved_only: bool) -> None:
        for row in rows:
            if moved_only:
                self._router_deletes.append(row["anchor_id"])
            self._router_upserts.append((row["path"], row["anchor_id"]))

    def _queue_router_delete(self, anchor_ids: Iterable[str]) -> None:
        self._router_deletes.extend(anchor_ids)

    def _discard_router(self) -> None:
        """Drop queued router ops (a failed shard transaction must not leak them)."""
        self._router_deletes.clear()
        self._router_upserts.clear()

    def _flush_router(self) -> None:
        """One router transaction: indexed deletes by anchor_id + bulk insert."""
        if not self._router_deletes and not self._router_upserts:
            return
        try:
            with self._write_txn(self._router):
                for chunk in _chunks(self._router_deletes, _SQL_VARS):
                    self._router.execute(
                        "DELETE FROM path_router WHERE anchor_id IN (%s)"
                        % ",".join("?" * len(chunk)),
                        chunk,
                    )
                if self._router_upserts:
                    self._router.executemany(
                        "INSERT OR REPLACE INTO path_router (path, anchor_id) VALUES (?, ?)",
                        self._router_upserts,
                    )
        finally:
            self._router_deletes.clear()
            self._router_upserts.clear()

    def _flush_router_if_large(self) -> None:
        if len(self._router_deletes) + len(self._router_upserts) >= _ROUTER_PENDING_MAX:
            self._flush_router()

    def _existing(self, conn: sqlite3.Connection, anchor_ids: list[str]) -> dict[str, tuple]:
        """Batched point lookup: ``{anchor_id: (path, scope, claim_type, status, deleted, row_version)}``.

        Chunked ``IN`` over the primary key (never a scan), so a delta of
        ``d`` rows costs ``d`` index probes instead of ``d`` scans.  The four
        indexed values are returned so an update can avoid rewriting the
        secondary indexes when none of them changed.  ``deleted`` is returned
        so a soft-deleted row is *revived* instead of re-inserted (the primary
        key still exists -- tombstoned rows are kept physically).
        ``row_version`` (WP-07) is the internal CAS counter, used to reject a
        stale write before anything is mutated.
        """
        found: dict[str, tuple] = {}
        for chunk in _chunks(anchor_ids, _SQL_VARS):
            placeholders = ",".join("?" * len(chunk))
            cursor = conn.execute(
                "SELECT anchor_id, path, scope, claim_type, status, deleted, row_version "
                "FROM anchors WHERE anchor_id IN (%s)" % placeholders,
                chunk,
            )
            for anchor_id, path, scope, claim_type, status, deleted, row_version in cursor:
                found[anchor_id] = (
                    path,
                    scope,
                    claim_type,
                    status,
                    int(deleted or 0),
                    int(row_version or 0),
                )
        return found

    def _reload_mmr(self, conn: sqlite3.Connection, shard_id: str) -> None:
        """Re-base the in-memory MMR on the committed ``mmr_state`` tail.

        WP-08 W-VERIFY-1: a long-lived instance loads ``mmr_state`` once at
        open, so when another writer (another instance or another process)
        appended to the same shard, this instance's cached peaks/leaf_count are
        *stale*.  Persisting the stale chain with ``INSERT OR REPLACE`` used to
        silently drop the other writer's leaves.  This reloads ``(leaf_count,
        peaks)`` from the single committed row and rebuilds the accumulator, so
        it must be called **inside** the ``BEGIN IMMEDIATE`` write transaction
        (right after the ``_seq`` refresh, before any ``_append_versions`` /
        ``_delete_batch`` / ``_persist_peaks``): this transaction then appends
        its own leaves onto the committed tail instead of overwriting it.

        An absent row means the shard has no committed leaves yet -> empty MMR.
        A single writer reloads the same value it already held (no behaviour
        change); the peaks-only representation and soft-delete semantics are
        untouched.
        """
        row = conn.execute(
            "SELECT leaf_count, peaks FROM mmr_state WHERE id = 1"
        ).fetchone()
        if row is None:
            self._mmr[shard_id] = IncrementalMMR()
        else:
            self._mmr[shard_id] = IncrementalMMR.from_peaks(
                _unpack_peaks(row[1]), leaf_count=int(row[0])
            )

    def _persist_peaks(self, conn: sqlite3.Connection, shard_id: str) -> None:
        """Persist peaks + leaf count as one row (O(log n) bytes, same txn)."""
        conn.execute(
            "INSERT OR REPLACE INTO mmr_state (id, leaf_count, peaks) VALUES (1, ?, ?)",
            (len(self._mmr[shard_id]), _pack_peaks(self._mmr[shard_id].peaks())),
        )

    def _append_versions(self, shard_id: str, rows: list[dict[str, Any]]) -> None:
        """Append one version leaf per row (D3: a leaf is a change, not an anchor)."""
        if not rows:
            return
        self._mmr[shard_id].append_many(_row_digest(row) for row in rows)

    def _upsert_batch(
        self, conn: sqlite3.Connection, shard_id: str, batch: list[dict[str, Any]]
    ) -> int:
        """Insert/update a bounded batch inside the caller's transaction."""
        if not batch:
            return 0
        now = int(time.time() * 1000)
        found = self._existing(conn, [row["anchor_id"] for row in batch])
        new_rows = [row for row in batch if row["anchor_id"] not in found]
        live_rows = [
            row for row in batch
            if row["anchor_id"] in found and found[row["anchor_id"]][4] == 0
        ]
        revived_rows = [
            row for row in batch
            if row["anchor_id"] in found and found[row["anchor_id"]][4] != 0
        ]
        old_rows = live_rows + revived_rows
        if new_rows:
            first_seq = self._next_seq(shard_id, len(new_rows))
            conn.executemany(
                "INSERT INTO anchors (%s, seq, updated_at) VALUES (%s, ?, ?)"
                % (_ROW_COLUMNS, ", ".join(["?"] * len(ROW_FIELDS))),
                [
                    tuple(row[name] for name in ROW_FIELDS)
                    + (first_seq + offset, now)
                    for offset, row in enumerate(_ordered_rows(new_rows))  # O2
                ],
            )
            self._append_versions(shard_id, new_rows)  # leaves keep input order
            self._counts[shard_id] = self._counts.get(shard_id, 0) + len(new_rows)
        if old_rows:
            # split by "does any indexed column change?" -- rewriting path /
            # scope / claim_type / status rewrites two b-trees per row, so the
            # common metadata-only update takes the light statement instead.
            # A soft-deleted row always takes the full statement (it must clear
            # ``deleted``) and re-enters the live count.
            light_rows = []
            full_rows = []
            for row in live_rows:
                path, scope, claim_type, status, _deleted, _row_version = found[row["anchor_id"]]
                if (path, scope, claim_type, status) != (
                    row["path"], row["scope"], row["claim_type"], row["status"]
                ):
                    full_rows.append(row)
                else:
                    light_rows.append(row)
            full_rows.extend(revived_rows)
            if revived_rows:
                self._counts[shard_id] = (
                    self._counts.get(shard_id, 0) + len(revived_rows)
                )
            if light_rows:
                conn.executemany(
                    _UPDATE_LIGHT_SQL,
                    [
                        tuple(row[name] for name in _LIGHT_FIELDS) + (now, row["anchor_id"])
                        for row in _ordered_rows(light_rows)  # O2
                    ],
                )
            if full_rows:
                conn.executemany(
                    "UPDATE anchors SET %s, deleted = 0, row_version = row_version + 1, "
                    "updated_at = ? WHERE anchor_id = ?"
                    % ", ".join("%s = ?" % name for name in ROW_FIELDS),
                    [
                        tuple(row[name] for name in ROW_FIELDS) + (now, row["anchor_id"])
                        for row in _ordered_rows(full_rows)  # O2
                    ],
                )
            # D3: a modify appends a new version leaf (history, not in-place)
            self._append_versions(shard_id, old_rows)
        # router bookkeeping (deferred to a single router transaction)
        if new_rows:
            self._queue_route(new_rows, moved_only=False)
        moved = [
            row
            for row in old_rows
            if found[row["anchor_id"]][0] != row["path"]
        ]
        if moved:
            self._queue_route(moved, moved_only=True)
        if revived_rows:
            self._queue_route(revived_rows, moved_only=True)
        return len(new_rows)

    def _insert_batch(
        self, conn: sqlite3.Connection, shard_id: str, rows: list[dict[str, Any]]
    ) -> None:
        """L1: caller-declared inserts -- no ``_existing`` probe at all.

        The caller asserts these anchor ids are new (op-typed batch).  A wrong
        claim fails closed on the primary key instead of silently overwriting.
        """
        if not rows:
            return
        now = int(time.time() * 1000)
        first_seq = self._next_seq(shard_id, len(rows))
        ordered = _ordered_rows(rows)  # O2: monotone page walk (SQL order only)
        conn.executemany(
            "INSERT INTO anchors (%s, seq, updated_at) VALUES (%s, ?, ?)"
            % (_ROW_COLUMNS, ", ".join(["?"] * len(ROW_FIELDS))),
            [
                tuple(row[name] for name in ROW_FIELDS)
                + (first_seq + offset, now)
                for offset, row in enumerate(ordered)
            ],
        )
        self._append_versions(shard_id, rows)  # leaves keep the input order
        self._counts[shard_id] = self._counts.get(shard_id, 0) + len(rows)
        self._queue_route(rows, moved_only=False)

    def _light_update_batch(
        self, conn: sqlite3.Connection, shard_id: str, rows: list[dict[str, Any]]
    ) -> None:
        """L1: caller-declared content-only updates -- no probe, no router write.

        ``path`` / ``scope`` / ``claim_type`` / ``status`` are asserted unchanged,
        so only the non-indexed columns are written and the router is untouched.
        """
        if not rows:
            return
        now = int(time.time() * 1000)
        conn.executemany(
            _UPDATE_LIGHT_SQL,
            [
                tuple(row[name] for name in _LIGHT_FIELDS) + (now, row["anchor_id"])
                for row in _ordered_rows(rows)  # O2: monotone page walk
            ],
        )
        self._append_versions(shard_id, rows)  # leaves keep the input order

    def _delete_batch(
        self, conn: sqlite3.Connection, shard_id: str, anchor_ids: list[str]
    ) -> int:
        """Delete a bounded batch inside the caller's transaction.

        L1: no existence probe (append-only does not need leaf positions); every
        *requested* id appends a tombstone leaf, so the leaf sequence is a pure
        function of the request (D3: the history is the commitment).

        Soft delete (§2.5, feature-flagged, default off): the row and its router
        mapping stay in place and are marked ``deleted = 1``; readers filter
        them out.  Physical delete (flag off) is the historical behaviour and
        also drops the router rows.  Either way the leaf sequence is identical.
        """
        soft = soft_delete_enabled()
        removed = 0
        now = int(time.time() * 1000)
        for chunk in _chunks(anchor_ids, _SQL_VARS):
            ordered = _ordered_ids(chunk)  # O2: monotone page walk
            placeholders = ",".join("?" * len(ordered))
            if soft:
                cursor = conn.execute(
                    "UPDATE anchors SET deleted = 1, row_version = row_version + 1, "
                    "updated_at = ? WHERE deleted = 0 AND anchor_id IN (%s)"
                    % placeholders,
                    [now, *ordered],
                )
            else:
                cursor = conn.execute(
                    "DELETE FROM anchors WHERE anchor_id IN (%s)" % placeholders,
                    ordered,
                )
            gone = cursor.rowcount if cursor.rowcount and cursor.rowcount > 0 else 0
            self._mmr[shard_id].append_many(TOMBSTONE for _ in chunk)
            self._counts[shard_id] = max(0, self._counts.get(shard_id, 0) - gone)
            removed += gone
            if not soft:
                self._queue_router_delete(ordered)
        return removed

    def _check_expected_versions(
        self,
        conn: sqlite3.Connection,
        anchor_ids: list[str],
        expected_versions: Mapping[str, int],
    ) -> None:
        """Fail closed before any write when a row's version != expectation.

        Only ids present in ``expected_versions`` *and* already stored are
        checked; a missing row is not a conflict (the write is an insert).
        """
        relevant = [aid for aid in dict.fromkeys(anchor_ids) if aid in expected_versions]
        if not relevant:
            return
        found = self._existing(conn, relevant)
        for anchor_id in relevant:
            row = found.get(anchor_id)
            if row is None:
                continue
            current = int(row[5])
            expected = int(expected_versions[anchor_id])
            if current != expected:
                raise _reject(
                    IDX_E_CONFLICT,
                    f"stale write for {anchor_id!r}: expected row_version "
                    f"{expected}, found {current}",
                )

    def _flush_shard(
        self,
        shard_id: str,
        rows: list[dict[str, Any]],
        deletions: list[str],
        *,
        inserts: list[dict[str, Any]] | None = None,
        light: list[dict[str, Any]] | None = None,
        expected_versions: Mapping[str, int] | None = None,
    ) -> None:
        """One transaction per shard: inserts, light updates, generic, deletes."""
        inserts = inserts or []
        light = light or []
        if not rows and not deletions and not inserts and not light:
            return
        conn = self._conn_for(shard_id)
        with self._write_txn(conn):
            # WP-07 multi-writer seq: refresh the in-memory counter from the
            # committed tail *inside* the write transaction so two processes
            # cannot hand out overlapping seq blocks (O(1), same query as open).
            seq_row = conn.execute(
                "SELECT seq FROM anchors ORDER BY rowid DESC LIMIT 1"
            ).fetchone()
            self._seq[shard_id] = int(seq_row[0]) if seq_row and seq_row[0] else 0
            # WP-08 W-VERIFY-1: re-base the MMR on the committed tail *inside*
            # the write transaction, before appending this batch's leaves, so a
            # concurrent writer's peaks are merged instead of overwritten.
            self._reload_mmr(conn, shard_id)
            if expected_versions:
                touched_ids = [row["anchor_id"] for row in rows]
                touched_ids.extend(row["anchor_id"] for row in inserts)
                touched_ids.extend(row["anchor_id"] for row in light)
                touched_ids.extend(deletions)
                self._check_expected_versions(conn, touched_ids, expected_versions)
            if inserts:
                self._insert_batch(conn, shard_id, inserts)
            if light:
                self._light_update_batch(conn, shard_id, light)
            if rows:
                self._upsert_batch(conn, shard_id, rows)
            if deletions:
                self._delete_batch(conn, shard_id, deletions)
            self._persist_peaks(conn, shard_id)
        self._generation[shard_id] += 1
        self._watermark[shard_id]["q_event"] += 1
        self._watermark[shard_id]["q_write"] += (
            len(rows) + len(deletions) + len(inserts) + len(light)
        )
        touched = [row["anchor_id"] for row in rows]
        touched.extend(row["anchor_id"] for row in inserts)
        touched.extend(row["anchor_id"] for row in light)
        touched.extend(deletions)
        self._cache_drop(touched)

    @_serialized
    def upsert(
        self,
        row: dict[str, Any],
        *,
        validate: bool = True,
        expected_versions: Mapping[str, int] | None = None,
    ) -> None:
        self._ensure_open()
        normalized = _normalize_row(row)
        if validate:
            validate_against("anchor_record", normalized)
        shard_id = self.shard_of(normalized["anchor_id"])
        try:
            self._flush_shard(
                shard_id, [normalized], [], expected_versions=expected_versions
            )
        except BaseException:
            self._discard_router()
            raise
        self._flush_router()

    @_serialized
    def delete(self, anchor_id: str) -> bool:
        self._ensure_open()
        anchor_id = str(anchor_id)
        shard_id = self.shard_of(anchor_id)
        conn = self._conn_for(shard_id)
        try:
            with self._write_txn(conn):
                # WP-07 multi-writer seq: refresh inside the write transaction.
                seq_row = conn.execute(
                    "SELECT seq FROM anchors ORDER BY rowid DESC LIMIT 1"
                ).fetchone()
                self._seq[shard_id] = int(seq_row[0]) if seq_row and seq_row[0] else 0
                # WP-08 W-VERIFY-1: re-base the MMR on the committed tail
                # before the tombstone append (multi-writer safe).
                self._reload_mmr(conn, shard_id)
                removed = self._delete_batch(conn, shard_id, [anchor_id])
                self._persist_peaks(conn, shard_id)
        except BaseException:
            self._discard_router()
            raise
        self._flush_router()
        if not removed:
            return False
        self._generation[shard_id] += 1
        self._watermark[shard_id]["q_event"] += 1
        self._watermark[shard_id]["q_write"] += 1
        self._cache_drop([anchor_id])
        return True

    @_serialized
    def apply_changes(
        self,
        rows: Iterable[dict[str, Any]],
        deleted_anchor_ids: Iterable[str],
        *,
        validate: bool = False,
        adds: Iterable[str] | None = None,
        light_updates: Iterable[str] | None = None,
        expected_versions: Mapping[str, int] | None = None,
    ) -> dict[str, Any]:
        """Streaming delta apply: bounded per-shard batches, one commit per shard.

        Rows are never materialised as a list: each shard accumulates at most
        ``_ROWS_PER_BATCH`` rows, then the batch is flushed in one transaction
        with ``executemany`` statements.  Router changes are accumulated and
        committed once per batch (indexed deletes by ``anchor_id``, bulk
        ``INSERT OR REPLACE`` by path) instead of once per shard.  ``processed``
        counts every input element (``len(rows) + len(deleted)`` by contract).

        L1 (optional op typing, backward compatible):

        * ``adds`` -- ids the caller knows are **new**: direct ``INSERT`` +
          version leaf + router insert, **no ``_existing`` probe**;
        * ``light_updates`` -- ids whose only change is content (``path`` /
          ``scope`` / ``claim_type`` / ``status`` unchanged): light ``UPDATE``
          + version leaf, **no probe and no router write**;
        * anything else (or both hints ``None``) takes the generic path, which
          still probes ``_existing`` and therefore stays correct for mixed or
          mis-declared batches.

        ``deletes`` never probe: under D3 the delete is a request-shaped
        tombstone, so the position lookup the old code needed is gone.
        """
        self._ensure_open()
        processed = 0
        add_ids = {str(item) for item in adds} if adds is not None else None
        light_ids = {str(item) for item in light_updates} if light_updates is not None else None
        generic: dict[str, list[dict[str, Any]]] = {}
        inserts: dict[str, list[dict[str, Any]]] = {}
        lights: dict[str, list[dict[str, Any]]] = {}
        deletes: dict[str, list[str]] = {}

        def bucket(target: dict[str, list[dict[str, Any]]], shard_id: str) -> list:
            items = target.get(shard_id)
            if items is None:
                items = target[shard_id] = []
            return items

        try:
            for raw in rows:
                row = _normalize_row(raw)
                if validate:
                    validate_against("anchor_record", row)
                shard_id = self.shard_of(row["anchor_id"])
                anchor_id = row["anchor_id"]
                if add_ids is not None and anchor_id in add_ids:
                    items = bucket(inserts, shard_id)
                elif light_ids is not None and anchor_id in light_ids:
                    items = bucket(lights, shard_id)
                else:
                    items = bucket(generic, shard_id)
                items.append(row)
                processed += 1
                if len(items) >= _ROWS_PER_BATCH:
                    self._flush_shard(
                        shard_id,
                        generic.pop(shard_id, []) if shard_id in generic else [],
                        [],
                        inserts=inserts.pop(shard_id, None),
                        light=lights.pop(shard_id, None),
                        expected_versions=expected_versions,
                    )
                    self._flush_router_if_large()
            # §2.5: order deletions by ``(shard, anchor_id)`` *before* splitting,
            # so every shard walks its PK monotonically (fewer random page
            # misses).  Only the statement order changes -- the tombstone count
            # per shard (hence the leaf sequence) is identical.
            delete_list = [str(raw) for raw in deleted_anchor_ids]
            if delete_list:
                pairs = [
                    (self.shard_of(anchor_id), anchor_id) for anchor_id in delete_list
                ]
                ordered_pairs = sorted(pairs) if SORT_DELETE_GLOBAL else pairs
                processed += len(delete_list)
                for shard_id, anchor_id in ordered_pairs:
                    items = deletes.get(shard_id)
                    if items is None:
                        items = deletes[shard_id] = []
                    items.append(anchor_id)
            for shard_id in sorted(
                set(generic) | set(inserts) | set(lights) | set(deletes)
            ):
                self._flush_shard(
                    shard_id,
                    generic.get(shard_id, []),
                    deletes.get(shard_id, []),
                    inserts=inserts.get(shard_id),
                    light=lights.get(shard_id),
                    expected_versions=expected_versions,
                )
        except BaseException:
            self._discard_router()
            raise
        self._flush_router()
        return {
            "processed": processed,
            "delta": processed,
            "validated": bool(validate),
            # WP-07 C-AD-15 counters (additive; existing keys unchanged).
            "accepted": processed,
            "applied": processed,
            "explicitly_rejected": 0,
            "idempotent_duplicates": 0,
        }

    @_serialized
    def get_row_version(self, anchor_id: str) -> int | None:
        """Current internal ``row_version`` (CAS diagnostic; WP-07).

        Returns the stored version even for a soft-deleted row (the row is
        kept physically), and ``None`` when the row does not exist or was
        physically deleted.
        """
        self._ensure_open()
        anchor_id = str(anchor_id)
        shard_id = self.shard_of(anchor_id)
        conn = self._conn_for(shard_id)
        row = conn.execute(
            "SELECT row_version FROM anchors WHERE anchor_id = ?", (anchor_id,)
        ).fetchone()
        if row is None:
            return None
        return int(row[0]) if row[0] is not None else 0

    # -- reads -----------------------------------------------------------
    @_serialized
    def get_anchor(self, anchor_id: str) -> dict[str, Any] | None:
        self._ensure_open()
        anchor_id = str(anchor_id)
        cached = self._cache_get(anchor_id)
        if cached is not None:
            return cached
        shard_id = self.shard_of(anchor_id)
        conn = self._conn_for(shard_id)
        row = conn.execute(
            "SELECT %s FROM anchors WHERE anchor_id = ? AND deleted = 0" % _ROW_COLUMNS,
            (anchor_id,),
        ).fetchone()
        if row is None:
            return None
        self._cache_put(tuple(row))
        return {name: row[position] for position, name in enumerate(ROW_FIELDS)}

    @_serialized
    def get_path(self, path: str) -> dict[str, Any] | None:
        self._ensure_open()
        row = self._router.execute(
            "SELECT anchor_id FROM path_router WHERE path = ?", (str(path),)
        ).fetchone()
        if row is None:
            return None
        return self.get_anchor(row[0])

    @_serialized
    def range_query(
        self,
        *,
        scope: str | None = None,
        claim_type: str | None = None,
        status: str | None = None,
    ) -> list[dict[str, Any]]:
        self._ensure_open()
        clauses = []
        params: list[Any] = []
        for column, value in (
            ("scope", scope),
            ("claim_type", claim_type),
            ("status", status),
        ):
            if value is not None:
                clauses.append(f"{column} = ?")
                params.append(value)
        # soft-deleted rows never surface (flag-off stores never set the bit)
        clauses.append("deleted = 0")
        sql = "SELECT %s FROM anchors WHERE %s" % (
            _ROW_COLUMNS, " AND ".join(clauses))  # leftmost prefix of idx_scope
        out: list[dict[str, Any]] = []
        for shard_id in self._shard_ids:
            conn = self._conn_for(shard_id)
            for row in conn.execute(sql, params):
                out.append({name: row[position] for position, name in enumerate(ROW_FIELDS)})
        out.sort(key=lambda item: (item.get("path") or "", item["anchor_id"]))
        return out

    @_serialized
    def rows(self) -> list[dict[str, Any]]:
        """All live rows, sorted by ``(path, anchor_id)`` (tombstones excluded)."""
        return self.range_query()

    # -- shard bookkeeping ----------------------------------------------
    @_serialized
    def root_hash(self) -> str:
        self._ensure_open()
        return _global_root([self._mmr[shard_id].root() for shard_id in sorted(self._shard_ids)])

    @_serialized
    def shard_states(self) -> dict[str, str]:
        self._ensure_open()
        return dict(self._states)

    @_serialized
    def set_shard_state(self, shard_id: str, state: str) -> None:
        self._ensure_open()
        if shard_id not in self._states:
            raise _reject(IDX_E_SHARD, f"unknown shard {shard_id!r}")
        self._states[shard_id] = _assert_state(state)

    @_serialized
    def manifest(self) -> list[dict[str, Any]]:
        """One schema-valid ShardManifest entry per shard (per-shard root).

        Each entry is validated against the real ``shard_manifest`` schema;
        ``failed`` carries an ``error_code``, ``pending`` reports
        ``rows=0 / max_anchor=null``.
        """
        self._ensure_open()
        entries = []
        for shard_id in self._shard_ids:
            state = self._states[shard_id]
            status = _MANIFEST_STATUS[state]
            conn = self._conn_for(shard_id)
            if status == "pending":
                rows = 0
                max_anchor = None
            else:
                rows = int(self._counts.get(shard_id, 0))
                found = conn.execute(
                    "SELECT MAX(anchor_id) FROM anchors WHERE deleted = 0"
                ).fetchone()
                max_anchor = found[0] if found and found[0] else None
            entry: dict[str, Any] = {
                "shard_id": shard_id,
                "generation": self._generation[shard_id],
                "rows": rows,
                "max_anchor": max_anchor,
                "status": status,
                "root_hash": self._mmr[shard_id].root(),
                "input_watermark": _watermark_snapshot(self._watermark[shard_id]),
            }
            code = _MANIFEST_ERROR_CODE.get(state)
            if code is not None:
                entry["error_code"] = code
            validate_against("shard_manifest", entry)
            entries.append(entry)
        return entries

    @_serialized
    def query_plan(
        self,
        sql: str,
        params: tuple[Any, ...] | list[Any] = (),
        *,
        db: str | None = None,
    ) -> list[str]:
        """``EXPLAIN QUERY PLAN`` for a shard statement or a router statement.

        ``path_router`` statements live in ``router.db``; they are routed to the
        router connection automatically (``db="shard"`` / ``db="router"``
        forces a side).  This is what lets a probe prove that delta-path
        deletes use ``idx_router_anchor`` instead of scanning.
        """
        self._ensure_open()
        side = db or ("router" if "path_router" in str(sql) else "shard")
        if side == "router":
            conn = self._router
        elif side == "shard":
            conn = self._conn_for(self._shard_ids[0])
        else:
            raise _reject(IDX_E_SHARD, f"unknown query_plan db {side!r}")
        plan = conn.execute("EXPLAIN QUERY PLAN " + sql, tuple(params))
        return [str(row[-1]) for row in plan]

    @_serialized
    def memory_footprint(self) -> dict[str, Any]:
        """Recomputable product-side RSS decomposition (diagnostics only)."""
        self._ensure_open()
        mmr_bytes = sum(mmr.byte_size() for mmr in self._mmr.values())
        return {
            "rows": int(sum(self._counts.values())),
            "shards": self.shards,
            "mmr_bytes": int(mmr_bytes),
            "cache_entries": len(self._cache),
            "cache_bytes": int(self._cache_bytes),
            "cache_budget_bytes": int(self._cache_byte_budget),
            "cache_limit": int(self.cache_limit),
        }

    @_serialized
    def __len__(self) -> int:
        return int(sum(self._counts.values()))


# ---------------------------------------------------------------- entry point


def open_index(
    n_hint: int,
    data_dir: Any = None,
    *,
    shards: int | None = None,
    cache_limit: int = CACHE_LIMIT_DEFAULT,
) -> MemoryIndex | ShardedIndex:
    """Pick a backend from ``n_hint`` (explicit switch, never silent overflow).

    ``n_hint <= cache_limit`` -> ``MemoryIndex`` (``shards`` is irrelevant for
    it: the memory backend is one implicit shard).  Otherwise -> a
    ``ShardedIndex``; if ``data_dir`` is omitted a fresh temp directory is
    created and **the caller owns its cleanup** (this function never deletes
    a corpus it did not create as a side effect of ``close()``).
    """
    hint = int(n_hint)
    if hint < 0:
        raise _reject(IDX_E_SHARD, f"n_hint must be >= 0, got {hint}")
    limit = int(cache_limit)
    if hint <= limit:
        return MemoryIndex(cache_limit=limit)
    directory = (
        pathlib.Path(data_dir)
        if data_dir is not None
        else pathlib.Path(tempfile.mkdtemp(prefix="htm1_index_"))
    )
    return ShardedIndex(
        directory,
        shards=SHARD_COUNT_DEFAULT if shards is None else shards,
        cache_limit=limit,
    )


__all__ = [
    "SHARD_COUNT_DEFAULT",
    "CACHE_LIMIT_DEFAULT",
    "INDEX_VERSION",
    "IDX_E_CACHE_LIMIT",
    "IDX_E_SCHEMA",
    "IDX_E_SHARD",
    "IDX_E_BUSY",
    "IDX_E_CONFLICT",
    "ROW_FIELDS",
    "SHARD_STATES",
    "MANIFEST_E_FAILED",
    "MANIFEST_E_TIMEOUT",
    "MANIFEST_E_CORRUPT",
    "EMPTY_ROOT",
    "TOMBSTONE",
    "SCHEMA_DIR",
    "SCHEMAS",
    "AnchorIndexError",
    "IncrementalMMR",
    "MemoryIndex",
    "ShardedIndex",
    "open_index",
    "leaf_digest",
    "load_schema",
    "validator",
    "raw_validator",
    "validate_against",
]
