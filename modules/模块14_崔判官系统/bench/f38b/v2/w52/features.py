# -*- coding: utf-8 -*-
"""W52 — observable feature views for the risk estimator (structural vs value).

The core discipline of W52: the estimator for crash **risk** must be built from
fields that are *not* value proxies, otherwise any apparent gain is leakage of the
work value ``v`` into ``q`` (the exact trap that made the W51 H1 ``qhat`` fail to
beat ``value_oracle``: it is a near-function of bytes).

Available real fields
---------------------
The real ``step_trace.jsonl`` rows (f38b W15/W40b) carry only::

    arm_id, bytes_logical, counted, coverage, decision_event, decision_rule,
    emitted, propensity, seed, session_id, step.seq, trigger_id, verified,
    window_index

From these :class:`crash_model.StepFeature` derives: ``pos_in_window``,
``window_size``, ``is_window_tail``, ``bytes_logical``, ``bytes_norm``,
``big_run_indicator``.  There is **no** tool-name / duration / retry / error-code
/ permission-denied / context-occupancy / concurrency field.

Feature partition
-----------------
* STRUCTURAL (risk-relevant, value-blind): position / tail / window-size / rank.
* VALUE (forbidden as estimator input): ``bytes_*`` / ``big_run_indicator``.
* PROXY (diagnostic only): ``obs_risk = risk_latent + N(0, sigma)`` — a stand-in
  for "a recorded tool-risk field that *would* carry the latent risk + noise".
  Sweeping ``sigma`` quantifies how much observable information is *required*.

``assert_no_value_features`` is the leakage guard (RED must raise).
"""

from __future__ import annotations

import hashlib
from typing import Sequence

import numpy as np

from .. import crash_model

#: Never allowed as estimator inputs (value proxies / the work value itself).
VALUE_FEATURE_NAMES = frozenset({
    "bytes", "bytes_logical", "bytes_norm", "big_run_indicator", "graded", "value",
})

#: Structural, value-blind risk views (the only real deployable inputs).
STRUCT_FEATURE_NAMES: tuple[str, ...] = (
    "pos_frac", "is_tail", "win_size_norm", "win_rank", "seq_rank",
)

#: Diagnostic observable-risk channel name (NOT a real field).
PROXY_FEATURE_NAME = "obs_risk"


def assert_no_value_features(names: Sequence[str]) -> bool:
    """Leakage guard: raise if any value-derived feature is present (RED must raise)."""
    bad = sorted(set(names) & VALUE_FEATURE_NAMES)
    if bad:
        raise AssertionError(
            "VALUE-LEAK: estimator feature set contains value-derived fields %r "
            "(would inflate AUC by leaking the work value v into q)" % (bad,)
        )
    return True


def _stable_rng(*parts) -> np.random.Generator:
    key = "|".join(str(p) for p in parts)
    seed = int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big")
    return np.random.default_rng(seed % (2 ** 63))


def session_struct_matrix(feats: Sequence[crash_model.StepFeature]) -> np.ndarray:
    """Structural, value-blind feature matrix ``(n, 5)`` for one session.

    Columns = :data:`STRUCT_FEATURE_NAMES`.  None of them reads ``bytes_*``.
    """
    n = len(feats)
    if n == 0:
        return np.zeros((0, len(STRUCT_FEATURE_NAMES)), dtype=float)
    max_win = max(1, max(f.window_size for f in feats))
    wins = sorted({f.window_index for f in feats})
    win_pos = {w: i for i, w in enumerate(wins)}
    nwin = max(1, len(wins) - 1)
    seqs = sorted(f.seq for f in feats)
    seq_pos = {s: i for i, s in enumerate(seqs)}
    nseq = max(1, len(seqs) - 1)
    out = np.empty((n, len(STRUCT_FEATURE_NAMES)), dtype=float)
    for i, f in enumerate(feats):
        out[i, 0] = f.pos_in_window / float(max(1, f.window_size))
        out[i, 1] = 1.0 if f.is_window_tail else 0.0
        out[i, 2] = f.window_size / float(max_win)
        out[i, 3] = win_pos[f.window_index] / float(nwin)
        out[i, 4] = seq_pos[f.seq] / float(nseq)
    return out


def session_value_matrix(feats: Sequence[crash_model.StepFeature]) -> np.ndarray:
    """Value features (bytes_norm, big_run) — for the leakage *canary* only."""
    n = len(feats)
    out = np.empty((n, 2), dtype=float)
    for i, f in enumerate(feats):
        out[i, 0] = f.bytes_norm
        out[i, 1] = f.big_run_indicator
    return out


def session_proxy_vector(
    feats: Sequence[crash_model.StepFeature], tier: str, sigma: float
) -> np.ndarray:
    """Diagnostic observable risk: ``clip(risk_latent + N(0, sigma), 0, 1)``.

    ``sigma = 0`` -> perfectly observable latent risk (oracle-observability upper
    bound); ``sigma -> inf`` -> pure noise (no information).  Noise is seeded by
    ``(session, window, seq, sigma)`` for reproducibility.
    """
    from .. import crash_model_v3

    out = np.empty(len(feats), dtype=float)
    for i, f in enumerate(feats):
        r = float(crash_model_v3.risk_latent(f, tier))
        if sigma <= 0.0:
            out[i] = r
        else:
            rng = _stable_rng("w52proxy", f.session_id, f.window_index, f.seq, "%.6f" % sigma)
            out[i] = float(min(1.0, max(0.0, r + rng.normal(0.0, sigma))))
    return out


def true_hazard_vector(
    feats: Sequence[crash_model.StepFeature], tier: str, rho: float
) -> np.ndarray:
    from .. import crash_model_v3

    return np.asarray([crash_model_v3.hazard_v3(f, tier, rho) for f in feats], dtype=float)


__all__ = [
    "VALUE_FEATURE_NAMES",
    "STRUCT_FEATURE_NAMES",
    "PROXY_FEATURE_NAME",
    "assert_no_value_features",
    "session_struct_matrix",
    "session_value_matrix",
    "session_proxy_vector",
    "true_hazard_vector",
]
