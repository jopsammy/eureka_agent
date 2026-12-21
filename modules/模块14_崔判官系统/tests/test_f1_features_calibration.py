# -*- coding: utf-8 -*-
"""F1 feature-extraction + calibration red-first tests (W63)."""

from __future__ import annotations

import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.f1.calibration import (  # noqa: E402
    fit_isotonic,
    fit_platt,
    forward_slope,
    isotonic_predict,
    platt_predict,
)
from cui.f1.features import FeatureAccumulator, validate_features  # noqa: E402
from cui_validation import LeakageError  # noqa: E402


# ---------------------------------------------------------------------------
# Pair 1: value-quantity feature is rejected (RED) / clean passes (GREEN)
# ---------------------------------------------------------------------------
def test_feature_value_key_red():
    with pytest.raises(LeakageError):
        validate_features({"hist_fail_rate": 0.2, "edit_size": 100})


def test_feature_clean_green():
    out = validate_features({"hist_fail_rate": 0.2, "trailing_fail_run": 1})
    assert out["hist_fail_rate"] == 0.2


# ---------------------------------------------------------------------------
# Pair 2: trailing fail run resets on success (GREEN) / a non-resetting
# accumulator would fail the same predicate (RED).
# ---------------------------------------------------------------------------
def _assert_run_resets(acc: FeatureAccumulator):
    acc.observe_part("tool", tool_name="bash", failed=True)
    acc.observe_part("tool", tool_name="bash", failed=True)
    assert acc.features()["trailing_fail_run"] == 2
    acc.observe_part("tool", tool_name="bash", failed=False)
    assert acc.features()["trailing_fail_run"] == 0, "success must reset the trailing run"


def test_trailing_run_green_resets():
    _assert_run_resets(FeatureAccumulator())


def test_trailing_run_red_catches_no_reset():
    class _NoReset(FeatureAccumulator):
        def observe_part(self, part_kind, *, tool_name=None, failed=False, ts=0.0):
            # deliberately fail to reset the trailing run on success
            self._hist_len += 1
            if part_kind != "tool":
                return
            self._n_tool += 1
            self._tool_names.append(tool_name or "?")
            if failed:
                self._n_fail += 1
                self._trailing_run += 1
                self._last_failed = 1
                self._last_fail_ts = float(ts)
            # BUG: does not reset _trailing_run / _last_failed on success

    with pytest.raises(AssertionError):
        _assert_run_resets(_NoReset())


def test_hist_fail_rate_and_retry_counts():
    acc = FeatureAccumulator()
    acc.observe_part("tool", tool_name="bash", failed=True)
    acc.observe_part("tool", tool_name="bash", failed=False)
    acc.observe_part("tool", tool_name="bash", failed=True)
    feats = acc.features(now_ts=10_000.0)
    assert feats["n_prior_tool"] == 3
    assert feats["hist_fail_rate"] == pytest.approx(2 / 3)
    # recent window sees two prior 'bash' before the last -> 2 repeats
    assert feats["recent_retry_count"] == 2


# ---------------------------------------------------------------------------
# Pair 3: isotonic monotonicity (GREEN on decreasing data) / raw decreasing is
# NOT monotone (RED) -> the guard can catch a non-monotone map.
# ---------------------------------------------------------------------------
def _assert_monotone_nondec(values):
    for left, right in zip(values, values[1:]):
        assert left <= right + 1e-12, "map is not non-decreasing: %r > %r" % (left, right)


def test_isotonic_green_monotone_on_decreasing_data():
    xs = [0.1, 0.3, 0.5, 0.7, 0.9]
    ys = [1, 1, 0, 0, 0]  # decreasing relationship
    knots = fit_isotonic(xs, ys)
    _assert_monotone_nondec(knots["fitted"])


def test_isotonic_red_raw_not_monotone():
    ys = [1, 1, 0, 0, 0]
    with pytest.raises(AssertionError):
        _assert_monotone_nondec(ys)


def test_isotonic_predict_stays_in_unit_interval():
    knots = fit_isotonic([0.0, 0.5, 1.0], [0, 1, 1])
    preds = isotonic_predict(knots, [-1.0, 0.25, 0.75, 2.0])
    assert all(0.0 <= p <= 1.0 for p in preds)


# ---------------------------------------------------------------------------
# Pair 4: forward slope detects inversion (GREEN calibrated ~1 / RED inverted<0)
# ---------------------------------------------------------------------------
def _assert_slope_positive(slope):
    assert slope > 0.5, "forward slope must be positive-ish for a sane map: %r" % (slope,)


def test_forward_slope_green_calibrated():
    p = [0.05, 0.15, 0.35, 0.6, 0.85, 0.95] * 50
    y = [1 if (i * 7) % 100 < int(pp * 100) else 0 for i, pp in enumerate(p)]
    _assert_slope_positive(forward_slope(p, y))


def test_forward_slope_red_detects_inversion():
    p = [0.05, 0.15, 0.35, 0.6, 0.85, 0.95] * 50
    y = [1 if (i * 7) % 100 < int(pp * 100) else 0 for i, pp in enumerate(p)]
    inverted = [1.0 - v for v in p]
    with pytest.raises(AssertionError):
        _assert_slope_positive(forward_slope(inverted, y))


# ---------------------------------------------------------------------------
# Platt sanity
# ---------------------------------------------------------------------------
def test_platt_fit_shape_and_range():
    p = [0.05, 0.2, 0.4, 0.6, 0.8, 0.95] * 40
    y = [1 if (i % 10) < (pp * 10) else 0 for i, pp in enumerate(p)]
    model = fit_platt(p, y)
    out = platt_predict(model, p)
    assert all(0.0 <= v <= 1.0 for v in out)
