#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W5-B regression/integrity tests for the pre-registered fixture **v3**.

WHAT THIS PINS
--------------
1. The v3 generator matches the **frozen** layout byte-for-byte (5 windows per
   session x 4 steps = 40 steps, seq 1..40 monotonic, the exact success phases,
   the exact no-success-window set, the exact frozen ``INJECT_SEQS_V3``).
2. ``fixture_v3.PREREG_SHA256`` equals the SHA256 recomputed from
   ``execution/E3/FIXTURE_V3_PREREG.md`` frozen marker body (strip / UTF-8), so
   the pre-registration cannot silently drift from the generator.
3. The shared metric engine reproduces the *known* W3 / W4 numbers (S0 crash d=1
   = 0.7143 / 0.2857), proving the three-fixture comparison uses one honest code
   path.
4. The v3 evaluation satisfies the pre-registered P1/P2/P3 (crash d=1 S0<oracle
   with bootstrap CI lower >0; crash d>=2 S0<1).

CLAIM CEILING: synthetic screening only (``product_conclusion=NOT_RUN``,
``is_g3_evidence=false``). These are instrument/regression tests, **not** G3
evidence and **not** a product verdict.
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import fixture_v3, trace_loader  # noqa: E402

PROJECT_ROOT = os.path.abspath(os.path.join(MODULE_ROOT, "..", ".."))
_ARCHIVE_PREREG_PATH = os.path.join(
    PROJECT_ROOT,
    "archive", "epoch-1-trae", "specs",
    "f38-b-cui-strategy-search", "execution", "E3",
    "FIXTURE_V3_PREREG.md",
)
_LEGACY_PREREG_PATH = os.path.join(
    PROJECT_ROOT,
    ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E3",
    "FIXTURE_V3_PREREG.md",
)
PREREG_PATH = (
    _ARCHIVE_PREREG_PATH if os.path.isfile(_ARCHIVE_PREREG_PATH)
    else _LEGACY_PREREG_PATH
)
HIST_W3 = os.path.join(
    PROJECT_ROOT, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b",
    "f38b_w3_smoke_20261124T142500Z", "report", "fixture_trace.jsonl",
)
HIST_W4 = os.path.join(
    PROJECT_ROOT, "modules", "模块14_崔判官系统", "tests", "fixtures", "f38b",
    "f38b_w4_smoke_20261124T142955Z", "report", "fixture_trace.jsonl",
)


def _trace_from_records(records):
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    return trace_loader.load_trace_lines(lines)


def _window_success_map(trace):
    out = {}
    for w in trace.windows:
        succ = [s.seq for s in w.ordered_steps()
                if s.tool_kind == "write" and s.tool_reversible is True]
        out[(w.session_id, w.window_index)] = succ
    return out


class TestFixtureV3Layout(unittest.TestCase):
    def setUp(self):
        self.trace = _trace_from_records(fixture_v3.build_fixture_v3_records())

    def test_rows_and_seq_monotonic(self):
        self.assertEqual(self.trace.rows_loaded, 40)
        seqs = [s.seq for _, s in self.trace.flattened_steps()]
        self.assertEqual(seqs, list(range(1, 41)))

    def test_ten_windows_two_sessions_five_each(self):
        self.assertEqual(len(self.trace.windows), 10)
        a = [w for w in self.trace.windows if w.session_id == "sid_fixtureV3A"]
        b = [w for w in self.trace.windows if w.session_id == "sid_fixtureV3B"]
        self.assertEqual(len(a), 5)
        self.assertEqual(len(b), 5)

    def test_success_phases_match_frozen(self):
        # A: w1@2, w2 none, w3@3, w4 none, w5@1 ; B: w1@1, w2 none, w3@2, w4@3, w5 none
        succ = _window_success_map(self.trace)
        self.assertEqual(succ[("sid_fixtureV3A", 1)], [2])
        self.assertEqual(succ[("sid_fixtureV3A", 2)], [])
        self.assertEqual(succ[("sid_fixtureV3A", 3)], [11])
        self.assertEqual(succ[("sid_fixtureV3A", 4)], [])
        self.assertEqual(succ[("sid_fixtureV3A", 5)], [17])
        self.assertEqual(succ[("sid_fixtureV3B", 1)], [21])
        self.assertEqual(succ[("sid_fixtureV3B", 2)], [])
        self.assertEqual(succ[("sid_fixtureV3B", 3)], [30])
        self.assertEqual(succ[("sid_fixtureV3B", 4)], [35])
        self.assertEqual(succ[("sid_fixtureV3B", 5)], [])

    def test_four_no_success_windows(self):
        succ = _window_success_map(self.trace)
        none_windows = {k for k, v in succ.items() if not v}
        self.assertEqual(
            none_windows,
            {("sid_fixtureV3A", 2), ("sid_fixtureV3A", 4),
             ("sid_fixtureV3B", 2), ("sid_fixtureV3B", 5)},
        )

    def test_frozen_window_layout_constant(self):
        succ = _window_success_map(self.trace)
        for sid, wi, phase in fixture_v3.WINDOW_LAYOUT_V3:
            seqs = succ[(sid, wi)]
            if phase is None:
                self.assertEqual(seqs, [], "expected no success write")
                continue
            self.assertEqual(len(seqs), 1, "exactly one success write expected")
            w = next(w for w in self.trace.windows
                     if w.session_id == sid and w.window_index == wi)
            ordered = w.ordered_steps()
            pos = ordered.index(next(s for s in ordered if s.seq == seqs[0])) + 1
            self.assertEqual(pos, phase)

    def test_inject_seqs_exact_and_frozen(self):
        seqs = {s.seq for _, s in self.trace.flattened_steps()}
        self.assertEqual(fixture_v3.INJECT_SEQS_V3, (3, 5, 9, 17, 23, 29, 33))
        for x in fixture_v3.INJECT_SEQS_V3:
            self.assertIn(x, seqs)


class TestPreregFingerprint(unittest.TestCase):
    def test_prereg_file_exists(self):
        self.assertTrue(os.path.isfile(PREREG_PATH), PREREG_PATH)

    def test_sha256_matches_frozen_body(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        body = (
            text.split("<!-- FIXTURE-V3-BEGIN -->")[1]
            .split("<!-- FIXTURE-V3-END -->")[0]
            .strip()
        )
        sha = hashlib.sha256(body.encode("utf-8")).hexdigest()
        self.assertEqual(sha, fixture_v3.PREREG_SHA256)

    def test_prereg_declares_expected_sha(self):
        with open(PREREG_PATH, encoding="utf-8") as fh:
            text = fh.read()
        self.assertIn(fixture_v3.PREREG_SHA256, text)


class TestSameMetricReproducesKnown(unittest.TestCase):
    """The shared metric engine must reproduce the independent-review numbers."""

    def _eval(self, path, seqs):
        trace = trace_loader.load_trace(path)
        return fixture_v3._eval_fixture(trace, "hist", seqs)

    def test_w3_old_fixture_known_numbers(self):
        if not os.path.isfile(HIST_W3):
            self.skipTest("historical W3 fixture missing")
        rep = self._eval(HIST_W3, fixture_v3.INJECT_SEQS_W3)
        s0 = fixture_v3._cell_lookup(rep, "S0", 1, "crash")["coverage"]
        orc = fixture_v3._oracle_vs_lookup(rep, 1, "crash")["oracle_cov"]
        self.assertAlmostEqual(s0, 0.714286, places=5)
        self.assertAlmostEqual(orc, 0.857143, places=5)

    def test_w4_new_fixture_known_numbers(self):
        if not os.path.isfile(HIST_W4):
            self.skipTest("historical W4 fixture missing")
        rep = self._eval(HIST_W4, fixture_v3.INJECT_SEQS_W4)
        s0 = fixture_v3._cell_lookup(rep, "S0", 1, "crash")["coverage"]
        orc = fixture_v3._oracle_vs_lookup(rep, 1, "crash")["oracle_cov"]
        self.assertAlmostEqual(s0, 0.285714, places=5)
        self.assertAlmostEqual(orc, 1.0, places=5)


class TestV3PreregChecks(unittest.TestCase):
    def test_v3_reproduces_preregistered_qualitative(self):
        trace = _trace_from_records(fixture_v3.build_fixture_v3_records())
        rep = fixture_v3._eval_fixture(trace, "v3", fixture_v3.INJECT_SEQS_V3)
        self.assertTrue(rep["instrument_selfcheck"]["instrument_ok"])
        checks = fixture_v3._prereg_checks(rep)
        # P1: crash d=1 S0 < oracle
        self.assertTrue(checks["P1_crash_d1_S0_lt_oracle"], checks)
        # P2: bootstrap CI lower > 0
        self.assertTrue(checks["P2_bootstrap_ci_lower_gt_0"], checks)
        # P3: crash d>=2 S0 < 1
        self.assertTrue(checks["P3_crash_dge2_S0_lt_1"], checks)
        self.assertTrue(checks["matches_prereg"], checks)


if __name__ == "__main__":
    unittest.main(verbosity=2)
