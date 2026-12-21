#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W19-B regression/integrity tests for fixture **v6.4** (S2/S3 mechanism calibration).

PINS
----
1. PREREG SHA matches frozen body + supersede v6.3.
2. Mechanism params: S2 dense (every step), S3 sparse (density from real S3
   checkpoints_per_window; uniform step position) — mechanism only, NOT coverage.
3. checkpoints_per_window comparison present (real S2/S3 vs fake S2/S3).
4. Emergent coverage is computed from the mechanism placement (NOT fitted): the
   reported emergent coverage differs from real and is not pinned to it.
5. Honest ③ gate: S2 |Δ|<=0.10 (pass), S3 |Δ|>0.10 (FAIL, canvas-structure residual);
   gate_CB1_pass False; matches_prereg False — reported honestly, not tuned.
6. Grid judgeable (four-value PASS = 可判读).

CLAIM CEILING: instrument/regression only (``product_conclusion=NOT_RUN``).
"""

from __future__ import annotations

import hashlib
import os
import shutil
import sys
import tempfile
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import fixture_v6_4 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6.4_PREREG.md")
POOLED_OK = os.path.isfile(os.path.join(PROJECT_ROOT, F.F62.POOLED_REL))


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6.4-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6.4-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_v63(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("6dca82987d2a1410e24ddfd637a02f7b0a03b8f0c543d9cf03e9c9fcb69544dd", text)


@unittest.skipUnless(POOLED_OK, "W15 pooled_windows.jsonl not present")
class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w19b_")
        cls.summary = F.run_w19(os.path.join(cls.tmp, "report"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_mechanism_params(self):
        mp = self.summary["mechanism_params"]
        self.assertIn("dense", mp["S2"].lower())
        self.assertEqual(mp["S3"]["step_position"], "uniform within window")
        self.assertEqual(mp["S3"]["density_dist"], F.REAL_S3_CP_DIST)

    def test_cp_window_compare_present(self):
        cp = self.summary["checkpoints_per_window"]
        self.assertIn("real_S3", cp)
        self.assertIn("fake_S3", cp)
        self.assertIn("real_S2", cp)

    def test_emergent_not_fitted(self):
        em = self.summary["emergent_coverage"]
        real = self.summary["real_coverage"]
        self.assertIn("S2", em)
        self.assertIn("S3", em)
        # emergent is NOT equal to the real target (proves not fit to target)
        self.assertNotAlmostEqual(em["S3"]["1"], real["S3"], places=3)
        # and is a valid probability
        self.assertGreaterEqual(em["S3"]["1"], 0.0)
        self.assertLessEqual(em["S3"]["1"], 1.0)

    def test_honest_gate(self):
        d = self.summary["delta_vs_real_at_d1"]
        self.assertLessEqual(d["S2"], 0.10)   # S2 within CB-1
        self.assertGreater(d["S3"], 0.10)     # S3 honest FAIL
        self.assertFalse(self.summary["gate_CB1_pass"])
        self.assertFalse(self.summary["prereg_checks"]["matches_prereg"])

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
