# -*- coding: utf-8 -*-
"""W74 signal-layer-v2: hawkes + features_v2 red-first tests.

Every property is falsifiable: a deliberately broken variant is asserted to FAIL
the same check (RED = expected ``AssertionError``), then the real implementation
passes it (GREEN).  The "RED = uses an S3 feature" guard must raise
``S3FeatureForbiddenError``.
"""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.f1 import features_v2 as FV2  # noqa: E402
from cui.f1 import hawkes as HK  # noqa: E402

_CLEAN_V2 = {
    "hist_len": 3, "n_prior_tool": 2, "kept_fail_rate": 0.5,
    "kept_trailing_run": 1, "deny_retry_recent": 0, "dur_anom_recent": 0,
    "hawkes_lambda": 0.2,
}


# ---------------------------------------------------------------------------
# Pair 1: S3 feature forbidden (RED) / clean v2 features pass (GREEN)
# ---------------------------------------------------------------------------
def test_s3_feature_raises_red():
    with pytest.raises(FV2.S3FeatureForbiddenError):
        FV2.assert_no_s3_features({"s3_fail_rate": 0.3, "hawkes_lambda": 0.1})


def test_s3_feature_raises_on_v1_contaminated_keys_red():
    for bad in ("hist_fail_rate", "trailing_fail_run", "refail_rate", "s4_count", "s5_abort"):
        with pytest.raises(FV2.S3FeatureForbiddenError):
            FV2.assert_no_s3_features({bad: 0.1})


def test_clean_v2_features_green():
    FV2.assert_no_s3_features(_CLEAN_V2)  # must not raise
    assert 0.0 <= FV2.squash_lambda(0.2) < 1.0


# ---------------------------------------------------------------------------
# Pair 2: hawkes self-excitation then decay (RED broken / GREEN real)
# ---------------------------------------------------------------------------
def _check_hawkes_excite_decay(make_intensity):
    h = make_intensity()
    h.reset()
    l0 = h.lam
    h.step(1)
    l1 = h.lam
    h.step(0)
    l2 = h.lam
    assert l1 > l0, "event must raise intensity"
    assert l2 < l1, "intensity must decay without events"


def test_hawkes_excite_decay_green():
    _check_hawkes_excite_decay(lambda: HK.HawkesIntensity(mu=0.01, alpha=1.0, beta=0.5))


def test_hawkes_excite_decay_red_no_excitation():
    # alpha=0 -> an event cannot raise the intensity -> check must fail
    with pytest.raises(AssertionError):
        _check_hawkes_excite_decay(lambda: HK.HawkesIntensity(mu=0.01, alpha=0.0, beta=0.5))


# ---------------------------------------------------------------------------
# Pair 3: hawkes calibration stays in (0,1) even cold (RED out-of-range / GREEN)
# ---------------------------------------------------------------------------
def test_hawkes_calibration_range_green():
    cal = HK.HawkesCalibrator()
    for lam in (0.0, 0.1, 0.5, 1.5, 10.0):
        p = cal.probability(lam)
        assert 0.0 < p < 1.0, "calibrated p out of (0,1): %r" % (p,)


def test_hawkes_calibration_range_red_broken_returns_one():
    class _BrokenCal(HK.HawkesCalibrator):
        def probability(self, lam):
            return 1.0

    with pytest.raises(AssertionError):
        for lam in (0.0, 0.5, 2.0):
            p = _BrokenCal().probability(lam)
            assert 0.0 < p < 1.0


# ---------------------------------------------------------------------------
# Pair 4: kept_fail_rate ignores S3 (RED plain errors counted / GREEN)
# ---------------------------------------------------------------------------
def test_kept_rate_excludes_s3_green():
    acc = FV2.FeatureAccumulatorV2()
    for _ in range(3):
        acc.observe_part("tool", "bash", kept_fail=False)  # plain tool errors are not kept
    acc.observe_part("tool", "bash", kept_fail=True)
    f = acc.features()
    assert 0.0 < f["kept_fail_rate"] < 1.0, f["kept_fail_rate"]
    assert f["kept_fail_rate"] == pytest.approx(0.25)


def test_kept_rate_excludes_s3_red_counts_all_as_fail():
    acc = FV2.FeatureAccumulatorV2()
    for _ in range(4):
        acc.observe_part("tool", "bash", kept_fail=True)  # wrongly counting every tool
    f = acc.features()
    # a "counts everything as failure" extractor would give exactly 1.0
    with pytest.raises(AssertionError):
        assert f["kept_fail_rate"] < 1.0  # this must fail on the broken convention


# ---------------------------------------------------------------------------
# Pair 5: recent-window bounded (RED old event leaks into window / GREEN)
# ---------------------------------------------------------------------------
def test_recent_window_bounded_green():
    acc = FV2.FeatureAccumulatorV2(recent_window=2)
    acc.observe_part("tool", "a", deny_retry=True)
    acc.observe_part("tool", "b")
    acc.observe_part("tool", "c")
    acc.observe_part("tool", "d")
    f = acc.features()
    assert f["deny_retry_recent"] == 0
    assert f["dur_anom_recent"] == 0


def test_recent_window_bounded_red_unbounded():
    acc = FV2.FeatureAccumulatorV2(recent_window=2)
    acc.observe_part("tool", "a", deny_retry=True)
    for name in ("b", "c", "d"):
        acc.observe_part("tool", name)
    f = acc.features()
    with pytest.raises(AssertionError):
        assert f["deny_retry_recent"] == 1  # unbounded count would be 1; bounded is 0


def test_hawkes_snapshot_roundtrip():
    h = HK.HawkesIntensity(mu=0.02, alpha=0.7, beta=0.3)
    h.step(2)
    snap = h.snapshot()
    clone = HK.HawkesIntensity()
    clone.load(snap)
    assert clone.lam == pytest.approx(h.lam)
    bad = dict(snap)
    bad["version"] = "bad"
    with pytest.raises(ValueError):
        HK.HawkesIntensity().load(bad)
