"""Domain-separated SHA-256 preimages for the layered root (11 §4.2)."""

from __future__ import annotations

import hashlib
import struct
from functools import lru_cache

EMPTY_HAMT_ROOT = hashlib.sha256(b"cui.hamt.empty\0").digest()
EMPTY_MERKLE_LEGACY = hashlib.sha256(b"cui.root.empty\0").digest()


def sha256(data: bytes) -> bytes:
    return hashlib.sha256(data).digest()


def hex32(value: bytes) -> str:
    return value.hex()


def unhex32(value: str) -> bytes:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("expected 64 lowercase hex characters")
    raw = bytes.fromhex(value)
    if len(raw) != 32:
        raise ValueError("expected 32-byte digest")
    return raw


def h_leaf(path_utf8: bytes, entry_cbor: bytes) -> bytes:
    return sha256(
        b"cui.leaf\0"
        + struct.pack("<I", len(path_utf8))
        + path_utf8
        + struct.pack("<I", len(entry_cbor))
        + entry_cbor
    )


def h_internal(
    depth: int,
    bitmap: int,
    children: list[bytes],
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
    return sha256(bytes(out))


def h_bucket(depth: int, entries: list[tuple[bytes, bytes]]) -> bytes:
    out = bytearray(b"cui.bucket\0")
    out += struct.pack("<B", depth)
    out += struct.pack("<H", len(entries))
    for path_utf8, entry_cbor in entries:
        out += struct.pack("<I", len(path_utf8)) + path_utf8
        out += struct.pack("<I", len(entry_cbor)) + entry_cbor
    return sha256(bytes(out))


def h_shard(
    shard_key: int,
    shard_root_hash: bytes,
    entry_count: int,
    subtree_bytes: int,
    shard_struct_version: int = 1,
) -> bytes:
    return sha256(
        b"cui.shard\0"
        + struct.pack("<B", shard_key)
        + shard_root_hash
        + struct.pack("<Q", entry_count)
        + struct.pack("<Q", subtree_bytes)
        + struct.pack("<H", shard_struct_version)
    )


def h_shardnode(level: int, left: bytes, right: bytes) -> bytes:
    return sha256(b"cui.shardnode\0" + struct.pack("<B", level) + left + right)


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
    return sha256(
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


@lru_cache(maxsize=512)
def empty_shard_leaf(shard_key: int) -> bytes:
    return h_shard(shard_key, EMPTY_HAMT_ROOT, 0, 0, 1)


@lru_cache(maxsize=4096)
def empty_shard_subtree(level: int, index: int) -> bytes:
    if level == 0:
        return empty_shard_leaf(index)
    return h_shardnode(
        level,
        empty_shard_subtree(level - 1, index * 2),
        empty_shard_subtree(level - 1, index * 2 + 1),
    )


EMPTY_SHARD_MERKLE_ROOT = empty_shard_subtree(8, 0)


def shard_leaf_index(shard_key: int) -> int:
    return int(shard_key) & 0xFF
