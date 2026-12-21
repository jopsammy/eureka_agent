#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A runner: the SCALE LAW of q̂-DP vs structural checkpoint placement.

Runs the streaming online MC (``scale_model``) across session scales
``10^2 .. 10^7`` (+ ``10^8`` analytic extrapolation), under three objectives
(O_cov / O_exp / O_cvar), four strategies (S-stride / S-DP / qhat-DP / oracle),
and produces:

  * §2  three-objectives x six-scales table (value + density) per strategy;
  * §3  crossover N* per objective + monotonicity (Spearman, per-point diffs);
  * §4  advantage attribution (floor / learning / overdispersion);
  * §5  red-first proofs (>= 6 pairs, incl. the mandatory O_cov@1e7 throw);
  * an apparatus self-check (rate ~= 6.8%, windowed Fano ~= 2.05, no burst).

Three-valued status; NO closure claim.  Claim ceiling: model-conditional.

Run:
    python run_scale.py --out-dir <evidence_dir> [--deadline-s 280]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import sys
import time
import traceback

import numpy as np

try:
    from . import scale_model as M
    from . import redgreen as RG
except ImportError:  # direct-execution fallback
    _here = os.path.dirname(os.path.abspath(__file__))
    if _here not in sys.path:
        sys.path.insert(0, _here)
    import scale_model as M  # type: ignore
    import redgreen as RG  # type: ignore

SEED_COUNTS = {10 ** 2: 60, 10 ** 3: 60, 10 ** 4: 48,
               10 ** 5: 28, 10 ** 6: 18, 10 ** 7: 10}
# extra cheap low-scale points for a precise crossover
FINE_LOW = (150, 200, 300, 500, 700, 1500, 2000, 3000, 5000, 7000)
FINE_SEEDS = 40
TAU_ADV = 0.05          # "stable advantage" = relative O_exp advantage >= 5%
CVAR_TAU = 0.02         # CVaR must beat structural by >= 2% to count as a win
EXTRAP_108 = 10 ** 8


def _log10(x: float) -> float:
    return math.log10(float(x))


def _spearman(xs: list[float], ys: list[float]) -> float:
    """Spearman rank correlation (average ranks)."""
    def ranks(v):
        order = sorted(range(len(v)), key=lambda i: v[i])
        r = [0.0] * len(v)
        i = 0
        while i < len(v):
            j = i
            while j + 1 < len(v) and v[order[j + 1]] == v[order[i]]:
                j += 1
            avg = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg
            i = j + 1
        return r
    rx, ry = ranks(xs), ranks(ys)
    n = len(xs)
    mx = sum(rx) / n
    my = sum(ry) / n
    cov = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    vx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    vy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return cov / (vx * vy) if vx > 0 and vy > 0 else 0.0


def _adv(results: dict, L: int, obj: str = "O_exp") -> float:
    """qhat advantage over structural (positive = qhat better)."""
    if obj == "O_exp":
        return float(results[L]["S-stride"]["O_exp"]) - float(results[L]["qhat-DP"]["O_exp"])
    if obj == "O_cov":
        return float(results[L]["qhat-DP"]["O_cov"]) - float(results[L]["S-stride"]["O_cov"])
    # O_cvar lower better -> advantage = struct - qhat
    return float(results[L]["S-stride"]["O_cvar"]) - float(results[L]["qhat-DP"]["O_cvar"])


def _rel_adv(results: dict, L: int, obj: str = "O_exp") -> float:
    if obj == "O_exp":
        base = float(results[L]["S-stride"]["O_exp"])
    elif obj == "O_cov":
        base = 1.0
    else:
        base = float(results[L]["S-stride"]["O_cvar"])
    return _adv(results, L, obj) / base if base > 0 else 0.0


def find_crossover(curve: list[tuple[int, float]], tau: float) -> dict:
    """Smallest L from which the relative advantage is SUSTAINED >= tau.

    A crossover exists only if every point with ``L >= N*`` clears ``tau`` (i.e.
    the advantage does not merely spike at an intermediate scale then reverse).
    """
    pts = sorted(curve)
    if not pts:
        return {"exists": False, "N_star": None, "log10_N_star": None, "basis": "empty", "tau": tau}
    # last index whose value is below tau
    last_below = -1
    for i, (L, a) in enumerate(pts):
        if a < tau:
            last_below = i
    if last_below == len(pts) - 1:
        return {"exists": False, "N_star": None, "log10_N_star": None,
                "basis": "top_below_tau", "tau": tau}
    # first point after the last sub-tau point is the sustained crossover
    idx = last_below + 1
    L0, a0 = pts[idx]
    if last_below >= 0:
        Lp, ap = pts[last_below]
        if ap < tau <= a0:
            frac = (tau - ap) / (a0 - ap)
            Lcross = 10 ** (_log10(Lp) + frac * (_log10(L0) - _log10(Lp)))
            return {"exists": True, "N_star": Lcross, "log10_N_star": _log10(Lcross),
                    "basis": "interp", "tau": tau}
    return {"exists": True, "N_star": float(L0), "log10_N_star": _log10(L0),
            "basis": "grid", "tau": tau}


def _write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_json_default)


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def run(out_dir: str, deadline_s: float = 280.0) -> dict:
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    cfg = dict(M.DEFAULT_CFG)

    def over_deadline():
        return (time.monotonic() - t0) > deadline_s

    # ---- §2 canonical table + fault stats ------------------------------------
    results = {}
    faultstats = {}
    for L in M.SCALES:
        if over_deadline():
            return _abort(out_dir, "deadline_before_L_%d" % L, results)
        ns = SEED_COUNTS.get(L, 16)
        results[L] = M.mc_objectives(L, cfg, list(range(ns)), online=True)
        faultstats[L] = M.fault_stats(L, cfg, seed=cfg["seed"])

    # analytic cross-check (block posterior) at canonical scales
    analytic = {L: M.analytic_objectives(L, cfg) for L in M.SCALES}

    # ---- §3 fine low-scale points + crossover + monotonicity -----------------
    fine = {}
    for L in FINE_LOW:
        if over_deadline():
            break
        fine[L] = M.mc_objectives(L, cfg, list(range(FINE_SEEDS)), online=True)

    combined = dict(fine)
    combined.update(results)

    # crossover per objective
    curve_exp = [(L, _rel_adv(combined, L, "O_exp")) for L in sorted(combined)]
    curve_cov = [(L, _rel_adv(combined, L, "O_cov")) for L in sorted(combined)]
    curve_cvar = [(L, _rel_adv(combined, L, "O_cvar")) for L in sorted(combined)]
    nstar_exp = find_crossover(curve_exp, TAU_ADV)
    nstar_cov = find_crossover(curve_cov, TAU_ADV)   # will be None (struct optimal)
    nstar_cvar = find_crossover(curve_cvar, CVAR_TAU)  # expect None (non-monotone)

    # monotonicity of O_exp advantage over the 6 canonical scales
    canon_L = list(M.SCALES)
    adv_exp = [_rel_adv(results, L, "O_exp") for L in canon_L]
    spear_exp = _spearman([_log10(L) for L in canon_L], adv_exp)
    per_point = {}
    for i, L in enumerate(canon_L):
        d = adv_exp[i] - adv_exp[i - 1] if i > 0 else None
        per_point[str(L)] = {"rel_adv": adv_exp[i], "delta_vs_prev": d}

    # ---- §4 attribution -------------------------------------------------------
    attribution = {}
    ceiling_inf = float(results[10 ** 7]["S-stride"]["O_exp"]) - float(results[10 ** 7]["oracle"]["O_exp"])
    for L in canon_L:
        s = float(results[L]["S-stride"]["O_exp"])
        o = float(results[L]["oracle"]["O_exp"])
        q = float(results[L]["qhat-DP"]["O_exp"])
        ceiling = s - o               # (3) overdispersion-exploitable, realized at L
        learn_gap = q - o             # (2) learning gap (qhat vs oracle)
        floor_realized = (ceiling / ceiling_inf) if ceiling_inf > 0 else None
        ell = float(L) / M.n_regions(L)
        attribution[str(L)] = {
            "ceiling_abs": ceiling,               # (3)
            "ceiling_rel_of_struct": (ceiling / s) if s > 0 else None,
            "ceiling_realized_frac": floor_realized,  # (1) floor gate (ell vs s_struct)
            "region_len": ell,
            "region_over_spacing": ell / M.structural_spacing(cfg),
            "learning_gap_abs": learn_gap,        # (2)
            "learning_gap_rel": (learn_gap / s) if s > 0 else None,
            "adv_abs": s - q,
            "adv_rel": (s - q) / s if s > 0 else None,
            "mean_faults": results[L].get("mean_faults"),
        }
    # learning-gap scaling exponent (fit log gap vs log L over the clean transition 1e3..1e5)
    xs, ys = [], []
    for L in canon_L:
        if L < 10 ** 3 or L > 10 ** 5:
            continue
        g = attribution[str(L)]["learning_gap_abs"]
        if g is not None and g > 1e-6:
            xs.append(math.log(L)); ys.append(math.log(g))
    learn_exp = None
    if len(xs) >= 2:
        n = len(xs); mx = sum(xs) / n; my = sum(ys) / n
        den = sum((a - mx) ** 2 for a in xs)
        if den > 0:
            learn_exp = sum((a - mx) * (b - my) for a, b in zip(xs, ys)) / den

    # ---- 10^8 analytic extrapolation (flagged) --------------------------------
    # fit Adv(L) = ceiling_inf * (1 - K / L^p) over growth points (L>=1e4)
    gx, gy = [], []
    for L in canon_L:
        if L >= 10 ** 4:
            gx.append(_log10(L)); gy.append(_rel_adv(results, L, "O_exp"))
    extrap_108 = None
    if len(gx) >= 2:
        # simple: fit rel_adv vs 1/L (p=1) by least squares through (0, ceiling_rel)
        ceiling_rel = ceiling_inf / float(results[10 ** 7]["S-stride"]["O_exp"])
        # rel_adv(L) ~ ceiling_rel - K/L ; estimate K from last point
        Llast = canon_L[-1]
        alast = _rel_adv(results, Llast, "O_exp")
        K = (ceiling_rel - alast) * Llast
        extrap_108 = {
            "model": "rel_adv(L) = ceiling_rel - K/L (p=1), extrapolated to 1e8",
            "ceiling_rel": ceiling_rel,
            "K": K,
            "rel_adv_1e8": ceiling_rel - K / EXTRAP_108,
            "flagged": "EXTRAPOLATION (analytic; not simulated)",
        }

    # ---- §5 red-first proofs --------------------------------------------------
    rg = RG.run_redgreen(results, cfg)

    # ---- apparatus self-check -------------------------------------------------
    selfcheck = {}
    for L in canon_L:
        fs = faultstats[L]
        selfcheck[str(L)] = {
            "mean_rate": fs["mean_rate"],
            "fano_window": fs["fano_window"],
            "window": fs["window"],
            "n_regions": results[L]["n_regions"],
            "mean_faults": results[L].get("mean_faults"),
        }
    rate_ok = all(v["mean_rate"] is not None and abs(v["mean_rate"] - M.MU) < 0.02
                  for v in selfcheck.values())
    fano_vals = [v["fano_window"] for v in selfcheck.values() if v["fano_window"] is not None]
    fano_ok = any(abs(f - 2.05) < 0.25 for f in fano_vals)
    selfcheck_summary = {
        "target_rate": M.MU, "rate_within_0.02": bool(rate_ok),
        "target_fano": 2.05, "fano_any_within_0.25": bool(fano_ok),
        "fano_values": fano_vals,
    }

    # ---- three-valued overall status -----------------------------------------
    if not rg["all_ok"]:
        status, reason = "FAIL", "red_first_proof_failed"
    elif not (rate_ok and fano_ok):
        status, reason = "UNDECIDABLE", "apparatus_selfcheck_failed"
    else:
        status, reason = "PASS", "apparatus_and_redfirst_ok"

    summary = {
        "label": "W72-A scale law · synthetic screening, NOT product, NOT closure",
        "claim_level": "model-conditional",
        "product_conclusion": "NOT_RUN",
        "is_g3_evidence": False,
        "synthetic": True,
        "config": cfg,
        "scales": list(M.SCALES),
        "strategies": list(M.STRATEGIES),
        "objectives": list(M.OBJECTIVES),
        "table": results,
        "analytic_crosscheck": analytic,
        "fault_stats": faultstats,
        "fine_low": {str(k): v for k, v in fine.items()},
        "crossover": {"O_exp": nstar_exp, "O_cov": nstar_cov, "O_cvar": nstar_cvar},
        "monotonicity_O_exp": {
            "spearman_log10N_vs_reladv": spear_exp,
            "per_point": per_point,
            "verdict": ("monotone_increasing" if spear_exp > 0.9 else
                        ("weak_or_nonmonotone" if spear_exp > 0.3 else "not_monotone")),
        },
        "attribution": attribution,
        "learning_gap_scaling_exponent": learn_exp,
        "extrapolation_1e8": extrap_108,
        "redfirst": rg,
        "apparatus_selfcheck": selfcheck,
        "apparatus_selfcheck_summary": selfcheck_summary,
        "overall_status": status,
        "overall_reason": reason,
        "residual": [
            "Synthetic model-conditional; not G3 / product / causal.",
            "Hazard = two-point region process (hot/cold) reproducing rate 6.8%, Fano~2.05, no self-excitation; real Tier-1 signal fitted approximately.",
            "10^8 is analytic extrapolation (flagged), not simulated.",
            "Strategies are E[L]-optimal planners; O_cov/O_cvar are evaluated, not optimised, for the DP planners.",
            "R (regime complexity) fixed at 64 => data/region grows with N; if R grew ~proportional to N the learning advantage would vanish (noted boundary).",
        ],
        "duration_s": None,
    }

    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_json(os.path.join(out_dir, "table.json"),
                {"table": results, "analytic": analytic, "crossover": summary["crossover"],
                 "monotonicity": summary["monotonicity_O_exp"], "attribution": attribution,
                 "extrapolation_1e8": extrap_108})
    _write_json(os.path.join(out_dir, "redfirst.json"), rg)
    _write_json(os.path.join(out_dir, "selfcheck.json"),
                {"apparatus": selfcheck, "summary": selfcheck_summary})
    _write_summary_md(out_dir, summary)
    summary["duration_s"] = round(time.monotonic() - t0, 3)
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    return summary


def _abort(out_dir, reason, partial):
    summ = {"overall_status": "BLOCKED", "overall_reason": reason,
            "partial_scales": list(partial.keys())}
    _write_json(os.path.join(out_dir, "summary.json"), summ)
    return summ


def _fmt(v, nd=3):
    if v is None:
        return "  -  "
    return ("%." + str(nd) + "f") % v


def _write_summary_md(out_dir, s):
    L = []
    L.append("# W72-A · SCALE LAW (synthetic screening · NOT product · NOT closure)\n")
    L.append("- status=**%s** reason=%s claim=%s\n" % (s["overall_status"], s["overall_reason"], s["claim_level"]))
    L.append("## §2 three objectives x six scales (MC, streaming online)\n")
    L.append("| N | strategy | O_cov | O_exp | O_cvar | density |")
    L.append("|---|---|---|---|---|---|")
    for N in s["scales"]:
        for strat in s["strategies"]:
            r = s["table"][N][strat]
            L.append("| %g | %s | %s | %s | %s | %s |" % (
                N, strat, _fmt(r["O_cov"], 4), _fmt(r["O_exp"]), _fmt(r["O_cvar"]), _fmt(r["density"], 4)))
    L.append("\n## §3 crossover & monotonicity\n")
    c = s["crossover"]
    for obj in ("O_exp", "O_cov", "O_cvar"):
        e = c[obj]
        L.append("- **%s**: N*=%s (exists=%s, tau=%.2f)" % (
            obj, ("%.3g" % e["N_star"]) if e["N_star"] else "恒不存在", e["exists"], e["tau"]))
    m = s["monotonicity_O_exp"]
    L.append("- O_exp advantage Spearman(log10 N, rel_adv) = %.4f -> %s" % (
        m["spearman_log10N_vs_reladv"], m["verdict"]))
    L.append("\n## §4 attribution (floor / learning / overdispersion)\n")
    L.append("| N | ceiling_abs(3) | ceiling_realized(1) | learn_gap(2) | adv_abs | adv_rel | region/spacing |")
    L.append("|---|---|---|---|---|---|---|")
    for N in s["scales"]:
        a = s["attribution"][str(N)]
        L.append("| %g | %s | %s | %s | %s | %s | %s |" % (
            N, _fmt(a["ceiling_abs"]), _fmt(a["ceiling_realized_frac"]), _fmt(a["learning_gap_abs"]),
            _fmt(a["adv_abs"]), _fmt(a["adv_rel"]), _fmt(a["region_over_spacing"], 2)))
    L.append("- learning-gap log-log exponent (vs N): %s" % _fmt(s["learning_gap_scaling_exponent"], 3))
    e = s.get("extrapolation_1e8")
    if e:
        L.append("- 10^8 extrapolation: rel_adv~%s (%s)" % (_fmt(e["rel_adv_1e8"], 4), e["flagged"]))
    L.append("\n## §5 red-first proofs\n")
    for p in s["redfirst"]["pairs"]:
        L.append("- [%s] %s  (RED raised=%s, GREEN passed=%s)" % (
            "OK" if p["ok"] else "XX", p["name"], p["red_raised"], p["green_passed"]))
    L.append("\n## apparatus self-check\n")
    sc = s["apparatus_selfcheck_summary"]
    L.append("- rate target %.3f within0.02=%s ; Fano target 2.05 any-within0.25=%s ; fano_values=%s" % (
        sc["target_rate"], sc["rate_within_0.02"], sc["target_fano"], [round(x, 3) for x in sc["fano_values"]]))
    L.append("\n_disclaimer: %s_\n" % s["label"])
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="W72-A scale-law runner")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--deadline-s", type=float, default=280.0)
    args = ap.parse_args(argv)
    try:
        s = run(args.out_dir, deadline_s=args.deadline_s)
    except Exception as exc:  # noqa: BLE001
        os.makedirs(args.out_dir, exist_ok=True)
        _write_json(os.path.join(args.out_dir, "error.json"),
                    {"error": str(exc), "traceback": traceback.format_exc()})
        print("overall_status=UNDECIDABLE reason=internal_error error=%s" % exc)
        return 1
    print("overall_status=%s reason=%s duration_s=%s" % (
        s.get("overall_status"), s.get("overall_reason"), s.get("duration_s")))
    if s.get("overall_status") == "BLOCKED":
        return 0
    c = s["crossover"]
    print("N*(O_exp)=%s  N*(O_cov)=%s  N*(O_cvar)=%s" % (
        c["O_exp"]["N_star"], c["O_cov"]["N_star"], c["O_cvar"]["N_star"]))
    print("spearman_O_exp=%s redfirst_ok=%s" % (
        round(s["monotonicity_O_exp"]["spearman_log10N_vs_reladv"], 4), s["redfirst"]["all_ok"]))
    return 0 if s["overall_status"] == "PASS" else 2


if __name__ == "__main__":
    sys.exit(main())
