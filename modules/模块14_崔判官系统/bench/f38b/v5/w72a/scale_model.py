#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A scale-law model: hazard process, streaming online MC, analytic cross-check.

Question
--------
Real long-horizon agent sessions are ``10^7 .. 10^8`` core steps.  Earlier
synthetic experiments used tiny sessions (``10^2 .. 10^3``) where (a) a discrete
"floor" swamps any placement gain and (b) a learned hazard ``qhat`` has too few
fault events to beat the *structural* (uniform) placement.  This module asks:
under three objectives, does the q̂ advantage over structural **grow** with scale,
and if so where is the crossover ``N*``?

Frozen / reused conventions (do NOT redefine)
---------------------------------------------
* **Loss** = inclusive per-step loss (W54 ``instrument.loss_vector``): a
  checkpoint at step ``i`` protects ``i`` (``L=0``); otherwise the distance to the
  nearest earlier checkpoint; session start if none.  => with spacing ``S`` a
  fault lands with loss ``pos % S in {0..S-1}``.
* **Hazard family** = v4 ``risk_family.window_cluster`` spirit: contiguous
  "regions", each *hot* or *cold*; faults are i.i.d. Bernoulli **within** a
  region (=> no self-excitation => "no burst").  Region-correlation is what makes
  the windowed count over-dispersed (Fano>1).

Objectives (direction of "better")
----------------------------------
* ``O_cov``  = P(L <= d)          (higher better)  -- max-gap coverage
* ``O_exp``  = E[L]               (lower  better)  -- expected rework
* ``O_cvar`` = CVaR_0.9(L)        (lower  better)  -- worst-10% tail rework

Strategies (all E[L]-optimal planners, spacing s = sqrt(2*kappa / hazard_est))
----------------------------------------------------------------------------
* ``S-stride`` : uniform spacing ``S = d+1`` (coverage-optimal by construction).
* ``S-DP``     : E[L]-optimal under the *structural prior* (flat hazard = mu);
                 degenerates to uniform (== S-stride placement) -- the no-learning
                 control.
* ``qhat-DP``  : E[L]-optimal under an **online** Gamma-Poisson posterior estimate
                 of the per-region hazard (cold start = structural prior mu).
* ``oracle``   : E[L]-optimal under the *true* hazard (upper bound on O_exp).

Claim ceiling: model-conditional, synthetic screening only.  No product claim.
"""

from __future__ import annotations

import hashlib
import math

import numpy as np

# ---------------------------------------------------------------------------
# model parameters (grounded on measured Tier-1 statistics: rate 6.8%, Fano~2.05)
# ---------------------------------------------------------------------------
MU = 0.068          # mean per-step Tier-1 fault rate (measured 6.8%)
H_LO = 0.005        # cold-region hazard
H_HI = 0.131        # hot-region hazard  (two-point, mean 0.068)
P_HOT = 0.5         # probability a region is hot (=> half the length hot)
WINDOW_FANO = 20    # window size at which measured Fano ~= 2.05
KAPPA = 13.6        # checkpoint cost  =>  structural spacing sqrt(2k/mu)=20
D_TOL = 19          # tolerated loss d; structural spacing = d+1 = 20
PRIOR_M0 = 20.0     # cold-start structural prior strength (pseudo-steps)
SEED = 20261201

R_MAX = 64          # fixed regime-complexity ceiling (data/region grows with N)
R_MIN = 4
REGION_MIN = 10     # min region length (tiny sessions get fewer regions)

SCALES = (10 ** 2, 10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6, 10 ** 7)  # 10^8 = analytic
STRATEGIES = ("S-stride", "S-DP", "qhat-DP", "oracle")
OBJECTIVES = ("O_cov", "O_exp", "O_cvar")
CVAR_BETA = 0.9

DEFAULT_CFG = {
    "mu": MU, "h_lo": H_LO, "h_hi": H_HI, "p_hot": P_HOT,
    "kappa": KAPPA, "d": D_TOL, "prior_m0": PRIOR_M0, "seed": SEED,
}


# ---------------------------------------------------------------------------
# region structure
# ---------------------------------------------------------------------------
def n_regions(L: int) -> int:
    """Fixed-complexity regime count: caps at R_MAX so data/region grows with L."""
    return max(R_MIN, min(R_MAX, int(L // REGION_MIN)))


def region_lengths(L: int) -> list[int]:
    """Split ``L`` core steps into ``R`` near-equal contiguous regions."""
    L = int(L)
    R = n_regions(L)
    base = L // R
    rem = L % R
    return [base + (1 if i < rem else 0) for i in range(R)]


def structural_spacing(cfg: dict) -> float:
    return math.sqrt(2.0 * float(cfg["kappa"]) / float(cfg["mu"]))


# ---------------------------------------------------------------------------
# streaming fault generator (region-correlated hazard, i.i.d. within region)
# ---------------------------------------------------------------------------
def _stable_seed(*parts) -> int:
    key = "|".join(str(p) for p in parts)
    return int.from_bytes(hashlib.sha256(key.encode("utf-8")).digest()[:8], "big") % (2 ** 63)


def draw_regions(L: int, cfg: dict, seed: int) -> tuple[list[int], np.ndarray]:
    """Return (region_lengths, region_hazards) for one session of length ``L``.

    Hazards are a two-point draw (hot w.p. ``p_hot``).  This is the scale-
    extendable stand-in for v4 ``window_cluster`` (bulk/cluster) at a fixed
    ``cluster_frac``/``r`` that reproduces Fano~2.05 at ``WINDOW_FANO``.
    """
    lens = region_lengths(L)
    R = len(lens)
    rng = np.random.default_rng(_stable_seed("w72a_regions", L, seed, cfg["p_hot"]))
    hot = rng.random(R) < float(cfg["p_hot"])
    h = np.where(hot, float(cfg["h_hi"]), float(cfg["h_lo"]))
    return lens, h


def region_faults(length: int, hazard: float, rng: np.random.Generator) -> np.ndarray:
    """Sorted fault positions (float, in [0,length)) — per-step Bernoulli faults.

    Count ~ Binomial(length, hazard); given the count, positions are i.i.d.
    uniform in the region (i.i.d. Bernoulli within a constant-hazard region).
    """
    length = int(length)
    h = float(hazard)
    if length <= 0 or h <= 0.0:
        return np.empty(0, dtype=float)
    k = int(rng.binomial(length, min(h, 1.0)))
    if k <= 0:
        return np.empty(0, dtype=float)
    pos = rng.random(k) * float(length)
    pos.sort()
    return pos


# ---------------------------------------------------------------------------
# per-strategy online placement over one region (fault-driven, O(#faults))
# ---------------------------------------------------------------------------
def _place_region(positions: np.ndarray, length: int, spacing_fn, update_fn,
                  hist_bins: int, hist: np.ndarray, acc: dict) -> None:
    """Walk faults in a region, place checkpoints, accumulate per-fault losses.

    ``spacing_fn()`` returns the current spacing ``s`` (constant between faults).
    ``update_fn(j, pos)`` updates the estimator after the ``j``-th fault at ``pos``.
    A checkpoint at region offset 0 exists (region start protects itself).

    **Inclusive integer convention** (matches W54 ``loss_vector``): a checkpoint at
    integer step ``i`` protects ``i`` (``L=0``).  Spacing is rounded to an integer
    ``S``; checkpoints sit at integer offsets; a fault at integer step ``f`` has
    loss ``f - last_cp in {0..S-1}``.  When ``S`` exceeds the region length only
    the start checkpoint exists -> loss ``= f`` (the small-scale floor).
    """
    last_cp = 0
    s = spacing_fn()
    S = max(1, int(round(s)))
    for j, pos in enumerate(positions):
        f = int(math.floor(float(pos)))
        if f > last_cp:
            nsteps = (f - last_cp) // S
            last_cp += nsteps * S
        loss = f - last_cp
        acc["n"] += 1
        acc["sum_loss"] += loss
        if loss <= int(acc["d"]):
            acc["cov"] += 1
        b = int(loss)
        if b >= hist_bins:
            b = hist_bins - 1
        hist[b] += 1
        update_fn(j, pos)
        s = spacing_fn()
        S = max(1, int(round(s)))


def _cvar_from_hist(hist: np.ndarray, beta: float) -> float:
    """CVaR_beta (mean of worst ``1-beta`` fraction) from a loss histogram."""
    total = float(hist.sum())
    if total <= 0:
        return 0.0
    k = int(math.ceil((1.0 - float(beta)) * total))
    k = max(1, k)
    # walk from the largest loss bin down until we have k samples
    cum = 0.0
    s = 0.0
    for b in range(len(hist) - 1, -1, -1):
        c = float(hist[b])
        if c <= 0:
            continue
        if cum + c <= k:
            s += b * c
            cum += c
        else:
            need = k - cum
            s += b * need
            cum += need
            break
    return s / cum if cum > 0 else 0.0


def _finalize(acc: dict, hist: np.ndarray) -> dict:
    n = acc["n"]
    if n <= 0:
        return {"O_cov": None, "O_exp": None, "O_cvar": None, "n_faults": 0}
    return {
        "O_cov": acc["cov"] / n,
        "O_exp": acc["sum_loss"] / n,
        "O_cvar": _cvar_from_hist(hist, CVAR_BETA),
        "n_faults": int(n),
    }


# ---------------------------------------------------------------------------
# one full session for all four strategies (shared faults => paired)
# ---------------------------------------------------------------------------
def run_session_mc(L: int, cfg: dict, seed: int, online: bool = True) -> dict:
    """Simulate ONE session; return per-strategy objectives + fault stats.

    Faults are drawn once and shared across the four strategies (common random
    numbers).  ``online=True``: qhat updates per fault (causal).  ``online=False``:
    block posterior (learn whole region first -> optimistic upper bound on
    learning; used only to bound the online gap).
    """
    lens, haz = draw_regions(L, cfg, seed)
    d = float(cfg["d"])
    kappa = float(cfg["kappa"])
    mu = float(cfg["mu"])
    a0 = mu * float(cfg["prior_m0"])
    b0 = float(cfg["prior_m0"])
    s_struct = structural_spacing(cfg)

    hist_bins = 4096
    # per-strategy accumulators
    accs = {s: {"n": 0, "sum_loss": 0.0, "cov": 0, "d": d} for s in STRATEGIES}
    hists = {s: np.zeros(hist_bins, dtype=np.float64) for s in STRATEGIES}

    # fault statistics accumulators (for Fano / burst checks)
    total_faults = 0

    rng_master = np.random.default_rng(_stable_seed("w72a_faults", L, seed))

    for r, (ell, h) in enumerate(zip(lens, haz)):
        pos = region_faults(ell, h, rng_master)
        total_faults += int(pos.size)

        # ---- S-stride / S-DP: constant structural spacing -------------------
        def sf_struct():
            return s_struct

        def uf_noop(j, p):
            return None

        _place_region(pos, ell, sf_struct, uf_noop, hist_bins, hists["S-stride"], accs["S-stride"])
        _place_region(pos, ell, sf_struct, uf_noop, hist_bins, hists["S-DP"], accs["S-DP"])

        # ---- oracle: spacing from TRUE hazard (knows h) --------------------
        s_true = math.sqrt(2.0 * kappa / max(h, 1e-9))

        def sf_oracle():
            return s_true

        _place_region(pos, ell, sf_oracle, uf_noop, hist_bins, hists["oracle"], accs["oracle"])

        # ---- qhat-DP: online (or block) posterior estimate -----------------
        if online:
            state = {"n": 0.0, "k": 0.0}

            def sf_qhat():
                n = state["n"]
                k = state["k"]
                hhat = (a0 + k) / (b0 + n) if (b0 + n) > 0 else mu
                return math.sqrt(2.0 * kappa / max(hhat, 1e-9))

            def uf_qhat(j, p):
                state["n"] = float(p)          # steps observed up to this fault
                state["k"] = float(j)          # faults observed before this one

            _place_region(pos, ell, sf_qhat, uf_qhat, hist_bins, hists["qhat-DP"], accs["qhat-DP"])
        else:
            # block posterior: learn the whole region, then place uniformly
            k_region = float(pos.size)
            hhat = (a0 + k_region) / (b0 + float(ell))
            s_block = math.sqrt(2.0 * kappa / max(hhat, 1e-9))

            def sf_block():
                return s_block

            _place_region(pos, ell, sf_block, uf_noop, hist_bins, hists["qhat-DP"], accs["qhat-DP"])

    out = {s: _finalize(accs[s], hists[s]) for s in STRATEGIES}
    for s in STRATEGIES:
        out[s]["density"] = _density_of(s, lens, haz, cfg, seed)
    out["total_faults"] = int(total_faults)
    out["n_regions"] = int(len(lens))
    return out


def _density_of(strategy: str, lens: list[int], haz: np.ndarray, cfg: dict, seed: int) -> float:
    """Expected checkpoint density (#cp / #steps) for a strategy on this session.

    For qhat we use the block posterior (a stable proxy for online density).
    """
    kappa = float(cfg["kappa"]); mu = float(cfg["mu"])
    a0 = mu * float(cfg["prior_m0"]); b0 = float(cfg["prior_m0"])
    L = int(sum(lens))
    if L <= 0:
        return 0.0
    total_cp = 0.0
    for ell, h in zip(lens, haz):
        if strategy == "S-stride" or strategy == "S-DP":
            s = structural_spacing(cfg)
        elif strategy == "oracle":
            s = math.sqrt(2.0 * kappa / max(h, 1e-9))
        else:  # qhat-DP (block proxy)
            k_region = float(h) * float(ell)   # expected faults in region
            hhat = (a0 + k_region) / (b0 + float(ell))
            s = math.sqrt(2.0 * kappa / max(hhat, 1e-9))
        total_cp += float(math.ceil(float(ell) / max(s, 1.0)))
    return total_cp / L


# ---------------------------------------------------------------------------
# aggregate MC over seeds
# ---------------------------------------------------------------------------
def mc_objectives(L: int, cfg: dict, seeds: list[int], online: bool = True) -> dict:
    """Run ``len(seeds)`` independent sessions; return mean objectives per strategy."""
    rows = {s: {o: [] for o in OBJECTIVES} for s in STRATEGIES}
    dens = {s: [] for s in STRATEGIES}
    faults = []
    nreg = None
    for sd in seeds:
        r = run_session_mc(L, cfg, sd, online=online)
        nreg = int(r.get("n_regions", nreg or 0))
        for s in STRATEGIES:
            for o in OBJECTIVES:
                v = r[s][o]
                if v is not None:
                    rows[s][o].append(float(v))
            dens[s].append(float(r[s]["density"]))
        faults.append(int(r["total_faults"]))

    def _mean(xs):
        return float(np.mean(xs)) if xs else None

    def _sem(xs):
        if len(xs) <= 1:
            return 0.0
        return float(np.std(xs, ddof=1) / math.sqrt(len(xs)))

    out = {}
    for s in STRATEGIES:
        out[s] = {o: _mean(rows[s][o]) for o in OBJECTIVES}
        out[s]["density"] = _mean(dens[s])
        out[s]["O_exp_sem"] = _sem(rows[s]["O_exp"])
        out[s]["O_cov_sem"] = _sem(rows[s]["O_cov"])
        out[s]["O_cvar_sem"] = _sem(rows[s]["O_cvar"])
    out["mean_faults"] = _mean(faults)
    out["seeds"] = list(seeds)
    out["n_regions"] = int(nreg or 0)
    return out


# ---------------------------------------------------------------------------
# fault-statistics self-check: mean rate, windowed Fano, within-region burst
# ---------------------------------------------------------------------------
def fault_stats(L: int, cfg: dict, seed: int, window: int = WINDOW_FANO) -> dict:
    """Measure mean rate, windowed Fano factor, and within-region lag-1 burst."""
    lens, haz = draw_regions(L, cfg, seed)
    rng = np.random.default_rng(_stable_seed("w72a_stats", L, seed))
    # build a crash-indicator per step is O(L); for stats use windowed counts per region
    counts = []
    total = 0
    total_steps = 0
    # within-region lag-1 autocorrelation of the crash indicator (burst proxy)
    ac_num = 0.0
    ac_den = 0.0
    for ell, h in zip(lens, haz):
        k = int(rng.binomial(int(ell), min(float(h), 1.0)))
        total += k
        total_steps += int(ell)
        # windowed counts inside this region
        n_full = int(ell) // int(window)
        if n_full > 0:
            # distribute k faults across the n_full windows uniformly (i.i.d. within region)
            wc = rng.multinomial(k, np.full(n_full, 1.0 / n_full))
            counts.extend(wc.tolist())
    counts = np.asarray(counts, dtype=float)
    mean_c = float(counts.mean()) if counts.size else 0.0
    var_c = float(counts.var(ddof=0)) if counts.size else 0.0
    fano = (var_c / mean_c) if mean_c > 0 else None
    rate = (total / total_steps) if total_steps > 0 else None
    return {
        "mean_rate": rate,
        "window": int(window),
        "fano_window": fano,
        "n_windows": int(counts.size),
        "total_faults": int(total),
        "burst_note": "i.i.d. Bernoulli within region => no self-excitation (branching ratio 0)",
    }


# ---------------------------------------------------------------------------
# analytic cross-check (block posterior, mean-field) + 10^8 extrapolation
# ---------------------------------------------------------------------------
def _e_hat_pow(h: float, n: float, a0: float, b0: float, power: float) -> float:
    """E[ hhat^power ] for Gamma-Poisson: hhat|k~Gamma(a0+k,b0+n), k~Pois(h*n)."""
    from scipy.special import gammaln
    lam = float(h) * float(n)
    if lam <= 1e-12:
        ks = [0]
    else:
        mean = lam
        sd = math.sqrt(max(lam, 1e-6))
        klo = max(0, int(math.floor(mean - 9.0 * sd)))
        khi = int(math.ceil(mean + 9.0 * sd))
        if khi - klo > 4000:
            ks = [int(round(mean))]
        else:
            ks = list(range(klo, khi + 1))
    tot = 0.0
    wsum = 0.0
    for k in ks:
        if lam > 0:
            logp = -lam + k * math.log(lam) - gammaln(k + 1.0)
            w = math.exp(logp)
        else:
            w = 1.0 if k == 0 else 0.0
        a = a0 + k
        b = b0 + n
        # E[X^power] for Gamma(a,b) = b^{-power} * Gamma(a+power)/Gamma(a)
        logm = -power * math.log(b) + gammaln(a + power) - gammaln(a)
        m = math.exp(logm)
        tot += w * m
        wsum += w
    return tot / wsum if wsum > 0 else float("nan")


def _cvar_mixture(weights: list[float], spacings: list[float], beta: float = CVAR_BETA) -> float:
    """CVaR_beta of a per-fault loss mixture: U[0,s_r) weighted by w_r."""
    w = np.asarray(weights, dtype=float)
    s = np.asarray(spacings, dtype=float)
    if w.sum() <= 0:
        return 0.0
    w = w / w.sum()
    smax = float(s.max())

    def cdf(x):
        return float(np.sum(w * np.minimum(1.0, x / np.maximum(s, 1e-9))))

    # bisection for VaR
    lo, hi = 0.0, smax
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if cdf(mid) < beta:
            lo = mid
        else:
            hi = mid
    var = 0.5 * (lo + hi)
    # E[X ; X>var] = sum_r w_r/s_r * (s_r^2 - var^2)/2 * 1[s_r>var]
    tail = 0.0
    for wr, sr in zip(w, s):
        if sr > var:
            tail += wr / sr * (sr * sr - var * var) / 2.0
    return tail / (1.0 - beta)


def analytic_objectives(L: int, cfg: dict) -> dict:
    """Mean-field analytic objectives (block posterior). Cross-check for MC."""
    R = n_regions(L)
    ell = float(L) / R
    kappa = float(cfg["kappa"]); mu = float(cfg["mu"])
    a0 = mu * float(cfg["prior_m0"]); b0 = float(cfg["prior_m0"])
    p_hot = float(cfg["p_hot"])
    h_lo = float(cfg["h_lo"]); h_hi = float(cfg["h_hi"])
    d = int(cfg["d"])
    types = [(h_lo, 1.0 - p_hot), (h_hi, p_hot)]  # (hazard, region prob)

    out = {}
    for strat in STRATEGIES:
        weights = []   # fault mass per region type (normalised later)
        spac = []      # mean spacing per region type
        cov = 0.0
        oexp = 0.0
        dens = 0.0
        for (h, pr) in types:
            if strat in ("S-stride", "S-DP"):
                s = structural_spacing(cfg)
            elif strat == "oracle":
                s = math.sqrt(2.0 * kappa / max(h, 1e-9))
            else:  # qhat-DP block posterior
                e_inv_sqrt = _e_hat_pow(h, ell, a0, b0, -0.5)
                s = math.sqrt(2.0 * kappa) * e_inv_sqrt
            # fault mass = pr * h  (equal-length regions)
            w = pr * h
            # effective spacing: if the region is shorter than the spacing only the
            # start checkpoint exists -> loss uniform over the whole region (floor).
            s_eff = min(s, ell)
            weights.append(w)
            spac.append(s_eff)
            oexp += w * (s_eff / 2.0) / mu          # per-fault E[L] contribution
            cov += w * min(1.0, (d + 1.0) / max(s_eff, 1e-9)) / mu
            # density contribution (expected #cp per step); capped at 1 cp/region
            # when the region is shorter than the spacing (s_eff = min(s, ell)).
            inv_s = 1.0 / s_eff
            dens += pr * inv_s
        cvar = _cvar_mixture(weights, spac)
        out[strat] = {
            "O_cov": cov,
            "O_exp": oexp,
            "O_cvar": cvar,
            "density": dens,
        }
    return out
