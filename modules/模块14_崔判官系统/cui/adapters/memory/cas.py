"""In-memory dual-key CAS (``CasPort``).

Object layout (11 §5.7)::

    header  := b"CUI" || format(u8=1) || codec(u8) || flags(u8) || reserved(u16=0)
    stored  := header || payload
    content_oid = "sha256:" || sha256(raw payload)     # logical dedup key
    object_oid  = "sha256:" || sha256(stored)          # physical object key

``flags`` bit 0 marks a tree node.  Node oids are supplied by the root layer:
root nodes use ``sha256(canonical_bytes)`` while HAMT/shard nodes use their
domain-separated ``H_*`` hash.  A CAS may not know the node schema, so it
trusts the supplied oid and only enforces immutability; ``content_oid`` is
always recomputed from the canonical bytes and checked on every read.
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Iterator, Optional

from ...compression import CompressionService
from ...errors import CuiError
from ...hash import HashService, normalize_oid

MAX_OBJECT_BYTES = 2 * 1024 * 1024 * 1024
_MAGIC = b"CUI"
_FORMAT = 1
_FLAG_NODE = 0x01
_CODEC_ORDER = ("raw", "zstd-9", "zstd-19")


@dataclass(frozen=True)
class CasPut:
    oid: str
    content_oid: str
    size_stored: int
    dedup: bool = False


@dataclass(frozen=True)
class CasStat:
    oid: str
    content_oid: str
    size_stored: int
    codec: str = "raw"
    tombstoned: bool = False


@dataclass(frozen=True)
class Lease:
    oid: str
    lease_until_ns: int


@dataclass
class _Record:
    oid: str
    content_oid: str
    object_oid: str
    stored: bytes
    raw: bytes
    codec: str
    is_node: bool = False
    tombstoned: bool = False
    tombstone_ns: int = 0
    lease_until_ns: int = 0


def pack_header(codec: str, *, flags: int = 0) -> bytes:
    return _MAGIC + bytes([_FORMAT, CompressionService.codec_id(codec), flags]) + b"\x00\x00"


def unpack_header(stored: bytes) -> tuple[str, int, bytes]:
    if len(stored) < 8:
        raise CuiError("CUI-E-203", "stored object shorter than the 8-byte header")
    if stored[:3] != _MAGIC or stored[3] != _FORMAT:
        raise CuiError("CUI-E-203", "invalid CAS header magic/format")
    if stored[6:8] != b"\x00\x00":
        raise CuiError("CUI-E-203", "non-zero CAS reserved field")
    codec = CompressionService.codec_name(stored[4])
    return codec, stored[5], stored[8:]


class MemoryCas:
    """Deterministic in-memory CAS used by tests and short-lived runtimes."""

    def __init__(
        self,
        *,
        compression: Optional[CompressionService] = None,
        hash_service: Optional[HashService] = None,
        clock: Optional[object] = None,
    ) -> None:
        self._compression = compression or CompressionService()
        self._hash = hash_service or HashService()
        self._clock = clock
        self._objects: dict[str, _Record] = {}
        self._content: dict[str, dict[str, str]] = {}
        self._read_only = False

    # -- lifecycle -----------------------------------------------------
    def open(self, root: str = "memory", *, read_only: bool = False) -> None:
        self._read_only = bool(read_only)

    # -- helpers -------------------------------------------------------
    def _now_ns(self) -> int:
        if self._clock is not None:
            return int(self._clock.monotonic_ns())
        return time.monotonic_ns()

    def _write_guard(self) -> None:
        if self._read_only:
            raise CuiError("CUI-E-400", "CAS opened read-only")

    def _index(self, content_oid: str, codec: str, oid: str) -> None:
        self._content.setdefault(content_oid, {})[codec] = oid

    def _unindex(self, oid: str) -> None:
        for content_oid, mapping in list(self._content.items()):
            for codec, value in list(mapping.items()):
                if value == oid:
                    del mapping[codec]
            if not mapping:
                del self._content[content_oid]

    # -- CasPort -------------------------------------------------------
    def put(self, data: bytes, *, codec: str = "raw") -> CasPut:
        self._write_guard()
        raw = bytes(data)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "blob exceeds MAX_OBJECT_BYTES")
        if codec not in ("raw", "zstd-9", "zstd-19"):
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}")
        payload = self._compression.compress(raw, codec)
        content_oid = self._hash.content_oid(raw)

        indexed = self._content.get(content_oid, {}).get(codec)
        if indexed is not None:
            record = self._objects.get(indexed)
            if record is not None and not record.is_node and not record.tombstoned:
                return CasPut(record.oid, content_oid, len(record.stored), True)

        stored = pack_header(codec) + payload
        object_oid = self._hash.object_oid(stored)
        existing = self._objects.get(object_oid)
        if existing is not None:
            if existing.stored != stored:
                raise CuiError("CUI-E-230", "immutable overwrite of existing object oid")
            self._index(content_oid, codec, object_oid)
            return CasPut(object_oid, content_oid, len(stored), True)

        record = _Record(
            oid=object_oid,
            content_oid=content_oid,
            object_oid=object_oid,
            stored=stored,
            raw=raw,
            codec=codec,
        )
        self._objects[object_oid] = record
        self._index(content_oid, codec, object_oid)
        return CasPut(object_oid, content_oid, len(stored), False)

    def put_node(self, oid: str, canonical_bytes: bytes) -> CasPut:
        self._write_guard()
        raw = bytes(canonical_bytes)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "node exceeds MAX_OBJECT_BYTES")
        key = normalize_oid(oid)
        existing = self._objects.get(key)
        if existing is not None:
            if existing.raw != raw:
                raise CuiError("CUI-E-230", "same node oid with different bytes")
            return CasPut(key, existing.content_oid, len(existing.stored), True)
        content_oid = self._hash.content_oid(raw)
        stored = pack_header("raw", flags=_FLAG_NODE) + raw
        object_oid = self._hash.object_oid(stored)
        other = self._objects.get(object_oid)
        if other is not None and other.stored != stored:
            raise CuiError("CUI-E-230", "immutable overwrite of existing object oid")
        record = _Record(
            oid=key,
            content_oid=content_oid,
            object_oid=object_oid,
            stored=stored,
            raw=raw,
            codec="raw",
            is_node=True,
        )
        self._objects[key] = record
        self._index(content_oid, "node", key)
        return CasPut(key, content_oid, len(stored), False)

    def get(self, oid: str) -> bytes:
        record = self._objects.get(normalize_oid(oid))
        if record is None:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        codec, flags, payload = unpack_header(record.stored)
        if self._hash.object_oid(record.stored) != record.object_oid:
            raise CuiError("CUI-E-203", "object_oid does not match stored bytes")
        raw = self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES)
        if self._hash.content_oid(raw) != record.content_oid:
            raise CuiError("CUI-E-203", "content_oid does not match decompressed bytes")
        return raw

    def stat(self, oid: str) -> CasStat:
        record = self._objects.get(normalize_oid(oid))
        if record is None:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        return CasStat(
            oid=record.oid,
            content_oid=record.content_oid,
            size_stored=len(record.stored),
            codec=record.codec,
            tombstoned=record.tombstoned,
        )

    def tombstone(self, oid: str) -> None:
        self._write_guard()
        record = self._objects.get(normalize_oid(oid))
        if record is None:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        record.tombstoned = True
        record.tombstone_ns = self._now_ns()

    def sweep(self, oid: str) -> None:
        self._write_guard()
        key = normalize_oid(oid)
        record = self._objects.get(key)
        if record is None:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        if not record.tombstoned:
            raise CuiError("CUI-E-226", "refusing to sweep a live object")
        if record.lease_until_ns > self._now_ns():
            raise CuiError("CUI-E-508", "object is under an active lease; GC paused")
        del self._objects[key]
        self._unindex(key)

    def lease(self, oid: str, ttl_ms: int) -> Lease:
        self._write_guard()
        if not isinstance(ttl_ms, int) or ttl_ms < 0:
            raise CuiError("CUI-E-100", "ttl_ms must be a non-negative integer")
        record = self._objects.get(normalize_oid(oid))
        if record is None:
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        record.lease_until_ns = self._now_ns() + ttl_ms * 1_000_000
        return Lease(record.oid, record.lease_until_ns)

    def all_oids(self) -> Iterator[str]:
        for oid in sorted(self._objects):
            yield oid

    def object_for_content(self, content_oid: str) -> Optional[str]:
        mapping = self._content.get(normalize_oid(content_oid))
        if not mapping:
            return None
        for codec in (*_CODEC_ORDER, "node"):
            oid = mapping.get(codec)
            if oid is not None:
                record = self._objects.get(oid)
                if record is not None and not record.tombstoned:
                    return oid
        return None
