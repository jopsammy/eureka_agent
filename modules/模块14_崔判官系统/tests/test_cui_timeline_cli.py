"""WP11/WP12 tests: timeline, CLI, API control, migration and import boundary.

Local substitutes only; no host SDK, no shared kernel/bridge, no visible windows.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui import api, cli  # noqa: E402
from cui.adapters.memory.cas import MemoryCas  # noqa: E402
from cui.errors import CuiError  # noqa: E402
from cui.migration import (  # noqa: E402
    KEEP,
    MIGRATION_MAP,
    REFACTOR,
    RETIRE,
    mapping_counts,
    migrate_flat_manifest,
    migrate_tree_v1,
)
from cui.timeline import MemoryTimelineStore, create_timeline  # noqa: E402
from cui.timeline.service import PROVENANCE_CHAIN_MAX, resolve_source  # noqa: E402
from cui.tools import check_imports  # noqa: E402


def _put(cas: MemoryCas, data: bytes) -> str:
    ref = cas.put(data)
    oid = ref.content_oid
    return oid[7:] if oid.startswith("sha256:") else oid


def _action(
    action_id: str,
    seq: int,
    before_oid: str | None,
    after_oid: str | None,
    *,
    session_id: str = "ses_timeline",
    round_id: str = "rnd_timeline",
    status: str = "settled",
    coverage: str = "complete",
    out_of_scope: str = "none",
    content_available: bool = True,
    path: str = "f.txt",
    root_before: str = "a" * 64,
    root_after: str = "b" * 64,
) -> dict:
    return {
        "action_id": action_id,
        "seq": seq,
        "session_id": session_id,
        "round_id": round_id,
        "parent_action_id": None,
        "started_at": "2026-11-04T00:00:00.000Z",
        "ended_at": "2026-11-04T00:00:01.000Z",
        "actor": "agent",
        "trigger": "file_write",
        "tool": "write",
        "status": status,
        "checkpoint_seq": seq,
        "root_before": root_before,
        "root_after": root_after,
        "coverage": coverage,
        "out_of_scope": out_of_scope,
        "concurrent": False,
        "reason_codes": [],
        "changes": [
            {
                "path": path,
                "change_kind": "modified",
                "before_oid": before_oid,
                "after_oid": after_oid,
                "size_before": None,
                "size_after": None,
                "binary": False,
                "large": False,
                "content_available": content_available,
            }
        ],
    }


def _two_action_fixture() -> tuple[MemoryCas, MemoryTimelineStore, dict[str, str]]:
    cas = MemoryCas()
    old = _put(cas, b"a\nb\nc\n")
    new1 = _put(cas, b"a\nB\nc\n")
    new2 = _put(cas, b"a\nB\nc\nd\n")
    store = MemoryTimelineStore()
    store.add_action(_action("act_1", 1, old, new1))
    store.add_action(_action("act_2", 2, new1, new2))
    store.add_round(
        {
            "round_id": "rnd_timeline",
            "session_id": "ses_timeline",
            "action_ids": ["act_1", "act_2"],
            "root_start": "a" * 64,
            "root_end": "c" * 64,
            "coverage": "complete",
            "status": "closed",
        }
    )
    store.add_session(
        {
            "session_id": "ses_timeline",
            "round_ids": ["rnd_timeline"],
            "action_count": 2,
            "root_start": "a" * 64,
            "root_end": "c" * 64,
            "coverage": "complete",
            "status": "closed",
        }
    )
    return cas, store, {"old": old, "new1": new1, "new2": new2}


def _three_action_blame_fixture() -> tuple[MemoryCas, MemoryTimelineStore, dict[str, str]]:
    cas = MemoryCas()
    old = _put(cas, b"a\nb\nc\n")
    new1 = _put(cas, b"a\nB\nc\n")
    new2 = _put(cas, b"a\nB\nc\nd\n")
    new3 = _put(cas, b"A\nBB\nc\nd\n")
    store = MemoryTimelineStore()
    store.add_action(_action("act_1", 1, old, new1))
    store.add_action(_action("act_2", 2, new1, new2))
    store.add_action(_action("act_3", 3, new2, new3))
    return cas, store, {"old": old, "new1": new1, "new2": new2, "new3": new3}


class TimelineTests(unittest.TestCase):
    def test_three_level_diff_and_content(self) -> None:
        cas, store, versions = _two_action_fixture()
        timeline = create_timeline(store=store, cas=cas)

        action = timeline.diff_action("act_1")
        self.assertEqual(action["coverage"], "complete")
        self.assertEqual(len(action["files"]), 1)
        self.assertEqual(action["files"][0]["stats"], {"insertions": 1, "deletions": 1, "hunks": 1})
        self.assertEqual(len(action["files"][0]["hunks"]), 1)

        round_diff = timeline.diff_round("rnd_timeline")
        self.assertEqual(round_diff["coverage"], "complete")
        self.assertEqual(round_diff["files"][0]["stats"], {"insertions": 2, "deletions": 1, "hunks": 2})

        session_diff = timeline.diff_session("ses_timeline")
        self.assertEqual(session_diff["coverage"], "complete")
        self.assertEqual(session_diff["base_root"], "a" * 64)
        self.assertEqual(session_diff["end_root"], "c" * 64)

        listed = timeline.list_actions("ses_timeline")
        self.assertEqual([item["action_id"] for item in listed["actions"]], ["act_1", "act_2"])
        self.assertEqual(listed["coverage"], "complete")

        before_after = timeline.action_before_after("act_1")
        self.assertEqual(before_after["before"][0]["before_oid"], versions["old"])
        self.assertEqual(before_after["after"][0]["after_oid"], versions["new1"])

        content = timeline.get_content(versions["old"], offset=0, length=2)
        self.assertEqual(content["content_oid"], versions["old"])
        self.assertTrue(content["hash_verified"])
        self.assertEqual(content["length"], 2)
        self.assertEqual(content["total"], len(b"a\nb\nc\n"))
        self.assertFalse(content["eof"])

        self.assertEqual(timeline.coverage("action", "act_1")["coverage"], "complete")
        self.assertEqual(timeline.coverage("round", "rnd_timeline")["coverage"], "complete")
        self.assertEqual(timeline.coverage("session", "ses_timeline")["coverage"], "complete")
        self.assertEqual(timeline.coverage("path", "f.txt")["coverage"], "complete")

    def test_coverage_worst_and_no_false_complete(self) -> None:
        cas = MemoryCas()
        old = _put(cas, b"x\n")
        one = _put(cas, b"y\n")
        store = MemoryTimelineStore()
        store.add_action(_action("act_ok", 1, old, one, status="settled", coverage="complete"))
        store.add_action(_action("act_fail", 2, one, one, status="failed", coverage="complete"))
        self.assertEqual(store.round("rnd_timeline").coverage, "partial")
        self.assertEqual(store.session("ses_timeline").coverage, "partial")

        store.add_action(
            _action("act_oos", 3, one, one, status="settled", out_of_scope="bash_opaque")
        )
        self.assertEqual(store.round("rnd_timeline").coverage, "undecidable")

        missing = MemoryTimelineStore()
        missing.add_action(
            _action("act_miss", 1, old, one, content_available=False)
        )
        self.assertEqual(missing.round("rnd_timeline").coverage, "undecidable")

    def test_legacy_always_partial_and_matrix(self) -> None:
        cas, store, _ = _two_action_fixture()
        legacy = create_timeline(store=store, cas=cas, legacy=True)
        self.assertEqual(legacy.diff_action("act_1")["coverage"], "partial")
        self.assertEqual(legacy.diff_action("act_1")["source"], "legacy")
        self.assertEqual(legacy.coverage("action", "act_1")["coverage"], "partial")
        self.assertEqual(legacy.diff_round("rnd_timeline")["coverage"], "partial")
        self.assertEqual(legacy.diff_session("ses_timeline")["coverage"], "partial")
        self.assertEqual(legacy.blame_hunk("f.txt", 1, 1)["coverage"], "partial")

        self.assertEqual(
            resolve_source(timeline_capable=False, legacy_capable=True),
            {"source": "legacy", "coverage": "partial", "auto": True, "reason": "timeline_unavailable"},
        )
        self.assertEqual(
            resolve_source(timeline_capable=False, legacy_capable=False)["source"], "none"
        )
        explicit = resolve_source(
            timeline_capable=True,
            timeline_coverage="complete",
            legacy_capable=True,
            explicit_legacy=True,
        )
        self.assertEqual(explicit["source"], "legacy")
        self.assertEqual(explicit["coverage"], "partial")
        self.assertFalse(explicit["auto"])
        for capable in (True, False):
            decision = resolve_source(timeline_capable=capable, legacy_capable=True)
            if decision["source"] == "legacy":
                self.assertEqual(decision["coverage"], "partial")

    def test_blame_unique_multi_and_undecidable(self) -> None:
        cas, store, _ = _three_action_blame_fixture()
        timeline = create_timeline(store=store, cas=cas)

        line3 = timeline.blame_hunk("f.txt", 3, 3)
        self.assertEqual(line3["coverage"], "complete")
        self.assertEqual(line3["hunks"][0]["attribution"], "unique")
        self.assertIsNone(line3["hunks"][0]["introduced_by"])

        line4 = timeline.blame_hunk("f.txt", 4, 4)
        self.assertEqual(line4["hunks"][0]["attribution"], "unique")
        self.assertEqual(line4["hunks"][0]["introduced_by"], "act_2")

        multi = timeline.blame_hunk("f.txt", 1, 2)
        self.assertEqual(multi["hunks"][0]["attribution"], "multi")
        self.assertEqual(multi["hunks"][0]["introduced_by"], "act_1")
        self.assertEqual(multi["hunks"][0]["primary_action_id"], "act_3")
        self.assertEqual(multi["hunks"][0]["candidate_action_ids"], ["act_1", "act_3"])

        ambiguous = timeline.blame_hunk("f.txt", 2, 4)
        self.assertEqual(ambiguous["coverage"], "undecidable")
        self.assertEqual(ambiguous["hunks"][0]["attribution"], "undecidable")
        self.assertEqual(ambiguous["hunks"][0]["confidence"], 0.0)

        with self.assertRaises(CuiError) as ctx:
            timeline.blame_hunk("../secret", 1, 1)
        self.assertEqual(ctx.exception.code, "CUI-E-102")

    def test_blame_chain_overflow_is_undecidable(self) -> None:
        cas = MemoryCas()
        store = MemoryTimelineStore()
        previous: str | None = None
        for index in range(PROVENANCE_CHAIN_MAX + 1):
            data = f"v{index}\n".encode("utf-8")
            oid = _put(cas, data)
            store.add_action(
                _action(
                    f"act_{index + 1}",
                    index + 1,
                    previous,
                    oid,
                    path="long.txt",
                )
            )
            previous = oid
        timeline = create_timeline(store=store, cas=cas)
        result = timeline.blame_hunk("long.txt", 1, 1)
        self.assertEqual(result["coverage"], "undecidable")
        self.assertEqual(result["hunks"][0]["attribution"], "undecidable")


class ApiControlTests(unittest.TestCase):
    def test_checkpoint_ref_has_four_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data = os.path.join(temp, "data")
            os.makedirs(workspace, exist_ok=True)
            bundle = api.create_runtime(workspace=workspace, data_dir=data, backend="fs")
            try:
                bundle.checkpoint()
                control = api.create_control(bundle)
                ref = control.checkpoint_ref()
                self.assertEqual(set(ref), {"root", "seq", "manifest_oid", "coverage"})
                self.assertEqual(ref["seq"], 1)
                self.assertEqual(control.healthz()["state"], "ready")
                settings = control.get_settings()
                self.assertIn("theta", settings)
                updated = control.put_settings({"theta": {"density": 0.125}})
                self.assertAlmostEqual(updated["theta"]["density"], 0.125)
                self.assertEqual(set(control.verify_capability(control.issue_capability({"paths": []}))), {"valid", "code", "reason"})
            finally:
                bundle.close()


class RuntimeIntegrationTests(unittest.TestCase):
    def test_ingest_checkpoint_verify_roundtrip(self) -> None:
        from cui.types import HostEvent

        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data = os.path.join(temp, "data")
            os.makedirs(workspace, exist_ok=True)
            with open(os.path.join(workspace, "f.txt"), "wb") as handle:
                handle.write(b"hello\n")
            bundle = api.create_runtime(workspace=workspace, data_dir=data, backend="fs")
            try:
                event = HostEvent(
                    event_type="fs.changed",
                    source="test",
                    source_seq=1,
                    ts="1700000000000",
                    payload={"path": "f.txt", "op": "change", "data": b"hello\n"},
                    attribution="in_band",
                    idempotency_key="evt-1",
                )
                accepted = bundle.ingest(event)
                self.assertTrue(accepted["accepted"])
                ref = bundle.checkpoint()
                self.assertEqual(ref.seq, 1)
                entries = bundle.tree.entries(ref.root)
                self.assertIn("f.txt", entries)
                report = bundle.verify(["f.txt"])
                self.assertTrue(report["ok"], report)
            finally:
                bundle.close()

            reopened = api.create_runtime(workspace=workspace, data_dir=data, backend="fs")
            try:
                self.assertEqual(reopened.checkpoint_ref().seq, 1)
                self.assertTrue(reopened.verify(["f.txt"])["ok"])
            finally:
                reopened.close()


class CliTests(unittest.TestCase):
    def _run(self, args: list[str]) -> tuple[int, dict]:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = cli.main(args)
        text = buffer.getvalue().strip()
        return code, json.loads(text) if text else {}

    def test_help_status_checkpoint_show_verify(self) -> None:
        with self.assertRaises(SystemExit) as ctx:
            cli.main(["--help"])
        self.assertEqual(ctx.exception.code, 0)

        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data = os.path.join(temp, "data")
            os.makedirs(workspace, exist_ok=True)
            base = [
                "--data-dir",
                data,
                "--workspace",
                workspace,
                "--backend",
                "fs",
                "--json",
            ]

            code, checkpoint = self._run([*base, "checkpoint"])
            self.assertEqual(code, 0)
            self.assertEqual(checkpoint["seq"], 1)
            root = checkpoint["root"]
            self.assertEqual(len(root), 64)

            code, status = self._run([*base, "status"])
            self.assertEqual(code, 0)
            self.assertEqual(status["state"], "ready")
            self.assertEqual(status["last_seq"], 1)
            self.assertEqual(status["last_root"], root)

            code, shown = self._run([*base, "show", root])
            self.assertEqual(code, 0)
            self.assertEqual(shown["ok"], True)
            self.assertEqual(shown["entry_count"], 0)

            code, verified = self._run([*base, "verify"])
            self.assertEqual(code, 0)
            self.assertEqual(verified["ok"], True)

            code, err = self._run([*base, "show", "f" * 64])
            self.assertEqual(code, 5)
            self.assertEqual(err["error"]["code"], "CUI-E-304")

            code, memory_status = self._run(["--backend", "memory", "--json", "status"])
            self.assertEqual(code, 0)
            self.assertEqual(memory_status["state"], "ready")

    def test_rollback_dry_run_does_not_write(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            workspace = os.path.join(temp, "ws")
            data = os.path.join(temp, "data")
            os.makedirs(workspace, exist_ok=True)
            target = os.path.join(workspace, "f.txt")
            with open(target, "w", encoding="utf-8") as handle:
                handle.write("hello\n")
            base = [
                "--data-dir",
                data,
                "--workspace",
                workspace,
                "--backend",
                "fs",
                "--json",
            ]
            self._run([*base, "checkpoint"])
            with open(target, "rb") as handle:
                before = handle.read()
            code, result = self._run(
                [*base, "rollback", "--dry-run", "--paths", "f.txt"]
            )
            self.assertEqual(code, 0)
            self.assertTrue(result["dry_run"])
            with open(target, "rb") as handle:
                self.assertEqual(handle.read(), before)


class MigrationTests(unittest.TestCase):
    def test_mapping_covers_wp1_wp2_wp3(self) -> None:
        required = {
            "cui_contract.py",
            "cui_host.py",
            "cui_sigma.py",
            "cui_validation.py",
            "wp1_evidence.py",
            "wp1_aggregate.py",
            "track_a/runtime.py",
            "track_a/journal.py",
            "track_a/tree.py",
            "track_b/djct.py",
            "track_b/cas.py",
            "track_b/settings.py",
            "test_wp1_host.py",
            "test_wp2_checkpoint_rollback.py",
            "test_wp3_djct.py",
        }
        self.assertTrue(required.issubset(MIGRATION_MAP))
        counts = mapping_counts()
        self.assertEqual(counts["total"], len(MIGRATION_MAP))
        self.assertGreater(counts[KEEP] + counts[REFACTOR] + counts[RETIRE], 40)
        self.assertEqual(MIGRATION_MAP["track_a/tree.py"].decision, RETIRE)
        self.assertEqual(MIGRATION_MAP["track_a/crc32c.py"].decision, KEEP)
        self.assertEqual(MIGRATION_MAP["track_b/tree.py"].decision, REFACTOR)
        self.assertEqual(MIGRATION_MAP["cui_contract.py"].decision, REFACTOR)

    def test_flat_manifest_read_only(self) -> None:
        report = migrate_flat_manifest({"a.txt": "a" * 64, "b.txt": "b" * 64})
        self.assertTrue(report.read_only)
        self.assertEqual(report.kind, "flat_manifest")
        self.assertEqual(len(report.migrated), 2)
        self.assertIsNone(report.code)
        with self.assertRaises(CuiError) as ctx:
            migrate_flat_manifest({"a.txt": "a" * 64}, apply=True)
        self.assertEqual(ctx.exception.code, "CUI-E-400")

    def test_tree_v1_read_only_and_unknown(self) -> None:
        report = migrate_tree_v1({"v": "cui.tree/1.0.0", "t": "b"})
        self.assertTrue(report.read_only)
        self.assertEqual(report.kind, "tree_v1")
        with self.assertRaises(CuiError) as ctx:
            migrate_tree_v1({"v": "cui.tree/1.0.0"}, apply=True)
        self.assertEqual(ctx.exception.code, "CUI-E-400")
        with self.assertRaises(CuiError) as ctx:
            migrate_tree_v1({"unexpected": True})
        self.assertEqual(ctx.exception.code, "CUI-E-911")


class ImportBoundaryTests(unittest.TestCase):
    def test_check_imports_all_zero(self) -> None:
        result = check_imports.scan()
        self.assertEqual(result["cycle"], 0)
        self.assertEqual(result["adapter_to_core"], 0)
        self.assertEqual(result["host_leak"], 0)
        self.assertEqual(result["core_io"], 0)
        self.assertTrue(result["ok"])

    def test_check_imports_cli_exit_zero(self) -> None:
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = check_imports.main(["--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertTrue(payload["ok"])


class RedFirstTests(unittest.TestCase):
    def test_wrong_expectations_raise_assertion_error(self) -> None:
        cas, store, _ = _two_action_fixture()
        legacy = create_timeline(store=store, cas=cas, legacy=True)
        with self.assertRaises(AssertionError):
            self.assertEqual(legacy.diff_action("act_1")["coverage"], "complete")
        with self.assertRaises(AssertionError):
            self.assertEqual(check_imports.scan()["cycle"], 1)
        round_diff = create_timeline(store=store, cas=cas).diff_round("rnd_timeline")
        with self.assertRaises(AssertionError):
            self.assertEqual(round_diff["files"][0]["stats"]["insertions"], 999)


if __name__ == "__main__":
    unittest.main(verbosity=2)
