#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W4 RED-FIRST discriminator test for the J-faithful coverage distance.

WHAT THIS PROVES (and why it matters)
-------------------------------------
The W3 runner used a *global window ordinal* with no same-session constraint, so
S0 could fall back to a **previous-window / other-session** ``window_close`` and
its coverage saturated at 1.0 (no discriminating power vs oracle).  The W4 fix
implements ``GROUP_CONTRACT §4.1``: a d-usable safe point must be
``same session`` + ``counted&verified`` + ``strictly earlier`` + ``within d``
whole windows.

The canonical **cross-session leak** case:
  * session A has a counted ``window_close`` BEFORE the fault in global order;
  * the fault sits on an internal step of session B's FIRST window (B has no
    earlier same-session window).

  * analytic answer: **new** S0 coverage = 0.0
    (no same-session, strictly-earlier, counted&verified safe point);
  * the **legacy** rule yields 1.0 (it "leaks" to A's window-close),
    so an assertion ``legacy == 0.0`` MUST fail -> that is the RED proof.

RED  = ``legacy_s0_cov == 0.0`` raises ``AssertionError`` (legacy actually 1.0).
GREEN = ``new_s0_cov == 0.0`` passes.

It runs on the synthetic fixture only and asserts no product/strategy verdict.
Run: ``python -m pytest modules/模块14_崔判官系统/tests/test_f38b_smoke_discriminator.py``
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
    fixture,
    inject,
    oracle_arms,
    smoke_outcome as so,
    trace_loader,
)


def _load(records) -> trace_loader.Trace:
    lines = [json.dumps(r, ensure_ascii=False) for r in records]
    return trace_loader.load_trace_lines(lines)


def _minimal_cross_session_trace() -> trace_loader.Trace:
    """A has a counted window-close BEFORE B's first-window internal fault.

    Layout (global ``seq``):
      A w1: seq1 success write, seq2 bash close  -> counted S0 window_close
      B w1: seq3 denied write, seq4 success write (FAULT), seq5 bash close
    The fault point is (sid_B, w1, seq4); B has NO earlier same-session window.
    """
    recs = [
        fixture._mk_record(
            seq=1, session_id="sid_A", window_index=1, window_id="w1",
            tool_kind="write", reversible=True, bytes_logical=32,
            path_scope="a.txt", close_reason=None, prev_seq=0, cur_seq=1,
        ),
        fixture._mk_record(
            seq=2, session_id="sid_A", window_index=1, window_id="w1",
            tool_kind="bash", reversible=None, bytes_logical=0,
            path_scope=None, close_reason="session.idle", prev_seq=0, cur_seq=2,
        ),
        fixture._mk_record(
            seq=3, session_id="sid_B", window_index=1, window_id="w1",
            tool_kind="write", reversible=False, bytes_logical=0,
            path_scope="sandbox/denied.txt", close_reason=None, prev_seq=2, cur_seq=3,
        ),
        fixture._mk_record(
            seq=4, session_id="sid_B", window_index=1, window_id="w1",
            tool_kind="write", reversible=True, bytes_logical=32,
            path_scope="b.txt", close_reason=None, prev_seq=2, cur_seq=4,
        ),
        fixture._mk_record(
            seq=5, session_id="sid_B", window_index=1, window_id="w1",
            tool_kind="bash", reversible=None, bytes_logical=0,
            path_scope=None, close_reason="session.idle", prev_seq=2, cur_seq=5,
        ),
    ]
    return _load(recs)


def _coverage_new_and_legacy(trace, inject_seq, d=1):
    """Compute (new_C, legacy_C) for S0 under crash injection at ``inject_seq``."""
    s0 = oracle_arms.produce_records(trace, "S0", seed=0)
    post = inject.inject(s0, inject.FaultSpec("crash", inject_seq, 0)).records
    fp = so.locate_fault(trace, inject_seq)
    new_trial = so.eval_trial(s0, post, fp, d)
    ord_map = so._window_ordinal_map(trace)
    fault_ord = so._fault_window_ordinal(trace, ord_map, inject_seq)
    legacy_c, _a, _b = so._legacy_eval_coverage(
        s0, post, ord_map, fault_ord, inject_seq, d
    )
    return {
        "inject_seq": inject_seq,
        "d": d,
        "fault_point": {"session_id": fp.session_id, "window_index": fp.window_index, "seq": fp.seq},
        "new_s0_coverage": new_trial["C"],
        "new_A": new_trial["A"],
        "new_B": new_trial["B"],
        "legacy_s0_coverage": legacy_c,
    }


class TestDiscriminatorMinimalCrossSession(unittest.TestCase):
    """The self-contained cross-session leak case (analytic S0 coverage = 0.0)."""

    def test_green_new_matches_analytic_zero(self):
        trace = _minimal_cross_session_trace()
        r = _coverage_new_and_legacy(trace, 4, d=1)
        # GREEN: the J-faithful rule gives the analytic answer 0.0
        self.assertEqual(r["new_s0_coverage"], 0.0, r)

    def test_red_legacy_assertion_fails(self):
        trace = _minimal_cross_session_trace()
        r = _coverage_new_and_legacy(trace, 4, d=1)
        legacy = r["legacy_s0_coverage"]
        self.assertNotEqual(legacy, 0.0, "legacy unexpectedly stayed at 0.0: %r" % r)
        # RED: the assertion "legacy == 0.0" must raise AssertionError (legacy=1.0)
        red_raised = False
        try:
            self.assertEqual(legacy, 0.0)
        except AssertionError:
            red_raised = True
        self.assertTrue(red_raised, "legacy judge did not go RED: %r" % r)


class TestDiscriminatorOnFixture(unittest.TestCase):
    """Integration check on the real W4 fixture (2nd session first-window)."""

    def test_fixture_probe_new_zero_legacy_one(self):
        probe = so.run_discriminator_probe()
        self.assertIsNotNone(probe["inject_seq"])
        self.assertEqual(probe["analytic_new_s0_coverage"], 0.0)
        self.assertEqual(probe["new_s0_coverage"], 0.0, probe)  # GREEN
        self.assertEqual(probe["legacy_s0_coverage"], 1.0, probe)  # legacy leaks
        self.assertTrue(probe["new_matches_analytic"])
        self.assertTrue(probe["legacy_differs"])


class TestCoverageDistanceRule(unittest.TestCase):
    """Direct unit checks of the §4.1 d-usable predicate."""

    def test_cross_session_point_not_usable(self):
        fp = so.FaultPoint(session_id="sid_B", window_index=1, seq=4)
        rec = {
            "session_id": "sid_A", "window_index": 1, "step.seq": 2,
            "counted": True, "verified": True,
        }
        for d in (0, 1, 5, 10):
            self.assertFalse(so.is_d_usable(rec, fp, d))

    def test_previous_window_close_not_usable_at_d0(self):
        fp = so.FaultPoint(session_id="sid_A", window_index=2, seq=6)
        prev_close = {
            "session_id": "sid_A", "window_index": 1, "step.seq": 4,
            "counted": True, "verified": True,
        }
        self.assertFalse(so.is_d_usable(prev_close, fp, d=0))  # d_w=1 > 0
        self.assertTrue(so.is_d_usable(prev_close, fp, d=1))   # d_w=1 <= 1

    def test_same_window_earlier_is_d0_usable(self):
        fp = so.FaultPoint(session_id="sid_A", window_index=2, seq=6)
        same_win = {
            "session_id": "sid_A", "window_index": 2, "step.seq": 5,
            "counted": True, "verified": True,
        }
        self.assertTrue(so.is_d_usable(same_win, fp, d=0))
        # a same-window point AFTER the fault is not usable
        after = dict(same_win, **{"step.seq": 7})
        self.assertFalse(so.is_d_usable(after, fp, d=10))

    def test_uncounted_point_not_usable(self):
        fp = so.FaultPoint(session_id="sid_A", window_index=2, seq=6)
        rec = {
            "session_id": "sid_A", "window_index": 1, "step.seq": 4,
            "counted": False, "verified": True,
        }
        self.assertFalse(so.is_d_usable(rec, fp, d=10))


if __name__ == "__main__":
    unittest.main()
