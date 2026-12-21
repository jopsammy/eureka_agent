import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError  # noqa: E402
from track_b.cas import MemoryCAS  # noqa: E402
from track_b.djct import DJCT  # noqa: E402
from track_b.journal import Journal, canonical_json  # noqa: E402
from track_b.oid import sha256_hex  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _tempdir() -> str:
    return tempfile.mkdtemp(prefix="wp3_tree_", dir=DATA_DIR)


class TestTree(unittest.TestCase):
    def test_apply_get_diff_verify(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root0 = tree.empty_root()
        r1 = tree.apply(root0, [
            {"path": "src/a.py", "kind": "add", "data": b"alpha"},
            {"path": "src/b.py", "kind": "add", "data": b"beta"},
        ])
        self.assertEqual(sorted(r1["changed_paths"]), ["src/a.py", "src/b.py"])
        self.assertEqual(tree.get(r1["root_oid"], "src/a.py")["size"], 5)
        r2 = tree.apply(r1["root_oid"], [{"path": "src/a.py", "kind": "change", "data": b"alpha2"}])
        self.assertEqual(tree.get(r2["root_oid"], "src/a.py")["size"], 6)
        diff = tree.diff(r1["root_oid"], r2["root_oid"])
        self.assertEqual([d["path"] for d in diff], ["src/a.py"])
        report = tree.verify(r2["root_oid"])
        self.assertTrue(report["ok"])
        self.assertEqual(len(tree.entries(r2["root_oid"])), 2)

    def test_symlink_and_unlink(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        r = tree.apply(None, [
            {"path": "link", "kind": "symlink", "target": "src/a.py"},
            {"path": "src/a.py", "kind": "add", "data": b"a"},
        ])
        self.assertEqual(tree.get(r["root_oid"], "link")["target"], "src/a.py")
        r2 = tree.apply(r["root_oid"], [{"path": "src/a.py", "kind": "unlink"}])
        self.assertIsNone(tree.get(r2["root_oid"], "src/a.py"))
        self.assertIsNotNone(tree.get(r2["root_oid"], "link"))

    def test_path_traversal_rejected(self):
        tree = TreeStore(MemoryCAS())
        with self.assertRaises(CuiError) as ctx:
            tree.apply(None, [{"path": "../escape", "kind": "add", "data": b"x"}])
        self.assertEqual(ctx.exception.code, "CUI-E-102")

    def test_unc_and_ads_rejected(self):
        tree = TreeStore(MemoryCAS())
        with self.assertRaises(CuiError) as unc:
            tree.apply(None, [{"path": "//server/share/x", "kind": "add", "data": b"x"}])
        self.assertEqual(unc.exception.code, "CUI-E-104")
        with self.assertRaises(CuiError) as ads:
            tree.apply(None, [{"path": "file.txt:stream", "kind": "add", "data": b"x"}])
        self.assertEqual(ads.exception.code, "CUI-E-105")


class TestODeltaWriteBounded(unittest.TestCase):
    @staticmethod
    def _build(cas: MemoryCAS, n: int) -> str:
        tree = TreeStore(cas)
        deltas = [
            {"path": f"d{i % 64}/f{i}.txt", "kind": "add", "data": f"payload-{i}".encode()}
            for i in range(n)
        ]
        return tree.apply(None, deltas)["root_oid"]

    @staticmethod
    def _delta_puts(n: int, delta: int) -> int:
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = TestODeltaWriteBounded._build(cas, n)
        before = cas.put_calls
        deltas = [
            {"path": f"d{(i * 7) % 64}/f{i}.txt", "kind": "change", "data": f"updated-{i}".encode()}
            for i in range(delta)
        ]
        tree.apply(root, deltas)
        return cas.put_calls - before

    def test_puts_do_not_scale_with_F(self):
        small = self._delta_puts(200, 10)
        large = self._delta_puts(2000, 10)
        # HAMT depth is 8, so Delta=10 touches at most ~8 nodes/path, but shared
        # prefixes reduce it; the key property is F-independence below.
        self.assertLessEqual(large, 12 * 10 + 12)
        self.assertLessEqual(abs(large - small), 5)

        def red():
            assert large >= 2000, "counterfactual: writing Delta=10 must not touch all F"

        def green():
            assert large <= 12 * 10 + 12, f"Delta=10 touched {large} CAS writes"
            assert abs(large - small) <= 5, f"Delta=10 F-dependence: small={small} large={large}"

        rec = RECORDER.case("TREE-ODELTA-BOUNDED", red, green, "CAS writes per Delta=10 independent of F")
        self.assertTrue(rec["pair_ok"])


class TestCheckpointO1(unittest.TestCase):
    def test_checkpoint_never_walks_tree(self):
        root = _tempdir()
        try:
            service = DJCT(root, cas=MemoryCAS())
            service.put_change("a.txt", "add", data=b"a")
            real_entries = service.tree.entries
            real_children = service.tree.children

            def counting_case():
                calls = {"entries": 0, "children": 0}

                def entries(root_oid):
                    calls["entries"] += 1
                    return real_entries(root_oid)

                def children(oid):
                    calls["children"] += 1
                    return real_children(oid)

                with mock.patch.object(service.tree, "entries", entries):
                    with mock.patch.object(service.tree, "children", children):
                        cp = service.checkpoint("manual", coverage="complete")
                return cp, calls

            cp, calls = counting_case()
            self.assertEqual(cp["status"], "published")
            self.assertEqual(calls["entries"], 0)
            self.assertEqual(calls["children"], 0)

            def red():
                _cp, red_calls = counting_case()
                assert red_calls["entries"] > 0, "counterfactual: checkpoint must walk the tree"

            def green():
                _cp, green_calls = counting_case()
                assert green_calls["entries"] == 0
                assert green_calls["children"] == 0

            rec = RECORDER.case("DJCT-O1-NO-WALK", red, green, "publish reads cached root only")
            self.assertTrue(rec["pair_ok"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestJournal(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.journal = Journal(self.root)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_chain_and_replay(self):
        rec1 = self.journal.append("delta", {"x": 1}, "k1")
        rec2 = self.journal.append("delta", {"x": 2}, "k2")
        self.assertEqual(rec1["prev_hash"], "0" * 64)
        self.assertEqual(rec2["prev_hash"], rec1["hash"])
        body = {k: v for k, v in rec2.items() if k not in ("hash", "idempotent")}
        self.assertEqual(rec2["hash"], sha256_hex(canonical_json(body)))
        self.assertEqual([r["seq"] for r in self.journal.replay(1)], [2])

    def test_idempotent_key_reuse(self):
        self.journal.append("delta", {"x": 1}, "same")
        again = self.journal.append("delta", {"x": 1}, "same")
        self.assertTrue(again.get("idempotent"))
        with self.assertRaises(CuiError) as ctx:
            self.journal.append("delta", {"x": 2}, "same")
        self.assertEqual(ctx.exception.code, "CUI-E-303")

    def test_torn_tail_truncated(self):
        self.journal.append("delta", {"x": 1}, "k1")
        self.journal.append("delta", {"x": 2}, "k2")
        with open(self.journal.path, "ab") as handle:
            handle.write(b'{"seq":3,"broken')
        reopened = Journal(self.root)
        self.assertTrue(reopened.torn_tail)
        self.assertEqual(reopened.last_seq, 2)
        self.assertEqual(len(reopened.records), 2)

        def red():
            assert reopened.torn_tail is False, "counterfactual: torn tail silently accepted"

        def green():
            assert reopened.torn_tail is True
            assert reopened.last_seq == 2

        rec = RECORDER.case("JOURNAL-TORN-TAIL", red, green)
        self.assertTrue(rec["pair_ok"])


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "tree_journal",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "tree.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "journal.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "djct.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "manifest.py")),
        ],
        metrics=lambda: {"delta10_small_puts": TestODeltaWriteBounded._delta_puts(200, 10), "delta10_large_puts": TestODeltaWriteBounded._delta_puts(2000, 10)},
        undecidable=[
            "Sharded trie is an implementation of the logical tree; a real filesystem directory node with >256 children would require additional sharding",
        ],
        notes="FC7 support: checkpoint walks no tree; O(Delta) CAS writes bounded and F-independent. WAL torn-tail recovery.",
    )
    sys.exit(0 if ok else 1)
