# -*- coding: utf-8 -*-
"""Cold-start structural prior for ``F1Policy`` (W67).

Problem (W66 §5 finding)
------------------------
``LayeredBetaBernoulli`` defaults to ``global_prior = Beta(1, 1)`` (uniform), so
an unlearned policy returns the global mean ``0.5`` on every step -- the cold
start is **not sparse** (~50% density), contradicting the "sparse speculative
checkpoint" intent (hand note §115).

Fix (no frozen-interface change)
--------------------------------
``F1Policy.__init__`` already accepts ``global_prior=(a, b)``.  We derive an
**informative, sparse** Beta prior from a structural prior ``p0`` and a prior
pseudo-count ``N0``::

    global_prior = (p0 * N0, (1 - p0) * N0)

so the cold-start predictive mean is exactly ``p0`` (sparse), and the observed
data smoothly take over as observations arrive.  The prior/data weight is the
standard conjugate split::

    weight(prior) = N0 / (N0 + n),   weight(data) = n / (N0 + n)

i.e. at ``n = N0`` observations the prior and the data weigh 50/50 -- this is the
"smooth switch to the posterior after ~N0 samples" the task asks for, and it is
automatic (no special-case branch in the hot path).

Structural prior ``p0`` choices
-------------------------------
* **Tier-1 base rate** (data-grounded, sparse -- recommended on this canvas):
  the per-step Tier-1 arrival rate (``209 / 20430 ≈ 0.0102``) or the ``W_win``
  label base rate (``≈ 0.05–0.064``, which is the quantity ``q`` actually
  estimates).  ``q`` is ``P(signal in future window | features)`` and ``p = q``
  (identity map, F1_SPEC §5.2), so matching ``p0`` to the Tier-1 label base rate
  keeps the cold density in the same sparse regime as the warm density.
* ``1 / (d_eff + 1)`` -- a purely structural tolerance prior.  NOTE: if
  ``d_eff`` is derived from the per-session fixed-point floor (``d_fix_low ≈
  0.41`` ⇒ ``d_eff ≈ 1.45``), this yields ``≈ 0.41`` which is **not sparse**;
  prefer the Tier-1 base rate, and use ``1/(d_eff+1)`` only when a genuine loss
  tolerance ``d_eff`` in core steps is declared.

Only *adds* a prior/analysis module; the frozen ``F1Policy`` surface
(``p`` / ``observe`` / ``snapshot`` / ``load`` / ``VERSION``) is untouched.
Claim ceiling: ``model-conditional``.
"""

from __future__ import annotations

from dataclasses import dataclass

from .policy import F1Policy

#: default prior pseudo-count (aligns the bucket shrinkage ``kappa = 20`` so the
#: 50/50 prior/data switch and the bucket pooling share one scale).
DEFAULT_N0 = 20.0
DEFAULT_KAPPA = 20.0
DEFAULT_LAM = 1.0

#: Tier-1 per-step arrival rate and W_win label base rate measured by W65/W67.
TIER1_STEP_RATE = 209.0 / 20430.0      # ≈ 0.01023
TIER1_WWIN_BASE = 0.0638               # W65 val E[p] (Tier-1, W_win)


def structural_prior_p(
    *,
    d_eff: float | None = None,
    base_rate: float | None = None,
    default: float = TIER1_WWIN_BASE,
) -> float:
    """Return a sparse structural prior ``p0`` in ``(0, 1)``.

    Precedence: ``base_rate`` (a measured Tier-1 rate) > ``d_eff`` (structural
    ``1/(d_eff+1)``) > ``default`` (Tier-1 ``W_win`` base rate).
    """
    if base_rate is not None:
        p0 = float(base_rate)
    elif d_eff is not None:
        if d_eff < 0:
            raise ValueError("d_eff must be >= 0")
        p0 = 1.0 / (float(d_eff) + 1.0)
    else:
        p0 = float(default)
    if not (0.0 < p0 < 1.0):
        raise ValueError("structural_prior_p: p0 must be in (0,1) (got %r)" % (p0,))
    return p0


def beta_prior(p0: float, N0: float = DEFAULT_N0) -> tuple[float, float]:
    """Map ``(p0, N0)`` to a ``Beta(a, b)`` pseudo-count tuple (``global_prior``)."""
    if not (0.0 < float(p0) < 1.0):
        raise ValueError("beta_prior: p0 must be in (0,1)")
    if not (float(N0) > 0.0):
        raise ValueError("beta_prior: N0 must be > 0")
    return (float(p0) * float(N0), (1.0 - float(p0)) * float(N0))


def build_policy(
    p0: float,
    N0: float = DEFAULT_N0,
    *,
    kappa: float = DEFAULT_KAPPA,
    lam: float = DEFAULT_LAM,
) -> F1Policy:
    """Construct an ``F1Policy`` whose cold start is the sparse prior ``p0``.

    This is the **fix**: only the ``global_prior`` argument changes; the frozen
    inference/update/persistence surface is used verbatim.
    """
    a, b = beta_prior(p0, N0)
    return F1Policy(global_prior=(a, b), kappa=kappa, lam=lam)


def prior_weight(N0: float, n_observations: int) -> float:
    """Fraction of the posterior predictive mean still carried by the prior."""
    n = max(0, int(n_observations))
    return float(N0) / (float(N0) + n)


@dataclass(frozen=True)
class ColdStartConfig:
    """A named cold-start configuration for the measurement harness."""

    name: str
    p0: float
    N0: float

    def build(self) -> F1Policy:
        return build_policy(self.p0, self.N0)


#: Recommended default for the first generation on the W63/W65 canvas.
RECOMMENDED = ColdStartConfig(name="tier1_wwin_p0_n20", p0=TIER1_WWIN_BASE, N0=DEFAULT_N0)

__all__ = [
    "DEFAULT_N0",
    "DEFAULT_KAPPA",
    "DEFAULT_LAM",
    "TIER1_STEP_RATE",
    "TIER1_WWIN_BASE",
    "structural_prior_p",
    "beta_prior",
    "build_policy",
    "prior_weight",
    "ColdStartConfig",
    "RECOMMENDED",
]
