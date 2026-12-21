#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W30 tests for canvas window-length alignment + fixture **v6.11**.

PINS
----
1. CANVAS_WINDOWLEN_DIAG_W30 present; FIXTURE_V6.11 body SHA match; supersedes v6.10.
2. SPLIT_V8 SHA; current-protocol 79 / calib 41 / holdout 38; empty aligned.
3. Fix = canvas window length -> calib S2-arm; fake non-empty windows have NO n<2 (no 1-step).
4. S2k3 minimal counterexample: window <3 steps -> 0 points (unchanged mechanism).
5. S2 dense / S3(v6.8) / fault(v6.9) mechanisms unchanged (regression).
6. Two-way fidelity PASS; grid judgeable; coverage emergent; matches_prereg honest conjunction.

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

from bench.f38b import fixture_v6_8 as F68  # noqa: E402
from bench.f38b import fixture_v6_10 as F610  # noqa: E402
from bench.f38b import fixture_v6_11 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_diag_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(E3, "CANVAS_WINDOWLEN_DIAG_W30.md")))

    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)

    def test_v611_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.11_PREREG.md", "<!-- FIXTURE-V6.11-BEGIN -->", "<!-- FIXTURE-V6.11-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v610(self):
        text = open(os.path.join(E3, "FIXTURE_V6.11_PREREG.md"), encoding="utf-8").read()
        self.assertIn("4c10309bcff73285ef5974d95c42886a251fb1b69ddb5dacbdb524934cd7d605", text)


class TestWindowLenFix(unittest.TestCase):
    def test_calib_s2_dist(self):
        # build calib to check the S2-arm window-length reference
        pool = F.F66.build_pool(PROJECT_ROOT)
        _cur, calib, _hold = F.F69.split_v8(pool)
        dist, n_s2, n_s2_ne = F.calib_s2_window_dist(calib)
        self.assertEqual(dist, {2: 1, 4: 1, 6: 3, 18: 1})
        self.assertNotIn(1, dist)  # S2-arm has no 1-step windows

    def test_s2k3_short_window_zero(self):
        # unchanged S2@k3 mechanism: window n<3 -> 0 points
        for n in (1, 2):
            c = [{"sid": "x", "wi": 1, "seqs": list(range(1, n + 1)), "n_writes": n}]
            self.assertEqual(len(F610.s2_k3_checkpoints(c)), 0)
        c3 = [{"sid": "x", "wi": 1, "seqs": [1, 2, 3], "n_writes": 3}]
        self.assertEqual(len(F610.s2_k3_checkpoints(c3)), 1)


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w30_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w30(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_current_protocol_and_split(self):
        s = self.summary
        self.assertEqual(s["current_protocol"]["windows"], 79)
        self.assertEqual(s["split"]["calib"], 41)
        self.assertEqual(s["split"]["holdout"], 38)

    def test_empty_aligned_and_parameterized(self):
        self.assertLessEqual(self.summary["calib_holdout_empty_abs_delta"], 0.10)
        c = self.summary["prereg_checks"]
        self.assertTrue(c["parameterized_not_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])
        self.assertTrue(self.summary["fit_fidelity"]["pass"])
        self.assertTrue(self.summary["generalization_fidelity"]["pass"])

    def test_canvas_windowlen_aligned(self):
        wl = self.summary["window_len_aligned"]
        self.assertEqual(wl["mode"], "calib S2-arm window length")
        self.assertEqual(wl["calib_s2_dist"], {"2": 1, "4": 1, "6": 3, "18": 1})
        hist = wl["fake_canvas_nonempty_nw_hist"]
        # no 1-step windows after alignment; keys subset of calib S2-arm support
        self.assertNotIn("1", hist)
        self.assertTrue(set(hist).issubset({"2", "4", "6", "18"}), hist)

    def test_mechanisms_unchanged_regression(self):
        # S3 mechanism unchanged from v6.8; fault density per-write-step unchanged; S2 dense unchanged
        self.assertEqual(F68.CALIB_S3_CP_DIST, {1: 1, 2: 1, 3: 3, 4: 2})
        c = self.summary["prereg_checks"]
        self.assertTrue(c["s2_dense_unchanged"])
        self.assertTrue(c["s3_mechanism_unchanged_from_v68"])
        self.assertTrue(c["s2k3_rule_unchanged_from_v610"])
        self.assertEqual(c["fault_density_mode"], "per-write-step (v6.9 unchanged)")

    def test_coverage_emergent_honest(self):
        s = self.summary
        c = s["prereg_checks"]
        expected = bool(s["fit_fidelity"]["pass"] and s["generalization_fidelity"]["pass"]
                        and s["gate_CB1_pass"] and c["grid_judgeable"] and c["failure_modes_aligned_6of6"])
        self.assertEqual(c["matches_prereg"], expected)

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
