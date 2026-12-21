import base64
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError, FIVE_TIMEPOINTS  # noqa: E402
from track_b.djct import DJCT  # noqa: E402
from track_b.wp3_evidence import DATA_DIR, RedGreenRecorder, run_suite_and_write  # noqa: E402

RECORDER = RedGreenRecorder()
os.makedirs(DATA_DIR, exist_ok=True)


def _tempdir() -> str:
    return tempfile.mkdtemp(prefix="wp3_djct_", dir=DATA_DIR)


class TestDJCTLifecycle(unittest.TestCase):
    def setUp(self):
        self.root = _tempdir()
        self.service = DJCT(self.root)

    def tearDown(self):
        try:
            self.service.close()
        finally:
            shutil.rmtree(self.root, ignore_errors=True)

    def test_end_to_end(self):
        first = self.service.put_change("src/a.py", "add", data=b"v1")
        self.assertEqual(first["root_oid"], self.service._latest_root)
        cp1 = self.service.checkpoint("manual", coverage="complete")
        self.assertEqual(cp1["seq"], 1)
        ref = self.service.checkpoint_ref()
        self.assertEqual(ref.seq, 1)
        self.assertEqual(ref.root, cp1["root_tree_oid"])

        self.service.put_change("src/a.py", "change", data=b"v2")
        cp2 = self.service.checkpoint("manual", coverage="partial")
        self.assertEqual(cp2["seq"], 2)
        self.assertEqual(self.service.registry.get(1)["root_tree_oid"], cp1["root_tree_oid"])
        self.assertEqual(self.service.tree.get(self.service._latest_root, "src/a.py")["size"], 2)

        status = self.service.status()
        self.assertEqual(status["last_seq"], 2)
        self.assertEqual(status["state"], "ready")
        self.assertEqual(status["coverage"], "partial")

    def test_capture_fs_changed_base64(self):
        data = base64.b64encode(b"captured").decode("ascii")
        result = self.service.capture(
            {
                "event_type": "fs.changed",
                "session_id": "s1",
                "payload": {"path": "c.txt", "kind": "add", "data": data},
            }
        )
        self.assertFalse(result["idempotent"])
        self.assertEqual(result["coverage"], "complete")
        self.assertEqual(self.service.tree.get(self.service._latest_root, "c.txt")["size"], 8)
        again = self.service.capture(
            {
                "event_type": "fs.changed",
                "session_id": "s1",
                "payload": {"path": "c.txt", "kind": "add", "data": data},
            }
        )
        self.assertTrue(again["idempotent"])

    def test_bash_coverage_is_never_complete(self):
        bash = self.service.capture(
            {"event_type": "action.settled", "tool": "bash", "payload": {"status": "ok", "exit_code": 0}}
        )
        self.assertEqual(bash["coverage"], "partial")
        edit = self.service.capture(
            {"event_type": "action.settled", "tool": "edit", "payload": {"status": "ok", "exit_code": 0}}
        )
        self.assertEqual(edit["coverage"], "complete")
        blind = self.service.capture(
            {
                "event_type": "fs.changed",
                "payload": {"path": "z.txt", "kind": "add", "data": base64.b64encode(b"z").decode("ascii"), "watcher_coverage": 0},
            }
        )
        self.assertEqual(blind["coverage"], "undecidable")

        def red():
            assert bash["coverage"] == "complete", "counterfactual: bash true-write must never be complete"

        def green():
            assert bash["coverage"] == "partial"
            assert edit["coverage"] == "complete"
            assert blind["coverage"] == "undecidable"

        rec = RECORDER.case("COVERAGE-BASH-PARTIAL", red, green)
        self.assertTrue(rec["pair_ok"])

    def test_five_timepoints_are_all_published(self):
        for name in FIVE_TIMEPOINTS:
            cp = self.service.five_timepoint_checkpoint(name, coverage="complete")
            self.assertEqual(cp["five_timepoint"], name)
            self.assertEqual(cp["trigger"], "five_timepoint")
        published = [cp for cp in self.service.registry.list() if cp["status"] == "published"]
        self.assertEqual(len(published), 5)
        self.assertEqual({cp["five_timepoint"] for cp in published}, set(FIVE_TIMEPOINTS))

        def red():
            assert len(published) == 4, "counterfactual: five timepoints collapsed to four"

        def green():
            assert len(published) == 5
            assert {cp["five_timepoint"] for cp in published} == set(FIVE_TIMEPOINTS)

        rec = RECORDER.case("FIVE-TIMEPOINTS-5", red, green)
        self.assertTrue(rec["pair_ok"])

    def test_rollback_guard_and_apply(self):
        self.service.put_change("x.txt", "add", data=b"one")
        cp1 = self.service.checkpoint("manual", coverage="complete")
        self.service.put_change("x.txt", "change", data=b"two")
        current = self.service.tree.get(self.service._latest_root, "x.txt")["content_oid"]

        wrong = self.service.rollback(
            ["x.txt"], expected_post_image={"x.txt": "sha256:" + "0" * 64}, target_seq=cp1["seq"]
        )
        self.assertEqual(wrong["applied"], [])
        self.assertEqual(len(wrong["conflict"]), 1)
        self.assertEqual(self.service.tree.get(self.service._latest_root, "x.txt")["content_oid"], current)

        def red():
            result = self.service.rollback(
                ["x.txt"], expected_post_image={"x.txt": "sha256:" + "0" * 64}, target_seq=cp1["seq"]
            )
            assert result["applied"], "counterfactual: guard must not block a mismatched post-image"

        def green():
            result = self.service.rollback(
                ["x.txt"], expected_post_image={"x.txt": "sha256:" + "0" * 64}, target_seq=cp1["seq"]
            )
            assert result["applied"] == []
            assert result["conflict"]
            ok = self.service.rollback(
                ["x.txt"], expected_post_image={"x.txt": current}, target_seq=cp1["seq"]
            )
            assert ok["applied"] == ["x.txt"]
            assert self.service.tree.get(self.service._latest_root, "x.txt")["size"] == 3

        rec = RECORDER.case("ROLLBACK-GUARD", red, green)
        self.assertTrue(rec["pair_ok"])

    def test_verify_reports_missing_path(self):
        self.service.put_change("keep.txt", "add", data=b"k")
        self.service.checkpoint("manual")
        self.assertTrue(self.service.verify()["ok"])
        report = self.service.verify(["absent.txt"])
        self.assertFalse(report["ok"])
        self.assertIn("absent.txt", report["missing"])


class TestDJCTCorruption(unittest.TestCase):
    def test_verify_detects_corrupt_blob(self):
        root = _tempdir()
        service = DJCT(root)
        try:
            service.put_change("c.txt", "add", data=b"corruptible")
            service.checkpoint("manual")
            blob_oid = service.tree.get(service._latest_root, "c.txt")["blob_oid"]
            path = service.cas._object_path(blob_oid)
            with open(path, "r+b") as handle:
                blob = bytearray(handle.read())
                blob[-1] ^= 0xFF
                handle.seek(0)
                handle.write(blob)
            report = service.verify()
            self.assertFalse(report["ok"])
            self.assertTrue(report["missing"] or report["hash_mismatch"])
        finally:
            service.close()
            shutil.rmtree(root, ignore_errors=True)


class TestRedGreen(unittest.TestCase):
    def test_zzz_all_pairs(self):
        RECORDER.assert_all_pairs()


if __name__ == "__main__":
    module_file = os.path.abspath(__file__)
    ok = run_suite_and_write(
        "djct",
        sys.modules[__name__],
        RECORDER,
        [
            module_file,
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "djct.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "manifest.py")),
            os.path.abspath(os.path.join(os.path.dirname(module_file), "track_b", "journal.py")),
        ],
        metrics={"five_timepoints": len(FIVE_TIMEPOINTS), "default_coverage": "partial"},
        undecidable=[
            "Rollback capability signature (single-use/expiry, U6/human) is Z-5 pending V3/human decision",
        ],
        notes="FC7/FC10 support: DJCT lifecycle, five-timepoint publishing, guard-style rollback, verify, capture.",
    )
    sys.exit(0 if ok else 1)
