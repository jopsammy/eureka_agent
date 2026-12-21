# -*- coding: utf-8 -*-
"""W55 shared evaluation helpers (group baseline).

Read-only for leaves.  Loads the 3 fixed canvases, the frozen H1 estimator, the
declared v3 hazard, and crash matrices; provides pooled Wilson lower bounds so
every strategy is judged by the same rule:

    accept  <=>  wilson_lb(hits, events) >= 1 - alpha
"""

from __future__ import annotations

import math

import numpy as np

from ..w54 import instrument as ins
from . import params as P


def build_canvases(base: str, n_steps: int = P.N_STEPS,
                   seeds=P.CANVAS_SEEDS, arm: str = P.ARM) -> list[dict]:
    """Three deterministic canvases with their per-step q (H1 estimate)."""
    model, diag = ins.fit_qhat(base)
    out = []
    for s in seeds:
        sess = ins.build_session(base, n_steps=int(n_steps), seed=int(s), arm=arm)
        q = ins.q_by_step(model, sess, tag=P.Q_TAG)
        out.append({"seed": int(s), "sess": sess, "q": np.asarray(q, float),
                    "n": int(sess["n"])})
    return out


def tier_arrays(canvases: list[dict], tier: str, rho: float = P.RHO,
                R: int = P.R_MC, crash_seed: int = P.CRASH_SEED) -> list[dict]:
    """Per-canvas (true hazard, crash matrix) for one tier under the v3 model."""
    out = []
    for cv in canvases:
        sess = cv["sess"]
        haz = ins.true_hazard(sess, tier, rho)
        crash = ins.crash_matrix(sess, tier, rho, int(R), int(crash_seed), haz=haz)
        out.append({"seed": cv["seed"], "sess": sess, "q": cv["q"],
                    "n": cv["n"], "haz": haz, "crash": crash,
                    "events": int(crash.sum())})
    return out


def evaluate_det(c: np.ndarray, crash: np.ndarray, d: int) -> dict:
    """Deterministic placement -> (hits, events, density) at loss d."""
    ed = ins.eval_det(np.asarray(c, bool), crash, (int(d),))
    cell = ed[int(d)]
    return {"hits": int(cell["hits"]), "events": int(ed["events"]),
            "density": float(ed["density"])}


def evaluate_many(C: np.ndarray, crash: np.ndarray, d: int) -> dict:
    """R x n placement draws -> (hits, events, mean density) at loss d."""
    em = ins.eval_many(np.asarray(C, bool), crash, (int(d),))
    cell = em[int(d)]
    return {"hits": int(cell["hits"]), "events": int(em["events"]),
            "density": float(em["density"])}


def pool(cells: list[dict]) -> dict:
    """Pool (hits, events) across canvases; density = mean over canvases."""
    hits = sum(int(c["hits"]) for c in cells)
    ev = sum(int(c["events"]) for c in cells)
    dens = float(np.mean([c["density"] for c in cells])) if cells else 0.0
    lb, ub = ins.wilson_ci(hits, ev, P.Z95)
    return {"hits": hits, "events": ev, "density": dens,
            "point": (hits / ev) if ev else 0.0, "wilson": [float(lb), float(ub)]}


def wilson_lb(hits: int, events: int, z: float = P.Z95) -> float:
    return float(ins.wilson_ci(int(hits), int(events), z)[0])


def passes(hits: int, events: int, alpha: float) -> bool:
    return wilson_lb(hits, events) >= (1.0 - float(alpha)) - 1e-12


def hazard_cv(haz: np.ndarray) -> float:
    h = np.asarray(haz, float)
    m = float(h.mean())
    return float(h.std() / m) if m > 1e-12 else 0.0


def hazard_range(haz: np.ndarray) -> dict:
    h = np.asarray(haz, float)
    return {"min": float(h.min()), "mean": float(h.mean()), "max": float(h.max()),
            "ratio": float(h.max() / h.min()) if h.min() > 1e-12 else float("inf"),
            "cv": hazard_cv(h)}


__all__ = [
    "build_canvases", "tier_arrays", "evaluate_det", "evaluate_many", "pool",
    "wilson_lb", "passes", "hazard_cv", "hazard_range",
]
