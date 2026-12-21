# -*- coding: utf-8 -*-
"""W52 — risk-feature estimator: can the +5~7pp decoupling opportunity be eaten?

Builds on W51 (:mod:`..crash_model_v3`, frozen): the structural *opportunity*
``Delta_clean`` at ``rho<=0.5, d=1`` is +5.3pp (bytes) / +7.1pp (graded), but the
W51 H1 ``qhat`` (audit-count / bytes-derived) feeds into the DP as
``Delta_q_dp = 0``.  W52 asks whether an estimator built on **risk features that
are not value proxies** can realise the opportunity.

Report claim cap: ``model-conditional`` (v3 declared latent-risk crash model);
no real-world / product / causal claim; not closed.
"""

from . import features, estimator, run_w52  # noqa: F401

__all__ = ["features", "estimator", "run_w52"]
