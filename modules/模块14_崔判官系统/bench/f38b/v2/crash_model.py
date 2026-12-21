#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Defect #3 fix: risk-conditioned crash generator (``Y_phys`` vs ``Y_proxy``).

The W45 audit found the old "disaster point" was *every* ``tool_event`` on the S2
canvas. That makes the label constant 1 (``H(y)=0``), so ``q`` cannot be evaluated
at all, and the injected faults were a fixed, feature-blind grid.

This module defines a *真正的崩溃事件* generator:

  * ``Y_phys``  — the true disaster step (a real crash), sampled from a
    **risk-conditioned** hazard that depends only on *observable* features
    (position in window, window size, logical bytes, big-write runs);
  * ``Y_proxy`` — a separate *audit signal* that fires on observable high-risk
    steps (a pre-crash warning superset). ``Y_proxy`` is **not** ``Y_phys``;
    using it as the label is explicitly a proxy, not ground truth.

Three danger structures are supported — ``low`` / ``medium`` / ``high`` — with
adjustable parameters. The hazard reads **observable features only**; the
placement strategies (uniform / danger-front) are never handed the generated
crash truth (enforced by keeping generation and placement in separate functions
and by an explicit guard, see :class:`LeakGuard`).

std-lib only. Seeded RNG only (reproducible). No I/O.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Iterable, Sequence

# ---------------------------------------------------------------------------
# Step feature view — computed from observable fields ONLY (no truth labels).
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class StepFeature:
    session_id: str
    window_index: int
    seq: int
    pos_in_window: int
    window_size: int
    bytes_logical: int
    bytes_norm: float           # bytes / max bytes in session, in [0,1]
    big_run_indicator: float    # 1.0 inside a run of >=2 large writes, else 0

    @property
    def is_window_tail(self) -> bool:
        return self.window_size > 0 and self.pos_in_window >= self.window_size - 1


# ---------------------------------------------------------------------------
# Adjustable danger-structure parameters (weights on observable features).
# ---------------------------------------------------------------------------

TIER_PARAMS: dict[str, dict[str, float]] = {
    # low: nearly uniform hazard, mild tail/bytes bump.
    "low": {
        "base_p": 0.18,
        "w_tail": 0.20,
        "w_bytes": 0.20,
        "w_run": 0.00,
        "cap": 0.60,
        "proxy_threshold": 0.55,
    },
    # medium: hazard climbs with bytes and window tail.
    "medium": {
        "base_p": 0.15,
        "w_tail": 0.80,
        "w_bytes": 0.90,
        "w_run": 0.40,
        "cap": 0.85,
        "proxy_threshold": 0.60,
    },
    # high: hazard concentrated on the "danger structure" (big-write runs + tail).
    "high": {
        "base_p": 0.10,
        "w_tail": 1.60,
        "w_bytes": 1.60,
        "w_run": 1.60,
        "cap": 0.98,
        "proxy_threshold": 0.55,
    },
}

TIERS = tuple(TIER_PARAMS.keys())


def set_tier_params(tier: str, **overrides: float) -> None:
    """Adjust a tier's parameters in place (params are intentionally tunable)."""
    if tier not in TIER_PARAMS:
        raise ValueError("unknown tier %r (expected one of %r)" % (tier, TIERS))
    TIER_PARAMS[tier].update(overrides)


def _clip(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else (hi if x > hi else x)


def hazard(feat: StepFeature, tier: str) -> float:
    """Risk-conditioned per-step crash probability from observable features."""
    if tier not in TIER_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    p = TIER_PARAMS[tier]
    tail = 1.0 if feat.is_window_tail else 0.0
    # relative position also contributes a mild ramp
    pos_ramp = (feat.pos_in_window + 1) / float(max(1, feat.window_size))
    score = (
        p["w_tail"] * tail
        + p["w_bytes"] * feat.bytes_norm * pos_ramp
        + p["w_run"] * feat.big_run_indicator
    )
    h = p["base_p"] * (1.0 + score)
    return _clip(h, 0.0, p["cap"])


def risk_score(feat: StepFeature, tier: str) -> float:
    """Monotone observable risk score (for danger-front placement & proxy signal)."""
    # same shape as hazard but without the base_p scale, normalised to [0,1]
    if tier not in TIER_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    p = TIER_PARAMS[tier]
    tail = 1.0 if feat.is_window_tail else 0.0
    pos_ramp = (feat.pos_in_window + 1) / float(max(1, feat.window_size))
    score = (
        p["w_tail"] * tail
        + p["w_bytes"] * feat.bytes_norm * pos_ramp
        + p["w_run"] * feat.big_run_indicator
    )
    denom = max(1e-9, p["w_tail"] + p["w_bytes"] + p["w_run"])
    return _clip(score / denom, 0.0, 1.0)


# ---------------------------------------------------------------------------
# Crash generation.
# ---------------------------------------------------------------------------


@dataclass
class CrashSet:
    """The generated disaster truth for one (session, mode, tier, seed)."""

    session_id: str
    mode: str          # "uniform_crash" | "risk_conditioned"
    tier: str
    seed: int
    y_phys: list[StepFeature]        # true disaster steps
    y_proxy: list[StepFeature]       # audit-signal steps (superset-ish)


def generate_crashes(
    features: Sequence[StepFeature],
    mode: str,
    tier: str,
    seed: int,
    rng_override: random.Random | None = None,
) -> CrashSet:
    """Sample crashes for one session.

    ``mode``:
      * ``"uniform_crash"``    -> constant hazard ``base_p`` (placement should not matter);
      * ``"risk_conditioned"`` -> hazard from :func:`hazard` (placement *should* matter).

    ``Y_phys`` = sampled crash steps. ``Y_proxy`` = steps whose observable
    ``risk_score`` crosses the tier's proxy threshold (an audit warning signal,
    deliberately not equal to ``Y_phys``).
    """
    if mode not in ("uniform_crash", "risk_conditioned"):
        raise ValueError("unknown crash mode %r" % (mode,))
    if tier not in TIER_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    rng = rng_override or random.Random(seed)
    base_p = TIER_PARAMS[tier]["base_p"]
    proxy_thr = TIER_PARAMS[tier]["proxy_threshold"]

    y_phys: list[StepFeature] = []
    y_proxy: list[StepFeature] = []
    for f in sorted(features, key=lambda x: (x.window_index, x.seq)):
        p_crash = base_p if mode == "uniform_crash" else hazard(f, tier)
        if rng.random() < p_crash:
            y_phys.append(f)
        if risk_score(f, tier) >= proxy_thr:
            y_proxy.append(f)
    return CrashSet(
        session_id=features[0].session_id if features else "",
        mode=mode,
        tier=tier,
        seed=seed,
        y_phys=y_phys,
        y_proxy=y_proxy,
    )


# ---------------------------------------------------------------------------
# Placement strategies — SEE ONLY features, never the crash truth.
# ---------------------------------------------------------------------------


class LeakGuard:
    """Structural guard: placement never receives a CrashSet / Y_phys.

    Placement functions accept only ``Sequence[StepFeature]``. This class exists
    to make the separation explicit and testable: a placement call that tries to
    read crash truth is caught by ``assert_placement_blind``.
    """

    @staticmethod
    def assert_placement_blind(crash_set: CrashSet, placement_inputs: Iterable) -> None:
        for obj in placement_inputs:
            if isinstance(obj, CrashSet):
                raise AssertionError(
                    "placement received crash truth (leak): %r" % (type(obj).__name__,)
                )
            if isinstance(obj, (list, tuple)) and any(
                isinstance(x, CrashSet) for x in obj
            ):
                raise AssertionError("placement received a CrashSet (leak)")


def place_uniform(
    features: Sequence[StepFeature],
    k_per_window: int,
    seed: int,
) -> list[StepFeature]:
    """Place ``k_per_window`` checkpoints per *working* window, uniformly sampled.

    Only uses observable features. Returns the selected safe-point steps.
    """
    rng = random.Random(seed)
    by_win: dict[int, list[StepFeature]] = {}
    for f in features:
        by_win.setdefault(f.window_index, []).append(f)
    out: list[StepFeature] = []
    for wi in sorted(by_win):
        steps = sorted(by_win[wi], key=lambda x: x.seq)
        k = min(k_per_window, len(steps))
        if k <= 0:
            continue
        chosen = sorted(rng.sample(range(len(steps)), k))
        for idx in chosen:
            out.append(steps[idx])
    return out


def place_danger_front(
    features: Sequence[StepFeature],
    tier: str,
    k_per_window: int = 1,
) -> list[StepFeature]:
    """Place checkpoints just *before* the observable danger point of each window.

    For each working window: rank steps by observable ``risk_score``; place a
    checkpoint at ``max(0, danger_pos - 1)`` (one step before the danger front),
    plus ``k_per_window - 1`` additional steps just before the next riskiest
    positions if ``k_per_window > 1``. Deterministic; sees only features.
    """
    if tier not in TIER_PARAMS:
        raise ValueError("unknown tier %r" % (tier,))
    by_win: dict[int, list[StepFeature]] = {}
    for f in features:
        by_win.setdefault(f.window_index, []).append(f)
    out: list[StepFeature] = []
    for wi in sorted(by_win):
        steps = sorted(by_win[wi], key=lambda x: x.seq)
        if not steps:
            continue
        ranked = sorted(
            range(len(steps)),
            key=lambda i: (-risk_score(steps[i], tier), steps[i].seq),
        )
        chosen: set[int] = set()
        for idx in ranked:
            # place just before the danger index (clip to 0)
            pos = max(0, idx - 1)
            chosen.add(pos)
            if len(chosen) >= min(k_per_window, len(steps)):
                break
        for pos in sorted(chosen):
            out.append(steps[pos])
    return out


def place_front(
    features: Sequence[StepFeature],
    k_per_window: int = 1,
) -> list[StepFeature]:
    """Baseline: place the first ``k`` steps of each working window."""
    by_win: dict[int, list[StepFeature]] = {}
    for f in features:
        by_win.setdefault(f.window_index, []).append(f)
    out: list[StepFeature] = []
    for wi in sorted(by_win):
        steps = sorted(by_win[wi], key=lambda x: x.seq)
        for f in steps[:k_per_window]:
            out.append(f)
    return out


def place_close(
    features: Sequence[StepFeature],
) -> list[StepFeature]:
    """Baseline: place at the last step of each working window (window close)."""
    by_win: dict[int, list[StepFeature]] = {}
    for f in features:
        by_win.setdefault(f.window_index, []).append(f)
    out: list[StepFeature] = []
    for wi in sorted(by_win):
        steps = sorted(by_win[wi], key=lambda x: x.seq)
        if steps:
            out.append(steps[-1])
    return out


PLACEMENTS = {
    "uniform": place_uniform,
    "danger_front": place_danger_front,
    "front": place_front,
    "close": place_close,
}
