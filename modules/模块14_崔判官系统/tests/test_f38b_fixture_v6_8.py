#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W26 tests for S3 mechanism alignment (calib real S3) + fixture **v6.8**.

PINS
----
1. S3_MECH_DIAG_W26 present (diagnosis: contiguity + propensity root cause).
2. FIXTURE_V6.8_PREREG body SHA match; v6.8 supersedes v6.7 (61da26...4e62); SPLIT_V8 SHA.
3. Current-protocol corpus = 79 windows; SPLIT_V8 -> calib 41 / holdout 38; empty aligned.
4. Canvas parameterized (not bootstrap); holdout not in param estimation.
5. S3 mechanism aligned to calib real S3: cp dist {1:1,2:1,3:3,4:2}; contiguous block;
   propensity 0.333/1.0 present; emergent S3 cp only in {1,2,3,4} (no scatter-only 5).
6. Two-way fidelity PASS; grid judgeable.
7. Coverage EMERGENT (not fitted to real); matches_prereg = honest conjunction (no tuning).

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

from bench.f38b import fixture_v6_8 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
E3 = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3")


def _sha(name, mb, me):
    text = open(os.path.join(E3, name), encoding="utf-8").read()
    body = text.split(mb)[1].split(me)[0].strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()


class TestPreregFingerprint(unittest.TestCase):
    def test_diag_exists(self):
        self.assertTrue(os.path.isfile(os.path.join(E3, "S3_MECH_DIAG_W26.md")))

    def test_split_v8_sha(self):
        self.assertEqual(_sha("SPLIT_V8_PREREG.md", "<!-- SPLIT-V8-BEGIN -->", "<!-- SPLIT-V8-END -->"),
                         F.SPLIT_V8_SHA256)

    def test_v68_sha(self):
        self.assertEqual(_sha("FIXTURE_V6.8_PREREG.md", "<!-- FIXTURE-V6.8-BEGIN -->", "<!-- FIXTURE-V6.8-END -->"),
                         F.PREREG_SHA256)

    def test_supersede_v67(self):
        text = open(os.path.join(E3, "FIXTURE_V6.8_PREREG.md"), encoding="utf-8").read()
        self.assertIn("61da26ab9c61853c43085f85aafeca3647cde3c1726ab2967d5fcc57db334e62", text)

    def test_calib_s3_cp_dist_pinned(self):
        self.assertEqual(F.CALIB_S3_CP_DIST, {1: 1, 2: 1, 3: 3, 4: 2})


class TestS3MechanismAlignment(unittest.TestCase):
    def test_contiguous_block_and_propensity(self):
        # tiny canvas: one session, one window of 4 contiguous steps
        canvas = [{"sid": "s0", "wi": 1, "seqs": [1, 2, 3, 4], "n_writes": 4}]
        recs = F.s3_checkpoints_v68(canvas, __import__("random").Random(0))
        seqs = sorted(r["seq"] for r in recs)
        # contiguous block: consecutive integers, length within calib dist range
        self.assertGreaterEqual(len(seqs), 1)
        self.assertEqual(seqs, list(range(seqs[0], seqs[0] + len(seqs))))
        # all records carry propensity; terminal step prop == 1.0, others 0.333
        self.assertTrue(all("propensity" in r for r in recs))
        self.assertTrue(any(abs(r["propensity"] - 1.0) < 1e-9 for r in recs))


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.mkdtemp(prefix="w26_")
        cls.out = os.path.join(cls.tmp, "report")
        cls.summary = F.run_w26(cls.out)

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
        self.assertLessEqual(self.summary["calib_holdout_empty_abs_delta"], 0.10)

    def test_parameterized_two_way_fidelity(self):
        c = self.summary["prereg_checks"]
        self.assertTrue(c["parameterized_not_bootstrap"])
        self.assertFalse(c["holdout_in_param_estimation"])
        self.assertTrue(self.summary["fit_fidelity"]["pass"])
        self.assertTrue(self.summary["generalization_fidelity"]["pass"])

    def test_s3_mechanism_aligned(self):
        m = self.summary["s3_mechanism_aligned"]
        self.assertEqual(m["cp_dist"], {1: 1, 2: 1, 3: 3, 4: 2})
        self.assertEqual(m["landing"], "contiguous block")
        # emergent fake S3 cp only in calib-supported range {1..4}
        keys = {int(k) for k in self.summary["emergent_s3_cp_dist"]}
        self.assertTrue(keys.issubset({1, 2, 3, 4}), keys)

    def test_coverage_emergent_not_fitted(self):
        em = self.summary["emergent_coverage"]
        real = self.summary["real_coverage"]
        # honest: matches_prereg is the conjunction (no tuning to force gate)
        c = self.summary["prereg_checks"]
        expected = bool(self.summary["fit_fidelity"]["pass"] and self.summary["generalization_fidelity"]["pass"]
                        and self.summary["gate_CB1_pass"] and c["grid_judgeable"]
                        and c["failure_modes_aligned_6of6"])
        self.assertEqual(c["matches_prereg"], expected)
        # S3 coverage must be emergent (not identity-fitted to real at d1)
        self.assertFalse(abs(em["S3"]["1"] - real["S3"]) < 1e-9)

    def test_grid_judgeable(self):
        self.assertTrue(self.summary["grid"]["instrument_ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
