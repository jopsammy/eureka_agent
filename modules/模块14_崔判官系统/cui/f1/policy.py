# -*- coding: utf-8 -*-
"""``F1Policy`` — the frozen first-generation ``F1(q)`` product interface (W63).

Frozen surface (must not change; the wiring group codes against this)::

    class F1Policy:
        VERSION: str
        def p(self, features: dict) -> float          # per-kernel-step point
                                                       # probability; O(1); pure (no I/O)
        def observe(self, features: dict, hit: bool) -> None   # one online update
        def snapshot(self) -> dict                    # params/version/calibration, persistable
        def load(self, snap: dict) -> None

Semantics (F1_SPEC §4 / §5.2 / §10)
-----------------------------------
* ``p`` is the per-kernel-step **point probability** — ``p_t = clamp(F1(q), 0, 1)``
  with the first-generation **identity** map ``p = q`` (spec §5.2 default).
* ``q`` is a *proxy-signal arrival-rate* estimate, never a "disaster probability".
* ``p`` bins the three bucketable observable features and returns the layered
  Beta-Bernoulli posterior predictive mean shrunk toward the global rate — a
  constant-time table lookup + closed-form ratio.  It never mutates state.
* ``observe`` is the online update (one observation -> one ``a/b`` increment);
  call from the *learning thread* when a proxy signal arrives, not from ``p``.
* Any truth / value / future key raises ``LeakageError`` (an ``AssertionError``)
  via the shared ``features`` guard on **every** entry point.
"""

from __future__ import annotations

from typing import Any, Mapping

from .beta_bernoulli import VERSION as _BETA_VERSION
from .beta_bernoulli import LayeredBetaBernoulli
from .features import bucket_key_str, validate_features

VERSION = "f1-policy/1.0.0"

#: Bucket-spec identifier serialised into the snapshot (bumping the bin edges must
#: bump this so stale snapshots are rejected rather than silently reloaded).
BUCKET_SPEC = "hist_fail_rate/trailing_fail_run/recent_retry_count:v1"
_DEFAULT_KAPPA = 20.0
_DEFAULT_LAM = 1.0


class F1Policy:
    """Layered Beta-Bernoulli point-probability policy (identity ``p = q``)."""

    VERSION = VERSION

    def __init__(
        self,
        *,
        kappa: float = _DEFAULT_KAPPA,
        lam: float = _DEFAULT_LAM,
        global_prior: tuple[float, float] = (1.0, 1.0),
    ) -> None:
        self._beta = LayeredBetaBernoulli(
            kappa=kappa, lam=lam, global_prior=global_prior
        )

    # -- inference (pure, O(1)) -----------------------------------------
    def p(self, features: dict) -> float:
        validate_features(features)
        return self._beta.probability(bucket_key_str(features))

    # -- online update ---------------------------------------------------
    def observe(self, features: dict, hit: bool) -> None:
        validate_features(features)
        self._beta.observe(bucket_key_str(features), bool(hit))

    # -- persistence -----------------------------------------------------
    def snapshot(self) -> dict:
        return {
            "version": self.VERSION,
            "bucket_spec": BUCKET_SPEC,
            "estimator": self._beta.snapshot(),
        }

    def load(self, snap: Mapping[str, Any]) -> None:
        if not isinstance(snap, Mapping) or snap.get("version") != self.VERSION:
            raise ValueError(
                "incompatible F1Policy snapshot version: %r (expected %r)"
                % (None if not isinstance(snap, Mapping) else snap.get("version"), self.VERSION)
            )
        if snap.get("bucket_spec") != BUCKET_SPEC:
            raise ValueError(
                "incompatible bucket_spec: %r (expected %r)"
                % (snap.get("bucket_spec"), BUCKET_SPEC)
            )
        self._beta.load(snap["estimator"])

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


__all__ = ["F1Policy", "VERSION", "BUCKET_SPEC", "_BETA_VERSION"]
