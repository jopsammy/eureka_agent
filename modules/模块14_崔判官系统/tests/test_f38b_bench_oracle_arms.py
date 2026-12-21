#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-B instrument tests: oracle-positive / random-negative / S3 pass-through.

Instrument-only: checks the *construction* of the control arms and the INV-P4
propensity pass-through. It never computes a coverage@loss / effect verdict.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import arms, bench, fixture, oracle_arms, trace_loader  # noqa: E402


def _fixture_trace() -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in fixture.build_fixture_records()]
    return trace_loader.load_trace_lines(lines)


class TestControlArms(unittest.TestCase):
    def setUp(self):
        self.trace = _fixture_trace()
        self.fp = oracle_arms.fault_point("crash", 13, 7)

    def test_oracle_random_s3_produce_records(self):
        for arm in ("oracle", "random", "S3"):
            records = oracle_arms.produce_records(
                self.trace, arm, seed=7, fp=self.fp
            )
            self.assertGreater(len(records), 0, arm)
            witness = bench.validate_records(records)
            self.assertEqual(witness["records"], len(records), arm)

    def test_s3_propensity_in_unit_interval_and_in_axis(self):
        records = oracle_arms.produce_records(self.trace, "S3", seed=7, fp=self.fp)
        self.assertTrue(records)
        for rec in records:
            self.assertIsNotNone(rec["propensity"])
            self.assertGreater(rec["propensity"], 0.0)
            self.assertLessEqual(rec["propensity"], 1.0)
            self.assertTrue(rec["in_coverage_axis"])
            self.assertEqual(rec["decision_rule"], "random_same_density")

    def test_random_negative_propensity_null(self):
        records = oracle_arms.produce_records(self.trace, "random", seed=7, fp=self.fp)
        self.assertTrue(records)
        self.assertTrue(all(r["propensity"] is None for r in records))
        self.assertTrue(all(r["in_coverage_axis"] for r in records))
        self.assertEqual(records[0]["decision_rule"], "random_control")

    def test_non_s3_forging_rejected(self):
        w, s = next(self.trace.flattened_steps())
        forged = arms.Decision(
            session_id=w.session_id,
            window_index=w.window_index,
            step_seq=s.seq,
            decision_event="tool_event",
            emit=True,
            trigger_id="forge-prop",
            propensity=0.5,
        )
        with self.assertRaises(bench.RecordSchemaError):
            bench.materialize(self.trace, "S2", [forged], seed=0)

    def test_control_design_construction_ok(self):
        witness = oracle_arms.control_design(self.trace, inject_seq=13, seed=7)
        self.assertTrue(witness["ok"], witness["checks"])
        self.assertTrue(witness["checks"]["full_density"])
        self.assertTrue(witness["checks"]["random_density_matches_s2"])
        self.assertTrue(witness["checks"]["s3_density_matches_s2"])
        self.assertTrue(witness["checks"]["random_propensity_null"])
        self.assertTrue(witness["checks"]["s3_propensity_present"])
        # no outcome verdict is emitted
        self.assertEqual(witness["product_conclusion"], "NOT_RUN")
        self.assertIn("coverage@loss", "".join(witness["not_run"]))

    def test_inv_p3_oracle_two_run_equal(self):
        a = bench.decision_sequence(
            arms.decide("oracle", self.trace, seed=7, fault_point=self.fp)
        )
        b = bench.decision_sequence(
            arms.decide("oracle", self.trace, seed=7, fault_point=self.fp)
        )
        bench.assert_inv_p3(a, b, "oracle")

    def test_s3_seeded_reproducible(self):
        a = oracle_arms.s3_randomized(self.trace, seed=7)
        b = oracle_arms.s3_randomized(self.trace, seed=7)
        self.assertEqual(bench.decision_sequence(a), bench.decision_sequence(b))
        c = oracle_arms.s3_randomized(self.trace, seed=8)
        self.assertNotEqual(bench.decision_sequence(a), bench.decision_sequence(c))


if __name__ == "__main__":
    unittest.main()
