# -*- coding: utf-8 -*-
"""``F1PolicyV2`` — the signal-layer-v2 first-generation ``F1(q)`` policy (W74).

It implements the **same frozen interface** as the v1 :class:`cui.f1.policy.F1Policy`
(so the product wiring in ``cui/f1_strategy.py`` can switch v1 <-> v2 transparently)::

    class F1PolicyV2:
        VERSION: str
        def p(self, features: dict) -> float          # per-kernel-step point prob; O(1); pure
        def observe(self, features: dict, hit: bool) -> None
        def snapshot(self) -> dict
        def load(self, snap: dict) -> None

Representation / calibration (W74)
----------------------------------
* The **Hawkes** intensity (see :mod:`cui.f1.hawkes`) is carried as the
  ``hawkes_lambda`` feature; it is discretised into the calibration bucket, so the
  "repeat => stronger" self-excitation is expressed inside the probability.
* ``p`` returns the layered Beta-Bernoulli posterior predictive mean keyed on the
  **v2 bucket** ``(kept_fail_rate, deny_retry_recent, hawkes)`` — a constant-time
  table lookup + closed-form ratio, pure (no IO, no mutation).
* ``p_hawkes`` exposes the explicit ``lambda -> p`` calibration
  (:class:`cui.f1.hawkes.HawkesCalibrator`), updated online in ``observe`` — kept
  as a diagnostic of the representation's own calibration quality.

Guards
------
* S3/S4/S5-derived feature keys raise :class:`S3FeatureForbiddenError` on **every**
  entry (v2 forbids anti-precursor signals).
* Truth / value / future keys raise ``LeakageError`` (shared guard).

Claim ceiling ``model-conditional``.
"""

from __future__ import annotations

from typing import Any, Mapping

from .beta_bernoulli import LayeredBetaBernoulli
from .features_v2 import assert_no_s3_features, bucket_key_str_v2
from .hawkes import HawkesCalibrator

VERSION = "f1-policy-v2/2.0.0"

#: Bucket-spec identifier serialised into the snapshot.
BUCKET_SPEC = "kept_fail_rate/deny_retry_recent/hawkes:v2"

_DEFAULT_KAPPA = 20.0
_DEFAULT_LAM = 1.0


class F1PolicyV2:
    """Signal-layer-v2 layered Beta-Bernoulli + Hawkes-calibrated point probability."""

    VERSION = VERSION

    def __init__(
        self,
        *,
        kappa: float = _DEFAULT_KAPPA,
        lam: float = _DEFAULT_LAM,
        global_prior: tuple[float, float] = (1.0, 1.0),
    ) -> None:
        self._beta = LayeredBetaBernoulli(kappa=kappa, lam=lam, global_prior=global_prior)
        self._hawkes_cal = HawkesCalibrator()

    # -- inference (pure, O(1)) -----------------------------------------
    def p(self, features: dict) -> float:
        assert_no_s3_features(features)
        return self._beta.probability(bucket_key_str_v2(features))

    def p_hawkes(self, features: dict) -> float:
        """Explicit calibrated ``lambda -> p`` (diagnostic of the Hawkes map)."""

        assert_no_s3_features(features)
        return self._hawkes_cal.probability(float(features.get("hawkes_lambda", 0.0)))

    # -- online update ---------------------------------------------------
    def observe(self, features: dict, hit: bool) -> None:
        assert_no_s3_features(features)
        self._beta.observe(bucket_key_str_v2(features), bool(hit))
        if "hawkes_lambda" in features:
            self._hawkes_cal.observe(float(features["hawkes_lambda"]), bool(hit))

    # -- persistence -----------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "version": self.VERSION,
            "bucket_spec": BUCKET_SPEC,
            "estimator": self._beta.snapshot(),
            "hawkes_calibration": self._hawkes_cal.snapshot(),
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != self.VERSION:
            raise ValueError(
                "incompatible F1PolicyV2 snapshot version: %r (expected %r)"
                % (None if not isinstance(snap, Mapping) else snap.get("version"), self.VERSION)
            )
        if snap.get("bucket_spec") != BUCKET_SPEC:
            raise ValueError(
                "incompatible bucket_spec: %r (expected %r)"
                % (snap.get("bucket_spec"), BUCKET_SPEC)
            )
        self._beta.load(snap["estimator"])
        if "hawkes_calibration" in snap:
            self._hawkes_cal.load(snap["hawkes_calibration"])

    # -- introspection (not part of the frozen contract) -----------------
    @property
    def kappa(self) -> float:
        return self._beta.kappa

    @property
    def lam(self) -> float:
        return self._beta.lam

    def n_buckets(self) -> int:
        return self._beta.n_buckets()

    def estimator_snapshot(self) -> dict:
        return self._beta.snapshot()


__all__ = ["F1PolicyV2", "VERSION", "BUCKET_SPEC"]
