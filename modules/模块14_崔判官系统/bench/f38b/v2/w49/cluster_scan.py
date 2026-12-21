#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W49 leaf-2: clustering / placement upper-bound (Delta_ceiling) scan.

Question
--------
How strongly does ``Delta_ceiling = P_oracle - P_uniform`` (equal total number of
checkpoints ``C``) depend on *how clustered* the crash hazard is, and roughly
where does the real v2 hazard sit on that clustering scale?

Model (model-conditional; NOT a claim about the real world)
-----------------------------------------------------------
* Geometry is the real f38-b session geometry (per-window step counts, seq gaps).
* ``flat``   : hazard all equal (no dispersion)  -> reference.
* ``iid``    : each step independently danger with stationary share ``pi_D``.
* ``ell>1``  : 2-state Markov, fixed marginal mean ``mu_tier`` and contrast
               ``R = h_hi/h_lo``; persistence ``p = P(D->D) = 1 - 1/ell``.
               ``h_hi`` is snapped to <= 1.0 (h_lo rebalanced to keep the mean).
* Oracle = DP that, knowing the true per-step hazard ``h_i``, picks <= C points
  to maximise covered hazard mass. Uniform = ``crash_model.place_uniform``
  geometry (k per working window, uniform within window); its expected covered
  mass is computed *exactly* (linearity -> per-step cover probability ``q_i``),
  with an explicit >=1000-trial MC cross-check recorded.

Read-only on traces; writes only into a run-scoped evidence directory.
Offline only. std-lib only. Seeded. Code-level deadline inside the script.

W49 leaf-2 (not claiming closure).
"""

from __future__ import annotations

import bisect
import datetime as _dt
import itertools
import json
import math
import os
import random
import statistics
import sys
import time
import traceback
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2 import crash_model, trace_source  # noqa: E402

# ---------------------------------------------------------------------------
# Frozen experiment knobs
# ---------------------------------------------------------------------------
MASTER_SEED = 20261127
PI_D = 0.30          # stationary danger share
R_CONTRAST = 5.0     # hazard contrast h_hi / h_lo
D_GRID = (1, 2, 3, 5)
K_GRID = (1, 2)
TIERS = ("low", "medium", "high")
ARMS = ("S3", "S2k3")
R_REAL = 96          # hazard realisations per (session, mode)
BOOT_B = 400         # bootstrap resamples
DEADLINE_S = 240.0   # code-level deadline (< 280 s hard cap)
THRESH = {"lt5": 0.05, "m5_15": 0.15}  # pp bands


def stable_seed(*parts):
    """Process-independent seed (Python's builtin hash is salted per run)."""
    s = "|".join(str(p) for p in parts)
    return MASTER_SEED + (zlib.crc32(s.encode("utf-8")) & 0x7FFFFFFF)


class Deadline:
    def __init__(self, seconds: float):
        self.t0 = time.monotonic()
        self.seconds = float(seconds)

    def elapsed(self) -> float:
        return time.monotonic() - self.t0

    def check(self, where: str) -> None:
        if self.elapsed() > self.seconds:
            raise TimeoutError("deadline %.0fs exceeded at %s (elapsed %.1fs)"
                               % (self.seconds, where, self.elapsed()))


# ---------------------------------------------------------------------------
# Oracle DP  (known per-step hazard, maximise covered mass with <= C points)
# ---------------------------------------------------------------------------
# Steps are 1..N in session order. ``seq[i-1]`` = write-step seq of step i.
# A checkpoint at position ``a`` covers steps ``a+1 .. b`` (the checkpoint itself
# is governed by its predecessor). ``a = 0`` is the virtual session start at
# ``seq[0]-1``. A step i is covered iff ``seq[i-1] - seq[ref] <= d``.

def _cov_tables(seq, h, d):
    n = len(seq)
    pref = [0.0] * (n + 1)
    for i in range(1, n + 1):
        pref[i] = pref[i - 1] + h[i - 1]
    # hi[a] = number of steps i with seq[i-1] <= ref(a) + d  (seq is increasing)
    hi = [0] * (n + 1)
    first = seq[0]
    for a in range(0, n + 1):
        ref = (first - 1.0) if a == 0 else float(seq[a - 1])
        hi[a] = bisect.bisect_right(seq, ref + d)
    return pref, hi


def _cov(pref, hi, a, b):
    if b <= a:
        return 0.0
    up = hi[a]
    if up > b:
        up = b
    if up <= a:
        return 0.0
    return pref[up] - pref[a]


def oracle_budget_curve(h, seq, d, c_max):
    """Return list ``best[C]`` = best absolute covered mass with <= C points, C=0..c_max."""
    n = len(seq)
    pref, hi = _cov_tables(seq, h, d)
    best = [0.0] * (c_max + 1)
    best[0] = _cov(pref, hi, 0, n)
    if c_max <= 0 or n == 0:
        for c in range(1, c_max + 1):
            best[c] = best[0]
        return best
    neg = -1e18
    f = [[neg] * (n + 1) for _ in range(c_max + 1)]
    for b in range(1, n + 1):
        f[1][b] = _cov(pref, hi, 0, b)
    for m in range(2, c_max + 1):
        for b in range(1, n + 1):
            bb = neg
            for a in range(1, b):
                v = f[m - 1][a] + _cov(pref, hi, a, b)
                if v > bb:
                    bb = v
            f[m][b] = bb
    running = best[0]
    for m in range(1, c_max + 1):
        inner = running
        for a in range(1, n + 1):
            if f[m][a] > -1e17:
                v = f[m][a] + _cov(pref, hi, a, n)
                if v > inner:
                    inner = v
        if inner > running:
            running = inner
        best[m] = running
    return best


def oracle_value(h, seq, d, c):
    tot = sum(h)
    if tot <= 0:
        return 0.0
    return oracle_budget_curve(h, seq, d, c)[c] / tot


def oracle_bruteforce(h, seq, d, c):
    """Independent enumeration oracle (small N) for red/green self-check."""
    n = len(seq)
    tot = sum(h)
    if tot <= 0:
        return 0.0
    best = 0.0
    for m in range(0, c + 1):
        for pts in itertools.combinations(range(1, n + 1), m):
            covered = 0.0
            for i in range(1, n + 1):
                prev = [p for p in pts if p < i]
                ref = seq[prev[-1] - 1] if prev else seq[0] - 1
                if seq[i - 1] - ref <= d:
                    covered += h[i - 1]
            if covered > best:
                best = covered
    return best / tot


# ---------------------------------------------------------------------------
# Session geometry helpers
# ---------------------------------------------------------------------------

def session_geometry(session):
    feats = session.features()
    seq = [f.seq for f in feats]
    wins = {}
    for idx, f in enumerate(feats):
        wins.setdefault(f.window_index, []).append(idx)
    return feats, seq, wins


def budget_c(wins, k):
    return sum(min(k, len(v)) for v in wins.values())


def uniform_step_cover_prob(seq, wins, k, d):
    """Exact per-step cover probability under place_uniform geometry.

    Enumerates all k-per-window placements (small windows) and returns
    ``q[i]`` = fraction of placements covering step i. Linearity gives the
    exact expected covered mass ``sum_i h_i q_i`` (equivalent to MC infinity).
    """
    n = len(seq)
    per_win = []
    for wi in sorted(wins):
        idxs = wins[wi]
        kk = min(k, len(idxs))
        per_win.append((idxs, list(itertools.combinations(range(len(idxs)), kk))))
    cover = [0] * n
    total = 0
    for combo in itertools.product(*[c for _, c in per_win]):
        chosen = []
        for (idxs, _), loc in zip(per_win, combo):
            for j in loc:
                chosen.append(idxs[j])
        chosen.sort()
        total += 1
        # nearest earlier chosen index for each step
        ci = 0
        last = -1
        for i in range(n):
            while ci < len(chosen) and chosen[ci] < i:
                last = chosen[ci]
                ci += 1
            if last >= 0:
                if seq[i] - seq[last] <= d:
                    cover[i] += 1
            else:
                if seq[i] - (seq[0] - 1) <= d:
                    cover[i] += 1
    if total == 0:
        return [0.0] * n, 0
    return [c / total for c in cover], total


def uniform_expected_value(h, q):
    tot = sum(h)
    if tot <= 0:
        return 0.0
    return sum(h[i] * q[i] for i in range(len(h))) / tot


def uniform_mc_value(h, seq, wins, k, d, trials, seed):
    """Explicit MC (sanctioned >=1000-trial cross-check of q_i)."""
    rng = random.Random(seed)
    wl = [(wi, wins[wi]) for wi in sorted(wins)]
    tot = sum(h)
    if tot <= 0 or not wl:
        return 0.0
    acc = 0.0
    for _ in range(trials):
        chosen = []
        for wi, idxs in wl:
            kk = min(k, len(idxs))
            for j in rng.sample(range(len(idxs)), kk):
                chosen.append(idxs[j])
        chosen.sort()
        mass = 0.0
        last = -1
        ci = 0
        for i in range(len(h)):
            while ci < len(chosen) and chosen[ci] < i:
                last = chosen[ci]
                ci += 1
            ref = seq[last] if last >= 0 else seq[0] - 1
            if seq[i] - ref <= d:
                mass += h[i]
        acc += mass / tot
    return acc / trials


# ---------------------------------------------------------------------------
# Clustered hazard generation (fixed marginal mean, only cluster length varies)
# ---------------------------------------------------------------------------

def tier_session_mu(feats, tier):
    if not feats:
        return 0.0
    return sum(crash_model.hazard(f, tier) for f in feats) / float(len(feats))


def _levels(mu):
    lo = mu / (PI_D * R_CONTRAST + (1.0 - PI_D))
    hi = R_CONTRAST * lo
    if hi > 1.0:
        hi = 1.0
        lo = max(0.0, (mu - PI_D) / (1.0 - PI_D))
    return lo, hi


def gen_hazard(n, mu, mode, seed):
    """mode: 'flat' | 'iid' | integral ell (as str or int)."""
    if n <= 0:
        return []
    if mode == "flat":
        return [mu] * n
    lo, hi = _levels(mu)
    rng = random.Random(seed)
    if mode == "iid":
        return [hi if rng.random() < PI_D else lo for _ in range(n)]
    ell = int(mode)
    if ell <= 1:
        # ell==1 == no persistence; treat as iid for a clean reference
        return [hi if rng.random() < PI_D else lo for _ in range(n)]
    p = 1.0 - 1.0 / ell
    q = PI_D * (1.0 - p) / (1.0 - PI_D)
    state = "D" if rng.random() < PI_D else "H"
    out = []
    for i in range(n):
        if i > 0:
            if state == "D":
                state = "D" if rng.random() < p else "H"
            else:
                state = "D" if rng.random() < q else "H"
        out.append(hi if state == "D" else lo)
    return out


C_MODES = ("flat", "iid", "2", "3", "5", "8", "12")


# ---------------------------------------------------------------------------
# Real-trace clustering diagnostics
# ---------------------------------------------------------------------------

def lag1(vals):
    n = len(vals)
    if n < 3:
        return None
    m = sum(vals) / n
    var = sum((v - m) ** 2 for v in vals) / n
    if var <= 1e-15:
        return None
    cov = sum((vals[i] - m) * (vals[i + 1] - m) for i in range(n - 1)) / (n - 1)
    return cov / var


def danger_runs(mask):
    runs = []
    c = 0
    for v in mask + [False]:
        if v:
            c += 1
        elif c > 0:
            runs.append(c)
            c = 0
    return runs


def top_fraction_mass(h, frac):
    if not h:
        return 0.0
    tot = sum(h)
    if tot <= 0:
        return 0.0
    k = max(1, int(round(frac * len(h))))
    return sum(sorted(h, reverse=True)[:k]) / tot


def real_cluster_stats(ds, tier):
    """Per-arm/tier clustering diagnostics on the real v2 hazard sequences."""
    lag_vals = []
    run_vals = []
    conc = {0.1: [], 0.2: [], 0.3: []}
    h_all = []
    per_session = []
    thr = crash_model.TIER_PARAMS[tier]["proxy_threshold"]
    for sid, s in sorted(ds.sessions.items()):
        feats, seq, wins = session_geometry(s)
        if not feats:
            continue
        h = [crash_model.hazard(f, tier) for f in feats]
        rs = [crash_model.risk_score(f, tier) for f in feats]
        h_all += h
        a = lag1(h)
        if a is not None:
            lag_vals.append(a)
        mask = [r >= thr for r in rs]
        run_vals += danger_runs(mask)
        for fr in conc:
            conc[fr].append(top_fraction_mass(h, fr))
        per_session.append({
            "session": sid, "n": len(h),
            "mu": round(sum(h) / len(h), 4),
            "lag1": None if a is None else round(a, 4),
            "danger_runs": danger_runs(mask),
            "top30_mass": round(top_fraction_mass(h, 0.3), 4),
        })
    return {
        "n_steps": len(h_all),
        "mu": round(sum(h_all) / len(h_all), 4) if h_all else 0.0,
        "lag1_mean": round(statistics.fmean(lag_vals), 4) if lag_vals else None,
        "lag1_values": [round(v, 4) for v in lag_vals],
        "danger_mean_run": round(statistics.fmean(run_vals), 4) if run_vals else None,
        "danger_runs_hist": {str(k): run_vals.count(k) for k in sorted(set(run_vals))},
        "top_mass": {("%d%%" % int(f * 100)): round(statistics.fmean(v), 4)
                     for f, v in conc.items() if v},
        "proxy_threshold": thr,
        "per_session": per_session,
    }


def synthetic_lag1_table(mu, n=2000, seed=MASTER_SEED + 991):
    """lag-1 autocorr of the hazard sequence for each synthetic mode (long chain)."""
    out = {}
    for mode in C_MODES:
        vals = []
        for r in range(12):
            h = gen_hazard(n, mu, mode, seed=seed + r * 17)
            a = lag1(h)
            if a is not None:
                vals.append(a)
        out[mode] = round(statistics.fmean(vals), 4) if vals else None
    return out


def synthetic_run_table(mu, n=2000, seed=MASTER_SEED + 992):
    """Mean danger-run length for each synthetic mode, danger = state h_hi."""
    lo, hi = _levels(mu)
    out = {}
    for mode in C_MODES:
        means = []
        for r in range(12):
            h = gen_hazard(n, mu, mode, seed=seed + r * 19)
            mask = [v > (lo + hi) / 2.0 for v in h]
            rr = danger_runs(mask)
            if rr:
                means.append(statistics.fmean(rr))
        out[mode] = round(statistics.fmean(means), 4) if means else None
    return out


def estimate_ell_hat(lag_real, run_real, lag_tab, run_tab):
    """Map real diagnostics onto the synthetic cluster-length scale."""
    res = {}

    def nearest(table, target):
        best, bmode, bd = None, None, None
        for mode, val in table.items():
            if val is None:
                continue
            d = abs(val - target)
            if bd is None or d < bd:
                bd, best, bmode = d, val, mode
        return bmode, best, bd

    if lag_real is not None:
        mode, val, dist = nearest(lag_tab, lag_real)
        res["by_lag1"] = {
            "real_lag1": lag_real, "nearest_mode": mode,
            "mode_lag1": val, "abs_dist": None if dist is None else round(dist, 4),
            "note": ("real lag1 is negative/below the iid end -> at most the weakest "
                     "clustering (ell ~ 1); the 2-state family does not capture "
                     "anti-clustered saw-tooth structure"),
        }
    if run_real is not None:
        mode, val, dist = nearest(run_tab, run_real)
        res["by_run_length"] = {
            "real_danger_run": run_real, "nearest_mode": mode,
            "mode_run": val, "abs_dist": None if dist is None else round(dist, 4),
        }
    return res


# ---------------------------------------------------------------------------
# Pooled Delta_ceiling with bootstrap CI
# ---------------------------------------------------------------------------

def pooled_delta(units):
    """units: list of dicts {vo, vu, mass, session}. Returns pooled raw Delta."""
    m = sum(u["mass"] for u in units)
    if m <= 0:
        return 0.0, 0.0, 0.0
    po = sum(u["vo"] for u in units) / m
    pu = sum(u["vu"] for u in units) / m
    return po, pu, po - pu


def bootstrap_delta(units, b=BOOT_B, seed=MASTER_SEED):
    rng = random.Random(seed)
    n = len(units)
    if n == 0:
        return (0.0, 0.0)
    ds = []
    for _ in range(b):
        m = 0.0
        so = 0.0
        su = 0.0
        for _ in range(n):
            u = units[rng.randrange(n)]
            m += u["mass"]
            so += u["vo"]
            su += u["vu"]
        ds.append((so - su) / m if m > 0 else 0.0)
    ds.sort()
    lo = ds[int(0.025 * (b - 1))]
    hi = ds[int(0.975 * (b - 1))]
    return (lo, hi)


# ---------------------------------------------------------------------------
# Main scan
# ---------------------------------------------------------------------------

def run_scan(datasets, deadline):
    rows = []
    flat_baseline = {}
    realizations_record = {}

    # precompute geometries
    geo = {}
    for arm in ARMS:
        ds = datasets[arm]
        geo[arm] = {}
        for sid, s in sorted(ds.sessions.items()):
            feats, seq, wins = session_geometry(s)
            mu = {t: tier_session_mu(feats, t) for t in TIERS}
            qs = {}
            for k in K_GRID:
                for d in D_GRID:
                    q, nplc = uniform_step_cover_prob(seq, wins, k, d)
                    qs[(k, d)] = (q, nplc)
            geo[arm][sid] = {"feats": feats, "seq": seq, "wins": wins,
                             "mu": mu, "qs": qs}

    # flat reference per (arm,k,d)
    for arm in ARMS:
        for k in K_GRID:
            for d in D_GRID:
                units = []
                for sid, g in geo[arm].items():
                    seq, wins = g["seq"], g["wins"]
                    c = budget_c(wins, k)
                    q, _ = g["qs"][(k, d)]
                    for r in range(R_REAL):
                        h = gen_hazard(len(seq), 1.0, "flat", seed=MASTER_SEED + r)
                        vo = oracle_value(h, seq, d, c) * sum(h)
                        vu = uniform_expected_value(h, q) * sum(h)
                        units.append({"vo": vo, "vu": vu, "mass": sum(h), "session": sid})
                po, pu, delta = pooled_delta(units)
                ci = bootstrap_delta(units, seed=MASTER_SEED + k * 131 + d)
                flat_baseline[(arm, k, d)] = {"p_oracle": po, "p_uniform": pu,
                                              "delta": delta, "ci": ci}
                deadline.check("flat %s k%d d%d" % (arm, k, d))

    # clustered / iid scan
    for arm in ARMS:
        for tier in TIERS:
            for k in K_GRID:
                for d in D_GRID:
                    structural = flat_baseline[(arm, k, d)]["delta"]
                    # tier-aligned flat reference (same per-session mu weights) so
                    # that delta_cluster is exactly 0 for the flat row.
                    flat_tier_units = []
                    for sid, g in geo[arm].items():
                        seq, wins = g["seq"], g["wins"]
                        c = budget_c(wins, k)
                        q, _ = g["qs"][(k, d)]
                        h = gen_hazard(len(seq), g["mu"][tier], "flat",
                                       seed=stable_seed(arm, tier, sid, "flat", k, d, 0))
                        m = sum(h)
                        flat_tier_units.append({
                            "vo": oracle_value(h, seq, d, c) * m,
                            "vu": uniform_expected_value(h, q) * m,
                            "mass": m, "session": sid})
                    _, _, base_tier = pooled_delta(flat_tier_units)
                    for mode in C_MODES:
                        units = []
                        realized_mu = []
                        for sid, g in geo[arm].items():
                            seq = g["seq"]
                            wins = g["wins"]
                            n = len(seq)
                            mu = g["mu"][tier]
                            c = budget_c(wins, k)
                            q, _ = g["qs"][(k, d)]
                            nrep = 1 if mode == "flat" else R_REAL
                            for r in range(nrep):
                                sseed = stable_seed(arm, tier, sid, mode, k, d, r)
                                h = gen_hazard(n, mu, mode, seed=sseed)
                                if not h:
                                    continue
                                realized_mu.append(sum(h) / n)
                                mass = sum(h)
                                vo = oracle_value(h, seq, d, c) * mass
                                vu = uniform_expected_value(h, q) * mass
                                units.append({"vo": vo, "vu": vu, "mass": mass,
                                              "session": sid})
                        if not units:
                            continue
                        po, pu, delta = pooled_delta(units)
                        ci = bootstrap_delta(
                            units, seed=stable_seed("boot", arm, tier, k, d, mode))
                        delta_cluster = delta - base_tier
                        ci_cluster = (ci[0] - base_tier, ci[1] - base_tier)
                        per_session = {}
                        for u in units:
                            per_session.setdefault(u["session"], []).append(u)
                        ps = {}
                        for sid, us in per_session.items():
                            a, b, dd = pooled_delta(us)
                            ps[sid] = round(dd, 4)
                        rows.append({
                            "arm": arm, "tier": tier, "k": k, "d": d, "c": mode,
                            "c_by_session": {sid: budget_c(g["wins"], k)
                                             for sid, g in geo[arm].items()},
                            "p_oracle": round(po, 4), "p_uniform": round(pu, 4),
                            "delta_raw": round(delta, 4),
                            "delta_raw_ci": [round(ci[0], 4), round(ci[1], 4)],
                            "delta_cluster": round(delta_cluster, 4),
                            "delta_cluster_ci": [round(ci_cluster[0], 4),
                                                 round(ci_cluster[1], 4)],
                            "flat_delta_ref": round(base_tier, 4),
                            "structural_flat_delta": round(structural, 4),
                            "realized_mu_mean": round(statistics.fmean(realized_mu), 4),
                            "per_session_delta_raw": ps,
                        })
                    deadline.check("%s %s k%d d%d" % (arm, tier, k, d))
    return rows, flat_baseline, geo


def band(x):
    ax = abs(x)
    if ax < THRESH["lt5"]:
        return "<5pp"
    if ax < THRESH["m5_15"]:
        return "5-15pp"
    return ">=15pp"


def build_judgment(rows):
    summary = {}
    for metric in ("delta_raw", "delta_cluster"):
        counts = {"<5pp": 0, "5-15pp": 0, ">=15pp": 0}
        hot = []
        maxrow = None
        for r in rows:
            b = band(r[metric])
            counts[b] += 1
            if maxrow is None or abs(r[metric]) > abs(maxrow[metric]):
                maxrow = r
            if b == ">=15pp":
                hot.append({"arm": r["arm"], "tier": r["tier"], "k": r["k"],
                            "d": r["d"], "c": r["c"], metric: r[metric]})
        summary[metric] = {
            "counts": counts,
            "max": {"value": maxrow[metric], "arm": maxrow["arm"],
                    "tier": maxrow["tier"], "k": maxrow["k"], "d": maxrow["d"],
                    "c": maxrow["c"]} if maxrow else None,
            "hot_cells": hot,
            "all_below_5pp": counts["5-15pp"] == 0 and counts[">=15pp"] == 0,
        }
    # intervals of c,d,k with >=15pp (raw)
    hot_raw = summary["delta_raw"]["hot_cells"]
    intervals = {}
    for h in hot_raw:
        key = (h["c"], h["d"], h["k"])
        intervals.setdefault(key, []).append("%s/%s" % (h["arm"], h["tier"]))
    summary["delta_raw"]["hot_intervals_c_d_k"] = {
        "c=%s,d=%s,k=%s" % key: sorted(set(v)) for key, v in intervals.items()
    }
    return summary


def render_table_md(rows, judgment, flat_baseline):
    L = []
    L.append("# W49 leaf-2 — Delta_ceiling clustering scan\n")
    L.append("Model-conditional (2-state Markov, pi_D=%.2f, R=%.1f). NOT a real-world claim.\n"
             % (PI_D, R_CONTRAST))
    L.append("- `delta_raw = P_oracle - P_uniform` (equal total checkpoints C).")
    L.append("- `delta_cluster = delta_raw - delta_flat` (clustering-attributable part).")
    L.append("- `flat` has `delta_cluster = 0` by construction; its `delta_raw` is the "
             "window-constraint structural baseline (oracle free vs uniform k-per-window).\n")
    L.append("## Flat structural baseline (delta_raw, hazard=1.0 pooling)\n")
    L.append("| arm | k | d | delta_flat | 95% CI |")
    L.append("|---|---|---|---|---|")
    for (arm, k, d), v in sorted(flat_baseline.items()):
        L.append("| %s | %d | %d | %.4f | [%.4f, %.4f] |"
                 % (arm, k, d, v["delta"], v["ci"][0], v["ci"][1]))
    L.append("\n## Judgement summary\n")
    for metric in ("delta_raw", "delta_cluster"):
        s = judgment[metric]
        L.append("### %s" % metric)
        L.append("- counts: %s" % s["counts"])
        L.append("- max: %s" % s["max"])
        L.append("- all cells < 5pp? **%s**" % s["all_below_5pp"])
        if metric == "delta_raw" and s.get("hot_intervals_c_d_k"):
            L.append("- >=15pp concentrated at (c,d,k):")
            for key, arms in s["hot_intervals_c_d_k"].items():
                L.append("    - %s  (%s)" % (key, ", ".join(arms)))
        L.append("")
    L.append("## Full scan rows\n")
    L.append("| arm | tier | k | d | c | delta_raw | raw CI | delta_cluster | clu CI | flat ref |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        L.append("| %s | %s | %d | %d | %s | %.4f | [%.3f,%.3f] | %.4f | [%.3f,%.3f] | %.4f |"
                 % (r["arm"], r["tier"], r["k"], r["d"], r["c"],
                    r["delta_raw"], r["delta_raw_ci"][0], r["delta_raw_ci"][1],
                    r["delta_cluster"], r["delta_cluster_ci"][0], r["delta_cluster_ci"][1],
                    r["flat_delta_ref"]))
    return "\n".join(L)


# ---------------------------------------------------------------------------
# Red / Green (two-run discipline)
# ---------------------------------------------------------------------------

def flat_sandbox_delta(n=12, k=1, d=1):
    """Deterministic flat instance (single window, contiguous seq) -> Delta."""
    seq = list(range(1, n + 1))
    wins = {0: list(range(n))}
    c = min(k, n)
    h = [1.0] * n
    q, _ = uniform_step_cover_prob(seq, wins, k, d)
    return oracle_value(h, seq, d, c) - uniform_expected_value(h, q)


def sandbox_cluster_curve(n=12, k=1, d=2, mu=0.3, reps=200):
    seq = list(range(1, n + 1))
    wins = {0: list(range(n))}
    c = min(k, n)
    q, _ = uniform_step_cover_prob(seq, wins, k, d)
    out = {"flat": flat_sandbox_delta(n, k, d)}
    for mode in ("iid", "2", "3", "5", "8", "12"):
        vo = vu = mass = 0.0
        for r in range(reps):
            h = gen_hazard(n, mu, mode, seed=MASTER_SEED + r * 7)
            vo += oracle_value(h, seq, d, c) * sum(h)
            vu += uniform_expected_value(h, q) * sum(h)
            mass += sum(h)
        out[mode] = vo / mass - vu / mass
    return out


def do_red(path):
    """Assertion that MUST fail on a flat instance (red-first)."""
    delta = flat_sandbox_delta()
    lines = ["RED run (two-run discipline): flat sandbox n=12 k=1 d=1",
             "measured Delta_ceiling(flat) = %.6f" % delta,
             "claim under test: Delta_ceiling(flat) >= 0.10", ""]
    ok = True
    try:
        assert delta >= 0.10, ("expected AssertionError: flat Delta_ceiling=%.6f is not "
                               ">= 0.10" % delta)
        lines.append("UNEXPECTED: red assertion PASSED -- judge may be constant-true")
        ok = False
    except AssertionError as exc:
        lines.append("AssertionError (EXPECTED): %s" % exc)
        lines.append("RED OK: the >=10pp claim is falsifiable on a flat instance.")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return ok


def do_green(path):
    delta = flat_sandbox_delta()
    curve = sandbox_cluster_curve()
    lines = ["GREEN run (two-run discipline): flat sandbox n=12 k=1 d=1",
             "measured Delta_ceiling(flat) = %.6f" % delta,
             "assert Delta_ceiling(flat) < 0.02 ...", ""]
    ok = True
    try:
        assert delta < 0.02, "flat Delta_ceiling should be < 0.02 but is %.6f" % delta
        lines.append("PASS: flat Delta_ceiling < 0.02")
    except AssertionError as exc:
        lines.append("FAIL: %s" % exc)
        ok = False
    # Monotonicity premise check (reported honestly; expected to be violated for
    # N < ell because long chains collapse to near-constant hazard).
    lines.append("")
    lines.append("Monotonicity premise check, sandbox curve (n=12,k=1,d=2,mu=0.3):")
    for mode, v in curve.items():
        lines.append("  c=%-5s Delta=%.4f" % (mode, v))
    seq = [curve["flat"], curve["iid"], curve["2"], curve["3"], curve["5"], curve["8"], curve["12"]]
    strictly_nondecreasing = all(seq[i + 1] >= seq[i] - 0.02 for i in range(len(seq) - 1))
    lines.append("  strict non-decreasing (tol 0.02)? %s" % strictly_nondecreasing)
    lines.append("  NOTE: premise is HUMP-shaped, not monotone: Delta rises from flat to "
                 "moderate clustering then falls toward flat as ell->N (short sessions; "
                 "near-constant hazard). Recorded as a finding, not hidden.")
    # Corrected weak GREEN assertion that actually captures 'clustering raises ceiling'.
    try:
        assert curve["2"] > curve["flat"] + 0.02, (
            "clustering should raise Delta above flat: clu=%.4f flat=%.4f"
            % (curve["2"], curve["flat"]))
        lines.append("PASS (weak GREEN): Delta(ell=2) > Delta(flat) + 0.02  "
                     "(flat ref here uses the d=2 curve)")
    except AssertionError as exc:
        lines.append("FAIL (weak GREEN): %s" % exc)
        ok = False
    lines.append("")
    lines.append("GREEN %s" % ("OK" if ok else "FAILED"))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    return ok


# ---------------------------------------------------------------------------
# Instrument self-checks
# ---------------------------------------------------------------------------

def oracle_selfcheck(n_cases=250, seed=MASTER_SEED + 5):
    rng = random.Random(seed)
    bad = 0
    checked = 0
    for _ in range(n_cases):
        n = rng.randint(1, 8)
        seq = sorted(rng.sample(range(1, 16), n))
        h = [rng.random() for _ in range(n)]
        d = rng.randint(1, 6)
        c = rng.randint(1, 3)
        checked += 1
        if abs(oracle_value(h, seq, d, c) - oracle_bruteforce(h, seq, d, c)) > 1e-9:
            bad += 1
    return {"cases": checked, "bad": bad, "ok": bad == 0}


def uniform_mc_crosscheck(geo, arm, tier, k, d, trials=2000):
    sid = next(iter(geo[arm]))
    g = geo[arm][sid]
    h = gen_hazard(len(g["seq"]), g["mu"][tier], "iid", seed=MASTER_SEED + 3)
    exact = uniform_expected_value(h, g["qs"][(k, d)][0])
    mc = uniform_mc_value(h, g["seq"], g["wins"], k, d, trials, seed=MASTER_SEED + 4)
    return {"arm": arm, "session": sid, "k": k, "d": d, "exact": round(exact, 5),
            "mc": round(mc, 5), "trials": trials,
            "abs_diff": round(abs(exact - mc), 5), "ok": abs(exact - mc) < 0.02}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = os.path.join(WORKSPACE, "evidence", "tasks", "f38")
    out = os.path.join(base, "f38b_w49_cluster_%s" % utc)
    os.makedirs(out, exist_ok=True)
    print("[w49-cluster] evidence dir:", out)

    deadline = Deadline(DEADLINE_S)
    status = "completed"
    err = None
    rows = []
    flat_baseline = {}
    geo = {}
    judgment = {}
    real = {}
    selfcheck = {}

    try:
        red_ok = do_red(os.path.join(out, "RED.log"))
        green_ok = do_green(os.path.join(out, "GREEN.log"))
        deadline.check("selftests")

        datasets = {arm: trace_source.load_w40b(base, arm) for arm in ARMS}

        selfcheck["oracle_bruteforce"] = oracle_selfcheck()
        deadline.check("oracle selfcheck")

        rows, flat_baseline, geo = run_scan(datasets, deadline)
        deadline.check("scan")

        selfcheck["uniform_mc"] = uniform_mc_crosscheck(geo, "S3", "high", 1, 2)
        # oracle >= uniform sanity over sampled units
        viol = 0
        tot = 0
        for arm in ARMS:
            sid = next(iter(geo[arm]))
            g = geo[arm][sid]
            for mode in C_MODES:
                h = gen_hazard(len(g["seq"]), g["mu"]["high"], mode, seed=MASTER_SEED + 11)
                for d in D_GRID:
                    for k in K_GRID:
                        c = budget_c(g["wins"], k)
                        if oracle_value(h, g["seq"], d, c) + 1e-9 < \
                                uniform_expected_value(h, g["qs"][(k, d)][0]):
                            viol += 1
                        tot += 1
        selfcheck["oracle_ge_uniform"] = {"violations": viol, "checks": tot,
                                          "ok": viol == 0}

        judgment = build_judgment(rows)

        # real-trace clustering estimate
        for arm in ARMS:
            real[arm] = {}
            for tier in TIERS:
                stats = real_cluster_stats(datasets[arm], tier)
                mu = stats["mu"]
                lag_tab = synthetic_lag1_table(mu if mu > 0 else 0.25)
                run_tab = synthetic_run_table(mu if mu > 0 else 0.25)
                stats["synthetic_lag1_by_mode"] = lag_tab
                stats["synthetic_run_by_mode"] = run_tab
                stats["ell_hat"] = estimate_ell_hat(stats.get("lag1_mean"),
                                                    stats.get("danger_mean_run"),
                                                    lag_tab, run_tab)
                real[arm][tier] = stats
                deadline.check("real %s %s" % (arm, tier))

        selfcheck_ok = (bool(red_ok) and bool(green_ok)
                        and selfcheck["oracle_bruteforce"]["ok"]
                        and selfcheck["uniform_mc"]["ok"]
                        and selfcheck["oracle_ge_uniform"]["ok"])

    except TimeoutError as exc:
        status = "deadline_exceeded"
        err = str(exc)
        selfcheck_ok = False
        print("[w49-cluster] DEADLINE:", exc, file=sys.stderr)
    except BaseException as exc:  # noqa: BLE001
        status = "error"
        err = "%s: %s" % (type(exc).__name__, exc)
        selfcheck_ok = False
        print("[w49-cluster] ERROR:", err, file=sys.stderr)
        traceback.print_exc()

    result = {
        "task": "W49-leaf2-cluster-scan",
        "status": status,
        "error": err,
        "elapsed_s": round(deadline.elapsed(), 2),
        "deadline_s": DEADLINE_S,
        "seeds": {"master": MASTER_SEED, "pi_D": PI_D, "R_contrast": R_CONTRAST,
                  "R_realizations": R_REAL, "bootstrap_B": BOOT_B},
        "grid": {"d": list(D_GRID), "k": list(K_GRID), "c_modes": list(C_MODES),
                 "tiers": list(TIERS), "arms": list(ARMS)},
        "instrument_selfcheck": {
            "ok": bool(selfcheck_ok),
            "oracle_bruteforce": selfcheck.get("oracle_bruteforce"),
            "uniform_mc_crosscheck": selfcheck.get("uniform_mc"),
            "oracle_ge_uniform": selfcheck.get("oracle_ge_uniform"),
        },
        "red_green": {"red_ok": bool(red_ok) if status != "error" else None,
                      "green_ok": bool(green_ok) if status != "error" else None},
        "flat_baseline": {"%s_k%d_d%d" % (a, k, d): v
                          for (a, k, d), v in sorted(flat_baseline.items())},
        "judgment": judgment,
        "rows": rows,
        "real_cluster": real,
        "repro": {
            "cmd": "python modules/模块14_崔判官系统/bench/f38b/v2/w49/cluster_scan.py",
            "env": "PYTHONIOENCODING=utf-8",
            "note": "offline; reads evidence/tasks/f38 traces; writes this dir only",
        },
    }

    with open(os.path.join(out, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)

    try:
        with open(os.path.join(out, "judgment_table.md"), "w", encoding="utf-8") as fh:
            fh.write(render_table_md(rows, judgment, flat_baseline) if judgment
                     else "# (partial: scan did not complete)\n")
    except Exception as exc:  # noqa: BLE001
        print("[w49-cluster] table render failed: %s" % exc, file=sys.stderr)

    with open(os.path.join(out, "run.log"), "w", encoding="utf-8") as fh:
        fh.write("status=%s elapsed=%.2fs error=%s\n"
                 % (status, result["elapsed_s"], err))
        fh.write("evidence=%s\n" % out)

    print("[w49-cluster] status=%s elapsed=%.1fs selfcheck_ok=%s red=%s green=%s"
          % (status, result["elapsed_s"],
             result["instrument_selfcheck"]["ok"],
             result["red_green"]["red_ok"], result["red_green"]["green_ok"]))
    if judgment:
        dr = judgment["delta_raw"]
        dc = judgment["delta_cluster"]
        print("[w49-cluster] delta_raw max=%s counts=%s"
              % (dr["max"], dr["counts"]))
        print("[w49-cluster] delta_cluster max=%s counts=%s"
              % (dc["max"], dc["counts"]))
    return 0 if status == "completed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
