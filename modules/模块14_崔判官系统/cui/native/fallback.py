"""Pure-Python native hot-path fallback (no third-party dependencies).

The ten functions below mirror the byte layout in ``cui.root.hashes`` and the
dual-key oid rules in ``cui.hash``.  They are deliberately re-implemented here
(not imported) so the equivalence test actually compares two code paths.
"""

from __future__ import annotations

import hashlib
import struct
from typing import Any, Iterable, Mapping, Sequence

from ..cbor import dumps as _cbor_dumps
from ..constants import NATIVE_VERSION

__all__ = [
    "sha256_hex",
    "content_oid",
    "object_oid",
    "h_leaf",
    "h_internal",
    "h_shard",
    "h_shardnode",
    "h_root",
    "batch_content_oid",
    "canonical_node_bytes",
    "native_version",
]


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(bytes(data)).hexdigest()


def content_oid(data: bytes) -> str:
    return "sha256:" + sha256_hex(data)


def object_oid(stored: bytes) -> str:
    return "sha256:" + sha256_hex(stored)


def h_leaf(path_utf8: bytes, entry_cbor: bytes) -> bytes:
    preimage = (
        b"cui.leaf\0"
        + struct.pack("<I", len(path_utf8))
        + path_utf8
        + struct.pack("<I", len(entry_cbor))
        + entry_cbor
    )
    return hashlib.sha256(preimage).digest()


def h_internal(
    depth: int,
    bitmap: int,
    children: Sequence[bytes],
    subtree_count: int,
    subtree_bytes: int,
) -> bytes:
    out = bytearray(b"cui.internal\0")
    out += struct.pack("<B", depth)
    out += struct.pack("<I", bitmap)
    out += struct.pack("<H", len(children))
    for child in children:
        if len(child) != 32:
            raise ValueError("child hash must be 32 bytes")
        out += child
    out += struct.pack("<Q", subtree_count)
    out += struct.pack("<Q", subtree_bytes)
    return hashlib.sha256(bytes(out)).digest()


def h_shard(
    shard_key: int,
    shard_root_hash: bytes,
    entry_count: int,
    subtree_bytes: int,
    shard_struct_version: int = 1,
) -> bytes:
    preimage = (
        b"cui.shard\0"
        + struct.pack("<B", shard_key)
        + shard_root_hash
        + struct.pack("<Q", entry_count)
        + struct.pack("<Q", subtree_bytes)
        + struct.pack("<H", shard_struct_version)
    )
    return hashlib.sha256(preimage).digest()


def h_shardnode(level: int, left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(
        b"cui.shardnode\0" + struct.pack("<B", level) + left + right
    ).digest()


def h_root(
    root_struct_version: int,
    shard_tree_format_version: int,
    serialization_version: int,
    shard_scheme_version: int,
    hash_alg_id: str,
    shard_count: int,
    total_entry_count: int,
    total_bytes: int,
    shard_merkle_root: bytes,
) -> bytes:
    alg = hash_alg_id.encode("ascii")
    preimage = (
        b"cui.root\0"
        + struct.pack("<H", root_struct_version)
        + struct.pack("<B", shard_tree_format_version)
        + struct.pack("<B", serialization_version)
        + struct.pack("<B", shard_scheme_version)
        + struct.pack("<B", len(alg))
        + alg
        + struct.pack("<I", shard_count)
        + struct.pack("<Q", total_entry_count)
        + struct.pack("<Q", total_bytes)
        + shard_merkle_root
    )
    return hashlib.sha256(preimage).digest()


def batch_content_oid(items: Iterable[bytes]) -> list[str]:
    return [content_oid(item) for item in items]


def canonical_node_bytes(node: Mapping[str, Any] | bytes | bytearray | memoryview) -> bytes:
    if isinstance(node, (bytes, bytearray, memoryview)):
        return bytes(node)
    return _cbor_dumps(node)


def native_version() -> str:
    return NATIVE_VERSION + "+fallback"
