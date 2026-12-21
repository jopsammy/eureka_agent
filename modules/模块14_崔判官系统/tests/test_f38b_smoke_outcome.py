#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W3-A1 smoke-runner RED-FIRST tests (the runner's own judge, not an outcome).

These tests prove the *judging machinery* of ``bench/f38b/smoke_outcome.py`` can
go both green and red: the Wilson lower bound, the per-cell four-value
classifier, the coverage invariant ``C_d <= A_d``, and the trial evaluator.  They
run on the synthetic fixture only and assert **no** product / strategy conclusion.

Run: ``python -m pytest modules/模块14_崔判官系统/tests/test_f38b_smoke_outcome.py``
"""

from __future__ import annotations

import json
import os
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import (  # noqa: E402
    arms,
    fixture,
    inject,
    oracle_arms,
    smoke_outcome as so,
    trace_loader,
)


def _fixture_trace() -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in fixture.build_fixture_records()]
    return trace_loader.load_trace_lines(lines)


class TestWilson(unittest.TestCase):
    def test_lower_le_point(self):
        for s, n in [(0, 10), (5, 10), (10, 10), (21, 21), (1, 3)]:
            w = so.wilson_lower(s, n)
            self.assertIsNotNone(w)
            self.assertLessEqual(w, s / n + 1e-9)

    def test_empty_returns_none(self):
        self.assertIsNone(so.wilson_lower(0, 0))


class TestCellInvariants(unittest.TestCase):
    def test_green_normal(self):
        self.assertTrue(so.cell_invariants_ok(21, 13, 21, 13 / 21, so.wilson_lower(13, 21)))

    def test_red_c_greater_than_a(self):
        # counterfactual: C_d > A_d must be rejected
        self.assertFalse(so.cell_invariants_ok(2, 3, 21, 1.0, 0.8))

    def test_red_coverage_out_of_range(self):
        self.assertFalse(so.cell_invariants_ok(5, 5, 10, 1.5, 0.9))


class TestClassifyCell(unittest.TestCase):
    def test_pass_when_judgeable(self):
        status, _ = so.classify_cell(
            n=21, a_count=21, c_count=13, coverage=13 / 21,
            wilson=so.wilson_lower(13, 21), instr_ok=True, arm_error=None,
        )
        self.assertEqual(status, "PASS")

    def test_undecidable_when_n_small(self):
        status, reason = so.classify_cell(
            n=3, a_count=3, c_count=1, coverage=1 / 3,
            wilson=so.wilson_lower(1, 3), instr_ok=True, arm_error=None,
        )
        self.assertEqual(status, "UNDECIDABLE")
        self.assertIn("n<", reason)

    def test_undecidable_when_observation_missing(self):
        status, _ = so.classify_cell(
            n=21, a_count=0, c_count=0, coverage=0.0,
            wilson=so.wilson_lower(0, 21), instr_ok=False, arm_error=None,
        )
        self.assertEqual(status, "UNDECIDABLE")

    def test_blocked_when_arm_unavailable(self):
        status, _ = so.classify_cell(
            n=0, a_count=0, c_count=0, coverage=0.0, wilson=None,
            instr_ok=True, arm_error="no_decisions",
        )
        self.assertEqual(status, "BLOCKED")

    def test_fail_on_invariant_violation(self):
        # C > A forces a FAIL, never a silent PASS
        status, _ = so.classify_cell(
            n=21, a_count=2, c_count=5, coverage=5 / 21,
            wilson=so.wilson_lower(5, 21), instr_ok=True, arm_error=None,
        )
        self.assertEqual(status, "FAIL")


class TestEvalTrial(unittest.TestCase):
    def setUp(self):
        self.trace = _fixture_trace()
        self.fp = so.locate_fault(self.trace, 13)
        self.assertIsNotNone(self.fp)

    def test_no_safe_point_gives_zero(self):
        fake = [{
            "session_id": "sid_fixtureA", "window_index": 1, "step.seq": 1,
            "trigger_id": "x", "counted": False, "verified": False,
            "emitted": False, "coverage": "undecidable",
        }]
        ev = so.eval_trial(fake, fake, self.fp, d=1)
        self.assertEqual(ev["A"], 0)
        self.assertEqual(ev["C"], 0)

    def test_oracle_vs_random_point_ordering(self):
        oracle = oracle_arms.produce_records(
            self.trace, "oracle", seed=0, fp=arms.FaultPoint("crash", 13, 0)
        )
        random_recs = oracle_arms.produce_records(
            self.trace, "random", seed=0, fp=arms.FaultPoint("crash", 13, 0)
        )
        post_o = inject.inject(oracle, inject.FaultSpec("crash", 13, 0)).records
        post_r = inject.inject(random_recs, inject.FaultSpec("crash", 13, 0)).records
        eo = so.eval_trial(oracle, post_o, self.fp, d=1)
        er = so.eval_trial(random_recs, post_r, self.fp, d=1)
        # instrument sanity: the dense positive control must not be worse than the
        # sparse negative control on this single fixture trial.
        self.assertGreaterEqual(eo["C"], er["C"])


class TestRedFirstHooks(unittest.TestCase):
    def test_redgreen_hooks_are_non_tautological(self):
        self.assertTrue(so._cell_invariant_red())
        self.assertTrue(so._no_safe_point_zero_coverage())
        self.assertTrue(so._injection_miss_detected())
        self.assertTrue(so._wilson_red())


if __name__ == "__main__":
    unittest.main()
