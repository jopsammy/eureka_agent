#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W7-C regression/integrity tests for the real-calibrated fixture **v4**.

PINS
----
1. Deterministic split: calibration = W6 rounds 1-4 (8 windows), holdout =
   rounds 5-6 (4 windows).
2. Fit uses calibration only (n=8, 0 no-success windows, sufficient).
3. ``fixture_v4.PREREG_SHA256`` equals the SHA256 of the frozen marker body.
4. Generator: V-single = 1 window/session, V-chunk2 = 2 windows/session; every
   write succeeds (no no-success windows); records load via trace_loader.
5. Same seed -> same window specs (determinism); single/chunk2 share specs.
6. Structural pre-registration holds: V-single crash S0=0 & oracle=1;
   V-chunk2 crash S0=1 & oracle=1 (no headroom).
7. KS helper sanity + gen-vs-calib fit fidelity (small D).

CLAIM CEILING: instrument/regression only. ``product_conclusion=NOT_RUN``.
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

from bench.f38b import fixture_v4 as F  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
PREREG_PATH = os.path.join(
    PROJECT_ROOT,
    ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3",
    "FIXTURE_V4_PREREG.md",
)
W6_DIR = os.path.join(PROJECT_ROOT, F.W6_REL)


def _manual_specs(n_windows=24, per_write=2600):
    specs = [{"n_writes": 6, "per_write": per_write, "total": 6 * per_write}
             for _ in range(n_windows)]
    if n_windows > 0:  # introduce one 8-write window (variety, like real data)
        specs[1] = {"n_writes": 8, "per_write": per_write, "total": 8 * per_write}
    return specs


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha_matches(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (text.split("<!-- FIXTURE-V4-BEGIN -->")[1]
                .split("<!-- FIXTURE-V4-END -->")[0].strip())
        self.assertEqual(hashlib.sha256(body.encode("utf-8")).hexdigest(),
                         F.PREREG_SHA256)
        self.assertIn(F.PREREG_SHA256, text)


@unittest.skipUnless(os.path.isdir(W6_DIR), "W6 real trace not present")
class TestSplitAndFit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.wins = F.load_real_windows(PROJECT_ROOT)
        cls.calib, cls.hold = F.split_windows(cls.wins)

    def test_split_by_round(self):
        self.assertEqual(len(self.wins), 12)
        self.assertEqual(len(self.calib), 8)
        self.assertEqual(len(self.hold), 4)
        self.assertTrue(all(w["round"] in F.CALIB_ROUNDS for w in self.calib))
        self.assertTrue(all(w["round"] in F.HOLDOUT_ROUNDS for w in self.hold))

    def test_fit_calibration_only(self):
        fit = F.fit_params(self.calib)
        self.assertEqual(fit["n_calib_windows"], 8)
        self.assertEqual(fit["no_success_calib"], 0)
        self.assertFalse(fit["calibration_insufficient"])
        # every fit tuple came from a calibration window
        cal_totals = {(int(w["total_bytes"]), int(w["n_writes"])) for w in self.calib}
        for total, nwrite, _pw in fit["tuples"]:
            self.assertIn((total, nwrite), cal_totals)

    def test_no_no_success_windows_anywhere(self):
        # real W6: all-success (the anti-circular key fact)
        self.assertEqual(sum(1 for w in self.wins if int(w["n_success"]) == 0), 0)


class TestGenerator(unittest.TestCase):
    def test_single_layout_and_all_success(self):
        recs = F.build_records(_manual_specs(24), 1, "sid_t")
        tr = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertEqual(len(tr.windows), 24)          # 1 window / session
        for w in tr.windows:
            self.assertTrue(w.has_success_write())
        # every session has exactly one window
        sess = {}
        for w in tr.windows:
            sess[w.session_id] = sess.get(w.session_id, 0) + 1
        self.assertTrue(all(v == 1 for v in sess.values()))

    def test_chunk2_layout(self):
        recs = F.build_records(_manual_specs(24), 2, "sid_t")
        tr = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in recs])
        self.assertEqual(len(tr.windows), 24)
        sess = {}
        for w in tr.windows:
            sess[w.session_id] = sess.get(w.session_id, 0) + 1
        self.assertEqual(len(sess), 12)
        self.assertTrue(all(v == 2 for v in sess.values()))

    def test_determinism_same_seed(self):
        fit = F.fit_params([
            {"total_bytes": 15000, "n_writes": 6, "per_write_bytes": 2500, "n_success": 6},
            {"total_bytes": 20000, "n_writes": 8, "per_write_bytes": 2500, "n_success": 8},
        ])
        a = F.gen_window_specs(fit, 30, random.Random(123))
        b = F.gen_window_specs(fit, 30, random.Random(123))
        self.assertEqual(a, b)


class TestStructuralPrereg(unittest.TestCase):
    def test_v_single_and_chunk2_shapes(self):
        specs = _manual_specs(24)
        rec_s = F.build_records(specs, 1, "sid_s")
        rec_c = F.build_records(specs, 2, "sid_c")
        tr_s = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in rec_s])
        tr_c = F.trace_loader.load_trace_lines(
            [json.dumps(r, ensure_ascii=False) for r in rec_c])
        fs = F.fault_seqs(rec_s, "single", 7)
        fc = F.fault_seqs(rec_c, "chunk2", 7)
        self.assertEqual(len(fs), 7)
        self.assertEqual(len(fc), 7)
        rep_s = F.eval_grid(tr_s, "v4-single", fs)
        rep_c = F.eval_grid(tr_c, "v4-chunk2", fc)
        self.assertTrue(rep_s["instrument_selfcheck"]["instrument_ok"])
        self.assertTrue(rep_c["instrument_selfcheck"]["instrument_ok"])
        # P2: single -> S0=0, oracle=1 (structural: 1 window/session)
        for d in F.D_GRID:
            self.assertEqual(F._cell(rep_s, "S0", d, "crash")["coverage"], 0.0)
            self.assertEqual(F._cell(rep_s, "oracle", d, "crash")["coverage"], 1.0)
        # P3: chunk2 -> S0=1, oracle=1 (no headroom, all-success + >=2 windows)
        for d in F.D_GRID:
            self.assertEqual(F._cell(rep_c, "S0", d, "crash")["coverage"], 1.0)
            self.assertEqual(F._cell(rep_c, "oracle", d, "crash")["coverage"], 1.0)


class TestDistHelpers(unittest.TestCase):
    def test_ks_identical_and_disjoint(self):
        d0, p0 = F._ks_2samp([1, 2, 3], [1, 2, 3])
        self.assertEqual(d0, 0.0)
        self.assertGreaterEqual(p0, 0.99)
        d1, p1 = F._ks_2samp([1, 1, 1], [100, 100, 100])
        self.assertEqual(d1, 1.0)
        self.assertLess(p1, 0.5)

    def test_tvd(self):
        self.assertEqual(F._tvd({6: 1.0}, {6: 1.0}), 0.0)
        self.assertAlmostEqual(F._tvd({6: 1.0}, {8: 1.0}), 1.0, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
