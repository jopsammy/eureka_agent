# -*- coding: utf-8 -*-
"""Layered Beta-Bernoulli estimator (F1_SPEC §5 candidate A — recommended).

Model
-----
Each discrete bucket ``k`` keeps Beta pseudo-counts ``(a_k, b_k)`` (successes /
failures) plus one global Beta ``(g_a, g_b)`` that acts as the hierarchical
prior.  The posterior predictive mean for a bucket shrinks toward the global mean
with strength ``kappa``:

    global_mean = (g_a + prior_a) / (g_a + g_b + prior_a + prior_b)
    q(k)        = (a_k + kappa * global_mean) / (a_k + b_k + kappa)

This is the standard shrink-to-prior form of the spec's
``q = (a + kappa * a_g) / (a + b + kappa)`` with ``a_g`` read as the *global
posterior mean rate* (a rate, not a raw count) — the well-defined reading.

Online update for one observation ``y in {0,1}`` with forgetting weight
``lam in (0,1]`` (spec §5: ``a <- a + lam*y``, ``b <- b + lam*(1-y)``; ``lam=1``
is the no-forgetting default)::

    a_k += lam * y ;  b_k += lam * (1 - y)        (bucket)
    g_a += lam * y ;  g_b += lam * (1 - y)        (global)

Everything is constant time; cold-start (empty bucket) returns ``global_mean``
which falls back to the symmetric global prior ``0.5`` when nothing is observed.
"""

from __future__ import annotations

from typing import Any, Iterable, Mapping

VERSION = "f1-beta-bernoulli/1.0.0"
_EMPTY_PRIOR = (1.0, 1.0)  # Beta(1, 1) == uniform


def _clip01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


class LayeredBetaBernoulli:
    """Layered Beta-Bernoulli with hierarchical shrinkage to a global rate.

    Parameters
    ----------
    kappa:
        Shrinkage strength (prior pseudo-count) pulling each bucket toward the
        global mean.  Larger => stronger pooling.
    lam:
        Per-observation forgetting weight in ``(0, 1]``; ``1.0`` = no forgetting.
    global_prior:
        ``(a, b)`` symmetric-ish Beta prior for the global rate (default
        ``Beta(1, 1)``).  Prevents ``0/0`` cold-start.
    """

    __slots__ = ("kappa", "lam", "_g_a", "_g_b", "_prior_a", "_prior_b", "_buckets")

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
        self._buckets: dict[Any, list[float]] = {}

    # -- inference -------------------------------------------------------
    def global_mean(self) -> float:
        denom = self._g_a + self._g_b + self._prior_a + self._prior_b
        return (self._g_a + self._prior_a) / denom

    def probability(self, key: Any) -> float:
        """Posterior predictive mean for a bucket key (pure, O(1))."""

        gm = self.global_mean()
        counts = self._buckets.get(key)
        if counts is None:
            return _clip01(gm)
        a, b = counts
        q = (a + self.kappa * gm) / (a + b + self.kappa)
        return _clip01(q)

    # -- update ----------------------------------------------------------
    def observe(self, key: Any, hit: bool) -> None:
        y = 1.0 if hit else 0.0
        counts = self._buckets.get(key)
        if counts is None:
            counts = [0.0, 0.0]
            self._buckets[key] = counts
        counts[0] += self.lam * y
        counts[1] += self.lam * (1.0 - y)
        self._g_a += self.lam * y
        self._g_b += self.lam * (1.0 - y)

    # -- persistence -----------------------------------------------------
    def snapshot(self) -> dict[str, Any]:
        return {
            "version": VERSION,
            "kappa": self.kappa,
            "lam": self.lam,
            "global_prior": [self._prior_a, self._prior_b],
            "global_counts": [self._g_a, self._g_b],
            "bucket_counts": {str(k): [a, b] for k, (a, b) in self._buckets.items()},
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != VERSION:
            raise ValueError(
                "incompatible snapshot version: %r (expected %r)"
                % (None if not isinstance(snap, Mapping) else snap.get("version"), VERSION)
            )
        self.kappa = float(snap["kappa"])
        self.lam = float(snap["lam"])
        pa, pb = snap["global_prior"]
        self._prior_a, self._prior_b = float(pa), float(pb)
        ga, gb = snap["global_counts"]
        self._g_a, self._g_b = float(ga), float(gb)
        self._buckets = {
            k: [float(v[0]), float(v[1])]
            for k, v in snap["bucket_counts"].items()
        }

    # -- introspection ---------------------------------------------------
    def n_buckets(self) -> int:
        return len(self._buckets)

    def bucket_trials(self, key: Any) -> float:
        counts = self._buckets.get(key)
        return 0.0 if counts is None else counts[0] + counts[1]

    def iter_nonempty_keys(self) -> Iterable[Any]:
        return self._buckets.keys()


__all__ = ["VERSION", "LayeredBetaBernoulli"]
