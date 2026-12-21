"""WP2 Track A tests: checkpoint publish, MD5 rollback, five timepoints."""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import FIVE_TIMEPOINTS, CuiError  # noqa: E402
from track_a.checkpoints import CheckpointStore  # noqa: E402
from track_a.evidence import RedGreenRecorder, md5_file, now_iso, selfcheck, write_evidence  # noqa: E402
from track_a.five_tp import FiveTimepointRegistry  # noqa: E402
from track_a.runtime import TrackARuntime  # noqa: E402

REC = RedGreenRecorder()
DATA: dict[str, object] = {"md5": None, "five": None, "tempdirs": []}


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _read_text(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


class CheckpointRollbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        DATA["tempdirs"].append(self._tmp.name)
        self.worktree = os.path.join(self._tmp.name, "wt")
        self.data_dir = os.path.join(self._tmp.name, "data")
        os.makedirs(self.worktree)
        self.rt = TrackARuntime(self.worktree, self.data_dir, instance_id=f"test-{id(self)}")

    def tearDown(self) -> None:
        self.rt.close()
        self._tmp.cleanup()

    def _seed_three(self) -> list[str]:
        for i in range(3):
            _write(os.path.join(self.worktree, f"f{i}.txt"), f"v1-{i}")
        return [f"f{i}.txt" for i in range(3)]

    def test_checkpoint_publish_and_root(self) -> None:
        paths = self._seed_three()
        cp = self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        self.assertEqual(cp["status"], "published")
        self.assertEqual(len(cp["root"]), 64)
        self.assertEqual(cp["coverage"], "complete")
        self.assertEqual(sorted(cp["paths"]), sorted(paths))
        ckpt_file = os.path.join(self.rt.data_root, "checkpoints.jsonl")
        root_file = os.path.join(self.rt.data_root, "ROOT")
        self.assertTrue(os.path.exists(ckpt_file))
        with open(root_file, "rb") as f:
            self.assertEqual(len(f.read()), 32)

        def red() -> None:
            assert len(cp["paths"]) == 0, "counterfactual: checkpoint must capture zero paths"

        def green() -> None:
            assert len(cp["paths"]) == 3 and len(cp["root"]) == 64

        REC.case("checkpoint_captures_three_paths", red, green, "publish root + delta + checkpoints/ROOT")
        green()

    def test_rollback_only_target_md5(self) -> None:
        paths = self._seed_three()
        _write(os.path.join(self.worktree, "unrelated.txt"), "unrelated")
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        before = {p: md5_file(os.path.join(self.worktree, p)) for p in paths}
        unrelated_before = md5_file(os.path.join(self.worktree, "unrelated.txt"))

        for i in range(3):
            _write(os.path.join(self.worktree, f"f{i}.txt"), f"v2-{i}")
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        after = {p: md5_file(os.path.join(self.worktree, p)) for p in paths}

        result = self.rt.rollback(["f1.txt"], [after["f1.txt"]])
        rolled = {p: md5_file(os.path.join(self.worktree, p)) for p in paths}
        unrelated_after = md5_file(os.path.join(self.worktree, "unrelated.txt"))
        verify = self.rt.verify(paths)

        self.assertEqual(result["applied"], ["f1.txt"])
        self.assertEqual(rolled["f1.txt"], before["f1.txt"])
        self.assertEqual(rolled["f0.txt"], after["f0.txt"])
        self.assertEqual(rolled["f2.txt"], after["f2.txt"])
        self.assertEqual(unrelated_after, unrelated_before)
        self.assertTrue(all(item["ok"] for item in verify))

        DATA["md5"] = {
            "target": "f1.txt",
            "before": before,
            "after": after,
            "after_rollback": rolled,
            "unrelated": {"path": "unrelated.txt", "before": unrelated_before, "after": unrelated_after},
            "only_target_rolled_back": rolled["f1.txt"] == before["f1.txt"]
            and rolled["f0.txt"] == after["f0.txt"]
            and rolled["f2.txt"] == after["f2.txt"],
            "verify": verify,
            "applied": result["applied"],
            "conflict": result["conflict"],
            "skipped": result["skipped"],
        }

        def red() -> None:
            assert unrelated_after != unrelated_before, "counterfactual: rollback must have touched unrelated file"

        def green() -> None:
            assert unrelated_after == unrelated_before
            assert rolled["f1.txt"] == before["f1.txt"] and rolled["f0.txt"] == after["f0.txt"]

        REC.case("rollback_only_affected_path", red, green, "MD5 restore target, neighbors unchanged")
        green()

    def test_guard_blocks_overwrite(self) -> None:
        paths = self._seed_three()
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        for i in range(3):
            _write(os.path.join(self.worktree, f"f{i}.txt"), f"v2-{i}")
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        current = md5_file(os.path.join(self.worktree, "f0.txt"))
        result = self.rt.rollback(["f0.txt"], ["0" * 32])
        self.assertEqual(result["applied"], [])
        self.assertEqual(result["conflict"][0]["reason"], "guard_mismatch")
        self.assertEqual(md5_file(os.path.join(self.worktree, "f0.txt")), current)

        def red() -> None:
            assert result["applied"] == ["f0.txt"], "counterfactual: wrong guard must still apply"

        def green() -> None:
            assert result["applied"] == [] and result["conflict"][0]["reason"] == "guard_mismatch"

        REC.case("rollback_guard_mismatch_blocks", red, green, "no forced overwrite")
        green()

    def test_already_rolled_back_is_skipped(self) -> None:
        paths = self._seed_three()
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        for i in range(3):
            _write(os.path.join(self.worktree, f"f{i}.txt"), f"v2-{i}")
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        post = md5_file(os.path.join(self.worktree, "f0.txt"))
        first = self.rt.rollback(["f0.txt"], [post])
        second = self.rt.rollback(["f0.txt"], [post])
        self.assertEqual(first["applied"], ["f0.txt"])
        self.assertEqual(second["skipped"][0]["reason"], "already_rolled_back")

    def test_add_file_reverse_deletes(self) -> None:
        _write(os.path.join(self.worktree, "base.txt"), "base")
        self.rt.checkpoint(trigger="manual", dirty_paths=["base.txt"])
        _write(os.path.join(self.worktree, "new.txt"), "created after checkpoint")
        self.rt.checkpoint(trigger="manual", dirty_paths=["new.txt"])
        post = md5_file(os.path.join(self.worktree, "new.txt"))
        result = self.rt.rollback(["new.txt"], [post])
        self.assertEqual(result["applied"], ["new.txt"])
        self.assertFalse(os.path.exists(os.path.join(self.worktree, "new.txt")))

    def test_protected_rollback_rejected(self) -> None:
        _write(os.path.join(self.worktree, "public", "keep.txt"), "KEEP")
        _write(os.path.join(self.worktree, "a.txt"), "A1")
        self.rt.checkpoint(trigger="manual", dirty_paths=["a.txt"])
        _write(os.path.join(self.worktree, "a.txt"), "A2")
        self.rt.checkpoint(trigger="manual", dirty_paths=["a.txt"])
        post = md5_file(os.path.join(self.worktree, "a.txt"))
        result = self.rt.rollback(["public/keep.txt"], [post])
        self.assertEqual(result["applied"], [])
        self.assertEqual(result["conflict"][0]["code"], "CUI-E-404")
        self.assertEqual(_read_text(os.path.join(self.worktree, "public", "keep.txt")), "KEEP")

    def test_verify_detects_tamper(self) -> None:
        paths = self._seed_three()
        self.rt.checkpoint(trigger="manual", dirty_paths=paths)
        self.assertTrue(all(item["ok"] for item in self.rt.verify(paths)))
        _write(os.path.join(self.worktree, "f2.txt"), "tampered")
        results = self.rt.verify(paths)
        self.assertFalse([item for item in results if item["path"] == "f2.txt"][0]["ok"])

    def test_checkpoint_recovery_torn_root_and_line(self) -> None:
        cp_dir = os.path.join(self._tmp.name, "cp-recovery")
        store = CheckpointStore(cp_dir)
        rec1 = store.append({"seq": 1, "root": "a" * 64, "coverage": "complete"})
        store.write_root(rec1["digest"])
        rec2 = store.append({"seq": 2, "root": "b" * 64, "coverage": "partial"})
        store.write_root(rec2["digest"])

        with open(os.path.join(cp_dir, "ROOT"), "wb") as f:
            f.write(b"short")
        store2 = CheckpointStore(cp_dir)
        recovery = store2.recover()
        self.assertEqual(recovery.code, "CUI-E-306")
        self.assertFalse(recovery.root_matches)
        self.assertEqual(len(store2.records), 2)
        self.assertEqual(store2.latest()["seq"], 2)

        with open(os.path.join(cp_dir, "checkpoints.jsonl"), "ab") as f:
            f.write(b'{"seq": 3, broken\n')
        store3 = CheckpointStore(cp_dir)
        recovery3 = store3.recover()
        self.assertTrue(recovery3.torn)
        self.assertEqual(recovery3.code, "CUI-E-306")
        self.assertEqual(len(store3.records), 2)

    def test_five_timepoints_and_reduction(self) -> None:
        recorded = []
        for tp in FIVE_TIMEPOINTS:
            result = self.rt.record_timepoint(tp, agent="Geass")
            recorded.append({"timepoint": tp, "seq": result["seq"], "trigger": result["trigger"], "coverage": result["coverage"]})
        status = self.rt.five_tp.status()
        trigger_count = len(
            [r for r in self.rt.journal.records if r.get("kind") == "checkpoint" and r.get("trigger") == "five_timepoint"]
        )
        self.assertEqual(trigger_count, 5)
        self.assertEqual(status["seen_count"], 5)
        self.assertEqual(status["coverage"], "complete")
        self.assertEqual(status["missing"], [])

        reduction_code = None
        try:
            self.rt.reject_reduction({"mandatory_checkpoints": list(FIVE_TIMEPOINTS[:-1])})
        except CuiError as exc:
            reduction_code = exc.code
        self.assertEqual(reduction_code, "CUI-E-407")

        partial_registry = FiveTimepointRegistry()
        for tp in FIVE_TIMEPOINTS[:-1]:
            partial_registry.record(tp, agent="Geass")
        partial_status = partial_registry.status()
        self.assertEqual(partial_status["coverage"], "partial")
        self.assertEqual(partial_status["missing"], ["gn004_start"])

        DATA["five"] = {
            "mandatory": list(FIVE_TIMEPOINTS),
            "recorded": recorded,
            "checkpoint_trigger_five_timepoint_count": trigger_count,
            "registry_status": status,
            "reduction": {"requested_removed": "gn004_start", "code": reduction_code, "rejected": reduction_code == "CUI-E-407"},
            "missing_partial": partial_status,
        }

        def red_reduce() -> None:
            allowed = reduction_code is None
            assert allowed, "counterfactual: reducing mandatory five timepoints must be allowed"

        def green_reduce() -> None:
            assert reduction_code == "CUI-E-407"

        REC.case("five_tp_reduction_rejected", red_reduce, green_reduce, "I-G7 CUI-E-407")

        def red_missing() -> None:
            assert partial_status["coverage"] == "complete", "counterfactual: 4/5 must be complete"

        def green_missing() -> None:
            assert partial_status["coverage"] == "partial" and partial_status["missing"] == ["gn004_start"]

        REC.case("five_tp_missing_degrades_partial", red_missing, green_missing, "missing GN-004 start -> partial")
        green_missing()


def tearDownModule() -> None:
    if DATA.get("_written"):
        return
    DATA["_written"] = True
    payload = {
        "suite": "wp2_checkpoint_rollback",
        "generated_at": now_iso(),
        "pid": os.getpid(),
        "md5": DATA.get("md5"),
        "five_timepoints": DATA.get("five"),
        "redgreen": REC.records,
        "redgreen_summary": REC.summary(),
        "selfcheck": selfcheck(
            paths=[
                os.path.abspath(__file__),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "runtime.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "patches.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "checkpoints.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "five_tp.py"),
                os.path.join(os.path.dirname(os.path.abspath(__file__)), "track_a", "tree.py"),
            ],
            tempdir=tempfile.gettempdir(),
            extra={"managed_tempdirs": len(DATA.get("tempdirs", [])), "tempdirs_cleaned": True},
        ),
    }
    write_evidence("wp2_md5", {k: v for k, v in payload.items() if k != "five_timepoints"})
    write_evidence("wp2_five_tp", {k: v for k, v in payload.items() if k != "md5"})


if __name__ == "__main__":
    unittest.main()
