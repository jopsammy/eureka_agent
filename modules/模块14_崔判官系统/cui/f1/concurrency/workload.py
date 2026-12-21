# -*- coding: utf-8 -*-
"""Deterministic mock replay for the W72-E concurrency laboratory.

A :class:`Workload` is a fixed, seed-reproducible kernel-step trace:

* ``buckets[i]`` — packed integer bucket (0..47) of the observable features the
  decision sees at step *i* (matches :func:`cui.f1.features.bucket_key`).
* ``hits[i]`` — the ``y in {0,1}`` outcome the *learning* thread observes for
  step *i* (a sparse proxy-signal arrival; default ~5%).
* ``canonical_features[bucket]`` — a representative feature dict per bucket so the
  **native** ``F1Policy.p(features)`` path can run on the exact same trace.

Nothing here touches a real kernel / bridge / DB; it is a replay canvas
(``real_stack=False``).  Layout is chosen so the hot path only touches
small-int-cached values (buckets 0..47, hits 0/1).
"""

from __future__ import annotations

import os
import sys
from array import array
from typing import Iterator

_MODULE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from .int_estimator import BUCKET_SPACE, bucket_index  # noqa: E402

# Representative feature value per bin index (edge-interior so bucketing is stable).
_RATE_VALS = (0.05, 0.25, 0.50, 0.80)   # 4 hist_fail_rate bins
_RUN_VALS = (0, 1, 2, 3)                # 4 trailing_fail_run bins
_RETRY_VALS = (0, 1, 2)                 # 3 recent_retry_count bins


class Workload:
    """Immutable-ish replay trace (arrays + canonical feature dicts)."""

    __slots__ = ("n", "buckets", "hits", "canonical_features", "seed", "hit_rate")

    def __init__(
        self,
        n: int,
        buckets: array,
        hits: array,
        canonical_features: list,
        *,
        seed: int,
        hit_rate: float,
    ) -> None:
        self.n = n
        self.buckets = buckets
        self.hits = hits
        self.canonical_features = canonical_features
        self.seed = seed
        self.hit_rate = hit_rate

    def __len__(self) -> int:
        return self.n

    def index_pairs(self) -> Iterator[tuple[int, int]]:
        """Yield ``(bucket, hit)`` for every step (allocates one tuple per step)."""

        buckets = self.buckets
        hits = self.hits
        for i in range(self.n):
            yield buckets[i], hits[i]

    def slice(self, start: int, length: int) -> "Workload":
        end = min(self.n, start + length)
        return Workload(
            end - start,
            self.buckets[start:end],
            self.hits[start:end],
            self.canonical_features,
            seed=self.seed,
            hit_rate=self.hit_rate,
        )


def _build_canonical_features() -> list:
    feats = [None] * BUCKET_SPACE
    for i in range(4):
        for j in range(4):
            for l in range(3):
                k = (i * 4 + j) * 3 + l
                d = {
                    "hist_fail_rate": _RATE_VALS[i],
                    "trailing_fail_run": _RUN_VALS[j],
                    "recent_retry_count": _RETRY_VALS[l],
                }
                # sanity: the representative dict must land in bucket k
                assert bucket_index(d) == k, (k, bucket_index(d), d)
                feats[k] = d
    return feats


_CANONICAL = _build_canonical_features()


def make_workload(n: int, seed: int = 20261201, hit_rate: float = 0.05) -> Workload:
    """Build a deterministic replay trace of length ``n``."""

    import random

    rng = random.Random(seed)
    buckets = array("b", bytes(n))
    hits = array("b", bytes(n))
    # Skew the bucket distribution toward low-failure bins (realistic: most
    # steps are healthy), but keep all 48 buckets reachable.
    rate_idx = (0, 0, 1, 2)        # weights: bin0 x2
    run_idx = (0, 0, 0, 1, 2, 3)   # weights: bin0 x3
    retry_idx = (0, 0, 1, 2)       # weights: bin0 x2
    ri_mod = len(rate_idx)
    run_mod = len(run_idx)
    ret_mod = len(retry_idx)
    for i in range(n):
        i_ = rate_idx[rng.randrange(ri_mod)]
        j_ = run_idx[rng.randrange(run_mod)]
        l_ = retry_idx[rng.randrange(ret_mod)]
        buckets[i] = (i_ * 4 + j_) * 3 + l_
        hits[i] = 1 if rng.random() < hit_rate else 0
    return Workload(
        n,
        buckets,
        hits,
        _CANONICAL,
        seed=seed,
        hit_rate=hit_rate,
    )


__all__ = ["Workload", "make_workload", "BUCKET_SPACE"]
