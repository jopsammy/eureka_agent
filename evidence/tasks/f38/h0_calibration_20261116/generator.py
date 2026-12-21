"""Truth-isolated mock generator for the RT-H0-04 calibration experiment.

The generator owns the *latent* truth (``p_true``) and emits two strictly
separated products per sample:

* ``p_true``  -> verification side only (this harness), never a policy input;
* ``features`` -> policy-visible observables whose keys are a subset of
  ``cui_validation.POLICY_FEATURE_KEYS``.

Measurement model (pre-registered in ``DESIGN.md``; do not tune after seeing
results): each sample carries a latent disaster indicator ``y_true ~
Bernoulli(p_true)`` and ``n_obs`` independent audits.  A disaster is detected
with sensitivity ``pi1``, a non-disaster raises a false alarm with probability
``pi0``; ``capability_bits`` gates sensitivity (full vs partial detector set).
``y`` (the same ``y_true`` draw) is emitted only for ECE / Brier.

Everything uses ``random.Random`` so a seed fully reproduces the dataset on any
Python 3 build (no numpy RNG version coupling).
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from typing import Any

TIERS: tuple[float, ...] = (0.01, 0.05, 0.10, 0.20, 0.40, 0.80)
N_PER_TIER = 200
N_OBS_CHOICES: tuple[int, ...] = (4, 8, 16, 32)
P_FULL_CAPABILITY = 0.75
PI1_FULL = 0.80
PI1_PARTIAL = 0.55
PI0 = 0.10
DENSITY_SIGNAL = 0.90
D_HOURS_SIGNAL = 0.20

CONFIG: dict[str, Any] = {
    "tiers": list(TIERS),
    "n_per_tier": N_PER_TIER,
    "n_obs_choices": list(N_OBS_CHOICES),
    "p_full_capability": P_FULL_CAPABILITY,
    "pi1_full": PI1_FULL,
    "pi1_partial": PI1_PARTIAL,
    "pi0": PI0,
    "density_signal": DENSITY_SIGNAL,
    "d_hours_signal": D_HOURS_SIGNAL,
    "seeds": {
        "heldout": 20261118,
        "calibration": 20261119,
        "autoregression": 20261120,
        "bootstrap": 20261121,
        "signal_free_control": 20261122,
        "permutation": 20261123,
    },
}


def _logit(p: float) -> float:
    p = min(max(p, 1e-6), 1.0 - 1e-6)
    return math.log(p / (1.0 - p))


def _binomial_draw(rng: Any, n: int, p: float) -> int:
    return sum(1 for _ in range(n) if rng.random() < p)


def _context_z(p_true: float) -> float:
    """Standardised logit of the latent probability (context-channel driver)."""
    return (_logit(p_true) + 2.5) / 3.0


def _feature_row(
    rng: Any,
    *,
    seq: int,
    n_obs: int,
    detections: int,
    capability_bits: int,
    p_true: float,
    coverage_bits: int,
    density_signal: float = DENSITY_SIGNAL,
    d_hours_signal: float = D_HOURS_SIGNAL,
) -> dict[str, Any]:
    r_hat = detections / float(n_obs)
    z = _context_z(p_true)
    density = math.exp(density_signal * z + rng.gauss(0.0, 1.0))
    d_hours = math.exp(rng.gauss(3.2, 0.6) + d_hours_signal * z)
    return {
        "seq": int(seq),
        "n_samples": int(n_obs),
        "r_hat": r_hat,
        "risk_mid": (detections + 0.5) / (n_obs + 1.0),
        "risk_hat": (detections + 0.5) / (n_obs + 1.0),
        "risk_upper": (detections + 1.0) / (n_obs + 1.0),
        "risk_lower": max(0.0, (detections - 1.0) / n_obs),
        "density": density,
        "d_hours": d_hours,
        "capability_bits": int(capability_bits),
        "coverage_bits": int(coverage_bits),
        "cost_hat": max(0.0, 0.5 + 0.4 * r_hat + rng.gauss(0.0, 0.2)),
        "regret_hat": max(0.0, 0.3 + 0.6 * r_hat + rng.gauss(0.0, 0.3)),
    }


def generate_split(
    seed: int,
    *,
    tiers: tuple[float, ...] = TIERS,
    n_per_tier: int = N_PER_TIER,
    pi1_full: float = PI1_FULL,
    pi1_partial: float = PI1_PARTIAL,
    pi0: float = PI0,
    density_signal: float = DENSITY_SIGNAL,
    d_hours_signal: float = D_HOURS_SIGNAL,
) -> dict[str, Any]:
    """Generate one static split: features + latent truth (verification side)."""
    rng = random.Random(seed)
    p_true: list[float] = []
    y: list[int] = []
    tier_index: list[int] = []
    features: list[dict[str, Any]] = []
    n_obs_list: list[int] = []
    capability_list: list[int] = []

    seq = 0
    for tier_idx, p in enumerate(tiers):
        for _ in range(n_per_tier):
            n_obs = N_OBS_CHOICES[rng.randrange(len(N_OBS_CHOICES))]
            full = rng.random() < P_FULL_CAPABILITY
            capability_bits = 4 if full else 2
            pi1 = pi1_full if full else pi1_partial
            y_true = 1 if rng.random() < p else 0
            det_prob = pi1 if y_true else pi0
            detections = _binomial_draw(rng, n_obs, det_prob)
            coverage_bits = 3 if rng.random() < 0.5 else 1

            features.append(
                _feature_row(
                    rng,
                    seq=seq,
                    n_obs=n_obs,
                    detections=detections,
                    capability_bits=capability_bits,
                    p_true=p,
                    coverage_bits=coverage_bits,
                    density_signal=density_signal,
                    d_hours_signal=d_hours_signal,
                )
            )
            p_true.append(p)
            y.append(y_true)
            tier_index.append(tier_idx)
            n_obs_list.append(n_obs)
            capability_list.append(capability_bits)
            seq += 1

    return {
        "seed": int(seed),
        "tiers": list(tiers),
        "n_per_tier": int(n_per_tier),
        "p_true": p_true,
        "y": y,
        "tier_index": tier_index,
        "features": features,
        "n_obs": n_obs_list,
        "capability_bits": capability_list,
        "generator": {
            "pi1_full": pi1_full,
            "pi1_partial": pi1_partial,
            "pi0": pi0,
        },
    }


def generate_autoregression(
    seed: int,
    *,
    tiers: tuple[float, ...] = TIERS,
    n_per_tier: int = N_PER_TIER,
    steps: int = 5,
    n_per_step: int = 8,
) -> dict[str, Any]:
    """Generate ``steps`` sequential audit batches per sample (same latent state).

    The latent ``y_true`` and capability are fixed per sample; each step draws a
    fresh batch of ``n_per_step`` audits, so ``q_t`` sees genuinely new evidence
    while ``p_true`` stays constant (the drift protocol then feeds ``q_{t-1}``
    back into step ``t``).
    """
    rng = random.Random(seed)
    p_true: list[float] = []
    y: list[int] = []
    tier_index: list[int] = []
    per_step_features: list[list[dict[str, Any]]] = [[] for _ in range(steps)]

    seq = 0
    for tier_idx, p in enumerate(tiers):
        for _ in range(n_per_tier):
            full = rng.random() < P_FULL_CAPABILITY
            capability_bits = 4 if full else 2
            pi1 = PI1_FULL if full else PI1_PARTIAL
            y_true = 1 if rng.random() < p else 0
            coverage_bits = 3 if rng.random() < 0.5 else 1
            det_prob = pi1 if y_true else PI0
            for step in range(steps):
                detections = _binomial_draw(rng, n_per_step, det_prob)
                per_step_features[step].append(
                    _feature_row(
                        rng,
                        seq=seq,
                        n_obs=n_per_step,
                        detections=detections,
                        capability_bits=capability_bits,
                        p_true=p,
                        coverage_bits=coverage_bits,
                    )
                )
            p_true.append(p)
            y.append(y_true)
            tier_index.append(tier_idx)
            seq += 1

    return {
        "seed": int(seed),
        "tiers": list(tiers),
        "steps": int(steps),
        "n_per_step": int(n_per_step),
        "n_per_tier": int(n_per_tier),
        "p_true": p_true,
        "y": y,
        "tier_index": tier_index,
        "steps_features": per_step_features,
    }


def config_fingerprint() -> str:
    blob = json.dumps(CONFIG, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()
