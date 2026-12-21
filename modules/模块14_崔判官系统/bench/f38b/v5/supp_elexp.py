#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-D supplementary: E[L]-optimal placement (qE-DP) vs structure.

The main matrix evaluates every strategy on *coverage-optimised* / *uniform*
placements. That is the right comparison for O1 (coverage) but unfair to q for
O2 (E[L]), because the coverage-oracle is tail-blind. This script supplies the
O2-appropriate reference -- a segment DP that minimises E[L] directly -- so we
can ask the honest question: *if you optimise E[L] with q, does q beat the
uniform structure?*

Writes SUPP_ELEXp.json into the evidence dir. Three-valued; no closure claim.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os

import numpy as np

import objectives_v5 as ov

D = 5


def _json(path, payload):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def exp_loss(c, h, idx):
    h = np.asarray(h, float)
    L = ov.ins.loss_vector(np.asarray(c, bool))
    return float(np.mean(L[idx]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--n", type=int, default=800)
    ap.add_argument("--seed", type=int, default=20261201)
    ap.add_argument("--n-crash", type=int, default=10000)
    ap.add_argument("--sigma", type=float, default=0.5)
    args = ap.parse_args()

    n = args.n
    out = {"params": {"n": n, "seed": args.seed, "sigma": args.sigma,
                      "n_crash": args.n_crash, "d": D,
                      "note": "E[L]-optimal segment DP (elexp_place) reference"},
           "rows": []}

    for regime in ("spike", "cluster"):
        h = ov.build_hazard(regime, n, seed=args.seed)
        q = ov.noisy_belief(h, args.sigma, seed=args.seed)
        p = ov.crash_distribution(h)
        idx = np.random.default_rng(
            ov._stable_seed("w72d_crash", regime, args.seed)).choice(
                n, int(args.n_crash), p=p)
        for rho in (0.06, 0.12):
            k = max(1, int(round(rho * n)))
            c_stride = ov.stride_place(n, k)
            c_cov_or = ov.place("oracle", k, D, h, h)          # coverage-oracle
            c_qe = ov.elexp_place(q, n, k)                      # E[L]-optimal, belief q
            c_he = ov.elexp_place(h, n, k)                      # E[L]-optimal, true h
            val = {
                "S-stride": exp_loss(c_stride, h, idx),
                "coverage-oracle": exp_loss(c_cov_or, h, idx),
                "qE-DP(belief)": exp_loss(c_qe, h, idx),
                "hE-DP(true E[L]-optimal)": exp_loss(c_he, h, idx),
            }
            # rank by E[L] (lower better)
            order = sorted(val, key=lambda s: val[s])
            # correctness self-checks
            checks = {
                "hE_le_stride": val["hE-DP(true E[L]-optimal)"] <= val["S-stride"] + 1e-6,
                "hE_le_qE": val["hE-DP(true E[L]-optimal)"] <= val["qE-DP(belief)"] + 1e-6,
                "hE_le_covoracle": val["hE-DP(true E[L]-optimal)"] <= val["coverage-oracle"] + 1e-6,
            }
            out["rows"].append({
                "regime": regime, "budget": rho, "k": k,
                "E_L": {s: round(val[s], 6) for s in val},
                "ranking_E_L": order,
                "top": order[0],
                "q_beats_stride": bool(val["qE-DP(belief)"] < val["S-stride"] - 1e-9),
                "checks": checks,
                "checks_ok": bool(all(checks.values())),
            })

    out["generated"] = _dt.datetime.now(_dt.timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    out["status"] = ("PASS" if all(r["checks_ok"] for r in out["rows"])
                     else "FAIL")
    out["closure_claim"] = "NONE"
    _json(os.path.join(args.out_dir, "SUPP_ELEXp.json"), out)
    print("SUPP status:", out["status"])
    for r in out["rows"]:
        print(" %s@%.2f E_L=%s top=%s q_beats_stride=%s checks_ok=%s" % (
            r["regime"], r["budget"], r["E_L"], r["top"],
            r["q_beats_stride"], r["checks_ok"]))
    print("OUT_DIR=%s" % args.out_dir)
    return 0 if out["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
