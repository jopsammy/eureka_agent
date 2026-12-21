#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W15-A regression/integrity tests for the pooled real-calibrated fixture **v6**.

PINS
----
1. Pool from W11-W14: 72 windows (before/after dedupe 72/72, 0 dropped);
   34 empty (rejected-write) windows; arms S0/S2/S3.
2. Deterministic hash split (bucket<60) -> calib 41 / holdout 31 (>=15).
3. Fit uses calibration only (n=41, 21 empty, sufficient).
4. ``fixture_v6.PREREG_SHA256`` equals the frozen marker-body SHA256.
5. Generator: multi-window sessions (WPS), pure-logical single-write; empty
   spec -> no-success window.
6. KS/TVD helpers sane; grid judgeable (four-value PASS = 可判读).
7. Frozen prereg outcome is honest: P1/P2/P4 hold; P3 is a marginal TVD miss
   (TVD>0.25, KS p>=0.05) so matches_prereg is False (documented border case).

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

from bench.f38b import fixture_v6 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
                           "execution", "E3", "FIXTURE_V6_PREREG.md")
SOURCES_OK = any(os.path.isdir(os.path.join(PROJECT_ROOT, r)) for r in F.POOL_ROOTS)


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V6-BEGIN -->")[1]
                .split("<!-- FIXTURE-V6-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(), F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)

    def test_supersede_declaration(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn("caa9fcbe44b7b47c750cb49211349648f6d4beb68b876124091cc7e0a5dd98cb", text)
        self.assertIn("producer step-flush", text)


@unittest.skipUnless(SOURCES_OK, "W11-W14 sources not present")
class TestPool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool, cls.meta = F.load_pool(PROJECT_ROOT)
        cls.calib, cls.hold = F.split_pool(cls.pool)

    def test_dedupe_counts(self):
        self.assertEqual(self.meta["before_dedupe"], 72)
        self.assertEqual(self.meta["after_dedupe"], 72)
        self.assertEqual(self.meta["dropped"], 0)
        self.assertEqual(self.meta["dedupe_key"], "(arm, session, window)")

    def test_pool_shape(self):
        self.assertEqual(len(self.pool), 72)
        self.assertEqual(sum(1 for w in self.pool if w["is_empty_window"]), 34)
        arms = {a: sum(1 for w in self.pool if w["arm"] == a)
                for a in sorted(set(str(w["arm"]) for w in self.pool))}
        self.assertEqual(arms, {"S0": 21, "S2": 35, "S3": 16})

    def test_nonempty_checkpoints_eq_nwrites(self):
        for w in self.pool:
            if not w["is_empty_window"]:
                self.assertEqual(w["checkpoints"], w["n_writes"])
                self.assertGreater(w["logical_cost"], 0)

    def test_hash_split(self):
        for w in self.pool:
            b = F.hash_bucket(w)
            in_hold = (w in self.hold)
            self.assertEqual(in_hold, b >= F.SPLIT_CALIB_BUCKET)
        self.assertEqual(len(self.calib), 41)
        self.assertEqual(len(self.hold), 31)
        self.assertGreaterEqual(len(self.hold), 15)

    def test_fit_calibration_only(self):
        fit = F.fit_params(self.calib)
        self.assertEqual(fit["n_calib_windows"], 41)
        self.assertFalse(fit["calibration_insufficient"])
        self.assertEqual(fit["empty_calib"], 21)


class TestGenerator(unittest.TestCase):
    def test_multi_window_sessions(self):
        specs = [{"n_writes": 6, "per_write": 1300, "cost": 7800, "is_empty": False}] * 9
        recs = F.build_records(specs, "sid_t", wps=3)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertEqual(len(tr.windows), 9)
        sess = {}
        for w in tr.windows:
            sess[w.session_id] = sess.get(w.session_id, 0) + 1
        self.assertEqual(len(sess), 3)
        self.assertTrue(all(v == 3 for v in sess.values()))

    def test_empty_spec_no_success(self):
        specs = [{"n_writes": 0, "per_write": 0, "cost": 0, "is_empty": True}] + \
                [{"n_writes": 6, "per_write": 1300, "cost": 7800, "is_empty": False}] * 2
        recs = F.build_records(specs, "sid_t", wps=1)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertFalse(tr.windows[0].has_success_write())
        self.assertTrue(tr.windows[1].has_success_write())

    def test_determinism(self):
        fit = F.fit_params([
            {"n_writes": 0, "logical_cost": 0, "per_write_logical": 0.0, "is_empty_window": True},
            {"n_writes": 6, "logical_cost": 7800, "per_write_logical": 1300.0, "is_empty_window": False},
        ])
        a = F.gen_window_specs(fit, 40, random.Random(3))
        b = F.gen_window_specs(fit, 40, random.Random(3))
        self.assertEqual(a, b)


class TestGridJudgeable(unittest.TestCase):
    def test_grid_instrument_ok(self):
        specs = [{"n_writes": 6, "per_write": 1300, "cost": 7800, "is_empty": False},
                 {"n_writes": 0, "per_write": 0, "cost": 0, "is_empty": True},
                 {"n_writes": 2, "per_write": 1300, "cost": 2600, "is_empty": False}] * 8
        recs = F.build_records(specs, "sid_g", wps=3)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        fs = F.fault_seqs(recs, 7)
        self.assertGreaterEqual(len(fs), 1)
        rep = F.eval_grid(tr, "v6", fs)
        self.assertTrue(rep["instrument_selfcheck"]["instrument_ok"])
        self.assertTrue(all(c["status"] == "PASS" for c in rep["cells"]))


class TestDistHelpers(unittest.TestCase):
    def test_ks(self):
        d0, p0 = F._ks_2samp([1, 2, 3], [1, 2, 3])
        self.assertEqual(d0, 0.0)
        self.assertGreaterEqual(p0, 0.99)

    def test_tvd(self):
        self.assertAlmostEqual(F._tvd({0: 1.0}, {1: 1.0}), 1.0, places=6)
        self.assertEqual(F._tvd({0: 1.0}, {0: 1.0}), 0.0)


@unittest.skipUnless(SOURCES_OK, "W11-W14 sources not present")
class TestFrozenOutcome(unittest.TestCase):
    def test_honest_border_case(self):
        pool, _ = F.load_pool(PROJECT_ROOT)
        calib, hold = F.split_pool(pool)
        fit = F.fit_params(calib)
        specs = F.gen_window_specs(fit, F.N_DIST, random.Random(F.SEED))
        dist = F.dist_compare(specs, calib, hold)
        specs_grid = F.gen_window_specs(fit, F.N_GRID, random.Random(F.SEED + 1))
        recs = F.build_records(specs_grid, "sid_o", F.WPS)
        tr = F.trace_loader.load_trace_lines([json.dumps(r, ensure_ascii=False) for r in recs])
        grid = F.eval_grid(tr, "v6", F.fault_seqs(recs))
        checks = F.prereg_checks(calib, hold, dist, grid, fit["calibration_insufficient"])
        self.assertTrue(checks["P1_holdout_ge15"])
        self.assertTrue(checks["P2_calibration_sufficient"])
        self.assertTrue(checks["P4_grid_judgeable"])
        # KS passes; TVD is the marginal miss (documented border case)
        self.assertGreaterEqual(checks["P3_values"]["ks_p"], 0.05)
        self.assertAlmostEqual(checks["P3_values"]["tvd_nwrite"], 0.252097, places=5)
        self.assertFalse(checks["F_d_holdout_mismatch"])
        self.assertFalse(checks["matches_prereg"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
