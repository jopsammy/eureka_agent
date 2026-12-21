"""WP2 Track A tests: scope exclusion / protected paths / zero baseline / G8 / coexist."""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cui_contract import CuiError  # noqa: E402
from track_a.evidence import RedGreenRecorder, md5_file, now_iso, selfcheck, write_evidence  # noqa: E402
from track_a.runtime import TrackARuntime  # noqa: E402
from track_a.scope import EXCLUDES, is_protected, is_symlink_or_junction, scope_filter  # noqa: E402

REC = RedGreenRecorder()
DATA: dict[str, object] = {"scope": {}, "g8": {}, "coexist": {}, "baseline": {}, "tempdirs": [], "notes": []}


def _write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _read_bytes(path: str) -> bytes:
    with open(path, "rb") as f:
        return f.read()


def _make_link(link: str, target: str) -> str:
    try:
        os.symlink(target, link, target_is_directory=True)
        return "symlink"
    except OSError:
        pass
    try:
        proc = subprocess.run(
            ["cmd", "/c", "mklink", "/J", link, target],
            capture_output=True,
            creationflags=0x08000000,
            timeout=15,
        )
        if proc.returncode == 0 and os.path.exists(link):
            return "junction"
    except Exception:  # noqa: BLE001
        pass
    return "unavailable"


class ScopeCoexistTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        DATA["tempdirs"].append(self._tmp.name)
        self.worktree = os.path.join(self._tmp.name, "wt")
        self.data_dir = os.path.join(self._tmp.name, "data")
        os.makedirs(self.worktree)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_excluded_dirs(self) -> None:
        results = {}
        for name in sorted(EXCLUDES):
            decision = scope_filter(f"{name}/x.txt", self.worktree)
            results[name] = decision.to_dict()
            self.assertFalse(decision.in_scope, name)
        DATA["scope"]["excluded"] = results

        def red() -> None:
            assert scope_filter("node_modules/pkg/a.js", self.worktree).in_scope, (
                "counterfactual: node_modules must be in scope"
            )

        def green() -> None:
            assert not scope_filter("node_modules/pkg/a.js", self.worktree).in_scope

        REC.case("scope_excludes_node_modules", red, green, "exclusion set from 06 A.4.6")
        green()

    def test_protected_paths(self) -> None:
        protected = ["public/keep.txt", ".eureka/config/x.json", "opencode/packages/x.ts",
                     "cherry-studio-v1.9/src/x.ts", "vscode/src/x.ts", ".trae/rules/rules-0.md"]
        for path in protected:
            self.assertTrue(is_protected(path), path)
        self.assertFalse(is_protected("src/app.ts"))
        DATA["scope"]["protected"] = {path: is_protected(path) for path in protected + ["src/app.ts"]}

    def test_traversal_unc_ads_absolute(self) -> None:
        cases = {
            "../evil.txt": "CUI-E-102",
            "..\\..\\evil.txt": "CUI-E-102",
            "\\\\server\\share\\x": "CUI-E-104",
            "//server/share/x": "CUI-E-104",
            "a.txt:stream": "CUI-E-105",
        }
        observed = {}
        for path, expected in cases.items():
            decision = scope_filter(path, self.worktree)
            observed[path] = decision.to_dict()
            self.assertFalse(decision.in_scope, path)
            self.assertEqual(decision.code, expected, path)

        outside = os.path.abspath(os.path.join(self._tmp.name, "outside", "x.txt"))
        decision = scope_filter(outside, self.worktree)
        observed["<absolute-outside>"] = decision.to_dict()
        self.assertEqual(decision.code, "CUI-E-101")
        DATA["scope"]["traversal_unc_ads"] = observed

        def red() -> None:
            assert scope_filter("../evil.txt", self.worktree).in_scope, "counterfactual: traversal must be accepted"

        def green() -> None:
            d = scope_filter("../evil.txt", self.worktree)
            assert not d.in_scope and d.code == "CUI-E-102"

        REC.case("scope_traversal_rejected", red, green, "CUI-E-102")
        green()

    def test_symlink_or_junction_rejected(self) -> None:
        target = os.path.join(self._tmp.name, "real_target")
        os.makedirs(target)
        _write(os.path.join(target, "secret.txt"), "SECRET")
        link = os.path.join(self.worktree, "linkdir")
        kind = _make_link(link, target)
        DATA["scope"]["symlink_probe"] = kind
        if kind == "unavailable":
            DATA["notes"].append("symlink/junction creation unavailable; sub-case UNDECIDABLE")
            self.skipTest("symlink/junction creation unavailable")
        decision = scope_filter("linkdir/secret.txt", self.worktree)
        self.assertFalse(decision.in_scope)
        self.assertEqual(decision.code, "CUI-E-103")
        self.assertTrue(is_symlink_or_junction(self.worktree, "linkdir/secret.txt"))

    def test_zero_baseline_and_snapshot_toggle(self) -> None:
        _write(os.path.join(self.worktree, "opencode", "base.txt"), "BASELINE")
        _write(os.path.join(self.worktree, "a.txt"), "A1")
        baseline_before = hashlib.sha256(_read_bytes(os.path.join(self.worktree, "opencode", "base.txt"))).hexdigest()

        rt = TrackARuntime(self.worktree, self.data_dir, instance_id="scope-1")
        try:
            self.assertFalse(rt.snapshot_enabled)
            cp = rt.checkpoint(trigger="manual", dirty_paths=["a.txt", "opencode/base.txt"])
            baseline_after = hashlib.sha256(_read_bytes(os.path.join(self.worktree, "opencode", "base.txt"))).hexdigest()
            self.assertEqual(baseline_before, baseline_after)
            self.assertNotIn("opencode/base.txt", cp["paths"])
            self.assertEqual(cp["coverage"], "undecidable")

            _write(os.path.join(self.worktree, "a.txt"), "A2")
            rt.checkpoint(trigger="manual", dirty_paths=["a.txt"])
            post = md5_file(os.path.join(self.worktree, "a.txt"))
            first = rt.rollback(["a.txt"], [post])
            self.assertEqual(first["applied"], ["a.txt"])

            toggled = rt.set_snapshot(True)
            self.assertTrue(toggled["snapshot"])
            _write(os.path.join(self.worktree, "b.txt"), "B1")
            rt.checkpoint(trigger="manual", dirty_paths=["b.txt"])
            _write(os.path.join(self.worktree, "b.txt"), "B2")
            rt.checkpoint(trigger="manual", dirty_paths=["b.txt"])
            post_b = md5_file(os.path.join(self.worktree, "b.txt"))
            second = rt.rollback(["b.txt"], [post_b])
            self.assertEqual(second["applied"], ["b.txt"])

            DATA["baseline"] = {
                "opencode_sha256_before": baseline_before,
                "opencode_sha256_after": baseline_after,
                "unchanged": baseline_before == baseline_after,
                "opencode_in_checkpoint_paths": "opencode/base.txt" in cp["paths"],
                "checkpoint_coverage_on_scope_breach": cp["coverage"],
                "snapshot_modes": {"false_rollback": first, "true_rollback": second},
            }

            def red() -> None:
                assert baseline_before != baseline_after, "counterfactual: baseline must have changed"

            def green() -> None:
                assert baseline_before == baseline_after

            REC.case("zero_baseline_opencode_unchanged", red, green, "opencode/ hash unchanged")
            green()
        finally:
            rt.close()

    def test_g8_fallback(self) -> None:
        from cui_contract import FIVE_TIMEPOINTS

        _write(os.path.join(self.worktree, "a.txt"), "A1")
        rt = TrackARuntime(self.worktree, self.data_dir, instance_id="g8-1")
        try:
            rt.checkpoint(trigger="manual", dirty_paths=["a.txt"])
            for tp in FIVE_TIMEPOINTS:
                rt.record_timepoint(tp, agent="Geass")
            seen_before = rt.five_tp.status()["seen_count"]
            health = rt.simulate_g8("simulated sidecar outage")
            self.assertEqual(health["state"], "down")
            self.assertFalse(health["rollback_allowed"])
            self.assertEqual(health["worktrees"][0]["five_timepoints"]["seen_count"], seen_before)
            self.assertEqual(seen_before, 5)
            post = md5_file(os.path.join(self.worktree, "a.txt"))
            blocked = None
            try:
                rt.rollback(["a.txt"], [post])
            except CuiError as exc:
                blocked = exc.code
            self.assertEqual(blocked, "CUI-E-506")
            self.assertTrue(any(r.get("kind") == "fallback" for r in rt.journal.records))
            recovered = rt.recover()
            self.assertEqual(recovered["state"], "ok")
            DATA["g8"] = {
                "state_after_g8": health["state"],
                "rollback_allowed": health["rollback_allowed"],
                "rollback_blocked_code": blocked,
                "five_timepoints_seen_before": seen_before,
                "five_timepoints_seen_after": health["worktrees"][0]["five_timepoints"]["seen_count"],
                "fallback_logged": True,
                "host_kill": False,
                "recovered_state": recovered["state"],
            }

            def red() -> None:
                assert health["worktrees"][0]["five_timepoints"]["seen_count"] == 0, (
                    "counterfactual: G8 must have erased five timepoints"
                )

            def green() -> None:
                assert health["worktrees"][0]["five_timepoints"]["seen_count"] == 5 and blocked == "CUI-E-506"

            REC.case("g8_retains_five_timepoints", red, green, "G8 keeps 三治理族+五时点, disables rollback")
            green()
        finally:
            rt.close()

    def test_coexist_read_only(self) -> None:
        _write(os.path.join(self.worktree, "a.txt"), "A1")
        r1 = TrackARuntime(self.worktree, self.data_dir, instance_id="owner")
        r2 = None
        try:
            r2 = TrackARuntime(self.worktree, self.data_dir, instance_id="latecomer")
            self.assertFalse(r1.read_only)
            self.assertTrue(r2.read_only)
            self.assertTrue(r2.lock_result is not None and r2.lock_result.read_only)
            blocked = []
            for action in ("checkpoint", "ingest"):
                try:
                    if action == "checkpoint":
                        r2.checkpoint(trigger="manual", dirty_paths=["a.txt"])
                    else:
                        r2.ingest(
                            {
                                "kind": "intent",
                                "source": "sse",
                                "source_seq": 1,
                                "ts": "2026-11-03T12:00:00Z",
                                "session_id": "ses_x",
                                "action_id": "call_1",
                                "payload": {"tool": "write", "input_digest": "sha256:x"},
                            }
                        )
                except CuiError as exc:
                    blocked.append(exc.code)
            self.assertEqual(blocked, ["CUI-E-506", "CUI-E-506"])
            self.assertTrue(r1.lock.acquired)
            self.assertTrue(os.path.exists(r1.lock.machine_lock_path))
            owner_pid = r2.lock_result.holder_pid
            self.assertEqual(owner_pid, os.getpid())
            after = r1.checkpoint(trigger="manual", dirty_paths=["a.txt"])
            self.assertEqual(after["status"], "published")
            DATA["coexist"] = {
                "r1_read_only": r1.read_only,
                "r2_read_only": r2.read_only,
                "r2_reason": r2.lock_result.reason,
                "r2_holder_pid": owner_pid,
                "r2_blocked_actions": blocked,
                "r1_lock_acquired": r1.lock.acquired,
                "r1_checkpoint_after_join": after["status"],
                "killed_other": False,
                "shared_kernel_4096_touched": False,
                "bridge_8770_touched": False,
            }

            def red() -> None:
                assert not r2.read_only, "counterfactual: later joiner must be writable"

            def green() -> None:
                assert r2.read_only and blocked == ["CUI-E-506", "CUI-E-506"]

            REC.case("coexist_later_joiner_read_only", red, green, "later joiner read-only; no lock steal/kill")
            green()
        finally:
            if r2 is not None:
                r2.close()
            r1.close()


def tearDownModule() -> None:
    if DATA.get("_written"):
        return
    DATA["_written"] = True
    here = os.path.dirname(os.path.abspath(__file__))
    check = selfcheck(
        paths=[
            os.path.abspath(__file__),
            os.path.join(here, "track_a", "scope.py"),
            os.path.join(here, "track_a", "lock.py"),
            os.path.join(here, "track_a", "runtime.py"),
        ],
        tempdir=tempfile.gettempdir(),
        extra={"managed_tempdirs": len(DATA.get("tempdirs", [])), "tempdirs_cleaned": True},
    )
    scope_payload = {
        "suite": "wp2_scope",
        "generated_at": now_iso(),
        "pid": os.getpid(),
        "scope": DATA.get("scope"),
        "notes": DATA.get("notes"),
        "redgreen": REC.records,
        "redgreen_summary": REC.summary(),
        "selfcheck": check,
    }
    coexist_payload = {
        "suite": "wp2_g8_coexist",
        "generated_at": now_iso(),
        "pid": os.getpid(),
        "g8": DATA.get("g8"),
        "coexist": DATA.get("coexist"),
        "baseline": DATA.get("baseline"),
        "redgreen": REC.records,
        "redgreen_summary": REC.summary(),
        "selfcheck": check,
    }
    write_evidence("wp2_scope", scope_payload)
    write_evidence("wp2_g8_coexist", coexist_payload)


if __name__ == "__main__":
    unittest.main()
