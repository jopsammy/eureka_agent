"""Content-addressed storage (CAS) for DJCT.

Object layout (06 §B.2 total): ``8-byte header || payload``.

* ``content_oid = sha256(payload)``      -- logical dedup key (global)
* ``oid         = sha256(header||payload)`` -- physical object key

Both keys are 256-bit (see :mod:`track_b.oid`).  Writes are atomic
(temp + fsync + rename); reads verify the physical hash and raise
``CUI-E-203`` on corruption.  Deletion only ever happens through
tombstone -> sweep in :mod:`track_b.retention`; user code cannot unlink.

Two backends are provided:

* :class:`DiskCAS`  -- real atomic file store (used by DJCT / tests)
* :class:`MemoryCAS` -- same interface in RAM (used to isolate tree/registry
  cost for the O(Delta) benchmark; no fsync noise)
"""

from __future__ import annotations

import datetime as _dt
import json
import os
import tempfile
import time
from typing import Any, Iterable

from cui_contract import CuiError
from track_b.oid import OID_PREFIX, content_oid, oid_of_stored, validate_oid

try:  # optional dependency; absence is an honest CUI-E-906, never a silent raw fallback
    import zstandard as _zstandard
except ImportError:  # pragma: no cover - exercised on machines without zstandard
    _zstandard = None

MAGIC = b"CUI"
FORMAT_VERSION = 1
HEADER_LEN = 8
CODECS = ("raw", "zstd-9", "zstd-19")
CODEC_LEVELS = {"raw": 0, "zstd-9": 9, "zstd-19": 19}
CODEC_BYTES = {"raw": 0, "zstd-9": 1, "zstd-19": 2}
BYTE_CODECS = {v: k for k, v in CODEC_BYTES.items()}

COMPRESSION_AVAILABLE = _zstandard is not None
ZSTANDARD_VERSION = getattr(_zstandard, "__version__", None) if _zstandard is not None else None


def _now_iso() -> str:
    return _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _header(codec: str) -> bytes:
    if codec not in CODECS:
        raise CuiError("CUI-E-108", f"unsupported codec: {codec}", field="codec")
    return MAGIC + bytes([FORMAT_VERSION, CODEC_BYTES[codec]]) + b"\x00\x00\x00"


def _split_header(stored: bytes) -> tuple[str, bytes]:
    if len(stored) < HEADER_LEN or stored[:3] != MAGIC:
        raise CuiError("CUI-E-203", "object header corrupt", field="oid")
    codec = BYTE_CODECS.get(stored[4], "raw")
    return codec, stored[HEADER_LEN:]


def codec_available(codec: str) -> bool:
    if codec not in CODECS:
        raise CuiError("CUI-E-108", f"unsupported codec: {codec}", field="codec")
    return codec == "raw" or COMPRESSION_AVAILABLE


def _require_codec(codec: str) -> None:
    if codec not in CODECS:
        raise CuiError("CUI-E-108", f"unsupported codec: {codec}", field="codec")
    if codec != "raw" and not COMPRESSION_AVAILABLE:
        raise CuiError(
            "CUI-E-906",
            "zstandard unavailable; cannot honor zstd codec",
            field="codec",
            details={"codec": codec, "available": [c for c in CODECS if codec_available(c)]},
        )


def _compress(payload: bytes, codec: str) -> bytes:
    _require_codec(codec)
    if codec == "raw":
        return payload
    assert _zstandard is not None
    return _zstandard.ZstdCompressor(level=CODEC_LEVELS[codec]).compress(payload)


def _decompress(blob: bytes, codec: str) -> bytes:
    if codec == "raw":
        return blob
    if not COMPRESSION_AVAILABLE:
        raise CuiError(
            "CUI-E-906",
            "zstandard unavailable; cannot decompress zstd object",
            field="codec",
            details={"codec": codec},
        )
    assert _zstandard is not None
    try:
        return _zstandard.ZstdDecompressor().decompress(blob)
    except Exception as exc:  # noqa: BLE001 - any decode failure means corruption
        raise CuiError("CUI-E-203", f"zstd decompression failed: {exc}", field="oid") from exc


def compression_status() -> dict[str, Any]:
    return {
        "available": bool(COMPRESSION_AVAILABLE),
        "zstandard_version": ZSTANDARD_VERSION,
        "codecs": [c for c in CODECS if codec_available(c)],
        "levels": {c: CODEC_LEVELS[c] for c in CODECS if codec_available(c)},
    }


def _atomic_write(path: str, data: bytes) -> None:
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _write_json(path: str, payload: Any) -> None:
    _atomic_write(path, json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8"))


def _read_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


class BaseCAS:
    dedup_hits = 0
    put_calls = 0

    def put(self, payload: bytes, codec: str = "raw") -> dict[str, Any]:
        raise NotImplementedError

    def get(self, oid: str) -> bytes:
        raise NotImplementedError

    def has(self, oid: str) -> bool:
        raise NotImplementedError

    def stat(self, oid: str) -> dict[str, Any]:
        raise NotImplementedError

    def tombstone(self, oid: str) -> None:
        raise NotImplementedError

    def lease(self, oid: str, ttl_ms: int) -> dict[str, Any]:
        raise NotImplementedError

    def lease_until(self, oid: str) -> float:
        return 0.0

    def all_oids(self) -> list[str]:
        raise NotImplementedError

    def tombstone_ts(self, oid: str) -> float:
        return 0.0

    def count_objects(self) -> int:
        return len(self.all_oids())

    def ref_hint(self, oid: str) -> int:
        return 0

    def object_for_content(self, content: str) -> str | None:
        raise NotImplementedError

    def stats(self) -> dict[str, Any]:
        calls = max(0, self.put_calls)
        return {
            "put_calls": calls,
            "dedup_hits": self.dedup_hits,
            "dedup_rate": (self.dedup_hits / calls) if calls else 0.0,
            "objects": self.count_objects(),
        }


class DiskCAS(BaseCAS):
    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)
        self.objects_dir = os.path.join(self.root, "objects")
        self.index_dir = os.path.join(self.root, "index")
        self.tombstone_dir = os.path.join(self.root, "tombstones")
        self.lease_dir = os.path.join(self.root, "leases")
        self.meta_dir = os.path.join(self.root, "meta")
        for directory in (
            self.objects_dir,
            self.index_dir,
            self.tombstone_dir,
            self.lease_dir,
            self.meta_dir,
        ):
            os.makedirs(directory, exist_ok=True)
        self.dedup_hits = 0
        self.put_calls = 0

    # -- paths ---------------------------------------------------------
    @staticmethod
    def _hex(oid: str) -> str:
        return validate_oid(oid)[len(OID_PREFIX) :]

    def _object_path(self, oid: str) -> str:
        hexpart = self._hex(oid)
        return os.path.join(self.objects_dir, hexpart[:2], hexpart + ".obj")

    def _index_path(self, content: str) -> str:
        hexpart = self._hex(content)
        return os.path.join(self.index_dir, hexpart + ".json")

    def _tombstone_path(self, oid: str) -> str:
        return os.path.join(self.tombstone_dir, self._hex(oid) + ".json")

    def _lease_path(self, oid: str) -> str:
        return os.path.join(self.lease_dir, self._hex(oid) + ".json")

    def _meta_path(self, oid: str) -> str:
        return os.path.join(self.meta_dir, self._hex(oid) + ".json")

    # -- write/read ----------------------------------------------------
    def put(self, payload: bytes, codec: str = "raw") -> dict[str, Any]:
        payload = bytes(payload)
        _require_codec(codec)
        self.put_calls += 1
        content = content_oid(payload)
        marker_path = self._index_path(content)
        if os.path.exists(marker_path):
            marker = _read_json(marker_path)
            self.dedup_hits += 1
            return {
                "oid": marker["oid"],
                "content_oid": content,
                "size_raw": int(marker["size_raw"]),
                "size_stored": int(marker["size_stored"]),
                "codec": marker["codec"],
                "requested_codec": codec,
                "dedup": True,
            }

        blob = _compress(payload, codec)
        stored = _header(codec) + blob
        oid = oid_of_stored(stored)
        object_path = self._object_path(oid)
        if not os.path.exists(object_path):
            _atomic_write(object_path, stored)
        meta = {
            "content_oid": content,
            "oid": oid,
            "size_raw": len(payload),
            "size_stored": len(stored),
            "codec": codec,
            "created_ts": _now_iso(),
        }
        _write_json(self._meta_path(oid), meta)
        _write_json(marker_path, meta)
        return {
            "oid": oid,
            "content_oid": content,
            "size_raw": len(payload),
            "size_stored": len(stored),
            "codec": codec,
            "requested_codec": codec,
            "dedup": False,
        }

    def get(self, oid: str) -> bytes:
        path = self._object_path(validate_oid(oid))
        if not os.path.exists(path):
            raise CuiError("CUI-E-202", "object missing", field="oid", details={"oid": oid})
        with open(path, "rb") as handle:
            stored = handle.read()
        if oid_of_stored(stored) != oid:
            raise CuiError("CUI-E-203", "object hash mismatch", field="oid", details={"oid": oid})
        codec, blob = _split_header(stored)
        payload = _decompress(blob, codec)
        meta_path = self._meta_path(oid)
        if os.path.exists(meta_path):
            meta = _read_json(meta_path)
            if content_oid(payload) != meta.get("content_oid"):
                raise CuiError(
                    "CUI-E-203",
                    "raw content hash mismatch after decompression",
                    field="oid",
                    details={"oid": oid},
                )
        return payload

    def has(self, oid: str) -> bool:
        try:
            return os.path.exists(self._object_path(oid))
        except CuiError:
            return False

    def stat(self, oid: str) -> dict[str, Any]:
        path = self._object_path(validate_oid(oid))
        if not os.path.exists(path):
            raise CuiError("CUI-E-202", "object missing", field="oid", details={"oid": oid})
        stored_size = int(os.stat(path).st_size)
        meta_path = self._meta_path(oid)
        meta = _read_json(meta_path) if os.path.exists(meta_path) else {}
        codec = str(meta.get("codec", "raw"))
        size_raw = int(meta.get("size_raw", stored_size - HEADER_LEN))
        return {
            "oid": oid,
            "content_oid": meta.get("content_oid"),
            "codec": codec,
            "size_stored": stored_size,
            "size_raw": size_raw,
            "compression_ratio": (float(size_raw) / stored_size) if stored_size else None,
            "path": path,
            "tombstoned": os.path.exists(self._tombstone_path(oid)),
        }

    def object_for_content(self, content: str) -> str | None:
        marker_path = self._index_path(content)
        if not os.path.exists(marker_path):
            return None
        return str(_read_json(marker_path)["oid"])

    def tombstone(self, oid: str) -> None:
        validate_oid(oid)
        _write_json(self._tombstone_path(oid), {"oid": oid, "ts": time.time()})

    def tombstoned(self, oid: str) -> bool:
        return os.path.exists(self._tombstone_path(oid))

    def tombstone_ts(self, oid: str) -> float:
        path = self._tombstone_path(oid)
        if not os.path.exists(path):
            return 0.0
        try:
            return float(_read_json(path).get("ts", 0.0))
        except (OSError, ValueError):
            return 0.0

    def lease(self, oid: str, ttl_ms: int) -> dict[str, Any]:
        validate_oid(oid)
        ttl = max(0, int(ttl_ms))
        expires_at = time.time() + ttl / 1000.0
        lease = {"oid": oid, "expires_at": expires_at, "ttl_ms": ttl}
        _write_json(self._lease_path(oid), lease)
        return lease

    def lease_until(self, oid: str) -> float:
        path = self._lease_path(oid)
        if not os.path.exists(path):
            return 0.0
        try:
            return float(_read_json(path).get("expires_at", 0.0))
        except (ValueError, OSError):
            return 0.0

    def untombstone(self, oid: str) -> None:
        try:
            os.unlink(self._tombstone_path(oid))
        except OSError:
            pass

    def sweep(self, oid: str) -> None:
        """Physical delete; only GC/retention may call this after grace."""
        validate_oid(oid)
        meta_path = self._meta_path(oid)
        content = None
        try:
            if os.path.exists(meta_path):
                content = _read_json(meta_path).get("content_oid")
            if content is None:
                with open(self._object_path(oid), "rb") as handle:
                    codec, blob = _split_header(handle.read())
                content = content_oid(_decompress(blob, codec))
            marker = self._index_path(str(content))
            if os.path.exists(marker):
                # Only remove the marker if it still points at this object.
                try:
                    if str(_read_json(marker).get("oid")) == oid:
                        os.unlink(marker)
                except (OSError, ValueError):
                    pass
        except (OSError, CuiError):
            pass
        try:
            os.unlink(self._object_path(oid))
        except OSError:
            pass
        try:
            os.unlink(meta_path)
        except OSError:
            pass
        self.untombstone(oid)

    def all_oids(self) -> list[str]:
        found: list[str] = []
        if not os.path.isdir(self.objects_dir):
            return found
        for sub in os.listdir(self.objects_dir):
            subdir = os.path.join(self.objects_dir, sub)
            if not os.path.isdir(subdir):
                continue
            for name in os.listdir(subdir):
                if not name.endswith(".obj"):
                    continue
                found.append(OID_PREFIX + name[: -len(".obj")])
        return sorted(found)


class MemoryCAS(BaseCAS):
    """Same contract as DiskCAS, but in RAM (benchmark isolation only)."""

    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.meta: dict[str, dict[str, Any]] = {}
        self.index: dict[str, str] = {}
        self.tombstones: dict[str, float] = {}
        self.leases: dict[str, float] = {}
        self.dedup_hits = 0
        self.put_calls = 0

    def put(self, payload: bytes, codec: str = "raw") -> dict[str, Any]:
        payload = bytes(payload)
        _require_codec(codec)
        self.put_calls += 1
        content = content_oid(payload)
        hit = self.index.get(content)
        if hit is not None:
            self.dedup_hits += 1
            stored = self.objects[hit]
            return {
                "oid": hit,
                "content_oid": content,
                "size_raw": len(payload),
                "size_stored": len(stored),
                "codec": self.meta.get(hit, {}).get("codec", "raw"),
                "requested_codec": codec,
                "dedup": True,
            }
        blob = _compress(payload, codec)
        stored = _header(codec) + blob
        oid = oid_of_stored(stored)
        self.objects[oid] = stored
        self.meta[oid] = {
            "oid": oid,
            "content_oid": content,
            "size_raw": len(payload),
            "size_stored": len(stored),
            "codec": codec,
        }
        self.index[content] = oid
        return {
            "oid": oid,
            "content_oid": content,
            "size_raw": len(payload),
            "size_stored": len(stored),
            "codec": codec,
            "requested_codec": codec,
            "dedup": False,
        }

    def get(self, oid: str) -> bytes:
        validate_oid(oid)
        stored = self.objects.get(oid)
        if stored is None:
            raise CuiError("CUI-E-202", "object missing", field="oid", details={"oid": oid})
        if oid_of_stored(stored) != oid:
            raise CuiError("CUI-E-203", "object hash mismatch", field="oid", details={"oid": oid})
        codec, blob = _split_header(stored)
        payload = _decompress(blob, codec)
        meta = self.meta.get(oid)
        if meta is not None and content_oid(payload) != meta.get("content_oid"):
            raise CuiError(
                "CUI-E-203",
                "raw content hash mismatch after decompression",
                field="oid",
                details={"oid": oid},
            )
        return payload

    def has(self, oid: str) -> bool:
        return oid in self.objects

    def stat(self, oid: str) -> dict[str, Any]:
        stored = self.objects.get(validate_oid(oid))
        if stored is None:
            raise CuiError("CUI-E-202", "object missing", field="oid", details={"oid": oid})
        meta = self.meta.get(oid, {})
        stored_size = len(stored)
        size_raw = int(meta.get("size_raw", stored_size - HEADER_LEN))
        return {
            "oid": oid,
            "content_oid": meta.get("content_oid"),
            "codec": meta.get("codec", "raw"),
            "size_stored": stored_size,
            "size_raw": size_raw,
            "compression_ratio": (float(size_raw) / stored_size) if stored_size else None,
            "tombstoned": oid in self.tombstones,
        }

    def object_for_content(self, content: str) -> str | None:
        return self.index.get(content)

    def tombstone(self, oid: str) -> None:
        self.tombstones[validate_oid(oid)] = time.time()

    def tombstoned(self, oid: str) -> bool:
        return oid in self.tombstones

    def tombstone_ts(self, oid: str) -> float:
        return float(self.tombstones.get(oid, 0.0))

    def lease(self, oid: str, ttl_ms: int) -> dict[str, Any]:
        validate_oid(oid)
        expires = time.time() + max(0, int(ttl_ms)) / 1000.0
        self.leases[oid] = expires
        return {"oid": oid, "expires_at": expires, "ttl_ms": int(ttl_ms)}

    def lease_until(self, oid: str) -> float:
        return self.leases.get(oid, 0.0)

    def sweep(self, oid: str) -> None:
        stored = self.objects.pop(validate_oid(oid), None)
        meta = self.meta.pop(oid, None)
        if stored is not None:
            if meta is not None:
                content = meta.get("content_oid")
            else:
                codec, blob = _split_header(stored)
                content = content_oid(_decompress(blob, codec))
            if content is not None and self.index.get(content) == oid:
                self.index.pop(content, None)
        self.tombstones.pop(oid, None)

    def all_oids(self) -> list[str]:
        return sorted(self.objects)


def open_cas(root: str | None = None) -> BaseCAS:
    if root is None:
        return MemoryCAS()
    return DiskCAS(root)


def verify_object(cas: BaseCAS, oid: str) -> bool:
    try:
        cas.get(oid)
        return True
    except CuiError as exc:
        if exc.code in ("CUI-E-202", "CUI-E-203"):
            return False
        raise


def iter_object_oids(cas: BaseCAS) -> Iterable[str]:
    return iter(cas.all_oids())
