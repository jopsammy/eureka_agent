#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W51 — decoupled crash model v3 with a coupling parameter ``rho``.

Motivation
----------
W50 concluded that under a value-weighted objective the *q-adaptive* estimator
has almost no clean increment, **because the v2 instrument's hazard is built as
``hazard ∝ bytes`` — i.e. q is a low-order function of the work value v**, so q
carries no residual information beyond v.  That is a *construction fact* of the
v2 instrument, not a claim about reality.

This module (W51) adds a **v3 crash model** (it does *not* modify the v2
``crash_model``) whose per-step hazard is driven by a **workload-independent
latent operational-risk process** (a stand-in for tool-type / call-duration /
retry / error / permission-denied bursts, which the raw step traces do not
carry).  A single scalar ``rho ∈ [0,1]`` couples this risk-only hazard to a
value-aligned hazard:

    hazard_v3(f, tier, rho) = (1 - rho) * hazard_risk(f, tier)
                            +        rho  * hazard_align(f, tier)

with

    hazard_align(f, tier)  == v2  crash_model.hazard(f, tier)     (∝ bytes/tail/run)
    hazard_risk(f, tier)   == workload-independent latent risk    (independent of bytes)

Endpoints (the whole point):

* ``rho = 1``  -> ``hazard_v3 == hazard_align == v2 hazard`` **exactly**
  (an instrument self-check: the ρ=1 slice must reproduce the W50 finding that
  q = f(v) ⇒ q has ~no clean increment).
* ``rho = 0``  -> ``hazard_v3 == hazard_risk`` and, by construction,
  ``risk_latent`` is drawn from a hash stream that never reads ``bytes`` ⇒
  ``q ⊥ v`` (Pearson ≈ 0 on the real canvas).

Sparsity / Y separation
------------------------
Crashes are Bernoulli draws per step from a *moderate* hazard (not "every
tool_event is a disaster"); ``Y_phys`` (true crash) and ``Y_proxy`` (audit
warning superset) are kept separate, exactly as v2.

std-lib only; seeded (hash) RNG; no I/O beside the caller.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass
from typing import Sequence

from . import crash_model
from .crash_model import StepFeature

# ---------------------------------------------------------------------------
# risk-process parameters (workload-independent latent operational risk)
# ---------------------------------------------------------------------------

# Per-tier base hazard for the risk-only channel.  Kept on the same order as the
# v2 base_p so the two endpoints are directly comparable; the *shape* is what
# differs (risk channel is bytes-blind).
RISK_PARAMS: dict[str, dict[str, float]] = {
    "low":    {"base_risk": 0.18, "w_risk": 2.0, "cap": 0.60, "proxy_threshold": 0.60},
    "medium": {"base_risk": 0.15, "w_risk": 2.5, "cap": 0.85, "proxy_threshold": 0.60},
    "high":   {"base_risk": 0.10, "w_risk": 3.0, "cap": 0.98, "proxy_threshold": 0.55},
}
RISK_TIERS = tuple(RISK_PARAMS.keys())

RHOS = (0.0, 0.25, 0.5, 0.75, 1.0)


def _clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def _hash_unit(*parts) -> float:
    """Deterministic uniform [0,1) from a hash of the given parts (bytes-blind)."""
    key = "|".join(str(p) for p in parts)
    h = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(h[:8], "big") / float(2 ** 64)


def risk_latent(feat: StepFeature, tier: str) -> float:
    """Workload-independent latent operational-risk score in [0,1].

    Combines a **window-level context-occupancy** term (crashes cluster inside
    dangerous windows) and a **step-level burst** term (tool-type / retry /
    error noise).  Both come from hash streams keyed by ``(session, window)`` and
    ``(session, seq)`` — **never by ``bytes_logical``** — so this channel is
    independent of the work value v by construction.
    """
    if tier not in RISK_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    win_occ = _hash_unit("v3win", feat.session_id, feat.window_index)
    step_noise = _hash_unit("v3step", feat.session_id, feat.seq)
    return _clip(0.65 * win_occ + 0.35 * step_noise, 0.0, 1.0)


def hazard_risk(feat: StepFeature, tier: str) -> float:
    """Risk-only hazard (bytes-blind) from the latent operational-risk process."""
    p = RISK_PARAMS[tier]
    r = risk_latent(feat, tier)
    h = p["base_risk"] * (1.0 + p["w_risk"] * r)
    return _clip(h, 0.0, p["cap"])


def hazard_align(feat: StepFeature, tier: str) -> float:
    """Value-aligned hazard == the frozen v2 hazard (``∝ bytes/tail/run``)."""
    return float(crash_model.hazard(feat, tier))


def hazard_v3(feat: StepFeature, tier: str, rho: float) -> float:
    """Coupled hazard: ``(1-rho)*risk_only + rho*align`` (clipped to [0,1])."""
    if not (0.0 <= rho <= 1.0):
        raise ValueError("rho must be in [0,1], got %r" % (rho,))
    if tier not in RISK_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    hr = hazard_risk(feat, tier)
    ha = hazard_align(feat, tier)
    return _clip((1.0 - rho) * hr + rho * ha, 0.0, 1.0)


def risk_score_v3(feat: StepFeature, tier: str, rho: float) -> float:
    """Monotone observable risk score in [0,1] (for proxy warning / danger front)."""
    if tier not in RISK_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    cap = RISK_PARAMS[tier]["cap"]
    return _clip(hazard_v3(feat, tier, rho) / cap, 0.0, 1.0)


@dataclass
class CrashSetV3:
    session_id: str
    mode: str          # "risk_conditioned" | "uniform_crash"
    tier: str
    rho: float
    seed: int
    y_phys: list[StepFeature]
    y_proxy: list[StepFeature]


def generate_crashes_v3(
    features: Sequence[StepFeature],
    mode: str,
    tier: str,
    rho: float,
    seed: int,
    rng_override: random.Random | None = None,
) -> CrashSetV3:
    """Sample crashes for one session under the v3 coupled hazard.

    ``mode``:
      * ``"risk_conditioned"`` -> per-step hazard ``hazard_v3(f, tier, rho)``;
      * ``"uniform_crash"``    -> constant ``base_risk`` (placement should not matter).

    ``Y_phys`` = Bernoulli crash draws.  ``Y_proxy`` = steps whose observable
    ``risk_score_v3`` clears the tier proxy threshold (audit warning; not == Y_phys).
    """
    if mode not in ("risk_conditioned", "uniform_crash"):
        raise ValueError("unknown crash mode %r" % (mode,))
    if tier not in RISK_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    rng = rng_override or random.Random(seed)
    base_risk = RISK_PARAMS[tier]["base_risk"]
    proxy_thr = RISK_PARAMS[tier]["proxy_threshold"]

    y_phys: list[StepFeature] = []
    y_proxy: list[StepFeature] = []
    for f in sorted(features, key=lambda x: (x.window_index, x.seq)):
        p_crash = base_risk if mode == "uniform_crash" else hazard_v3(f, tier, rho)
        if rng.random() < p_crash:
            y_phys.append(f)
        if risk_score_v3(f, tier, rho) >= proxy_thr:
            y_proxy.append(f)
    return CrashSetV3(
        session_id=features[0].session_id if features else "",
        mode=mode,
        tier=tier,
        rho=float(rho),
        seed=seed,
        y_phys=y_phys,
        y_proxy=y_proxy,
    )


__all__ = [
    "RHOS",
    "RISK_TIERS",
    "RISK_PARAMS",
    "risk_latent",
    "hazard_risk",
    "hazard_align",
    "hazard_v3",
    "risk_score_v3",
    "CrashSetV3",
    "generate_crashes_v3",
]
