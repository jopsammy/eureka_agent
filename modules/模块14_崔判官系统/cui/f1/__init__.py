# -*- coding: utf-8 -*-
"""First-generation sparse speculative checkpointing policy ``F1(q)`` (W63 core).

Package layout
--------------
* ``features``       observable (past-only) feature extraction + leakage guard.
* ``beta_bernoulli`` layered Beta-Bernoulli estimator (spec candidate A).
* ``policy``         :class:`F1Policy` — the frozen product interface.
* ``calibration``    offline isotonic / Platt calibration + forward slope.
* ``dataset``        offline dataset construction from replayable signals.
* ``evaluate``       session-split metrics, baselines and sparsity decomposition.
* ``run_offline_eval`` CLI that wires the above into a run-scoped evidence dir.

Contract
--------
``execution/E12/F1_SPEC.md`` (frozen interface + §3 labels + §5 candidate A +
§9 no-extrapolation) and ``SIGNAL_OBSERVABILITY_W62B.md §3`` (replayable signal
set).  Claim ceiling: ``model-conditional`` — these numbers describe the
``model-conditional`` kernel-DB trace canvas only; they do NOT extrapolate to the
real world and do NOT claim product readiness.

This module is a self-built product asset; it only imports stdlib + the sibling
``cui_validation`` helpers (single source of truth for truth-leakage guards and
calibration metrics).  Importing the package makes the module directory
importable so ``import cui_validation`` resolves regardless of the caller's cwd.
"""

from __future__ import annotations

import os
import sys

_MODULE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if _MODULE_DIR not in sys.path:
    sys.path.insert(0, _MODULE_DIR)

from .policy import F1Policy  # noqa: E402
from .policy_v2 import F1PolicyV2  # noqa: E402

__all__ = ["F1Policy", "F1PolicyV2"]
