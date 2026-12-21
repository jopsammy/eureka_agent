#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W67 cold-start fix measurement (group baseline; read-only reuse).

Measures the COLD-START point density of ``F1Policy`` under several priors on
the real W63/W65 canvas, demonstrating the W66 ``p=0.5`` cold-start problem and
the structural-prior fix (``cui.f1.cold_start_prior``).

Protocol: build the per-step Tier-1 dataset (``y_tier1`` label, ``W_win``), then
feed it to a FRESH policy in dataset order, recording ``p`` BEFORE each
``observe`` (cold prediction).  Metrics: early-step density (first 50 / 200),
first-10-sessions density, warm density (second half), and the convergence step
to within 20% of warm.

Claim ceiling: model-conditional.  No writes to product / frozen objects.
Run:  python w67_coldstart_measure.py --out <evidence_dir>
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from collections import OrderedDict

import numpy as np

MODROOT = r"D:\eureka_agent\modules\模块14_崔判官系统"
if MODROOT not in sys.path:
    sys.path.insert(0, MODROOT)

from cui.f1 import dataset, signal_tier
from cui.f1.cold_start_prior import (
    DEFAULT_KAPPA,
    DEFAULT_N0,
    TIER1_STEP_RATE,
    TIER1_WWIN_BASE,
    build_policy,
    prior_weight,
    structural_prior_p,
)
from cui.f1.policy import F1Policy


def _run_policy(make_policy, samples):
    """Feed samples in order; record p-before-observe. Return np.array of p."""
    pol = make_policy()
    ps = np.empty(len(samples), dtype=float)
    for i, s in enumerate(samples):
        ps[i] = pol.p(s["features"])
        pol.observe(s["features"], bool(s["y_tier1"]))
    return ps


def _first_sessions_mean(ps, samples, n_sessions):
    seen, cur, total, cnt = set(), None, 0.0, 0
    for i, s in enumerate(samples):
        sid = s["session_id"]
        if sid not in seen:
            if len(seen) >= n_sessions:
                break
            seen.add(sid)
        total += ps[i]
        cnt += 1
    return float(total / cnt) if cnt else float("nan")


def _convergence(ps, warm, tol=0.20, window=200):
    if not np.isfinite(warm) or warm <= 0:
        return None
    for i in range(0, len(ps) - window, window):
        m = float(np.mean(ps[i:i + window]))
        if abs(m - warm) <= tol * warm:
            return int(i)
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--db", default=dataset.DEFAULT_DB)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    t0 = time.time()

    samples, _meta = signal_tier.build_tiered_dataset(args.db)

    # chronological order: sort sessions by their earliest step ts, so "first K
    # steps / first K sessions" is a meaningful cold-deployment proxy (the raw
    # dataset order is session-id sorted, not time).
    sess_min_ts: dict[str, float] = {}
    for s in samples:
        sid = s["session_id"]
        t = float(s.get("ts") or 0.0)
        if sid not in sess_min_ts or t < sess_min_ts[sid]:
            sess_min_ts[sid] = t
    sess_rank = {sid: i for i, sid in enumerate(sorted(sess_min_ts, key=lambda k: sess_min_ts[k]))}
    samples = sorted(samples, key=lambda s: (sess_rank[s["session_id"]], s["step"]))

    n = len(samples)
    y = np.array([s["y_tier1"] for s in samples], dtype=float)
    base_rate = float(y.mean())

    configs = [
        ("beta11_p0.5_baseline", 0.5, 1.0, "W66 baseline: uniform Beta(1,1) -> p=0.5"),
        ("tier1_step_p0_n20", TIER1_STEP_RATE, 20.0, "Tier-1 per-step rate prior"),
        ("tier1_wwin_p0_n05", TIER1_WWIN_BASE, 5.0, "Tier-1 W_win base prior, N0=5"),
        ("tier1_wwin_p0_n20", TIER1_WWIN_BASE, 20.0, "Tier-1 W_win base prior, N0=20 (recommended)"),
        ("tier1_wwin_p0_n50", TIER1_WWIN_BASE, 50.0, "Tier-1 W_win base prior, N0=50"),
        ("d_eff_1p45_p0.41", structural_prior_p(d_eff=1.45), 20.0,
         "1/(d_eff+1), d_eff~1.45 (fixed-point floor) -> ~0.41 NOT sparse (warned)"),
    ]

    rows = []
    for name, p0, N0, note in configs:
        def make(p0=p0, N0=N0):
            if name == "beta11_p0.5_baseline":
                return F1Policy()  # default Beta(1,1)
            return build_policy(p0, N0, kappa=DEFAULT_KAPPA)
        ps = _run_policy(make, samples)
        warm = float(np.mean(ps[len(ps) // 2:]))
        rows.append(OrderedDict(
            name=name, p0=round(float(p0), 6), N0=float(N0),
            p_at_step0=round(float(ps[0]), 6),
            density_first_50=round(float(np.mean(ps[:50])), 6),
            density_first_200=round(float(np.mean(ps[:200])), 6),
            density_first_10_sessions=round(_first_sessions_mean(ps, samples, 10), 6),
            density_first_25_sessions=round(_first_sessions_mean(ps, samples, 25), 6),
            warm_density_second_half=round(warm, 6),
            convergence_step_within_20pct=_convergence(ps, warm),
            prior_weight_at_50=round(prior_weight(N0, 50), 6),
            prior_weight_at_200=round(prior_weight(N0, 200), 6),
            note=note,
        ))

    out = OrderedDict(
        window=OrderedDict(n_steps=n, base_rate_y_tier1_wwin=round(base_rate, 6),
                           tier1_step_rate=round(TIER1_STEP_RATE, 6),
                           tier1_wwin_base=TIER1_WWIN_BASE,
                           default_N0=DEFAULT_N0),
        recommended=OrderedDict(
            p0=TIER1_WWIN_BASE, N0=DEFAULT_N0,
            switch="prior_weight = N0/(N0+n); 50/50 at n=N0 (conjugate, no hot-path branch)",
            source="cui.f1.cold_start_prior.build_policy(p0=TIER1_WWIN_BASE, N0=20)",
        ),
        configs=rows,
        runtime_s=round(time.time() - t0, 3),
        claim="model-conditional",
    )
    path = os.path.join(args.out, "coldstart_measure.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    # concise table
    hdr = ("%-24s %8s %5s %9s %10s %11s %10s %11s %8s" %
           ("config", "p0", "N0", "p@0", "first50", "first200", "first10s", "warm", "conv"))
    print(hdr); print("-" * len(hdr))
    for r in rows:
        print("%-24s %8.4f %5.0f %9.4f %10.4f %11.4f %10.4f %11.4f %8s" % (
            r["name"], r["p0"], r["N0"], r["p_at_step0"], r["density_first_50"],
            r["density_first_200"], r["density_first_10_sessions"],
            r["warm_density_second_half"], r["convergence_step_within_20pct"]))
    print("\nWROTE", path)


if __name__ == "__main__":
    main()
