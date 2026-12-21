"""Filesystem dual-key CAS (``CasPort``).

Layout under ``<root>``::

    objects/<first2>/<oid-hex>     immutable stored objects (header || payload)
    content/<content-oid-hex>      JSON index {"codec": "<oid-hex>"}
    tmp/                           staging for atomic renames
    tombstones/<oid-hex>           tombstone marker (monotonic ns)
    leases/<oid-hex>               lease expiry (monotonic ns)

Every immutable object is written to ``tmp/``, fsynced, renamed into place and
the directory is fsynced.  Existing objects are never overwritten: identical
bytes dedup, different bytes raise ``CUI-E-230``.  Nothing is written outside
``<root>``.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import dataclass
from typing import Iterator, Optional

from ...compression import CompressionService
from ...errors import CuiError
from ...hash import HashService, normalize_oid, oid_hex
from ..memory.cas import MAX_OBJECT_BYTES, pack_header, unpack_header
from .retirement import guard_open, guard_write

_FLAG_NODE = 0x01
_CODEC_ORDER = ("raw", "zstd-9", "zstd-19", "node")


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


def _fsync_dir(path: str) -> bool:
    if os.name == "nt":
        return False
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return False
    try:
        os.fsync(fd)
        return True
    except OSError:
        return False
    finally:
        os.close(fd)


class FsCas:
    def __init__(
        self,
        root: str,
        *,
        read_only: bool = False,
        compression: Optional[CompressionService] = None,
        hash_service: Optional[HashService] = None,
        clock: Optional[object] = None,
    ) -> None:
        self._root = os.path.realpath(os.path.abspath(root))
        self._objects = os.path.join(self._root, "objects")
        self._content = os.path.join(self._root, "content")
        self._tmp = os.path.join(self._root, "tmp")
        self._tombstones = os.path.join(self._root, "tombstones")
        self._leases = os.path.join(self._root, "leases")
        self._read_only = bool(read_only)
        self._compression = compression or CompressionService()
        self._hash = hash_service or HashService()
        self._clock = clock
        guard_open(self._read_only, "fs cas")
        if not self._read_only:
            for directory in (
                self._root,
                self._objects,
                self._content,
                self._tmp,
                self._tombstones,
                self._leases,
            ):
                os.makedirs(directory, exist_ok=True)

    # -- helpers -------------------------------------------------------
    def _now_ns(self) -> int:
        if self._clock is not None:
            return int(self._clock.monotonic_ns())
        return time.monotonic_ns()

    def _write_guard(self) -> None:
        if self._read_only:
            raise CuiError("CUI-E-400", "CAS opened read-only")
        guard_write(False, "fs cas")

    def _object_path(self, hex_oid: str) -> str:
        return os.path.join(self._objects, hex_oid[:2], hex_oid)

    def _content_path(self, hex_oid: str) -> str:
        return os.path.join(self._content, hex_oid)

    def _tombstone_path(self, hex_oid: str) -> str:
        return os.path.join(self._tombstones, hex_oid)

    def _lease_path(self, hex_oid: str) -> str:
        return os.path.join(self._leases, hex_oid)

    def _assert_under_root(self, path: str) -> None:
        resolved = os.path.realpath(path)
        root = self._root + os.sep
        if resolved != self._root and not resolved.startswith(root):
            raise CuiError("CUI-E-101", "path escapes the CAS root")

    def _read_immutable(self, path: str) -> bytes:
        try:
            with open(path, "rb") as handle:
                return handle.read()
        except FileNotFoundError as exc:
            raise CuiError("CUI-E-202", f"cas miss: {path}") from exc
        except OSError as exc:
            raise CuiError("CUI-E-200", f"CAS read failed: {exc}") from exc

    def _atomic_write_immutable(self, path: str, data: bytes) -> bool:
        """Write ``data`` to ``path`` unless it exists.  Return True if created."""

        self._assert_under_root(path)
        if os.path.exists(path):
            if self._read_immutable(path) == data:
                return False
            raise CuiError("CUI-E-230", "immutable overwrite of existing object")
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        temp = os.path.join(self._tmp, uuid.uuid4().hex)
        try:
            with open(temp, "xb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            if os.path.exists(path):
                if self._read_immutable(path) == data:
                    return False
                raise CuiError("CUI-E-230", "immutable overwrite of existing object")
            os.replace(temp, path)
            _fsync_dir(directory)
            return True
        except CuiError:
            raise
        except OSError as exc:
            raise CuiError("CUI-E-205", f"atomic rename failed: {exc}") from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass

    def _atomic_write_replace(self, path: str, data: bytes) -> None:
        self._assert_under_root(path)
        directory = os.path.dirname(path)
        os.makedirs(directory, exist_ok=True)
        temp = os.path.join(self._tmp, uuid.uuid4().hex)
        try:
            with open(temp, "xb") as handle:
                handle.write(data)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, path)
            _fsync_dir(directory)
        except OSError as exc:
            raise CuiError("CUI-E-205", f"atomic rename failed: {exc}") from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass

    def _read_content_map(self, hex_content: str) -> dict[str, str]:
        path = self._content_path(hex_content)
        if not os.path.exists(path):
            return {}
        try:
            raw = self._read_immutable(path)
            mapping = json.loads(raw.decode("utf-8"))
        except CuiError:
            raise
        except Exception as exc:
            raise CuiError("CUI-E-203", f"corrupt content index: {exc}") from exc
        if not isinstance(mapping, dict):
            raise CuiError("CUI-E-203", "corrupt content index (not an object)")
        return {str(key): str(value) for key, value in mapping.items()}

    def _write_content_map(self, hex_content: str, mapping: dict[str, str]) -> None:
        body = json.dumps(mapping, sort_keys=True, separators=(",", ":")).encode("utf-8")
        self._atomic_write_replace(self._content_path(hex_content), body)

    def _is_tombstoned(self, hex_oid: str) -> bool:
        return os.path.exists(self._tombstone_path(hex_oid))

    def _live_object(self, hex_oid: str) -> bool:
        return os.path.isfile(self._object_path(hex_oid)) and not self._is_tombstoned(hex_oid)

    # -- CasPort -------------------------------------------------------
    def put(self, data: bytes, *, codec: str = "raw") -> CasPut:
        self._write_guard()
        raw = bytes(data)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "blob exceeds MAX_OBJECT_BYTES")
        if codec not in ("raw", "zstd-9", "zstd-19"):
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}")
        content_oid = self._hash.content_oid(raw)
        hex_content = oid_hex(content_oid)
        mapping = self._read_content_map(hex_content)
        indexed = mapping.get(codec)
        if indexed is not None and self._live_object(indexed):
            return CasPut(
                "sha256:" + indexed,
                content_oid,
                os.path.getsize(self._object_path(indexed)),
                True,
            )

        payload = self._compression.compress(raw, codec)
        stored = pack_header(codec) + payload
        object_oid = self._hash.object_oid(stored)
        hex_object = oid_hex(object_oid)
        created = self._atomic_write_immutable(self._object_path(hex_object), stored)
        mapping[codec] = hex_object
        self._write_content_map(hex_content, mapping)
        return CasPut(object_oid, content_oid, len(stored), not created)

    def put_node(self, oid: str, canonical_bytes: bytes) -> CasPut:
        self._write_guard()
        raw = bytes(canonical_bytes)
        if len(raw) > MAX_OBJECT_BYTES:
            raise CuiError("CUI-E-204", "node exceeds MAX_OBJECT_BYTES")
        key_oid = normalize_oid(oid)
        hex_key = oid_hex(key_oid)
        content_oid = self._hash.content_oid(raw)
        path = self._object_path(hex_key)
        if os.path.exists(path):
            stored = self._read_immutable(path)
            codec, _flags, payload = unpack_header(stored)
            existing = self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES)
            if existing != raw:
                raise CuiError("CUI-E-230", "same node oid with different bytes")
            return CasPut(key_oid, content_oid, len(stored), True)
        stored = pack_header("raw", flags=_FLAG_NODE) + raw
        created = self._atomic_write_immutable(path, stored)
        hex_content = oid_hex(content_oid)
        mapping = self._read_content_map(hex_content)
        mapping["node"] = hex_key
        self._write_content_map(hex_content, mapping)
        return CasPut(key_oid, content_oid, len(stored), not created)

    def get(self, oid: str) -> bytes:
        hex_key = oid_hex(oid)
        stored = self._read_immutable(self._object_path(hex_key))
        codec, flags, payload = unpack_header(stored)
        if not flags & _FLAG_NODE:
            if self._hash.sha256_hex(stored) != hex_key:
                raise CuiError("CUI-E-203", "object_oid does not match stored bytes")
        raw = self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES)
        hex_content = self._hash.sha256_hex(raw)
        if hex_content == hex_key:
            return raw  # root node: oid = sha256(canonical bytes)
        mapping = self._read_content_map(hex_content)
        if hex_key not in mapping.values():
            raise CuiError("CUI-E-203", "content_oid does not match decompressed bytes")
        return raw

    def stat(self, oid: str) -> CasStat:
        hex_key = oid_hex(oid)
        stored = self._read_immutable(self._object_path(hex_key))
        codec, _flags, payload = unpack_header(stored)
        raw = self._compression.decompress(payload, codec, max_out_bytes=MAX_OBJECT_BYTES)
        return CasStat(
            oid=normalize_oid(oid),
            content_oid=self._hash.content_oid(raw),
            size_stored=len(stored),
            codec=codec,
            tombstoned=self._is_tombstoned(hex_key),
        )

    def tombstone(self, oid: str) -> None:
        self._write_guard()
        hex_key = oid_hex(oid)
        if not os.path.isfile(self._object_path(hex_key)):
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        self._atomic_write_replace(self._tombstone_path(hex_key), str(self._now_ns()).encode("ascii"))

    def sweep(self, oid: str) -> None:
        self._write_guard()
        hex_key = oid_hex(oid)
        path = self._object_path(hex_key)
        if not os.path.exists(path):
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        if not self._is_tombstoned(hex_key):
            raise CuiError("CUI-E-226", "refusing to sweep a live object")
        lease_path = self._lease_path(hex_key)
        if os.path.exists(lease_path):
            try:
                until = int(self._read_immutable(lease_path).decode("ascii"))
            except (ValueError, UnicodeDecodeError) as exc:
                raise CuiError("CUI-E-203", "corrupt lease marker") from exc
            if until > self._now_ns():
                raise CuiError("CUI-E-508", "object is under an active lease; GC paused")
        directory = os.path.dirname(path)
        try:
            os.unlink(path)
            _fsync_dir(directory)
        except OSError as exc:
            raise CuiError("CUI-E-200", f"failed to sweep object: {exc}") from exc
        # Remove the oid from every content index that references it.
        for name in os.listdir(self._content) if os.path.isdir(self._content) else []:
            if len(name) != 64:
                continue
            mapping = self._read_content_map(name)
            changed = False
            for codec, value in list(mapping.items()):
                if value == hex_key:
                    del mapping[codec]
                    changed = True
            if changed:
                if mapping:
                    self._write_content_map(name, mapping)
                else:
                    try:
                        os.unlink(self._content_path(name))
                    except OSError:
                        pass
        for marker in (self._tombstone_path(hex_key), self._lease_path(hex_key)):
            if os.path.exists(marker):
                try:
                    os.unlink(marker)
                except OSError:
                    pass

    def lease(self, oid: str, ttl_ms: int) -> Lease:
        self._write_guard()
        if not isinstance(ttl_ms, int) or ttl_ms < 0:
            raise CuiError("CUI-E-100", "ttl_ms must be a non-negative integer")
        hex_key = oid_hex(oid)
        if not os.path.isfile(self._object_path(hex_key)):
            raise CuiError("CUI-E-202", f"cas miss: {oid}")
        until = self._now_ns() + ttl_ms * 1_000_000
        self._atomic_write_replace(self._lease_path(hex_key), str(until).encode("ascii"))
        return Lease(normalize_oid(oid), until)

    def all_oids(self) -> Iterator[str]:
        if not os.path.isdir(self._objects):
            return
        found = []
        for first in os.listdir(self._objects):
            bucket = os.path.join(self._objects, first)
            if not os.path.isdir(bucket):
                continue
            for name in os.listdir(bucket):
                if len(name) == 64 and os.path.isfile(os.path.join(bucket, name)):
                    found.append(name)
        for name in sorted(found):
            yield "sha256:" + name

    def object_for_content(self, content_oid: str) -> Optional[str]:
        try:
            hex_content = oid_hex(content_oid)
        except CuiError:
            return None
        mapping = self._read_content_map(hex_content)
        for codec in _CODEC_ORDER:
            value = mapping.get(codec)
            if value is not None and self._live_object(value):
                return "sha256:" + value
        return None
