# -*- coding: utf-8 -*-
"""Integer-keyed Beta-Bernoulli *performance mirror* (W72-E).

Why this exists
---------------
:class:`cui.f1.beta_bernoulli.LayeredBetaBernoulli` keys buckets by the *string*
``"i|j|l"`` produced by :func:`cui.f1.features.bucket_key_str`.  That string is a
fresh allocation on every hot-path call (plus ``validate_features`` copies the
feature dict).  For the decoupled architectures we want the decision hot path to
be allocation-free and to avoid dict/string work, so we precompute a **packed
integer bucket index** and key the same math on a fixed-size list.

Faithfulness
------------
The per-bucket update/predictive formulas are **identical** to
``LayeredBetaBernoulli``; only the key representation (int 0..47 vs ``"i|j|l"``)
and the q-caching differ.  ``tests/test_f1_concurrency_mirror.py`` drives both
with the same random observation stream and asserts the predictive means agree
to ``1e-12`` at every step.  The int mirror must never be treated as a product
estimator; it is a benchmark instrument.

Bucket layout (must match :func:`cui.f1.features.bucket_key`)
------------------------------------------------------------
``hist_fail_rate`` -> 4 bins (edges 0.15/0.35/0.60)
``trailing_fail_run`` -> 4 bins (edges 1/2/3)
``recent_retry_count`` -> 3 bins (edges 1/2)
=> ``bucket = (i * 4 + j) * 3 + l``  in ``0..47`` (== ``features.BUCKET_SPACE``).
"""

from __future__ import annotations

import os
import sys
from typing import Any, Mapping

_MODULE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from cui.f1.features import (  # noqa: E402
    BUCKET_SPACE,  # noqa: F401  (re-exported, == 48)
    HIST_FAIL_RATE_EDGES,
    RECENT_RETRY_EDGES,
    TRAILING_FAIL_RUN_EDGES,
)

VERSION = "f1-int-beta-bernoulli/1.0.0"

_N_EDGES_I = len(HIST_FAIL_RATE_EDGES)
_N_EDGES_J = len(TRAILING_FAIL_RUN_EDGES)

_EMPTY_PRIOR = (1.0, 1.0)


def _clip01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def _bin_index(value: float, edges: tuple[float, ...]) -> int:
    idx = 0
    for edge in edges:
        if value < edge:
            break
        idx += 1
    return idx


def _as_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        v = float(value)
        if v == v and v not in (float("inf"), float("-inf")):
            return v
    return default


def bucket_index(features: Mapping[str, Any]) -> int:
    """Map the three bucketable features to a packed int 0..47 (no string/dict copy)."""

    rate = _as_float(features.get("hist_fail_rate"), 0.0)
    if rate < 0.0:
        rate = 0.0
    elif rate > 1.0:
        rate = 1.0
    run = _as_float(features.get("trailing_fail_run"), 0.0)
    retry = _as_float(features.get("recent_retry_count"), 0.0)
    i = _bin_index(rate, HIST_FAIL_RATE_EDGES)
    j = _bin_index(run, TRAILING_FAIL_RUN_EDGES)
    l = _bin_index(retry, RECENT_RETRY_EDGES)  # noqa: E741 (intentional single-letter parity with features)
    return (i * 4 + j) * 3 + l


class IntKeyedBetaBernoulli:
    """Fixed-array Beta-Bernoulli with a per-bucket cached predictive mean ``q``."""

    __slots__ = (
        "kappa",
        "lam",
        "_g_a",
        "_g_b",
        "_prior_a",
        "_prior_b",
        "_a",
        "_b",
        "_q",
    )

    def __init__(
        self,
        *,
        kappa: float = 20.0,
        lam: float = 1.0,
        global_prior: tuple[float, float] = _EMPTY_PRIOR,
    ) -> None:
        if not (kappa > 0.0):
            raise ValueError("kappa must be > 0")
        if not (0.0 < lam <= 1.0):
            raise ValueError("lam must be in (0, 1]")
        pa, pb = float(global_prior[0]), float(global_prior[1])
        if pa <= 0.0 or pb <= 0.0:
            raise ValueError("global_prior entries must be > 0")
        self.kappa = float(kappa)
        self.lam = float(lam)
        self._prior_a = pa
        self._prior_b = pb
        self._g_a = 0.0
        self._g_b = 0.0
        self._a = [0.0] * BUCKET_SPACE
        self._b = [0.0] * BUCKET_SPACE
        self._q = [0.0] * BUCKET_SPACE
        self.recompute_qtable()

    # -- inference -------------------------------------------------------
    def global_mean(self) -> float:
        return (self._g_a + self._prior_a) / (
            self._g_a + self._g_b + self._prior_a + self._prior_b
        )

    def probability_int(self, k: int) -> float:
        """Cached posterior predictive mean for packed bucket ``k`` (pure read)."""

        return self._q[k]

    def qtable(self) -> list:
        """Return the live cached q-table (decision thread reads it read-only)."""

        return self._q

    # -- update (learning thread) ----------------------------------------
    def observe_int(self, k: int, hit: bool) -> None:
        y = 1.0 if hit else 0.0
        self._a[k] += self.lam * y
        self._b[k] += self.lam * (1.0 - y)
        self._g_a += self.lam * y
        self._g_b += self.lam * (1.0 - y)

    def recompute_qtable(self) -> None:
        """Publish ``q`` for every bucket (cheap: ``BUCKET_SPACE`` divisions)."""

        gm = self.global_mean()
        kappa = self.kappa
        a_arr = self._a
        b_arr = self._b
        q_arr = self._q
        for k in range(BUCKET_SPACE):
            a = a_arr[k]
            q = (a + kappa * gm) / (a + b_arr[k] + kappa)
            if q < 0.0:
                q = 0.0
            elif q > 1.0:
                q = 1.0
            q_arr[k] = q

    # -- persistence (mirror of LayeredBetaBernoulli snapshot) -----------
    def snapshot(self) -> dict:
        return {
            "version": VERSION,
            "kappa": self.kappa,
            "lam": self.lam,
            "global_prior": [self._prior_a, self._prior_b],
            "global_counts": [self._g_a, self._g_b],
            "a": list(self._a),
            "b": list(self._b),
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != VERSION:
            raise ValueError("incompatible int-estimator snapshot: %r" % (snap,))
        self.kappa = float(snap["kappa"])
        self.lam = float(snap["lam"])
        pa, pb = snap["global_prior"]
        self._prior_a, self._prior_b = float(pa), float(pb)
        ga, gb = snap["global_counts"]
        self._g_a, self._g_b = float(ga), float(gb)
        self._a = [float(x) for x in snap["a"]]
        self._b = [float(x) for x in snap["b"]]
        self.recompute_qtable()


__all__ = [
    "VERSION",
    "BUCKET_SPACE",
    "IntKeyedBetaBernoulli",
    "bucket_index",
]
