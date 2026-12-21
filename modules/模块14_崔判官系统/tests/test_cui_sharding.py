"""WP-06 tests: sharded cold-start baseline (build / resume / five-value reader).

Local temp directories only; no adapters, no host SDK, no shared kernel/bridge.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from typing import Any, Mapping

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.core.sharding import (  # noqa: E402
    MANIFEST_E_CORRUPT,
    MANIFEST_E_FAILED,
    MANIFEST_E_TIMEOUT,
    SHARDING_VERSION,
    ShardReader,
    ShardedBaseline,
    ShardingError,
    shard_id_for,
)

_SCHEMA_PATH = (
    Path(__file__).resolve().parents[3]
    / "public"
    / "schema"
    / "anchor"
    / "shard_manifest.schema.json"
)


def _sha(text: str) -> str:
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def _rows(count: int, prefix: str = "a") -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for index in range(count):
        anchor_id = "%s:%06d" % (prefix, index)
        out.append(
            {
                "anchor_id": anchor_id,
                "path": "docs/%s/%06d.md" % (prefix, index),
                "body_hash": _sha(anchor_id),
                "claim_type": "closure",
                "status": "declared",
                "source_state": "FRESH",
            }
        )
    return out


def _load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _write_json(path: str | Path, payload: Mapping[str, Any]) -> None:
    Path(path).write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )


def _patch_manifest(root: str | Path, mutate) -> None:
    path = Path(root) / "manifest.json"
    data = _load_json(path)
    mutate(data)
    _write_json(path, data)


def _entry(manifest: Mapping[str, Any], shard_id: str) -> dict[str, Any]:
    for entry in manifest["shards"]:
        if entry["shard_id"] == shard_id:
            return entry
    raise KeyError(shard_id)


def _db_name(shard_id: str) -> str:
    return "shard_%s.db" % shard_id.split(":", 1)[1]


def _expected_count(rows: list[dict[str, Any]], shard_id: str) -> int:
    return sum(1 for row in rows if shard_id_for(row["anchor_id"]) == shard_id)


class ShardingTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="cui_sharding_"))

    def tearDown(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


class BuildTests(ShardingTestBase):
    def test_build_1e4_counts_manifest_and_schema(self) -> None:
        rows = _rows(10000)
        baseline = ShardedBaseline(self.root, shards=10, batch=5000)
        try:
            result = baseline.build(rows)
        finally:
            baseline.close()
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["duplicates"], 0)
        self.assertEqual(result["unique"], 10000)
        manifest = baseline.manifest()
        self.assertEqual(len(manifest), 10)
        self.assertEqual(sum(entry["rows"] for entry in manifest), 10000)
        self.assertEqual(len({entry["shard_id"] for entry in manifest}), 10)

        reader = ShardReader(self.root)
        collected = reader.read_all()
        self.assertEqual(collected["status"], "ok")
        self.assertEqual(collected["coverage"]["state"], "complete")
        self.assertEqual(collected["coverage"]["complete_shard_count"], 10)
        ids = [item["anchor_id"] for item in collected["items"]]
        self.assertEqual(len(ids), 10000)
        self.assertEqual(len(set(ids)), 10000)
        self.assertEqual(set(ids), {row["anchor_id"] for row in rows})

        global_manifest = _load_json(self.root / "manifest.json")
        self.assertEqual(global_manifest["generation"], 1)
        self.assertEqual(global_manifest["input_watermark"], {"q_event": 0, "q_write": 0})
        self.assertEqual(SHARDING_VERSION, "1.0.0")
        if not _SCHEMA_PATH.exists():
            self.skipTest("shard_manifest schema is not available")
        schema = _load_json(_SCHEMA_PATH)
        from jsonschema import Draft7Validator

        validator = Draft7Validator(schema)
        for entry in global_manifest["shards"]:
            validator.validate(entry)
            db = self.root / _db_name(entry["shard_id"])
            digest = "sha256:" + hashlib.sha256(db.read_bytes()).hexdigest()
            self.assertEqual(entry["root_hash"], digest)
            per_shard = _load_json(
                self.root / ("manifest_%s.json" % entry["shard_id"].split(":", 1)[1])
            )
            validator.validate(per_shard)
            self.assertEqual(per_shard, entry)
            self.assertEqual(len(entry["shard_id"]), 5)
            self.assertTrue(entry["shard_id"].startswith("hs:"))
        self.assertLess(result["elapsed_s"], 120.0)

    def test_build_rejects_invalid_anchor_id(self) -> None:
        baseline = ShardedBaseline(self.root)
        try:
            with self.assertRaises(ShardingError) as caught:
                baseline.build([{"anchor_id": "-bad"}])
        finally:
            baseline.close()
        self.assertEqual(caught.exception.code, "CUI-E-100")
        self.assertFalse((self.root / "manifest.json").exists())


class ResumeTests(ShardingTestBase):
    def test_resume_reuses_complete_and_rebuilds_partial(self) -> None:
        rows = _rows(3000)
        baseline = ShardedBaseline(self.root, shards=10, batch=500)
        try:
            first = baseline.build(rows)
            self.assertEqual(first["status"], "complete")
            entries = {entry["shard_id"]: dict(entry) for entry in baseline.manifest()}
            target = next(
                shard_id for shard_id, entry in entries.items() if entry["rows"] > 0
            )
            before = {
                shard_id: (self.root / _db_name(shard_id)).stat().st_mtime_ns
                for shard_id in entries
                if shard_id != target
            }

            def mutate(manifest: dict[str, Any]) -> None:
                entry = _entry(manifest, target)
                entry["status"] = "partial"
                entry["rows"] = 7

            _patch_manifest(self.root, mutate)
            (self.root / _db_name(target)).unlink()
            (self.root / (_db_name(target) + ".tmp")).write_bytes(b"half-shard")

            second = baseline.build(rows, resume=True)
        finally:
            baseline.close()
        self.assertTrue(second["resume_used"])
        self.assertEqual(second["generation"], 1)
        self.assertEqual(second["status"], "complete")
        self.assertEqual(second["rows"], 3000)
        self.assertEqual(second["unique"], 3000)
        self.assertEqual(second["duplicates"], 0)
        manifest = {entry["shard_id"]: entry for entry in baseline.manifest()}
        self.assertTrue(all(entry["status"] == "complete" for entry in manifest.values()))
        self.assertEqual(sum(entry["rows"] for entry in manifest.values()), 3000)
        for shard_id, mtime in before.items():
            self.assertEqual((self.root / _db_name(shard_id)).stat().st_mtime_ns, mtime)
        self.assertTrue((self.root / _db_name(target)).exists())
        self.assertFalse((self.root / (_db_name(target) + ".tmp")).exists())
        reader = ShardReader(self.root)
        self.assertEqual(reader.read_all()["status"], "ok")

    def test_resume_fresh_object_reuses_complete_shards(self) -> None:
        rows = _rows(3000)
        first = ShardedBaseline(self.root, shards=10, batch=500)
        try:
            first.build(rows)
        finally:
            first.close()
        manifest = _load_json(self.root / "manifest.json")
        before = {
            entry["shard_id"]: (self.root / _db_name(entry["shard_id"])).stat().st_mtime_ns
            for entry in manifest["shards"]
        }
        second = ShardedBaseline(self.root, shards=10, batch=500)
        try:
            result = second.build(rows, resume=True)
        finally:
            second.close()
        self.assertTrue(result["resume_used"])
        self.assertEqual(result["generation"], 1)
        self.assertEqual(result["rows"], 3000)
        for shard_id, mtime in before.items():
            self.assertEqual((self.root / _db_name(shard_id)).stat().st_mtime_ns, mtime)

    def test_resume_unrecoverable_starts_new_generation(self) -> None:
        rows = _rows(500)
        baseline = ShardedBaseline(self.root, shards=10, batch=100)
        try:
            baseline.build(rows)
            (self.root / "manifest.json").write_text("{not json", encoding="utf-8")
            prev = self.root / "manifest.prev.json"
            if prev.exists():
                prev.unlink()
            result = baseline.build(rows, resume=True)
        finally:
            baseline.close()
        self.assertFalse(result["resume_used"])
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["rows"], 500)
        self.assertEqual(result["unique"], 500)
        self.assertEqual(_load_json(self.root / "manifest.json")["generation"], 1)

    def test_resume_with_different_shard_count_starts_new_generation(self) -> None:
        rows = _rows(400)
        first = ShardedBaseline(self.root, shards=10, batch=100)
        try:
            first.build(rows)
        finally:
            first.close()
        second = ShardedBaseline(self.root, shards=5, batch=100)
        try:
            result = second.build(rows, resume=True)
            manifest = second.manifest()
        finally:
            second.close()
        self.assertFalse(result["resume_used"])
        self.assertEqual(result["generation"], 2)
        self.assertEqual(len(manifest), 5)
        self.assertEqual(sum(entry["rows"] for entry in manifest), 400)
        self.assertEqual(result["status"], "complete")


class ReaderFiveValueTests(ShardingTestBase):
    def test_five_values_are_distinct_and_schema_valid(self) -> None:
        empty_root = Path(tempfile.mkdtemp(prefix="cui_sharding_empty_"))
        try:
            missing = ShardReader(empty_root).read_shard("hs:00")
        finally:
            shutil.rmtree(empty_root, ignore_errors=True)
        self.assertEqual(missing["state"], "not_ready")
        self.assertEqual(missing["reason"], "missing_manifest")

        rows = _rows(800)
        baseline = ShardedBaseline(self.root, shards=10, batch=100)
        try:
            baseline.build(rows)
        finally:
            baseline.close()
        reader = ShardReader(self.root)
        target = "hs:00"
        ok = reader.read_shard(target, with_items=True)
        self.assertEqual(ok["state"], "ok")
        self.assertGreater(ok["rows"], 0)
        self.assertEqual(len(ok["items"]), ok["rows"])
        self.assertFalse(reader.last_fallback_used)

        timeout = reader.read_shard(target, timeout_s=-1.0)
        self.assertEqual(timeout, {"state": "timeout"})

        def fail_entry(manifest: dict[str, Any]) -> None:
            entry = _entry(manifest, target)
            entry["status"] = "failed"
            entry["error_code"] = MANIFEST_E_FAILED

        _patch_manifest(self.root, fail_entry)
        failed = reader.read_shard(target)
        self.assertEqual(failed, {"state": "failed", "error_code": MANIFEST_E_FAILED})

        (self.root / "manifest.json").write_text("{bad json", encoding="utf-8")
        prev = self.root / "manifest.prev.json"
        if prev.exists():
            prev.unlink()
        corrupt = reader.read_shard(target)
        self.assertEqual(corrupt["state"], "corrupt")
        self.assertTrue(corrupt["evidence"])
        self.assertTrue(all(isinstance(item, str) and item for item in corrupt["evidence"]))

        values = [missing, ok, timeout, failed, corrupt]
        self.assertEqual(
            [value["state"] for value in values],
            ["not_ready", "ok", "timeout", "failed", "corrupt"],
        )
        key_sets = [frozenset(value) for value in values]
        for index, left in enumerate(key_sets):
            for right in key_sets[index + 1 :]:
                self.assertNotEqual(left, right)

        if not _SCHEMA_PATH.exists():
            self.skipTest("shard_manifest schema is not available")
        schema = _load_json(_SCHEMA_PATH)
        from jsonschema import Draft7Validator

        validator = Draft7Validator(schema["definitions"]["readiness"])
        for value in values:
            probe = dict(value)
            probe.pop("items", None)
            validator.validate(probe)

    def test_half_shard_not_ready_then_complete_same_reader(self) -> None:
        reader = ShardReader(self.root)
        before = reader.read_shard("hs:00")
        self.assertEqual(before["state"], "not_ready")
        self.assertEqual(before["reason"], "missing_manifest")

        rows = _rows(2000)
        baseline = ShardedBaseline(self.root, shards=10, batch=200)
        try:
            baseline.build(rows)
        finally:
            baseline.close()
        after = reader.read_shard("hs:00")
        self.assertEqual(after["state"], "ok")
        self.assertGreater(after["rows"], 0)

        def half(manifest: dict[str, Any]) -> None:
            entry = _entry(manifest, "hs:00")
            entry["status"] = "partial"
            entry["rows"] = 3

        _patch_manifest(self.root, half)
        half_result = reader.read_shard("hs:00")
        self.assertEqual(half_result["state"], "not_ready")
        self.assertEqual(half_result["reason"], "partial")

        baseline = ShardedBaseline(self.root, shards=10, batch=200)
        try:
            resumed = baseline.build(rows, resume=True)
        finally:
            baseline.close()
        self.assertEqual(resumed["status"], "complete")
        self.assertEqual(reader.read_shard("hs:00")["state"], "ok")


class EmptySemanticsTests(ShardingTestBase):
    def test_i7_items_zero_partial_is_not_empty(self) -> None:
        baseline = ShardedBaseline(self.root, shards=4, batch=10)
        try:
            baseline.build([])
        finally:
            baseline.close()
        reader = ShardReader(self.root)
        empty = reader.read_all()
        self.assertEqual(empty["items"], [])
        self.assertEqual(empty["status"], "ok")
        self.assertEqual(empty["coverage"]["state"], "complete")
        self.assertTrue(reader.is_confirmed_empty(empty))

        def pending(manifest: dict[str, Any]) -> None:
            entry = _entry(manifest, "hs:01")
            entry["status"] = "pending"
            entry["rows"] = 0
            entry["max_anchor"] = None

        _patch_manifest(self.root, pending)
        partial = reader.read_all()
        self.assertEqual(partial["items"], [])
        self.assertEqual(partial["coverage"]["state"], "partial")
        self.assertEqual(partial["coverage"]["not_ready_count"], 1)
        self.assertEqual(partial["status"], "not_ready")
        self.assertFalse(reader.is_confirmed_empty(partial))

        timed = reader.read_all(timeout_s=-1.0)
        self.assertEqual(timed["status"], "timeout")
        self.assertFalse(reader.is_confirmed_empty(timed))
        self.assertGreaterEqual(timed["coverage"]["timeout_count"], 1)

    def test_ok_rows_zero_is_confirmed_empty(self) -> None:
        baseline = ShardedBaseline(self.root, shards=3, batch=10)
        try:
            baseline.build([])
        finally:
            baseline.close()
        reader = ShardReader(self.root)
        result = reader.read_shard("hs:02")
        self.assertEqual(result, {"state": "ok", "rows": 0})
        self.assertTrue(reader.is_confirmed_empty(result))
        with_items = reader.read_shard("hs:02", with_items=True)
        self.assertEqual(with_items["items"], [])


class PreviousGenerationTests(ShardingTestBase):
    def test_corrupt_current_manifest_falls_back_to_previous(self) -> None:
        old_rows = _rows(500, prefix="old")
        new_rows = _rows(700, prefix="new")
        first = ShardedBaseline(self.root, shards=10, batch=100)
        try:
            first.build(old_rows, generation=1)
        finally:
            first.close()
        second = ShardedBaseline(self.root, shards=10, batch=100)
        try:
            second.build(new_rows, generation=2)
        finally:
            second.close()
        self.assertTrue((self.root / "manifest.prev.json").exists())
        self.assertEqual(_load_json(self.root / "manifest.prev.json")["generation"], 1)
        self.assertEqual(_load_json(self.root / "manifest.json")["generation"], 2)

        reader = ShardReader(self.root)
        current = reader.read_all()
        self.assertEqual(current["status"], "ok")
        self.assertEqual(len(current["items"]), 700)
        self.assertFalse(current["fallback_used"])

        (self.root / "manifest.json").write_text("{broken", encoding="utf-8")
        fallback = reader.read_all()
        self.assertTrue(fallback["fallback_used"])
        self.assertEqual(fallback["status"], "ok")
        self.assertEqual(len(fallback["items"]), 500)
        self.assertEqual(fallback["coverage"]["state"], "complete")
        self.assertTrue(reader.last_fallback_used)
        shard = reader.read_shard("hs:00")
        self.assertEqual(shard["state"], "ok")
        self.assertEqual(shard["rows"], _expected_count(old_rows, "hs:00"))

    def test_both_manifests_broken_is_corrupt_not_empty(self) -> None:
        rows = _rows(200)
        baseline = ShardedBaseline(self.root, shards=5, batch=50)
        try:
            baseline.build(rows)
        finally:
            baseline.close()
        (self.root / "manifest.json").write_text("{bad", encoding="utf-8")
        (self.root / "manifest.prev.json").write_text("{also bad", encoding="utf-8")
        result = ShardReader(self.root).read_all()
        self.assertIn(result["status"], ("corrupt", "failed"))
        self.assertFalse(ShardReader(self.root).is_confirmed_empty(result))
        shard = ShardReader(self.root).read_shard("hs:00")
        self.assertEqual(shard["state"], "corrupt")
        self.assertTrue(shard["evidence"])


class BackgroundTests(ShardingTestBase):
    def test_start_wait_timeout_cancel(self) -> None:
        rows = _rows(20000)
        baseline = ShardedBaseline(self.root, shards=10, batch=50)
        try:
            snapshot = baseline.start(rows)
            self.assertIn(snapshot["status"], ("building", "complete"))
            timeout_snapshot = baseline.wait(timeout=0)
            self.assertEqual(timeout_snapshot["status"], "timeout")
            self.assertTrue(timeout_snapshot["timed_out"])
            baseline.cancel()
            final = baseline.wait(timeout=60)
            self.assertNotEqual(final["status"], "timeout")
            self.assertIn(final["status"], ("cancelled", "complete"))
            if final["status"] == "cancelled":
                statuses = [entry["status"] for entry in final["manifest"]]
                self.assertIn("partial", statuses)
                for entry in final["manifest"]:
                    if entry["status"] == "complete":
                        db = self.root / _db_name(entry["shard_id"])
                        self.assertTrue(db.exists())
        finally:
            baseline.close()
        baseline.close()

    def test_publish_survives_concurrent_reader(self) -> None:
        rows = _rows(10000)
        baseline = ShardedBaseline(self.root, shards=10, batch=100)
        stop = threading.Event()
        errors: list[BaseException] = []

        def read_loop() -> None:
            reader = ShardReader(self.root)
            while not stop.is_set():
                try:
                    reader.read_all()
                except BaseException as exc:  # noqa: BLE001
                    errors.append(exc)
                    return

        thread = threading.Thread(target=read_loop, daemon=True)
        thread.start()
        try:
            baseline.start(rows)
            final = baseline.wait(timeout=60)
        finally:
            stop.set()
            thread.join(timeout=10)
            baseline.close()
        self.assertEqual(errors, [])
        self.assertEqual(final["status"], "complete")
        self.assertEqual(final["rows"], 10000)

    def test_manifest_helpers_after_close(self) -> None:
        rows = _rows(50)
        baseline = ShardedBaseline(self.root, shards=2, batch=10)
        try:
            baseline.build(rows)
        finally:
            baseline.close()
        self.assertEqual(len(baseline.manifest()), 2)
        self.assertEqual(baseline.status()["status"], "complete")


class ErrorCodeTests(unittest.TestCase):
    def test_error_codes_are_declared(self) -> None:
        self.assertEqual(MANIFEST_E_FAILED, "CUI-E-920")
        self.assertEqual(MANIFEST_E_TIMEOUT, "CUI-E-921")
        self.assertEqual(MANIFEST_E_CORRUPT, "CUI-E-922")


if __name__ == "__main__":
    unittest.main()

