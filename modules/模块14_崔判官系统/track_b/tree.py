"""Persistent hash-array-mapped trie (HAMT) over CAS objects.

Why a HAMT: DJCT must publish in ``O(1)`` in the total file count ``F`` and
ingest ``Delta`` paths in ``O(Delta * depth)``.  A plain directory node that
holds every file would re-hash ``F`` entries on each checkpoint.  The HAMT uses
4-bit fanout (16 children max per branch) over the first ``MAX_DEPTH`` nibbles
of ``sha256(path)``; every node is bounded, so a change touches a constant
number of nodes regardless of ``F`` (verified by the O(Delta) benchmark).

Objects (canonical CBOR in CAS):

* branch ``{"v": "cui.tree/1.0.0", "t": "b", "m": bitmap, "c": [child oids]}``
* leaf   ``{"v": "cui.tree/1.0.0", "t": "l", "e": {path: entry}}``

Leaf position encodes the path hash prefix; a leaf is reached exactly at
``MAX_DEPTH``.  Two paths that collide on the first 32 bits share one leaf
(probability is negligible and the leaf stays correct); no split logic is
needed for the WP3 scale.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

from cui_contract import CuiError
from track_b import cbor
from track_b.cas import BaseCAS
from track_b.oid import content_oid, sha256_hex, validate_oid

TREE_VERSION = "cui.tree/1.0.0"
FANOUT_BITS = 4
FANOUT = 1 << FANOUT_BITS  # 16
MAX_DEPTH = 8  # 32 bits of the path hash
DELTA_KINDS = frozenset({"add", "change", "unlink", "symlink"})


def normalize_path(path: Any) -> str:
    if not isinstance(path, str) or not path:
        raise CuiError("CUI-E-100", "path must be a non-empty string", field="path")
    value = path.replace("\\", "/")
    if value.startswith("//"):
        raise CuiError("CUI-E-104", "UNC path not supported", field="path", details={"path": path})
    while value.startswith("./"):
        value = value[2:]
    if ":" in value and not (len(value) >= 2 and value[1] == ":"):
        raise CuiError("CUI-E-105", "ADS path not supported", field="path", details={"path": path})
    value = value.strip("/")
    if not value:
        raise CuiError("CUI-E-100", "empty path after normalization", field="path")
    parts = value.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise CuiError("CUI-E-102", "path traversal not allowed", field="path", details={"path": path})
    if value.startswith(":") or (len(value) >= 2 and value[1] == ":"):
        raise CuiError("CUI-E-101", "absolute/drive path not allowed", field="path")
    return value


def _nibbles(path: str) -> tuple[int, ...]:
    digest = sha256_hex(path.encode("utf-8"))
    return tuple(int(digest[i], 16) for i in range(MAX_DEPTH))


def _popcount(value: int) -> int:
    return int(value).bit_count()


def _file_entry(blob_oid: str, content: str, size: int, mode: int = 0o644) -> dict[str, Any]:
    return {
        "kind": "file",
        "mode": int(mode),
        "content_oid": content,
        "blob_oid": blob_oid,
        "size": int(size),
    }


def _symlink_entry(target: str, mode: int = 0o777) -> dict[str, Any]:
    return {"kind": "symlink", "mode": int(mode), "target": str(target)}


class TreeStore:
    def __init__(self, cas: BaseCAS) -> None:
        self.cas = cas

    # -- object helpers ------------------------------------------------
    def _put_obj(self, obj: Mapping[str, Any]) -> str:
        payload = cbor.dumps(dict(obj))
        return str(self.cas.put(payload, codec="raw")["oid"])

    def _get_obj(self, oid: str) -> dict[str, Any]:
        oid = validate_oid(oid)
        try:
            obj = cbor.loads(self.cas.get(oid))
        except CuiError:
            raise
        except Exception as exc:  # noqa: BLE001 - corrupt object
            raise CuiError("CUI-E-209", f"tree object decode failed: {exc}", field="oid") from exc
        if not isinstance(obj, dict) or obj.get("v") != TREE_VERSION:
            raise CuiError("CUI-E-209", "invalid tree object version", field="oid", details={"oid": oid})
        if obj.get("t") not in ("b", "l"):
            raise CuiError("CUI-E-209", "invalid tree object type", field="oid", details={"oid": oid})
        return obj

    def _branch(self, children: Mapping[int, str]) -> dict[str, Any]:
        bitmap = 0
        ordered = []
        for nib in sorted(children):
            ordered.append(children[nib])
            bitmap |= 1 << int(nib)
        return {"v": TREE_VERSION, "t": "b", "m": bitmap, "c": ordered}

    def _children(self, node: Mapping[str, Any]) -> dict[int, str]:
        if node.get("t") != "b":
            raise CuiError("CUI-E-209", "expected branch node", field="oid")
        bitmap = int(node.get("m", 0))
        children = list(node.get("c", []))
        out: dict[int, str] = {}
        index = 0
        for nib in range(FANOUT):
            if bitmap & (1 << nib):
                if index >= len(children):
                    raise CuiError("CUI-E-209", "branch bitmap/children mismatch", field="oid")
                out[nib] = str(children[index])
                index += 1
        return out

    def empty_root(self) -> str:
        return self._put_obj(self._branch({}))

    # -- traversal -----------------------------------------------------
    def _load_leaf(self, root: str | None, path: str) -> dict[str, Any]:
        if root is None:
            return {"v": TREE_VERSION, "t": "l", "e": {}}
        node = self._get_obj(root)
        for nib in _nibbles(path):
            if node.get("t") != "b":
                raise CuiError("CUI-E-209", "leaf above max depth", field="oid")
            children = self._children(node)
            child = children.get(nib)
            if child is None:
                return {"v": TREE_VERSION, "t": "l", "e": {}}
            node = self._get_obj(child)
        if node.get("t") != "l":
            raise CuiError("CUI-E-209", "expected leaf at max depth", field="oid")
        return node

    def get(self, root: str | None, path: str) -> dict[str, Any] | None:
        norm = normalize_path(path)
        return self._load_leaf(root, norm).get("e", {}).get(norm)

    # -- write ---------------------------------------------------------
    def apply(self, base_root: str | None, deltas: Iterable[Mapping[str, Any]]) -> dict[str, Any]:
        updates: dict[str, dict[str, Any] | None] = {}
        changed: list[str] = []
        for delta in deltas:
            kind = str(delta.get("kind", ""))
            if kind not in DELTA_KINDS:
                raise CuiError("CUI-E-100", f"invalid delta kind: {kind}", field="kind")
            path = normalize_path(delta.get("path"))
            if kind == "unlink":
                updates[path] = None
            elif kind == "symlink":
                updates[path] = _symlink_entry(str(delta.get("target", "")))
            else:
                data = delta.get("data")
                if not isinstance(data, (bytes, bytearray)):
                    raise CuiError("CUI-E-100", "file delta requires bytes data", field="data", details={"path": path})
                raw = bytes(data)
                stored = self.cas.put(raw, codec=str(delta.get("codec", "raw")))
                updates[path] = _file_entry(
                    blob_oid=str(stored["oid"]),
                    content=str(stored["content_oid"]),
                    size=len(raw),
                    mode=int(delta.get("mode", 0o644)),
                )
            changed.append(path)

        if not updates:
            return {"root_oid": base_root or self.empty_root(), "changed_paths": []}

        # Bucket updates by path hash so the rebuild below only touches the
        # branches on the affected paths (shared prefixes are rebuilt once).
        root_oid = self._rebuild(base_root, updates, 0)
        return {"root_oid": root_oid or self.empty_root(), "changed_paths": changed}

    def _rebuild(
        self,
        node_oid: str | None,
        updates: Mapping[str, dict[str, Any] | None],
        depth: int,
    ) -> str | None:
        if not updates:
            return node_oid
        if depth == MAX_DEPTH:
            existing = self._get_obj(node_oid).get("e", {}) if node_oid is not None else {}
            entries = dict(existing)
            for path, entry in updates.items():
                if entry is None:
                    entries.pop(path, None)
                else:
                    entries[path] = entry
            if not entries:
                return None
            return self._put_obj({"v": TREE_VERSION, "t": "l", "e": entries})

        if node_oid is None:
            children: dict[int, str] = {}
        else:
            node = self._get_obj(node_oid)
            children = self._children(node) if node.get("t") == "b" else {}

        groups: dict[int, dict[str, dict[str, Any] | None]] = {}
        for path, entry in updates.items():
            nib = _nibbles(path)[depth]
            groups.setdefault(nib, {})[path] = entry

        for nib, sub in groups.items():
            rebuilt = self._rebuild(children.get(nib), sub, depth + 1)
            if rebuilt is None:
                children.pop(nib, None)
            else:
                children[nib] = rebuilt

        if not children:
            return None
        return self._put_obj(self._branch(children))

    # -- read-only inspection -----------------------------------------
    def entries(self, root: str | None) -> dict[str, dict[str, Any]]:
        if root is None:
            return {}
        result: dict[str, dict[str, Any]] = {}
        seen: set[str] = set()

        def walk(branch_oid: str) -> None:
            if branch_oid in seen:
                raise CuiError("CUI-E-209", "tree cycle detected", field="oid")
            seen.add(branch_oid)
            node = self._get_obj(branch_oid)
            if node.get("t") == "l":
                for path, entry in node.get("e", {}).items():
                    result[str(path)] = dict(entry)
                return
            for child in node.get("c", []):
                walk(str(child))

        walk(root)
        return dict(sorted(result.items()))

    def diff(
        self,
        from_root: str | None,
        to_root: str | None,
        paths: Iterable[str] | None = None,
    ) -> list[dict[str, Any]]:
        if paths is None:
            keys = sorted(set(self.entries(from_root)) | set(self.entries(to_root)))
        else:
            keys = [normalize_path(p) for p in paths]
        out: list[dict[str, Any]] = []
        for path in keys:
            before = self.get(from_root, path)
            after = self.get(to_root, path)
            if self._entry_key(before) != self._entry_key(after):
                out.append({"path": path, "before": before, "after": after})
        return out

    @staticmethod
    def _entry_key(entry: Mapping[str, Any] | None) -> Any:
        if entry is None:
            return None
        return (
            entry.get("kind"),
            entry.get("content_oid"),
            entry.get("blob_oid"),
            entry.get("target"),
            entry.get("size"),
        )

    def children(self, oid: str) -> list[str]:
        node = self._get_obj(oid)
        if node.get("t") == "b":
            return [str(v) for v in node.get("c", [])]
        refs = []
        for entry in node.get("e", {}).values():
            blob = entry.get("blob_oid")
            if blob:
                refs.append(str(blob))
        return refs

    def verify(self, root: str | None, deep: bool = True) -> dict[str, Any]:
        if root is None:
            return {"ok": True, "bad_oids": [], "missing": [], "checked": 0}
        bad: list[str] = []
        missing: list[str] = []
        checked = 0
        seen: set[str] = set()

        def walk(branch_oid: str) -> None:
            nonlocal checked
            if branch_oid in seen:
                return
            seen.add(branch_oid)
            try:
                node = self._get_obj(branch_oid)
                checked += 1
            except CuiError as exc:
                if exc.code in ("CUI-E-202", "CUI-E-203"):
                    missing.append(branch_oid)
                    return
                bad.append(branch_oid)
                return
            if node.get("t") == "b":
                for child in node.get("c", []):
                    walk(str(child))
                return
            for path, entry in node.get("e", {}).items():
                blob = entry.get("blob_oid")
                if not blob:
                    continue
                try:
                    payload = self.cas.get(str(blob))
                    checked += 1
                except CuiError as exc:
                    if exc.code in ("CUI-E-202", "CUI-E-203"):
                        missing.append(str(blob))
                        continue
                    bad.append(str(blob))
                    continue
                if deep and content_oid(payload) != entry.get("content_oid"):
                    bad.append(str(blob))

        walk(root)
        return {
            "ok": not bad and not missing,
            "bad_oids": sorted(set(bad)),
            "missing": sorted(set(missing)),
            "checked": checked,
        }

    def changed_only_paths(self, root: str | None) -> dict[str, dict[str, Any]]:
        return self.entries(root)
