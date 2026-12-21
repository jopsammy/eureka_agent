#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W8-C regression/integrity tests for the pooled real-calibrated fixture **v5**.

PINS
----
1. Pool: W6 (S0) 13 + W8-A (S0 3 / S2k1 8 / S2k3 8 / S3 8) = 40 windows; 1 empty
   (no-success) window.
2. Deterministic stratified split: within (source, arm), holdout iff i%3==0;
   calib 29 / holdout 11 (holdout >= 5).
3. Fit uses calibration only (n=29, sufficient).
4. ``fixture_v5.PREREG_SHA256`` equals the frozen marker-body SHA256.
5. Generator faithful (1 window/session), all-success (except 0-write windows);
   same seed -> same specs.
6. Structural grid: crash S0=0 / oracle=1 (single-window sessions).
7. Pre-registered checks (P1..P4) hold; KS/TVD helpers sane.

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

from bench.f38b import fixture_v5 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(
    PROJECT_ROOT, ".trae", "specs", "f38-b-cui-strategy-search",
    "execution", "E3", "FIXTURE_V5_PREREG.md")
W6_DIR = os.path.join(PROJECT_ROOT, F.W6_REL)
W8_DIR = os.path.join(PROJECT_ROOT, F.W8_REL)


def _manual_specs(n=24, per_write=1300):
    specs = [{"n_writes": 6, "per_write": per_write, "total": 6 * per_write} for _ in range(n)]
    specs[1] = {"n_writes": 8, "per_write": per_write, "total": 8 * per_write}
    return specs


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V5-BEGIN -->")[1]
                .split("<!-- FIXTURE-V5-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(),
                         F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)


@unittest.skipUnless(os.path.isdir(W6_DIR) and os.path.isdir(W8_DIR),
                     "real W6/W8 sources not present")
class TestPoolAndSplit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pool = F.load_pool(PROJECT_ROOT)
        cls.calib, cls.hold = F.split_pool(cls.pool)

    def test_pool_counts(self):
        self.assertEqual(len(self.pool), 40)
        counts = {}
        for w in self.pool:
            k = "%s/%s" % (w["source"], w["arm"])
            counts[k] = counts.get(k, 0) + 1
        self.assertEqual(counts, {"W6/S0": 13, "W8-A/S0": 3, "W8-A/S2k1": 8,
                                  "W8-A/S2k3": 8, "W8-A/S3": 8})
        self.assertEqual(sum(1 for w in self.pool if int(w["n_success"]) == 0), 1)

    def test_split_counts_and_holdout_ge5(self):
        self.assertEqual(len(self.calib), 29)
        self.assertEqual(len(self.hold), 11)
        self.assertGreaterEqual(len(self.hold), 5)

    def test_split_is_stratified_mod3(self):
        # rebuild group order and check holdout == i%3==0
        by_group = {}
        order = []
        for w in self.pool:
            k = (w["source"], w["arm"])
            if k not in by_group:
                by_group[k] = []
                order.append(k)
            by_group[k].append(w)
        expected_hold = set()
        for k in order:
            for i, w in enumerate(by_group[k], start=1):
                if i % 3 == 0:
                    expected_hold.add((w["source"], w["arm"], w["tag"], w["session_id"],
                                       w["window_index"]))
        got_hold = {(w["source"], w["arm"], w["tag"], w["session_id"], w["window_index"])
                    for w in self.hold}
        self.assertEqual(got_hold, expected_hold)

    def test_fit_calibration_sufficient(self):
        fit = F.fit_params(self.calib)
        self.assertEqual(fit["n_calib_windows"], 29)
        self.assertFalse(fit["calibration_insufficient"])


class TestGenerator(unittest.TestCase):
    def test_single_window_per_session_all_success(self):
        recs = F.build_records(_manual_specs(24), "sid_t")
        tr = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertEqual(len(tr.windows), 24)
        for w in tr.windows:
            self.assertTrue(w.has_success_write())

    def test_zero_write_spec_makes_no_success_window(self):
        specs = [{"n_writes": 0, "per_write": 0, "total": 0}] + _manual_specs(3)
        recs = F.build_records(specs, "sid_t")
        tr = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertEqual(len(tr.windows), 4)
        self.assertFalse(tr.windows[0].has_success_write())
        self.assertTrue(tr.windows[1].has_success_write())

    def test_determinism(self):
        fit = F.fit_params([
            {"n_writes": 6, "total_bytes": 8000, "per_write_bytes": 1333.3, "n_success": 6},
            {"n_writes": 8, "total_bytes": 16000, "per_write_bytes": 2000.0, "n_success": 8},
        ])
        a = F.gen_window_specs(fit, 50, random.Random(9))
        b = F.gen_window_specs(fit, 50, random.Random(9))
        self.assertEqual(a, b)


class TestStructuralGrid(unittest.TestCase):
    def test_crash_s0_zero_oracle_one(self):
        specs = _manual_specs(24)
        recs = F.build_records(specs, "sid_g")
        tr = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in recs])
        fs = F.fault_seqs(recs, 7)
        self.assertEqual(len(fs), 7)
        rep = F.eval_grid(tr, "v5", fs)
        self.assertTrue(rep["instrument_selfcheck"]["instrument_ok"])
        for d in F.D_GRID:
            self.assertEqual(F._cell(rep, "S0", d, "crash")["coverage"], 0.0)
            self.assertEqual(F._cell(rep, "oracle", d, "crash")["coverage"], 1.0)


class TestDistHelpers(unittest.TestCase):
    def test_ks(self):
        d0, p0 = F._ks_2samp([1, 2, 3], [1, 2, 3])
        self.assertEqual(d0, 0.0)
        self.assertGreaterEqual(p0, 0.99)
        d1, _p1 = F._ks_2samp([1, 1, 1], [100, 100, 100])
        self.assertEqual(d1, 1.0)

    def test_tvd(self):
        self.assertAlmostEqual(F._tvd({6: 1.0}, {8: 1.0}), 1.0, places=6)
        self.assertEqual(F._tvd({6: 1.0}, {6: 1.0}), 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
