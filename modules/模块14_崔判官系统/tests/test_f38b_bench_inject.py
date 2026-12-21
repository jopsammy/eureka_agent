#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-B instrument tests: 6-class fault-injection engine (inject.py).

Instrument-only: every case runs on the synthetic fixture and asserts the engine
mechanics (hits, taxonomy, counted invariant). No outcome ablation.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import arms, bench, fixture, inject, trace_loader  # noqa: E402


def _fixture_trace() -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in fixture.build_fixture_records()]
    return trace_loader.load_trace_lines(lines)


def _oracle_records(trace: trace_loader.Trace) -> list[dict]:
    decisions = arms.decide("oracle", trace, seed=7)
    return bench.materialize(trace, "oracle", decisions, seed=7)


class TestFaultTaxonomy(unittest.TestCase):
    def test_flags_match_section6(self):
        tax = inject.taxonomy()
        for fc in inject.MUST_PROTECT:
            self.assertTrue(tax[fc]["must_protect"], fc)
            self.assertTrue(tax[fc]["in_coverage_numerator"], fc)
            self.assertFalse(tax[fc]["fail_closed"], fc)
        self.assertFalse(tax["total_loss"]["must_protect"])
        self.assertFalse(tax["total_loss"]["in_coverage_numerator"])
        self.assertTrue(tax["total_loss"]["fail_closed"])
        self.assertTrue(tax["event_loss"]["honest_partial"])
        self.assertEqual(tax["event_loss"]["coverage_bucket"], "partial")
        inject.assert_taxonomy()


class TestInjectionEngine(unittest.TestCase):
    def setUp(self):
        self.trace = _fixture_trace()
        self.records = _oracle_records(self.trace)

    def test_all_six_classes_hit(self):
        report = inject.run_injection_selfcheck(self.records, inject_seq=13, seed=7)
        self.assertTrue(report["injection_hits_gt0_all"], report)
        self.assertTrue(report["taxonomy_ok"])
        for fc in inject.FAULT_CLASSES:
            self.assertGreater(report["cases"][fc]["hits"], 0, fc)

    def test_absent_seq_does_not_hit(self):
        outcome = inject.inject(
            self.records, inject.FaultSpec("write_interrupt", 9999, 7)
        )
        self.assertEqual(outcome.hits, 0)
        with self.assertRaises(inject.InjectionInvariantError):
            inject.assert_injection_occurred(outcome)

    def test_counted_invariant_after_every_class(self):
        for fc in inject.FAULT_CLASSES:
            outcome = inject.inject(self.records, inject.FaultSpec(fc, 13, 7))
            for rec in outcome.records:
                self.assertEqual(
                    bool(rec["counted"]),
                    bool(rec["persisted"]) and bool(rec["verified"]),
                    fc,
                )

    def test_total_loss_fail_closed_zeroes_all(self):
        outcome = inject.inject(self.records, inject.FaultSpec("total_loss", 13, 7))
        self.assertFalse(outcome.classification["in_coverage_numerator"])
        self.assertTrue(outcome.classification["fail_closed"])
        self.assertEqual(outcome.physical["counted_false"], len(self.records))
        self.assertTrue(all(r["coverage_axis_excluded"] for r in outcome.records))

    def test_event_loss_honest_partial(self):
        outcome = inject.inject(self.records, inject.FaultSpec("event_loss", 13, 7))
        self.assertTrue(outcome.classification["honest_partial"])
        self.assertTrue(outcome.affected_indices)
        for i in outcome.affected_indices:
            rec = outcome.records[i]
            self.assertFalse(rec["emitted"])
            self.assertFalse(rec["counted"])
            self.assertEqual(rec["coverage"], "partial")

    def test_crash_recovers_to_prior_verified(self):
        outcome = inject.inject(self.records, inject.FaultSpec("crash", 13, 7))
        self.assertGreater(outcome.hits, 0)
        self.assertIsNotNone(outcome.recovered_to_seq)
        self.assertLess(outcome.recovered_to_seq, 13)

    def test_input_records_not_mutated(self):
        before = [dict(r) for r in self.records]
        inject.inject(self.records, inject.FaultSpec("total_loss", 13, 7))
        self.assertEqual(before, self.records)


if __name__ == "__main__":
    unittest.main()
