#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W21-A/B tests for SPLIT_V7 (stratified re-split) + fixture **v6.6** (parameterized canvas).

PINS
----
1. SPLIT_V7_PREREG body SHA matches; FIXTURE_V6.6 body SHA matches + supersede v6.5.
2. Pool = 107 windows (W11-W19, dedupe); SPLIT_V7 -> calib 62 / holdout 45; assignment jsonl written.
3. Canvas parameterized (not bootstrap); holdout NOT in param estimation; S2/S3 mech v6.4.
4. Two-way fidelity reported: fit (gen vs calib) PASS; generalization (gen vs holdout) honest result.
5. Honest emergent coverage: NOT fitted; S3 |Δ|<=0.10 (PASS), S2 |Δ|>0.10 (FAIL) -> gate False,
   matches_prereg False (reported honestly; no coverage fitting).
6. Grid judgeable.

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

from bench.f38b import fixture_v6_6 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")
SPLIT_PREREG = os.path.join(E3, "SPLIT_V7_PREREG.md")
V66_PREREG = os.path.join(E3, "FIXTURE_V6.6_PREREG.md")


def _sha(path, marker_b, marker_e):
    text = open(path, encoding="utf-8").read()
    body = text.split(marker_b)[1].split(marker_e)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_split_v7_sha(self):
        self.assertTrue(os.path.isfile(SPLIT_PREREG))
        self.assertEqual(_sha(SPLIT_PREREG, "<!-- SPLIT-V7-BEGIN -->", "<!-- SPLIT-V7-END -->"),
                         F.SPLIT_V7_SHA256)

    def test_v66_sha(self):
        self.assertTrue(os.path.isfile(V66_PREREG))
        self.assertEqual(_sha(V66_PREREG, "<!-- FIXTURE-V6.6-BEGIN -->", "<!-- FIXTURE-V6.6-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v65(self):
        text = open(V66_PREREG, encoding="utf-8").read()
        self.assertIn("224ecfb54ac69978e23d629abeb577010edca5f546895748e0154bc2940a8ede", text)


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w21_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w21(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_pool_and_split(self):
        s = self.summary
        self.assertEqual(s["pool"]["total"], 107)
        self.assertEqual(s["pool"]["calib"], 62)
        self.assertEqual(s["pool"]["holdout"], 45)
        self.assertTrue(os.path.isfile(os.path.join(self.out, "split_v7_assignment.jsonl")))

    def test_parameterized_not_bootstrap(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["parameterized_not_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])

    def test_two_way_fidelity(self):
        s = self.summary
        self.assertTrue(s["fit_fidelity"]["pass"])   # gen ~ calib
        # generalization is an honest result (may pass or fail); must be present
        self.assertIn("pass", s["generalization_fidelity"])

    def test_emergent_not_fitted_and_honest_gate(self):
        em = self.summary["emergent_coverage"]; real = self.summary["real_coverage"]
        self.assertNotAlmostEqual(em["S3"]["1"], real["S3"], places=3)  # emergent, not fit
        d = self.summary["delta_vs_real_at_d1"]
        self.assertLessEqual(d["S3"], 0.10)   # S3 within CB-1
        self.assertGreater(d["S2"], 0.10)     # S2 honest FAIL
        self.assertFalse(self.summary["gate_CB1_pass"])
        self.assertFalse(self.summary["prereg_checks"]["matches_prereg"])

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
