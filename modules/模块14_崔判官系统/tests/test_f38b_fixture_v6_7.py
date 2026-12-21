#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W22 tests for PROTOCOL_ATTRIBUTION + SPLIT_V8 (current protocol) + fixture **v6.7**.

PINS
----
1. PROTOCOL_ATTRIBUTION present (current = W14+W18 basis).
2. SPLIT_V8_PREREG + FIXTURE_V6.7 bodies SHA match; v6.7 supersedes v6.6.
3. Current-protocol corpus = 79 windows (S0 21 / S2 24 / S3 34); SPLIT_V8 -> calib 41 / holdout 38;
   calib/holdout empty rate ALIGNED (|Δ|<=0.10) => same-source; assignment jsonl written.
4. Canvas parameterized (not bootstrap); holdout not in param estimation; S2/S3 mech v6.4.
5. Two-way fidelity: fit PASS; generalization PASS (fixed by SPLIT_V8).
6. Emergent coverage NOT fitted; S2/S3 |Δ|>0.10 -> gate False; matches_prereg False (honest, no fit).
7. Grid judgeable.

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

from bench.f38b import fixture_v6_7 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_protocol_attribution_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(E3, "PROTOCOL_ATTRIBUTION.md")))

    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)

    def test_v67_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.7_PREREG.md", "<!-- FIXTURE-V6.7-BEGIN -->", "<!-- FIXTURE-V6.7-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v66(self):
        text = open(os.path.join(E3, "FIXTURE_V6.7_PREREG.md"), encoding="utf-8").read()
        self.assertIn("3577fb6104f12d35f7a29654f49a2b2aed20f1aeb4fa864b988f6795321f453a", text)


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w22_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w22(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_current_protocol_and_split(self):
        s = self.summary
        self.assertEqual(s["current_protocol"]["windows"], 79)
        self.assertEqual(s["split"]["calib"], 41)
        self.assertEqual(s["split"]["holdout"], 38)
        self.assertTrue(os.path.isfile(os.path.join(self.out, "split_v8_assignment.jsonl")))

    def test_same_source_empty_aligned(self):
        # SPLIT_V8 (arm,empty-class) must align calib/holdout empty rate
        self.assertLessEqual(self.summary["calib_holdout_empty_abs_delta"], 0.10)

    def test_parameterized_two_way_fidelity(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["parameterized_not_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])
        self.assertTrue(self.summary["fit_fidelity"]["pass"])
        self.assertTrue(self.summary["generalization_fidelity"]["pass"])

    def test_emergent_not_fitted_honest_gate(self):
        em = self.summary["emergent_coverage"]; real = self.summary["real_coverage"]
        self.assertNotAlmostEqual(em["S2"]["1"], real["S2"], places=3)
        self.assertNotAlmostEqual(em["S3"]["1"], real["S3"], places=3)
        d = self.summary["delta_vs_real_at_d1"]
        self.assertGreater(d["S2"], 0.10)
        self.assertGreater(d["S3"], 0.10)
        self.assertFalse(self.summary["gate_CB1_pass"])
        self.assertFalse(self.summary["prereg_checks"]["matches_prereg"])

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
