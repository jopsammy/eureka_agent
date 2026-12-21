#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W27 tests for fault-density alignment (per-write-step) + fixture **v6.9**.

PINS
----
1. FAULT_DENSITY_RULE present (real = per-write-step disasters).
2. FIXTURE_V6.9_PREREG body SHA match; v6.9 supersedes v6.8 (4b63f926...); SPLIT_V8 SHA.
3. Current-protocol 79 windows; SPLIT_V8 -> calib 41 / holdout 38; empty aligned.
4. ONLY fault density changed: faults_per_step = every write step (one per step), not per-window.
5. S3 mechanism UNCHANGED from v6.8 (contiguous block + cp dist); S2 dense.
6. Two-way fidelity PASS; grid judgeable.
7. Coverage EMERGENT; matches_prereg = honest conjunction (no tuning).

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
from bench.f38b import fixture_v6_9 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_fault_rule_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(E3, "FAULT_DENSITY_RULE.md")))

    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)

    def test_v69_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.9_PREREG.md", "<!-- FIXTURE-V6.9-BEGIN -->", "<!-- FIXTURE-V6.9-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v68(self):
        text = open(os.path.join(E3, "FIXTURE_V6.9_PREREG.md"), encoding="utf-8").read()
        self.assertIn("4b63f9263cb60a7d97aecd51e6d02881cdabf3293d251d9444a5ff46c2d6dadd", text)


class TestFaultDensity(unittest.TestCase):
    def test_faults_per_step_every_step(self):
        canvas = [{"sid": "s0", "wi": 1, "seqs": [1, 2, 3], "n_writes": 3},
                  {"sid": "s0", "wi": 2, "seqs": [], "n_writes": 0}]
        faults = F.faults_per_step(canvas)
        # every write step is a disaster (per-step), empty window contributes none
        self.assertEqual(sorted(faults), [("s0", 1, 1), ("s0", 1, 2), ("s0", 1, 3)])

    def test_density_is_per_step_not_per_window(self):
        canvas = [{"sid": "s0", "wi": 1, "seqs": [1, 2, 3, 4, 5], "n_writes": 5}]
        self.assertEqual(len(F.faults_per_step(canvas)), 5)  # not 1

    def test_s3_mechanism_unchanged_from_v68(self):
        self.assertEqual(F68.CALIB_S3_CP_DIST, {1: 1, 2: 1, 3: 3, 4: 2})
        canvas = [{"sid": "s0", "wi": 1, "seqs": [1, 2, 3, 4], "n_writes": 4}]
        recs = F68.s3_checkpoints_v68(canvas, __import__("random").Random(0))
        seqs = sorted(r["seq"] for r in recs)
        self.assertEqual(seqs, list(range(seqs[0], seqs[0] + len(seqs))))  # contiguous block


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w27_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w27(cls.out)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_current_protocol_and_split(self):
        s = self.summary
        self.assertEqual(s["current_protocol"]["windows"], 79)
        self.assertEqual(s["split"]["calib"], 41)
        self.assertEqual(s["split"]["holdout"], 38)

    def test_same_source_empty_aligned(self):
        self.assertLessEqual(self.summary["calib_holdout_empty_abs_delta"], 0.10)

    def test_parameterized_two_way_fidelity(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["parameterized_not_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])
        self.assertTrue(self.summary["fit_fidelity"]["pass"])
        self.assertTrue(self.summary["generalization_fidelity"]["pass"])

    def test_fault_density_aligned(self):
        m = self.summary["fault_density_aligned"]
        self.assertEqual(m["mode"], "per-write-step")
        # fake fault count == total write steps of non-empty canvas windows (per-step)
        fn = m["fake_n_faults"]
        self.assertGreater(fn, 0)
        # every per-window bucket is a window's write count; no "1" unless a 1-write window exists
        self.assertTrue(set(m["fake_per_window_hist"]).issubset({"1", "2", "3", "4", "5", "6", "7", "8", "9",
                                                                  "10", "11", "12", "13", "14", "15", "16", "17", "18"}))
        self.assertTrue(self.summary["s3_mechanism_unchanged_from_v68"])

    def test_coverage_emergent_not_fitted(self):
        s = self.summary
        c = s["prereg_checks"]
        expected = bool(s["fit_fidelity"]["pass"] and s["generalization_fidelity"]["pass"]
                        and s["gate_CB1_pass"] and c["grid_judgeable"] and c["failure_modes_aligned_6of6"])
        self.assertEqual(c["matches_prereg"], expected)
        # emergent S3 not identity-fitted to real
        self.assertFalse(abs(s["emergent_coverage"]["S3"]["1"] - s["real_coverage"]["S3"]) < 1e-9)

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
