# -*- coding: utf-8 -*-
"""W72-E: hot-path allocation gate.

* Native ``F1Policy.p`` allocates (validate_features dict copy + bucket_key_str)
  -> must be clearly > 0 bytes/step.
* The bucketized decision read + SPSC ring push must be ~zero-allocation
  (the claim B3 rests on).
"""

from __future__ import annotations

import os
import sys

_MODULE_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "modules", "模块14_崔判官系统")
)
if _MODULE_ROOT not in sys.path:
    sys.path.insert(0, _MODULE_ROOT)

from cui.f1.concurrency.bench import measure_alloc_per_step  # noqa: E402
from cui.f1.concurrency.int_estimator import IntKeyedBetaBernoulli, bucket_index  # noqa: E402
from cui.f1.concurrency.ring import SPSCRing  # noqa: E402
from cui.f1.policy import F1Policy  # noqa: E402


def _feats():
    return {"hist_fail_rate": 0.5, "trailing_fail_run": 1, "recent_retry_count": 0}


def test_native_p_allocates():
    pol = F1Policy()
    feats = _feats()
    b = measure_alloc_per_step(lambda: pol.p(feats), iters=200)
    assert b > 100.0, "native p() should allocate hundreds of bytes, got %r" % b


def test_int_decide_and_ring_push_zero_alloc():
    est = IntKeyedBetaBernoulli()
    qt = est.qtable()
    ring = SPSCRing(8192)
    packed = 5
    # Three-tier allocation story:
    #   native p()                 ~850 B/step  (dict copy + string key)
    #   raw features -> bucket int  ~48 B/step   (float() boxing, no dict/string)
    #   precomputed bucket -> q     ~0 B/step    (the B3 hot path; bucket ints
    #                                             are computed once for the replay
    #                                             trace, exactly like a replayed
    #                                             kernel-DB step stream)
    from array import array

    buckets = array("b", [5] * 512)
    b_pre = measure_alloc_per_step(lambda: qt[buckets[0]], iters=200)
    assert b_pre < 8.0, "precomputed-bucket decision read must be ~0-alloc, got %r" % b_pre

    b_raw = measure_alloc_per_step(lambda: qt[bucket_index(_feats())], iters=200)
    assert b_raw < 120.0, "raw-feature bucketing should be far below native, got %r" % b_raw

    def step():
        q = qt[buckets[0]]
        ring.try_push(packed)
        return q

    b2 = measure_alloc_per_step(step, iters=200)
    assert b2 < 16.0, "B3 decide+ring-push hot path must be ~0-alloc, got %r" % b2


if __name__ == "__main__":
    test_native_p_allocates()
    test_int_decide_and_ring_push_zero_alloc()
    print("alloc tests OK")
