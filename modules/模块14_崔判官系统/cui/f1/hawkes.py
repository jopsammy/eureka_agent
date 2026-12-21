# -*- coding: utf-8 -*-
"""Hawkes self-exciting intensity + ``lambda -> p`` calibration (W74 signal-v2).

Representation (W72-B §3 (c), the human-intuition formalisation "repeat => stronger")
----------------------------------------------------------------------------------
Self-exciting point-process intensity, *recursive* O(1)::

    lambda_t = mu + sum_i alpha * exp(-beta * (t - t_i))
             = mu + (lambda_{t-1} - mu) * e^{-beta} + alpha * n_t

* ``mu``     baseline arrival rate (background).
* ``alpha``  excitation gain: one event raises ``lambda`` by ``alpha``.
* ``beta``   exponential memory decay (per step); ``e^{-beta}`` is the retention.
* ``n_t``    number of events observed at the *previous* step (causal: strictly
             before the current step, so no future signal leaks).

The recursive form is exactly the discretised Hawkes kernel with an exponential
decay; updating it is a single fused multiply-add (constant time, constant memory).

``lambda -> p`` mapping and calibration
--------------------------------------
Two layers, both pure and O(1) at inference::

    squash_lambda(lam)   = lam / (1 + lam)          # monotone [0,1) prior map
    HawkesCalibrator     = binned-Beta calibration   # fit(lambda) -> calibrated p

``HawkesCalibrator`` discretises ``lambda`` into equal-width bins and keeps online
Beta counts per bin (shrunk toward a global rate) — a calibration of the raw
intensity into an actual arrival probability, updated once per observation (the
learning thread), never on the hot ``p`` path.

Claim ceiling ``model-conditional``.  Pure stdlib; no IO; no state mutated by the
inference callers (``HawkesCalibrator.probability`` / ``squash_lambda``).
"""

from __future__ import annotations

import math
from typing import Any, Mapping

VERSION = "f1-hawkes/1.0.0"

DEFAULT_MU = 0.05
DEFAULT_ALPHA = 0.8
DEFAULT_BETA = 0.5


def squash_lambda(lam: float) -> float:
    """Monotone squash of a raw intensity into ``[0, 1)`` (``lam/(1+lam)``)."""

    try:
        v = float(lam)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(v) or v <= 0.0:
        return 0.0
    return v / (1.0 + v)


class HawkesIntensity:
    """Recursive O(1) self-exciting intensity ``lambda_t``.

    ``step(n_events)`` advances one kernel step using the number of events seen at
    the *previous* step (causal).  ``lam`` is the current intensity.  Frozen
    parameters ``mu/alpha/beta`` are given initial values and may be calibrated
    externally (or left fixed); the recursion itself never changes them.
    """

    __slots__ = ("mu", "alpha", "beta", "_decay", "_lam")

    def __init__(
        self,
        mu: float = DEFAULT_MU,
        alpha: float = DEFAULT_ALPHA,
        beta: float = DEFAULT_BETA,
    ) -> None:
        mu = float(mu)
        alpha = float(alpha)
        beta = float(beta)
        if not (mu >= 0.0):
            raise ValueError("mu must be >= 0")
        if not (alpha >= 0.0):
            raise ValueError("alpha must be >= 0")
        if not (beta > 0.0):
            raise ValueError("beta must be > 0")
        self.mu = mu
        self.alpha = alpha
        self.beta = beta
        self._decay = math.exp(-beta)
        self._lam = mu

    def reset(self, lam: float | None = None) -> None:
        self._lam = self.mu if lam is None else max(0.0, float(lam))

    @property
    def lam(self) -> float:
        return self._lam

    def step(self, n_events: int = 0) -> float:
        """Advance one step; ``n_events`` = events at the previous step (causal)."""

        n = float(n_events) if n_events else 0.0
        lam = self.mu + (self._lam - self.mu) * self._decay + self.alpha * n
        if lam < 0.0:
            lam = 0.0
        self._lam = lam
        return lam

    def snapshot(self) -> dict:
        return {
            "version": VERSION,
            "mu": self.mu,
            "alpha": self.alpha,
            "beta": self.beta,
            "lam": self._lam,
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != VERSION:
            raise ValueError(
                "incompatible HawkesIntensity snapshot: %r (expected %r)"
                % (None if not isinstance(snap, Mapping) else snap.get("version"), VERSION)
            )
        self.mu = float(snap["mu"])
        self.alpha = float(snap["alpha"])
        self.beta = float(snap["beta"])
        if not (self.beta > 0.0):
            raise ValueError("beta must be > 0")
        self._decay = math.exp(-self.beta)
        self._lam = float(snap.get("lam", self.mu))


class HawkesCalibrator:
    """Binned-Beta calibration of a raw intensity ``lambda`` into ``p``.

    ``lambda`` is clipped to ``[0, lam_max]`` and discretised into ``n_bins``
    equal-width bins.  Each bin keeps Beta pseudo-counts shrunk toward a global
    mean with strength ``kappa`` (same shrink form as the layered Beta-Bernoulli):

        p(bin) = (a_b + kappa * g) / (a_b + b_b + kappa),   g = global mean rate

    Cold-start (empty bin) returns ``g`` (which is the base rate; ``0.5`` before any
    observation).  ``observe(lam, hit)`` is one online update (learning thread).
    """

    VERSION = "f1-hawkes-calib/1.0.0"

    __slots__ = ("n_bins", "lam_max", "kappa", "_prior", "_g_a", "_g_b", "_bins")

    def __init__(
        self,
        *,
        n_bins: int = 8,
        lam_max: float = 2.0,
        kappa: float = 20.0,
        global_prior: tuple[float, float] = (1.0, 1.0),
    ) -> None:
        if int(n_bins) < 2:
            raise ValueError("n_bins must be >= 2")
        if not (lam_max > 0.0):
            raise ValueError("lam_max must be > 0")
        if not (kappa > 0.0):
            raise ValueError("kappa must be > 0")
        pa, pb = float(global_prior[0]), float(global_prior[1])
        if pa <= 0.0 or pb <= 0.0:
            raise ValueError("global_prior entries must be > 0")
        self.n_bins = int(n_bins)
        self.lam_max = float(lam_max)
        self.kappa = float(kappa)
        self._prior = (pa, pb)
        self._g_a = 0.0
        self._g_b = 0.0
        self._bins: dict[int, list[float]] = {}

    def _bin(self, lam: float) -> int:
        v = float(lam)
        if v <= 0.0:
            return 0
        idx = int((v / self.lam_max) * self.n_bins)
        if idx >= self.n_bins:
            return self.n_bins - 1
        if idx < 0:
            return 0
        return idx

    def global_mean(self) -> float:
        pa, pb = self._prior
        return (self._g_a + pa) / (self._g_a + self._g_b + pa + pb)

    def probability(self, lam: float) -> float:
        """Calibrated arrival probability for intensity ``lam`` (pure, O(1))."""

        g = self.global_mean()
        counts = self._bins.get(self._bin(lam))
        if counts is None:
            return _clip01(g)
        a, b = counts
        return _clip01((a + self.kappa * g) / (a + b + self.kappa))

    # alias: explicit "lambda -> p" name
    lam_to_p = probability

    def observe(self, lam: float, hit: bool) -> None:
        y = 1.0 if hit else 0.0
        key = self._bin(lam)
        counts = self._bins.get(key)
        if counts is None:
            counts = [0.0, 0.0]
            self._bins[key] = counts
        counts[0] += y
        counts[1] += 1.0 - y
        self._g_a += y
        self._g_b += 1.0 - y

    def snapshot(self) -> dict:
        return {
            "version": self.VERSION,
            "n_bins": self.n_bins,
            "lam_max": self.lam_max,
            "kappa": self.kappa,
            "global_prior": list(self._prior),
            "global_counts": [self._g_a, self._g_b],
            "bin_counts": {str(k): [a, b] for k, (a, b) in self._bins.items()},
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != self.VERSION:
            raise ValueError(
                "incompatible HawkesCalibrator snapshot: %r (expected %r)"
                % (None if not isinstance(snap, Mapping) else snap.get("version"), self.VERSION)
            )
        self.n_bins = int(snap["n_bins"])
        self.lam_max = float(snap["lam_max"])
        self.kappa = float(snap["kappa"])
        pa, pb = snap["global_prior"]
        self._prior = (float(pa), float(pb))
        ga, gb = snap["global_counts"]
        self._g_a, self._g_b = float(ga), float(gb)
        self._bins = {int(k): [float(v[0]), float(v[1])] for k, v in snap["bin_counts"].items()}


def _clip01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


__all__ = [
    "VERSION",
    "DEFAULT_MU",
    "DEFAULT_ALPHA",
    "DEFAULT_BETA",
    "squash_lambda",
    "HawkesIntensity",
    "HawkesCalibrator",
]
