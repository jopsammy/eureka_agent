"""Layered root tree: build / incremental apply / diff / proof / GC."""

from __future__ import annotations

import bisect
import os
import struct
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Iterable, Iterator, Mapping, Sequence

from .. import cbor
from ..constants import (
    BUCKET_MAX,
    FANOUT,
    MAX_DEPTH,
    PROOF_MAX_BYTES,
    ROOT_STRUCT_VERSION,
    SHARD_COUNT_FIXED,
    SHARD_MERKLE_DEPTH,
    SHARD_SCHEME_VERSION,
    SHARD_TREE_FORMAT_VERSION,
    SHARD_MAX_ENTRIES,
)
from ..errors import CuiError
from ..types import RootRef
from . import hashes
from .nodes import (
    SHARD_STRUCT_VERSION_COMPACT,
    SHARD_TREE_FORMAT_VERSION_VECTOR,
    SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
    SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
    CollisionBucket,
    Internal,
    Leaf,
    RootNode,
    ShardRoot,
    ShardTreeNode,
    ShardVector,
    bytes32,
    decode_node,
    entry_size,
    hex64,
    normalize_entry,
)
from .normalize import NormalizedPath, detect_case_collisions, path_normalize

_EMPTY_HAMT_ROOT = hashes.EMPTY_HAMT_ROOT

_DEFAULT_NODE_CACHE = 16384
_LEGACY_COMPACT_VALUES = frozenset({"0", "legacy", "false", "off", "no"})


def _compact_enabled() -> bool:
    """WP-09: ``CUI_TREE_COMPACT`` gates canonical compact build/update.

    Default ``1`` (compact); ``0`` / ``legacy`` / ``false`` restores the old
    full-depth materialisation for build/update only -- reads, verification and
    proofs always accept both shapes.
    """

    raw = os.environ.get("CUI_TREE_COMPACT")
    if raw is None:
        return True
    text = raw.strip().lower()
    if text == "":
        return True
    return text not in _LEGACY_COMPACT_VALUES


def _vector_enabled() -> bool:
    """WP-09 §3.4: ``CUI_TREE_SHARD_VECTOR`` gates the v2 ShardVector layout.

    Default ``1`` (v2 for entry totals >= 2); ``0`` / ``legacy`` / ``false``
    keeps the v1 shardnode layout.  Reads/verify/proof accept both shapes.
    """

    raw = os.environ.get("CUI_TREE_SHARD_VECTOR")
    if raw is None:
        return True
    text = raw.strip().lower()
    if text == "":
        return True
    return text not in _LEGACY_COMPACT_VALUES


def _shallow_bucket_enabled() -> bool:
    """WP-09 §3.7: ``CUI_TREE_SHALLOW_BUCKET`` (default off) gates 2..64-entry
    shallow bucket materialisation.  Default is the v3 HAMT; buckets at any
    depth remain readable/verifiable because the node format already carries a
    ``depth`` field.
    """

    raw = os.environ.get("CUI_TREE_SHALLOW_BUCKET")
    if raw is None:
        return False
    text = raw.strip().lower()
    if text == "":
        return False
    return text not in _LEGACY_COMPACT_VALUES


def _node_pack_enabled() -> bool:
    """WP-09 §3.8: ``CUI_TREE_NODE_PACK`` (default on) batches tree nodes into
    content-addressed packs.  ``0`` restores per-node CAS writes (v3).

    The 2026-11-15 quiet F40 run measured 47.36ms with pack on (checkpoint
    21–26ms; ingest 16–25ms), so pack is the default.  The v4 -> v3 rollback is
    self-contained (``_materialize_packed_nodes``).  WP-08 retention: the pack
    ``prev`` chain is bounded by ``_pack_max_chain()``; every apply that pushes
    the chain past the limit rewrites the reachable node set into one
    ``prev``-less pack (``compact_packs`` is the explicit entry).  Set
    ``CUI_TREE_PACK_COMPACT=0`` to restore the unbounded historical chain.
    """

    raw = os.environ.get("CUI_TREE_NODE_PACK")
    if raw is None:
        return True
    text = raw.strip().lower()
    if text in ("", "1", "true", "on", "yes", "auto", "native"):
        return True
    return False


_DEFAULT_PACK_MAX_CHAIN = 8
_LEGACY_PACK_COMPACT_VALUES = frozenset({"0", "legacy", "false", "off", "no"})


def _pack_compaction_enabled() -> bool:
    """``CUI_TREE_PACK_COMPACT`` (default on) gates bounded pack retention."""

    raw = os.environ.get("CUI_TREE_PACK_COMPACT")
    if raw is None:
        return True
    text = raw.strip().lower()
    if text == "":
        return True
    return text not in _LEGACY_PACK_COMPACT_VALUES


def _pack_max_chain() -> int:
    """``CUI_TREE_PACK_MAX_CHAIN`` -> max live ``prev`` links (default 8).

    ``<= 0`` is treated as the default (an empty chain is not a useful
    bound); compaction is separately gated by ``CUI_TREE_PACK_COMPACT``.
    """

    raw = os.environ.get("CUI_TREE_PACK_MAX_CHAIN")
    if raw is None or str(raw).strip() == "":
        return _DEFAULT_PACK_MAX_CHAIN
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return _DEFAULT_PACK_MAX_CHAIN
    return value if value > 0 else _DEFAULT_PACK_MAX_CHAIN


_DEFAULT_PACK_DEPTH_CACHE_CAPACITY = 8192
_LEGACY_PACK_DEPTH_CACHE_VALUES = frozenset({"0", "legacy", "false", "off", "no"})


def _pack_depth_cache_enabled() -> bool:
    """``CUI_TREE_PACK_DEPTH_CACHE`` (default on) memoises pack ``prev`` depth.

    WP-09 follow-up: ``_pack_chain_depth`` is called on every checkpoint to
    bound the pack chain; walking the whole ``prev`` chain (one ``cbor.loads``
    per pack) cost +28-29ms per checkpoint.  The memo is per-``RootTree`` and
    never touches encoded bytes, so root hashes / readers are unchanged.
    ``0/off/false/legacy`` restores the historical O(chain) walk (red-first
    ablation) and neither reads nor writes the memo.
    """

    raw = os.environ.get("CUI_TREE_PACK_DEPTH_CACHE")
    if raw is None:
        return True
    text = raw.strip().lower()
    if text == "":
        return True
    return text not in _LEGACY_PACK_DEPTH_CACHE_VALUES


def _node_cache_capacity() -> int:
    """WP-09: LRU capacity for decoded HAMT nodes (``CUI_TREE_NODE_CACHE``)."""

    raw = os.environ.get("CUI_TREE_NODE_CACHE")
    if raw is None or raw.strip() == "":
        return _DEFAULT_NODE_CACHE
    try:
        value = int(raw.strip())
    except ValueError:
        return _DEFAULT_NODE_CACHE
    return value if value > 0 else 0


def _build_empty_shard_sets() -> dict[int, frozenset[bytes]]:
    out: dict[int, frozenset[bytes]] = {}
    for level in range(SHARD_MERKLE_DEPTH + 1):
        out[level] = frozenset(
            hashes.empty_shard_subtree(level, index)
            for index in range(1 << (SHARD_MERKLE_DEPTH - level))
        )
    return out


_EMPTY_SHARD_BY_LEVEL = _build_empty_shard_sets()
_EMPTY_SHARD_ALL = frozenset().union(*_EMPTY_SHARD_BY_LEVEL.values())


def _sha256_hex(data: bytes) -> str:
    return hashes.hex32(hashes.sha256(data))


def _digest(canonical: str) -> bytes:
    return hashes.sha256(canonical.encode("utf-8"))


def _slots_of(digest: bytes) -> tuple[int, ...]:
    value = int.from_bytes(digest, "big")
    return tuple((value >> (256 - 5 * (depth + 1))) & (FANOUT - 1) for depth in range(MAX_DEPTH))


def _strip_oid(value: object) -> str:
    text = str(value)
    if text.startswith("sha256:"):
        text = text[7:]
    return text.lower()


def _delta_mode(delta: Mapping[str, Any], default: int) -> int:
    value = delta.get("mode", default)
    if not isinstance(value, int) or isinstance(value, bool):
        raise CuiError("CUI-E-100", "delta mode must be an integer", field="mode")
    return value


def _as_epoch(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        raise CuiError("CUI-E-100", "epoch value must not be a bool")
    if isinstance(value, (int, float)):
        return float(value)
    timestamp = getattr(value, "timestamp", None)
    if callable(timestamp):
        return float(timestamp())
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            from datetime import datetime

            return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    raise CuiError("CUI-E-100", "unsupported epoch value")


@dataclass(frozen=True)
class _Blob:
    oid: str
    content_oid: str
    size: int


class _Reader:
    def __init__(self, data: bytes) -> None:
        self.data = data
        self.pos = 0

    @property
    def remaining(self) -> int:
        return len(self.data) - self.pos

    def read(self, size: int) -> bytes:
        if size < 0 or self.pos + size > len(self.data):
            raise CuiError("CUI-E-220", "truncated proof")
        out = self.data[self.pos : self.pos + size]
        self.pos += size
        return out

    def u8(self) -> int:
        return self.read(1)[0]

    def u16(self) -> int:
        return struct.unpack("<H", self.read(2))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.read(4))[0]

    def u64(self) -> int:
        return struct.unpack("<Q", self.read(8))[0]


class RootTree:
    def __init__(self, cas: Any, *, clock: Any | None = None, telemetry: Any | None = None) -> None:
        self.cas = cas
        self.clock = clock
        self.telemetry = telemetry
        self._roots_by_hash: dict[str, str] = {}
        self._fallback_aliases: dict[str, str] = {}
        self._written_nodes = 0
        self._reused_nodes = 0
        self._empty_ref: RootRef | None = None
        self._node_cache_capacity = _node_cache_capacity()
        self._node_cache: OrderedDict[str, Any] = OrderedDict()
        self._load_node_calls = 0
        self._node_cache_hits = 0
        self._node_cache_misses = 0
        # WP-09 §3.8: node pack buffer / merged packed-node view.
        self._pack_nodes: dict[str, bytes] = {}
        self._packed_nodes: dict[str, bytes] = {}
        self._loaded_packs: set[str] = set()
        self._pack_active = False
        # WP-09 follow-up: per-instance ``prev``-chain depth memo (pack hex ->
        # depth).  Keeps ``_pack_chain_depth`` O(1) on every checkpoint once a
        # head is known; LRU-bounded, never encoded into any object.
        self._pack_depths: OrderedDict[str, int] = OrderedDict()

    # ------------------------------------------------------------------
    # CAS plumbing
    # ------------------------------------------------------------------
    def _cas_get(self, oid: str) -> bytes:
        try:
            return bytes(self.cas.get(oid))
        except CuiError:
            alias = self._fallback_aliases.get(oid)
            if alias is not None:
                try:
                    return bytes(self.cas.get(alias))
                except Exception as exc:
                    raise CuiError("CUI-E-202", f"object not found: {oid}", field="oid") from exc
            raise
        except Exception as exc:
            alias = self._fallback_aliases.get(oid)
            if alias is not None:
                try:
                    return bytes(self.cas.get(alias))
                except Exception as inner:
                    raise CuiError("CUI-E-202", f"object not found: {oid}", field="oid") from inner
            raise CuiError("CUI-E-202", f"object not found: {oid}", field="oid") from exc

    def _cas_has(self, oid: str) -> bool:
        key = _strip_oid(oid)
        if key in self._pack_nodes or key in self._packed_nodes:
            return True
        getter = getattr(self.cas, "has", None)
        if callable(getter):
            try:
                if bool(getter(oid)):
                    return True
            except Exception:
                pass
        if oid in self._fallback_aliases:
            return True
        try:
            self._cas_get(oid)
            return True
        except CuiError:
            return False

    def _cas_all_oids(self) -> set[str]:
        getter = getattr(self.cas, "all_oids", None)
        if not callable(getter):
            return set()
        try:
            return {_strip_oid(oid) for oid in getter()}
        except Exception:
            return set()

    def _ref_field(self, ref: Any, names: Sequence[str]) -> Any:
        if isinstance(ref, Mapping):
            for name in names:
                if name in ref:
                    return ref[name]
        for name in names:
            if hasattr(ref, name):
                return getattr(ref, name)
        return None

    def _put_blob(self, data: bytes, codec: str = "raw") -> _Blob:
        try:
            ref = self.cas.put(bytes(data), codec=codec)
        except CuiError:
            raise
        except Exception as exc:
            raise CuiError("CUI-E-200", f"CAS put failed: {exc}", field="data") from exc
        oid = self._ref_field(ref, ("object_oid", "oid"))
        content = self._ref_field(ref, ("content_oid", "content"))
        size = self._ref_field(ref, ("size_stored", "size"))
        if oid is None:
            oid = _sha256_hex(data)
        if content is None:
            content = _sha256_hex(data)
        return _Blob(
            oid=_strip_oid(oid),
            content_oid=_strip_oid(content),
            size=int(size) if size is not None else len(data),
        )

    def _put_node_bytes(
        self, key_hex: str, data: bytes, *, pack: bool = True, count: bool = True
    ) -> str:
        key = _strip_oid(key_hex)
        raw = bytes(data)
        if pack and self._pack_active:
            # §3.8: buffer for the next pack; no CAS write yet.
            self._pack_nodes[key] = raw
            if count:
                self._written_nodes += 1
            return key
        put_node = getattr(self.cas, "put_node", None)
        if callable(put_node):
            try:
                put_node(key, raw)
            except CuiError:
                raise
            except Exception as exc:
                raise CuiError("CUI-E-200", f"CAS put_node failed: {exc}", field="oid") from exc
            if count:
                self._written_nodes += 1
            return key
        try:
            ref = self.cas.put(raw, codec="raw")
        except CuiError:
            raise
        except Exception as exc:
            raise CuiError("CUI-E-200", f"CAS put failed: {exc}", field="oid") from exc
        alias = self._ref_field(ref, ("object_oid", "oid"))
        if alias is None:
            raise CuiError("CUI-E-202", "CAS put returned no object id", field="oid")
        alias = _strip_oid(alias)
        try:
            stored = self._cas_get(alias)
        except CuiError as exc:
            raise CuiError("CUI-E-202", f"CAS lost node after put: {key}", field="oid") from exc
        if stored != raw:
            raise CuiError("CUI-E-230", "CAS returned different node bytes", field="oid")
        self._fallback_aliases[key] = alias
        if self._cas_has(key):
            if self._cas_get(key) != raw:
                raise CuiError("CUI-E-230", "same node key with different bytes", field="oid")
        if count:
            self._written_nodes += 1
        return key

    def _get_node_bytes(self, key_hex: str) -> bytes:
        key = _strip_oid(key_hex)
        buffered = self._pack_nodes.get(key)
        if buffered is not None:
            return buffered
        packed = self._packed_nodes.get(key)
        if packed is not None:
            return packed
        try:
            return self._cas_get(key)
        except CuiError as exc:
            if exc.code != "CUI-E-202":
                raise
            alias = self._fallback_aliases.get(key)
            if alias is None:
                raise
            return self._cas_get(alias)

    # ------------------------------------------------------------------
    # node packs (§3.8)
    # ------------------------------------------------------------------
    def _encode_pack_bytes(
        self, nodes: Mapping[str, bytes], prev_pack: bytes | None = None
    ) -> bytes:
        # Encode the canonical map directly from already-canonical node bytes
        # (avoids re-encoding every node through ``cbor.dumps``): the bytes are
        # identical to ``cbor.dumps({oid: raw, ...})``.
        items: list[tuple[bytes, bytes]] = []
        if prev_pack is not None:
            # Pack chain keeps the root node size constant (f38 RD fit) while
            # old packs remain reachable for unchanged shard HAMT roots.
            items.append((b"prev", bytes(prev_pack)))
        for oid, raw in nodes.items():
            items.append((_strip_oid(oid).encode("ascii"), bytes(raw)))
        items.sort(key=lambda item: (len(item[0]), item[0]))
        out = bytearray(cbor._head(5, len(items)))
        for key_bytes, value_bytes in items:
            out += cbor._head(3, len(key_bytes)) + key_bytes
            out += cbor._head(2, len(value_bytes)) + value_bytes
        return bytes(out)

    def _write_pack(self, prev_pack: bytes | None = None) -> bytes | None:
        if not self._pack_nodes:
            return None
        payload = self._encode_pack_bytes(self._pack_nodes, prev_pack)
        pack_oid = bytes.fromhex(_sha256_hex(payload))
        self._put_node_bytes(pack_oid.hex(), payload, pack=False)
        if _pack_depth_cache_enabled():
            # ``prev`` is normally already memoised (the current head), so this
            # is O(1); a cold unknown ``prev`` walks once and backfills.
            prev_depth = self._pack_chain_depth(prev_pack) if prev_pack else 0
            self._remember_pack_depth(pack_oid.hex(), prev_depth + 1)
        self._packed_nodes.update(self._pack_nodes)
        self._pack_nodes = {}
        return pack_oid

    def _remember_pack_depth(self, pack_hex: str, depth: int) -> None:
        """Memoise ``depth`` for ``pack_hex`` (LRU-bounded, per instance)."""

        if not _pack_depth_cache_enabled():
            return
        key = _strip_oid(pack_hex)
        self._pack_depths[key] = int(depth)
        self._pack_depths.move_to_end(key)
        while len(self._pack_depths) > _DEFAULT_PACK_DEPTH_CACHE_CAPACITY:
            self._pack_depths.popitem(last=False)

    def _pack_chain_depth(self, pack_oid: str | bytes | None) -> int:
        """Number of packs in the ``prev`` chain starting at ``pack_oid``.

        WP-09 follow-up: depth is memoised per instance, so a checkpoint on an
        already-known head is O(1).  A cold head walks the chain once and
        backfills the depth of every pack it passes (the cached tail short-
        circuits deeper walks).  ``CUI_TREE_PACK_DEPTH_CACHE=0`` restores the
        historical full walk with no memo reads/writes.
        """

        if pack_oid is None:
            return 0
        current: str | None = (
            bytes(pack_oid).hex() if isinstance(pack_oid, (bytes, bytearray)) else _strip_oid(pack_oid)
        )
        cache_enabled = _pack_depth_cache_enabled()
        depth = 0
        seen: set[str] = set()
        chain: list[str] = []
        while current:
            if current in seen or depth > 1_000_000:
                break
            seen.add(current)
            if cache_enabled:
                cached = self._pack_depths.get(current)
                if cached is not None:
                    self._pack_depths.move_to_end(current)
                    depth += cached
                    break
            chain.append(current)
            depth += 1
            try:
                raw = self._get_node_bytes(current)
                obj = cbor.loads(raw)
            except CuiError:
                break
            prev = obj.get("prev") if isinstance(obj, dict) else None
            current = bytes(prev).hex() if prev is not None else None
        if cache_enabled and chain:
            # ``chain`` was counted one link at a time, so its last entry is a
            # tail at depth 1 (or a tail whose own depth came from the memo).
            for index, oid in enumerate(chain):
                self._remember_pack_depth(oid, depth - index)
        return depth

    def pack_chain_depth(self, pack_oid: str | bytes | None) -> int:
        """Public chain-depth probe (0 when ``pack_oid`` is empty/unreadable)."""

        return self._pack_chain_depth(pack_oid)

    def _collect_pack_nodes(self, start_oid: str) -> dict[str, bytes]:
        """Reachable node bytes from ``start_oid`` (current logical view).

        Blobs / dir objects are deliberately excluded: they live in CAS, not in
        the pack.  The returned map is the compaction payload (a ``prev``-less
        pack that keeps every unchanged shard HAMT root reachable).
        """

        nodes: dict[str, bytes] = {}
        stack: list[tuple[str, str | None]] = [(_strip_oid(start_oid), None)]
        seen: set[str] = set()
        while stack:
            oid, kind = stack.pop()
            if oid in seen:
                continue
            seen.add(oid)
            if oid in _EMPTY_SHARD_ALL or oid == _EMPTY_HAMT_ROOT.hex():
                continue
            if kind in ("blob", "nodepack", "auto"):
                continue
            try:
                data = self._get_node_bytes(oid)
                node = decode_node(data)
            except CuiError:
                continue
            nodes[oid] = data
            for child, child_kind in self._node_children_typed(node):
                if child_kind in ("blob", "nodepack", "auto"):
                    continue
                stack.append((child, child_kind))
        return nodes

    def _rebuild_pack(self, start_oid: str) -> str | None:
        """Write one ``prev``-less pack for the reachable set from ``start_oid``."""

        nodes = self._collect_pack_nodes(start_oid)
        if not nodes:
            return None
        payload = self._encode_pack_bytes(nodes, None)
        pack_oid = _sha256_hex(payload)
        self._put_node_bytes(pack_oid, payload, pack=False)
        if _pack_depth_cache_enabled():
            # A ``prev``-less rebuild always starts a new chain of depth 1.
            self._remember_pack_depth(pack_oid, 1)
        # The compacted pack is now the complete in-memory view: old chain
        # packs are no longer part of the live set.
        self._packed_nodes = dict(nodes)
        self._loaded_packs = {pack_oid}
        return pack_oid

    def compact_packs(self, root: RootRef | Mapping[str, Any] | str | None = None) -> dict[str, Any]:
        """Explicit pack-chain compaction (WP-08 retention).

        Rewrites the reachable node set of ``root`` into one ``prev``-less pack
        and publishes a new root that references only that pack.  The tree
        contents / shard HAMT roots are unchanged; only the pack chain is
        collapsed.  Returns a report; never mutates an existing root object.
        """

        node, _root_oid = self._resolve_root(root)
        if node is None:
            return {"compacted": False, "reason": "empty_root", "pack_oids": []}
        if not node.node_pack_oids:
            return {"compacted": False, "reason": "pack_disabled", "pack_oids": []}
        heads = tuple(node.node_pack_oids)
        chain_before = max((self._pack_chain_depth(head) for head in heads), default=0)
        vector_oid = node.shard_vector_oid
        if vector_oid is None:
            return {
                "compacted": False,
                "reason": "no_shard_vector",
                "chain_before": chain_before,
                "pack_oids": [head.hex() for head in heads],
            }
        pack_hex = self._rebuild_pack(vector_oid.hex())
        if pack_hex is None:
            return {
                "compacted": False,
                "reason": "no_reachable_nodes",
                "chain_before": chain_before,
                "pack_oids": [head.hex() for head in heads],
            }
        new_node = RootNode(
            shard_merkle_root=node.shard_merkle_root,
            total_entry_count=node.total_entry_count,
            total_bytes=node.total_bytes,
            generation=node.generation,
            global_root_hash=None,
            prev_root_hash=node.prev_root_hash,
            shard_vector_oid=node.shard_vector_oid,
            node_pack_oids=(bytes.fromhex(pack_hex),),
            created_ts=node.created_ts,
            shard_tree_format_version=SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
        )
        new_oid = self._write_root(new_node)
        ref = self._make_root_ref(new_node, new_oid)
        return {
            "compacted": True,
            "reason": None,
            "root_ref": ref,
            "pack_oid": pack_hex,
            "chain_before": chain_before,
            "chain_after": self._pack_chain_depth(pack_hex),
            "pack_oids": [pack_hex],
        }

    def _flush_pack_nodes_to_cas(self) -> None:
        if not self._pack_nodes:
            return
        buffered = self._pack_nodes
        self._pack_nodes = {}
        for key, raw in buffered.items():
            self._put_node_bytes(key, raw, pack=False, count=False)

    def _materialize_packed_nodes(self) -> None:
        """Flush packed nodes into CAS.

        §3.8 follow-up: a v3 root does not carry ``node_pack_oids``, so writing a
        non-pack root on top of a v4 base must first copy every node that only
        lives inside the old packs -- otherwise the new root references objects
        that no root can reach on restart (``CUI-E-202``).
        """

        if not self._packed_nodes:
            return
        packed = self._packed_nodes
        self._packed_nodes = {}
        self._loaded_packs.clear()
        for key, raw in packed.items():
            self._put_node_bytes(key, raw, pack=False, count=False)

    def _load_pack(self, pack_oid: str) -> dict[str, bytes]:
        key = _strip_oid(pack_oid)
        if key in self._loaded_packs:
            return self._packed_nodes
        raw = self._cas_get(key)
        if _sha256_hex(raw) != key:
            raise CuiError("CUI-E-230", "node pack hash mismatch", field="oid")
        obj = cbor.loads(raw)
        if not isinstance(obj, dict):
            raise CuiError("CUI-E-220", "node pack must decode to a map")
        prev_pack = obj.get("prev")
        for oid_hex, node_raw in obj.items():
            if oid_hex == "prev":
                continue
            oid = _strip_oid(str(oid_hex))
            if len(oid) != 64:
                raise CuiError("CUI-E-220", "node pack key is not a node oid")
            # Lazy: the per-node hash is verified by ``_load_node`` on first
            # use; the pack itself is already authenticated by ``sha256``.
            self._packed_nodes[oid] = bytes(node_raw)
        self._loaded_packs.add(key)
        if prev_pack is not None:
            prev_hex = bytes(prev_pack).hex()
            # Load the older packs first; each level memoises its own depth.
            self._load_pack(prev_hex)
            if _pack_depth_cache_enabled() and key not in self._pack_depths:
                prev_depth = self._pack_depths.get(prev_hex)
                if prev_depth is None:
                    prev_depth = self._pack_chain_depth(prev_hex)
                self._remember_pack_depth(key, prev_depth + 1)
        elif _pack_depth_cache_enabled() and key not in self._pack_depths:
            self._remember_pack_depth(key, 1)
        return self._packed_nodes

    def _cache_node(self, key: str, node: Any) -> None:
        if self._node_cache_capacity <= 0:
            return
        self._node_cache[key] = node
        self._node_cache.move_to_end(key)
        while len(self._node_cache) > self._node_cache_capacity:
            self._node_cache.popitem(last=False)

    def _load_node(self, oid: str, expected_types: Sequence[str] | None = None) -> Any:
        key = _strip_oid(oid)
        if self._node_cache_capacity > 0:
            cached = self._node_cache.get(key)
            if cached is not None:
                self._node_cache.move_to_end(key)
                self._node_cache_hits += 1
                if expected_types is not None and cached.TYPE not in expected_types:
                    raise CuiError(
                        "CUI-E-220",
                        "unexpected node type",
                        details={"expected": list(expected_types), "actual": cached.TYPE},
                    )
                return cached
            self._node_cache_misses += 1
        self._load_node_calls += 1
        data = self._get_node_bytes(key)
        node = decode_node(data)
        if node.TYPE in ("root", "shardvector"):
            # Both are plain ``sha256(canonical_bytes)`` content-addressed nodes.
            if _sha256_hex(data) != key:
                raise CuiError("CUI-E-230", "node hash mismatch", field="oid")
        else:
            if node.node_hash().hex() != key:
                raise CuiError("CUI-E-230", "node hash mismatch", field="oid")
        if expected_types is not None and node.TYPE not in expected_types:
            raise CuiError(
                "CUI-E-220",
                "unexpected node type",
                details={"expected": list(expected_types), "actual": node.TYPE},
            )
        self._cache_node(key, node)
        return node

    # ------------------------------------------------------------------
    # node writers
    # ------------------------------------------------------------------
    def _write_leaf(
        self, path: str, entry: Mapping[str, Any], entry_bytes: bytes | None = None
    ) -> str:
        # WP-09 follow-up: entries reaching the writer are already normalized
        # (build/apply normalize, nodes re-normalize on decode).  Prefer the
        # nodes-layer fast constructor when present; otherwise keep the exact
        # legacy path so behaviour is unchanged without it.
        factory = getattr(Leaf, "from_normalized", None)
        if callable(factory):
            node = factory(path, entry, entry_bytes)
        else:
            node = Leaf(path, entry)
        key = node.node_hash().hex()
        self._put_node_bytes(key, node.canonical_bytes())
        self._cache_node(key, node)
        return key

    def _write_internal(
        self,
        depth: int,
        children: Mapping[int, bytes],
        subtree_count: int,
        subtree_bytes: int,
    ) -> str:
        node = Internal.from_children(depth, children, subtree_count, subtree_bytes)
        key = node.node_hash().hex()
        self._put_node_bytes(key, node.canonical_bytes())
        self._cache_node(key, node)
        return key

    def _write_bucket_encoded(
        self,
        ordered: Sequence[tuple[str, Mapping[str, Any]]],
        entry_bytes: Sequence[bytes],
        depth: int,
    ) -> str:
        factory = getattr(CollisionBucket, "from_normalized", None)
        if callable(factory):
            node = factory(ordered, depth, entry_bytes)
        else:  # pragma: no cover - nodes layer without the fast constructor
            node = CollisionBucket(tuple(ordered), depth)
        key = node.node_hash().hex()
        self._put_node_bytes(key, node.canonical_bytes())
        self._cache_node(key, node)
        return key

    def _write_bucket(
        self, entries: Mapping[str, Mapping[str, Any]], depth: int = MAX_DEPTH
    ) -> str:
        if len(entries) > BUCKET_MAX:
            raise CuiError("CUI-E-214", "collision bucket overflow", details={"size": len(entries)})
        ordered = tuple(sorted(entries.items(), key=lambda item: item[0].encode("utf-8")))
        return self._write_bucket_plain(ordered, depth)

    def _write_bucket_plain(
        self, ordered: Sequence[tuple[str, Mapping[str, Any]]], depth: int
    ) -> str:
        factory = getattr(CollisionBucket, "from_normalized", None)
        node = factory(ordered, depth) if callable(factory) else CollisionBucket(tuple(ordered), depth)
        key = node.node_hash().hex()
        self._put_node_bytes(key, node.canonical_bytes())
        self._cache_node(key, node)
        return key

    def _write_shard(
        self, shard_key: int, root_hash: bytes, count: int, size: int, version: int = 1
    ) -> str:
        node = ShardRoot(shard_key, root_hash, count, size, version)
        key = node.node_hash().hex()
        self._put_node_bytes(key, node.canonical_bytes())
        self._cache_node(key, node)
        return key

    def _write_shardnode(self, level: int, left: bytes, right: bytes) -> bytes:
        node = ShardTreeNode(level, left, right)
        key = node.node_hash()
        self._put_node_bytes(key.hex(), node.canonical_bytes())
        self._cache_node(key.hex(), node)
        return key

    def _write_shard_vector(
        self,
        leaves: Sequence[bytes],
        descriptors: Sequence[tuple[int, bytes, int, int, int]] = (),
    ) -> bytes:
        factory = getattr(ShardVector, "from_normalized", None)
        if callable(factory):
            node = factory(leaves, descriptors)
        else:  # pragma: no cover - nodes layer without the fast constructor
            node = ShardVector(tuple(leaves), tuple(descriptors))
        key = node.node_hash()
        self._put_node_bytes(key.hex(), node.canonical_bytes())
        self._cache_node(key.hex(), node)
        return key

    def _write_root(self, node: RootNode) -> str:
        oid = node.root_oid()
        self._put_node_bytes(oid, node.canonical_bytes(), pack=False)
        self._roots_by_hash[node.global_root_hash.hex()] = oid
        return oid

    def _make_root_ref(self, node: RootNode, root_oid: str) -> RootRef:
        return RootRef(
            root_hash=node.global_root_hash.hex(),
            root_oid=root_oid,
            generation=node.generation,
            shard_manifest_oid=root_oid,
            root_struct_version=node.root_struct_version,
            hash_alg_id=node.hash_alg_id,
            serialization_version=node.serialization_version,
            shard_tree_format_version=node.shard_tree_format_version,
            shard_count=node.shard_count,
            shard_merkle_root=node.shard_merkle_root.hex(),
            total_entry_count=node.total_entry_count,
            total_bytes=node.total_bytes,
        )

    def _resolve_root(self, root: RootRef | Mapping[str, Any] | str | None) -> tuple[RootNode | None, str | None]:
        if root is None:
            return None, None
        expected: str | None = None
        if isinstance(root, RootRef):
            root_oid = _strip_oid(root.root_oid)
            expected = _strip_oid(root.root_hash)
        elif isinstance(root, Mapping):
            raw_oid = root.get("root_oid") or root.get("root_hash")
            if raw_oid is None:
                raise CuiError("CUI-E-100", "root reference has no oid", field="root")
            root_oid = _strip_oid(raw_oid)
            raw_hash = root.get("root_hash")
            expected = _strip_oid(raw_hash) if raw_hash is not None else None
        elif isinstance(root, str):
            text = _strip_oid(root)
            if text in self._roots_by_hash:
                root_oid = self._roots_by_hash[text]
                expected = text
            else:
                root_oid = text
        else:
            raise CuiError("CUI-E-100", "unsupported root reference", field="root")

        data = self._get_node_bytes(root_oid)
        if _sha256_hex(data) != root_oid:
            raise CuiError("CUI-E-213", "root oid does not match bytes", field="root")
        node = RootNode.decode(data)
        if expected is not None and node.global_root_hash.hex() != expected:
            raise CuiError("CUI-E-213", "root hash does not match reference", field="root")
        self._roots_by_hash[node.global_root_hash.hex()] = root_oid
        if node.node_pack_oids:
            for pack_oid in node.node_pack_oids:
                self._load_pack(pack_oid.hex())
        return node, root_oid

    # ------------------------------------------------------------------
    # shard tree helpers
    # ------------------------------------------------------------------
    def _shard_children_for_range(self, level: int, index: int, node_hash: bytes) -> tuple[bytes, bytes]:
        empty = hashes.empty_shard_subtree(level, index)
        if node_hash == empty:
            return (
                hashes.empty_shard_subtree(level - 1, 2 * index),
                hashes.empty_shard_subtree(level - 1, 2 * index + 1),
            )
        node = self._load_node(node_hash.hex(), ("shardnode",))
        if node.level != level:
            raise CuiError("CUI-E-220", "shard tree level mismatch", details={"level": level})
        return node.left, node.right

    def _shard_leaf_hash(self, root_node: RootNode | None, shard_key: int) -> bytes | None:
        if root_node is None:
            return None
        if self._root_has_vector(root_node):
            leaf = self._load_shard_vector(root_node).leaves[shard_key]
            return None if leaf == hashes.empty_shard_leaf(shard_key) else leaf
        return self._shard_leaf_hash_v1(root_node, shard_key)

    def _shard_leaf_hash_v1(self, root_node: RootNode, shard_key: int) -> bytes | None:
        current = root_node.shard_merkle_root
        for level in range(SHARD_MERKLE_DEPTH, 0, -1):
            index = shard_key >> level
            if current == hashes.empty_shard_subtree(level, index):
                return None
            node = self._load_node(current.hex(), ("shardnode",))
            if node.level != level:
                raise CuiError("CUI-E-220", "shard tree level mismatch", details={"level": level})
            if (shard_key >> (level - 1)) & 1:
                current = node.right
            else:
                current = node.left
        if current == hashes.empty_shard_leaf(shard_key):
            return None
        return current

    # ------------------------------------------------------------------
    # ShardVector helpers (WP-09 §3.4 v2 / §3.6 v3)
    # ------------------------------------------------------------------
    @staticmethod
    def _root_has_vector(node: RootNode | None) -> bool:
        return (
            node is not None
            and node.shard_vector_oid is not None
            and node.shard_tree_format_version
            in (
                SHARD_TREE_FORMAT_VERSION_VECTOR,
                SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
                SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
            )
        )

    @staticmethod
    def _root_uses_descriptors(node: RootNode | None) -> bool:
        return (
            node is not None
            and node.shard_tree_format_version
            in (
                SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
                SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
            )
            and node.shard_vector_oid is not None
        )

    def _load_shard_vector(self, node: RootNode) -> ShardVector:
        oid = node.shard_vector_oid
        if oid is None:
            raise CuiError(
                "CUI-E-220", "vector root has no shard vector", field="shard_vector_oid"
            )
        return self._load_node(oid.hex(), ("shardvector",))

    def _shard_leaves(self, node: RootNode | None) -> list[bytes]:
        if node is None:
            return [hashes.empty_shard_leaf(index) for index in range(SHARD_COUNT_FIXED)]
        if self._root_has_vector(node):
            return list(self._load_shard_vector(node).leaves)
        return self._collect_shard_leaves(node)

    def _collect_shard_leaves(self, node: RootNode) -> list[bytes]:
        """Materialise 256 leaves from a v1 shardnode tree (cached reads only)."""

        leaves = [hashes.empty_shard_leaf(index) for index in range(SHARD_COUNT_FIXED)]
        for shard_key in range(SHARD_COUNT_FIXED):
            leaf = self._shard_leaf_hash_v1(node, shard_key)
            if leaf is not None:
                leaves[shard_key] = leaf
        return leaves

    def _shard_descriptors(
        self, node: RootNode | None
    ) -> dict[int, tuple[bytes, int, int, int]]:
        """``key -> (hamt_root, count, size, struct_version)`` for any root version."""

        if node is None or node.total_entry_count == 0:
            return {}
        if self._root_uses_descriptors(node):
            return self._load_shard_vector(node).descriptor_map()
        descriptors: dict[int, tuple[bytes, int, int, int]] = {}
        leaves = self._shard_leaves(node)
        for shard_key, leaf in enumerate(leaves):
            if leaf == hashes.empty_shard_leaf(shard_key):
                continue
            shard = self._load_shard(leaf, shard_key)
            descriptors[shard_key] = (
                shard.shard_root_hash,
                shard.entry_count,
                shard.subtree_bytes,
                shard.shard_struct_version,
            )
        return descriptors

    def _descriptor_shard(self, node: RootNode, shard_key: int) -> ShardRoot:
        descriptor = self._load_shard_vector(node).descriptor_map().get(shard_key)
        if descriptor is None:
            raise CuiError(
                "CUI-E-212", "shard has no descriptor", details={"shard_key": shard_key}
            )
        return ShardRoot(shard_key, descriptor[0], descriptor[1], descriptor[2], descriptor[3])

    def _shard_for(self, node: RootNode, shard_key: int, leaf: bytes) -> ShardRoot:
        if self._root_uses_descriptors(node):
            return self._descriptor_shard(node, shard_key)
        return self._load_shard(leaf, shard_key)

    @staticmethod
    def _leaves_from_descriptors(
        descriptors: Mapping[int, tuple[bytes, int, int, int]]
    ) -> list[bytes]:
        leaves = [hashes.empty_shard_leaf(index) for index in range(SHARD_COUNT_FIXED)]
        for shard_key, (root_hash, count, size, version) in descriptors.items():
            leaves[shard_key] = hashes.h_shard(shard_key, root_hash, count, size, version)
        return leaves

    @staticmethod
    def _merkle_from_leaves(leaves: Sequence[bytes]) -> bytes:
        level = list(leaves)
        for depth in range(1, SHARD_MERKLE_DEPTH + 1):
            level = [
                hashes.h_shardnode(depth, level[2 * index], level[2 * index + 1])
                for index in range(len(level) // 2)
            ]
        return level[0]

    @staticmethod
    def _shard_siblings_from_leaves(leaves: Sequence[bytes], shard_key: int) -> list[bytes]:
        levels: list[list[bytes]] = [list(leaves)]
        for depth in range(1, SHARD_MERKLE_DEPTH + 1):
            previous = levels[-1]
            levels.append(
                [
                    hashes.h_shardnode(depth, previous[2 * index], previous[2 * index + 1])
                    for index in range(len(previous) // 2)
                ]
            )
        return [
            levels[level - 1][(shard_key >> (level - 1)) ^ 1]
            for level in range(1, SHARD_MERKLE_DEPTH + 1)
        ]

    def _load_shard(self, leaf_hash: bytes, shard_key: int) -> ShardRoot:
        node = self._load_node(leaf_hash.hex(), ("shard",))
        if node.shard_key != shard_key:
            raise CuiError("CUI-E-212", "shard root key mismatch", details={"shard_key": shard_key})
        if node.node_hash() != leaf_hash:
            raise CuiError("CUI-E-212", "shard root hash mismatch", details={"shard_key": shard_key})
        return node

    def _build_shard_tree(self, leaves: Mapping[int, bytes]) -> bytes:
        if not leaves:
            return hashes.EMPTY_SHARD_MERKLE_ROOT
        keys = sorted(leaves)
        return self._build_shard_node(SHARD_MERKLE_DEPTH, 0, 0, SHARD_COUNT_FIXED, leaves, keys)

    def _build_shard_node(
        self,
        level: int,
        index: int,
        lo: int,
        hi: int,
        leaves: Mapping[int, bytes],
        keys: Sequence[int],
    ) -> bytes:
        if level == 0:
            return leaves.get(lo, hashes.empty_shard_leaf(lo))
        pos = bisect.bisect_left(keys, lo)
        if pos >= len(keys) or keys[pos] >= hi:
            return hashes.empty_shard_subtree(level, index)
        mid = (lo + hi) // 2
        left = self._build_shard_node(level - 1, 2 * index, lo, mid, leaves, keys)
        right = self._build_shard_node(level - 1, 2 * index + 1, mid, hi, leaves, keys)
        return self._write_shardnode(level, left, right)

    def _update_shard_tree(self, old_root: bytes, changed: Mapping[int, bytes]) -> bytes:
        items = sorted(changed.items(), key=lambda item: item[0])
        new_root, _ = self._update_shard_node(SHARD_MERKLE_DEPTH, 0, 0, SHARD_COUNT_FIXED, items, old_root)
        return new_root

    def _update_shard_node(
        self,
        level: int,
        index: int,
        lo: int,
        hi: int,
        items: Sequence[tuple[int, bytes]],
        old_hash: bytes,
    ) -> tuple[bytes, int]:
        if not items:
            return old_hash, 0
        if level == 0:
            return items[0][1], 0
        mid = (lo + hi) // 2
        left_items = [item for item in items if item[0] < mid]
        right_items = [item for item in items if item[0] >= mid]
        left_old, right_old = self._shard_children_for_range(level, index, old_hash)
        left_new = left_old
        right_new = right_old
        if left_items:
            left_new, _ = self._update_shard_node(level - 1, 2 * index, lo, mid, left_items, left_old)
        if right_items:
            right_new, _ = self._update_shard_node(level - 1, 2 * index + 1, mid, hi, right_items, right_old)
        empty_left = hashes.empty_shard_subtree(level - 1, 2 * index)
        empty_right = hashes.empty_shard_subtree(level - 1, 2 * index + 1)
        if left_new == empty_left and right_new == empty_right:
            return hashes.empty_shard_subtree(level, index), 1
        if left_new == left_old and right_new == right_old:
            self._reused_nodes += 1
            return old_hash, 0
        return self._write_shardnode(level, left_new, right_new), 1

    def _shard_path(self, merkle_root: bytes, shard_key: int) -> tuple[bytes | None, list[bytes]]:
        siblings: dict[int, bytes] = {}
        current = merkle_root
        for level in range(SHARD_MERKLE_DEPTH, 0, -1):
            index = shard_key >> level
            if current == hashes.empty_shard_subtree(level, index):
                for lower in range(level, 0, -1):
                    sibling_index = (shard_key >> (lower - 1)) ^ 1
                    siblings[lower] = hashes.empty_shard_subtree(lower - 1, sibling_index)
                ordered = [siblings[level] for level in range(1, SHARD_MERKLE_DEPTH + 1)]
                return None, ordered
            node = self._load_node(current.hex(), ("shardnode",))
            if node.level != level:
                raise CuiError("CUI-E-220", "shard tree level mismatch", details={"level": level})
            if (shard_key >> (level - 1)) & 1:
                current, sibling = node.right, node.left
            else:
                current, sibling = node.left, node.right
            siblings[level] = sibling
        if current == hashes.empty_shard_leaf(shard_key):
            return None, [siblings[level] for level in range(1, SHARD_MERKLE_DEPTH + 1)]
        return current, [siblings[level] for level in range(1, SHARD_MERKLE_DEPTH + 1)]

    # ------------------------------------------------------------------
    # HAMT build / update / read
    # ------------------------------------------------------------------
    def _build_hamt(
        self,
        records: Sequence[tuple[str, Mapping[str, Any], bytes, tuple[int, ...]]],
        depth: int,
        compact: bool = False,
        entry_bytes: Mapping[str, bytes] | None = None,
    ) -> tuple[str | None, int, int]:
        if not records:
            return None, 0, 0
        if compact and len(records) == 1:
            path, entry, _record_digest, _record_slots = records[0]
            cached = None if entry_bytes is None else entry_bytes.get(path)
            return self._write_leaf(path, entry, cached), 1, entry_size(entry)
        if compact and len(records) <= BUCKET_MAX and _shallow_bucket_enabled():
            # §3.7 (opt-in): a compact fragment of 2..64 entries lives in one
            # shallow bucket node at the current depth (no internal fan-out).
            count = len(records)
            size = sum(entry_size(entry) for _path, entry, _record_digest, _record_slots in records)
            if entry_bytes is not None:
                ordered = sorted(
                    ((path, entry) for path, entry, _d, _s in records),
                    key=lambda item: item[0].encode("utf-8"),
                )
                aligned = [entry_bytes[path] for path, _entry in ordered]
                return self._write_bucket_encoded(ordered, aligned, depth), count, size
            entries = {path: entry for path, entry, _record_digest, _record_slots in records}
            return self._write_bucket(entries, depth), count, size
        if depth == MAX_DEPTH:
            count = len(records)
            size = sum(entry_size(entry) for _path, entry, _record_digest, _record_slots in records)
            if count == 1:
                path, entry, _record_digest, _record_slots = records[0]
                cached = None if entry_bytes is None else entry_bytes.get(path)
                return self._write_leaf(path, entry, cached), 1, size
            if count > BUCKET_MAX:
                raise CuiError("CUI-E-214", "collision bucket overflow", details={"size": count})
            if entry_bytes is not None:
                ordered = sorted(
                    ((path, entry) for path, entry, _d, _s in records),
                    key=lambda item: item[0].encode("utf-8"),
                )
                aligned = [entry_bytes[path] for path, _entry in ordered]
                return self._write_bucket_encoded(ordered, aligned, depth), count, size
            entries = {path: entry for path, entry, _record_digest, _record_slots in records}
            return self._write_bucket(entries, depth), count, size
        groups: dict[int, list[tuple[str, Mapping[str, Any], bytes, tuple[int, ...]]]] = {}
        for record in records:
            groups.setdefault(record[3][depth], []).append(record)
        children: dict[int, bytes] = {}
        count = 0
        size = 0
        for slot in sorted(groups):
            child_hash, child_count, child_size = self._build_hamt(groups[slot], depth + 1, compact)
            if child_hash is not None:
                children[slot] = bytes.fromhex(child_hash)
                count += child_count
                size += child_size
        key = self._write_internal(depth, children, count, size)
        return key, count, size

    def _update_terminal(
        self,
        old_node: Any | None,
        old_hash: bytes | None,
        depth: int,
        updates: Mapping[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]],
        compact: bool,
    ) -> tuple[str | None, int, int, int, int, bool]:
        entries: dict[str, Mapping[str, Any]] = {}
        encoded: dict[str, bytes] = {}
        old_size = 0
        if old_node is not None:
            if old_node.TYPE == "leaf":
                entries = {old_node.path: old_node.entry}
                old_size = entry_size(old_node.entry)
                encoded = {old_node.path: old_node._entry_bytes}
            else:
                for (path, entry), entry_bytes in zip(old_node.entries, old_node._entry_bytes):
                    entries[path] = entry
                    encoded[path] = entry_bytes
                    old_size += entry_size(entry)
        old_count = len(entries)
        new_size = old_size
        changed = False
        for path, (entry, _update_digest, _update_slots) in updates.items():
            if entry is None:
                if path in entries:
                    new_size -= entry_size(entries[path])
                    del entries[path]
                    encoded.pop(path, None)
                    changed = True
            else:
                previous = entries.get(path)
                if previous is None:
                    entries[path] = entry
                    encoded[path] = cbor.dumps(entry)
                    new_size += entry_size(entry)
                    changed = True
                elif previous != entry:
                    new_size += entry_size(entry) - entry_size(previous)
                    entries[path] = entry
                    encoded[path] = cbor.dumps(entry)
                    changed = True
        if not changed:
            if old_hash is None or old_hash == _EMPTY_HAMT_ROOT:
                return None, old_count, old_size, old_count, old_size, False
            return old_hash.hex(), old_count, old_size, old_count, old_size, False
        if not entries:
            return None, 0, 0, old_count, old_size, True
        if len(entries) == 1:
            path, entry = next(iter(entries.items()))
            if compact:
                return (
                    self._write_leaf(path, entry, encoded.get(path)),
                    1,
                    new_size,
                    old_count,
                    old_size,
                    True,
                )
            digest = _digest(path)
            records = [(path, entry, digest, _slots_of(digest))]
            root_hash, count, size = self._build_hamt(
                records, depth, compact=False, entry_bytes=encoded
            )
            return root_hash, count, size, old_count, old_size, True
        if compact and len(entries) <= BUCKET_MAX and _shallow_bucket_enabled():
            ordered = tuple(sorted(entries.items(), key=lambda item: item[0].encode("utf-8")))
            aligned = [encoded[path] for path, _entry in ordered]
            return (
                self._write_bucket_encoded(ordered, aligned, depth),
                len(entries),
                new_size,
                old_count,
                old_size,
                True,
            )
        records = []
        for path, entry in entries.items():
            digest = _digest(path)
            records.append((path, entry, digest, _slots_of(digest)))
        root_hash, count, size = self._build_hamt(
            records, depth, compact=compact, entry_bytes=encoded
        )
        return root_hash, count, size, old_count, old_size, True

    def _collapse_to_leaf(self, node_hash: bytes) -> str | None:
        """Follow a single-child chain down to its terminal leaf (compact trees)."""

        current = node_hash
        for _ in range(MAX_DEPTH + 1):
            node = self._load_node(current.hex(), ("internal", "leaf", "bucket"))
            if node.TYPE == "leaf":
                return current.hex()
            if node.TYPE == "bucket":
                return None
            children = node.children_map()
            if len(children) != 1:
                return None
            current = next(iter(children.values()))
        return None

    def _update_hamt(
        self,
        old_hash: bytes | None,
        depth: int,
        updates: Mapping[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]],
        compact: bool = False,
    ) -> tuple[str | None, int, int, int, int, bool]:
        old_node: Any | None = None
        if old_hash is not None and old_hash != _EMPTY_HAMT_ROOT:
            old_node = self._load_node(old_hash.hex(), ("internal", "leaf", "bucket"))
        if old_node is None or old_node.TYPE in ("leaf", "bucket"):
            return self._update_terminal(old_node, old_hash, depth, updates, compact)

        if old_node.depth != depth:
            raise CuiError("CUI-E-220", "HAMT depth mismatch", details={"depth": depth})
        # ``children_map()`` may be node-owned (nodes layer caches it), so treat it
        # as read-only and copy lazily only when a slot actually changes.  Slot
        # keys in ``groups`` are unique, so reads always see the original child.
        old_children = old_node.children_map()
        old_child_count = len(old_children)
        old_count = old_node.subtree_count
        old_size = old_node.subtree_bytes

        groups: dict[int, dict[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]]] = {}
        for path, payload in updates.items():
            groups.setdefault(payload[2][depth], {})[path] = payload

        children: dict[int, bytes] | None = None
        delta_count = 0
        delta_size = 0
        changed = False
        for slot in sorted(groups):
            child_old = old_children.get(slot)
            child_hash, child_count, child_size, prior_count, prior_size, child_changed = self._update_hamt(
                child_old, depth + 1, groups[slot], compact
            )
            delta_count += child_count - prior_count
            delta_size += child_size - prior_size
            if child_changed:
                changed = True
            if child_hash is None:
                if children is None:
                    children = dict(old_children)
                children.pop(slot, None)
            else:
                child_bytes = bytes.fromhex(child_hash)
                if child_bytes != child_old:
                    if children is None:
                        children = dict(old_children)
                    children[slot] = child_bytes
        if not changed:
            if old_hash is None or old_hash == _EMPTY_HAMT_ROOT:
                return None, old_count, old_size, old_count, old_size, False
            return old_hash.hex(), old_count, old_size, old_count, old_size, False
        self._reused_nodes += max(0, old_child_count - len(groups))
        new_count = old_count + delta_count
        new_size = old_size + delta_size
        if children is None:
            children = dict(old_children)
        if not children:
            return None, 0, 0, old_count, old_size, True
        if compact and new_count == 1 and len(children) == 1:
            collapsed = self._collapse_to_leaf(next(iter(children.values())))
            if collapsed is not None:
                return collapsed, new_count, new_size, old_count, old_size, True
        if compact and 2 <= new_count <= BUCKET_MAX and _shallow_bucket_enabled():
            # §3.7 (opt-in): an internal subtree that fits in one bucket collapses
            # shallow bucket at this depth (canonical compact form).
            merged_entries: dict[str, Mapping[str, Any]] = {}
            for child_bytes in children.values():
                merged_entries.update(self._walk_hamt(child_bytes))
            if len(merged_entries) == new_count:
                return (
                    self._write_bucket(merged_entries, depth),
                    new_count,
                    new_size,
                    old_count,
                    old_size,
                    True,
                )
        key = self._write_internal(depth, children, new_count, new_size)
        return key, new_count, new_size, old_count, old_size, True

    def _hamt_get(
        self,
        root_hash: bytes,
        canonical: str,
        slots: tuple[int, ...],
        base: int = 0,
    ) -> Mapping[str, Any] | None:
        current = root_hash
        for depth in range(base, MAX_DEPTH):
            if current == _EMPTY_HAMT_ROOT:
                return None
            node = self._load_node(current.hex(), ("internal", "leaf", "bucket"))
            if node.TYPE != "internal":
                return self._terminal_lookup(node, canonical)
            if node.depth != depth:
                raise CuiError("CUI-E-220", "HAMT depth mismatch", details={"depth": depth})
            child = node.children_map().get(slots[depth])
            if child is None:
                return None
            current = child
        if current == _EMPTY_HAMT_ROOT:
            return None
        terminal = self._load_node(current.hex(), ("leaf", "bucket"))
        return self._terminal_lookup(terminal, canonical)

    @staticmethod
    def _terminal_lookup(node: Any, canonical: str) -> Mapping[str, Any] | None:
        if node.TYPE == "leaf":
            return dict(node.entry) if node.path == canonical else None
        for path, entry in node.entries:
            if path == canonical:
                return dict(entry)
        return None

    @staticmethod
    def _shard_base(shard: ShardRoot) -> int:
        """Depth of the shard's HAMT root: v2 compact shards start at depth 1."""

        if shard.shard_struct_version == SHARD_STRUCT_VERSION_COMPACT:
            return 1
        return 0

    def _shard_compact_flag(
        self,
        old_root_hash: bytes,
        old_count: int,
        updates: Mapping[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]],
        base: int = 0,
    ) -> bool:
        """WP-09: only compact shards that end up with >=2 entries.

        A one-entry shard keeps the legacy full-depth materialisation, so the
        flag stays off unless the update itself can push the shard to >=2.
        """

        if not _compact_enabled():
            return False
        if old_count >= 2:
            return True
        potential = old_count
        for path, (entry, _update_digest, slots) in updates.items():
            if entry is None:
                continue
            if old_count and self._hamt_get(old_root_hash, path, slots, base) is not None:
                continue
            potential += 1
        return potential >= 2

    def _rebuild_shard_hamt(
        self,
        old_root_hash: bytes,
        updates: Mapping[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]],
        *,
        start_depth: int = 0,
        compact: bool = False,
    ) -> tuple[str | None, int, int]:
        merged = self._walk_hamt(old_root_hash) if old_root_hash != _EMPTY_HAMT_ROOT else {}
        merged = {path: dict(entry) for path, entry in merged.items()}
        for path, (entry, _update_digest, _update_slots) in updates.items():
            if entry is None:
                merged.pop(path, None)
            else:
                merged[path] = entry
        if not merged:
            return None, 0, 0
        records = []
        for path, entry in merged.items():
            digest = _digest(path)
            records.append((path, entry, digest, _slots_of(digest)))
        if len(records) == 1:
            # Single-entry shards always stay v1 full-depth.
            return self._build_hamt(records, 0, compact=False)
        return self._build_hamt(records, start_depth, compact=compact)

    def _rebuild_single_full_depth(self, root_hash: str) -> tuple[str | None, int, int]:
        entries = self._walk_hamt(bytes.fromhex(root_hash))
        if len(entries) != 1:
            size = sum(entry_size(entry) for entry in entries.values())
            return root_hash, len(entries), size
        path, entry = next(iter(entries.items()))
        digest = _digest(path)
        return self._build_hamt([(path, entry, digest, _slots_of(digest))], 0, compact=False)

    def _walk_hamt(self, root_hash: bytes) -> dict[str, Mapping[str, Any]]:
        out: dict[str, Mapping[str, Any]] = {}
        if root_hash == _EMPTY_HAMT_ROOT:
            return out

        def visit(node_hash: bytes) -> None:
            node = self._load_node(node_hash.hex(), ("internal", "leaf", "bucket"))
            if node.TYPE == "internal":
                for child in node.children:
                    visit(child)
            elif node.TYPE == "leaf":
                out[node.path] = dict(node.entry)
            else:
                for path, entry in node.entries:
                    out[path] = dict(entry)

        visit(root_hash)
        return out

    def _shard_entries(self, root_node: RootNode | None, shard_key: int) -> dict[str, Mapping[str, Any]]:
        if root_node is None:
            return {}
        leaf = self._shard_leaf_hash(root_node, shard_key)
        if leaf is None:
            return {}
        shard = self._shard_for(root_node, shard_key, leaf)
        return self._walk_hamt(shard.shard_root_hash)

    def _get_entry(self, root_node: RootNode | None, canonical: str) -> Mapping[str, Any] | None:
        if root_node is None:
            return None
        digest = _digest(canonical)
        shard_key = digest[0]
        slots = _slots_of(digest)
        leaf = self._shard_leaf_hash(root_node, shard_key)
        if leaf is None:
            return None
        shard = self._shard_for(root_node, shard_key, leaf)
        return self._hamt_get(
            shard.shard_root_hash, canonical, slots, self._shard_base(shard)
        )

    # ------------------------------------------------------------------
    # public API
    # ------------------------------------------------------------------
    def empty(self) -> RootRef:
        if self._empty_ref is None:
            self._empty_ref = self.build({}, generation=0)
        return self._empty_ref

    def empty_root(self) -> str:
        return self.empty().root_hash

    def build(
        self,
        entries: Mapping[str, Mapping[str, Any]] | Iterable[tuple[str, Mapping[str, Any]]],
        generation: int = 1,
        prev_root_hash: str | bytes | None = None,
    ) -> RootRef:
        items = list(entries.items()) if isinstance(entries, Mapping) else list(entries)
        normalized: dict[str, Mapping[str, Any]] = {}
        canonicals: list[str] = []
        for raw_path, raw_entry in items:
            norm = path_normalize(raw_path)
            entry = normalize_entry(raw_entry)
            if norm.canonical in normalized:
                if cbor.dumps(normalized[norm.canonical]) != cbor.dumps(entry):
                    raise CuiError(
                        "CUI-E-100",
                        "duplicate path with different entries",
                        field="path",
                        details={"path": norm.canonical},
                    )
                continue
            normalized[norm.canonical] = entry
            canonicals.append(norm.canonical)

        collisions = detect_case_collisions(canonicals)
        if collisions:
            raise CuiError("CUI-E-106", "path casefold collision", details={"groups": collisions})

        by_shard: dict[int, list[tuple[str, Mapping[str, Any], bytes, tuple[int, ...]]]] = {}
        for canonical, entry in normalized.items():
            digest = _digest(canonical)
            by_shard.setdefault(digest[0], []).append((canonical, entry, digest, _slots_of(digest)))

        shard_descriptors: dict[int, tuple[bytes, int, int, int]] = {}
        total_count = 0
        total_bytes = 0
        compact_enabled = _compact_enabled()
        pack_enabled = compact_enabled and _vector_enabled() and _node_pack_enabled()
        self._pack_nodes = {}
        self._pack_active = pack_enabled
        try:
            for shard_key in sorted(by_shard):
                records = by_shard[shard_key]
                if len(records) > SHARD_MAX_ENTRIES:
                    raise CuiError(
                        "CUI-E-225",
                        "shard exceeds SHARD_MAX_ENTRIES",
                        details={"shard_key": shard_key, "count": len(records)},
                    )
                compact_shard = compact_enabled and len(records) >= 2
                start_depth = 1 if compact_shard else 0
                root_hash, count, size = self._build_hamt(
                    records, start_depth, compact=compact_shard
                )
                if root_hash is None:
                    continue
                shard_version = SHARD_STRUCT_VERSION_COMPACT if compact_shard else 1
                shard_descriptors[shard_key] = (
                    bytes.fromhex(root_hash),
                    count,
                    size,
                    shard_version,
                )
                total_count += count
                total_bytes += size

            prev = (
                None
                if prev_root_hash is None
                else bytes32(prev_root_hash, "prev_root_hash")
            )
            if _vector_enabled() and total_count >= 2:
                leaves = self._leaves_from_descriptors(shard_descriptors)
                descriptor_list = [
                    (shard_key, root_hash, count, size, version)
                    for shard_key, (root_hash, count, size, version) in sorted(
                        shard_descriptors.items()
                    )
                ]
                merkle = self._merkle_from_leaves(leaves)
                vector_key = self._write_shard_vector(leaves, descriptor_list)
                if pack_enabled and total_count >= 3:
                    pack_oid = self._write_pack(None)
                else:
                    pack_oid = None
                if pack_oid is not None:
                    node = RootNode(
                        shard_merkle_root=merkle,
                        total_entry_count=total_count,
                        total_bytes=total_bytes,
                        generation=generation,
                        prev_root_hash=prev,
                        shard_vector_oid=vector_key,
                        node_pack_oids=(pack_oid,),
                        shard_tree_format_version=SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
                    )
                else:
                    self._flush_pack_nodes_to_cas()
                    node = RootNode(
                        shard_merkle_root=merkle,
                        total_entry_count=total_count,
                        total_bytes=total_bytes,
                        generation=generation,
                        prev_root_hash=prev,
                        shard_vector_oid=vector_key,
                        shard_tree_format_version=SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
                    )
            else:
                self._flush_pack_nodes_to_cas()
                self._pack_active = False
                shard_leaves: dict[int, bytes] = {}
                for shard_key, (root_hash, count, size, version) in shard_descriptors.items():
                    shard_oid = self._write_shard(shard_key, root_hash, count, size, version)
                    shard_leaves[shard_key] = bytes.fromhex(shard_oid)
                merkle = self._build_shard_tree(shard_leaves)
                node = RootNode(
                    shard_merkle_root=merkle,
                    total_entry_count=total_count,
                    total_bytes=total_bytes,
                    generation=generation,
                    prev_root_hash=prev,
                )
            oid = self._write_root(node)
            return self._make_root_ref(node, oid)
        finally:
            self._pack_active = False
            self._pack_nodes = {}

    def apply(
        self,
        base: RootRef | Mapping[str, Any] | str | None,
        deltas: Sequence[Mapping[str, Any]],
    ) -> dict[str, Any]:
        old_node, old_oid = self._resolve_root(base)
        updates: dict[str, tuple[Mapping[str, Any] | None, NormalizedPath]] = {}
        changed_order: list[str] = []

        for delta in deltas:
            if not isinstance(delta, Mapping):
                raise CuiError("CUI-E-100", "delta must be a map", field="delta")
            kind = str(delta.get("kind", "")).lower()
            norm = path_normalize(delta.get("path"))
            canonical = norm.canonical
            if kind == "unlink":
                entry = None
            elif kind == "symlink":
                entry = normalize_entry(
                    {
                        "kind": "symlink",
                        "mode": _delta_mode(delta, 0o777),
                        "target": delta.get("target", ""),
                    }
                )
            elif kind in ("add", "change"):
                if delta.get("entry") is not None:
                    entry = normalize_entry(delta["entry"])
                else:
                    data = delta.get("data")
                    if not isinstance(data, (bytes, bytearray, memoryview)):
                        raise CuiError(
                            "CUI-E-100",
                            "file delta requires bytes data or entry",
                            field="data",
                            details={"path": canonical},
                        )
                    blob = self._put_blob(bytes(data), codec=str(delta.get("codec", "raw")))
                    entry = normalize_entry(
                        {
                            "kind": "file",
                            "mode": _delta_mode(delta, 0o644),
                            "content_oid": blob.content_oid,
                            "object_oid": blob.oid,
                            "size": blob.size,
                        }
                    )
            else:
                raise CuiError("CUI-E-100", f"invalid delta kind: {kind!r}", field="kind")
            updates[canonical] = (entry, norm)
            changed_order.append(canonical)

        if not updates:
            if old_node is None:
                ref = self.empty()
            else:
                ref = self._make_root_ref(old_node, old_oid)
            return {
                "root_ref": ref,
                "root": ref,
                "changed_paths": [],
                "reused_nodes": 0,
                "written_nodes": 0,
            }

        self._written_nodes = 0
        self._reused_nodes = 0
        self._load_node_calls = 0
        self._node_cache_hits = 0
        self._node_cache_misses = 0
        pack_enabled = _compact_enabled() and _vector_enabled() and _node_pack_enabled()
        self._pack_nodes = {}
        self._pack_active = pack_enabled
        by_shard: dict[int, dict[str, tuple[Mapping[str, Any] | None, bytes, tuple[int, ...]]]] = {}
        for canonical, (entry, _norm) in updates.items():
            digest = _digest(canonical)
            by_shard.setdefault(digest[0], {})[canonical] = (entry, digest, _slots_of(digest))

        old_merkle = old_node.shard_merkle_root if old_node is not None else hashes.EMPTY_SHARD_MERKLE_ROOT
        old_total_count = old_node.total_entry_count if old_node is not None else 0
        old_total_bytes = old_node.total_bytes if old_node is not None else 0
        old_root_format = old_node.shard_tree_format_version if old_node is not None else 1
        old_leaves: list[bytes] | None = None
        if self._root_has_vector(old_node):
            old_leaves = list(self._load_shard_vector(old_node).leaves)
        old_descriptors: dict[int, tuple[bytes, int, int, int]] = {}
        if old_node is not None and _vector_enabled():
            # Needed to rebuild the vector/descriptors on v1→v3 / v2→v3 migration.
            old_descriptors = self._shard_descriptors(old_node)
        delta_count = 0
        delta_bytes = 0
        changed_descriptors: dict[int, tuple[bytes, int, int, int] | None] = {}

        for shard_key in sorted(by_shard):
            shard_updates = by_shard[shard_key]
            if old_leaves is not None:
                old_leaf: bytes | None = old_leaves[shard_key]
                if old_leaf == hashes.empty_shard_leaf(shard_key):
                    old_leaf = None
            else:
                old_leaf = self._shard_leaf_hash(old_node, shard_key)
            old_descriptor = old_descriptors.get(shard_key)
            if old_descriptor is None and old_node is not None and old_leaf is not None:
                # vector flag off (v1/v2 fallback): synthesise from the shard node
                old_shard_node = self._shard_for(old_node, shard_key, old_leaf)
                old_descriptor = (
                    old_shard_node.shard_root_hash,
                    old_shard_node.entry_count,
                    old_shard_node.subtree_bytes,
                    old_shard_node.shard_struct_version,
                )
            if old_descriptor is None:
                old_root_hash: bytes | None = _EMPTY_HAMT_ROOT
                old_count = 0
                old_size = 0
                old_version = 1
            else:
                old_root_hash = old_descriptor[0]
                old_count = old_descriptor[1]
                old_size = old_descriptor[2]
                old_version = old_descriptor[3]
            old_base = 1 if old_version == SHARD_STRUCT_VERSION_COMPACT else 0
            compact_flag = self._shard_compact_flag(
                old_root_hash, old_count, shard_updates, old_base
            )
            if compact_flag and old_count < 2:
                new_root_hash, new_count, new_size = self._rebuild_shard_hamt(
                    old_root_hash, shard_updates, start_depth=1, compact=True
                )
                prior_count = old_count
                prior_size = old_size
            elif compact_flag:
                # Target is a depth-1 compact shard (no depth-0 internal).
                if old_version == 1:
                    # A v1 shard root is a depth-0 internal with exactly one
                    # child (the shard key already fixed slot 0): unwrap it and
                    # update from depth 1, never rewriting depth 0.
                    root_node = self._load_node(
                        old_root_hash.hex(), ("internal", "leaf", "bucket")
                    )
                    old_child: bytes | None = None
                    if root_node.TYPE == "internal" and root_node.depth == 0:
                        children = root_node.children_map()
                        if len(children) == 1:
                            old_child = next(iter(children.values()))
                    if old_child is None:
                        new_root_hash, new_count, new_size = self._rebuild_shard_hamt(
                            old_root_hash, shard_updates, start_depth=1, compact=True
                        )
                        prior_count, prior_size = old_count, old_size
                    else:
                        new_root_hash, new_count, new_size, prior_count, prior_size, _changed = self._update_hamt(
                            old_child, 1, shard_updates, compact=True
                        )
                else:
                    new_root_hash, new_count, new_size, prior_count, prior_size, _changed = self._update_hamt(
                        old_root_hash, 1, shard_updates, compact=True
                    )
                if new_root_hash is not None and new_count == 1:
                    new_root_hash, new_count, new_size = self._rebuild_single_full_depth(new_root_hash)
            else:
                if old_version == SHARD_STRUCT_VERSION_COMPACT:
                    # v2 -> v1 fallback (``CUI_TREE_COMPACT=0``).
                    new_root_hash, new_count, new_size = self._rebuild_shard_hamt(
                        old_root_hash, shard_updates, start_depth=0, compact=False
                    )
                    prior_count, prior_size = old_count, old_size
                else:
                    new_root_hash, new_count, new_size, prior_count, prior_size, _changed = self._update_hamt(
                        old_root_hash, 0, shard_updates, compact=False
                    )
            if new_root_hash is None or new_root_hash == _EMPTY_HAMT_ROOT.hex():
                new_descriptor: tuple[bytes, int, int, int] | None = None
                new_count = 0
                new_size = 0
            else:
                target_version = (
                    SHARD_STRUCT_VERSION_COMPACT
                    if compact_flag and new_count >= 2
                    else 1
                )
                new_descriptor = (
                    bytes.fromhex(new_root_hash),
                    new_count,
                    new_size,
                    target_version,
                )
            delta_count += new_count - prior_count
            delta_bytes += new_size - prior_size
            if new_descriptor != old_descriptor:
                changed_descriptors[shard_key] = new_descriptor

        if old_descriptors:
            # Shards with no update keep their HAMT root: those subtrees are
            # reused wholesale (the vector node itself is rewritten).
            self._reused_nodes += max(0, len(old_descriptors) - len(by_shard))

        if not changed_descriptors:
            self._pack_active = False
            self._pack_nodes = {}
            ref = self._make_root_ref(old_node, old_oid) if old_node is not None else self.empty()
            return {
                "root_ref": ref,
                "root": ref,
                "changed_paths": sorted(set(changed_order)),
                "reused_nodes": self._reused_nodes,
                "written_nodes": self._written_nodes,
            }

        new_total_count = old_total_count + delta_count
        new_total_bytes = old_total_bytes + delta_bytes
        vector_target = _vector_enabled() and new_total_count >= 2
        prev = old_node.global_root_hash if old_node is not None else None
        generation = (old_node.generation if old_node is not None else 0) + 1
        if vector_target:
            descriptors = dict(old_descriptors)
            for shard_key, descriptor in changed_descriptors.items():
                if descriptor is None:
                    descriptors.pop(shard_key, None)
                else:
                    descriptors[shard_key] = descriptor
            leaves = self._leaves_from_descriptors(descriptors)
            descriptor_list = [
                (shard_key, root_hash, count, size, version)
                for shard_key, (root_hash, count, size, version) in sorted(
                    descriptors.items()
                )
            ]
            new_merkle = self._merkle_from_leaves(leaves)
            vector_key = self._write_shard_vector(leaves, descriptor_list)
            if pack_enabled and new_total_count >= 3:
                old_head = (
                    old_node.node_pack_oids[-1]
                    if old_node is not None and old_node.node_pack_oids
                    else None
                )
                # WP-08 retention: bound the ``prev`` chain.  When the next
                # pack would push it past ``CUI_TREE_PACK_MAX_CHAIN``, repack
                # the reachable node set once with no ``prev`` instead.
                if _pack_compaction_enabled() and (
                    self._pack_chain_depth(old_head) + 1 > _pack_max_chain()
                ):
                    compacted = self._rebuild_pack(vector_key.hex())
                    if compacted is not None:
                        pack_oid = bytes.fromhex(compacted)
                    else:
                        pack_oid = self._write_pack(old_head)
                else:
                    pack_oid = self._write_pack(old_head)
            else:
                pack_oid = None
            if pack_oid is not None:
                node = RootNode(
                    shard_merkle_root=new_merkle,
                    total_entry_count=new_total_count,
                    total_bytes=new_total_bytes,
                    generation=generation,
                    prev_root_hash=prev,
                    shard_vector_oid=vector_key,
                    node_pack_oids=(pack_oid,),
                    shard_tree_format_version=SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
                )
            else:
                self._flush_pack_nodes_to_cas()
                node = RootNode(
                    shard_merkle_root=new_merkle,
                    total_entry_count=new_total_count,
                    total_bytes=new_total_bytes,
                    generation=generation,
                    prev_root_hash=prev,
                    shard_vector_oid=vector_key,
                    shard_tree_format_version=SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
                )
        else:
            if self._pack_nodes:
                self._flush_pack_nodes_to_cas()
            self._pack_active = False
            if old_root_format == 1 and not old_descriptors:
                # Incremental v1: the shard-tree leaves are ShardRoot node oids.
                changed_shard_leaves: dict[int, bytes] = {}
                for shard_key, descriptor in changed_descriptors.items():
                    if descriptor is None:
                        changed_shard_leaves[shard_key] = hashes.empty_shard_leaf(shard_key)
                    else:
                        shard_oid = self._write_shard(shard_key, *descriptor)
                        changed_shard_leaves[shard_key] = bytes.fromhex(shard_oid)
                new_merkle = self._update_shard_tree(old_merkle, changed_shard_leaves)
            else:
                descriptors = dict(old_descriptors)
                if not descriptors and old_node is not None:
                    descriptors = self._shard_descriptors(old_node)
                for shard_key, descriptor in changed_descriptors.items():
                    if descriptor is None:
                        descriptors.pop(shard_key, None)
                    else:
                        descriptors[shard_key] = descriptor
                shard_map: dict[int, bytes] = {}
                for shard_key, descriptor in descriptors.items():
                    shard_oid = self._write_shard(shard_key, *descriptor)
                    shard_map[shard_key] = bytes.fromhex(shard_oid)
                new_merkle = self._build_shard_tree(shard_map)
            node = RootNode(
                shard_merkle_root=new_merkle,
                total_entry_count=new_total_count,
                total_bytes=new_total_bytes,
                generation=generation,
                prev_root_hash=prev,
            )
        if (
            node.node_pack_oids is None
            and old_node is not None
            and old_node.node_pack_oids
        ):
            # v4 -> non-pack rollback must be self-contained (see
            # ``_materialize_packed_nodes``).
            self._materialize_packed_nodes()
        oid = self._write_root(node)
        ref = self._make_root_ref(node, oid)
        self._pack_active = False
        self._pack_nodes = {}
        return {
            "root_ref": ref,
            "root": ref,
            "changed_paths": sorted(set(changed_order)),
            "reused_nodes": self._reused_nodes,
            "written_nodes": self._written_nodes,
        }

    def get(self, root: RootRef | str | None, path: str) -> Mapping[str, Any] | None:
        norm = path_normalize(path)
        node, _oid = self._resolve_root(root)
        return self._get_entry(node, norm.canonical)

    def entries(self, root: RootRef | str | None, prefix: str | None = None) -> dict[str, Mapping[str, Any]]:
        node, _oid = self._resolve_root(root)
        if node is None:
            return {}
        out: dict[str, Mapping[str, Any]] = {}
        for shard_key in range(SHARD_COUNT_FIXED):
            out.update(self._shard_entries(node, shard_key))
        if prefix is not None and prefix != "":
            text = str(prefix)
            while text.endswith("/") or text.endswith("\\"):
                text = text[:-1]
            if text in ("", "."):
                base = ""
            else:
                base = path_normalize(text).canonical
            if base:
                out = {
                    path: entry
                    for path, entry in out.items()
                    if path == base or path.startswith(base + "/")
                }
        return dict(sorted(out.items()))

    def diff(
        self,
        from_root: RootRef | str | None,
        to_root: RootRef | str | None,
        paths: Sequence[str] | None = None,
    ) -> list[dict[str, Any]]:
        from_node, _ = self._resolve_root(from_root)
        to_node, _ = self._resolve_root(to_root)
        diffs: list[dict[str, Any]] = []

        if paths is not None:
            canonicals = sorted({path_normalize(path).canonical for path in paths})
            for canonical in canonicals:
                before = self._get_entry(from_node, canonical)
                after = self._get_entry(to_node, canonical)
                diffs.extend(self._diff_one(canonical, before, after))
            return self._pair_renames(diffs)

        if from_node is None and to_node is None:
            return []
        if self._root_has_vector(from_node) or self._root_has_vector(to_node):
            before_leaves = self._shard_leaves(from_node)
            after_leaves = self._shard_leaves(to_node)
            changed_shards = {
                index
                for index in range(SHARD_COUNT_FIXED)
                if before_leaves[index] != after_leaves[index]
            }
        else:
            from_merkle = (
                from_node.shard_merkle_root if from_node is not None else hashes.EMPTY_SHARD_MERKLE_ROOT
            )
            to_merkle = (
                to_node.shard_merkle_root if to_node is not None else hashes.EMPTY_SHARD_MERKLE_ROOT
            )
            if from_merkle == to_merkle:
                return []
            changed_shards = self._changed_shards(from_merkle, to_merkle)

        for shard_key in sorted(changed_shards):
            before_entries = self._shard_entries(from_node, shard_key)
            after_entries = self._shard_entries(to_node, shard_key)
            for canonical in sorted(set(before_entries) | set(after_entries)):
                diffs.extend(
                    self._diff_one(
                        canonical,
                        before_entries.get(canonical),
                        after_entries.get(canonical),
                    )
                )
        return self._pair_renames(diffs)

    def _changed_shards(self, from_merkle: bytes, to_merkle: bytes) -> set[int]:
        changed: set[int] = set()

        def visit(level: int, index: int, left_hash: bytes, right_hash: bytes) -> None:
            if left_hash == right_hash:
                return
            if level == 0:
                changed.add(index)
                return
            ll, lr = self._shard_children_for_range(level, index, left_hash)
            rl, rr = self._shard_children_for_range(level, index, right_hash)
            visit(level - 1, 2 * index, ll, rl)
            visit(level - 1, 2 * index + 1, lr, rr)

        visit(SHARD_MERKLE_DEPTH, 0, from_merkle, to_merkle)
        return changed

    def _diff_one(
        self,
        canonical: str,
        before: Mapping[str, Any] | None,
        after: Mapping[str, Any] | None,
    ) -> list[dict[str, Any]]:
        if before is None and after is None:
            return []
        if before is None:
            op = "add"
        elif after is None:
            op = "delete"
        elif cbor.dumps(normalize_entry(before)) == cbor.dumps(normalize_entry(after)):
            return []
        else:
            op = "modify"
        return [
            {
                "path": canonical,
                "op": op,
                "before": dict(before) if before is not None else None,
                "after": dict(after) if after is not None else None,
                "identity": True,
            }
        ]

    def _pair_renames(self, diffs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        deletes = sorted((item for item in diffs if item["op"] == "delete"), key=lambda item: item["path"])
        adds = sorted((item for item in diffs if item["op"] == "add"), key=lambda item: item["path"])
        paired_deletes: set[int] = set()
        paired_adds: set[int] = set()
        result = [item for item in diffs if item["op"] not in ("delete", "add")]

        for delete_index, delete in enumerate(deletes):
            content = self._entry_content(delete.get("before"))
            if content is None:
                continue
            for add_index, add in enumerate(adds):
                if add_index in paired_adds:
                    continue
                if self._entry_content(add.get("after")) != content:
                    continue
                if entry_size(delete.get("before") or {}) != entry_size(add.get("after") or {}):
                    continue
                paired_deletes.add(delete_index)
                paired_adds.add(add_index)
                result.append(
                    {
                        "path": add["path"],
                        "op": "rename_hint",
                        "from": delete["path"],
                        "to": add["path"],
                        "before": delete.get("before"),
                        "after": add.get("after"),
                        "identity": False,
                        "similarity": 1.0,
                    }
                )
                break

        for index, delete in enumerate(deletes):
            if index not in paired_deletes:
                result.append(delete)
        for index, add in enumerate(adds):
            if index not in paired_adds:
                result.append(add)
        return sorted(result, key=lambda item: (item["path"], item["op"]))

    @staticmethod
    def _entry_content(entry: Mapping[str, Any] | None) -> str | None:
        if not entry:
            return None
        content = entry.get("content_oid")
        return str(content) if content else None

    def verify(self, root: RootRef | str | None) -> dict[str, Any]:
        result: dict[str, Any] = {
            "ok": True,
            "checked": 0,
            "missing": [],
            "hash_mismatch": [],
            "decode_error": [],
            "root_hash": None,
        }
        try:
            node, oid = self._resolve_root(root)
        except CuiError as exc:
            result["ok"] = False
            result["decode_error"].append({"oid": None, "code": exc.code})
            return result
        if node is None:
            return result
        result["root_hash"] = node.global_root_hash.hex()

        def check(oid_hex: str, expected_types: Sequence[str]) -> Any | None:
            result["checked"] += 1
            try:
                data = self._get_node_bytes(oid_hex)
            except CuiError:
                result["missing"].append(oid_hex)
                return None
            try:
                current = decode_node(data)
            except CuiError as exc:
                result["decode_error"].append({"oid": oid_hex, "code": exc.code})
                return None
            if current.TYPE == "root":
                if _sha256_hex(data) != oid_hex:
                    result["hash_mismatch"].append(oid_hex)
            else:
                if current.node_hash().hex() != oid_hex:
                    result["hash_mismatch"].append(oid_hex)
            if current.TYPE not in expected_types:
                result["decode_error"].append({"oid": oid_hex, "code": "CUI-E-220"})
                return None
            return current

        def walk_shard(level: int, index: int, node_hash: bytes) -> None:
            if node_hash in _EMPTY_SHARD_BY_LEVEL[level]:
                return
            current = check(node_hash.hex(), ("shardnode",))
            if current is None:
                return
            if current.level != level:
                result["decode_error"].append({"oid": node_hash.hex(), "code": "CUI-E-220"})
                return
            child_level = level - 1
            for child_index, child_hash in (
                (2 * index, current.left),
                (2 * index + 1, current.right),
            ):
                if child_level == 0:
                    if child_hash in _EMPTY_SHARD_BY_LEVEL[0]:
                        continue
                    walk_shard_root(child_hash, child_index)
                else:
                    walk_shard(child_level, child_index, child_hash)

        def walk_shard_root(shard_hash: bytes, shard_key: int) -> None:
            current = check(shard_hash.hex(), ("shard",))
            if current is None:
                return
            if current.shard_key != shard_key:
                result["hash_mismatch"].append(shard_hash.hex())
                return
            walk_hamt(current.shard_root_hash, self._shard_base(current))

        def walk_hamt(node_hash: bytes, depth: int) -> None:
            if node_hash == _EMPTY_HAMT_ROOT:
                return
            current = check(node_hash.hex(), ("internal", "leaf", "bucket"))
            if current is None:
                return
            if current.TYPE == "internal":
                if current.depth != depth:
                    result["decode_error"].append({"oid": node_hash.hex(), "code": "CUI-E-220"})
                    return
                for child in current.children:
                    walk_hamt(child, depth + 1)
            elif current.TYPE == "leaf":
                # WP-09 canonical compact: a leaf may terminate at any depth.
                if depth > MAX_DEPTH:
                    result["decode_error"].append({"oid": node_hash.hex(), "code": "CUI-E-220"})
            else:
                # WP-09 §3.7: a bucket may terminate at any depth 0..13.
                if depth > MAX_DEPTH or current.depth != depth:
                    result["decode_error"].append({"oid": node_hash.hex(), "code": "CUI-E-220"})

        if self._root_has_vector(node):
            vector = check(node.shard_vector_oid.hex(), ("shardvector",))
            if vector is not None:
                if self._root_uses_descriptors(node):
                    descriptors = vector.descriptor_map()
                    leaves = self._leaves_from_descriptors(descriptors)
                    if (
                        leaves != list(vector.leaves)
                        or self._merkle_from_leaves(leaves) != node.shard_merkle_root
                    ):
                        result["hash_mismatch"].append(node.shard_vector_oid.hex())
                    for descriptor in vector.descriptors:
                        shard_key, root_hash, _count, _size, version = descriptor
                        base = 1 if version == SHARD_STRUCT_VERSION_COMPACT else 0
                        walk_hamt(root_hash, base)
                else:
                    if self._merkle_from_leaves(vector.leaves) != node.shard_merkle_root:
                        result["hash_mismatch"].append(node.shard_vector_oid.hex())
                    for shard_key, leaf in enumerate(vector.leaves):
                        if leaf == hashes.empty_shard_leaf(shard_key):
                            continue
                        walk_shard_root(leaf, shard_key)
        else:
            walk_shard(SHARD_MERKLE_DEPTH, 0, node.shard_merkle_root)
        result["ok"] = not (result["missing"] or result["hash_mismatch"] or result["decode_error"])
        return result

    # ------------------------------------------------------------------
    # children / GC
    # ------------------------------------------------------------------
    def _node_children_typed(self, node: Any) -> list[tuple[str, str]]:
        pairs: list[tuple[str, str]] = []
        if node.TYPE == "root":
            if node.node_pack_oids:
                for pack_oid in node.node_pack_oids:
                    pairs.append((pack_oid.hex(), "nodepack"))
            elif node.shard_vector_oid is not None:
                pairs.append((node.shard_vector_oid.hex(), "shardvector"))
            elif node.shard_merkle_root != hashes.EMPTY_SHARD_MERKLE_ROOT:
                pairs.append((node.shard_merkle_root.hex(), "shardnode"))
        elif node.TYPE == "shardvector":
            if node.descriptors:
                for _key, root_hash, _count, _size, _version in node.descriptors:
                    if root_hash != _EMPTY_HAMT_ROOT:
                        pairs.append((root_hash.hex(), "hamt"))
            else:
                for shard_key, leaf in enumerate(node.leaves):
                    if leaf == hashes.empty_shard_leaf(shard_key):
                        continue
                    pairs.append((leaf.hex(), "shard"))
        elif node.TYPE == "shardnode":
            child_level = node.level - 1
            kind = "shard" if child_level == 0 else "shardnode"
            for child in (node.left, node.right):
                if child in _EMPTY_SHARD_BY_LEVEL[child_level]:
                    continue
                pairs.append((child.hex(), kind))
        elif node.TYPE == "shard":
            if node.shard_root_hash != _EMPTY_HAMT_ROOT:
                pairs.append((node.shard_root_hash.hex(), "hamt"))
        elif node.TYPE == "internal":
            kind = "terminal" if node.depth + 1 == MAX_DEPTH else "internal"
            for child in node.children:
                pairs.append((child.hex(), kind))
        elif node.TYPE == "leaf":
            pairs.extend(node.refs())
        elif node.TYPE == "bucket":
            pairs.extend(node.refs())
        return pairs

    def _flatten_packed_blobs(self, root_node: RootNode) -> list[str]:
        """Flatten a v4 root's *current* view to blob oids (tests/audit helper).

        Older packs remain reachable through the pack chain for unchanged
        shard HAMT roots, but historical content is not part of the current
        tree; start from the current vector so only live blobs are returned.
        """

        for pack_oid in root_node.node_pack_oids or ():
            self._load_pack(pack_oid.hex())
        out: set[str] = set()
        seen: set[str] = set()
        vector_oid = root_node.shard_vector_oid
        if vector_oid is None:
            return []
        stack: list[tuple[str, str]] = [(vector_oid.hex(), "shardvector")]

        def push_children(node: Any) -> None:
            for child, kind in self._node_children_typed(node):
                if child in _EMPTY_SHARD_ALL or child == _EMPTY_HAMT_ROOT.hex():
                    continue
                stack.append((child, kind))

        while stack:
            oid, kind = stack.pop()
            key = _strip_oid(oid)
            if key in seen:
                continue
            seen.add(key)
            if kind == "blob":
                out.add(key)
                continue
            try:
                data = self._get_node_bytes(key)
            except CuiError:
                out.add(key)
                continue
            try:
                node = decode_node(data)
            except CuiError:
                # Entry refs (dir objects etc.) are plain CAS blobs.
                out.add(key)
                continue
            push_children(node)
        return sorted(out)

    def children(self, oid: str) -> list[str]:
        if not oid:
            return []
        try:
            data = self._cas_get(_strip_oid(oid))
        except CuiError:
            return []
        try:
            node = decode_node(data)
        except CuiError:
            # A v4 pack is a cbor map {node_oid: bytes}; expose its node oids.
            try:
                obj = cbor.loads(data)
            except CuiError:
                return []
            if isinstance(obj, dict) and all(
                isinstance(value, (bytes, bytearray, memoryview)) for value in obj.values()
            ):
                return sorted(str(key) for key in obj)
            return []
        if node.TYPE == "root" and node.node_pack_oids:
            return self._flatten_packed_blobs(node)
        return [child for child, _kind in self._node_children_typed(node)]

    def _tombstone_ts(self, oid: str) -> float | None:
        getter = getattr(self.cas, "tombstone_ts", None)
        if not callable(getter):
            return None
        try:
            value = getter(oid)
        except Exception:
            return None
        try:
            return _as_epoch(value) if value else None
        except CuiError:
            return None

    def _lease_until(self, oid: str) -> float:
        getter = getattr(self.cas, "lease_until", None)
        if not callable(getter):
            return 0.0
        try:
            return float(getter(oid))
        except Exception:
            return 0.0

    @staticmethod
    def _lease_fields(lease: Any, now: float) -> tuple[str | None, float | None]:
        if isinstance(lease, Mapping):
            raw_oid = lease.get("oid") or lease.get("object_oid") or lease.get("root_oid") or lease.get("root")
            expiry = lease.get("expires_at")
            if expiry is None:
                expiry = lease.get("lease_until")
            if expiry is None:
                expiry = lease.get("lease_until_ts")
            if expiry is None:
                expiry = lease.get("expiry")
            if expiry is None and lease.get("ttl_ms") is not None:
                expiry = now + float(lease["ttl_ms"]) / 1000.0
        else:
            raw_oid = (
                getattr(lease, "oid", None)
                or getattr(lease, "object_oid", None)
                or getattr(lease, "root_oid", None)
                or getattr(lease, "root", None)
            )
            expiry = (
                getattr(lease, "expires_at", None)
                or getattr(lease, "lease_until", None)
                or getattr(lease, "lease_until_ts", None)
                or getattr(lease, "expiry", None)
            )
        oid = _strip_oid(raw_oid) if raw_oid is not None else None
        try:
            return oid, _as_epoch(expiry)
        except CuiError:
            return oid, None

    def _gc_abort(
        self,
        code: str,
        reason: str,
        abort_oid: str | None,
        marked: Iterable[str],
        keep_roots: Sequence[str],
        now: float,
        grace_s: float,
    ) -> dict[str, Any]:
        return {
            "deferred": True,
            "aborted": True,
            "code": code,
            "reason": reason,
            "abort_oid": abort_oid,
            "marked": sorted(marked),
            "tombstoned": [],
            "swept": [],
            "keep_roots": list(keep_roots),
            "now": now,
            "grace_s": grace_s,
        }

    def _cas_digest_ok(self, oid: str, data: bytes) -> bool:
        """Integrity check for CAS objects addressed by object_oid or content_oid.

        Adapter CAS objects are ``header || payload``: ``object_oid`` hashes the
        stored bytes while ``get`` returns the raw payload, so a direct
        ``sha256(raw) == oid`` comparison only holds for content-addressed node
        oids or minimal test doubles.  For real adapters use the CAS
        ``content_oid`` (memory / sqlite / fs verify it on every read), so a
        corrupted object still aborts GC instead of being silently trusted.
        """

        digest = _sha256_hex(data)
        if digest == oid:
            return True
        stat = getattr(self.cas, "stat", None)
        if callable(stat):
            try:
                result = stat(oid)
            except CuiError:
                return False
            except Exception:
                return False
            content = self._ref_field(result, ("content_oid", "content"))
            if content is not None and _strip_oid(content) == digest:
                return True
        return False

    def gc_mark_sweep(
        self,
        keep_roots: Sequence[RootRef | str],
        leases: Sequence[Any] | None = None,
        now: float | None = None,
        opts: Mapping[str, Any] | None = None,
    ) -> dict[str, Any]:
        options = dict(opts or {})
        current_time = time.time() if now is None else float(now)
        grace = float(options.get("grace_s", 3600))
        mode = options.get("mode", "normal")
        if mode not in (None, "normal"):
            return {
                "deferred": True,
                "aborted": False,
                "code": "CUI-E-508",
                "marked": [],
                "tombstoned": [],
                "swept": [],
                "keep_roots": [],
                "now": current_time,
                "grace_s": grace,
            }

        stack: list[tuple[str, str | None]] = []
        active_leases: set[str] = set()
        for lease in leases or ():
            oid, expiry = self._lease_fields(lease, current_time)
            if oid is None:
                continue
            if expiry is not None and expiry > current_time:
                active_leases.add(oid)
            stack.append((oid, None))

        keep_hashes: list[str] = []
        for keep_root in keep_roots:
            try:
                _node, root_oid = self._resolve_root(keep_root)
            except CuiError as exc:
                code = "CUI-E-910" if exc.code in ("CUI-E-220", "CUI-E-219") else "CUI-E-226"
                return self._gc_abort(code, "keep_set_unresolved", None, [], keep_hashes, current_time, grace)
            if root_oid is None:
                continue
            keep_hashes.append(_strip_oid(root_oid))
            stack.append((root_oid, "root"))

        marked: set[str] = set()

        def _load_pack_into_view(pack_hex: str) -> tuple[str, str, str] | None:
            """Verify one pack, merging its nodes into the resolvable view.

            Returns ``(code, reason, oid)`` on failure.  The pack *container* is
            live; its embedded nodes/blobs are marked only when reached from the
            current root graph (historical, unreachable nodes must not pin
            blobs that no keep-root can reach).
            """

            try:
                data = self._cas_get(pack_hex)
            except CuiError:
                return ("CUI-E-226", "missing_object", pack_hex)
            if _sha256_hex(data) != pack_hex:
                return ("CUI-E-226", "hash_mismatch", pack_hex)
            try:
                packed_obj = cbor.loads(data)
            except CuiError:
                return ("CUI-E-910", "decode_failed", pack_hex)
            if not isinstance(packed_obj, dict):
                return ("CUI-E-910", "decode_failed", pack_hex)
            for entry_oid, node_raw in packed_obj.items():
                if entry_oid == "prev":
                    continue
                packed_oid = _strip_oid(str(entry_oid))
                packed_data = bytes(node_raw)
                try:
                    packed_node = decode_node(packed_data)
                except CuiError:
                    return ("CUI-E-910", "decode_failed", packed_oid)
                expected = (
                    _sha256_hex(packed_data)
                    if packed_node.TYPE in ("root", "shardvector")
                    else packed_node.node_hash().hex()
                )
                if expected != packed_oid:
                    return ("CUI-E-226", "hash_mismatch", packed_oid)
                self._packed_nodes[packed_oid] = packed_data
            self._loaded_packs.add(pack_hex)
            return None

        def _mark_pack_chain(head_hex: str) -> tuple[str, str, str] | None:
            """Mark every pack in the ``prev`` chain live and make it resolvable.

            The whole chain stays live because ``_load_pack`` requires it to be
            intact on restart; reclaiming history is the job of compaction
            (``compact_packs``), which drops ``prev`` and thereby orphans the
            old chain for a later GC pass.
            """

            current: str | None = _strip_oid(head_hex)
            seen: set[str] = set()
            while current:
                if current in seen:
                    break
                seen.add(current)
                if not self._cas_has(current):
                    return ("CUI-E-226", "missing_object", current)
                marked.add(current)
                err = _load_pack_into_view(current)
                if err is not None:
                    return err
                try:
                    packed_obj = cbor.loads(self._cas_get(current))
                except CuiError:
                    packed_obj = None
                prev = packed_obj.get("prev") if isinstance(packed_obj, dict) else None
                current = bytes(prev).hex() if prev is not None else None
            return None

        while stack:
            oid, kind = stack.pop()
            oid = _strip_oid(oid)
            if oid in marked:
                continue
            if oid in _EMPTY_SHARD_ALL or oid == _EMPTY_HAMT_ROOT.hex():
                continue
            if kind == "nodepack":
                err = _mark_pack_chain(oid)
                if err is not None:
                    return self._gc_abort(
                        err[0], err[1], err[2], marked, keep_hashes, current_time, grace
                    )
                continue
            if not self._cas_has(oid):
                return self._gc_abort("CUI-E-226", "missing_object", oid, marked, keep_hashes, current_time, grace)
            try:
                # Packed nodes are not separate CAS rows; resolve through the
                # merged pack view before falling back to CAS.
                data = self._get_node_bytes(oid)
            except CuiError:
                return self._gc_abort("CUI-E-226", "missing_object", oid, marked, keep_hashes, current_time, grace)

            if kind == "blob":
                if not self._cas_digest_ok(oid, data):
                    return self._gc_abort("CUI-E-226", "hash_mismatch", oid, marked, keep_hashes, current_time, grace)
                marked.add(oid)
                continue

            try:
                node = decode_node(data)
            except CuiError:
                if kind in (None, "auto") and self._cas_digest_ok(oid, data):
                    marked.add(oid)
                    continue
                return self._gc_abort("CUI-E-910", "decode_failed", oid, marked, keep_hashes, current_time, grace)

            if node.TYPE == "root":
                if _sha256_hex(data) != oid:
                    return self._gc_abort("CUI-E-226", "hash_mismatch", oid, marked, keep_hashes, current_time, grace)
            else:
                if node.node_hash().hex() != oid:
                    return self._gc_abort("CUI-E-226", "hash_mismatch", oid, marked, keep_hashes, current_time, grace)

            marked.add(oid)
            for child, child_kind in self._node_children_typed(node):
                if child in _EMPTY_SHARD_ALL or child == _EMPTY_HAMT_ROOT.hex():
                    continue
                if child_kind == "nodepack":
                    # Eager: populating the pack view must precede any child
                    # oid that only lives inside a pack.
                    err = _mark_pack_chain(child)
                    if err is not None:
                        return self._gc_abort(
                            err[0], err[1], err[2], marked, keep_hashes, current_time, grace
                        )
                    continue
                stack.append((child, child_kind))
            if (
                node.TYPE == "root"
                and node.node_pack_oids
                and node.shard_vector_oid is not None
            ):
                # ``_node_children_typed`` yields the pack(s) for a v4 root; the
                # logical view hangs off the shard vector inside those packs.
                stack.append((node.shard_vector_oid.hex(), "shardvector"))

        for key, alias in self._fallback_aliases.items():
            if key in marked:
                marked.add(alias)
        all_oids = self._cas_all_oids()
        candidates = sorted(all_oids - marked)
        tombstoned: list[str] = []
        swept: list[str] = []
        tombstone = getattr(self.cas, "tombstone", None)
        sweep = getattr(self.cas, "sweep", None)

        for oid in candidates:
            if oid in active_leases or self._lease_until(oid) > current_time:
                continue
            if self._tombstone_ts(oid) is not None:
                continue
            if callable(tombstone):
                try:
                    tombstone(oid)
                except Exception:
                    continue
            tombstoned.append(oid)

        for oid in candidates:
            if oid in marked or oid in active_leases:
                continue
            if self._lease_until(oid) > current_time:
                continue
            timestamp = self._tombstone_ts(oid)
            if timestamp is None or timestamp + grace > current_time:
                continue
            if callable(sweep):
                try:
                    sweep(oid)
                except Exception:
                    continue
            swept.append(oid)

        digest = hashes.sha256("\n".join(sorted(marked)).encode("utf-8")).hex()
        return {
            "deferred": False,
            "aborted": False,
            "code": None,
            "marked": sorted(marked),
            "tombstoned": sorted(tombstoned),
            "swept": sorted(swept),
            "keep_roots": keep_hashes,
            "mark_digest": digest,
            "now": current_time,
            "grace_s": grace,
        }

    # ------------------------------------------------------------------
    # proofs
    # ------------------------------------------------------------------
    def proof_generate(
        self,
        root: RootRef | str | None,
        path: str,
    ) -> bytes:
        norm = path_normalize(path)
        node, _oid = self._resolve_root(root)
        if node is None:
            raise CuiError("CUI-E-211", "cannot prove an empty root", field="path")
        digest = _digest(norm.canonical)
        shard_key = digest[0]
        slots = _slots_of(digest)

        if self._root_has_vector(node):
            leaves = self._load_shard_vector(node).leaves
            leaf_hash = leaves[shard_key]
            if leaf_hash == hashes.empty_shard_leaf(shard_key):
                raise CuiError("CUI-E-211", "shard has no entries", details={"shard_key": shard_key})
            siblings = self._shard_siblings_from_leaves(leaves, shard_key)
        else:
            leaf_hash, siblings = self._shard_path(node.shard_merkle_root, shard_key)
            if leaf_hash is None:
                raise CuiError("CUI-E-211", "shard has no entries", details={"shard_key": shard_key})
        shard = self._shard_for(node, shard_key, leaf_hash)

        levels: list[dict[str, Any]] = []
        current = shard.shard_root_hash
        depth = self._shard_base(shard)
        while True:
            if current == _EMPTY_HAMT_ROOT:
                raise CuiError("CUI-E-211", "path not found", details={"path": norm.canonical})
            current_node = self._load_node(current.hex(), ("internal", "leaf", "bucket"))
            if current_node.TYPE != "internal":
                terminal = current_node
                break
            if current_node.depth != depth:
                raise CuiError("CUI-E-220", "HAMT depth mismatch", details={"depth": depth})
            slot = slots[depth]
            children = current_node.children_map()
            child = children.get(slot)
            if child is None:
                raise CuiError("CUI-E-211", "path not found", details={"path": norm.canonical})
            sibling_slots = tuple(item for item in sorted(children) if item != slot)
            levels.append(
                {
                    "bitmap": current_node.bitmap,
                    "slot": slot,
                    "siblings": [(item, children[item]) for item in sibling_slots],
                    "subtree_count": current_node.subtree_count,
                    "subtree_bytes": current_node.subtree_bytes,
                }
            )
            current = child
            depth += 1

        if terminal.TYPE == "bucket":
            # §3.7: a compact shard may terminate in a shallow bucket at any
            # depth; the header carries the terminal depth.
            if depth > MAX_DEPTH:
                raise CuiError("CUI-E-220", "collision bucket at unexpected depth", details={"depth": depth})
            entry: Mapping[str, Any] | None = None
            for entry_path, entry_value in terminal.entries:
                if entry_path == norm.canonical:
                    entry = entry_value
                    break
            if entry is None:
                raise CuiError("CUI-E-234", "path is absent from collision bucket", field="path")
            terminal_hash = terminal.node_hash()
            flags = 1
        else:
            if terminal.path != norm.canonical:
                raise CuiError("CUI-E-233", "terminal leaf path does not match", field="path")
            entry = terminal.entry
            terminal_hash = terminal.node_hash()
            flags = 0

        entry_hash = hashes.h_leaf(norm.canonical.encode("utf-8"), cbor.dumps(dict(entry)))
        descriptor = {
            "shard_key": shard.shard_key,
            "shard_root_hash": shard.shard_root_hash,
            "entry_count": shard.entry_count,
            "subtree_bytes": shard.subtree_bytes,
            "shard_struct_version": shard.shard_struct_version,
        }
        descriptor_cbor = cbor.dumps(descriptor)
        terminal_cbor = terminal.canonical_bytes()
        path_bytes = norm.canonical.encode("utf-8")

        out = bytearray()
        out += b"CUP1"
        out += struct.pack("<H", 2)
        out += struct.pack("<H", ROOT_STRUCT_VERSION)
        algorithm = b"sha256"
        out += bytes([len(algorithm)]) + algorithm
        out += bytes([node.serialization_version])
        out += bytes([node.shard_scheme_version])
        out += bytes([node.shard_tree_format_version])
        out += bytes([flags])
        out += struct.pack("<I", len(path_bytes)) + path_bytes
        out += entry_hash
        out += bytes([shard_key, shard_key])
        out += struct.pack("<I", SHARD_COUNT_FIXED)
        out += struct.pack("<I", SHARD_COUNT_FIXED)
        out += struct.pack("<Q", node.total_entry_count)
        out += struct.pack("<Q", node.total_bytes)
        out += bytes([len(siblings)])
        for sibling in siblings:
            out += sibling
        out += struct.pack("<I", len(descriptor_cbor)) + descriptor_cbor
        out += bytes([depth, len(levels)])
        for level in levels:
            out += struct.pack("<I", level["bitmap"])
            out += bytes([level["slot"], len(level["siblings"])])
            for sibling_slot, _sibling_hash in level["siblings"]:
                out += bytes([sibling_slot])
            for _sibling_slot, sibling_hash in level["siblings"]:
                out += sibling_hash
            out += struct.pack("<Q", level["subtree_count"])
            out += struct.pack("<Q", level["subtree_bytes"])
        out += struct.pack("<I", len(terminal_cbor)) + terminal_cbor
        out += node.global_root_hash

        if len(out) > PROOF_MAX_BYTES:
            raise CuiError(
                "CUI-E-215",
                "proof exceeds PROOF_MAX_BYTES",
                details={"size": len(out)},
            )
        return bytes(out)

    def proof_verify(
        self,
        proof: bytes,
        expected_root_hash: str | bytes,
        expected_path: str | NormalizedPath,
        expected_entry_hash: str | bytes,
    ) -> dict[str, Any]:
        try:
            return self._proof_verify(proof, expected_root_hash, expected_path, expected_entry_hash)
        except CuiError as exc:
            return {
                "ok": False,
                "code": exc.code,
                "error": str(exc),
                "computed_root": None,
                "computed_shard_root": None,
                "reasons": [exc.code],
            }
        except Exception as exc:
            return {
                "ok": False,
                "code": "CUI-E-220",
                "error": str(exc),
                "computed_root": None,
                "computed_shard_root": None,
                "reasons": ["CUI-E-220"],
            }

    def _proof_verify(
        self,
        proof: bytes,
        expected_root_hash: str | bytes,
        expected_path: str | NormalizedPath,
        expected_entry_hash: str | bytes,
    ) -> dict[str, Any]:
        if not isinstance(proof, (bytes, bytearray, memoryview)):
            raise CuiError("CUI-E-100", "proof must be bytes", field="proof")
        raw = bytes(proof)
        reader = _Reader(raw)

        if reader.read(4) != b"CUP1":
            raise CuiError("CUI-E-220", "bad proof magic")
        proof_version = reader.u16()
        root_struct = reader.u16()
        algorithm_len = reader.u8()
        algorithm = reader.read(algorithm_len)
        serialization = reader.u8()
        scheme = reader.u8()
        tree_format = reader.u8()
        flags = reader.u8()
        path_len = reader.u32()
        path_bytes = reader.read(path_len)
        entry_hash = reader.read(32)
        shard_key = reader.u8()
        shard_leaf_index = reader.u8()
        shard_leaf_count = reader.u32()
        shard_count = reader.u32()
        total_entry_count = reader.u64()
        total_bytes = reader.u64()
        sibling_count = reader.u8()
        siblings = [reader.read(32) for _ in range(sibling_count)]
        descriptor_len = reader.u32()
        descriptor_bytes = reader.read(descriptor_len)
        hamt_depth = reader.u8()
        level_count = reader.u8()
        levels: list[dict[str, Any]] = []
        for _ in range(level_count):
            bitmap = reader.u32()
            slot = reader.u8()
            count = reader.u8()
            slots = [reader.u8() for _ in range(count)]
            hashes_list = [reader.read(32) for _ in range(count)]
            tiers_count = reader.u64()
            tiers_bytes = reader.u64()
            levels.append(
                {
                    "bitmap": bitmap,
                    "slot": slot,
                    "siblings": list(zip(slots, hashes_list)),
                    "subtree_count": tiers_count,
                    "subtree_bytes": tiers_bytes,
                }
            )
        terminal_len = reader.u32()
        terminal_bytes = reader.read(terminal_len)
        embedded_root = reader.read(32)
        if reader.remaining != 0:
            raise CuiError("CUI-E-220", "trailing bytes after proof")

        if proof_version != 2:
            raise CuiError("CUI-E-218", "unsupported proof_version")
        if root_struct != ROOT_STRUCT_VERSION:
            raise CuiError("CUI-E-218", "unsupported root_struct_version")
        if algorithm != b"sha256":
            raise CuiError("CUI-E-218", "unsupported hash algorithm")
        if serialization != 1:
            raise CuiError("CUI-E-219", "unsupported proof serialization_version")
        if scheme != SHARD_SCHEME_VERSION:
            raise CuiError("CUI-E-218", "unsupported shard_scheme_version")
        if tree_format not in (
            SHARD_TREE_FORMAT_VERSION,
            SHARD_TREE_FORMAT_VERSION_VECTOR,
            SHARD_TREE_FORMAT_VERSION_VECTOR_DESCRIPTORS,
            SHARD_TREE_FORMAT_VERSION_VECTOR_PACKED,
        ):
            raise CuiError("CUI-E-219", "unsupported shard_tree_format_version")

        expected_root = bytes32(expected_root_hash, "expected_root_hash")
        if embedded_root != expected_root:
            raise CuiError("CUI-E-213", "embedded root hash does not match expected root")

        try:
            proof_path = path_normalize(path_bytes.decode("utf-8"))
        except UnicodeDecodeError as exc:
            raise CuiError("CUI-E-233", "proof path is not UTF-8", field="path") from exc
        expected_norm = expected_path if isinstance(expected_path, NormalizedPath) else path_normalize(expected_path)
        if proof_path.canonical != expected_norm.canonical:
            raise CuiError("CUI-E-233", "proof path does not match expected path", field="path")
        if path_bytes != expected_norm.canonical.encode("utf-8"):
            raise CuiError("CUI-E-233", "proof path bytes are not canonical", field="path")

        if (
            shard_count != SHARD_COUNT_FIXED
            or shard_leaf_count != shard_count
            or sibling_count != SHARD_MERKLE_DEPTH
            or shard_leaf_index >= SHARD_COUNT_FIXED
        ):
            raise CuiError("CUI-E-218", "shard count closure failed")

        digest = _digest(expected_norm.canonical)
        if shard_key != digest[0]:
            raise CuiError("CUI-E-233", "proof shard_key does not match path")

        expected_entry = bytes32(expected_entry_hash, "expected_entry_hash")
        if entry_hash != expected_entry:
            raise CuiError("CUI-E-215", "proof entry_hash does not match expected entry hash")

        try:
            terminal_obj = cbor.loads(terminal_bytes)
        except CuiError as exc:
            raise CuiError("CUI-E-220", f"terminal decode failed: {exc}") from exc
        if not isinstance(terminal_obj, dict):
            raise CuiError("CUI-E-220", "terminal must decode to a map")

        if flags & 0x01:
            terminal = CollisionBucket.from_map(terminal_obj)
            matched = None
            for entry_path, entry_value in terminal.entries:
                if entry_path == expected_norm.canonical:
                    matched = entry_value
                    break
            if matched is None:
                raise CuiError("CUI-E-234", "path is absent from collision bucket")
            computed_entry_hash = hashes.h_leaf(
                expected_norm.canonical.encode("utf-8"), cbor.dumps(dict(matched))
            )
            if computed_entry_hash != expected_entry:
                raise CuiError("CUI-E-215", "bucket entry hash mismatch")
            current = terminal.node_hash()
        else:
            terminal = Leaf.from_map(terminal_obj)
            if terminal.path != expected_norm.canonical:
                raise CuiError("CUI-E-233", "terminal leaf path does not match expected path")
            computed_entry_hash = hashes.h_leaf(
                expected_norm.canonical.encode("utf-8"), cbor.dumps(dict(terminal.entry))
            )
            if computed_entry_hash != expected_entry:
                raise CuiError("CUI-E-215", "leaf entry hash mismatch")
            current = terminal.node_hash()

        if level_count > MAX_DEPTH or hamt_depth > MAX_DEPTH:
            raise CuiError("CUI-E-220", "unexpected HAMT depth/level count")
        # §3.5: compact shards omit the depth-0 internal, so the HAMT base is 1.
        base = hamt_depth - level_count
        if base not in (0, 1):
            raise CuiError("CUI-E-220", "unexpected HAMT depth/level count")
        if flags & 0x01 and terminal_obj.get("depth") != hamt_depth:
            raise CuiError("CUI-E-220", "collision bucket depth does not match proof")

        for depth in range(level_count - 1, -1, -1):
            level = levels[depth]
            bitmap = level["bitmap"]
            slot = level["slot"]
            if slot >= FANOUT or not (bitmap & (1 << slot)):
                raise CuiError("CUI-E-234", "invalid HAMT slot")
            children: list[bytes | None] = [None] * FANOUT
            children[slot] = current
            for sibling_slot, sibling_hash in level["siblings"]:
                if sibling_slot >= FANOUT or children[sibling_slot] is not None:
                    raise CuiError("CUI-E-234", "invalid HAMT sibling slot")
                children[sibling_slot] = sibling_hash
            present = [index for index in range(FANOUT) if children[index] is not None]
            if len(present) != bitmap.bit_count():
                raise CuiError("CUI-E-234", "HAMT bitmap/sibling count mismatch")
            if any(not (bitmap & (1 << index)) for index in present):
                raise CuiError("CUI-E-234", "HAMT sibling outside bitmap")
            current = hashes.h_internal(
                base + depth,
                bitmap,
                [children[index] for index in range(FANOUT) if bitmap & (1 << index)],
                level["subtree_count"],
                level["subtree_bytes"],
            )

        try:
            descriptor = cbor.loads(descriptor_bytes)
        except CuiError as exc:
            raise CuiError("CUI-E-220", f"shard descriptor decode failed: {exc}") from exc
        if not isinstance(descriptor, dict) or set(descriptor) != {
            "shard_key",
            "shard_root_hash",
            "entry_count",
            "subtree_bytes",
            "shard_struct_version",
        }:
            raise CuiError("CUI-E-220", "invalid shard descriptor")
        descriptor_root = bytes32(descriptor["shard_root_hash"], "shard_root_hash")
        if current != descriptor_root:
            raise CuiError("CUI-E-212", "HAMT root does not match shard descriptor")
        descriptor_key = descriptor["shard_key"]
        if descriptor_key != shard_key:
            raise CuiError("CUI-E-212", "shard descriptor key mismatch")
        shard_leaf = hashes.h_shard(
            descriptor_key,
            descriptor_root,
            int(descriptor["entry_count"]),
            int(descriptor["subtree_bytes"]),
            int(descriptor["shard_struct_version"]),
        )

        merkle = shard_leaf
        for level in range(1, SHARD_MERKLE_DEPTH + 1):
            sibling = siblings[level - 1]
            if (shard_leaf_index >> (level - 1)) & 1:
                merkle = hashes.h_shardnode(level, sibling, merkle)
            else:
                merkle = hashes.h_shardnode(level, merkle, sibling)

        computed_root = hashes.h_root(
            ROOT_STRUCT_VERSION,
            tree_format,
            serialization,
            SHARD_SCHEME_VERSION,
            "sha256",
            shard_count,
            total_entry_count,
            total_bytes,
            merkle,
        )
        if computed_root != expected_root:
            raise CuiError("CUI-E-213", "recomputed root does not match expected root")

        return {
            "ok": True,
            "code": None,
            "computed_root": computed_root.hex(),
            "computed_shard_root": shard_leaf.hex(),
            "reasons": [],
        }


__all__ = ["RootTree"]
