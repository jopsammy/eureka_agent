# -*- coding: utf-8 -*-
"""B4 observation codec — bucket id <-> feature table (shared by both sides).

The wire value between the decision process and the learner process is a single
int (zero-allocation on the hot path)::

    code = bucket_id * 2 + hit_bit

``bucket_id`` is the packed ``(kept_fail_rate, dur_anom_recent, hawkes_lambda)``
bucket index (``0..BUCKET_SPACE-1``).  :func:`bucket_id_from_features` computes it
**without** constructing the ``"i|j|k"`` string or the intermediate tuple used by
:func:`cui.f1.features_v2.bucket_key_v2`, so the decision hot path allocates only
the small int.  ``tests/test_f38b_w81_b4.py`` cross-checks the two encodings on a
dense feature grid (RED = a mismatch must raise).

The learner reconstructs the bucket's representative feature dict from the frozen
read-only :data:`cui.f1.live_learning._FEATURE_TABLE` (verified to map back to the
same bucket id); the Beta update is therefore exact.

Claim ceiling ``model-conditional`` (f38-b W81).
"""

from __future__ import annotations

import math

from ...features_v2 import (
    DUR_ANOM_EDGES,
    HAWKES_SQUASH_EDGES,
    KEPT_FAIL_RATE_EDGES,
    squash_lambda,
)
from ...live_learning import _FEATURE_TABLE, _bucket_id

_N_DUR = len(DUR_ANOM_EDGES) + 1
_N_HAWKES = len(HAWKES_SQUASH_EDGES) + 1

#: Number of q buckets (60 for the frozen v2 bucket spec).
BUCKET_SPACE = len(_FEATURE_TABLE)


def _as_float(value, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return default


def _bin_index(value: float, edges) -> int:
    idx = 0
    for edge in edges:
        if value < edge:
            break
        idx += 1
    return idx


def bucket_id_from_features(features) -> int:
    """Packed v2 bucket id in ``0..BUCKET_SPACE-1`` (no string/tuple allocation)."""

    rate = _as_float(features.get("kept_fail_rate"), 0.0)
    if rate < 0.0:
        rate = 0.0
    elif rate > 1.0:
        rate = 1.0
    dur = _as_float(features.get("dur_anom_recent"), 0.0)
    lam = _as_float(features.get("hawkes_lambda"), 0.0)
    i = _bin_index(rate, KEPT_FAIL_RATE_EDGES)
    j = _bin_index(dur, DUR_ANOM_EDGES)
    k = _bin_index(squash_lambda(lam), HAWKES_SQUASH_EDGES)
    return _bucket_id(i, j, k)


def encode_observation(features, hit: bool) -> int:
    return int(bucket_id_from_features(features)) * 2 + (1 if hit else 0)


def decode_observation(code: int):
    """Returns ``(bucket_id, hit_bit)``."""

    return int(code) >> 1, bool(int(code) & 1)


def feature_for_bucket(bucket_id: int):
    """Read-only representative feature dict for a bucket id (learner side)."""

    return _FEATURE_TABLE[int(bucket_id)]


__all__ = [
    "BUCKET_SPACE",
    "bucket_id_from_features",
    "encode_observation",
    "decode_observation",
    "feature_for_bucket",
]
