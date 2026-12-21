#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W17-C regression/integrity tests for fixture **v6.2** (fail-closed align + n_writes 3-bin).

PINS
----
1. PREREG SHA matches frozen body + supersede v6.1 (old SHA).
2. Reuse W15 pooled (72) + same hash split (calib 41 / holdout 31).
3. ④ failure model: fake v6.2 derives the REAL fail-closed semantics 6/6
   (crash/write_interrupt/storage_window/silent_corruption=fail_closed;
   event_loss=honest_partial; total_loss=fail_closed_single; no fail_open).
4. Derivation invariant (red-first): a false-complete claim -> fail_open.
5. Generator: tools==n_writes, empty->0; nw_bucket scheme.
6. ① honest border case: tools/cost KS p>=0.05 (P3 PASS); gen-vs-holdout 3-bin
   TVD >0.10 (P2 FAIL, bootstrap noise) -> matches_prereg False; exact TVD kept.
7. Grid judgeable.

CLAIM CEILING: instrument/regression only (``product_conclusion=NOT_RUN``).
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import fixture_v6_2 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6.2_PREREG.md")
POOLED_OK = os.path.isfile(os.path.join(PROJECT_ROOT, F.POOLED_REL))


def _manual_recs(n=12):
    specs = [{"n_writes": 3, "per_write": 1300, "cost": 3900, "is_empty": False,
              "tools": 3, "bucket": "3+"} for _ in range(n)]
    return F.build_records(specs, "sid_t", wps=3)


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6.2-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6.2-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_v61(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("7994a5dde4b3a9cead8a14dc928c5d02cc412f8a55d1862c18d7138725091024", text)


class TestFailureModel(unittest.TestCase):
    def test_six_class_alignment(self):
        fm = F.fake_failure_modes(_manual_recs())
        for fc in ("crash", "write_interrupt", "storage_window", "silent_corruption",
                   "event_loss", "total_loss"):
            self.assertEqual(fm[fc]["mode"], F.REAL_MODES[fc], fc)
            self.assertTrue(fm[fc]["aligned"], fc)
            self.assertNotEqual(fm[fc]["mode"], "fail_open", fc)
        self.assertEqual(fm["event_loss"]["mode"], "honest_partial")
        self.assertEqual(fm["total_loss"]["mode"], "fail_closed_single")

    def test_derive_mode_fail_open_invariant(self):
        recs = [{"session": "s", "window": 1, "seq": 1, "persisted": True,
                 "verified": False, "emitted": True, "counted": False, "coverage": "complete"}]
        self.assertEqual(F.derive_mode(recs, "crash"), "fail_open")

    def test_apply_fault_marks_not_counted(self):
        recs = F._materialize(_manual_recs())
        seq = recs[len(recs) // 2]["seq"]
        out = F.apply_fault_failclosed(recs, "crash", seq)
        # faulted session's at/after-seq records are not verified/counted
        tgt = F._locate(recs, seq)
        for r in out:
            if r["session"] == tgt["session"] and r["seq"] >= seq:
                self.assertFalse(r["verified"])
                self.assertFalse(r["counted"])


class TestGenerator(unittest.TestCase):
    def test_tools_eq_nwrites_and_bucket(self):
        fit = F.fit_params([
            {"n_writes": 0, "logical_cost": 0, "per_write_logical": 0.0, "is_empty_window": True},
            {"n_writes": 6, "logical_cost": 7800, "per_write_logical": 1300.0, "is_empty_window": False},
            {"n_writes": 1, "logical_cost": 1300, "per_write_logical": 1300.0, "is_empty_window": False},
        ])
        specs = F.gen_window_specs(fit, 200, random.Random(2))
        self.assertTrue(all(s["tools"] == s["n_writes"] for s in specs))
        self.assertTrue(all(s["tools"] == 0 for s in specs if s["is_empty"]))
        for s in specs:
            self.assertEqual(s["bucket"], F.nw_bucket(s["n_writes"]))

    def test_nw_bucket(self):
        self.assertEqual(F.nw_bucket(0), "0")
        self.assertEqual(F.nw_bucket(1), "1-2")
        self.assertEqual(F.nw_bucket(2), "1-2")
        self.assertEqual(F.nw_bucket(3), "3+")
        self.assertEqual(F.nw_bucket(12), "3+")


@unittest.skipUnless(POOLED_OK, "W15 pooled_windows.jsonl not present")
class TestDistributionAndChecks(unittest.TestCase):
    def test_honest_border_outcome(self):
        pooled = F.load_pooled(PROJECT_ROOT)
        calib, hold = F.split_pool(pooled)
        self.assertEqual((len(calib), len(hold)), (41, 31))
        fit = F.fit_params(calib)
        gen = F.gen_window_specs(fit, F.N_DIST, random.Random(F.SEED))
        dist = F.dist_compare(gen, calib, hold)
        # 3-bin floor (calib vs holdout) is <=0.10; gen-vs-holdout bounded by noise
        self.assertLessEqual(dist["tvd_nwrite_3bin_calib_vs_holdout"], 0.10)
        self.assertGreaterEqual(dist["tools_ks_gen_vs_holdout"]["p"], 0.05)
        self.assertGreaterEqual(dist["cost_ks_gen_vs_holdout"]["p"], 0.05)
        # exact-category TVD still reported (real calib/holdout difference)
        self.assertGreater(dist["tvd_nwrite_exact"], 0.10)

        recs = F.build_records(F.gen_window_specs(fit, F.N_GRID, random.Random(F.SEED + 1)),
                               "sid_o", F.WPS)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        grid = F.eval_grid(tr, "v6.2", F.fault_seqs(recs))
        checks = F.prereg_checks(F.fake_failure_modes(recs), dist, grid)
        self.assertTrue(checks["P1_failure_modes_aligned_6of6"])
        self.assertTrue(checks["P3_distribution_pass"])
        self.assertTrue(checks["P4_grid_judgeable"])
        self.assertFalse(checks["F_d_failure_mode_still_fail"])
        # P2 (gen-vs-holdout 3-bin <=0.10) is a marginal miss -> honest matches False
        self.assertFalse(checks["P2_tvd_3bin_le_0_10"])
        self.assertFalse(checks["matches_prereg"])


class TestDistHelpers(unittest.TestCase):
    def test_ks_tvd(self):
        d0, p0 = F._ks_2samp([1, 2, 3], [1, 2, 3])
        self.assertEqual(d0, 0.0)
        self.assertGreaterEqual(p0, 0.99)
        self.assertAlmostEqual(F._tvd({"0": 1.0}, {"3+": 1.0}), 1.0, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
