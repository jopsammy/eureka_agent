"""Truth-isolated speculative estimator ``q`` for the CUI/Panguan system.

RT-H0-04 asks for ``corr(q, p_true)`` where

* ``p_true`` is the *latent* disaster probability (verification side only), and
* ``q``      is a disaster-probability estimate derived from policy-visible
  features only.

This module implements ``q`` and nothing else.  It never reads ``p_true`` or any
other forbidden truth field: every entry point normalises the feature mapping
through :func:`cui_validation.assert_no_truth_leakage` /
:func:`cui_validation.make_policy_inputs`, so an injected truth key raises
``LeakageError`` (an ``AssertionError``) instead of being silently ignored.

Algorithms are versioned so that every calibration round stays reproducible:

* ``v1-naive-risk-mid`` (round 1, status quo): the raw detection-rate posterior
  mean ``risk_mid`` (or ``risk_hat`` / ``r_hat`` fallback), no sensor-characteristic
  correction and no context prior.  This is the plausible-but-uncalibrated
  estimator the experiment starts from.
* ``v2-calibrated-logit`` (round 2): a supervised calibration map on the logit
  scale over observable features (``risk_mid``, ``n_samples``,
  ``capability_bits``, optional ``density``); weights fitted by the harness on
  the calibration split.  Kept for reproducibility; it under-performed because
  measurement noise attenuates the regression slope (errors-in-variables).
* ``v3-eb-posterior`` (round 3, default): empirical-Bayes generative posterior.
  It decodes the pre-registered discrete latent support: a two-component
  binomial likelihood (estimated false-alarm / sensitivity rates) times Gaussian
  context likelihoods (``density``, ``d_hours``), then returns the posterior mean.
  All parameters are estimated by the harness on the calibration split; at
  inference the algorithm reads observable features only.  Caveat: this is a
  generative decoder of the calibration design's discrete support, not a generic
  deployable estimator -- the round-3 report states this explicitly.

The calibration harness lives outside the product module
(``test_reports/f38/h0_calibration_20261116/``); it owns the mock generator, the
round-1/round-2 fits and the metric definitions, so this module stays
dependency-free (stdlib only).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping

from cui_contract import CuiError
from cui_validation import (
    assert_no_truth_leakage,
    make_policy_inputs,
)

ALGORITHM_VERSION = "v3-eb-posterior"
DEGRADED_NEUTRAL_Q = 0.5
_EPS = 1e-6

#: Detection-rate style keys, in fallback order (v1/v2 use the smoothed estimate).
_DETECTION_KEYS = ("risk_mid", "risk_hat", "r_hat", "risk_upper")

#: For the v3 binomial likelihood we need the *exact* detection count, so the
#: raw fraction ``r_hat = k / n`` comes first and the smoothed keys only serve as
#: a fallback (which then marks the result degraded).
_COUNT_KEYS = ("r_hat", "risk_hat", "risk_mid", "risk_upper")

#: v2 calibration-map parameters (fitted on the calibration split; observable
#: feature space only -- no truth-rate parameter such as pi0/pi1).
V2_REQUIRED_PARAMS = (
    "intercept",
    "w_logit_risk",
    "w_log_n",
    "w_interaction",
    "w_partial",
    "w_log_density",
)

#: v3 empirical-Bayes parameter keys (all learned on the calibration split).
V3_REQUIRED_PARAMS = (
    "tier_means",
    "false_alarm_rate",
    "sensitivity_full",
    "sensitivity_partial",
    "density_mu",
    "density_sd",
    "dh_mu",
    "dh_sd",
)

#: v4 = v3 + a 3-point Beta grid for the rate parameters + grid weights.
V4_REQUIRED_PARAMS = V3_REQUIRED_PARAMS + (
    "false_alarm_grid",
    "sensitivity_full_grid",
    "sensitivity_partial_grid",
    "grid_weights",
)


def _clip01(value: float) -> float:
    if value < 0.0:
        return 0.0
    if value > 1.0:
        return 1.0
    return value


def _finite_float(value: Any) -> float | None:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        out = float(value)
        if math.isfinite(out):
            return out
    return None


def _logit(p: float) -> float:
    p = min(max(p, _EPS), 1.0 - _EPS)
    return math.log(p / (1.0 - p))


def _sigmoid(z: float) -> float:
    if z >= 0.0:
        return 1.0 / (1.0 + math.exp(-z))
    ez = math.exp(z)
    return ez / (1.0 + ez)


def _v1_naive_risk_mid(
    inputs: Mapping[str, Any], params: Mapping[str, Any] | None
) -> tuple[float, bool]:
    """Round-1 status quo: raw detection-rate posterior mean, uncorrected."""
    for key in _DETECTION_KEYS:
        if key not in inputs:
            continue
        value = _finite_float(inputs[key])
        if value is None:
            return DEGRADED_NEUTRAL_Q, True
        return _clip01(value), False
    return DEGRADED_NEUTRAL_Q, True


def _v2_calibrated_logit(
    inputs: Mapping[str, Any], params: Mapping[str, Any] | None
) -> tuple[float, bool]:
    """Supervised calibration map ``sigmoid(b + w·x)`` on observable features."""
    if not isinstance(params, Mapping):
        return DEGRADED_NEUTRAL_Q, True

    weights: dict[str, float] = {}
    for key in V2_REQUIRED_PARAMS:
        value = _finite_float(params.get(key))
        if value is None:
            return DEGRADED_NEUTRAL_Q, True
        weights[key] = value

    risk: float | None = None
    for key in _DETECTION_KEYS:
        if key in inputs:
            risk = _finite_float(inputs[key])
            break
    n_raw = _finite_float(inputs.get("n_samples"))
    cap_raw = _finite_float(inputs.get("capability_bits"))
    density_raw = _finite_float(inputs.get("density"))
    if risk is None or n_raw is None or cap_raw is None:
        return DEGRADED_NEUTRAL_Q, True

    degraded = False
    if risk < 0.0 or risk > 1.0:
        degraded = True
    if n_raw < 1.0:
        degraded = True
    n_obs = max(float(n_raw), 1.0)
    risk = _clip01(risk)

    logit_risk = _logit(risk)
    log_n = math.log(n_obs)
    partial = 1.0 if cap_raw < 4.0 else 0.0
    if density_raw is None or density_raw <= 0.0:
        log_density = 0.0
        degraded = True
    else:
        log_density = math.log(density_raw)

    z = (
        weights["intercept"]
        + weights["w_logit_risk"] * logit_risk
        + weights["w_log_n"] * log_n
        + weights["w_interaction"] * (logit_risk * log_n)
        + weights["w_partial"] * partial
        + weights["w_log_density"] * log_density
    )
    return _sigmoid(z), degraded


def _log_binomial_pmf(n: int, k: int, p: float) -> float:
    if k < 0 or k > n:
        return -1.0e300
    p = min(max(p, 1e-12), 1.0 - 1e-12)
    return (
        math.lgamma(n + 1.0)
        - math.lgamma(k + 1.0)
        - math.lgamma(n - k + 1.0)
        + k * math.log(p)
        + (n - k) * math.log(1.0 - p)
    )


def _log_normal(x: float, mu: float, sd: float) -> float:
    return -0.5 * ((x - mu) / sd) ** 2 - math.log(sd * math.sqrt(2.0 * math.pi))


def _finite_list(value: Any, expected_len: int | None = None) -> list[float] | None:
    if not isinstance(value, (list, tuple)):
        return None
    out: list[float] = []
    for item in value:
        number = _finite_float(item)
        if number is None:
            return None
        out.append(number)
    if expected_len is not None and len(out) != expected_len:
        return None
    return out


def _v3_eb_posterior(
    inputs: Mapping[str, Any], params: Mapping[str, Any] | None
) -> tuple[float, bool]:
    """Posterior mean over the discrete latent support (empirical Bayes)."""
    if not isinstance(params, Mapping):
        return DEGRADED_NEUTRAL_Q, True

    tiers = _finite_list(params.get("tier_means"))
    mu_d = _finite_list(params.get("density_mu"))
    sd_d = _finite_list(params.get("density_sd"))
    mu_h = _finite_list(params.get("dh_mu"))
    sd_h = _finite_list(params.get("dh_sd"))
    pi0 = _finite_float(params.get("false_alarm_rate"))
    pi1_full = _finite_float(params.get("sensitivity_full"))
    pi1_partial = _finite_float(params.get("sensitivity_partial"))
    if (
        not tiers
        or mu_d is None
        or sd_d is None
        or mu_h is None
        or sd_h is None
        or pi0 is None
        or pi1_full is None
        or pi1_partial is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    size = len(tiers)
    if any(len(lst) != size for lst in (mu_d, sd_d, mu_h, sd_h)):
        return DEGRADED_NEUTRAL_Q, True
    if any(not (0.0 < t < 1.0) for t in tiers):
        return DEGRADED_NEUTRAL_Q, True
    if any(not (0.0 < rate < 1.0) for rate in (pi0, pi1_full, pi1_partial)):
        return DEGRADED_NEUTRAL_Q, True

    risk: float | None = None
    risk_key: str | None = None
    for key in _COUNT_KEYS:
        if key in inputs:
            risk = _finite_float(inputs[key])
            risk_key = key
            break
    n_raw = _finite_float(inputs.get("n_samples"))
    cap_raw = _finite_float(inputs.get("capability_bits"))
    density_raw = _finite_float(inputs.get("density"))
    d_hours_raw = _finite_float(inputs.get("d_hours"))
    if (
        risk is None
        or n_raw is None
        or cap_raw is None
        or density_raw is None
        or d_hours_raw is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    n_obs = int(round(n_raw))
    if n_obs < 1:
        return DEGRADED_NEUTRAL_Q, True

    degraded = False
    if risk_key != "r_hat":
        degraded = True
    if risk < 0.0 or risk > 1.0:
        degraded = True
    risk = _clip01(risk)
    k_float = risk * n_obs
    k = int(round(k_float))
    if abs(k_float - float(k)) > 1e-6:
        degraded = True
    k = min(max(k, 0), n_obs)
    if density_raw <= 0.0 or d_hours_raw <= 0.0:
        degraded = True
    log_density = math.log(max(density_raw, 1e-9))
    log_d_hours = math.log(max(d_hours_raw, 1e-9))

    pi1 = pi1_full if cap_raw >= 4.0 else pi1_partial
    log_l0 = _log_binomial_pmf(n_obs, k, pi0)
    log_l1 = _log_binomial_pmf(n_obs, k, pi1)

    log_posteriors: list[float] = []
    for idx, tier in enumerate(tiers):
        with_truth = tier * math.exp(log_l1)
        without_truth = (1.0 - tier) * math.exp(log_l0)
        likelihood = max(with_truth + without_truth, 1e-300)
        log_post = -math.log(float(size)) + math.log(likelihood)
        log_post += _log_normal(log_density, mu_d[idx], max(abs(sd_d[idx]), 1e-3))
        log_post += _log_normal(log_d_hours, mu_h[idx], max(abs(sd_h[idx]), 1e-3))
        log_posteriors.append(log_post)

    peak = max(log_posteriors)
    weights = [math.exp(value - peak) for value in log_posteriors]
    total = sum(weights)
    if total <= 0.0 or not math.isfinite(total):
        return DEGRADED_NEUTRAL_Q, True
    q = sum(tier * weight for tier, weight in zip(tiers, weights)) / total
    return _clip01(q), degraded


def _v4_eb_averaged(
    inputs: Mapping[str, Any], params: Mapping[str, Any] | None
) -> tuple[float, bool]:
    """v3 posterior averaged over a Beta grid for the rate parameters.

    Round-5 adjustment A1: integrate ``pi0`` / ``pi1(cap)`` over a 3-point
    posterior grid (weights ``grid_weights``) instead of using point estimates.
    The context ``sigma`` values are expected to be pooled by the fit.  All
    inputs remain observable; the calibration truth is never read here.
    """
    if not isinstance(params, Mapping):
        return DEGRADED_NEUTRAL_Q, True

    tiers = _finite_list(params.get("tier_means"))
    mu_d = _finite_list(params.get("density_mu"))
    sd_d = _finite_list(params.get("density_sd"))
    mu_h = _finite_list(params.get("dh_mu"))
    sd_h = _finite_list(params.get("dh_sd"))
    pi0_grid = _finite_list(params.get("false_alarm_grid"), 3)
    pi1_full_grid = _finite_list(params.get("sensitivity_full_grid"), 3)
    pi1_partial_grid = _finite_list(params.get("sensitivity_partial_grid"), 3)
    weights = _finite_list(params.get("grid_weights"), 3)
    if (
        not tiers
        or mu_d is None
        or sd_d is None
        or mu_h is None
        or sd_h is None
        or pi0_grid is None
        or pi1_full_grid is None
        or pi1_partial_grid is None
        or weights is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    size = len(tiers)
    if any(len(lst) != size for lst in (mu_d, sd_d, mu_h, sd_h)):
        return DEGRADED_NEUTRAL_Q, True
    if any(not (0.0 < t < 1.0) for t in tiers):
        return DEGRADED_NEUTRAL_Q, True
    for value in pi0_grid + pi1_full_grid + pi1_partial_grid:
        if not (0.0 < value < 1.0):
            return DEGRADED_NEUTRAL_Q, True
    if any(value < 0.0 for value in weights) or sum(weights) <= 0.0:
        return DEGRADED_NEUTRAL_Q, True

    risk: float | None = None
    risk_key: str | None = None
    for key in _COUNT_KEYS:
        if key in inputs:
            risk = _finite_float(inputs[key])
            risk_key = key
            break
    n_raw = _finite_float(inputs.get("n_samples"))
    cap_raw = _finite_float(inputs.get("capability_bits"))
    density_raw = _finite_float(inputs.get("density"))
    d_hours_raw = _finite_float(inputs.get("d_hours"))
    if (
        risk is None
        or n_raw is None
        or cap_raw is None
        or density_raw is None
        or d_hours_raw is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    n_obs = int(round(n_raw))
    if n_obs < 1:
        return DEGRADED_NEUTRAL_Q, True

    degraded = False
    if risk_key != "r_hat":
        degraded = True
    if risk < 0.0 or risk > 1.0:
        degraded = True
    risk = _clip01(risk)
    k_float = risk * n_obs
    k = int(round(k_float))
    if abs(k_float - float(k)) > 1e-6:
        degraded = True
    k = min(max(k, 0), n_obs)
    if density_raw <= 0.0 or d_hours_raw <= 0.0:
        degraded = True
    log_density = math.log(max(density_raw, 1e-9))
    log_d_hours = math.log(max(d_hours_raw, 1e-9))

    pi1_grid = pi1_full_grid if cap_raw >= 4.0 else pi1_partial_grid
    log_prior = -math.log(float(size))

    def _posterior_mean(log_l0: float, log_l1: float) -> float:
        logs: list[float] = []
        for idx, tier in enumerate(tiers):
            likelihood = tier * math.exp(log_l1) + (1.0 - tier) * math.exp(log_l0)
            log_post = log_prior + math.log(max(likelihood, 1e-300))
            log_post += _log_normal(log_density, mu_d[idx], max(abs(sd_d[idx]), 1e-3))
            log_post += _log_normal(log_d_hours, mu_h[idx], max(abs(sd_h[idx]), 1e-3))
            logs.append(log_post)
        peak = max(logs)
        local_weights = [math.exp(value - peak) for value in logs]
        total = sum(local_weights)
        if total <= 0.0 or not math.isfinite(total):
            return DEGRADED_NEUTRAL_Q
        return sum(tier * weight for tier, weight in zip(tiers, local_weights)) / total

    q_sum = 0.0
    weight_sum = 0.0
    for i, w0 in enumerate(weights):
        if w0 <= 0.0:
            continue
        log_l0 = _log_binomial_pmf(n_obs, k, pi0_grid[i])
        for j, w1 in enumerate(weights):
            ww = w0 * w1
            if ww <= 0.0:
                continue
            log_l1 = _log_binomial_pmf(n_obs, k, pi1_grid[j])
            q_sum += ww * _posterior_mean(log_l0, log_l1)
            weight_sum += ww
    if weight_sum <= 0.0:
        return DEGRADED_NEUTRAL_Q, True
    return _clip01(q_sum / weight_sum), degraded


#: v5 = v3 with a continuous KDE support (logit-space) instead of the 6 tiers.
V5_REQUIRED_PARAMS = (
    "support_p",
    "support_prior",
    "false_alarm_rate",
    "sensitivity_full",
    "sensitivity_partial",
    "density_mu",
    "density_sd",
    "dh_mu",
    "dh_sd",
)


def _v5_eb_kde(
    inputs: Mapping[str, Any], params: Mapping[str, Any] | None
) -> tuple[float, bool]:
    """v3 posterior over a continuous KDE support (adjustment A2)."""
    if not isinstance(params, Mapping):
        return DEGRADED_NEUTRAL_Q, True

    support_p = _finite_list(params.get("support_p"))
    support_prior = _finite_list(params.get("support_prior"))
    mu_d = _finite_list(params.get("density_mu"))
    sd_d = _finite_list(params.get("density_sd"))
    mu_h = _finite_list(params.get("dh_mu"))
    sd_h = _finite_list(params.get("dh_sd"))
    pi0 = _finite_float(params.get("false_alarm_rate"))
    pi1_full = _finite_float(params.get("sensitivity_full"))
    pi1_partial = _finite_float(params.get("sensitivity_partial"))
    if (
        not support_p
        or support_prior is None
        or mu_d is None
        or sd_d is None
        or mu_h is None
        or sd_h is None
        or pi0 is None
        or pi1_full is None
        or pi1_partial is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    size = len(support_p)
    if any(len(lst) != size for lst in (support_prior, mu_d, sd_d, mu_h, sd_h)):
        return DEGRADED_NEUTRAL_Q, True
    if any(not (0.0 < value < 1.0) for value in support_p):
        return DEGRADED_NEUTRAL_Q, True
    if any(value < 0.0 for value in support_prior) or sum(support_prior) <= 0.0:
        return DEGRADED_NEUTRAL_Q, True
    for rate in (pi0, pi1_full, pi1_partial):
        if not (0.0 < rate < 1.0):
            return DEGRADED_NEUTRAL_Q, True

    risk: float | None = None
    risk_key: str | None = None
    for key in _COUNT_KEYS:
        if key in inputs:
            risk = _finite_float(inputs[key])
            risk_key = key
            break
    n_raw = _finite_float(inputs.get("n_samples"))
    cap_raw = _finite_float(inputs.get("capability_bits"))
    density_raw = _finite_float(inputs.get("density"))
    d_hours_raw = _finite_float(inputs.get("d_hours"))
    if (
        risk is None
        or n_raw is None
        or cap_raw is None
        or density_raw is None
        or d_hours_raw is None
    ):
        return DEGRADED_NEUTRAL_Q, True

    n_obs = int(round(n_raw))
    if n_obs < 1:
        return DEGRADED_NEUTRAL_Q, True

    degraded = False
    if risk_key != "r_hat":
        degraded = True
    if risk < 0.0 or risk > 1.0:
        degraded = True
    risk = _clip01(risk)
    k_float = risk * n_obs
    k = int(round(k_float))
    if abs(k_float - float(k)) > 1e-6:
        degraded = True
    k = min(max(k, 0), n_obs)
    if density_raw <= 0.0 or d_hours_raw <= 0.0:
        degraded = True
    log_density = math.log(max(density_raw, 1e-9))
    log_d_hours = math.log(max(d_hours_raw, 1e-9))

    pi1 = pi1_full if cap_raw >= 4.0 else pi1_partial
    log_l0 = _log_binomial_pmf(n_obs, k, pi0)
    log_l1 = _log_binomial_pmf(n_obs, k, pi1)
    log_prior_total = math.log(sum(support_prior))

    logs: list[float] = []
    for idx, p in enumerate(support_p):
        likelihood = p * math.exp(log_l1) + (1.0 - p) * math.exp(log_l0)
        log_post = math.log(max(support_prior[idx], 1e-300)) - log_prior_total
        log_post += math.log(max(likelihood, 1e-300))
        log_post += _log_normal(log_density, mu_d[idx], max(abs(sd_d[idx]), 1e-3))
        log_post += _log_normal(log_d_hours, mu_h[idx], max(abs(sd_h[idx]), 1e-3))
        logs.append(log_post)

    peak = max(logs)
    weights = [math.exp(value - peak) for value in logs]
    total = sum(weights)
    if total <= 0.0 or not math.isfinite(total):
        return DEGRADED_NEUTRAL_Q, True
    q = sum(p * weight for p, weight in zip(support_p, weights)) / total
    return _clip01(q), degraded


_ALGORITHMS: dict[
    str, Callable[[Mapping[str, Any], Mapping[str, Any] | None], tuple[float, bool]]
] = {
    "v1-naive-risk-mid": _v1_naive_risk_mid,
    "v2-calibrated-logit": _v2_calibrated_logit,
    "v3-eb-posterior": _v3_eb_posterior,
    "v4-eb-averaged": _v4_eb_averaged,
    "v5-eb-kde": _v5_eb_kde,
}


def estimate_q(
    features: Mapping[str, Any],
    state: Mapping[str, Any] | None = None,
    algorithm: str | None = None,
    params: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate ``q = P(disaster | observable features)``.

    Parameters
    ----------
    features:
        Policy-visible observable features.  Keys must be a subset of
        ``cui_validation.POLICY_FEATURE_KEYS``; any truth key
        (``p_true`` / ``pi0`` / ``pi1`` / ``label`` / ...) raises
        ``LeakageError`` (``AssertionError``).
    state:
        Optional sequential state.  ``{"q_prev": float, "prior_weight": float}``
        blends the previous step's estimate into the current one in logit space
        (used by the autoregression drift protocol).  ``state`` is leakage-checked
        as well, so a previous estimate can never smuggle truth back in.
    algorithm:
        Algorithm version id; defaults to :data:`ALGORITHM_VERSION`.
    params:
        Measurement-model parameters (``v2-model-inversion`` only), fitted on
        the calibration split by the harness.  Leakage-checked like the other
        inputs; a missing/invalid parameter set degrades to the neutral ``q``.

    Returns
    -------
    dict
        ``{"q": float in [0, 1], "degraded": bool, "algorithm": str,
        "keys_read": list[str], "prior_applied": bool}``.  ``degraded=True``
        means a required feature was absent or non-finite and ``q`` fell back to
        the neutral :data:`DEGRADED_NEUTRAL_Q`.
    """
    algo = ALGORITHM_VERSION if algorithm is None else str(algorithm)
    if algo not in _ALGORITHMS:
        raise CuiError("CUI-E-100", "unknown calibration algorithm", field="algorithm")

    assert_no_truth_leakage(features)
    inputs = make_policy_inputs(features)
    if params is not None:
        assert_no_truth_leakage(params)

    q_raw, degraded = _ALGORITHMS[algo](inputs, params)

    prior_applied = False
    if state is not None:
        assert_no_truth_leakage(state)
        q_prev = _finite_float(state.get("q_prev"))
        weight = _finite_float(state.get("prior_weight"))
        if q_prev is not None and weight is not None and weight > 0.0:
            w = min(max(weight, 0.0), 1.0)
            z = (1.0 - w) * _logit(q_raw) + w * _logit(_clip01(q_prev))
            q_raw = _sigmoid(z)
            prior_applied = True

    return {
        "q": float(_clip01(q_raw)),
        "degraded": bool(degraded),
        "algorithm": algo,
        "keys_read": sorted(inputs),
        "prior_applied": prior_applied,
    }
