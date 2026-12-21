#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W54 group-level shared instrument — density vs protection for strategy X.

Frozen definitions (W54 task block, must not be changed)
-------------------------------------------------------
* 核步 (core step) = one recorded ``tool_event`` write step.
* Loss ``L`` = crash core-step index − nearest *strictly earlier* checkpoint
  index (same session); if none, fall back to the session start.
* ``d`` = tolerated loss in core steps; ``d = 0`` => dense checkpointing.
* protection = ``P(L <= d)``.
* density = #checkpoints / #core steps (also report per-window count).

Declared crash model (model-conditional, NOT a real-world claim)
---------------------------------------------------------------
v3 coupled hazard ``crash_model_v3.hazard_v3(f, tier, rho)`` with ``rho = 0.5``
by default (half workload-independent latent risk + half v2 value-aligned
hazard).  Three tiers low/medium/high.  Crashes are independent Bernoulli
draws per step from that hazard (same model W53 declared).

Estimator ``lambda_hat`` = existing H1 ``qhat`` (W48 ``fit_calibration`` on the
W15 pooled S2 canvas; tier-blind).  X_hazard uses it as the risk intensity.

Everything is std-lib + numpy; deterministic seeds; no I/O besides reading the
existing trace JSONL through the frozen loaders.
"""

from __future__ import annotations

import hashlib
import math

import numpy as np

from .. import crash_model, crash_model_v3, trace_source
from ..w48 import equal_budget as eb
from ..w53 import canvas_scale

# ---------------------------------------------------------------------------
# frozen W54 constants
# ---------------------------------------------------------------------------
RHO = 0.5
TIERS = ("low", "medium", "high")
DS = (1, 2, 3, 5, 10)
N_STEPS = 48
R_MC = 500
CANVAS_SEED = 20261127
Q_TAG = "W54S3"
TARGETS = (0.90, 0.95)
Z95 = 1.959963984540054

# canonical density grid for the sweepable (non-threshold) strategies
DENSITY_GRID = (0.02, 0.05, 0.10, 0.15, 0.20, 0.30,
                0.40, 0.50, 0.65, 0.80, 0.90, 1.00)


# ---------------------------------------------------------------------------
# deterministic seeding / stats
# ---------------------------------------------------------------------------
def stable_seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 63)


def wilson_ci(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    if n <= 0:
        return (0.0, 1.0)
    p = k / float(n)
    den = 1.0 + z * z / n
    centre = p + z * z / (2.0 * n)
    margin = z * math.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)
    return (max(0.0, (centre - margin) / den), min(1.0, (centre + margin) / den))


# ---------------------------------------------------------------------------
# canvas: one synthetic session with realistic window structure
# ---------------------------------------------------------------------------
def _template_windows(tmpl):
    """Split a template's ``(window_index, bytes)`` list into window byte lists."""
    wins = []
    cur_wi = None
    cur = []
    for wi, bts in tmpl:
        if wi != cur_wi:
            if cur:
                wins.append(cur)
            cur = []
            cur_wi = wi
        cur.append(int(bts))
    if cur:
        wins.append(cur)
    return wins


def build_session(base: str, n_steps: int = N_STEPS, seed: int = CANVAS_SEED,
                  arm: str = "S3") -> dict:
    """Build exactly ``n_steps`` core steps in ONE session with window structure.

    Window sizes and step ordering come from real S3 session templates; bytes are
    i.i.d. draws from the pooled empirical ``bytes_logical`` distribution.  A
    fresh deterministic ``session_id`` makes the v3 risk hash independent of any
    other canvas.
    """
    templates, bytes_pool = canvas_scale.load_templates(base, arm)
    rng = np.random.default_rng(stable_seed("w54canvas", n_steps, seed, arm))
    windows: list[list[int]] = []
    total = 0
    while total < n_steps:
        tmpl = templates[int(rng.integers(len(templates)))]
        for win in _template_windows(tmpl):
            if total >= n_steps:
                break
            take = min(len(win), n_steps - total)
            windows.append([int(bytes_pool[int(rng.integers(len(bytes_pool)))])
                            for _ in range(take)])
            total += take
    assert total == n_steps, (total, n_steps)

    sid = "w54syn_%d_%d_%s" % (n_steps, seed, arm)
    max_bytes = max((b for w in windows for b in w), default=0) or 1
    feats = []
    seq = 0
    win_ranges = []
    for wi, arr in enumerate(windows):
        size = len(arr)
        start_idx = seq
        large = [(b / float(max_bytes)) >= 0.5 for b in arr]
        for pos, bts in enumerate(arr):
            run = 0.0
            left = large[pos] and pos > 0 and large[pos - 1]
            right = large[pos] and pos + 1 < size and large[pos + 1]
            if large[pos] and (left or right):
                run = 1.0
            feats.append(crash_model.StepFeature(
                session_id=sid,
                window_index=wi,
                seq=seq + 1,
                pos_in_window=pos,
                window_size=size,
                bytes_logical=int(bts),
                bytes_norm=bts / float(max_bytes),
                big_run_indicator=run,
            ))
            seq += 1
        win_ranges.append(list(range(start_idx, seq)))
    return {
        "sid": sid,
        "feats": feats,
        "n": n_steps,
        "windows": win_ranges,
        "window_sizes": [len(w) for w in windows],
    }


# ---------------------------------------------------------------------------
# estimator qhat (H1) and true hazard
# ---------------------------------------------------------------------------
def fit_qhat(base: str):
    """Fit the frozen H1 estimator on the W15 pooled S2 canvas (tier-blind)."""
    calib = trace_source.load_w15_pooled(base, arm="S2")
    model, diag = eb.fit_calibration(calib, "W15S2")
    return model, diag


def q_by_step(model, sess: dict, tag: str = Q_TAG) -> np.ndarray:
    """Per-step H1 qhat aligned with ``sess['feats']`` order."""
    return np.asarray(eb.predict_session_q(model, sess["feats"], tag), dtype=float)


def true_hazard(sess: dict, tier: str, rho: float = RHO) -> np.ndarray:
    return np.asarray([crash_model_v3.hazard_v3(f, tier, rho) for f in sess["feats"]],
                      dtype=float)


def crash_matrix(sess: dict, tier: str, rho: float, R: int, seed: int,
                 haz: np.ndarray | None = None) -> np.ndarray:
    """``R x n`` Bernoulli crash draws from the declared v3 hazard."""
    h = true_hazard(sess, tier, rho) if haz is None else np.asarray(haz, dtype=float)
    rng = np.random.default_rng(stable_seed("w54crash", sess["sid"], tier, rho, seed))
    return rng.random((int(R), sess["n"])) < h[None, :]


# ---------------------------------------------------------------------------
# placement strategies
# ---------------------------------------------------------------------------
def threshold_place(q: np.ndarray, theta: float) -> np.ndarray:
    """X_hazard: place a checkpoint when cumulative estimated risk reaches theta.

    A checkpoint at step ``i`` does NOT protect step ``i`` (it protects later
    steps); the accumulator resets after each placement.
    """
    n = q.size
    c = np.zeros(n, dtype=bool)
    acc = 0.0
    for i in range(n):
        acc += float(q[i])
        if acc >= theta:
            c[i] = True
            acc = 0.0
    return c


def bernoulli_place_many(p_vec: np.ndarray, n: int, R: int, seed: int) -> np.ndarray:
    """``R x n`` independent Bernoulli checkpoint draws with column probs ``p_vec``."""
    rng = np.random.default_rng(stable_seed("w54place", seed, n, float(np.sum(p_vec))))
    p = np.broadcast_to(np.asarray(p_vec, dtype=float), (n,))
    return rng.random((int(R), n)) < p[None, :]


def qtilt_p(q: np.ndarray, density: float, gamma: float = 1.0) -> np.ndarray:
    """``p_t ∝ q_t^gamma`` normalised so the mean checkpoint prob == density."""
    w = np.power(np.clip(np.asarray(q, dtype=float), 1e-12, None), float(gamma))
    mean_w = float(w.mean()) if w.size else 1.0
    if mean_w <= 0:
        return np.full(w.size, float(density))
    return np.clip(float(density) * w / mean_w, 0.0, 1.0)


def _dp_inclusive(weights: np.ndarray, n: int, C: int, d: int) -> np.ndarray:
    """Exact max weighted coverage for **inclusive** loss (checkpoint covers itself).

    W54's frozen definition forces dense checkpointing (C = n) to give
    protection 1 at ``d = 0``; therefore a checkpoint at step ``j`` covers
    ``j`` (L = 0).  Step ``j`` is covered iff some checkpoint lies in the window
    ``[j-d, j]``.  ``C`` points are placed exactly (``min(C, n)``).
    """
    w = np.asarray(weights, dtype=float)
    ceff = min(int(C), n)
    if ceff <= 0:
        return np.zeros(n, dtype=bool)
    # cov0[a] = weight covered among steps [0, a-1] by the virtual session start
    cov0 = np.zeros(n + 1)
    for b in range(1, n + 1):
        j = b - 1
        cov0[b] = cov0[b - 1] + (w[j] if j < d else 0.0)
    # mid[a][b] = weight of steps (a, b) covered by a checkpoint at a
    mid = [[0.0] * (n + 1) for _ in range(n)]
    for a in range(n):
        run = 0.0
        for b in range(a + 1, n + 1):
            j = b - 1
            if j > a and j - a <= d:
                run += w[j]
            mid[a][b] = run
    # tail[a] = weight of steps (a, n) covered by a checkpoint at a
    tail = [0.0] * n
    for a in range(n):
        run = 0.0
        for j in range(a + 1, n):
            if j - a <= d:
                run += w[j]
        tail[a] = run

    NEG = -1e18
    # c[m][a] = coverage of steps [0, a] with exactly m checkpoints, last at a
    prev = [NEG] * n
    par = [[-1] * n for _ in range(ceff + 1)]
    for a in range(n):
        val = cov0[a] + w[a]
        prev[a] = val
    best = NEG
    best_m = 1
    best_a = -1
    for a in range(n):
        val = prev[a] + tail[a]
        if val > best:
            best, best_m, best_a = val, 1, a
    for m in range(2, ceff + 1):
        cur = [NEG] * n
        for a in range(m - 1, n):
            bv = NEG
            ba = -1
            for ap in range(m - 2, a):
                v = prev[ap] + mid[ap][a]
                if v > bv:
                    bv, ba = v, ap
            if ba >= 0:
                cur[a] = bv + w[a]
                par[m][a] = ba
        prev = cur
        for a in range(m - 1, n):
            if prev[a] <= NEG / 2:
                continue
            val = prev[a] + tail[a]
            if val > best:
                best, best_m, best_a = val, m, a
    sel = []
    m, a = best_m, best_a
    while m >= 1 and a >= 0:
        sel.append(a)
        if m == 1:
            break
        a = par[m][a]
        m -= 1
    c = np.zeros(n, dtype=bool)
    for j in sel:
        if 0 <= int(j) < n:
            c[int(j)] = True
    return c


def dp_place(weights: np.ndarray, n: int, C: int, d: int) -> np.ndarray:
    """Exact-``C`` DP placement maximising weighted inclusive ``P(L<=d)``."""
    return _dp_inclusive(weights, n, C, d)


def oracle_place(haz: np.ndarray, n: int, C: int, d: int) -> np.ndarray:
    """Oracle placement: knows the true hazard (upper bound)."""
    return dp_place(haz, n, C, d)


def spacing_place(n: int, C: int, d: int) -> np.ndarray:
    """Structural (q-blind) optimal placement: uniform weights, same budget."""
    return dp_place(np.ones(n, dtype=float), n, C, d)


# ---------------------------------------------------------------------------
# loss + protection
# ---------------------------------------------------------------------------
def loss_vector(c: np.ndarray) -> np.ndarray:
    """Per-step loss ``L`` for a single deterministic placement vector.

    Inclusive convention (forced by W54's "dense => protection 1 at d=0"): a
    checkpoint at step ``i`` protects ``i`` itself (L = 0); otherwise the nearest
    checkpoint at index ``<= i`` is used, else the session start.
    """
    n = c.size
    L = np.empty(n, dtype=np.int64)
    last = -1
    for i in range(n):
        if c[i]:
            last = i
        L[i] = (i - last) if last >= 0 else (i + 1)
    return L


def loss_matrix(C: np.ndarray) -> np.ndarray:
    """Vectorised inclusive per-step loss for ``R x n`` placement booleans."""
    C = np.asarray(C, dtype=bool)
    R, n = C.shape
    idx = np.arange(n)
    M = np.where(C, idx[None, :], -1)
    acc = np.maximum.accumulate(M, axis=1)
    return np.where(acc >= 0, idx[None, :] - acc, idx[None, :] + 1)


def eval_det(c: np.ndarray, crash: np.ndarray, ds=DS) -> dict:
    """Protection for a deterministic placement vector over ``R x n`` crashes."""
    L = loss_vector(np.asarray(c, dtype=bool))
    events = int(crash.sum())
    out = {"events": events, "density": float(np.asarray(c, dtype=bool).sum()) / L.size}
    for d in ds:
        prot = L <= int(d)
        hits = int(np.count_nonzero(crash & prot[None, :]))
        lo, hi = wilson_ci(hits, events)
        out[int(d)] = {"hits": hits, "point": (hits / events) if events else 0.0,
                       "wilson": [lo, hi]}
    return out


def eval_many(C: np.ndarray, crash: np.ndarray, ds=DS) -> dict:
    """Protection for ``R x n`` placements (one placement per crash replicate)."""
    C = np.asarray(C, dtype=bool)
    L = loss_matrix(C)
    events = int(crash.sum())
    out = {"events": events,
           "density": float(C.sum()) / float(C.shape[0] * C.shape[1])}
    for d in ds:
        hits = int(np.count_nonzero(crash & (L <= int(d))))
        lo, hi = wilson_ci(hits, events)
        out[int(d)] = {"hits": hits, "point": (hits / events) if events else 0.0,
                       "wilson": [lo, hi]}
    return out


# ---------------------------------------------------------------------------
# X_hazard calibration: theta so E[L] == d under the supplied intensity
# ---------------------------------------------------------------------------
def expected_loss(haz: np.ndarray, L: np.ndarray) -> float:
    h = np.asarray(haz, dtype=float)
    den = float(h.sum())
    return float((h * L).sum() / den) if den > 0 else 0.0


def calibrate_theta(q: np.ndarray, haz: np.ndarray, d: float,
                    iters: int = 60) -> dict:
    """Bisection on theta so the estimated expected loss equals ``d``.

    The expectation uses ``haz`` as the event intensity and the placement induced
    by ``q`` (the intensity the strategy actually uses).  In leaf1 ``q`` is the
    H1 estimate; in leaf2 the caller passes the current posterior ``lambda_hat``
    as both ``q`` and ``haz`` (the strategy's own belief).
    """
    q = np.asarray(q, dtype=float)
    haz = np.asarray(haz, dtype=float)
    n = q.size
    hi = max(float(q.sum()) + 1.0, 1.0)
    lo = 1e-9

    def at(theta):
        c = threshold_place(q, theta)
        return c, expected_loss(haz, loss_vector(c))

    c_hi, el_hi = at(hi)
    if el_hi <= d:
        return {"theta": hi, "placement": c_hi, "expected_loss": el_hi,
                "density": float(c_hi.sum()) / n, "bound": "max"}

    for _ in range(int(iters)):
        mid = math.sqrt(lo * hi) if lo > 0 else 0.5 * (lo + hi)
        c, el = at(mid)
        if el < d:      # E[L] increases with theta
            lo = mid
        else:
            hi = mid
    theta = hi
    c, el = at(theta)
    return {"theta": theta, "placement": c, "expected_loss": el,
            "density": float(c.sum()) / n, "bound": None}


# ---------------------------------------------------------------------------
# frontier helpers
# ---------------------------------------------------------------------------
def monotone_envelope(points):
    """Sort by density and enforce non-decreasing protection (cumulative max)."""
    pts = sorted(points, key=lambda x: x[0])
    out = []
    best = -1.0
    for density, prot in pts:
        best = max(best, float(prot))
        out.append((float(density), best))
    return out


def density_for_target(points, target: float):
    """Minimal density whose (monotone) protection reaches ``target`` (interp)."""
    env = monotone_envelope(points)
    if not env:
        return None
    if env[-1][1] < target:
        return None
    for (d0, p0), (d1, p1) in zip(env, env[1:]):
        if p1 >= target and p0 < target:
            if p1 <= p0:
                return d1
            frac = (target - p0) / (p1 - p0)
            return d0 + frac * (d1 - d0)
    if env[0][1] >= target:
        return env[0][0]
    return env[-1][0]


def pareto_frontier(points):
    """Non-dominated (density lower, protection higher) points.

    ``points`` = list of dicts with ``density`` and ``protection``.  A point is
    dominated if another has density <= and protection >= (strict in one).
    """
    pts = [dict(p) for p in points]
    keep = []
    for a in pts:
        dominated = False
        for b in pts:
            if a is b:
                continue
            if (b["density"] <= a["density"] + 1e-12
                    and b["protection"] >= a["protection"] - 1e-12
                    and (b["density"] < a["density"] - 1e-12
                         or b["protection"] > a["protection"] + 1e-12)):
                dominated = True
                break
        a["dominated"] = dominated
        if not dominated:
            keep.append(a)
    return sorted(keep, key=lambda x: x["density"])


def per_window_counts(c: np.ndarray, sess: dict) -> list[int]:
    c = np.asarray(c, dtype=bool)
    return [int(c[w].sum()) for w in sess["windows"]]


__all__ = [
    "RHO", "TIERS", "DS", "N_STEPS", "R_MC", "CANVAS_SEED", "Q_TAG",
    "TARGETS", "DENSITY_GRID", "stable_seed", "wilson_ci",
    "build_session", "fit_qhat", "q_by_step", "true_hazard", "crash_matrix",
    "threshold_place", "bernoulli_place_many", "qtilt_p",
    "dp_place", "oracle_place", "spacing_place",
    "loss_vector", "loss_matrix", "eval_det", "eval_many",
    "expected_loss", "calibrate_theta",
    "monotone_envelope", "density_for_target", "pareto_frontier",
    "per_window_counts",
]
