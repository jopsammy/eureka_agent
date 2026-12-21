"""Canonical root node types (11 §4.1, §4.2, §5.3)."""

from __future__ import annotations

import re
from collections.abc import Mapping as _ABCMapping
from dataclasses import dataclass
from typing import Any, Iterable, Mapping

from .. import cbor
from ..constants import (
    BUCKET_MAX,
    MAX_DEPTH,
    ROOT_STRUCT_VERSION,
    ROOT_VERSION,
    SERIALIZATION_VERSION,
    SHARD_COUNT_FIXED,
    SHARD_MERKLE_DEPTH,
    SHARD_SCHEME_VERSION,
    SHARD_STRUCT_VERSION,
    SHARD_TREE_FORMAT_VERSION,
)
from ..errors import CuiError
from . import hashes
from .normalize import path_normalize

_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_U8 = 0xFF
_U16 = 0xFFFF
_U32 = 0xFFFFFFFF
_U64 = 0xFFFFFFFFFFFFFFFF

# WP-09 §3.4: v2 roots carry a ShardVector (256 leaves in one node) instead of
# a shardnode tree.  Kept local so public geometry constants stay untouched.
SHARD_TREE_FORMAT_VERSION_VECTOR = 2
# WP-09 §3.6: v3 vectors also carry the shard descriptors, removing ShardRoot
# nodes entirely (the HAMT roots are reachable straight from the vector).
SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS = 3
# WP-09 §3.8: v4 batches all newly written tree nodes into content-addressed
# packs; the root lists the pack oids (the vector lives inside a pack).
SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED = 4
# WP-09 §3.5: compact shards (>=2 entries) skip the depth-0 internal node; the
# HAMT root therefore lives at depth 1 and the ShardRoot records version 2.
SHARD_STRUCT_VERSION_COMPACT = 2


def _strip_oid(value: str) -> str:
    return value[7:] if value.startswith("sha256:") else value


def hex64(value: object, field: str = "oid") -> str:
    if not isinstance(value, str):
        raise CuiError("CUI-E-109", f"{field} must be a hex string", field=field)
    text = _strip_oid(value).lower()
    if not _HEX64.match(text):
        raise CuiError("CUI-E-109", f"{field} must be 64 lowercase hex characters", field=field)
    return text


def bytes32(value: object, field: str = "oid") -> bytes:
    if isinstance(value, (bytes, bytearray, memoryview)):
        raw = bytes(value)
        if len(raw) != 32:
            raise CuiError("CUI-E-109", f"{field} must be 32 bytes", field=field)
        return raw
    return bytes.fromhex(hex64(value, field))


def _no_float(value: object, where: str = "") -> None:
    if isinstance(value, float):
        raise CuiError("CUI-E-222", f"float is forbidden at {where or 'value'}")
    # ``collections.abc.Mapping`` keeps the exact semantics but skips the
    # ``typing`` ``__instancecheck__`` overhead (hot in ``normalize_entry``).
    if isinstance(value, _ABCMapping):
        for key, item in value.items():
            _no_float(item, f"{where}.{key}" if where else str(key))
    elif isinstance(value, (list, tuple)):
        for index, item in enumerate(value):
            _no_float(item, f"{where}[{index}]")


def _uint(value: object, field: str, low: int = 0, high: int = _U64) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise CuiError("CUI-E-220", f"{field} must be an integer", field=field)
    if value < low or value > high:
        raise CuiError("CUI-E-220", f"{field} out of range", field=field)
    return value


def _decode_raw(data: object) -> dict[str, Any]:
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise CuiError("CUI-E-220", "node bytes must be bytes")
    try:
        obj = cbor.loads(bytes(data))
    except CuiError:
        raise
    except Exception as exc:
        raise CuiError("CUI-E-220", f"node decode failed: {exc}") from exc
    if not isinstance(obj, dict):
        raise CuiError("CUI-E-220", "node must decode to a map")
    _no_float(obj)
    return obj


def _check_common(
    obj: Mapping[str, Any],
    type_name: str,
    allowed: Iterable[str],
    required: Iterable[str],
) -> None:
    allowed_set = set(allowed)
    missing = set(required) - set(obj)
    if missing:
        raise CuiError(
            "CUI-E-108",
            "node is missing required fields",
            details={"fields": sorted(missing)},
        )
    unknown = set(obj) - allowed_set
    if unknown:
        raise CuiError(
            "CUI-E-221",
            "node contains unknown fields",
            details={"fields": sorted(unknown)},
        )
    if obj.get("t") != type_name:
        raise CuiError("CUI-E-220", f"expected node type {type_name}")
    if obj.get("v") != ROOT_VERSION:
        raise CuiError("CUI-E-218", "unsupported node version", details={"v": obj.get("v")})
    version = obj.get("root_struct_version")
    if not isinstance(version, int) or isinstance(version, bool) or version != ROOT_STRUCT_VERSION:
        raise CuiError(
            "CUI-E-218",
            "unsupported root_struct_version",
            details={"root_struct_version": version},
        )


def _check_serialization(version: object) -> int:
    if not isinstance(version, int) or isinstance(version, bool) or version != SERIALIZATION_VERSION:
        raise CuiError(
            "CUI-E-219",
            "unsupported serialization_version",
            details={"serialization_version": version},
        )
    return version


# ---------------------------------------------------------------------------
# WP-09 follow-up: direct canonical-map encoding.
#
# ``cbor.dumps(node.to_map())`` re-encodes every field through the generic
# ``_encode`` dispatcher (dict build + type checks + per-value recursion).
# The node writers already know their exact field set and (for leaves/buckets)
# already hold the encoded entry bytes, so the canonical map can be assembled
# from pre-encoded value bytes with the same ``(len, bytes)`` key ordering.
# Output is byte-identical; ``landing/.../leaves/L1/canonical_parity.py`` pins
# that for random instances of every node type.
# ---------------------------------------------------------------------------

_UINT_HEADS = tuple(cbor._head(0, value) for value in range(256))
_BYTES_32_HEAD = cbor._head(2, 32)


def _int_bytes(value: int) -> bytes:
    if value >= 0:
        return _UINT_HEADS[value] if value < 256 else cbor._head(0, value)
    return cbor._head(1, -1 - value)


def _bytes_value(raw: bytes) -> bytes:
    return cbor._head(2, len(raw)) + raw


def _text_value(text: str) -> bytes:
    raw = text.encode("utf-8")
    return cbor._head(3, len(raw)) + raw


def _hash_list(values: Iterable[bytes]) -> bytes:
    items = list(values)
    # ``head + item1 + head + item2 ...`` in one C-level join (no per-item
    # temporary allocation for the head).
    return cbor._head(4, len(items)) + (
        _BYTES_32_HEAD + _BYTES_32_HEAD.join(items) if items else b""
    )


def _canonical_map(fields: Iterable[tuple[str, bytes]]) -> bytes:
    """Byte-identical to ``cbor.dumps(dict(fields))`` for pre-encoded values."""

    encoded: list[tuple[bytes, bytes]] = []
    for name, value_bytes in fields:
        raw = name.encode("utf-8")
        encoded.append((cbor._head(3, len(raw)) + raw, value_bytes))
    encoded.sort(key=lambda item: (len(item[0]), item[0]))
    out = bytearray(cbor._head(5, len(encoded)))
    for key_bytes, value_bytes in encoded:
        out += key_bytes
        out += value_bytes
    return bytes(out)


_V_BYTES = _text_value(ROOT_VERSION)
_ROOT_STRUCT_BYTES = _int_bytes(ROOT_STRUCT_VERSION)


def _key(name: str) -> bytes:
    raw = name.encode("utf-8")
    return cbor._head(3, len(raw)) + raw


# Pre-encoded canonical map keys (ascending ``(len, bytes)`` order per node
# type).  ``_canonical_map`` stays the generic (self-sorting) form; the two hot
# node types are laid out in their verified order and pinned by the parity
# harness.
_K_T = _key("t")
_K_V = _key("v")
_K_PATH = _key("path")
_K_ENTRY = _key("entry")
_K_DEPTH = _key("depth")
_K_BITMAP = _key("bitmap")
_K_CHILDREN = _key("children")
_K_SUBTREE_BYTES = _key("subtree_bytes")
_K_SUBTREE_COUNT = _key("subtree_count")
_K_ROOT_STRUCT_VERSION = _key("root_struct_version")
_TYPE_BYTES = {
    "leaf": _text_value("leaf"),
    "internal": _text_value("internal"),
    "bucket": _text_value("bucket"),
    "shard": _text_value("shard"),
    "shardvector": _text_value("shardvector"),
}


_ENTRY_FIELDS = {
    "kind",
    "mode",
    "content_oid",
    "object_oid",
    "size",
    "target",
    "chunk_oids",
    "chunk_size",
    "dir_oid",
}
_ENTRY_ALLOWED = {
    "file": {"kind", "mode", "content_oid", "object_oid", "size"},
    "symlink": {"kind", "mode", "target"},
    "dir": {"kind", "mode", "dir_oid"},
    "chunked": {
        "kind",
        "mode",
        "content_oid",
        "object_oid",
        "size",
        "chunk_oids",
        "chunk_size",
    },
}
_ENTRY_REQUIRED = {
    "file": {"kind", "content_oid", "object_oid", "size"},
    "symlink": {"kind", "target"},
    "dir": {"kind", "dir_oid"},
    "chunked": {"kind", "content_oid", "object_oid", "size", "chunk_oids"},
}
_DEFAULT_MODE = {"file": 0o644, "symlink": 0o777, "dir": 0o755, "chunked": 0o644}
_DEFAULT_CHUNK_SIZE = 1_048_576


def normalize_entry(entry: Mapping[str, Any]) -> dict[str, Any]:
    if not isinstance(entry, _ABCMapping):
        raise CuiError("CUI-E-220", "entry must be a map", field="entry")
    _no_float(entry, "entry")

    kind = entry.get("kind")
    if kind not in _ENTRY_ALLOWED:
        raise CuiError("CUI-E-100", f"invalid entry kind: {kind!r}", field="kind")
    missing = _ENTRY_REQUIRED[kind] - set(entry)
    if missing:
        raise CuiError(
            "CUI-E-108",
            "entry is missing required fields",
            field="entry",
            details={"fields": sorted(missing)},
        )
    unknown = set(entry) - _ENTRY_ALLOWED[kind]
    if unknown:
        raise CuiError(
            "CUI-E-221",
            "entry contains unknown fields",
            field="entry",
            details={"fields": sorted(unknown)},
        )

    out: dict[str, Any] = {"kind": kind}
    out["mode"] = _uint(entry.get("mode", _DEFAULT_MODE[kind]), "mode", 0, _U32)

    if kind in ("file", "chunked"):
        out["content_oid"] = hex64(entry["content_oid"], "content_oid")
        out["object_oid"] = hex64(entry["object_oid"], "object_oid")
        out["size"] = _uint(entry["size"], "size", 0, _U64)
    if kind == "symlink":
        target = entry["target"]
        if not isinstance(target, str):
            raise CuiError("CUI-E-220", "symlink target must be a string", field="target")
        out["target"] = target
    if kind == "dir":
        out["dir_oid"] = hex64(entry["dir_oid"], "dir_oid")
    if kind == "chunked":
        chunk_oids = entry["chunk_oids"]
        if not isinstance(chunk_oids, (list, tuple)):
            raise CuiError("CUI-E-220", "chunk_oids must be a list", field="chunk_oids")
        out["chunk_oids"] = [hex64(item, "chunk_oids") for item in chunk_oids]
        out["chunk_size"] = _uint(
            entry.get("chunk_size", _DEFAULT_CHUNK_SIZE), "chunk_size", 0, _U64
        )
    return out


def entry_bytes(entry: Mapping[str, Any]) -> bytes:
    return cbor.dumps(normalize_entry(entry))


def entry_size(entry: Mapping[str, Any]) -> int:
    size = entry.get("size")
    return int(size) if isinstance(size, int) and not isinstance(size, bool) else 0


def _entry_refs(entry: Mapping[str, Any]) -> list[tuple[str, str]]:
    refs: list[tuple[str, str]] = []
    object_oid = entry.get("object_oid")
    if object_oid:
        refs.append((hex64(object_oid, "object_oid"), "blob"))
    for chunk in entry.get("chunk_oids") or ():
        refs.append((hex64(chunk, "chunk_oids"), "blob"))
    dir_oid = entry.get("dir_oid")
    if dir_oid:
        refs.append((hex64(dir_oid, "dir_oid"), "auto"))
    return refs


def _leaf_canonical_bytes(path_bytes: bytes, entry_bytes: bytes) -> bytes:
    # map(5) in canonical key order: t, v, path, entry, root_struct_version.
    out = bytearray(b"\xa5")
    out += _K_T
    out += _TYPE_BYTES["leaf"]
    out += _K_V
    out += _V_BYTES
    out += _K_PATH
    out += cbor._head(3, len(path_bytes))
    out += path_bytes
    out += _K_ENTRY
    out += entry_bytes
    out += _K_ROOT_STRUCT_VERSION
    out += _ROOT_STRUCT_BYTES
    return bytes(out)


def _cache_leaf(node: "Leaf", entry_bytes: bytes) -> None:
    path_bytes = node.path.encode("utf-8")
    object.__setattr__(node, "_path_bytes", path_bytes)
    object.__setattr__(node, "_entry_bytes", entry_bytes)
    object.__setattr__(
        node, "_canonical_bytes", _leaf_canonical_bytes(path_bytes, entry_bytes)
    )
    object.__setattr__(node, "_hash", hashes.h_leaf(path_bytes, entry_bytes))


def _internal_canonical_bytes(
    depth: int,
    bitmap: int,
    children: tuple[bytes, ...],
    subtree_count: int,
    subtree_bytes: int,
) -> bytes:
    # map(8) in canonical key order: t, v, depth, bitmap, children,
    # subtree_bytes, subtree_count, root_struct_version.
    out = bytearray(b"\xa8")
    out += _K_T
    out += _TYPE_BYTES["internal"]
    out += _K_V
    out += _V_BYTES
    out += _K_DEPTH
    out += _int_bytes(depth)
    out += _K_BITMAP
    out += _int_bytes(bitmap)
    out += _K_CHILDREN
    out += _hash_list(children)
    out += _K_SUBTREE_BYTES
    out += _int_bytes(subtree_bytes)
    out += _K_SUBTREE_COUNT
    out += _int_bytes(subtree_count)
    out += _K_ROOT_STRUCT_VERSION
    out += _ROOT_STRUCT_BYTES
    return bytes(out)


def _cache_internal(node: "Internal") -> None:
    object.__setattr__(
        node,
        "_canonical_bytes",
        _internal_canonical_bytes(
            node.depth,
            node.bitmap,
            node.children,
            node.subtree_count,
            node.subtree_bytes,
        ),
    )
    object.__setattr__(
        node,
        "_hash",
        hashes.h_internal(
            node.depth,
            node.bitmap,
            node.children,
            node.subtree_count,
            node.subtree_bytes,
        ),
    )


def _shard_vector_canonical(
    leaves: tuple[bytes, ...],
    descriptors: tuple[tuple[int, bytes, int, int, int], ...],
) -> bytes:
    fields: list[tuple[str, bytes]] = [
        ("t", _TYPE_BYTES["shardvector"]),
        ("v", _V_BYTES),
        ("leaves", _hash_list(leaves)),
        ("root_struct_version", _ROOT_STRUCT_BYTES),
    ]
    if descriptors:
        encoded = b"".join(
            cbor._head(4, 5)
            + _int_bytes(key)
            + _bytes_value(root_hash)
            + _int_bytes(count)
            + _int_bytes(size)
            + _int_bytes(version)
            for key, root_hash, count, size, version in descriptors
        )
        fields.append(("descriptors", cbor._head(4, len(descriptors)) + encoded))
    return _canonical_map(fields)


def _cache_shard_vector(node: "ShardVector") -> None:
    canonical = _shard_vector_canonical(node.leaves, node.descriptors)
    object.__setattr__(node, "_canonical_bytes", canonical)
    object.__setattr__(node, "_hash", hashes.sha256(canonical))


@dataclass(frozen=True)
class Leaf:
    path: str
    entry: Mapping[str, Any]
    TYPE = "leaf"

    def __post_init__(self) -> None:
        normalized = path_normalize(self.path)
        if normalized.canonical != self.path:
            raise CuiError("CUI-E-100", "leaf path is not normalized", field="path")
        entry = normalize_entry(self.entry)
        object.__setattr__(self, "entry", entry)
        _cache_leaf(self, cbor.dumps(entry))

    def to_map(self) -> dict[str, Any]:
        return {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "path": self.path,
            "entry": dict(self.entry),
        }

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def node_hash(self) -> bytes:
        return self._hash

    @classmethod
    def from_normalized(
        cls,
        path: str,
        entry: Mapping[str, Any],
        entry_bytes: bytes | None = None,
    ) -> "Leaf":
        """Fast path for a canonical path and an already-normalized entry.

        ``build``/``apply`` normalize entries before calling this; external
        input (``Leaf(...)`` / ``from_map`` / ``decode``) still validates.
        ``entry_bytes`` lets an incremental update reuse the already-encoded
        CBOR of an unchanged entry (same bytes as ``cbor.dumps(entry)``).
        """

        node = object.__new__(cls)
        payload = entry if isinstance(entry, dict) else dict(entry)
        object.__setattr__(node, "path", path)
        object.__setattr__(node, "entry", payload)
        _cache_leaf(
            node,
            cbor.dumps(payload) if entry_bytes is None else bytes(entry_bytes),
        )
        return node

    def refs(self) -> list[tuple[str, str]]:
        return _entry_refs(self.entry)

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "Leaf":
        _check_common(obj, cls.TYPE, {"t", "v", "root_struct_version", "path", "entry"}, {"t", "v", "root_struct_version", "path", "entry"})
        path = obj["path"]
        if not isinstance(path, str):
            raise CuiError("CUI-E-220", "leaf path must be a string", field="path")
        if not isinstance(obj["entry"], Mapping):
            raise CuiError("CUI-E-220", "leaf entry must be a map", field="entry")
        return cls(path=path, entry=dict(obj["entry"]))

    @classmethod
    def decode(cls, data: bytes) -> "Leaf":
        return cls.from_map(_decode_raw(data))


@dataclass(frozen=True)
class Internal:
    depth: int
    bitmap: int
    children: tuple[bytes, ...]
    subtree_count: int
    subtree_bytes: int
    TYPE = "internal"

    def __post_init__(self) -> None:
        depth = _uint(self.depth, "depth", 0, MAX_DEPTH - 1)
        bitmap = _uint(self.bitmap, "bitmap", 0, _U32)
        count = _uint(self.subtree_count, "subtree_count", 0, _U64)
        size = _uint(self.subtree_bytes, "subtree_bytes", 0, _U64)
        children = tuple(bytes32(child, "children") for child in self.children)
        if bitmap.bit_count() != len(children):
            raise CuiError("CUI-E-220", "bitmap popcount must equal children length")
        if bitmap == 0 and children:
            raise CuiError("CUI-E-220", "empty bitmap with children")
        object.__setattr__(self, "depth", depth)
        object.__setattr__(self, "bitmap", bitmap)
        object.__setattr__(self, "children", children)
        object.__setattr__(self, "subtree_count", count)
        object.__setattr__(self, "subtree_bytes", size)
        _cache_internal(self)

    @classmethod
    def from_children(
        cls,
        depth: int,
        children: Mapping[int, bytes],
        subtree_count: int,
        subtree_bytes: int,
    ) -> "Internal":
        bitmap = 0
        ordered: list[bytes] = []
        for slot in sorted(children):
            if slot < 0 or slot >= 32:
                raise CuiError("CUI-E-220", "slot out of range", field="slot")
            bitmap |= 1 << slot
            child = children[slot]
            # Hot path: writers hand in 32-byte digests; keep full validation
            # for anything else (str/bytearray/wrong length still raises).
            if type(child) is not bytes or len(child) != 32:
                child = bytes32(child, "children")
            ordered.append(child)
        node = object.__new__(cls)
        depth_value = _uint(depth, "depth", 0, MAX_DEPTH - 1)
        bitmap_value = _uint(bitmap, "bitmap", 0, _U32)
        count_value = _uint(subtree_count, "subtree_count", 0, _U64)
        size_value = _uint(subtree_bytes, "subtree_bytes", 0, _U64)
        if bitmap_value.bit_count() != len(ordered):
            raise CuiError("CUI-E-220", "bitmap popcount must equal children length")
        if bitmap_value == 0 and ordered:
            raise CuiError("CUI-E-220", "empty bitmap with children")
        object.__setattr__(node, "depth", depth_value)
        object.__setattr__(node, "bitmap", bitmap_value)
        object.__setattr__(node, "children", tuple(ordered))
        object.__setattr__(node, "subtree_count", count_value)
        object.__setattr__(node, "subtree_bytes", size_value)
        _cache_internal(node)
        return node

    def children_map(self) -> dict[int, bytes]:
        cached = getattr(self, "_children_map", None)
        if cached is not None:
            return cached
        out: dict[int, bytes] = {}
        index = 0
        for slot in range(32):
            if self.bitmap & (1 << slot):
                out[slot] = self.children[index]
                index += 1
        object.__setattr__(self, "_children_map", out)
        return out

    def to_map(self) -> dict[str, Any]:
        return {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "depth": self.depth,
            "bitmap": self.bitmap,
            "children": list(self.children),
            "subtree_count": self.subtree_count,
            "subtree_bytes": self.subtree_bytes,
        }

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def node_hash(self) -> bytes:
        return self._hash

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "Internal":
        fields = {
            "t",
            "v",
            "root_struct_version",
            "depth",
            "bitmap",
            "children",
            "subtree_count",
            "subtree_bytes",
        }
        _check_common(obj, cls.TYPE, fields, fields)
        children = obj["children"]
        if not isinstance(children, (list, tuple)):
            raise CuiError("CUI-E-220", "children must be a list")
        return cls(
            depth=obj["depth"],
            bitmap=obj["bitmap"],
            children=tuple(children),
            subtree_count=obj["subtree_count"],
            subtree_bytes=obj["subtree_bytes"],
        )

    @classmethod
    def decode(cls, data: bytes) -> "Internal":
        return cls.from_map(_decode_raw(data))


def _bucket_canonical_bytes(
    entries: Sequence[tuple[str, Mapping[str, Any]]],
    entry_bytes: Sequence[bytes],
    depth: int,
) -> bytes:
    """Byte-identical to ``cbor.dumps(to_map())`` without re-encoding entries."""

    encoded_entries = bytearray()
    encoded_entries += cbor._head(4, len(entries))
    for (path, _entry), encoded in zip(entries, entry_bytes):
        path_bytes = path.encode("utf-8")
        encoded_entries += cbor._head(5, 2)
        encoded_entries += cbor._head(3, 4) + b"path"
        encoded_entries += cbor._head(3, len(path_bytes)) + path_bytes
        encoded_entries += cbor._head(3, 5) + b"entry"
        encoded_entries += encoded
    fields = [
        (b"t", cbor.dumps("bucket")),
        (b"v", cbor.dumps(ROOT_VERSION)),
        (b"depth", cbor.dumps(depth)),
        (b"entries", bytes(encoded_entries)),
        (b"root_struct_version", cbor.dumps(ROOT_STRUCT_VERSION)),
    ]
    fields.sort(key=lambda item: (len(item[0]), item[0]))
    out = bytearray(cbor._head(5, len(fields)))
    for key_bytes, value_bytes in fields:
        out += cbor._head(3, len(key_bytes)) + key_bytes
        out += value_bytes
    return bytes(out)


@dataclass(frozen=True)
class CollisionBucket:
    entries: tuple[tuple[str, Mapping[str, Any]], ...]
    depth: int = MAX_DEPTH
    TYPE = "bucket"

    def __post_init__(self) -> None:
        # WP-09 §3.7: compact shards may terminate in a shallow bucket
        # (2..64 entries live in one node at any depth 0..13).
        depth = _uint(self.depth, "depth", 0, MAX_DEPTH)
        entries = tuple((str(path), normalize_entry(entry)) for path, entry in self.entries)
        if len(entries) < 2 or len(entries) > BUCKET_MAX:
            raise CuiError(
                "CUI-E-214",
                "collision bucket size must be 2..64",
                details={"size": len(entries)},
            )
        paths = [path for path, _ in entries]
        if len(set(paths)) != len(paths):
            raise CuiError("CUI-E-220", "bucket paths must be distinct")
        encoded = [path.encode("utf-8") for path in paths]
        if encoded != sorted(encoded):
            raise CuiError("CUI-E-220", "bucket entries must be sorted by path bytes")
        object.__setattr__(self, "depth", depth)
        object.__setattr__(self, "entries", entries)
        entry_bytes = tuple(cbor.dumps(entry) for _path, entry in entries)
        path_bytes = tuple(path.encode("utf-8") for path in paths)
        object.__setattr__(self, "_path_bytes", path_bytes)
        object.__setattr__(self, "_entry_bytes", entry_bytes)
        object.__setattr__(self, "_hash", hashes.h_bucket(depth, list(zip(path_bytes, entry_bytes))))
        object.__setattr__(
            self,
            "_canonical_bytes",
            _bucket_canonical_bytes(entries, entry_bytes, depth),
        )

    def to_map(self) -> dict[str, Any]:
        return {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "depth": self.depth,
            "entries": [{"path": path, "entry": dict(entry)} for path, entry in self.entries],
        }

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def node_hash(self) -> bytes:
        return self._hash

    @classmethod
    def from_normalized(
        cls,
        entries: Iterable[tuple[str, Mapping[str, Any]]],
        depth: int = MAX_DEPTH,
        entry_bytes: Sequence[bytes] | None = None,
    ) -> "CollisionBucket":
        """Fast path for sorted, already-normalized ``(path, entry)`` pairs.

        ``build``/``apply`` normalize and sort before calling this; external
        input (``CollisionBucket(...)`` / ``from_map`` / ``decode``) validates.
        ``entry_bytes`` lets an incremental update reuse the already-encoded
        CBOR of unchanged entries (same bytes as ``cbor.dumps(entry)``).
        """

        node = object.__new__(cls)
        ordered = tuple(
            (path, entry if isinstance(entry, dict) else dict(entry))
            for path, entry in entries
        )
        if entry_bytes is None:
            encoded = tuple(cbor.dumps(entry) for _path, entry in ordered)
        else:
            encoded = tuple(bytes(item) for item in entry_bytes)
            if len(encoded) != len(ordered):
                raise CuiError(
                    "CUI-E-220",
                    "entry_bytes length does not match entries",
                    details={"entries": len(ordered), "entry_bytes": len(encoded)},
                )
        object.__setattr__(node, "entries", ordered)
        object.__setattr__(node, "depth", int(depth))
        object.__setattr__(node, "_entry_bytes", encoded)
        path_bytes = tuple(path.encode("utf-8") for path in (item[0] for item in ordered))
        object.__setattr__(node, "_path_bytes", path_bytes)
        object.__setattr__(
            node, "_hash", hashes.h_bucket(int(depth), list(zip(path_bytes, encoded)))
        )
        object.__setattr__(
            node, "_canonical_bytes", _bucket_canonical_bytes(ordered, encoded, int(depth))
        )
        return node

    def refs(self) -> list[tuple[str, str]]:
        out: list[tuple[str, str]] = []
        for _path, entry in self.entries:
            out.extend(_entry_refs(entry))
        return out

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "CollisionBucket":
        fields = {"t", "v", "root_struct_version", "depth", "entries"}
        _check_common(obj, cls.TYPE, fields, fields)
        raw_entries = obj["entries"]
        if not isinstance(raw_entries, (list, tuple)):
            raise CuiError("CUI-E-220", "bucket entries must be a list")
        entries: list[tuple[str, Mapping[str, Any]]] = []
        for item in raw_entries:
            if not isinstance(item, Mapping):
                raise CuiError("CUI-E-220", "bucket entry must be a map")
            if set(item) != {"path", "entry"}:
                raise CuiError("CUI-E-221", "bucket entry has unknown fields")
            path = item["path"]
            if not isinstance(path, str):
                raise CuiError("CUI-E-220", "bucket path must be a string")
            if not isinstance(item["entry"], Mapping):
                raise CuiError("CUI-E-220", "bucket entry value must be a map")
            entries.append((path, dict(item["entry"])))
        return cls(tuple(entries), depth=obj["depth"])

    @classmethod
    def decode(cls, data: bytes) -> "CollisionBucket":
        return cls.from_map(_decode_raw(data))


@dataclass(frozen=True)
class ShardRoot:
    shard_key: int
    shard_root_hash: bytes
    entry_count: int
    subtree_bytes: int
    shard_struct_version: int = SHARD_STRUCT_VERSION
    TYPE = "shard"

    def __post_init__(self) -> None:
        key = _uint(self.shard_key, "shard_key", 0, _U8)
        root_hash = bytes32(self.shard_root_hash, "shard_root_hash")
        count = _uint(self.entry_count, "entry_count", 0, _U64)
        size = _uint(self.subtree_bytes, "subtree_bytes", 0, _U64)
        version = _uint(self.shard_struct_version, "shard_struct_version", 0, _U16)
        if version not in (SHARD_STRUCT_VERSION, SHARD_STRUCT_VERSION_COMPACT):
            raise CuiError("CUI-E-218", "unsupported shard_struct_version")
        object.__setattr__(self, "shard_key", key)
        object.__setattr__(self, "shard_root_hash", root_hash)
        object.__setattr__(self, "entry_count", count)
        object.__setattr__(self, "subtree_bytes", size)
        object.__setattr__(self, "shard_struct_version", version)
        object.__setattr__(
            self,
            "_canonical_bytes",
            _canonical_map(
                (
                    ("t", _TYPE_BYTES["shard"]),
                    ("v", _V_BYTES),
                    ("shard_key", _int_bytes(key)),
                    ("shard_struct_version", _int_bytes(version)),
                    ("shard_root_hash", _bytes_value(root_hash)),
                    ("entry_count", _int_bytes(count)),
                    ("subtree_bytes", _int_bytes(size)),
                    ("root_struct_version", _ROOT_STRUCT_BYTES),
                )
            ),
        )
        object.__setattr__(
            self, "_hash", hashes.h_shard(key, root_hash, count, size, version)
        )

    def to_map(self) -> dict[str, Any]:
        return {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "shard_key": self.shard_key,
            "shard_struct_version": self.shard_struct_version,
            "shard_root_hash": self.shard_root_hash,
            "entry_count": self.entry_count,
            "subtree_bytes": self.subtree_bytes,
        }

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def node_hash(self) -> bytes:
        return self._hash

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "ShardRoot":
        fields = {
            "t",
            "v",
            "root_struct_version",
            "shard_key",
            "shard_struct_version",
            "shard_root_hash",
            "entry_count",
            "subtree_bytes",
        }
        _check_common(obj, cls.TYPE, fields, fields)
        return cls(
            shard_key=obj["shard_key"],
            shard_root_hash=obj["shard_root_hash"],
            entry_count=obj["entry_count"],
            subtree_bytes=obj["subtree_bytes"],
            shard_struct_version=obj["shard_struct_version"],
        )

    @classmethod
    def decode(cls, data: bytes) -> "ShardRoot":
        return cls.from_map(_decode_raw(data))


@dataclass(frozen=True)
class ShardVector:
    """All 256 shard-leaf hashes in one content-addressed node (v2/v3).

    v3 additionally carries ``descriptors`` -- ``(shard_key, root_hash,
    entry_count, subtree_bytes, struct_version)`` sorted by key -- so the
    ShardRoot node is no longer materialised.  ``leaves`` remains the source of
    truth for merkle/proof and must agree with the descriptors.
    """

    leaves: tuple[bytes, ...]
    descriptors: tuple[tuple[int, bytes, int, int, int], ...] = ()
    TYPE = "shardvector"

    def __post_init__(self) -> None:
        leaves = tuple(bytes32(leaf, "leaves") for leaf in self.leaves)
        if len(leaves) != SHARD_COUNT_FIXED:
            raise CuiError(
                "CUI-E-220",
                "shard vector must have exactly 256 leaves",
                details={"size": len(leaves)},
            )
        descriptors: list[tuple[int, bytes, int, int, int]] = []
        previous_key = -1
        for item in self.descriptors:
            if not isinstance(item, (list, tuple)) or len(item) != 5:
                raise CuiError("CUI-E-220", "shard descriptor must be a 5-tuple")
            key = _uint(item[0], "shard_key", 0, _U8)
            root_hash = bytes32(item[1], "root_hash")
            count = _uint(item[2], "entry_count", 0, _U64)
            size = _uint(item[3], "subtree_bytes", 0, _U64)
            version = _uint(item[4], "shard_struct_version", 0, _U16)
            if version not in (SHARD_STRUCT_VERSION, SHARD_STRUCT_VERSION_COMPACT):
                raise CuiError("CUI-E-218", "unsupported shard_struct_version")
            if key <= previous_key:
                raise CuiError("CUI-E-220", "shard descriptors must be sorted by key")
            if count <= 0:
                raise CuiError("CUI-E-220", "shard descriptors must be non-empty")
            expected = hashes.h_shard(key, root_hash, count, size, version)
            if expected != leaves[key]:
                raise CuiError(
                    "CUI-E-213",
                    "shard descriptor does not match vector leaf",
                    details={"shard_key": key},
                )
            descriptors.append((key, root_hash, count, size, version))
            previous_key = key
        if descriptors:
            present = {item[0] for item in descriptors}
            for key, leaf in enumerate(leaves):
                if key not in present and leaf != hashes.empty_shard_leaf(key):
                    raise CuiError(
                        "CUI-E-213",
                        "non-empty shard leaf has no descriptor",
                        details={"shard_key": key},
                    )
        object.__setattr__(self, "leaves", leaves)
        object.__setattr__(self, "descriptors", tuple(descriptors))
        _cache_shard_vector(self)

    def to_map(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "leaves": list(self.leaves),
        }
        if self.descriptors:
            out["descriptors"] = [
                [key, root_hash, count, size, version]
                for key, root_hash, count, size, version in self.descriptors
            ]
        return out

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def node_hash(self) -> bytes:
        return self._hash

    def descriptor_map(self) -> dict[int, tuple[bytes, int, int, int]]:
        return {
            key: (root_hash, count, size, version)
            for key, root_hash, count, size, version in self.descriptors
        }

    def refs(self) -> list[tuple[str, str]]:
        return []

    @classmethod
    def from_normalized(
        cls,
        leaves: Iterable[bytes],
        descriptors: Iterable[tuple[int, bytes, int, int, int]] = (),
    ) -> "ShardVector":
        """Fast path for a vector assembled from already-validated parts.

        ``tree.build``/``apply`` compute the leaves from ``hashes.h_shard`` of
        the descriptors they just built, so the descriptor/leaf cross-check in
        ``__post_init__`` is redundant there; externally supplied vectors
        (``ShardVector(...)`` / ``from_map`` / ``decode``) still validate.
        """

        node = object.__new__(cls)
        object.__setattr__(node, "leaves", tuple(leaves))
        object.__setattr__(node, "descriptors", tuple(descriptors))
        _cache_shard_vector(node)
        return node

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "ShardVector":
        fields = {"t", "v", "root_struct_version", "leaves", "descriptors"}
        required = {"t", "v", "root_struct_version", "leaves"}
        _check_common(obj, cls.TYPE, fields, required)
        leaves = obj["leaves"]
        if not isinstance(leaves, (list, tuple)):
            raise CuiError("CUI-E-220", "shard vector leaves must be a list")
        raw_descriptors = obj.get("descriptors") or ()
        if not isinstance(raw_descriptors, (list, tuple)):
            raise CuiError("CUI-E-220", "shard descriptors must be a list")
        descriptors: list[tuple[int, bytes, int, int, int]] = []
        for item in raw_descriptors:
            if not isinstance(item, (list, tuple)) or len(item) != 5:
                raise CuiError("CUI-E-220", "shard descriptor must be a 5-tuple")
            descriptors.append(
                (item[0], item[1], item[2], item[3], item[4])
            )
        return cls(tuple(leaves), tuple(descriptors))

    @classmethod
    def decode(cls, data: bytes) -> "ShardVector":
        return cls.from_map(_decode_raw(data))


@dataclass(frozen=True)
class ShardTreeNode:
    level: int
    left: bytes
    right: bytes
    TYPE = "shardnode"

    def __post_init__(self) -> None:
        level = _uint(self.level, "level", 1, SHARD_MERKLE_DEPTH)
        left = bytes32(self.left, "left")
        right = bytes32(self.right, "right")
        object.__setattr__(self, "level", level)
        object.__setattr__(self, "left", left)
        object.__setattr__(self, "right", right)

    def to_map(self) -> dict[str, Any]:
        return {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": ROOT_STRUCT_VERSION,
            "level": self.level,
            "left": self.left,
            "right": self.right,
        }

    def canonical_bytes(self) -> bytes:
        return cbor.dumps(self.to_map())

    def node_hash(self) -> bytes:
        return hashes.h_shardnode(self.level, self.left, self.right)

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "ShardTreeNode":
        fields = {"t", "v", "root_struct_version", "level", "left", "right"}
        _check_common(obj, cls.TYPE, fields, fields)
        return cls(level=obj["level"], left=obj["left"], right=obj["right"])

    @classmethod
    def decode(cls, data: bytes) -> "ShardTreeNode":
        return cls.from_map(_decode_raw(data))


@dataclass(frozen=True)
class RootNode:
    shard_merkle_root: bytes
    total_entry_count: int
    total_bytes: int
    generation: int = 0
    global_root_hash: bytes | None = None
    prev_root_hash: bytes | None = None
    shard_vector_oid: bytes | None = None
    node_pack_oids: tuple[bytes, ...] | None = None
    created_ts: str | None = None
    root_struct_version: int = ROOT_STRUCT_VERSION
    hash_alg_id: str = "sha256"
    serialization_version: int = SERIALIZATION_VERSION
    shard_scheme_version: int = SHARD_SCHEME_VERSION
    shard_tree_format_version: int = SHARD_TREE_FORMAT_VERSION
    shard_count: int = SHARD_COUNT_FIXED
    TYPE = "root"

    def __post_init__(self) -> None:
        merkle = bytes32(self.shard_merkle_root, "shard_merkle_root")
        count = _uint(self.total_entry_count, "total_entry_count", 0, _U64)
        size = _uint(self.total_bytes, "total_bytes", 0, _U64)
        generation = _uint(self.generation, "generation", 0, _U64)
        if (
            not isinstance(self.root_struct_version, int)
            or isinstance(self.root_struct_version, bool)
            or self.root_struct_version != ROOT_STRUCT_VERSION
        ):
            raise CuiError("CUI-E-218", "unsupported root_struct_version")
        if (
            not isinstance(self.serialization_version, int)
            or isinstance(self.serialization_version, bool)
            or self.serialization_version != SERIALIZATION_VERSION
        ):
            raise CuiError("CUI-E-219", "unsupported serialization_version")
        if (
            not isinstance(self.shard_scheme_version, int)
            or isinstance(self.shard_scheme_version, bool)
            or self.shard_scheme_version != SHARD_SCHEME_VERSION
        ):
            raise CuiError("CUI-E-218", "unsupported shard_scheme_version")
        if (
            not isinstance(self.shard_tree_format_version, int)
            or isinstance(self.shard_tree_format_version, bool)
            or self.shard_tree_format_version
            not in (
                SHARD_TREE_FORMAT_VERSION,
                SHARD_TREE_FORMAT_VERSION_VECTOR,
                SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
                SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
            )
        ):
            raise CuiError("CUI-E-219", "unsupported shard_tree_format_version")
        vector_oid = (
            None
            if self.shard_vector_oid is None
            else bytes32(self.shard_vector_oid, "shard_vector_oid")
        )
        if self.shard_tree_format_version in (
            SHARD_TREE_FORMAT_VERSION_VECTOR,
            SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
            SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
        ):
            if vector_oid is None:
                raise CuiError("CUI-E-219", "vector root requires shard_vector_oid")
        elif vector_oid is not None:
            raise CuiError("CUI-E-219", "v1 root must not carry shard_vector_oid")
        if self.node_pack_oids is None:
            pack_oids: tuple[bytes, ...] | None = None
        else:
            pack_oids = tuple(bytes32(item, "node_pack_oids") for item in self.node_pack_oids)
            if not pack_oids:
                raise CuiError("CUI-E-219", "node_pack_oids must not be empty")
            if len(set(pack_oids)) != len(pack_oids):
                raise CuiError("CUI-E-219", "duplicate node_pack_oids")
        if self.shard_tree_format_version == SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED:
            if pack_oids is None:
                raise CuiError("CUI-E-219", "v4 root requires node_pack_oids")
        elif pack_oids is not None:
            raise CuiError("CUI-E-219", "only v4 roots may carry node_pack_oids")
        if self.hash_alg_id != "sha256":
            raise CuiError("CUI-E-218", "unsupported hash_alg_id")
        if (
            not isinstance(self.shard_count, int)
            or isinstance(self.shard_count, bool)
            or self.shard_count != SHARD_COUNT_FIXED
        ):
            raise CuiError("CUI-E-218", "shard_count must be 256")
        prev = None if self.prev_root_hash is None else bytes32(self.prev_root_hash, "prev_root_hash")
        if self.created_ts is not None and not isinstance(self.created_ts, str):
            raise CuiError("CUI-E-220", "created_ts must be a string")
        object.__setattr__(self, "shard_merkle_root", merkle)
        object.__setattr__(self, "total_entry_count", count)
        object.__setattr__(self, "total_bytes", size)
        object.__setattr__(self, "generation", generation)
        object.__setattr__(self, "prev_root_hash", prev)
        object.__setattr__(self, "shard_vector_oid", vector_oid)
        object.__setattr__(self, "node_pack_oids", pack_oids)
        computed = self.computed_global_root_hash()
        if self.global_root_hash is None:
            object.__setattr__(self, "global_root_hash", computed)
        else:
            provided = bytes32(self.global_root_hash, "global_root_hash")
            if provided != computed:
                raise CuiError("CUI-E-213", "global_root_hash does not match H_root")
            object.__setattr__(self, "global_root_hash", provided)
        object.__setattr__(self, "_canonical_bytes", cbor.dumps(self.to_map()))

    def computed_global_root_hash(self) -> bytes:
        return hashes.h_root(
            self.root_struct_version,
            self.shard_tree_format_version,
            self.serialization_version,
            self.shard_scheme_version,
            self.hash_alg_id,
            self.shard_count,
            self.total_entry_count,
            self.total_bytes,
            self.shard_merkle_root,
        )

    def to_map(self) -> dict[str, Any]:
        out: dict[str, Any] = {
            "t": self.TYPE,
            "v": ROOT_VERSION,
            "root_struct_version": self.root_struct_version,
            "hash_alg_id": self.hash_alg_id,
            "serialization_version": self.serialization_version,
            "shard_scheme_version": self.shard_scheme_version,
            "shard_tree_format_version": self.shard_tree_format_version,
            "generation": self.generation,
            "shard_count": self.shard_count,
            "shard_merkle_root": self.shard_merkle_root,
            "total_entry_count": self.total_entry_count,
            "total_bytes": self.total_bytes,
            "global_root_hash": self.global_root_hash,
        }
        if self.prev_root_hash is not None:
            out["prev_root_hash"] = self.prev_root_hash
        if self.shard_vector_oid is not None:
            out["shard_vector_oid"] = self.shard_vector_oid
        if self.node_pack_oids is not None:
            out["node_pack_oids"] = list(self.node_pack_oids)
        if self.created_ts is not None:
            out["created_ts"] = self.created_ts
        return out

    def canonical_bytes(self) -> bytes:
        return self._canonical_bytes

    def root_oid(self) -> str:
        return hashes.hex32(hashes.sha256(self._canonical_bytes))

    @classmethod
    def from_map(cls, obj: Mapping[str, Any]) -> "RootNode":
        fields = {
            "t",
            "v",
            "root_struct_version",
            "hash_alg_id",
            "serialization_version",
            "shard_scheme_version",
            "shard_tree_format_version",
            "generation",
            "shard_count",
            "shard_merkle_root",
            "total_entry_count",
            "total_bytes",
            "global_root_hash",
            "prev_root_hash",
            "shard_vector_oid",
            "node_pack_oids",
            "created_ts",
        }
        required = fields - {"prev_root_hash", "shard_vector_oid", "node_pack_oids", "created_ts"}
        _check_common(obj, cls.TYPE, fields, required)
        _check_serialization(obj["serialization_version"])
        if obj["shard_scheme_version"] != SHARD_SCHEME_VERSION:
            raise CuiError("CUI-E-218", "unsupported shard_scheme_version")
        if obj["shard_tree_format_version"] not in (
            SHARD_TREE_FORMAT_VERSION,
            SHARD_TREE_FORMAT_VERSION_VECTOR,
            SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
            SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
        ):
            raise CuiError("CUI-E-219", "unsupported shard_tree_format_version")
        if obj["shard_count"] != SHARD_COUNT_FIXED:
            raise CuiError("CUI-E-218", "shard_count must be 256")
        if obj["hash_alg_id"] != "sha256":
            raise CuiError("CUI-E-218", "unsupported hash_alg_id")
        return cls(
            shard_merkle_root=obj["shard_merkle_root"],
            total_entry_count=obj["total_entry_count"],
            total_bytes=obj["total_bytes"],
            generation=obj["generation"],
            global_root_hash=obj["global_root_hash"],
            prev_root_hash=obj.get("prev_root_hash"),
            shard_vector_oid=obj.get("shard_vector_oid"),
            node_pack_oids=obj.get("node_pack_oids"),
            created_ts=obj.get("created_ts"),
            root_struct_version=obj["root_struct_version"],
            hash_alg_id=obj["hash_alg_id"],
            serialization_version=obj["serialization_version"],
            shard_scheme_version=obj["shard_scheme_version"],
            shard_tree_format_version=obj["shard_tree_format_version"],
            shard_count=obj["shard_count"],
        )

    @classmethod
    def decode(cls, data: bytes) -> "RootNode":
        return cls.from_map(_decode_raw(data))


NODE_TYPES = {
    "leaf": Leaf,
    "internal": Internal,
    "bucket": CollisionBucket,
    "shard": ShardRoot,
    "shardnode": ShardTreeNode,
    "shardvector": ShardVector,
    "root": RootNode,
}


def decode_node(data: bytes, *, expected_type: str | None = None) -> Any:
    obj = _decode_raw(data)
    type_name = obj.get("t")
    cls = NODE_TYPES.get(type_name)
    if cls is None:
        raise CuiError("CUI-E-220", f"unknown node type: {type_name!r}")
    if expected_type is not None and type_name != expected_type:
        raise CuiError(
            "CUI-E-220",
            "node type mismatch",
            details={"expected": expected_type, "actual": type_name},
        )
    return cls.from_map(obj)


__all__ = [
    "BUCKET_MAX",
    "CollisionBucket",
    "Internal",
    "Leaf",
    "NODE_TYPES",
    "RootNode",
    "ShardRoot",
    "ShardTreeNode",
    "ShardVector",
    "SHARD_STRUCT_VERSION_COMPACT",
    "SHARD_TREE_FORMAT_VERSION_VECTOR",
    "SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS",
    "SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED",
    "bytes32",
    "decode_node",
    "entry_bytes",
    "entry_size",
    "hex64",
    "normalize_entry",
]
