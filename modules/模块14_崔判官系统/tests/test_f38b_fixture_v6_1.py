#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W16-B1 regression/integrity tests for fixture **v6.1** (empty-window recalibration).

PINS
----
1. PREREG SHA matches frozen marker body + supersede declaration (v6 old SHA).
2. Reuse W15 pooled (72) + v6 hash split -> calib 41 / holdout 31.
3. Generator: tools == n_writes for all specs; empty -> tools=0; empty ratio from
   calib bootstrap.
4. Trace builder: non-empty windows only, close on the LAST write (no extra close
   tool event) => trace tool-events/window == n_writes (matches real).
5. ① distribution fix: tools KS D(after) < D(before=v6) and tools KS p>=0.05.
6. prereg_checks P1..P4 hold; matches_prereg True; grid judgeable.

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

from bench.f38b import fixture_v6_1 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6.1_PREREG.md")
POOLED_OK = os.path.isfile(os.path.join(PROJECT_ROOT, F.POOLED_REL))


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6.1-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6.1-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_v6(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("715aca45bb9e0253bcdf686f7d89dc0f3c62fb83ab5a98e49986ae880f7e765d", text)


@unittest.skipUnless(POOLED_OK, "W15 pooled_windows.jsonl not present")
class TestSplitAndFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pooled = F.load_pooled(PROJECT_ROOT)
        cls.calib, cls.hold = F.split_pool(cls.pooled)

    def test_pooled_and_split(self):
        self.assertEqual(len(self.pooled), 72)
        self.assertEqual(len(self.calib), 41)
        self.assertEqual(len(self.hold), 31)
        self.assertEqual(sum(1 for w in self.pooled if w["is_empty_window"]), 34)
        # real tools == n_writes (all windows incl empty)
        self.assertTrue(all(int(w["tools"]) == int(w["n_writes"]) for w in self.pooled))

    def test_fit_sufficient(self):
        fit = F.fit_params(self.calib)
        self.assertEqual(fit["n_calib_windows"], 41)
        self.assertFalse(fit["calibration_insufficient"])


class TestGenerator(unittest.TestCase):
    def test_tools_eq_nwrites_and_empty_zero(self):
        fit = F.fit_params([
            {"n_writes": 0, "logical_cost": 0, "per_write_logical": 0.0, "is_empty_window": True},
            {"n_writes": 6, "logical_cost": 7800, "per_write_logical": 1300.0, "is_empty_window": False},
            {"n_writes": 2, "logical_cost": 2600, "per_write_logical": 1300.0, "is_empty_window": False},
        ])
        specs = F.gen_window_specs(fit, 300, random.Random(1))
        self.assertTrue(all(s["tools"] == s["n_writes"] for s in specs))
        self.assertTrue(all(s["tools"] == 0 for s in specs if s["is_empty"]))

    def test_trace_tools_eq_nwrites(self):
        specs = [{"n_writes": 6, "per_write": 1300, "cost": 7800, "is_empty": False, "tools": 6},
                 {"n_writes": 0, "per_write": 0, "cost": 0, "is_empty": True, "tools": 0},
                 {"n_writes": 3, "per_write": 1300, "cost": 3900, "is_empty": False, "tools": 3},
                 {"n_writes": 2, "per_write": 1300, "cost": 2600, "is_empty": False, "tools": 2}] * 6
        recs = F.build_records(specs, "sid_t", wps=3)
        # no 'other' close records
        self.assertTrue(all(r["tool"]["kind"] == "write" for r in recs))
        self.assertTrue(all(r["step"]["tool_name"] == "write" for r in recs))
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        # every trace window has tool-events == writes; empty windows absent
        for w in tr.windows:
            self.assertTrue(w.has_success_write())
        # count steps per window == number of write records (no +1 close)
        self.assertEqual(tr.step_count, len(recs))

    def test_determinism(self):
        fit = F.fit_params([
            {"n_writes": 0, "logical_cost": 0, "per_write_logical": 0.0, "is_empty_window": True},
            {"n_writes": 6, "logical_cost": 7800, "per_write_logical": 1300.0, "is_empty_window": False},
        ])
        a = F.gen_window_specs(fit, 50, random.Random(7))
        b = F.gen_window_specs(fit, 50, random.Random(7))
        self.assertEqual(a, b)


@unittest.skipUnless(POOLED_OK, "W15 pooled_windows.jsonl not present")
class TestDistributionFix(unittest.TestCase):
    def test_tools_ks_improves_and_passes(self):
        pooled = F.load_pooled(PROJECT_ROOT)
        calib, hold = F.split_pool(pooled)
        fit = F.fit_params(calib)
        gen = F.gen_window_specs(fit, F.N_DIST, random.Random(F.SEED))
        dist = F.dist_compare(gen, calib, hold, pooled)
        before = dist["tools_ks_before_v6"]
        after = dist["tools_ks_after_v61"]
        self.assertGreater(before["D"], 0.30)        # v6 bug ~0.42
        self.assertLess(after["D"], 0.25)            # v6.1 fixed ~0.14
        self.assertLess(after["D"], before["D"])     # improved
        self.assertGreaterEqual(after["p"], 0.05)    # ① tools KS passes
        self.assertGreaterEqual(dist["cost_ks_gen_vs_holdout"]["p"], 0.05)  # cost passes

    def test_prereg_checks(self):
        pooled = F.load_pooled(PROJECT_ROOT)
        calib, hold = F.split_pool(pooled)
        fit = F.fit_params(calib)
        gen = F.gen_window_specs(fit, F.N_DIST, random.Random(F.SEED))
        dist = F.dist_compare(gen, calib, hold, pooled)
        specs_grid = F.gen_window_specs(fit, F.N_GRID, random.Random(F.SEED + 1))
        recs = F.build_records(specs_grid, "sid_o", F.WPS)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        grid = F.eval_grid(tr, "v6.1", F.fault_seqs(recs))
        checks = F.prereg_checks(gen, dist, grid)
        self.assertTrue(checks["P1_empty_tools_zero"])
        self.assertTrue(checks["P2_tools_eq_nwrites"])
        self.assertTrue(checks["P3_empty_ratio_aligned"])
        self.assertTrue(checks["P4_distribution_pass"])
        self.assertFalse(checks["F_b_no_improvement"])
        self.assertFalse(checks["F_c_distribution_still_fail"])
        self.assertTrue(checks["matches_prereg"])


class TestDistHelpers(unittest.TestCase):
    def test_ks(self):
        d0, p0 = F._ks_2samp([1, 2, 3], [1, 2, 3])
        self.assertEqual(d0, 0.0)
        self.assertGreaterEqual(p0, 0.99)
        d1, _ = F._ks_2samp([0, 0, 0], [9, 9, 9])
        self.assertEqual(d1, 1.0)

    def test_tvd(self):
        self.assertAlmostEqual(F._tvd({0: 1.0}, {1: 1.0}), 1.0, places=6)
        self.assertEqual(F._tvd({0: 1.0}, {0: 1.0}), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
