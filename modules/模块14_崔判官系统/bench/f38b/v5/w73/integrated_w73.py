#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W73 integrated engine: W72 four-line best parts stitched into one config.

Integration (reused vs added)
-----------------------------
* **W72-A (scale law)**: reuse the streaming region process
  (``w72a.scale_model``: hot/cold two-point hazard, ``region_faults``,
  ``draw_regions``, ``n_regions``, ``structural_spacing``) as the *scale
  platform* (O(1)-memory streaming; scales to ``10^6``).
* **W72-B (signal v2)**: the estimator feeding ``qhat`` is parameterised by a
  *signal set* + *representation*:
    - ``rate``   : Gamma-Poisson rate of fault observations (causal, W72-A).
    - ``hawkes`` : exponentially-forgetting intensity (exponential memory =
      Hawkes kernel), stable in faults/step; ``alpha`` = bounded excitation gain.
    - signal ``v2``   : keep S2/S6 (tier-1 precursors == fault events); delete
      S3/S4/S5 (anti-precursors).
    - signal ``v1``   : *contaminated* -- also count anti-precursor S3/S4/S5
      pseudo-observations (flat spurious), which inflate the hazard belief.
    - ``v2+anom`` : add ``dur_anom`` (lift 2.67) hot-region precursor obs and a
      ``deny_retry`` (lift 8.35) confirmation bump after a hot fault.
* **W72-D (objectives)**: primary metric **O5 regret** against a *realised*
  oracle (V,C) frontier; auxiliary O-exp = E[L].  Coverage ``V`` is measured at
  **d=5** (W72-D tolerance -> structure is NOT coverage-optimal -> O5 is
  non-degenerate) AND at **d=19** (W72-A structural tolerance -> uniform spacing
  is coverage-optimal -> O5 degenerates; reported as the coverage-optimal
  regime).  E[L] is independent of d, so the W72-A ~20% anchor is preserved.
* **W72-E (thread arch)**: pure simulation, no processes.

Honest ceiling: model-conditional synthetic screening, NOT product / G3 / closure.
The signal-layer integration is at *estimator level* (parsimonious); contamination
/ booster rates are exposed as tunable and sensitivity-checked; the robust claims
are directional (v2 >= v1 in *cost-adjusted* terms; hawkes ~= rate; E[L] advantage
saturates at the overdispersion ceiling ~= 20%; O5 advantage is real only when the
structural spacing is not coverage-optimal, i.e. d < spacing-1).
"""

from __future__ import annotations

import hashlib
import math
import os
import sys

import numpy as np

# ---- reuse W72-A scale platform (frozen region process) --------------------
def _bootstrap():
    here = os.path.dirname(os.path.abspath(__file__))
    w72a = os.path.abspath(os.path.join(here, "..", "w72a"))
    if w72a not in sys.path:
        sys.path.insert(0, w72a)
    return here

_HERE = _bootstrap()
try:
    import scale_model as M  # type: ignore
except Exception:  # noqa: BLE001
    from . import scale_model as M  # type: ignore

# ---------------------------------------------------------------------------
# boxes
# ---------------------------------------------------------------------------
STRATEGIES = ("S-stride", "S-DP", "qhat-rate-v2", "qhat-hawkes-v2",
              "qhat-v1", "qhat-v2-anom", "oracle")
QHAT_VARIANTS = {
    "qhat-rate-v2":    {"signals": "v2",   "rep": "rate",   "anom": False},
    "qhat-hawkes-v2":  {"signals": "v2",   "rep": "hawkes", "anom": False},
    "qhat-v1":         {"signals": "v1",   "rep": "rate",   "anom": False},
    "qhat-v2-anom":    {"signals": "v2",   "rep": "hawkes", "anom": True},
}

D_LO = 5             # W72-D coverage tolerance (structure NOT coverage-optimal)
D_HI_STRUCT = 19     # W72-A structural tolerance (== spacing-1; coverage-optimal)

# signal-layer modelling constants (documented assumptions; sensitivity-checked)
R_ANTI = 0.15        # anti-precursor spurious obs per step (v1 contamination)
R_DUR = 0.03         # dur_anom hot-region precursor obs per step (v2+anom)
W_DUR = 0.50         # dur_anom partial-evidence weight
W_DENY = 0.50        # deny_retry confirmation weight per hot fault
BETA_DEFAULT = 0.05  # exponential-forgetting rate (Hawkes memory kernel; 1/step)
ALPHA_DEFAULT = 0.0  # excitation gain (0 = pure recency-weighted rate)

DEFAULT_CFG = dict(M.DEFAULT_CFG)


# ---------------------------------------------------------------------------
# estimator: observation stream -> spacing
# ---------------------------------------------------------------------------
class Estimator:
    """Online hazard belief -> spacing (causal; resets per region).

    ``rate``   : Gamma-Poisson ``hhat=(a0+k)/(b0+p)`` with k = fault-like
                 observations strictly *before* the current event (W72-A).
    ``hawkes`` : exponentially-forgetting intensity (stable); both fault mass
                 ``kd`` and exposure ``nd`` decay by ``exp(-beta*dt)``.
    """

    def __init__(self, cfg: dict, rep: str, anom: bool = False,
                 alpha: float = ALPHA_DEFAULT, beta: float = BETA_DEFAULT,
                 sign: float = 1.0, w_dur: float = W_DUR,
                 signals_v1: bool = False):
        self.mu = float(cfg["mu"])
        self.kappa = float(cfg["kappa"])
        self.a0 = self.mu * float(cfg["prior_m0"])
        self.b0 = float(cfg["prior_m0"])
        self.rep = rep
        self.anom = bool(anom)
        self.alpha = float(alpha)
        self.beta = float(beta)
        self.sign = float(sign)
        self.w_dur = float(w_dur)
        self.signals_v1 = bool(signals_v1)
        self.extra_weight = self.w_dur if self.anom else (
            1.0 if self.signals_v1 else self.w_dur)
        self.reset(region_hot=False)

    def reset(self, region_hot: bool):
        self.p = 0.0
        self.k = 0.0
        self._pending = 0.0
        self.kd = 0.0
        self.nd = 0.0
        self.last_p = 0.0
        self.region_hot = bool(region_hot)

    def belief(self) -> float:
        if self.rep == "hawkes":
            denom = self.b0 + self.nd
            return (self.a0 + self.kd) / denom if denom > 1e-9 else self.mu
        denom = self.b0 + self.p
        return (self.a0 + self.k) / denom if denom > 0 else self.mu

    def spacing(self) -> int:
        return max(1, int(round(math.sqrt(2.0 * self.kappa / max(self.belief(), 1e-9)))))

    def update(self, pos: float, is_fault: bool, is_extra: bool = False):
        pos = float(pos)
        if self.rep == "hawkes":
            dt = max(0.0, pos - self.last_p)
            dec = math.exp(-self.beta * dt)
            self.kd *= dec
            self.nd = self.nd * dec + dt
            if is_fault:
                gain = 1.0 + (W_DENY if (self.anom and self.region_hot) else 0.0)
                self.kd += gain + self.alpha
            elif is_extra:
                self.kd += self.extra_weight
            self.last_p = pos
            self.p = pos
            return
        # rate: apply previous event weight, then queue this one (causal)
        self.k += self._pending
        self._pending = 0.0
        self.p = pos
        if is_fault:
            w = 1.0 + (W_DENY if (self.anom and self.region_hot) else 0.0)
            self._pending = w
        elif is_extra:
            self._pending = self.sign * self.extra_weight
        else:
            self._pending = self.sign * 1.0


# ---------------------------------------------------------------------------
# streaming placement (faults accrue loss; obs drive estimator)
# ---------------------------------------------------------------------------
def _place(fault_pos, extra_pos, ell, est, d_hi):
    """Adaptive placement for one region.

    Returns (n_fault, sum_loss, n_cov_lo(d=5), n_cov_hi(d=d_hi), n_cp).
    """
    nf = len(fault_pos)
    ne = len(extra_pos)
    fi = 0
    ei = 0
    last_cp = 0.0
    S = est.spacing()
    ncp = 0
    n = 0
    sl = 0.0
    cov_lo = 0
    cov_hi = 0
    while fi < nf or ei < ne:
        if ei >= ne:
            take_fault = True
            p = float(fault_pos[fi])
        elif fi >= nf:
            take_fault = False
            p = float(extra_pos[ei])
        elif fault_pos[fi] <= extra_pos[ei]:
            take_fault = True
            p = float(fault_pos[fi])
        else:
            take_fault = False
            p = float(extra_pos[ei])
        if p > last_cp:
            adv = int((p - last_cp) // S)
            if adv > 0:
                last_cp += adv * S
                ncp += adv
        if take_fault:
            f = int(math.floor(p))
            loss = f - int(last_cp)
            if loss < 0:
                loss = 0
            n += 1
            sl += loss
            if loss <= D_LO:
                cov_lo += 1
            if loss <= d_hi:
                cov_hi += 1
            fi += 1
            est.update(p, is_fault=True)
        else:
            est.update(p, is_fault=False, is_extra=True)
            ei += 1
        S = est.spacing()
    if ell - 1 > last_cp:
        adv = int((ell - 1 - last_cp) // S)
        if adv > 0:
            ncp += adv
    return n, sl, cov_lo, cov_hi, ncp


def _place_const(fault_pos, ell, S, d_hi):
    """Vectorised constant-spacing placement; returns (n,sl,cov_lo,cov_hi,ncp)."""
    if len(fault_pos):
        f = np.floor(fault_pos).astype(np.int64)
        last_cp = (f // S) * S
        loss = np.maximum(f - last_cp, 0)
        n = int(f.size)
        sl = float(loss.sum())
        cov_lo = int((loss <= D_LO).sum())
        cov_hi = int((loss <= d_hi).sum())
    else:
        n, sl, cov_lo, cov_hi = 0, 0.0, 0, 0
    ncp = int(math.ceil(ell / S)) if ell > 0 else 0
    return n, sl, cov_lo, cov_hi, ncp


# ---------------------------------------------------------------------------
# one session, all strategies, shared faults (common random numbers)
# ---------------------------------------------------------------------------
def _gen_extra(ell, hot, kind, rng):
    rate = {"v1": R_ANTI, "anom": (R_DUR if hot else 0.0)}.get(kind, 0.0)
    if rate <= 0 or ell <= 0:
        return np.empty(0, dtype=float)
    k = int(rng.binomial(int(ell), min(rate, 1.0)))
    if k <= 0:
        return np.empty(0, dtype=float)
    pos = rng.random(k) * float(ell)
    pos.sort()
    return pos


def run_session(L, cfg, seed, alpha=ALPHA_DEFAULT, beta=BETA_DEFAULT,
                variants=None):
    variants = variants or QHAT_VARIANTS
    lens, haz = M.draw_regions(L, cfg, seed)
    d_hi = int(cfg["d"])
    kappa = float(cfg["kappa"])
    s_struct = max(1, int(round(M.structural_spacing(cfg))))

    acc = {s: {"n": 0, "sl": 0.0, "cov_lo": 0, "cov_hi": 0, "ncp": 0,
               "belief": 0.0, "nreg": 0} for s in STRATEGIES}
    rng_fault = np.random.default_rng(M._stable_seed("w73_faults", L, seed))
    rng_extra = np.random.default_rng(M._stable_seed("w73_extra", L, seed))

    for ell, h in zip(lens, haz):
        pos = M.region_faults(ell, h, rng_fault)
        hot = h >= 0.5 * (cfg["h_lo"] + cfg["h_hi"])
        for sname in ("S-stride", "S-DP"):
            _acc(acc[sname], _place_const(pos, ell, s_struct, d_hi))
        s_true = max(1, int(round(math.sqrt(2.0 * kappa / max(h, 1e-9)))))
        _acc(acc["oracle"], _place_const(pos, ell, s_true, d_hi))
        for sname, spec in variants.items():
            kind = ("v1" if spec["signals"] == "v1"
                    else ("anom" if spec.get("anom") else "none"))
            extra = _gen_extra(ell, hot, kind, rng_extra)
            est = Estimator(cfg, spec["rep"], anom=bool(spec.get("anom")),
                            alpha=alpha, beta=beta,
                            signals_v1=(spec["signals"] == "v1"))
            est.reset(region_hot=hot)
            _acc(acc[sname], _place(pos, extra, ell, est, d_hi))
            acc[sname]["belief"] += est.belief()
            acc[sname]["nreg"] += 1

    out = {}
    for s in STRATEGIES:
        a = acc[s]
        n = a["n"]
        out[s] = {
            "O_cov5": (a["cov_lo"] / n) if n else 0.0,
            "O_cov19": (a["cov_hi"] / n) if n else 0.0,
            "O_exp": (a["sl"] / n) if n else 0.0,
            "density": (a["ncp"] / L) if L else 0.0,
            "n_faults": int(n),
            "E_p": (a["belief"] / a["nreg"]) if a["nreg"] else None,
        }
    out["_meta"] = {"L": int(L), "n_regions": int(len(lens))}
    return out


def _acc(a, res):
    n, sl, cov_lo, cov_hi, ncp = res
    a["n"] += n
    a["sl"] += sl
    a["cov_lo"] += cov_lo
    a["cov_hi"] += cov_hi
    a["ncp"] += ncp


# ---------------------------------------------------------------------------
# MC aggregate over seeds
# ---------------------------------------------------------------------------
_MC_KEYS = ("O_cov5", "O_cov19", "O_exp", "density", "E_p")


def mc(L, cfg, seeds, alpha=ALPHA_DEFAULT, beta=BETA_DEFAULT, variants=None):
    rows = {s: {k: [] for k in _MC_KEYS} for s in STRATEGIES}
    nreg = 0
    for sd in seeds:
        r = run_session(L, cfg, sd, alpha=alpha, beta=beta, variants=variants)
        nreg = r["_meta"]["n_regions"]
        for s in STRATEGIES:
            for k in _MC_KEYS:
                v = r[s][k]
                if v is not None:
                    rows[s][k].append(float(v))
    out = {}
    for s in STRATEGIES:
        out[s] = {}
        for k in _MC_KEYS:
            xs = rows[s][k]
            out[s][k] = float(np.mean(xs)) if xs else None
            if k in ("O_exp", "O_cov5", "O_cov19"):
                out[s][k + "_sem"] = (float(np.std(xs, ddof=1) / math.sqrt(len(xs)))
                                      if len(xs) > 1 else 0.0)
    out["n_regions"] = int(nreg)
    out["seeds"] = list(seeds)
    return out


# ---------------------------------------------------------------------------
# realised oracle (V,C,E[L]) frontier across a kappa sweep (same lattice)
# ---------------------------------------------------------------------------
def oracle_frontier_realized(L, cfg, seeds, kappa_grid=None):
    if kappa_grid is None:
        kappa_grid = (1.0, 2.0, 3.0, 4.0, 6.0, 8.0, 10.0, 13.6,
                      18.0, 25.0, 35.0, 50.0, 70.0)
    d_hi = int(cfg["d"])
    pts = []
    for kap in kappa_grid:
        v5, v19, es, cs = [], [], [], []
        for sd in seeds:
            lens, haz = M.draw_regions(L, cfg, sd)
            rng = np.random.default_rng(M._stable_seed("w73_orf", L, sd))
            n = 0
            sl = 0.0
            c5 = 0
            c19 = 0
            ncp = 0
            for ell, h in zip(lens, haz):
                pos = M.region_faults(ell, h, rng)
                S = max(1, int(round(math.sqrt(2.0 * kap / max(h, 1e-9)))))
                nn, sl_, cl, ch, cp = _place_const(pos, ell, S, d_hi)
                n += nn
                sl += sl_
                c5 += cl
                c19 += ch
                ncp += cp
            if n > 0:
                v5.append(c5 / n)
                v19.append(c19 / n)
                es.append(sl / n)
                cs.append(ncp / L)
        if v5:
            pts.append({"V5": float(np.mean(v5)), "V19": float(np.mean(v19)),
                        "E_loss": float(np.mean(es)), "C": float(np.mean(cs)),
                        "kappa": float(kap)})
    return pts


def regret_vc(V, C, frontier_pts, key="V5", alpha=1.0, beta=1.0):
    """O5: min_g [alpha*(V_g - V)_+ + beta*(C - C_g)_+] against frontier ``key``."""
    best = float("inf")
    for g in frontier_pts:
        pen = alpha * max(0.0, g[key] - V) + beta * max(0.0, C - g["C"])
        if pen < best:
            best = pen
    return best if math.isfinite(best) else 0.0


__all__ = [
    "STRATEGIES", "QHAT_VARIANTS", "DEFAULT_CFG", "D_LO", "D_HI_STRUCT",
    "Estimator", "run_session", "mc", "oracle_frontier_realized", "regret_vc",
    "M", "R_ANTI", "R_DUR",
]
