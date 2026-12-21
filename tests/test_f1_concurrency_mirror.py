# -*- coding: utf-8 -*-
"""W72-E: int-keyed Beta-Bernoulli mirror must equal the real F1Policy math.

Drives ``cui.f1.policy.F1Policy`` and ``IntKeyedBetaBernoulli`` with the SAME
random ``(features, hit)`` stream and asserts the predictive means agree to
``1e-12`` at each step.  This is the red-first-able faithfulness gate for using
the int mirror as a *performance* instrument (never a product estimator).
"""

from __future__ import annotations

import os
import random
import sys

_MODULE_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "modules", "模块14_崔判官系统")
)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.policy import F1Policy  # noqa: E402
from cui.f1.concurrency.int_estimator import (  # noqa: E402
    IntKeyedBetaBernoulli,
    bucket_index,
)


def _random_features(rng):
    return {
        "hist_fail_rate": round(rng.random(), 3),
        "trailing_fail_run": rng.randrange(0, 6),
        "recent_retry_count": rng.randrange(0, 4),
    }


def test_mirror_equals_policy_math():
    rng = random.Random(12345)
    policy = F1Policy()
    mirror = IntKeyedBetaBernoulli()
    for _ in range(3000):
        feats = _random_features(rng)
        hit = rng.random() < 0.25
        policy.observe(feats, hit)
        mirror.observe_int(bucket_index(feats), hit)
        mirror.recompute_qtable()
        p_real = policy.p(feats)
        p_mirror = mirror.probability_int(bucket_index(feats))
        assert abs(p_real - p_mirror) < 1e-12, (feats, p_real, p_mirror)


def test_mirror_covers_full_bucket_space():
    # every bucket reachable and seeded to the global prior (0.5) cold-start
    mirror = IntKeyedBetaBernoulli()
    assert abs(mirror.probability_int(0) - 0.5) < 1e-12
    assert abs(mirror.probability_int(47) - 0.5) < 1e-12


if __name__ == "__main__":
    test_mirror_equals_policy_math()
    test_mirror_covers_full_bucket_space()
    print("mirror tests OK")
