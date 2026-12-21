#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W29 tests for the added S2@k=3 arm + fixture **v6.10**.

PINS
----
1. FIXTURE_V6.10_PREREG body SHA match; v6.10 supersedes v6.9 (a3dbdb7f...); SPLIT_V8 SHA.
2. S2@k=3 mechanism: deterministic per-window every 3 tool events (local ordinals 3,6,9; <3 none).
3. Current-protocol 79 windows; calib 41 / holdout 38; empty aligned; parameterized.
4. New arm is ADDITIVE: S2 dense and S3 emergent UNCHANGED from v6.9 (regression).
5. Fault density per-write-step unchanged (v6.9); grid judgeable; two-way fidelity PASS.
6. S2@k3 emergent coverage reported (not fitted); matches_prereg honest conjunction.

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

from bench.f38b import fixture_v6_10 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")

# v6.9 deterministic baselines (SEED fixed) — regression guard for unchanged arms
V69_S2_D1 = 0.7607361963190185
V69_S3_D1 = 0.6871165644171779
V69_N_FAULTS = 163


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)

    def test_v610_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.10_PREREG.md", "<!-- FIXTURE-V6.10-BEGIN -->", "<!-- FIXTURE-V6.10-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v69(self):
        text = open(os.path.join(E3, "FIXTURE_V6.10_PREREG.md"), encoding="utf-8").read()
        self.assertIn("a3dbdb7fe0660057393b980845cd034c3ae5619e3c3420213d2ccd06adbdc68b", text)


class TestS2K3Mechanism(unittest.TestCase):
    def test_every_3_local_ordinals(self):
        canvas = [
            {"sid": "s0", "wi": 1, "seqs": [1, 2, 3, 4, 5, 6, 7], "n_writes": 7},  # -> 3,6
            {"sid": "s0", "wi": 2, "seqs": [8, 9], "n_writes": 2},                  # -> none (<3)
            {"sid": "s0", "wi": 3, "seqs": [10, 11, 12], "n_writes": 3},            # -> 12 (ordinal 3)
        ]
        recs = F.s2_k3_checkpoints(canvas)
        self.assertEqual(sorted(r["seq"] for r in recs), [3, 6, 12])

    def test_short_window_emits_none(self):
        canvas = [{"sid": "s0", "wi": 1, "seqs": [1, 2], "n_writes": 2}]
        self.assertEqual(F.s2_k3_checkpoints(canvas), [])


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w29_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w29(cls.out)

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

    def test_additive_new_arm_regression(self):
        # S2 dense and S3 emergent must be UNCHANGED from v6.9 (only S2k3 added)
        em = self.summary["emergent_coverage"]
        self.assertAlmostEqual(em["S2"]["1"], V69_S2_D1, places=6)
        self.assertAlmostEqual(em["S3"]["1"], V69_S3_D1, places=6)
        # fault density unchanged
        self.assertEqual(self.summary["prereg_checks"]["fake_n_faults"], V69_N_FAULTS)
        self.assertEqual(self.summary["s2k3_new_arm"]["k"], 3)

    def test_s2k3_emergent_reported_not_fitted(self):
        # S2k3 coverage present, emergent (not identity-fitted to ref)
        v = self.summary["s2k3_emergent_d1"]
        self.assertIsNotNone(v)
        self.assertFalse(abs(v - self.summary["real_s2k3_ref"]) < 1e-9)
        self.assertIn("S2k3", self.summary["emergent_coverage"])

    def test_cb1_unchanged_on_s2_s3(self):
        # v6.10 does NOT change the S2/S3 CB-1 gate; honest conjunction matches
        s = self.summary
        c = s["prereg_checks"]
        expected = bool(s["fit_fidelity"]["pass"] and s["generalization_fidelity"]["pass"]
                        and s["gate_CB1_pass"] and c["grid_judgeable"] and c["failure_modes_aligned_6of6"])
        self.assertEqual(c["matches_prereg"], expected)

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
