# -*- coding: utf-8 -*-
"""W66 · F1 (ℱ₁(q)) performance & independence red-first checks.

Scope (self-check, NOT formal MDLT evidence — run via the adapter for that)::

  * ``F1Policy.p()`` / ``F1Arm.p()`` is **O(1)** and **IO-free** (thread-local
    open/read/write/network/sqlite tripwire) — IO inside ``p()`` must raise.
  * per-step ``p()`` p99 is within the **100 µs** budget.
  * the strategy is **sparse**: density at a low signal-arrival rate stays below
    a ρ target and the empirical roll hit-rate tracks the mean propensity.

Every invariant is proven **red-first** (RED = the counterfactual raises the same
check; GREEN = the correct case passes), per ``rules-MDLT §五``.

Run: ``python tests/test_f1_perf_w66.py`` (self-check, not formal evidence).
No shared kernel/bridge/Cherry, no ports.
"""

from __future__ import annotations

import builtins
import contextlib
import os
import random
import socket
import sqlite3
import sys
import threading
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui import strategy_arms  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1_strategy import (  # noqa: E402
    F1Arm,
    F1IOViolation,
    F1InvariantError,
    assert_scalar_features,
)

_CLEAN = {"hist_fail_rate": 0.5, "trailing_fail_run": 1, "recent_retry_count": 0}
_BUCKETS = (
    {"hist_fail_rate": 0.05, "trailing_fail_run": 0, "recent_retry_count": 0},
    {"hist_fail_rate": 0.20, "trailing_fail_run": 1, "recent_retry_count": 0},
    {"hist_fail_rate": 0.45, "trailing_fail_run": 2, "recent_retry_count": 1},
    {"hist_fail_rate": 0.80, "trailing_fail_run": 4, "recent_retry_count": 2},
)
P99_BUDGET_US = 100.0


# ---------------------------------------------------------------------------
# helpers under test (RED/GREEN both feed these)
# ---------------------------------------------------------------------------
class _IOAttempt(AssertionError):
    pass


class _Tripwire:
    """Minimal thread-local open/read/write/network/sqlite tripwire."""

    def __init__(self):
        self.events = []
        self._active = threading.local()
        self._patches = []

    def _wrap(self, name, fn):
        def wrapper(*a, **k):
            if getattr(self._active, "on", False):
                self.events.append(name)
                raise _IOAttempt("IO inside p(): %s" % name)
            return fn(*a, **k)

        return wrapper

    def install(self):
        for obj, attr, name in (
            (builtins, "open", "builtins.open"),
            (os, "write", "os.write"),
            (os, "read", "os.read"),
            (socket, "create_connection", "socket.create_connection"),
            (sqlite3, "connect", "sqlite3.connect"),
        ):
            orig = getattr(obj, attr)
            self._patches.append((obj, attr, orig))
            setattr(obj, attr, self._wrap(name, orig))

    def uninstall(self):
        for obj, attr, orig in reversed(self._patches):
            try:
                setattr(obj, attr, orig)
            except Exception:
                pass
        self._patches = []

    @contextlib.contextmanager
    def active(self):
        prev = getattr(self._active, "on", False)
        self._active.on = True
        try:
            yield
        finally:
            self._active.on = prev


class _IOPolicy:
    VERSION = "io/0"

    def p(self, features):
        with builtins.open(os.devnull, "r", encoding="utf-8"):
            pass
        return 0.5

    def observe(self, features, hit):
        return None

    def snapshot(self):
        return {"version": self.VERSION}

    def load(self, snap):
        return None


class _SlowPolicy(F1Policy):
    """Counterfactual: a p() that does real work (sleep) — must blow the budget."""

    def p(self, features):
        time.sleep(0.001)
        return 0.5


class _AlwaysOne:
    """Counterfactual: always emit — density 1.0, not sparse."""

    def p(self, features):
        return 1.0


class _DriftingPolicy(F1Policy):
    """Counterfactual: p() mutates state — purity check must fail."""

    def __init__(self):
        super().__init__()
        self._n = 0

    def p(self, features):
        self._n += 1
        return 0.01 * self._n


def _p99_us(fn, n):
    pc = time.perf_counter_ns
    samples = [0] * n
    for i in range(n):
        t0 = pc()
        fn()
        samples[i] = pc() - t0
    samples.sort()
    idx = min(n - 1, max(0, int(round(0.99 * n)) - 1))
    return samples[idx] / 1000.0


def _assert_within_budget(policy, features, *, budget_us=P99_BUDGET_US, n=50_000):
    for _ in range(2_000):
        policy.p(features)
    p99 = _p99_us(lambda: policy.p(features), n)
    assert p99 <= budget_us, "p99 %.1fus exceeds budget %.1fus" % (p99, budget_us)


def _density(policy, *, n=20_000, seed=0):
    rng = random.Random(seed)
    emits = 0
    for i in range(n):
        if strategy_arms.decide_f1(policy=policy, features=_BUCKETS[i & 3], rng=rng).emit:
            emits += 1
    return emits / n


def _assert_sparse(policy, *, rho=0.5, n=20_000):
    dens = _density(policy, n=n)
    assert dens <= rho, "density %.3f exceeds rho %.3f (not sparse)" % (dens, rho)


def _assert_pure(policy, features):
    a = policy.p(features)
    b = policy.p(features)
    assert a == b, "p() is not pure: %r != %r" % (a, b)


def _learned_low_rate_policy(rate=0.05, n=20_000, seed=7):
    policy = F1Policy()
    rng = random.Random(seed)
    for i in range(n):
        policy.observe(_BUCKETS[i & 3], rng.random() < rate)
    return policy


# ---------------------------------------------------------------------------
# tests
# ---------------------------------------------------------------------------
class F1PerfW66(unittest.TestCase):
    # -- Pair 1: O(1) no-IO (RED IO-leak / GREEN real) --------------------------
    def test_pair1_no_io(self):
        # RED: IO inside p() must raise (F1Arm's own open tripwire).
        with self.assertRaises(F1IOViolation):
            F1Arm(_IOPolicy()).p(_CLEAN)

        # GREEN: the real policy does no IO across many calls.
        arm = F1Arm(F1Policy())
        for _ in range(20_000):
            arm.p(_CLEAN)

    def test_pair1b_broad_tripwire(self):
        trip = _Tripwire()
        trip.install()
        try:
            # RED: a direct p() doing IO is caught by the broad wire.
            with self.assertRaises(_IOAttempt):
                with trip.active():
                    _IOPolicy().p(_CLEAN)
            # GREEN: real policy under the same wire -> zero IO events.
            trip.events.clear()
            policy = F1Policy()
            with trip.active():
                for _ in range(20_000):
                    policy.p(_CLEAN)
            self.assertEqual(trip.events, [], "real p() attempted IO: %r" % (trip.events,))
        finally:
            trip.uninstall()

    # -- Pair 2: scalar-only features (RED collection / GREEN scalar) -----------
    def test_pair2_scalar_features(self):
        with self.assertRaises(F1InvariantError):
            assert_scalar_features({"events": [1, 2, 3]})
        assert_scalar_features(_CLEAN)  # scalars pass

    # -- Pair 3: p99 budget (RED slow / GREEN real) -----------------------------
    def test_pair3_p99_budget(self):
        # RED: a slow p() blows the budget -> the same assertion must fail.
        with self.assertRaises(AssertionError):
            _assert_within_budget(_SlowPolicy(), _CLEAN, budget_us=P99_BUDGET_US, n=200)
        # GREEN: the real O(1) p() stays well under budget.
        _assert_within_budget(F1Policy(), _CLEAN, budget_us=P99_BUDGET_US, n=50_000)

    # -- Pair 4: sparsity (RED always-emit / GREEN learned low-rate) ------------
    def test_pair4_sparsity(self):
        with self.assertRaises(AssertionError):
            _assert_sparse(_AlwaysOne(), rho=0.5, n=5_000)
        policy = _learned_low_rate_policy(rate=0.05)
        _assert_sparse(policy, rho=0.5, n=20_000)
        # calibration: empirical hit-rate tracks the mean per-step propensity.
        rng = random.Random(1)
        emits = 0
        p_sum = 0.0
        n = 10_000
        for i in range(n):
            d = strategy_arms.decide_f1(policy=policy, features=_BUCKETS[i & 3], rng=rng)
            p_sum += d.propensity
            emits += 1 if d.emit else 0
        self.assertLess(abs(emits / n - p_sum / n), 0.02)

    # -- Pair 5: purity (RED drifting / GREEN real) -----------------------------
    def test_pair5_purity(self):
        with self.assertRaises(AssertionError):
            _assert_pure(_DriftingPolicy(), _CLEAN)
        _assert_pure(F1Policy(), _CLEAN)


if __name__ == "__main__":
    unittest.main(verbosity=2)
