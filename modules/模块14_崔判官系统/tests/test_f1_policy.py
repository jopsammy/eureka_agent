# -*- coding: utf-8 -*-
"""F1 policy / beta-bernoulli red-first tests (W63).

Each property is proven *falsifiable*: a deliberately broken variant is asserted
to FAIL the same check (RED = expected ``AssertionError``), then the real
``F1Policy`` passes it (GREEN).  Leakage is proven to raise ``LeakageError``.
"""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.f1.policy import F1Policy, VERSION  # noqa: E402
from cui.f1.features import F1_FEATURE_KEYS, bucket_key_str  # noqa: E402
from cui_validation import LeakageError  # noqa: E402

_CLEAN = {"hist_fail_rate": 0.5, "trailing_fail_run": 1, "recent_retry_count": 0}


class _BrokenInvertedUpdate(F1Policy):
    """Inverts the online update -> a hit must (wrongly) lower q."""

    def observe(self, features, hit):
        super().observe(features, not hit)


class _BrokenOverconfident(F1Policy):
    """Cold start / any input returns 1.0 (over-confident, never shrinks)."""

    def p(self, features):
        return 1.0


def _assert_hit_increases(policy):
    before = policy.p(_CLEAN)
    policy.observe(_CLEAN, True)
    after = policy.p(_CLEAN)
    assert after > before, "an observed hit must increase q: %r -> %r" % (before, after)


def _assert_cold_start_strictly_between(policy):
    # observe hits in one bucket, then query an untouched bucket
    hot = {"hist_fail_rate": 0.9, "trailing_fail_run": 3, "recent_retry_count": 2}
    for _ in range(20):
        policy.observe(hot, True)
    q = policy.p({"hist_fail_rate": 0.0, "trailing_fail_run": 0, "recent_retry_count": 0})
    assert 0.0 < q < 1.0, "an unseen bucket must shrink into (0,1): %r" % (q,)


# ---------------------------------------------------------------------------
# Pair 1: leakage guard (RED) / clean features (GREEN)
# ---------------------------------------------------------------------------
def test_leakage_red_truth_key_raises():
    with pytest.raises(LeakageError):
        F1Policy().p({"hist_fail_rate": 0.1, "label": 1})


def test_leakage_red_value_key_raises():
    with pytest.raises(LeakageError):
        F1Policy().p({"hist_fail_rate": 0.1, "bytes": 4096})


def test_leakage_green_clean_ok():
    q = F1Policy().p(_CLEAN)
    assert 0.0 <= q <= 1.0


# ---------------------------------------------------------------------------
# Pair 2: online update direction (RED broken / GREEN real)
# ---------------------------------------------------------------------------
def test_update_direction_red_broken_variant_fails_check():
    with pytest.raises(AssertionError):
        _assert_hit_increases(_BrokenInvertedUpdate())


def test_update_direction_green_real_increases():
    _assert_hit_increases(F1Policy())


# ---------------------------------------------------------------------------
# Pair 3: cold start shrinks into (0,1) (RED overconfident / GREEN real)
# ---------------------------------------------------------------------------
def test_cold_start_red_overconfident_fails():
    with pytest.raises(AssertionError):
        _assert_cold_start_strictly_between(_BrokenOverconfident())


def test_cold_start_green_real_shrinks():
    _assert_cold_start_strictly_between(F1Policy())


# ---------------------------------------------------------------------------
# Pair 4: snapshot round-trip (GREEN) / version mismatch (RED)
# ---------------------------------------------------------------------------
def test_snapshot_roundtrip_green():
    policies = F1Policy()
    for _ in range(5):
        policies.observe(_CLEAN, True)
    policies.observe({"hist_fail_rate": 0.0, "trailing_fail_run": 0, "recent_retry_count": 0}, False)
    snap = policies.snapshot()
    assert snap["version"] == VERSION

    clone = F1Policy()
    clone.load(snap)
    assert clone.p(_CLEAN) == pytest.approx(policies.p(_CLEAN))


def test_snapshot_version_mismatch_red():
    snap = F1Policy().snapshot()
    snap = dict(snap)
    snap["version"] = "f1-policy/0.0.0-bad"
    with pytest.raises(ValueError):
        F1Policy().load(snap)


# ---------------------------------------------------------------------------
# Determinism / purity
# ---------------------------------------------------------------------------
def test_p_is_pure_and_deterministic():
    policy = F1Policy()
    for _ in range(3):
        policy.observe(_CLEAN, True)
    a = policy.p(_CLEAN)
    b = policy.p(_CLEAN)
    assert a == b  # p must not mutate state


def test_bucket_key_is_stable():
    key1 = bucket_key_str(_CLEAN)
    key2 = bucket_key_str(dict(_CLEAN))
    assert key1 == key2
    assert all(k in F1_FEATURE_KEYS for k in _CLEAN)
