#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W18-AC regression/integrity tests for fixture **v6.3** (zero-noise + S0 calibration).

PINS
----
1. PREREG SHA matches frozen body + supersede v6.2.
2. A: N=200/1000/10000 stability -> N=10000 dev-to-theory <=0.02 and is the smallest
   (largest-N closest; "noise -> 0"); theory = calib exact.
3. C: fake S0 calibrated to real W17-B curve; after d1 in real bootstrap CI, per-d |dev|<=0.03;
   before (faithful v6.2 fake) is high (~0.667).
4. Distribution gate (§4.4.1): cost/tools KS D<=0.10 + 3-bin TVD<=0.10 (PASS at zero noise);
   exact 12-class TVD diagnostic n_insufficient.
5. ④ failure modes 6/6 aligned (carried from v6.2).
6. prerereg_checks all true; matches_prereg True.

CLAIM CEILING: instrument/regression only (``product_conclusion=NOT_RUN``).
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import fixture_v6_2 as F62  # noqa: E402
from bench.f38b import fixture_v6_3 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6.3_PREREG.md")
POOLED_OK = os.path.isfile(os.path.join(PROJECT_ROOT, F62.POOLED_REL))


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6.3-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6.3-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_v62(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("dba28b86b53288ff8825fac787927d202296a6c03e4500234f9095a5ad5e74b1", text)


class TestBootstrapCI(unittest.TestCase):
    def test_ci_contains_point(self):
        lo, hi = F.bootstrap_ci(10, 94)
        self.assertLessEqual(lo, 10 / 94 + 1e-9)
        self.assertGreaterEqual(hi, 10 / 94 - 1e-9)
        self.assertLess(lo, hi)


@unittest.skipUnless(POOLED_OK, "W15 pooled_windows.jsonl not present")
class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w18c_")
        cls.summary = F.run_w18(os.path.join(cls.tmp, "report"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_A_zero_noise_converges(self):
        rows = self.summary["stability_A"]["rows"]
        self.assertEqual([r["N"] for r in rows], [200, 1000, 10000])
        last = rows[-1]
        self.assertLessEqual(last["abs_dev_cost_vs_inf"], 0.02)
        self.assertLessEqual(last["abs_dev_tools_vs_inf"], 0.02)
        self.assertLessEqual(last["abs_dev_tvd_vs_inf"], 0.02)
        # N=10000 is closest to the theoretical (calib exact) for all metrics
        for key in ("abs_dev_cost_vs_inf", "abs_dev_tools_vs_inf", "abs_dev_tvd_vs_inf"):
            self.assertLessEqual(last[key], rows[0][key])
            self.assertLessEqual(last[key], rows[1][key])
        self.assertTrue(self.summary["stability_A"]["zero_noise_converges"])

    def test_C_s0_calibrated(self):
        c = self.summary["s0_calibration_C"]
        self.assertAlmostEqual(c["real_s0"][1], 10 / 94, places=6)
        self.assertAlmostEqual(c["real_s0"][2], 22 / 94, places=6)
        self.assertAlmostEqual(c["real_s0"][5], 46 / 94, places=6)
        # before (faithful fake) is high
        self.assertGreater(c["before"][1], 0.4)
        # after d1 in real bootstrap CI and per-d dev small
        self.assertTrue(c["after_d1_in_ci"])
        for d in (1, 2, 5, 10):
            self.assertLessEqual(c["after_dev"][d], 0.03)

    def test_distribution_gate(self):
        g = self.summary["distribution_gate"]
        self.assertLessEqual(g["cost_ks_D"], 0.10)
        self.assertLessEqual(g["tools_ks_D"], 0.10)
        self.assertLessEqual(g["tvd3"], 0.10)
        self.assertTrue(g["pass"])
        # exact 12-class is diagnostic + n_insufficient at n=31
        self.assertTrue(g["exact_12class"]["n_insufficient"])

    def test_failure_modes_6of6(self):
        fm = self.summary["failure_modes"]
        for fc in ("crash", "write_interrupt", "storage_window", "silent_corruption",
                   "event_loss", "total_loss"):
            self.assertEqual(fm[fc]["mode"], F62.REAL_MODES[fc])

    def test_checks_and_matches(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["P1_zero_noise_converges"])
        self.assertTrue(c["P2_distribution_gate_pass_zero_noise"])
        self.assertTrue(c["P3_fake_s0_calibrated"])
        self.assertTrue(c["P4_failure_modes_aligned_6of6"])
        self.assertTrue(c["P5_grid_judgeable"])
        self.assertTrue(c["matches_prereg"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
