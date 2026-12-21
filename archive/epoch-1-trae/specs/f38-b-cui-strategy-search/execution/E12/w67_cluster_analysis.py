#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W67 cluster analysis -- does the real Tier-1 signal cluster? (group baseline + stats)

Read-only analysis over the kernel sqlite trace used by W63/W65
(``~/.local/share/opencode/opencode-dev.db``).  Reuses the W65 signal-tier
classifier verbatim (``cui.f1.signal_tier`` / ``cui.f1.dataset``) so the Tier-1
event set reproduces W65 exactly (S2=174, S6=35, sessions=131, events=209) -- this
is the W67 group-level baseline.

Answers, on the 20430 step / 7787 session dataset:

  §1 arrival-process clustering
     - per-session Fano factor (inter-session overdispersion beyond length) + bootstrap CI
     - inter-arrival CV + burstiness B (within-session temporal clustering)
     - adjacency ratio (contiguity signature) -- the cluster-vs-spike discriminator
     - autocorrelation lag 1..10
     - intra- vs inter-session variance decomposition
     - Poisson/Bernoulli null via simulation -> one-sided p-values / CIs
     - robustness: recompute on DISTINCT step arrivals (collapse same-step duplicates)

  §2 v4-spectrum mapping
     - ill-posedness check (session-level fano-only fit overpredicts event-sessions)
     - within-session contiguity tier (contiguous cluster vs scattered spike)
     - CV(h) ridge from the v4 window_cluster fit

  §3 q re-judgement
     - interpolate W58-B3 kappa/rho(cluster vs spike) anchors by the §2 tier
       -> expected kappa/rho RANGE + N_ev + verdict vs r0=10%

Claim ceiling: model-conditional.  No writes to product / frozen objects.
Run:  python w67_cluster_analysis.py --out <evidence_dir> [--sims 2000]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from collections import OrderedDict

import numpy as np

MODROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODROOT not in sys.path:
    sys.path.insert(0, MODROOT)

from cui.f1 import dataset, signal_tier  # read-only reuse (baseline口径)

W65_REF = {
    "S2_exit_nonzero": 174,
    "S6_public_deny": 35,
    "sessions_with_tier1": 131,
    "events_total": 209,
}
R0 = 0.10  # W58-B3 decision line (10%)


# ---------------------------------------------------------------------------
# group baseline
# ---------------------------------------------------------------------------
def build_baseline(db: str):
    samples, meta = signal_tier.build_tiered_dataset(db)
    counts = meta["event_counts"]
    crashes = meta["crashes"]

    order, n_map = [], {}
    for s in samples:
        sid = s["session_id"]
        if sid not in n_map:
            n_map[sid] = 0
            order.append(sid)
        n_map[sid] += 1

    n_steps_arr = np.array([n_map[sid] for sid in order], dtype=np.int64)
    events_list = [sorted(int(x) for x in crashes.get(sid, [])) for sid in order]

    n_events = int(sum(len(e) for e in events_list))
    assert counts["S2_exit_nonzero"] == W65_REF["S2_exit_nonzero"], counts
    assert counts["S6_public_deny"] == W65_REF["S6_public_deny"], counts
    assert counts["sessions_with_tier1"] == W65_REF["sessions_with_tier1"], counts
    assert n_events == W65_REF["events_total"], (n_events, W65_REF)

    meta_out = OrderedDict(
        n_samples=int(n_steps_arr.sum()),
        n_sessions=int(n_steps_arr.size),
        n_events=n_events,
        p_hat=float(n_events / n_steps_arr.sum()),
        sessions_with_events=int(sum(1 for e in events_list if e)),
        steps_p50=int(np.percentile(n_steps_arr, 50)),
        steps_p90=int(np.percentile(n_steps_arr, 90)),
        steps_max=int(n_steps_arr.max()),
        w65_reproduced=True,
    )
    return n_steps_arr, events_list, meta_out


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _fano(x):
    m = float(np.mean(x))
    return float("nan") if m <= 0 else float(np.var(x, ddof=0) / m)


def _burst_cv(g):
    if g.size == 0:
        return float("nan"), float("nan")
    mu, sd = float(np.mean(g)), float(np.std(g, ddof=0))
    cv = sd / mu if mu > 0 else float("nan")
    b = (sd - mu) / (sd + mu) if (sd + mu) > 0 else 0.0
    return float(cv), float(b)


def _gaps(events_list):
    g = []
    for ev in events_list:
        if len(ev) >= 2:
            g.extend(np.diff(sorted(ev)).tolist())
    return np.array(g, dtype=float)


def _null_gaps(multi, rng, sims):
    cv = np.empty(sims); bb = np.empty(sims); adj = np.empty(sims)
    for i in range(sims):
        allg = []
        for n, k in multi:
            n, k = int(n), int(k)
            pos = (np.sort(rng.choice(n, size=k, replace=False)) if k <= n
                   else np.sort(rng.integers(0, n, size=k)))
            allg.append(np.diff(pos))
        g = np.concatenate(allg) if allg else np.array([], dtype=float)
        c, b = _burst_cv(g)
        cv[i], bb[i] = c, b
        adj[i] = float(np.mean(g <= 1)) if g.size else 0.0
    return cv, bb, adj


def _null_fano(n_arr, p, rng, sims):
    out = np.empty(sims)
    for i in range(sims):
        out[i] = _fano(rng.binomial(n_arr, p).astype(float))
    return out


def _event_count_series(n_steps, events):
    arr = np.zeros(n_steps, dtype=float)
    for p in events:
        if 0 <= p < n_steps:
            arr[p] += 1.0
    return arr


def _autocorr(series, lag):
    sa = sb = sab = saa = sbb = 0.0; n = 0
    for arr in series:
        if arr.size <= lag:
            continue
        a, b = arr[:-lag], arr[lag:]
        sa += a.sum(); sb += b.sum(); sab += (a * b).sum()
        saa += (a * a).sum(); sbb += (b * b).sum(); n += a.size
    if n == 0:
        return float("nan"), 0
    ea, eb, eab = sa / n, sb / n, sab / n
    va, vb = saa / n - ea * ea, sbb / n - eb * eb
    den = math.sqrt(max(va, 1e-30) * max(vb, 1e-30))
    return float((eab - ea * eb) / den), n


def _cv_two_point(c, r):
    m = 1.0 + c * (r - 1.0)
    return float(math.sqrt(max((1.0 - c) + c * r * r - m * m, 0.0)) / m)


# ---------------------------------------------------------------------------
# v4 fit (session-level window_cluster) + ill-posedness check
# ---------------------------------------------------------------------------
def _sim_window_cluster(n_arr, p, c, r, rng, reps):
    S = n_arr.size
    mean_mult = c * r + (1.0 - c)
    fanos, ev_sess = np.empty(reps), np.empty(reps)
    for _ in range(reps):
        hot = rng.random(S) < c
        prob = np.clip(p * np.where(hot, r, 1.0) / mean_mult, 0.0, 1.0)
        cnt = rng.binomial(n_arr, prob)
        fanos[_] = _fano(cnt.astype(float))
        ev_sess[_] = float(np.count_nonzero(cnt))
    return float(np.mean(fanos)), float(np.std(fanos)), float(np.mean(ev_sess)), float(np.std(ev_sess))


def fit_v4(n_arr, p, fano_obs, obs_event_sessions, rng, reps=200):
    ridge = []
    for c in (0.02, 0.05, 0.10, 0.20, 0.30):
        for r in (3.0, 5.0, 10.0, 30.0, 50.0):
            fm, fs, es, esd = _sim_window_cluster(n_arr, p, c, r, rng, reps)
            ridge.append(OrderedDict(
                family="window_cluster", c=c, r=r, cv_h=round(_cv_two_point(c, r), 6),
                fano_sim=round(fm, 6), fano_sd=round(fs, 6),
                fano_abs_err=round(abs(fm - fano_obs), 6),
                pred_event_sessions=round(es, 1), pred_event_sessions_sd=round(esd, 1),
                event_sessions_abs_err=round(abs(es - obs_event_sessions), 1),
            ))
    # composite: match fano AND event-session count (the latter breaks the fano degeneracy)
    for d in ridge:
        d["composite_err"] = round(d["fano_abs_err"] + 0.01 * d["event_sessions_abs_err"], 4)
    by_fano = sorted(ridge, key=lambda d: d["fano_abs_err"])[0]
    by_composite = sorted(ridge, key=lambda d: d["composite_err"])[0]
    return ridge, by_fano, by_composite


# ---------------------------------------------------------------------------
# kappa/rho family interpolation (W58-B3 anchors)
# ---------------------------------------------------------------------------
# W58-B3 alpha=0.10 n=1600: spike A/B/C ~10.2/9.7/11.3 %; cluster D ~33.5 %.
# alpha=0.05 n=400: cluster D ~13.1 %; spike <=4.8 %.
KR_SPIKE = 10.4
KR_CLUSTER_A10 = 33.5
KR_CLUSTER_A05 = 13.1
KR_UNIFORM = 0.0


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--db", default=dataset.DEFAULT_DB)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()
    rng = np.random.default_rng(20261201)

    n_arr, events_list, meta = build_baseline(args.db)
    N = int(n_arr.sum()); M = int(meta["n_events"]); p = M / N
    S = n_arr.size

    # ---- multiplicity diagnostics (artifact check) ----------------------
    per_sess_sig = [len(e) for e in events_list]
    per_sess_distinct = [len(set(e)) for e in events_list]
    step_mult = {}
    for ev in events_list:
        for s in ev:
            step_mult[s] = step_mult.get(s, 0) + 1  # local per session
    # global same-(session,step) multiplicity
    max_at_one_step = 0
    n_steps_multi = 0
    for ev in events_list:
        from collections import Counter
        cc = Counter(ev)
        if cc:
            max_at_one_step = max(max_at_one_step, max(cc.values()))
            n_steps_multi += sum(1 for v in cc.values() if v >= 2)

    def _hist(vals):
        h = OrderedDict()
        for k in (1, 2, 3, 5, 10):
            h["ge_%d" % k] = int(sum(1 for v in vals if v >= k))
        h["max"] = int(max(vals)) if vals else 0
        return h

    # top-event-session share (concentration)
    ev_sorted = sorted(per_sess_sig, reverse=True)
    n_event_sess = sum(1 for v in per_sess_sig if v > 0)
    topk = max(1, int(round(0.10 * n_event_sess)))
    top_share = float(sum(ev_sorted[:topk])) / M if M else float("nan")

    diagnostics = OrderedDict(
        n_signal_events=M,
        n_distinct_step_arrivals=int(sum(per_sess_distinct)),
        max_signals_at_one_step=int(max_at_one_step),
        n_session_steps_with_multi_signal=int(n_steps_multi),
        per_session_signal_count_hist=_hist(per_sess_sig),
        n_event_sessions=int(n_event_sess),
        top10pct_event_sessions_topk=int(topk),
        top10pct_event_share=round(top_share, 6),
    )

    # =====================================================================
    # §1a  signal-level arrival process (primary; task unit = Tier-1 signals)
    # =====================================================================
    sess_cnt = np.array(per_sess_sig, dtype=float)
    fano_obs = _fano(sess_cnt)
    multi = [(int(n_arr[j]), len(events_list[j])) for j in range(S) if len(events_list[j]) >= 2]

    null_fano = _null_fano(n_arr, p, rng, args.sims)
    fano_null_mean = float(np.mean(null_fano))
    p_overdisp = (1 + int(np.sum(null_fano >= fano_obs))) / (1 + args.sims)
    overdisp_ratio = fano_obs / fano_null_mean if fano_null_mean > 0 else float("nan")

    # bootstrap CI for fano (resample sessions)
    bs = np.empty(args.sims)
    for i in range(args.sims):
        idx = rng.integers(0, S, size=S)
        bs[i] = _fano(sess_cnt[idx])
    fano_ci = [round(float(np.percentile(bs, 2.5)), 6), round(float(np.percentile(bs, 97.5)), 6)]

    gaps = _gaps(events_list)
    cv_obs, b_obs = _burst_cv(gaps)
    adj_obs = float(np.mean(gaps <= 1)) if gaps.size else float("nan")
    cv_null, bb_null, adj_null = _null_gaps(multi, rng, args.sims)
    p_cv = (1 + int(np.sum(cv_null >= cv_obs))) / (1 + args.sims)
    p_b = (1 + int(np.sum(bb_null >= b_obs))) / (1 + args.sims)
    p_adj = (1 + int(np.sum(adj_null >= adj_obs))) / (1 + args.sims)
    adj_m, adj_sd = float(np.mean(adj_null)), float(np.std(adj_null))
    contiguity_z = (adj_obs - adj_m) / adj_sd if adj_sd > 0 else 0.0

    series = [_event_count_series(int(n_arr[j]), events_list[j]) for j in range(S)]
    autocorr = []
    for lag in range(1, 11):
        rho, npairs = _autocorr(series, lag)
        band = 1.96 / math.sqrt(max(npairs, 1))
        autocorr.append(OrderedDict(lag=lag, rho=round(rho, 6) if math.isfinite(rho) else None,
                                    n_pairs=int(npairs), band95=round(band, 6),
                                    beyond_band=bool(math.isfinite(rho) and abs(rho) > band)))

    blocks = []
    for m in (2, 5, 10):
        chars = []
        for arr in series:
            nav = (arr.size // m) * m
            if nav >= m:
                chars.append(arr[:nav].reshape(-1, m).sum(axis=1))
        if chars:
            allc = np.concatenate(chars)
            blocks.append(OrderedDict(block=m, n_blocks=int(allc.size),
                                      fano=round(_fano(allc), 6), null_fano_analytic=round(1 - p, 6)))

    # variance decomposition (Bernoulli null)
    e_within = p * (1 - p) * N / S
    var_e = p * p * float(np.var(n_arr, ddof=0))
    part1a = OrderedDict(
        unit="Tier-1 signal (incl. same-step multiplicity)",
        fano_obs=round(fano_obs, 6), fano_bootstrap_ci95=fano_ci,
        fano_null_mean=round(fano_null_mean, 6),
        fano_null_ci95=[round(float(np.percentile(null_fano, 2.5)), 6),
                        round(float(np.percentile(null_fano, 97.5)), 6)],
        fano_overdisp_ratio=round(overdisp_ratio, 6), p_value_overdisp=p_overdisp,
        variance_decomp=OrderedDict(
            var_obs=round(float(np.var(sess_cnt, ddof=0)), 6),
            var_null_within=round(e_within, 6),
            var_null_between_length=round(var_e, 6),
            var_null_total=round(e_within + var_e, 6),
        ),
        gaps=OrderedDict(
            n_gaps=int(gaps.size),
            cv_obs=round(cv_obs, 6), cv_null_mean=round(float(np.mean(cv_null)), 6),
            cv_null_p97_5=round(float(np.percentile(cv_null, 97.5)), 6), p_value_cv=p_cv,
            burst_obs=round(b_obs, 6), burst_null_mean=round(float(np.mean(bb_null)), 6),
            burst_null_p97_5=round(float(np.percentile(bb_null, 97.5)), 6), p_value_burst=p_b,
            adjacency_obs=round(adj_obs, 6) if math.isfinite(adj_obs) else None,
            adjacency_null_mean=round(adj_m, 6),
            adjacency_null_p97_5=round(float(np.percentile(adj_null, 97.5)), 6),
            p_value_adjacency=p_adj, contiguity_z=round(contiguity_z, 4),
        ),
        autocorr=autocorr, block_fano=blocks,
    )

    # =====================================================================
    # §1b  robustness: DISTINCT step arrivals (collapse same-step duplicates)
    # =====================================================================
    distinct_list = [sorted(set(e)) for e in events_list]
    sess_cnt_d = np.array([len(e) for e in distinct_list], dtype=float)
    fano_d = _fano(sess_cnt_d)
    multi_d = [(int(n_arr[j]), len(distinct_list[j])) for j in range(S) if len(distinct_list[j]) >= 2]
    gaps_d = _gaps(distinct_list)
    cv_d, b_d = _burst_cv(gaps_d)
    adj_d = float(np.mean(gaps_d <= 1)) if gaps_d.size else float("nan")
    cv_nd, bb_nd, adj_nd = _null_gaps(multi_d, rng, args.sims)
    p_adj_d = (1 + int(np.sum(adj_nd >= adj_d))) / (1 + args.sims) if math.isfinite(adj_d) else None
    p_cv_d = (1 + int(np.sum(cv_nd >= cv_d))) / (1 + args.sims) if math.isfinite(cv_d) else None
    p_b_d = (1 + int(np.sum(bb_nd >= b_d))) / (1 + args.sims) if math.isfinite(b_d) else None
    null_fano_d = _null_fano(n_arr, int(sess_cnt_d.sum()) / N, rng, args.sims)
    p_over_d = (1 + int(np.sum(null_fano_d >= fano_d))) / (1 + args.sims)
    adj_nd_m, adj_nd_sd = float(np.mean(adj_nd)), float(np.std(adj_nd))
    contiguity_z_d = (adj_d - adj_nd_m) / adj_nd_sd if adj_nd_sd > 0 else 0.0
    part1b = OrderedDict(
        unit="Tier-1 distinct step arrivals (same-step multiplicity collapsed)",
        n_arrivals=int(sess_cnt_d.sum()),
        fano_obs=round(fano_d, 6), fano_null_mean=round(float(np.mean(null_fano_d)), 6),
        fano_overdisp_ratio=round(fano_d / float(np.mean(null_fano_d)), 6) if np.mean(null_fano_d) > 0 else None,
        p_value_overdisp=p_over_d,
        cv_obs=round(cv_d, 6) if math.isfinite(cv_d) else None,
        cv_null_mean=round(float(np.mean(cv_nd)), 6), p_value_cv=p_cv_d,
        burst_obs=round(b_d, 6) if math.isfinite(b_d) else None,
        burst_null_mean=round(float(np.mean(bb_nd)), 6), p_value_burst=p_b_d,
        adjacency_obs=round(adj_d, 6) if math.isfinite(adj_d) else None,
        adjacency_null_mean=round(adj_nd_m, 6), p_value_adjacency=p_adj_d,
        contiguity_z=round(contiguity_z_d, 4),
    )

    # =====================================================================
    # §2  v4 mapping
    # =====================================================================
    ridge, by_fano, by_comp = fit_v4(n_arr, p, fano_obs, n_event_sess, rng, reps=200)
    conc = by_fano["c"] * by_fano["r"] / (by_fano["c"] * by_fano["r"] + (1.0 - by_fano["c"]))
    by_fano = dict(by_fano); by_fano["hot_window_event_share"] = round(float(conc), 6)

    # ill-posedness: fano-only best predicts many more event-sessions than observed?
    fano_fit_event_session_err = by_fano["event_sessions_abs_err"]
    ill_posed = bool(fano_fit_event_session_err > 0.5 * n_event_sess)

    # within-session contiguity tier.  CRITICAL: the signal-level adjacency
    # (contiguity_z=%.2f) is INFLATED by same-step multiplicity (up to %d signals
    # at one step); the decisive, non-inflated discriminator is the DISTINCT-step
    # arrival statistics (+ event concentration vs the cluster-D 77%% reference).
    TOP_SHARE_CLUSTERD_REF = 0.769  # window_cluster(c=0.10,r=30): 77%% of events in hot windows
    robust_contiguity = bool(
        (p_adj_d is not None and p_adj_d < 0.05)
        and (b_d > float(np.mean(bb_nd)))
        and (top_share > 0.40)
    )
    robust_overdisp = bool(p_over_d < 0.05)
    if robust_contiguity:
        contig_tier = "contiguous-cluster (window_cluster / D-like)"
    elif robust_overdisp:
        contig_tier = "overdispersed-scattered (overdispersed but NOT contiguous; spike-like)"
    else:
        contig_tier = "uniform / underpowered"

    cv_h_ridge = [by_fano["cv_h"]]
    if by_comp["family"] == "window_cluster":
        cv_h_ridge.append(by_comp["cv_h"])

    part2 = OrderedDict(
        canonical_vs_spike_discriminator="DISTINCT-arrival adjacency excess + event concentration "
        "(not the same-step-inflated signal-level z); W58-B3 §9: scattered spike (incl CV~3.5) "
        "stays ~10%% even if its CV matches a cluster",
        fano_only_best=by_fano,
        fano_only_ill_matched=bool(by_fano["event_sessions_abs_err"] > 0.25 * n_event_sess),
        ill_matched_reason="window_cluster(c=%.2f,r=%.0f) matches fano but predicts ~%.0f "
        "event-sessions (observed %d) and a hot-window event-share of %.2f (observed top-10%% share "
        "%.2f; cluster-D reference %.2f) -> fano alone does NOT identify cluster-D" % (
            by_fano["c"], by_fano["r"], by_fano["pred_event_sessions"], n_event_sess,
            by_fano["hot_window_event_share"], top_share, TOP_SHARE_CLUSTERD_REF),
        composite_best=dict(by_comp),
        within_session_contiguity=OrderedDict(
            signal_level_adjacency=round(adj_obs, 6) if math.isfinite(adj_obs) else None,
            signal_level_contiguity_z=round(contiguity_z, 4),
            signal_level_note="INFLATED by same-step multiplicity (max %d signals at one step)"
                              % int(max_at_one_step),
            distinct_adjacency=round(adj_d, 6) if math.isfinite(adj_d) else None,
            distinct_adjacency_null=round(adj_nd_m, 6),
            distinct_p_adjacency=p_adj_d,
            distinct_contiguity_z=round(contiguity_z_d, 4),
            distinct_burst_obs=round(b_d, 6) if math.isfinite(b_d) else None,
            distinct_p_burst=p_b_d,
            top10pct_event_share=round(top_share, 6),
            top_share_clusterD_reference=TOP_SHARE_CLUSTERD_REF,
            tier=contig_tier,
        ),
        v4_cv_h_ridge=cv_h_ridge,
        tier_assignment=contig_tier,
    )

    # =====================================================================
    # §3  q re-judgement
    # =====================================================================
    if contig_tier.startswith("contiguous-cluster"):
        kr_center = KR_CLUSTER_A10
        kr_range = [KR_CLUSTER_A05, KR_CLUSTER_A10]  # conservative a05 lower .. a10 point
        n_ev = "10^1(window) / 10^2-10^3(step) [cluster]"
        n_ev_reachable = True
        regime = "cluster-leaning"
    elif contig_tier.startswith("overdispersed"):
        kr_center = KR_SPIKE
        kr_range = [0.0, KR_SPIKE]
        n_ev = ">=10^4 [spike: q not learnable at 209 events]"
        n_ev_reachable = False
        regime = "scattered-spike-ceiling"
    else:
        kr_center = KR_UNIFORM
        kr_range = [0.0, KR_SPIKE]
        n_ev = "n/a"
        n_ev_reachable = False
        regime = "uniform/underpowered"

    # verdict on the range (conservative: use the lower bound and center)
    kappa_gt_r0 = bool(kr_center > R0 * 100.0)
    kappa_lower_gt_r0 = bool(kr_range[0] > R0 * 100.0)
    worth = kappa_gt_r0 and n_ev_reachable
    verdict = "q_worth(R-b)" if worth else "structural_table(R-a)"

    part3 = OrderedDict(
        r0_pct=R0 * 100.0,
        regime=regime,
        kappa_rho_center_pct=round(kr_center, 4),
        kappa_rho_range_pct=[round(kr_range[0], 4), round(kr_range[1], 4)],
        kappa_gt_r0_center=kappa_gt_r0,
        kappa_lower_bound_gt_r0=kappa_lower_gt_r0,
        n_ev=n_ev, n_ev_reachable=n_ev_reachable,
        verdict=verdict,
        anchors=OrderedDict(spike_ceiling_pct=KR_SPIKE, cluster_a10_pct=KR_CLUSTER_A10,
                            cluster_a05_pct=KR_CLUSTER_A05, uniform_pct=KR_UNIFORM),
        caveats=[
            "low event count (209 events / 131 sessions; 196 distinct arrivals): clustering p-values "
            "small but effect CIs wide",
            "the signal-level contiguity (adjacency z=%.2f) is INFLATED by same-step multiplicity "
            "(max %d signals at one step); robust distinct-arrival contiguity is only borderline "
            "(p=%.3f) and burstiness is null (p=%.3f)" % (
                contiguity_z, int(max_at_one_step),
                p_adj_d if p_adj_d is not None else float('nan'),
                p_b_d if p_b_d is not None else float('nan')),
            "event concentration is MODEST: top-10%% of event-sessions hold %.1f%% of events "
            "(cluster-D reference ~%.0f%%), so the fano-fit to cluster-D is a false match" % (
                100.0 * top_share, 100.0 * TOP_SHARE_CLUSTERD_REF),
            "session-level v4 c-fraction is weakly identified on the short-session canvas "
            "(p50=1 step); the robust claim is the FAMILY (overdispersed-but-not-contiguous), "
            "not an exact v4 (c,r)",
            "window = W_win (rest-of-session); per-step vs per-window units differ (F1_SPEC §9-1)",
            "consistency: matches W65 §4.3 (F1 dominated by the structural table on this "
            "short-session canvas; per-session fixed-point floor ~0.4 leaves q little density room)",
        ],
    )

    out = OrderedDict(
        meta=meta,
        diagnostics=diagnostics,
        part1a_arrival_signals=part1a,
        part1b_arrival_distinct=part1b,
        part2_v4_mapping=part2,
        part3_q_judgement=part3,
        runtime_s=round(time.time() - t0, 3),
        claim="model-conditional",
    )
    path = os.path.join(args.out, "cluster_analysis.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("\nWROTE", path)


if __name__ == "__main__":
    main()
