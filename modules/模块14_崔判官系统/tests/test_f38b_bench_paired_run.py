#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W2-B instrument tests: paired runner (same trace / seed / fault point).

Instrument-only: verifies the pairing unit shape and the *structural* paired-diff
structure. It asserts that no coverage@loss / effect verdict is produced.
"""

from __future__ import annotations

import json
import os
import sys
import unittest

MODULE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if MODULE_ROOT not in sys.path:
    sys.path.insert(0, MODULE_ROOT)

from bench.f38b import fixture, inject, paired_run, trace_loader  # noqa: E402


def _fixture_trace() -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in fixture.build_fixture_records()]
    return trace_loader.load_trace_lines(lines)


class TestPairedRunner(unittest.TestCase):
    def setUp(self):
        self.trace = _fixture_trace()
        self.spec = inject.FaultSpec("crash", 13, 7)

    def test_pair_unit_nonempty_and_arms_present(self):
        unit = paired_run.run_pair(self.trace, "fixture", self.spec)
        self.assertEqual(set(unit.arm_records), set(paired_run.DEFAULT_ARMS))
        self.assertTrue(all(len(v) > 0 for v in unit.arm_records.values()))
        self.assertEqual(unit.baseline, "S0")
        self.assertEqual(unit.to_dict()["product_conclusion"], "NOT_RUN")

    def test_injection_classification_present_per_arm(self):
        unit = paired_run.run_pair(self.trace, "fixture", self.spec)
        for arm in paired_run.DEFAULT_ARMS:
            self.assertIn("classification", unit.injections[arm])
        # the dense oracle arm must observe the fault
        self.assertGreater(unit.injections["oracle"]["hits"], 0)

    def test_units_cover_six_classes_and_two_seeds(self):
        units = paired_run.run_paired_units(self.trace, "fixture", seeds=(0, 1))
        self.assertEqual(len(units), len(inject.FAULT_CLASSES) * 2)
        keys = [u.pair_key() for u in units]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual({u.fault_class for u in units}, set(inject.FAULT_CLASSES))

    def test_structural_diff_shape(self):
        unit = paired_run.run_pair(self.trace, "fixture", self.spec)
        diff = unit.diffs["S2"]
        self.assertTrue(diff["windows"])
        self.assertIn("records_delta", diff["totals"])
        self.assertIn("emitted_delta", diff["totals"])
        self.assertIn("no aggregate coverage", diff["note"])

    def test_empty_arms_yields_empty_unit(self):
        unit = paired_run.run_pair(self.trace, "fixture", self.spec, arms_list=())
        self.assertEqual(unit.arm_records, {})
        self.assertEqual(unit.diffs, {})
        self.assertEqual(unit.to_dict()["product_conclusion"], "NOT_RUN")

    def test_no_outcome_verdict_in_output(self):
        unit = paired_run.run_pair(self.trace, "fixture", self.spec)
        blob = json.dumps(unit.to_dict(), ensure_ascii=False).lower()
        self.assertNotIn("coverage@loss", blob)
        self.assertNotIn("wilson", blob)


if __name__ == "__main__":
    unittest.main()
