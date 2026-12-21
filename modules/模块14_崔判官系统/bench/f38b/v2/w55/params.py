# -*- coding: utf-8 -*-
"""W55 group baseline — frozen constants for the sparsity-limit study.

Reuses the W54 shared instrument **read-only** (never modified).  This module
only fixes the group-level canvas/seed/target口径 so that every leaf computes
the same numbers.

Frozen definitions (inherit W54, must not change)
-------------------------------------------------
* 核步 = one recorded ``tool_event`` write step.
* Loss ``L`` = crash core-step index − nearest *inclusive* earlier checkpoint
  (checkpoint protects itself); if none, fall back to session start.
* ``d`` = tolerated loss in core steps; protection = ``P(L <= d)``.
* density = #checkpoints / #core steps.

W55 adds no new crash model.  It only asks the *sparsity* question:
the minimal density that still guarantees ``P(L<=d) >= 1-alpha`` (Wilson lower
bound), below / above the structural 100%-protection line ``1/(d+1)``.
"""

from __future__ import annotations

# --- canvas ---------------------------------------------------------------
N_STEPS = 128                                    # finer than W54's 48; keeps DP tractable
CANVAS_SEEDS = (20261127, 20261128, 20261129)     # 3 canvases, fixed (pooled events)
ARM = "S3"

# --- model ----------------------------------------------------------------
RHO = 0.5
TIERS = ("low", "medium", "high")
DS = (1, 2, 3, 5, 10)
ALPHAS = (0.01, 0.05, 0.10)
R_MC = 400
CRASH_SEED = 20261127
Q_TAG = "W55S3"
Z95 = 1.959963984540054

# candidate strategies (uniform gets two variants: even spacing vs iid jitter)
STRATEGIES = ("uniform_even", "jitter_uniform", "x_hazard", "q_tilt", "oracle")

# search resolution
DENSITY_STEP = 0.001
K_BISECT_ITERS = 40
P_BISECT_ITERS = 40
THETA_BISECT_ITERS = 50


def ref_line(d: int) -> float:
    """100%-protection structural line: spacing d+1 -> density 1/(d+1)."""
    return 1.0 / (float(d) + 1.0)


def alpha_band_lo(d: int, alpha: float) -> float:
    """Closed-form uniform-spacing line for the 1-alpha target (flat hazard).

    Uniform spacing at density s protects ``(d+1)*s`` of steps; requiring
    ``>= 1-alpha`` gives ``s >= (1-alpha)/(d+1)``.  This is the lower edge of
    the region where q *could* matter.
    """
    return (1.0 - float(alpha)) / (float(d) + 1.0)
