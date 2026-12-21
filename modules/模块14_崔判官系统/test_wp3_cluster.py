import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError  # noqa: E402
from track_b import retention as ret  # noqa: E402
from track_b.cas import DiskCAS, MemoryCAS  # noqa: E402
from track_b.cluster import ClusterCoordinator, content_dedup_report, dedup_report  # noqa: E402
from track_b.djct import DJCT  # noqa: E402
from track_b.oid import content_oid, oid_bits  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _tempdir() -> str:
    return tempfile.mkdtemp(prefix="wp3_cluster_", dir=DATA_DIR)


class TestCrossSessionCAS(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.cas_dir = os.path.join(self.root, "shared-cas")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_two_sessions_store_content_once(self):
        session_a = DJCT(os.path.join(self.root, "a"), cas=DiskCAS(self.cas_dir))
        session_b = DJCT(os.path.join(self.root, "b"), cas=DiskCAS(self.cas_dir))
        session_a.put_change("a.txt", "add", data=b"same-content")
        session_b.put_change("b.txt", "add", data=b"same-content")
        content = content_oid(b"same-content")
        dedup = content_dedup_report(session_a.cas, [content, content])
        self.assertTrue(dedup["content_stored_once"])
        self.assertEqual(dedup["distinct_objects"], 1)
        report = dedup_report(session_a.cas.put_calls + session_b.cas.put_calls, session_a.cas.dedup_hits + session_b.cas.dedup_hits, session_a.cas.count_objects())
        self.assertTrue(report["stores_once"])
        self.assertEqual(
            session_a.tree.get(session_a._latest_root, "a.txt")["blob_oid"],
            session_b.tree.get(session_b._latest_root, "b.txt")["blob_oid"],
        )
        self.assertEqual(oid_bits(session_a.tree.get(session_a._latest_root, "a.txt")["content_oid"]), 256)

        def red():
            assert dedup["distinct_objects"] == 2, "counterfactual: duplicate content stored twice across sessions"

        def green():
            assert dedup["distinct_objects"] == 1
            assert dedup["content_stored_once"] is True
            assert report["stores_once"] is True
            assert report["dedup_hits"] >= 1

        rec = RECORDER.case("CAS-DEDUP-CROSS-SESSION-DJCT", red, green)
        self.assertTrue(rec["pair_ok"])


class TestLeases(unittest.TestCase):
    def test_lease_conflict_and_fencing(self):
        cluster = ClusterCoordinator()
        first = cluster.lease("root:42", 60_000)
        with self.assertRaises(CuiError) as ctx:
            cluster.lease("root:42", 60_000)
        self.assertEqual(ctx.exception.code, "CUI-E-303")
        cluster.release(first["lease_id"])
        second = cluster.lease("root:42", 60_000)
        self.assertGreater(second["fencing_token"], first["fencing_token"])

    def test_paused_rejects_lease_and_quorum(self):
        cluster = ClusterCoordinator()
        cluster.set_mode("hot_only", "partition")
        self.assertFalse(cluster.quorum("gc-sweep")["ok"])
        cluster.set_mode("paused", "quorum lost")
        with self.assertRaises(CuiError) as ctx:
            cluster.lease("x", 1000)
        self.assertEqual(ctx.exception.code, "CUI-E-506")

    def test_safe_point_is_min(self):
        cluster = ClusterCoordinator()
        point = cluster.safe_point([{"instance_id": "a", "last_seq": 9}, {"instance_id": "b", "last_seq": 4}])
        self.assertEqual(point["global_seq"], 4)
        self.assertEqual(point["status"], "complete")


class TestDistributedGC(unittest.TestCase):
    def test_mark_unions_both_sessions_and_sweeps_orphan(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root_a = tree.apply(None, [{"path": "a.txt", "kind": "add", "data": b"a"}])["root_oid"]
        root_b = tree.apply(None, [{"path": "b.txt", "kind": "add", "data": b"b"}])["root_oid"]
        blob_a = tree.get(root_a, "a.txt")["blob_oid"]
        blob_b = tree.get(root_b, "b.txt")["blob_oid"]
        orphan = cas.put(b"orphan")["oid"]

        normal = ret.gc_plan(cas, tree, [root_a, root_b], grace_ms=0, quorum_ok=True)
        self.assertFalse(normal["deferred"])
        self.assertTrue(cas.has(blob_a))
        self.assertTrue(cas.has(blob_b))
        self.assertFalse(cas.has(orphan))

        def red():
            assert cas.has(orphan), "counterfactual: distributed GC missed an unreachable object"

        def green():
            assert cas.has(blob_a) and cas.has(blob_b)
            assert not cas.has(orphan)

        rec = RECORDER.case("DIST-GC-UNION-MARK", red, green, "mark union of both sessions; orphan swept")
        self.assertTrue(rec["pair_ok"])

    def test_partition_marks_only(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "a", "kind": "add", "data": b"a"}])["root_oid"]
        orphan = cas.put(b"orphan3")["oid"]
        deferred = ret.gc_plan(cas, tree, [root], grace_ms=0, quorum_ok=False)
        self.assertTrue(deferred["deferred"])
        self.assertTrue(cas.has(orphan))


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "cluster",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "cluster.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "cas.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "djct.py")),
        ],
        metrics={"cross_session_objects": 1, "oid_bits": 256, "partition_defers": True},
        undecidable=[
            "Cluster semantics are a single-process simulation; real multi-process fencing/quorum (Z-3/Z-8/Z-9) remains WP4",
        ],
        notes="FC9: cross-session CAS dedup, 256-bit OID, leases/fencing, distributed GC union-mark and partition defer.",
    )
    sys.exit(0 if ok else 1)
