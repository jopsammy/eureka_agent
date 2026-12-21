# -*- coding: utf-8 -*-
"""W74 signal-layer-v2: policy_v2 + f1_strategy v2-switch red-first tests."""

from __future__ import annotations

import importlib
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from cui.f1 import features_v2 as FV2  # noqa: E402

fs = importlib.import_module("cui.f1_strategy")

_CLEAN = {
    "hist_len": 2, "n_prior_tool": 1, "kept_fail_rate": 0.25,
    "kept_trailing_run": 0, "deny_retry_recent": 0, "dur_anom_recent": 0,
    "hawkes_lambda": 0.1,
}


# ---------------------------------------------------------------------------
# Pair 1: v2 policy rejects S3 / S4 / S5 feature keys (RED) but accepts clean
# ---------------------------------------------------------------------------
def test_v2_policy_rejects_s3_feature_red():
    with pytest.raises(FV2.S3FeatureForbiddenError):
        F1PolicyV2().p({"s3_fail_rate": 0.4, "hawkes_lambda": 0.1})


def test_v2_policy_accepts_clean_green():
    q = F1PolicyV2().p(_CLEAN)
    assert 0.0 <= q <= 1.0


# ---------------------------------------------------------------------------
# Pair 2: online update direction (RED inverted / GREEN real)
# ---------------------------------------------------------------------------
class _BrokenInverted(F1PolicyV2):
    def observe(self, features, hit):
        super().observe(features, not hit)


def _assert_hit_increases(policy):
    before = policy.p(_CLEAN)
    policy.observe(_CLEAN, True)
    after = policy.p(_CLEAN)
    assert after > before, "a hit must increase q: %r -> %r" % (before, after)


def test_v2_update_direction_red_inverted_fails():
    with pytest.raises(AssertionError):
        _assert_hit_increases(_BrokenInverted())


def test_v2_update_direction_green_real():
    _assert_hit_increases(F1PolicyV2())


# ---------------------------------------------------------------------------
# Pair 3: snapshot round-trip (GREEN) / version mismatch (RED)
# ---------------------------------------------------------------------------
def test_v2_snapshot_roundtrip_green():
    p = F1PolicyV2()
    for _ in range(5):
        p.observe(_CLEAN, True)
    snap = p.snapshot()
    assert snap["version"] == F1PolicyV2.VERSION
    assert "hawkes_calibration" in snap
    clone = F1PolicyV2()
    clone.load(snap)
    assert clone.p(_CLEAN) == pytest.approx(p.p(_CLEAN))


def test_v2_snapshot_version_mismatch_red():
    snap = dict(F1PolicyV2().snapshot())
    snap["version"] = "f1-policy-v2/0.0.0-bad"
    with pytest.raises(ValueError):
        F1PolicyV2().load(snap)


# ---------------------------------------------------------------------------
# Pair 4: p is pure / deterministic (RED impure / GREEN pure)
# ---------------------------------------------------------------------------
def test_v2_p_is_pure_green():
    p = F1PolicyV2()
    for _ in range(3):
        p.observe(_CLEAN, True)
    a = p.p(_CLEAN)
    b = p.p(_CLEAN)
    assert a == b


def test_v2_p_is_pure_red_impure():
    class _Impure(F1PolicyV2):
        def __init__(self):
            super().__init__()
            self._n = 0

        def p(self, features):
            self._n += 1
            return min(0.99, 0.1 + 0.01 * self._n)

    p = _Impure()
    a = p.p(_CLEAN)
    b = p.p(_CLEAN)
    with pytest.raises(AssertionError):
        assert a == b  # an impure p() must fail the purity assertion


# ---------------------------------------------------------------------------
# f1_strategy v2 switch: default OFF, env/flag switch, v1 rollback intact
# ---------------------------------------------------------------------------
def test_strategy_default_off(monkeypatch):
    monkeypatch.delenv(fs.V2_ENV, raising=False)
    assert fs._resolve_use_v2(None) is False
    monkeypatch.setenv(fs.V2_ENV, "1")
    assert fs._resolve_use_v2(None) is True
    # explicit arg always wins over env
    assert fs._resolve_use_v2(False) is False
    assert fs._resolve_use_v2(True) is True


def _write_snap(tmp_path, snap):
    path = tmp_path / "snap.json"
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(snap, fh)
    return str(path)


def test_strategy_v2_loads_v2_policy(tmp_path):
    snap = F1PolicyV2().snapshot()
    path = _write_snap(tmp_path, snap)
    arm = fs.load_f1_policy(path, use_v2=True)
    assert arm.VERSION == F1PolicyV2.VERSION


def test_strategy_v1_rollback_loads_v1_policy(tmp_path):
    snap = F1Policy().snapshot()
    path = _write_snap(tmp_path, snap)
    arm = fs.load_f1_policy(path, use_v2=False)
    assert arm.VERSION == F1Policy.VERSION


def test_strategy_v2_snapshot_rejected_by_v1_red(tmp_path):
    # loading a v2 snapshot through the v1 path must fail-closed (rollback safety)
    snap = F1PolicyV2().snapshot()
    path = _write_snap(tmp_path, snap)
    with pytest.raises(fs.F1Unavailable):
        fs.load_f1_policy(path, use_v2=False)
