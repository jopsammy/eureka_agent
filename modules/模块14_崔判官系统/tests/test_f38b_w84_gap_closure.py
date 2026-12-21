# -*- coding: utf-8 -*-
"""f38-b W84 — gap-closure red-first tests.

Covers the five in-place fixes requested for W84:

1. ``verified``/``counted`` side-band attestation (null-placeholder trap);
2. structured S6 detection (permission resource/target, text fallback);
3. built-in signal suppression / seq-gap audit (A2);
4. B4-native red-team E2/E3 (cross-process ring overflow + learner kill);
5. B4 q-lag contract + explicit version fence / ``wait_for_version``.

Every check is red-first: the counterfactual (violation) is asserted to be
rejected, and the clean path is asserted to pass.  Claim ceiling
``model-conditional`` — this is a self-check, not a product/closed claim.

Run directly (``python tests/test_f38b_w84_gap_closure.py``) or via pytest.
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)
_REDTEAM = os.path.join(_HERE, "redteam_v2")
for _p in (_MODULE_DIR, _MODULES_DIR, _ROOT, _HERE, _REDTEAM):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import rtv2_common as C  # noqa: E402
import rtv2_cases as RT  # noqa: E402

from cui.producer import (  # noqa: E402
    append_attestation,
    attestation_for,
    read_attestations,
)
from cui.f1.signal_audit import SignalAudit  # noqa: E402
from cui.f1.concurrency.b4 import (  # noqa: E402
    MAX_LAG_WAKE_CYCLES,
    QSnapshot,
    TornSnapshotError,
)


class TestAttestationSideband(unittest.TestCase):
    def test_join_contract_and_null_placeholder(self):
        tmp = tempfile.mkdtemp()
        try:
            # RED counterfactual: a null placeholder must NOT be read as verified.
            checkpoint_row = {"trigger": "turn:s:1", "verified": None, "counted": None}
            self.assertIsNone(checkpoint_row["verified"])

            append_attestation(
                tmp,
                {
                    "session_id": "s",
                    "trigger_id": "turn:s:1",
                    "seq": 1,
                    "root": "sha256:" + "a" * 64,
                    "verified": True,
                    "counted": True,
                },
            )
            records = read_attestations(tmp)
            self.assertEqual(len(records), 1)
            by_trigger = attestation_for(tmp, trigger_id="turn:s:1")
            by_root = attestation_for(tmp, root="sha256:" + "a" * 64)
            self.assertIsNotNone(by_trigger)
            self.assertIsNotNone(by_root)
            self.assertTrue(by_trigger["verified"])
            self.assertTrue(by_root["counted"])
            # clean path: a missing join returns None (never a fabricated value).
            self.assertIsNone(attestation_for(tmp, trigger_id="turn:s:missing"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_producer_writes_attestation_after_verify(self):
        ws = C.WS()
        try:
            prod = C.v2_producer(ws, prob=1.0, runtime_factory=C.ScriptedRuntime)
            C.feed_writes(prod, ws, 2)
            prod.feed(C.idle_frame(C.SESSION, 99))
            self.assertTrue(prod.published, "expected at least one publish")
            published = prod.published[-1]
            record = attestation_for(ws.dd, trigger_id=published.trigger_id)
            self.assertIsNotNone(record, "publish must write a side-band attestation")
            self.assertTrue(record["verified"])
            self.assertTrue(bool(record["counted"]))
            self.assertEqual(str(record["root"]), str(published.root))
            self.assertEqual(int(record["seq"]), int(published.seq))
        finally:
            ws.cleanup()


class TestStructuredS6(unittest.TestCase):
    def test_structured_deny_without_public_text(self):
        ws = C.WS()
        try:
            prod = C.v2_producer(ws, prob=0.0)
            frame = C.bash_frame(
                C.SESSION,
                "structured",
                "error",
                1,
                error_text="permission rejected by rule",  # deliberately no "public"
                permission={"decision": "deny", "resource": "public/schema/x.json"},
            )
            prod.feed(frame)
            s6 = [s for s in C.v2_signals(prod) if s.get("signal_type") == "S6_public_deny"]
            self.assertEqual(len(s6), 1)
            self.assertEqual(s6[0].get("detector"), "structured")

            # Text fallback still works.
            text_frame = C.bash_frame(
                C.SESSION, "text", "error", 2,
                error_text="rule which prevents writes to public/",
            )
            prod.feed(text_frame)
            s6 = [s for s in C.v2_signals(prod) if s.get("signal_type") == "S6_public_deny"]
            self.assertEqual(len(s6), 2)
            self.assertEqual(s6[1].get("detector"), "text")

            # Clean path: a non-public deny is NOT an S6.
            non_public = C.bash_frame(
                C.SESSION, "np", "error", 3,
                error_text="permission rejected by rule",
                permission={"decision": "deny", "resource": ".eureka/specs/x"},
            )
            prod.feed(non_public)
            s6 = [s for s in C.v2_signals(prod) if s.get("signal_type") == "S6_public_deny"]
            self.assertEqual(len(s6), 2, "non-public deny must not raise S6")

            # Structured target from the tool input (write path), still no
            # literal "public" token in the message.
            path_frame = C.bash_frame(
                C.SESSION, "path", "error", 4,
                tool="write",
                input_map={"filePath": "public/schema/x.json"},
                error_text="rule which prevents this tool call",
            )
            prod.feed(path_frame)
            s6 = [s for s in C.v2_signals(prod) if s.get("signal_type") == "S6_public_deny"]
            self.assertEqual(len(s6), 3)
            self.assertEqual(s6[2].get("detector"), "structured")
        finally:
            ws.cleanup()


class TestSignalAudit(unittest.TestCase):
    def test_suppression_and_seq_gap_red_first(self):
        # RED: 3 error frames but only 1 recorded signal -> suppression.
        audit = SignalAudit()
        for _ in range(3):
            audit.observe_error_frame()
        audit.record("S2_exit_nonzero", seq=1, signal_id="s:1")
        self.assertEqual(audit.suppressed, 2)
        self.assertFalse(audit.clean())

        # GREEN: 1:1 accounting is clean.
        clean = SignalAudit()
        for i in range(3):
            clean.observe_error_frame()
            clean.record("S2_exit_nonzero", seq=i + 1, signal_id="t:%d" % i)
        self.assertEqual(clean.suppressed, 0)
        self.assertTrue(clean.clean())

        # RED: a sequence gap is surfaced even without suppression.
        gap = SignalAudit()
        gap.record("dur_anom", seq=1)
        gap.record("dur_anom", seq=3)
        self.assertEqual(gap.signal_seq_gaps, 1)
        self.assertFalse(gap.clean())

    def test_producer_audit_clean_on_real_frames(self):
        ws = C.WS()
        try:
            prod = C.v2_producer(ws, prob=0.0)
            prod.feed(C.bash_frame(C.SESSION, "e1", "completed", 1, exit_code=7))
            prod.feed(C.bash_frame(C.SESSION, "e2", "completed", 2, exit_code=9))
            snap = prod.snapshot()["sessions"][C.SESSION]
            audit = snap.get("v2_signal_audit")
            self.assertIsNotNone(audit)
            self.assertEqual(audit["received_error_frames"], 2)
            self.assertEqual(audit["recorded_error_signals"], 2)
            self.assertEqual(audit["suppressed"], 0)
            self.assertTrue(audit["clean"])
            self.assertEqual(C.notes(prod, "f1_v2_signal_gap"), [])
        finally:
            ws.cleanup()


class TestB4Consistency(unittest.TestCase):
    def test_lag_contract_constant(self):
        self.assertEqual(MAX_LAG_WAKE_CYCLES, 1)

    def test_seed_is_not_published(self):
        # RED: a seed-only snapshot must not masquerade as a learned one.
        snap = QSnapshot.create([0.5] * 4, seed_only=True)
        self.assertFalse(snap.published())
        self.assertEqual(snap.version(), 0)
        # GREEN: a real write publishes and advances the version.
        snap.write([0.5] * 4)
        self.assertTrue(snap.published())
        self.assertGreaterEqual(snap.version(), 1)

    def test_version_fence_never_returns_mixed_buffer(self):
        n = 8
        snap = QSnapshot.create([0.0] * n)
        barrier = threading.Barrier(2)
        failures: list = []

        def writer():
            for version in range(1, 51):
                snap.write([float(version)] * n, barrier=barrier)

        def reader():
            for _ in range(50):
                barrier.wait()
                try:
                    version, values = snap.read()
                except TornSnapshotError as exc:  # pragma: no cover - should not happen
                    failures.append(str(exc))
                    return
                if len(set(values)) != 1:
                    failures.append(("mixed", version, values))

        threads = [threading.Thread(target=writer), threading.Thread(target=reader)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join(timeout=10)
        self.assertEqual(failures, [])
        self.assertGreaterEqual(snap.version(), 1)

    def test_wait_for_version(self):
        n = 4
        snap = QSnapshot.create([0.0] * n)

        def writer():
            for version in range(1, 6):
                snap.write([float(version)] * n)

        thread = threading.Thread(target=writer)
        thread.start()
        thread.join(timeout=10)
        self.assertGreaterEqual(snap.wait_for_version(1, timeout_s=2.0), 1)
        with self.assertRaises(TimeoutError):
            snap.wait_for_version(10_000, timeout_s=0.05, poll_s=0.002)


class TestB4NativeRedteam(unittest.TestCase):
    def test_case_e2b(self):
        yang, yin, detail = RT.case_E2B()
        self.assertTrue(yang, detail)
        self.assertTrue(yin, detail)

    def test_case_e3b(self):
        yang, yin, detail = RT.case_E3B()
        self.assertTrue(yang, detail)
        self.assertTrue(yin, detail)


if __name__ == "__main__":
    unittest.main(verbosity=2)
