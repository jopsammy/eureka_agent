import hashlib
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui import cbor  # noqa: E402
from cui.constants import (  # noqa: E402
    MAX_DEPTH,
    SHARD_COUNT_FIXED,
    SHARD_MERKLE_DEPTH,
)
from cui.errors import CuiError  # noqa: E402
from cui.root import hashes  # noqa: E402
from cui.root.normalize import (  # noqa: E402
    NormalizedPath,
    detect_case_collisions,
    path_normalize,
)
from cui.root.nodes import (  # noqa: E402
    CollisionBucket,
    Internal,
    Leaf,
    RootNode,
    ShardRoot,
    ShardTreeNode,
    decode_node,
    entry_bytes,
    hex64,
)
from cui.root.tree import RootTree  # noqa: E402


def _sha_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class _MemoryCas:
    def __init__(self):
        self.nodes = {}
        self.blobs = {}
        self.content_index = {}
        self.tombstones = {}
        self.leases = {}
        self.put_node_calls = 0
        self.put_calls = 0
        self.get_calls = 0

    def put(self, data, codec="raw"):
        raw = bytes(data)
        oid = _sha_hex(raw)
        self.blobs.setdefault(oid, raw)
        self.content_index[oid] = oid
        self.put_calls += 1
        return {"oid": oid, "object_oid": oid, "content_oid": oid, "size_stored": len(raw)}

    def put_node(self, oid, canonical_bytes):
        raw = bytes(canonical_bytes)
        if oid in self.nodes and self.nodes[oid] != raw:
            raise CuiError("CUI-E-230", "immutable overwrite", field="oid")
        self.nodes[oid] = raw
        self.put_node_calls += 1
        return {"oid": oid}

    def get(self, oid):
        self.get_calls += 1
        if oid in self.nodes:
            return self.nodes[oid]
        if oid in self.blobs:
            return self.blobs[oid]
        raise CuiError("CUI-E-202", f"missing object {oid}", field="oid")

    def has(self, oid):
        return oid in self.nodes or oid in self.blobs

    def all_oids(self):
        return list(set(self.nodes) | set(self.blobs))

    def tombstone(self, oid):
        self.tombstones.setdefault(oid, time.time())

    def sweep(self, oid):
        self.nodes.pop(oid, None)
        self.blobs.pop(oid, None)
        self.tombstones.pop(oid, None)

    def lease(self, oid, ttl_ms):
        self.leases[oid] = time.time() + ttl_ms / 1000.0
        return {"oid": oid}

    def object_for_content(self, content_oid):
        return self.content_index.get(content_oid)

    def tombstone_ts(self, oid):
        return self.tombstones.get(oid, 0.0)

    def lease_until(self, oid):
        return self.leases.get(oid, 0.0)

    def drop(self, oid):
        self.nodes.pop(oid, None)
        self.blobs.pop(oid, None)

    def corrupt(self, oid, data):
        self.nodes[oid] = bytes(data)

    def node_oids(self, type_name):
        out = []
        for oid, data in self.nodes.items():
            try:
                obj = cbor.loads(data)
            except CuiError:
                continue
            if isinstance(obj, dict) and obj.get("t") == type_name:
                out.append(oid)
        return sorted(out)


class _RawCas(_MemoryCas):
    put_node = None


def _file_entry(cas, data, mode=0o644):
    ref = cas.put(data)
    return {
        "kind": "file",
        "mode": mode,
        "content_oid": ref["content_oid"],
        "object_oid": ref["oid"],
        "size": len(data),
    }


def _root_node(cas, ref):
    return RootNode.decode(cas.get(ref.root_oid))


class TestPathNormalize(unittest.TestCase):
    def test_rejection_codes(self):
        cases = [
            ("", "CUI-E-100"),
            (".", "CUI-E-100"),
            ("/abs", "CUI-E-101"),
            ("C:/abs", "CUI-E-101"),
            ("../x", "CUI-E-102"),
            ("a/../../x", "CUI-E-102"),
            ("//server/share", "CUI-E-104"),
            ("\\\\server\\share", "CUI-E-104"),
            ("file:stream", "CUI-E-105"),
            (b"\xff\xfe", "CUI-E-107"),
            ("a/", "CUI-E-114"),
            ("C:foo", "CUI-E-115"),
            ("a\x00b", "CUI-E-116"),
            ("a\x01b", "CUI-E-116"),
            ("a" * 256, "CUI-E-112"),
            ("/".join(["a"] * 2100), "CUI-E-111"),
        ]
        for raw, code in cases:
            with self.subTest(raw=repr(raw)[:40]):
                with self.assertRaises(CuiError) as ctx:
                    path_normalize(raw)
                self.assertEqual(ctx.exception.code, code)

    def test_symlink_component_rejected(self):
        with self.assertRaises(CuiError) as ctx:
            path_normalize("a/link/b", symlink_segments={"link"})
        self.assertEqual(ctx.exception.code, "CUI-E-103")

    def test_case_collision_detected(self):
        with self.assertRaises(CuiError) as ctx:
            path_normalize("A/x", case_check_against=["a/x"])
        self.assertEqual(ctx.exception.code, "CUI-E-106")
        groups = detect_case_collisions(["A/x", "a/x", "A/y"])
        self.assertEqual(groups, [["A/x", "a/x"]])

    def test_normalization_positive(self):
        norm = path_normalize("a\\b/./c/../d")
        self.assertEqual(norm.canonical, "a/b/d")
        self.assertEqual(norm.parts, ("a", "b", "d"))
        self.assertEqual(norm.normalization_version, 1)
        self.assertEqual(path_normalize("e\u0301").canonical, "\u00e9")
        self.assertEqual(path_normalize("dir/\u6587\u4ef6.txt").canonical, "dir/\u6587\u4ef6.txt")
        self.assertEqual(path_normalize("a/b").canonical, "a/b")


class TestNodes(unittest.TestCase):
    def setUp(self):
        self.cas = _MemoryCas()
        self.entry = _file_entry(self.cas, b"alpha")

    def test_leaf_roundtrip_and_hash(self):
        leaf = Leaf("src/a.txt", self.entry)
        data = leaf.canonical_bytes()
        back = Leaf.decode(data)
        self.assertEqual(back.path, "src/a.txt")
        self.assertEqual(back.node_hash(), leaf.node_hash())
        expected = hashes.h_leaf(
            "src/a.txt".encode("utf-8"), cbor.dumps(dict(leaf.entry))
        )
        self.assertEqual(leaf.node_hash(), expected)

    def test_internal_roundtrip(self):
        children = {0: b"\x00" * 32, 5: b"\x01" * 32}
        node = Internal.from_children(0, children, 2, 10)
        back = Internal.decode(node.canonical_bytes())
        self.assertEqual(back.children_map(), children)
        self.assertEqual(back.node_hash(), node.node_hash())
        self.assertEqual(back.depth, 0)

    def test_bucket_roundtrip(self):
        other = _file_entry(self.cas, b"beta")
        entries = (("a/b.txt", other), ("a/c.txt", self.entry))
        bucket = CollisionBucket(entries)
        back = CollisionBucket.decode(bucket.canonical_bytes())
        self.assertEqual(back.entries, entries)
        self.assertEqual(back.node_hash(), bucket.node_hash())

    def test_shard_and_shardnode_roundtrip(self):
        shard = ShardRoot(7, b"\x02" * 32, 3, 99, 1)
        self.assertEqual(ShardRoot.decode(shard.canonical_bytes()).node_hash(), shard.node_hash())
        node = ShardTreeNode(3, b"\x03" * 32, b"\x04" * 32)
        self.assertEqual(ShardTreeNode.decode(node.canonical_bytes()).node_hash(), node.node_hash())

    def test_root_roundtrip_and_oid_separation(self):
        root = RootNode(hashes.EMPTY_SHARD_MERKLE_ROOT, 0, 0, generation=3)
        data = root.canonical_bytes()
        back = RootNode.decode(data)
        self.assertEqual(back.global_root_hash, root.global_root_hash)
        self.assertEqual(back.root_oid(), _sha_hex(data))
        self.assertNotEqual(back.global_root_hash.hex(), back.root_oid())

    def test_unknown_field(self):
        leaf = Leaf("a.txt", self.entry)
        obj = leaf.to_map()
        obj["extra"] = 1
        with self.assertRaises(CuiError) as ctx:
            decode_node(cbor.dumps(obj))
        self.assertEqual(ctx.exception.code, "CUI-E-221")

        root = RootNode(hashes.EMPTY_SHARD_MERKLE_ROOT, 0, 0)
        obj = root.to_map()
        obj["shards"] = []
        with self.assertRaises(CuiError) as ctx:
            decode_node(cbor.dumps(obj))
        self.assertEqual(ctx.exception.code, "CUI-E-221")

        shard = ShardRoot(1, b"\x00" * 32, 0, 0)
        obj = shard.to_map()
        obj["owner_hint"] = "x"
        with self.assertRaises(CuiError) as ctx:
            decode_node(cbor.dumps(obj))
        self.assertEqual(ctx.exception.code, "CUI-E-221")

    def test_version_errors(self):
        leaf = Leaf("a.txt", self.entry)
        obj = leaf.to_map()
        obj["root_struct_version"] = 1
        with self.assertRaises(CuiError) as ctx:
            decode_node(cbor.dumps(obj))
        self.assertEqual(ctx.exception.code, "CUI-E-218")

        obj = leaf.to_map()
        obj["v"] = "cui.root/0.0.0"
        with self.assertRaises(CuiError) as ctx:
            decode_node(cbor.dumps(obj))
        self.assertEqual(ctx.exception.code, "CUI-E-218")

        with self.assertRaises(CuiError) as ctx:
            RootNode(hashes.EMPTY_SHARD_MERKLE_ROOT, 0, 0, serialization_version=2)
        self.assertEqual(ctx.exception.code, "CUI-E-219")

    def test_float_rejected(self):
        with self.assertRaises(CuiError) as ctx:
            cbor.dumps({"x": 1.5})
        self.assertEqual(ctx.exception.code, "CUI-E-222")
        bad = dict(self.entry)
        bad["size"] = 1.5
        with self.assertRaises(CuiError) as ctx:
            Leaf("a.txt", bad)
        self.assertEqual(ctx.exception.code, "CUI-E-222")

    def test_duplicate_key_rejected(self):
        raw = b"\xa2" + cbor.dumps("t") + cbor.dumps("leaf")
        raw += cbor.dumps("t") + cbor.dumps("leaf")
        with self.assertRaises(CuiError) as ctx:
            decode_node(raw)
        self.assertEqual(ctx.exception.code, "CUI-E-220")

    def test_root_hash_mismatch(self):
        root = RootNode(hashes.EMPTY_SHARD_MERKLE_ROOT, 0, 0)
        obj = root.to_map()
        obj["global_root_hash"] = b"\x00" * 32
        with self.assertRaises(CuiError) as ctx:
            RootNode.from_map(obj)
        self.assertEqual(ctx.exception.code, "CUI-E-213")


class TestTreeCore(unittest.TestCase):
    def setUp(self):
        self.cas = _MemoryCas()
        self.tree = RootTree(self.cas)

    def test_empty_root(self):
        root = self.tree.empty()
        self.assertEqual(root.shard_count, SHARD_COUNT_FIXED)
        self.assertEqual(root.shard_merkle_root, hashes.EMPTY_SHARD_MERKLE_ROOT.hex())
        self.assertEqual(root.total_entry_count, 0)
        self.assertEqual(root.total_bytes, 0)
        self.assertEqual(root.generation, 0)
        self.assertEqual(self.tree.entries(root), {})
        self.assertIsNone(self.tree.get(root, "any.txt"))
        self.assertTrue(self.tree.verify(root)["ok"])

    def test_build_determinism_and_order_independence(self):
        e1 = _file_entry(self.cas, b"alpha")
        e2 = _file_entry(self.cas, b"beta")
        root1 = self.tree.build({"src/a.txt": e1, "src/b.txt": e2})
        root2 = self.tree.build({"src/b.txt": e2, "src/a.txt": e1})
        self.assertEqual(root1.root_hash, root2.root_hash)
        self.assertEqual(root1.root_oid, root2.root_oid)
        self.assertEqual(self.tree.get(root1, "src/a.txt")["size"], 5)
        self.assertEqual(set(self.tree.entries(root1)), {"src/a.txt", "src/b.txt"})
        self.assertTrue(self.tree.verify(root1)["ok"])

    def test_generation_changes_oid_not_root_hash(self):
        e1 = _file_entry(self.cas, b"alpha")
        root1 = self.tree.build({"a.txt": e1}, generation=1)
        root2 = self.tree.build({"a.txt": e1}, generation=2)
        self.assertEqual(root1.root_hash, root2.root_hash)
        self.assertNotEqual(root1.root_oid, root2.root_oid)
        self.assertEqual(root2.generation, 2)

    def test_add_change_unlink_symlink(self):
        e1 = _file_entry(self.cas, b"alpha")
        base = self.tree.build({"src/a.txt": e1})
        added = self.tree.apply(base, [{"kind": "add", "path": "src/b.txt", "data": b"beta"}])
        root2 = added["root_ref"]
        self.assertEqual(root2.generation, base.generation + 1)
        self.assertEqual(self.tree.get(root2, "src/b.txt")["size"], 4)
        node = _root_node(self.cas, root2)
        self.assertEqual(node.prev_root_hash.hex(), base.root_hash)

        changed = self.tree.apply(root2, [{"kind": "change", "path": "src/a.txt", "data": b"alpha2"}])
        root3 = changed["root_ref"]
        self.assertEqual(self.tree.get(root3, "src/a.txt")["size"], 6)

        unlinked = self.tree.apply(root3, [{"kind": "unlink", "path": "src/b.txt"}])
        root4 = unlinked["root_ref"]
        self.assertIsNone(self.tree.get(root4, "src/b.txt"))

        linked = self.tree.apply(root4, [{"kind": "symlink", "path": "link", "target": "src/a.txt"}])
        root5 = linked["root_ref"]
        self.assertEqual(self.tree.get(root5, "link")["target"], "src/a.txt")
        self.assertTrue(self.tree.verify(root5)["ok"])

    def test_apply_noop_does_not_advance_generation(self):
        e1 = _file_entry(self.cas, b"alpha")
        base = self.tree.build({"a.txt": e1})
        result = self.tree.apply(base, [{"kind": "change", "path": "a.txt", "entry": e1}])
        self.assertEqual(result["root_ref"].generation, base.generation)
        self.assertEqual(result["root_ref"].root_hash, base.root_hash)

    def test_single_shard_materialization(self):
        e1 = _file_entry(self.cas, b"alpha")
        root = self.tree.build({"a.txt": e1})
        self.assertEqual(root.shard_count, SHARD_COUNT_FIXED)
        self.assertEqual(len(self.cas.node_oids("shard")), 1)
        self.assertEqual(len(self.cas.node_oids("shardnode")), SHARD_MERKLE_DEPTH)
        self.assertEqual(len(self.cas.node_oids("leaf")), 1)
        self.assertEqual(len(self.cas.node_oids("internal")), MAX_DEPTH)
        node = _root_node(self.cas, root)
        used = hashes.sha256(b"a.txt")[0]
        empty_key = (used + 1) % 256
        self.assertIsNone(self.tree._shard_leaf_hash(node, empty_key))

    def test_delete_last_entry_restores_implicit_empty_shard(self):
        e1 = _file_entry(self.cas, b"alpha")
        base = self.tree.build({"a.txt": e1})
        result = self.tree.apply(base, [{"kind": "unlink", "path": "a.txt"}])
        root2 = result["root_ref"]
        self.assertEqual(result["written_nodes"], 1)
        self.assertEqual(root2.total_entry_count, 0)
        self.assertEqual(root2.shard_merkle_root, hashes.EMPTY_SHARD_MERKLE_ROOT.hex())
        self.assertEqual(self.tree.entries(root2), {})
        self.assertTrue(self.tree.verify(root2)["ok"])

    def test_unlink_absent_path_is_noop(self):
        e1 = _file_entry(self.cas, b"alpha")
        base = self.tree.build({"a.txt": e1})
        result = self.tree.apply(base, [{"kind": "unlink", "path": "missing.txt"}])
        self.assertEqual(result["root_ref"].root_hash, base.root_hash)
        self.assertEqual(result["root_ref"].generation, base.generation)

    def test_entries_prefix(self):
        entries = {
            "src/a.txt": _file_entry(self.cas, b"a"),
            "src/b.txt": _file_entry(self.cas, b"b"),
            "other/c.txt": _file_entry(self.cas, b"c"),
        }
        root = self.tree.build(entries)
        self.assertEqual(set(self.tree.entries(root, "src")), {"src/a.txt", "src/b.txt"})
        self.assertEqual(set(self.tree.entries(root, "src/")), {"src/a.txt", "src/b.txt"})
        self.assertEqual(set(self.tree.entries(root, "")), set(entries))

    def test_children_edges(self):
        e1 = _file_entry(self.cas, b"alpha")
        root = self.tree.build({"a.txt": e1})
        root_children = self.tree.children(root.root_oid)
        self.assertEqual(root_children, [_root_node(self.cas, root).shard_merkle_root.hex()])
        leaf_oids = self.cas.node_oids("leaf")
        self.assertEqual(len(leaf_oids), 1)
        refs = self.tree.children(leaf_oids[0])
        self.assertIn(e1["object_oid"], refs)


class TestPutNodeFallback(unittest.TestCase):
    def test_build_read_proof_gc_without_put_node(self):
        cas = _RawCas()
        tree = RootTree(cas)
        entry = _file_entry(cas, b"alpha")
        root = tree.build({"a.txt": entry})
        self.assertEqual(tree.get(root, "a.txt")["size"], 5)
        self.assertTrue(tree.verify(root)["ok"])
        proof = tree.proof_generate(root, "a.txt")
        entry_hash = hashes.h_leaf(b"a.txt", cbor.dumps(dict(tree.get(root, "a.txt"))))
        result = tree.proof_verify(proof, root.root_hash, "a.txt", entry_hash)
        self.assertTrue(result["ok"])
        report = tree.gc_mark_sweep([root])
        self.assertFalse(report["aborted"])
        self.assertEqual(report["tombstoned"], [])
        self.assertTrue(set(cas.all_oids()) <= set(report["marked"]))


class TestDiffAndRename(unittest.TestCase):
    def setUp(self):
        self.cas = _MemoryCas()
        self.tree = RootTree(self.cas)

    def test_diff_add_modify_delete(self):
        e1 = _file_entry(self.cas, b"alpha")
        e2 = _file_entry(self.cas, b"beta")
        base = self.tree.build({"a.txt": e1, "b.txt": e2})
        r2 = self.tree.apply(base, [{"kind": "add", "path": "c.txt", "data": b"gamma"}])["root_ref"]
        r3 = self.tree.apply(r2, [{"kind": "change", "path": "a.txt", "data": b"alpha2"}])["root_ref"]
        r4 = self.tree.apply(r3, [{"kind": "unlink", "path": "b.txt"}])["root_ref"]

        d1 = {item["path"]: item["op"] for item in self.tree.diff(base, r2)}
        self.assertEqual(d1, {"c.txt": "add"})
        d2 = {item["path"]: item["op"] for item in self.tree.diff(r2, r3)}
        self.assertEqual(d2, {"a.txt": "modify"})
        d3 = {item["path"]: item["op"] for item in self.tree.diff(r3, r4)}
        self.assertEqual(d3, {"b.txt": "delete"})
        explicit = self.tree.diff(r3, r4, paths=["b.txt", "a.txt"])
        self.assertEqual([item["path"] for item in explicit], ["b.txt"])

    def test_rename_hint_identity_false(self):
        same = _file_entry(self.cas, b"same-content")
        base = self.tree.build({"old.txt": same})
        moved = self.tree.apply(
            base,
            [
                {"kind": "unlink", "path": "old.txt"},
                {"kind": "add", "path": "new.txt", "entry": same},
            ],
        )["root_ref"]
        diff = self.tree.diff(base, moved)
        hints = [item for item in diff if item["op"] == "rename_hint"]
        self.assertEqual(len(hints), 1)
        self.assertEqual(hints[0]["from"], "old.txt")
        self.assertEqual(hints[0]["to"], "new.txt")
        self.assertIs(hints[0]["identity"], False)
        self.assertNotIn("old.txt", [item["path"] for item in diff if item["op"] == "delete"])
        self.assertNotIn("new.txt", [item["path"] for item in diff if item["op"] == "add"])


class TestProof(unittest.TestCase):
    def setUp(self):
        self.cas = _MemoryCas()
        self.tree = RootTree(self.cas)
        entries = {}
        for index in range(20):
            entries[f"src/f{index:02d}.txt"] = _file_entry(self.cas, f"payload-{index}".encode())
        self.entries = entries
        self.root = self.tree.build(entries)

    def _entry_hash(self, path):
        entry = self.tree.get(self.root, path)
        return hashes.h_leaf(path.encode("utf-8"), cbor.dumps(dict(entry)))

    def test_proof_roundtrip(self):
        path = "src/f07.txt"
        proof = self.tree.proof_generate(self.root, path)
        self.assertLessEqual(len(proof), 65536)
        result = self.tree.proof_verify(proof, self.root.root_hash, path, self._entry_hash(path))
        self.assertTrue(result["ok"])
        self.assertEqual(result["computed_root"], self.root.root_hash)

    def test_proof_wrong_path_rejected(self):
        path = "src/f07.txt"
        proof = self.tree.proof_generate(self.root, path)
        result = self.tree.proof_verify(proof, self.root.root_hash, "src/f08.txt", self._entry_hash(path))
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "CUI-E-233")
        with self.assertRaises(AssertionError):
            self.assertTrue(result["ok"])

    def test_proof_wrong_entry_rejected(self):
        path = "src/f07.txt"
        proof = self.tree.proof_generate(self.root, path)
        result = self.tree.proof_verify(proof, self.root.root_hash, path, b"\x00" * 32)
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "CUI-E-215")
        with self.assertRaises(AssertionError):
            self.assertTrue(result["ok"])

    def test_proof_wrong_root_rejected(self):
        path = "src/f07.txt"
        proof = self.tree.proof_generate(self.root, path)
        result = self.tree.proof_verify(proof, "00" * 32, path, self._entry_hash(path))
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "CUI-E-213")
        with self.assertRaises(AssertionError):
            self.assertTrue(result["ok"])

    def test_proof_tampered_sibling_rejected(self):
        path = "src/f07.txt"
        proof = bytearray(self.tree.proof_generate(self.root, path))
        proof[-33] ^= 0x01
        result = self.tree.proof_verify(bytes(proof), self.root.root_hash, path, self._entry_hash(path))
        self.assertFalse(result["ok"])
        self.assertIn(
            result["code"],
            {"CUI-E-213", "CUI-E-212", "CUI-E-220", "CUI-E-234", "CUI-E-215", "CUI-E-218", "CUI-E-219"},
        )

    def test_proof_empty_shard_rejected(self):
        node = _root_node(self.cas, self.root)
        used = hashes.sha256(b"src/f07.txt")[0]
        candidate = None
        for index in range(1000):
            path = f"other/{index}.txt"
            if hashes.sha256(path.encode("utf-8"))[0] != used and self.tree._shard_leaf_hash(node, hashes.sha256(path.encode("utf-8"))[0]) is None:
                candidate = path
                break
        self.assertIsNotNone(candidate)
        with self.assertRaises(CuiError) as ctx:
            self.tree.proof_generate(self.root, candidate)
        self.assertEqual(ctx.exception.code, "CUI-E-211")


class TestGC(unittest.TestCase):
    def setUp(self):
        self.cas = _MemoryCas()
        self.tree = RootTree(self.cas)
        e1 = _file_entry(self.cas, b"alpha")
        e2 = _file_entry(self.cas, b"beta")
        self.root = self.tree.build({"a.txt": e1, "dir/b.txt": e2})
        self.reachable = set(self.cas.all_oids())

    def test_keep_set_does_not_delete_reachable(self):
        report = self.tree.gc_mark_sweep([self.root])
        self.assertFalse(report["aborted"])
        self.assertEqual(report["tombstoned"], [])
        self.assertEqual(report["swept"], [])
        self.assertTrue(self.reachable <= set(report["marked"]))
        self.assertTrue(self.reachable <= set(self.cas.all_oids()))

    def test_orphan_tombstoned_then_swept(self):
        orphan = self.cas.put(b"orphan")["oid"]
        start = time.time()
        first = self.tree.gc_mark_sweep([self.root], now=start, opts={"grace_s": 3600})
        self.assertIn(orphan, first["tombstoned"])
        self.assertNotIn(orphan, first["swept"])
        self.assertTrue(self.reachable <= set(self.cas.all_oids()))
        second = self.tree.gc_mark_sweep([self.root], now=start + 1, opts={"grace_s": 0})
        self.assertIn(orphan, second["swept"])
        self.assertFalse(self.cas.has(orphan))
        self.assertTrue(self.reachable <= set(self.cas.all_oids()))

    def test_missing_object_aborts_without_tombstone(self):
        internals = self.cas.node_oids("internal")
        self.assertTrue(internals)
        self.cas.drop(internals[0])
        report = self.tree.gc_mark_sweep([self.root])
        self.assertTrue(report["aborted"])
        self.assertEqual(report["code"], "CUI-E-226")
        self.assertEqual(report["tombstoned"], [])
        self.assertEqual(report["swept"], [])

    def test_decode_failure_aborts(self):
        internals = self.cas.node_oids("internal")
        self.cas.corrupt(internals[0], b"\xff\xff")
        report = self.tree.gc_mark_sweep([self.root])
        self.assertTrue(report["aborted"])
        self.assertEqual(report["code"], "CUI-E-910")
        self.assertEqual(report["tombstoned"], [])

    def test_hash_mismatch_aborts(self):
        internals = self.cas.node_oids("internal")
        self.assertGreaterEqual(len(internals), 2)
        first, second = internals[0], internals[1]
        self.cas.nodes[first], self.cas.nodes[second] = self.cas.nodes[second], self.cas.nodes[first]
        report = self.tree.gc_mark_sweep([self.root])
        self.assertTrue(report["aborted"])
        self.assertEqual(report["code"], "CUI-E-226")
        self.assertEqual(report["tombstoned"], [])


class TestIncrementalCost(unittest.TestCase):
    def _make_tree(self, count):
        cas = _MemoryCas()
        tree = RootTree(cas)
        entries = {}
        for index in range(count):
            path = f"bulk/{index // 100}/f{index:05d}.txt"
            entries[path] = _file_entry(cas, f"v0-{index}".encode())
        root = tree.build(entries)
        return cas, tree, root

    def test_apply_cost_is_bounded_by_delta(self):
        delta_paths = [f"bulk/0/f{index:05d}.txt" for index in range(50)]
        deltas = [{"kind": "change", "path": path, "data": b"v1"} for path in delta_paths]

        cas_small, tree_small, root_small = self._make_tree(1000)
        start = time.perf_counter()
        result_small = tree_small.apply(root_small, deltas)
        elapsed_small = time.perf_counter() - start

        cas_big, tree_big, root_big = self._make_tree(5000)
        start = time.perf_counter()
        result_big = tree_big.apply(root_big, deltas)
        elapsed_big = time.perf_counter() - start

        self.assertGreater(result_small["reused_nodes"], 0)
        self.assertGreater(result_big["reused_nodes"], 0)
        self.assertLess(result_small["written_nodes"], 1000)
        self.assertLess(result_big["written_nodes"], 2500)
        self.assertLessEqual(result_big["written_nodes"], result_small["written_nodes"] + 400)
        self.assertFalse(tree_big.verify(result_big["root_ref"])["ok"] is False)
        print(
            "incremental cost: F=1000 written=%d wall=%.3fs; F=5000 written=%d wall=%.3fs"
            % (
                result_small["written_nodes"],
                elapsed_small,
                result_big["written_nodes"],
                elapsed_big,
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
