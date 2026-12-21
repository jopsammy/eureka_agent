#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W42 tests for S2@k3 short-window emit fix + fixture **v6.12**.

PINS
----
1. FIXTURE_V6.12 body SHA match; supersedes v6.11 (8aabfb24...); SPLIT_V8 SHA.
2. S2@k3 v6.12 rule: every non-empty window emits >=1 point; n=2 emits a FIRST-step point;
   n=4 emits {ord 1, ord 3} (max(1,ceil(n/3)) at equal-chunk centres).
3. Current-protocol 79 / calib 41 / holdout 38; empty aligned; parameterized; two-way fidelity PASS.
4. Regression: S2 dense (0.8923) and S3 (0.6878) UNCHANGED from v6.11; fault per-write-step unchanged.
5. Coverage emergent; matches_prereg honest conjunction.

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
from bench.f38b import fixture_v6_12 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")

V611_S2_D1 = 0.8922651933701657
V611_S3_D1 = 0.6878453038674033


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_v612_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.12_PREREG.md", "<!-- FIXTURE-V6.12-BEGIN -->", "<!-- FIXTURE-V6.12-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v611(self):
        text = open(os.path.join(E3, "FIXTURE_V6.12_PREREG.md"), encoding="utf-8").read()
        self.assertIn("8aabfb24904c2ce3105bcab14e2ee3bd2eb945164a7944eac3ea901a41e55018", text)

    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)


class TestEmitRule(unittest.TestCase):
    def test_every_nonempty_window_emits_at_least_one(self):
        for n in range(1, 11):
            canvas = [{"sid": "s", "wi": 1, "seqs": list(range(1, n + 1)), "n_writes": n}]
            self.assertGreaterEqual(len(F.s2_k3_checkpoints_v612(canvas)), 1, "n=%d emitted 0" % n)

    def test_short_windows_first_step(self):
        c1 = [{"sid": "s", "wi": 1, "seqs": [10], "n_writes": 1}]
        self.assertEqual([r["seq"] for r in F.s2_k3_checkpoints_v612(c1)], [10])
        c2 = [{"sid": "s", "wi": 1, "seqs": [10, 11], "n_writes": 2}]
        self.assertEqual([r["seq"] for r in F.s2_k3_checkpoints_v612(c2)], [10])  # first step

    def test_n4_two_points_incl_first(self):
        c4 = [{"sid": "s", "wi": 1, "seqs": [1, 2, 3, 4], "n_writes": 4}]
        self.assertEqual([r["seq"] for r in F.s2_k3_checkpoints_v612(c4)], [1, 3])


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w42_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w42(cls.out)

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

    def test_no_zero_emit_windows(self):
        # the whole point: short windows now emit >=1 (no emit-zero windows on gen canvas)
        self.assertEqual(self.summary["s2k3_emit_rule"]["n_windows_emit_zero"], 0)
        self.assertEqual(self.summary["s2k3_emit_rule"]["n_windows_emitting"],
                         self.summary["s2k3_emit_rule"]["n_nonempty_windows"])

    def test_s2_s3_unchanged_regression(self):
        em = self.summary["emergent_coverage"]
        self.assertAlmostEqual(em["S2"]["1"], V611_S2_D1, places=6)
        self.assertAlmostEqual(em["S3"]["1"], V611_S3_D1, places=6)
        self.assertEqual(self.summary["prereg_checks"]["fault_density_mode"], "per-write-step (v6.9 unchanged)")
        self.assertTrue(self.summary["prereg_checks"]["s3_mechanism_unchanged_from_v68"])
        self.assertEqual(F68.CALIB_S3_CP_DIST, {1: 1, 2: 1, 3: 3, 4: 2})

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
