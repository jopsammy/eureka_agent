import datetime as dt
import os
import shutil
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from track_b import retention as ret  # noqa: E402
from track_b.cas import MemoryCAS  # noqa: E402
from track_b.djct import DJCT  # noqa: E402
from track_b.tree import TreeStore  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _iso(epoch: float) -> str:
    return dt.datetime.fromtimestamp(epoch, dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _cp(seq: int, root: str, age_hours: float, now: float, five: str | None = None) -> dict:
    return {
        "seq": seq,
        "checkpoint_id": f"cp-{seq}",
        "root_tree_oid": root,
        "manifest_oid": None,
        "created_ts": _iso(now - age_hours * 3600.0),
        "five_timepoint": five,
    }


class TestKeepSet(unittest.TestCase):
    def test_near_dense_far_sparse_five_timepoint_forced(self):
        now = time.time()
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "p.txt", "kind": "add", "data": b"v"}])["root_oid"]
        cps = [_cp(1, root, 0.5, now), _cp(2, root, 1.5, now)]
        cps += [_cp(i, root, age, now) for i, age in enumerate((240, 480, 720, 960, 1200, 1440, 1680, 1920, 2100, 2160), start=10)]
        cps.append(_cp(99, root, 720, now, five="geass_start"))
        plan = ret.compute_keep_set(cps, now, ret.RetentionConfig(N=90))
        seqs = {cp["seq"] for cp in plan["keep"]}
        self.assertIn(1, seqs)
        self.assertIn(2, seqs)
        self.assertIn(99, seqs, "five-timepoint must be retained inside horizon")
        self.assertGreater(plan["stats"]["keep"], 0)
        self.assertEqual(plan["stats"]["five_timepoints_kept"], 1)

    def test_per_path_version_cap(self):
        now = time.time()
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = None
        cps = []
        for i in range(10):
            root = tree.apply(root, [{"path": "hot.txt", "kind": "change" if root else "add", "data": f"v{i}".encode()}])["root_oid"]
            cps.append(_cp(i + 1, root, 10.0 - i, now))
        result = ret.enforce_per_path_versions(cps, tree, K=7)
        self.assertEqual(result["dropped_versions"], 3)
        self.assertEqual(len(result["kept_versions"]["hot.txt"]), 7)


class TestSAFinalRoot(unittest.TestCase):
    def test_sa_uses_final_root_net_change(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        now = time.time()
        root = None
        cps = []
        for i in range(5):
            root = tree.apply(root, [{"path": "p.txt", "kind": "change" if root else "add", "data": f"version-{i}".encode()}])["root_oid"]
            cps.append(_cp(i + 1, root, 100 - i, now))
        working_set = sum(int(cas.stat(oid)["size_stored"]) for oid in cas.all_oids()) + 4096
        result = ret.sa(cps, tree, cas, working_set)
        self.assertEqual(result["basis"], "final_root_net_change")
        self.assertEqual(result["final_seq"], 5)
        self.assertLess(result["retained_bytes"], result["emitted_bytes"])
        self.assertLess(result["sa_percent"], result["emitted_sa_percent"])

        def red():
            assert result["sa_percent"] > result["emitted_sa_percent"], "counterfactual: final root must not exceed emitted"

        def green():
            assert result["sa_percent"] <= result["emitted_sa_percent"]
            assert result["retained_bytes"] < result["emitted_bytes"]
            assert result["basis"] == "final_root_net_change"

        rec = RECORDER.case("SA-FINAL-ROOT", red, green, "SA = net change of final kept root")
        self.assertTrue(rec["pair_ok"])


class TestGC(unittest.TestCase):
    def test_orphan_swept_reachable_kept(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "kept.txt", "kind": "add", "data": b"kept"}])["root_oid"]
        kept_blob = tree.get(root, "kept.txt")["blob_oid"]
        orphan = cas.put(b"orphan")["oid"]
        result = ret.gc_plan(cas, tree, [root], grace_ms=0)
        self.assertFalse(result["deferred"])
        self.assertTrue(cas.has(kept_blob))
        self.assertFalse(cas.has(orphan))

        def red():
            assert cas.has(orphan), "counterfactual: unreachable object survived GC"

        def green():
            assert not cas.has(orphan)
            assert cas.has(kept_blob)

        rec = RECORDER.case("GC-SWEEP-ORPHAN", red, green, "mark/sweep keeps reachable, drops orphan")
        self.assertTrue(rec["pair_ok"])

    def test_partition_defers_sweep(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "a", "kind": "add", "data": b"a"}])["root_oid"]
        orphan = cas.put(b"orphan2")["oid"]
        result = ret.gc_plan(cas, tree, [root], grace_ms=0, quorum_ok=False)
        self.assertTrue(result["deferred"])
        self.assertTrue(cas.has(orphan))

    def test_grace_defers_then_sweeps(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "a", "kind": "add", "data": b"a"}])["root_oid"]
        orphan = cas.put(b"grace-orphan")["oid"]
        first = ret.gc_plan(cas, tree, [root], now_epoch=time.time(), grace_ms=60_000)
        self.assertTrue(cas.has(orphan))
        self.assertTrue(cas.tombstoned(orphan))
        self.assertEqual(first["swept"], [])
        second = ret.gc_plan(cas, tree, [root], now_epoch=time.time() + 120.0, grace_ms=60_000)
        self.assertFalse(cas.has(orphan))
        self.assertEqual(len(second["swept"]), 1)

    def test_lease_protects_object(self):
        cas = MemoryCAS()
        tree = TreeStore(cas)
        root = tree.apply(None, [{"path": "a", "kind": "add", "data": b"a"}])["root_oid"]
        orphan = cas.put(b"leased")["oid"]
        cas.lease(orphan, 60_000)
        result = ret.gc_plan(cas, tree, [root], grace_ms=0)
        self.assertFalse(result["deferred"])
        self.assertTrue(cas.has(orphan))


class TestRetentionIntegration(unittest.TestCase):
    def test_djct_retention_shape(self):
        root = tempfile.mkdtemp(prefix="wp3_ret_", dir=DATA_DIR)
        try:
            service = DJCT(root, cas=MemoryCAS())
            for i in range(3):
                service.put_change(f"f{i}.txt", "add", data=f"v{i}".encode())
                service.checkpoint("manual", coverage="complete")
            plan = service.retention(working_set_bytes=10_000)
            self.assertTrue(plan["keep"])
            self.assertEqual(plan["sa"]["basis"], "final_root_net_change")
            self.assertIn("K", plan["versions"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "retention",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "retention.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "tree.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "djct.py")),
        ],
        metrics={"sa_basis": "final_root_net_change", "K": 7, "N": 90},
        undecidable=[
            "P5 SA ≈0.85% is a [推断] target; WP3 only validates the net-change accounting, not the production keep-set distribution",
            "zstd-9 compression is unavailable in this stdlib build, so compressed SA is not measured (WP4)",
        ],
        notes="FC8: keep-set near-dense/far-sparse, five-timepoint forced, SA by final root, GC mark/sweep + partition defer.",
    )
    sys.exit(0 if ok else 1)
