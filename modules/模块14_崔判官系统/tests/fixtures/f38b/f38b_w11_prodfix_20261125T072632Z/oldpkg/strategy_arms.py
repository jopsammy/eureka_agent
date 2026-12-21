# -*- coding: utf-8 -*-
"""S2 / S3 per-step budget arms (f38-b product-side wiring · W2-A).

Pure decision helpers for the deterministic per-step budget arm (``S2``) and the
same-density randomized arm (``S3``, H3-authorized).  No I/O, no process
globals: the only randomness is an explicit :class:`random.Random` instance
built from a caller-supplied seed, so

* ``S2`` is a pure function of its inputs (INV-P3: same input -> identical
  decision sequence, byte-for-byte on a two-run comparison);
* ``S3`` is reproducible from ``seed`` and records its sampling probability
  (``propensity``) at every decision point (INV-P4).

Contract refs
-------------
* ``.trae/specs/f38-b-cui-strategy-search/execution/GROUP_CONTRACT.md``
  §4 (trace schema: ``arm_id`` / ``decision_rule`` / ``seed`` / ``propensity``;
  INV-P4), §5 (deterministic arm = pure function; pairing/seed).
* ``.trae/specs/f38-b-cui-strategy-search/execution/E2/J_FROZEN.md``
  §J.1 (S3 propensity ``∈ (0,1]`` mandatory), §J.2 (``ρ_max`` placeholder).
* ``.trae/specs/f38-b-cui-strategy-search/execution/E3/WIRING_PLAN.md``
  §2.2 (S2 = per-k tool event / per-B bytes trigger), §2.4 (S3 randomized).

Scope guard
-----------
This module does **not** wire the five timepoints (``S1``) nor ``S4`` / ``S5``.
Those upstream items are ``BLOCKED`` (producer T7 not wired / needs module0) or
``UNDECIDABLE`` (``estimate_q`` has no consumer / horizon ``H`` not frozen) and
are rejected here with an actionable reason instead of being faked.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Optional

ARM_S0 = "S0"
ARM_S1 = "S1"
ARM_S2 = "S2"
ARM_S3 = "S3"
KNOWN_ARMS = (ARM_S0, ARM_S1, ARM_S2, ARM_S3)

#: metric-density ceiling. ``R0-PLACEHOLDER`` (J §J.2; H2 not frozen) — not a
#: theoretical constant, never a "real 90%" promise.
RHO_MAX = 1.0

DECISION_RULE_IDLE = "idle"
DECISION_RULE_WINDOW_CLOSE = "window_close"
DECISION_RULE_PER_K = "per_k"
DECISION_RULE_PER_B = "per_B"
DECISION_RULE_RANDOM = "random_same_density"


class StrategyConfigError(ValueError):
    """Arm configuration is invalid or blocked (raised before any event is fed)."""


@dataclass(frozen=True)
class ArmConfig:
    arm: str
    enabled: bool
    k: int
    b_bytes: int
    budget_tier: float
    tier_clamped: bool
    seed: int

    def to_dict(self) -> dict:
        return {
            "arm": self.arm,
            "enabled": self.enabled,
            "k": self.k,
            "b_bytes": self.b_bytes,
            "budget_tier": self.budget_tier,
            "rho_max": RHO_MAX,
            "tier_clamped": self.tier_clamped,
            "seed": self.seed,
        }


@dataclass(frozen=True)
class ArmDecision:
    emit: bool
    decision_rule: str
    propensity: Optional[float]


def validate_config(
    *,
    enabled: bool = False,
    arm: str = ARM_S0,
    k: int = 0,
    b_bytes: int = 0,
    budget_tier: float = 0.0,
    seed: int = 0,
) -> ArmConfig:
    """Validate/normalise the arm knobs; reject blocked arms with a reason.

    Defaults (``enabled=False`` / ``arm="S0"``) reproduce the S0 idle baseline
    exactly: no per-step decision, zero extra points.
    """

    arm = str(arm or ARM_S0).strip().upper()
    if arm in ("S4", "S5"):
        raise StrategyConfigError(
            "arm=%s is UNDECIDABLE: estimate_q has no consumer and horizon H is "
            "not frozen; refusing to start (S4/S5 not wired)" % arm
        )
    if arm == ARM_S1:
        raise StrategyConfigError(
            "arm=S1 BLOCKED(producer T7 not wired): the five-timepoint producer "
            "is not wired into the product path (needs U0 governance boundary "
            "frames + record_timepoint_called probe); refusing to fabricate "
            "timepoints"
        )
    if arm not in KNOWN_ARMS:
        raise StrategyConfigError(
            "unknown arm %r (expected one of %r)" % (arm, KNOWN_ARMS)
        )

    k = int(k or 0)
    b_bytes = int(b_bytes or 0)
    if k < 0 or b_bytes < 0:
        raise StrategyConfigError("k / b_bytes must be >= 0")
    if arm == ARM_S2 and not (k >= 1 or b_bytes >= 1):
        raise StrategyConfigError(
            "arm=S2 requires k>=1 (per k tool events) or b_bytes>=1 (per B bytes)"
        )
    if arm == ARM_S3 and k < 1:
        raise StrategyConfigError(
            "arm=S3 requires k>=1 (density source p=1/k); propensity would be "
            "undefined otherwise"
        )

    try:
        tier = float(budget_tier or 0.0)
    except (TypeError, ValueError):
        raise StrategyConfigError("budget_tier must be numeric")
    if math.isnan(tier) or math.isinf(tier) or tier < 0:
        raise StrategyConfigError("budget_tier must be a finite value >= 0")
    clamped = min(RHO_MAX, tier)

    return ArmConfig(
        arm=arm,
        enabled=bool(enabled),
        k=k,
        b_bytes=b_bytes,
        budget_tier=clamped,
        tier_clamped=(clamped != tier),
        seed=int(seed or 0),
    )


def is_strategy_active(cfg: ArmConfig) -> bool:
    """True only when the strategy is switched on AND the arm is S2/S3."""

    return bool(cfg.enabled) and cfg.arm in (ARM_S2, ARM_S3)


def s3_sampling_probability(k: int) -> float:
    """Per-event sampling probability for S3 (same expected density as S2 per-k)."""

    if int(k) < 1:
        raise StrategyConfigError("S3 k must be >= 1")
    p = 1.0 / float(int(k))
    if not (0.0 < p <= 1.0):
        raise StrategyConfigError("S3 propensity p=%r is not in (0, 1]" % (p,))
    return p


def decide_s2(
    *,
    events_since: int,
    bytes_since: int,
    k: int,
    b_bytes: int,
) -> ArmDecision:
    """Deterministic per-step decision from cumulative counters (pure).

    The caller resets its counters when ``emit`` is ``True``.
    """

    hit_k = bool(k) and (int(events_since) % int(k) == 0)
    hit_b = bool(b_bytes) and (int(bytes_since) >= int(b_bytes))
    if hit_k or hit_b:
        rule = DECISION_RULE_PER_K if hit_k else DECISION_RULE_PER_B
        return ArmDecision(emit=True, decision_rule=rule, propensity=None)
    rule = DECISION_RULE_PER_K if k else DECISION_RULE_PER_B
    return ArmDecision(emit=False, decision_rule=rule, propensity=None)


def decide_s3(*, rng: random.Random, k: int) -> ArmDecision:
    """Seeded same-density random decision.

    ``propensity`` is the true per-event sampling probability ``p = 1/k`` and is
    reported for **every** decision point (emitted or not) — never fabricated.
    """

    p = s3_sampling_probability(k)
    sampled = rng.random() < p
    return ArmDecision(
        emit=bool(sampled),
        decision_rule=DECISION_RULE_RANDOM,
        propensity=p,
    )


def session_rng(seed: int, session_id: str) -> random.Random:
    """Per-session reproducible RNG (independent across sessions, seeded)."""

    return random.Random("%d:%s" % (int(seed), str(session_id)))


__all__ = [
    "ARM_S0",
    "ARM_S1",
    "ARM_S2",
    "ARM_S3",
    "KNOWN_ARMS",
    "RHO_MAX",
    "DECISION_RULE_IDLE",
    "DECISION_RULE_WINDOW_CLOSE",
    "DECISION_RULE_PER_K",
    "DECISION_RULE_PER_B",
    "DECISION_RULE_RANDOM",
    "StrategyConfigError",
    "ArmConfig",
    "ArmDecision",
    "validate_config",
    "is_strategy_active",
    "s3_sampling_probability",
    "decide_s2",
    "decide_s3",
    "session_rng",
]
