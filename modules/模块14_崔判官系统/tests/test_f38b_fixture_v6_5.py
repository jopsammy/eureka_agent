#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W20-A regression/integrity tests for fixture **v6.5** (parameterized canvas).

PINS
----
1. PREREG SHA matches frozen body + supersede v6.4.
2. Canvas is PARAMETERIZED (calib structure params -> sampled), NOT real-window
   bootstrap; holdout NOT in parameter estimation.
3. Three-way canvas compare present (calib / holdout / gen); gen ≈ calib (fit fidelity).
4. Emergent coverage computed (NOT fitted): differs from real and not pinned to it.
5. Honest ③ gate: S2 & S3 |Δ| > 0.10 (FAIL, cross-canvas: calib vs W18 real);
   gate_CB1_pass False; matches_prereg False.
6. ① dist gate zero-noise PASS; grid judgeable.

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

from bench.f38b import fixture_v6_5 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6.5_PREREG.md")


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6.5-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6.5-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_v64(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("78a024ec1f1fc8ede6449fc50d7c69d9c368e6521ebaf88f0349b327a34a9594", text)


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w20a_")
        cls.summary = F.run_w20(os.path.join(cls.tmp, "report"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_parameterized_not_bootstrap(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["canvas_params_estimated_from_calib"])
        self.assertTrue(c["no_real_window_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])
        p = self.summary["canvas_params"]
        self.assertIn("turn_count_dist", p)
        self.assertIn("empty_rate", p)
        self.assertIn("n_writes_nonempty_dist", p)

    def test_three_way_present(self):
        tw = self.summary["three_way_canvas"]
        for k in ("calib", "holdout", "gen"):
            self.assertIn(k, tw)
            self.assertIn("empty_rate", tw[k])
            self.assertIn("n_writes_dist_incl0", tw[k])

    def test_fit_fidelity(self):
        self.assertTrue(self.summary["prereg_checks"]["gen_matches_calib_fit_fidelity"])

    def test_emergent_not_fitted(self):
        em = self.summary["emergent_coverage"]
        real = self.summary["real_coverage"]
        self.assertNotAlmostEqual(em["S3"]["1"], real["S3"], places=3)
        self.assertNotAlmostEqual(em["S2"]["1"], real["S2"], places=3)

    def test_honest_gate(self):
        d = self.summary["delta_vs_real_at_d1"]
        self.assertGreater(d["S2"], 0.10)   # cross-canvas gap (calib vs W18 real)
        self.assertGreater(d["S3"], 0.10)
        self.assertFalse(self.summary["gate_CB1_pass"])
        self.assertFalse(self.summary["prereg_checks"]["matches_prereg"])

    def test_dist_and_grid(self):
        self.assertTrue(self.summary["prereg_checks"]["dist_gate_zero_noise"]["pass"])
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
