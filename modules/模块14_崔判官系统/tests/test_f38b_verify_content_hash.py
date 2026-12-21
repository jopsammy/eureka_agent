# -*- coding: utf-8 -*-
"""W10-A red-first test: verify MUST detect same-size PERSISTED CAS-blob
corruption (silent storage corruption). Workspace-file corruption is already
detected (content-hash on workspace side); the defect is the storage-blob side.

Red-first contract:
  - On the OLD runtime (existence-only reachability), same-size blob tamper is
    NOT detected -> `verify().ok is True` -> this test FAILS (RED / fail-open).
  - On the FIXED runtime (content-hash integrity), the same tamper is detected
    -> `verify().ok is False`, path in missing_content -> test PASSES (GREEN).
False-positive control: an uncorrupted checkpoint must verify ok=True.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.api import create_runtime  # noqa: E402


def _sha(b: bytes) -> str:
    return "sha256:" + hashlib.sha256(b).hexdigest()


def _find_object(data_dir: str, object_oid: str) -> str | None:
    for base, _d, fs in os.walk(data_dir):
        for f in fs:
            if f == object_oid:
                return os.path.join(base, f)
    return None


class VerifyContentHashTest(unittest.TestCase):
    def setUp(self) -> None:
        self.root = tempfile.mkdtemp(prefix="w10verify_")
        self.ws = os.path.join(self.root, "ws")
        self.data = os.path.join(self.root, "data")
        os.makedirs(self.ws, exist_ok=True)
        os.makedirs(self.data, exist_ok=True)
        self.rt = create_runtime(workspace=self.ws, data_dir=self.data,
                                 backend="fs", enable_write_lock=False)
        self.rel = "a.txt"
        self.original = b"ORIGINAL-CONTENT-" * 80  # ~1.3KB, stored as raw blob
        with open(os.path.join(self.ws, self.rel), "wb") as fh:
            fh.write(self.original)
        self.rt.ingest({
            "event_type": "fs.change", "source": "host", "source_seq": 1,
            "idempotency_key": "t:1:0:" + self.rel, "session_id": "ses_w10",
            "attribution": "in_band",
            "payload": {"path": self.rel, "op": "add", "before": None,
                        "data": self.original, "before_hash": None,
                        "after_hash": _sha(self.original)},
        })
        self.ref = self.rt.checkpoint(trigger_id="turn:ses_w10:1", coverage="complete")

    def tearDown(self) -> None:
        try:
            self.rt.close()
        except Exception:  # noqa: BLE001
            pass
        shutil.rmtree(self.root, ignore_errors=True)

    def _object_oid(self) -> str:
        entries = self.rt._tree.entries(self.ref.root, None)
        entry = entries.get(self.rel)
        oid = entry.get("object_oid") if isinstance(entry, dict) else getattr(entry, "object_oid", None)
        self.assertTrue(oid, "tree entry must carry object_oid")
        return str(oid)

    def test_false_positive_control_uncorrupted_ok(self) -> None:
        """Uncorrupted checkpoint must verify ok=True (no false positive)."""
        report = self.rt.verify([self.rel])
        self.assertTrue(report.get("ok") is True, report)
        self.assertEqual(report.get("missing_content"), [], report)

    def test_workspace_same_size_corruption_detected(self) -> None:
        """Workspace-file same-size corruption is detected (content-hash side)."""
        raw = bytearray(self.original)
        for off in (len(raw) // 4, len(raw) // 2, (3 * len(raw)) // 4):
            raw[off] ^= 0xFF
        with open(os.path.join(self.ws, self.rel), "wb") as fh:
            fh.write(bytes(raw))
        report = self.rt.verify([self.rel])
        self.assertTrue(report.get("ok") is False, report)
        self.assertIn(self.rel, report.get("hash_mismatch", []), report)

    def test_storage_blob_same_size_corruption_detected(self) -> None:
        """RED on old code (fail-open): persisted CAS blob same-size tamper with the
        workspace file left CORRECT must be detected as missing_content."""
        oid = self._object_oid()
        blob = _find_object(self.data, oid)
        self.assertIsNotNone(blob, "CAS object blob must exist")
        with open(blob, "rb") as fh:
            b = bytearray(fh.read())
        size_before = len(b)
        # flip content bytes (after the 8-byte header), keep size identical
        for off in (8 + 64, 8 + len(b) // 2, 8 + max(65, len(b) - 65)):
            if 0 < off < len(b):
                b[off] ^= 0xFF
        with open(blob, "wb") as fh:
            fh.write(bytes(b))
        self.assertEqual(len(b), size_before, "blob size must be unchanged")
        # workspace file untouched -> still matches the published tree
        with open(os.path.join(self.ws, self.rel), "rb") as fh:
            ws_sha = _sha(fh.read())
        self.assertEqual(ws_sha, _sha(self.original))
        # blob integrity is now broken (sha256(blob) != oid)
        self.assertNotEqual(hashlib.sha256(bytes(b)).hexdigest(), oid)
        report = self.rt.verify([self.rel])
        # THE assertion that is RED (AssertionError) on the old existence-only code:
        self.assertTrue(report.get("ok") is False,
                        "verify must report NOT ok on same-size stored-blob corruption; got %r" % (report,))
        self.assertIn(self.rel, report.get("missing_content", []), report)


if __name__ == "__main__":
    unittest.main(verbosity=2)
