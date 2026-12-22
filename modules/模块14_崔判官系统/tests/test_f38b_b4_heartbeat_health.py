# -*- coding: utf-8 -*-
"""f38-b B4 heartbeat/health red-first self-checks.

Real-machine feedback (2026-12-22): ``f1_status.json`` showed
``f1_learner`` with ``alive=true`` but ``stale=true``
(``staleness_s=227.4 > stale_max_s=60.0``) for an idle live B4 learner.

Root causes pinned here:
  * ``health()`` / ``stats()`` did not observe the current shared heartbeat
    counter, so ``staleness_s`` grew while the live child kept heartbeating;
  * ``health()`` computed ``alive`` first and then called ``is_stale()``, which
    called ``is_alive()`` a second time (a race could produce alive ∧ stale).

RED (pre-fix) evidence is recorded in
``archive/epoch-1-trae/documents/20261222_模块14_CUI_F1心跳健康口径修复.md``:
the live-idle test fails on the old implementation because ``staleness_s`` is
not refreshed from the advancing heartbeat, and the flapping-``is_alive()``
probe reproduces ``alive=true`` + ``stale=true`` via the old call pattern.

Run: python tests/test_f38b_b4_heartbeat_health.py
"""

from __future__ import annotations

import os
import sys
import unittest

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
_ROOT = os.path.dirname(_MODULES_DIR)
for _p in (_MODULE_DIR, _MODULES_DIR, _ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cui.f1.concurrency.b4 import (  # noqa: E402
    BUCKET_SPACE,
    LearnerUnavailable,
    ProcessLearner,
)
from cui.f1.policy_v2 import F1PolicyV2  # noqa: E402


class _Clock:
    def __init__(self, now: float = 0.0) -> None:
        self.now = float(now)

    def __call__(self) -> float:
        return self.now


class _FakeProc:
    """Minimal multiprocessing.Process stand-in (is_alive / join / terminate)."""

    def __init__(self, alive: bool = True, seq: list[bool] | None = None) -> None:
        self.alive = bool(alive)
        self._seq = list(seq) if seq is not None else None

    def is_alive(self) -> bool:
        if self._seq is None:
            return self.alive
        if len(self._seq) > 1:
            return bool(self._seq.pop(0))
        return bool(self._seq[0])

    def join(self, timeout: float | None = None) -> None:
        return None

    def terminate(self) -> None:
        return None


def _assert_consistent_health(health: dict) -> None:
    """RED checker: live learner must never be reported stale; stale needs published q."""

    if health.get("alive") and health.get("stale"):
        raise AssertionError(
            "contradictory health: alive=true and stale=true: %r" % (health,)
        )
    if health.get("stale") and not health.get("published"):
        raise AssertionError(
            "contradictory health: stale=true without a published snapshot: %r" % (health,)
        )


class TestB4HeartbeatHealth(unittest.TestCase):
    def _make_learner(self, clock: _Clock, stale_max_s: float = 10.0) -> ProcessLearner:
        learner = ProcessLearner(
            F1PolicyV2().snapshot(),
            spawn=False,
            stale_max_s=stale_max_s,
            clock=clock,
        )
        # No real child may be spawned by the guard during these unit checks.
        learner._max_restarts = 0
        learner._q.write([0.25] * BUCKET_SPACE, mark_published=True)
        return learner

    def test_live_idle_heartbeat_refreshes_staleness(self) -> None:
        clock = _Clock(0.0)
        learner = self._make_learner(clock)
        try:
            learner._proc = _FakeProc(alive=True)
            learner._last_hb = 0
            learner._last_hb_at = 0.0
            learner._heartbeat.value = 1
            clock.now = 30.0  # well past stale_max_s

            health = learner.health()
            _assert_consistent_health(health)
            self.assertTrue(health["alive"])
            self.assertFalse(health["stale"])
            self.assertLess(health["staleness_s"], 10.0)
            self.assertLess(health["heartbeat_age_s"], 10.0)
            self.assertEqual(learner._last_hb, 1)
            self.assertEqual(learner._last_hb_at, 30.0)
            # health() is diagnostic only: no restart / spawn side effects.
            self.assertEqual(health["spawn_count"], 0)
            self.assertEqual(health["restarts"], 0)
            self.assertFalse(health["crashed"])

            # A second heartbeat advance refreshes again (true idle live child).
            clock.now = 45.0
            learner._heartbeat.value = 2
            health2 = learner.health()
            _assert_consistent_health(health2)
            self.assertTrue(health2["alive"])
            self.assertFalse(health2["stale"])
            self.assertEqual(health2["staleness_s"], 0.0)
            self.assertEqual(learner._last_hb, 2)
            self.assertEqual(learner._last_hb_at, 45.0)

            # Without a new heartbeat value the clock still advances (no fake reset).
            clock.now = 48.0
            health3 = learner.health()
            _assert_consistent_health(health3)
            self.assertTrue(health3["alive"])
            self.assertFalse(health3["stale"])
            self.assertAlmostEqual(health3["staleness_s"], 3.0, places=3)
        finally:
            learner.close()

    def test_dead_published_beyond_stale_max_is_stale(self) -> None:
        clock = _Clock(0.0)
        learner = self._make_learner(clock)
        try:
            learner._proc = _FakeProc(alive=False)
            learner._last_hb = 0
            learner._last_hb_at = 0.0
            learner._heartbeat.value = 5  # frozen dead heartbeat must not refresh

            clock.now = 5.0
            fresh = learner.health()
            _assert_consistent_health(fresh)
            self.assertFalse(fresh["alive"])
            self.assertFalse(fresh["stale"])
            self.assertEqual(learner._last_hb_at, 0.0)

            clock.now = 30.0
            stale = learner.health()
            _assert_consistent_health(stale)
            self.assertFalse(stale["alive"])
            self.assertTrue(stale["stale"])
            self.assertGreaterEqual(stale["staleness_s"], 10.0)
            self.assertEqual(learner._last_hb_at, 0.0)
            self.assertTrue(learner.is_stale())
            self.assertFalse(learner.is_ready())
            with self.assertRaises(LearnerUnavailable):
                learner.read_q()
        finally:
            learner.close()

    def test_alive_and_stale_never_both_true_under_flapping_proc(self) -> None:
        clock = _Clock(0.0)
        learner = self._make_learner(clock)
        try:
            learner._last_hb = 1
            learner._last_hb_at = 0.0
            learner._heartbeat.value = 1  # unchanged: refresh keeps the old stamp
            clock.now = 30.0
            learner._proc = _FakeProc(seq=[True, False])

            health = learner.health()
            _assert_consistent_health(health)
            self.assertTrue(health["alive"])
            self.assertFalse(health["stale"])

            # RED proof: the pre-fix pattern (alive snapshot first, then
            # is_stale() calling is_alive() again) turns the same flap into
            # alive=true + stale=true, which the checker must reject.
            learner._proc = _FakeProc(seq=[True, False])
            old_style_health = {
                "alive": bool(learner._proc is not None and learner._proc.is_alive()),
                "stale": bool(learner.is_stale()),
                "published": True,
            }
            with self.assertRaises(AssertionError):
                _assert_consistent_health(old_style_health)

            # Direct counterfactual too (non-tautological checker).
            with self.assertRaises(AssertionError):
                _assert_consistent_health({"alive": True, "stale": True, "published": True})
        finally:
            learner.close()

    def test_live_health_stays_fresh_across_repeated_clock_jumps(self) -> None:
        clock = _Clock(0.0)
        learner = self._make_learner(clock)
        try:
            learner._proc = _FakeProc(alive=True)
            learner._last_hb = 0
            learner._last_hb_at = 0.0
            for hb in range(1, 6):
                clock.now = hb * 25.0  # every jump would look stale if not refreshed
                learner._heartbeat.value = hb
                health = learner.health()
                _assert_consistent_health(health)
                self.assertTrue(health["alive"])
                self.assertFalse(health["stale"])
                self.assertLess(health["staleness_s"], 1.0)
                self.assertEqual(learner._last_hb, hb)
        finally:
            learner.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
