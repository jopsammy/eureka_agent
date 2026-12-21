#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Value axis for the W58 matrix: dimensionless multiplier tiers -> weight ``v``.

The matrix's value tiers are ``{1x, 5x, 10x, 50x}``; this module encodes them as
the dimensionless relative weight ``v`` with the baseline tier ``1x`` mapped to
``v = 1.0``:

    "1x" -> 1.0    "5x" -> 5.0    "10x" -> 10.0    "50x" -> 50.0

Semantics (inherited from ``GROUP_CONTRACT_W58 §1.1``)
-----------------------------------------------------
``v`` is a *relative* multiplier on the loss of that value tier (value-weighted
objective). It is **not** a currency unit, **not** a probability, and does **not**
assert that ``50x`` is a world constant -- ``50x`` is the *lower* edge of an
extreme tier boundary ratio in the survey, not a mean ratio / universal bound.

No currency unit is encoded anywhere in this module.

Instrument only: no strategy measurement, no product red/green.
Claim ceiling: ``model-conditional``.
"""

from __future__ import annotations

from typing import Any

__all__ = ["VALUE_TIERS", "TIER_TO_V", "v_of", "tier_label"]

#: Ordered value tiers as used verbatim by the W58 §6 matrix.
VALUE_TIERS: tuple[str, ...] = ("1x", "5x", "10x", "50x")

#: Tier label -> dimensionless weight ``v`` (baseline ``1x`` -> ``1.0``).
TIER_TO_V: dict[str, float] = {
    "1x": 1.0,
    "5x": 5.0,
    "10x": 10.0,
    "50x": 50.0,
}


def tier_label(tier: Any) -> str:
    """Normalise a tier given as ``"5x"`` / ``"5"`` / ``5`` / ``5.0`` to ``"5x"``.

    Accepts the canonical string form plus the bare numeric multiplier. Raises
    ``ValueError`` for anything not on the frozen tier ladder.
    """
    if isinstance(tier, str):
        s = tier.strip()
        if s in TIER_TO_V:
            return s
        # tolerate "5" / "5.0" string forms
        try:
            return tier_label(float(s))
        except (TypeError, ValueError):
            pass
    try:
        num = float(tier)
    except (TypeError, ValueError):
        raise ValueError("tier_label: unrecognised tier %r (expected one of %s)"
                         % (tier, list(VALUE_TIERS)))
    if not math_is_integral(num):
        raise ValueError("tier_label: tier multiplier must be integral, got %r" % (tier,))
    label = "%dx" % int(num)
    if label not in TIER_TO_V:
        raise ValueError("tier_label: %r not on frozen tiers %s"
                         % (tier, list(VALUE_TIERS)))
    return label


def math_is_integral(x: float) -> bool:
    return float(x).is_integer()


def v_of(tier: Any) -> float:
    """Return the dimensionless weight ``v`` for a value tier.

    ``v_of("1x") == 1.0``, ``v_of(50) == 50.0``, ``v_of("50x") == 50.0``.
    """
    label = tier_label(tier)
    return float(TIER_TO_V[label])
