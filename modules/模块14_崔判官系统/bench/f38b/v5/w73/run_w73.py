#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W73 integrated runner.

Stitches W72-A scale engine + W72-B signal-v2 estimator variants + W72-D O5
regret + W72-E simulation architecture, then measures:
  §1  advantage curves qhat-DP vs S-DP on O5 (d=5) and O-exp (%) vs log10 L,
      with crossover and saturation;
  §2  comparison against W72-A (~20% O-exp ceiling still?);
  §3  E[p] and fixed-point density decomposition;
  §4  Δ(X^) = O5 regret to the oracle frontier + decomposition
      (feasibility cost = regret(oracle placement); within-family approximation
      cost = regret(qhat) - regret(oracle)); plus the E[L] attribution
      (ceiling = struct-oracle; learning gap = qhat-oracle);
  §5  sensitivity: signal add/remove + Hawkes alpha/beta;
  §6  red-first proofs (>=3 pairs, RED raises + GREEN passes);
  §7  apparatus self-check (rate ~= 6.8%, qhat-rate-v2 reproduces W72-A);
  three-valued status; NO closure claim.  Claim ceiling: model-conditional.

Run:
    python run_w73.py --out-dir <evidence_dir> [--deadline-s 280]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
import traceback

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import integrated_w73 as E  # noqa: E402

SCALES = (10 ** 3, 10 ** 4, 10 ** 5, 10 ** 6)
SEED_COUNTS = {10 ** 3: 40, 10 ** 4: 32, 10 ** 5: 20, 10 ** 6: 12}
FRONTIER_SEEDS = 8
SCALE_1E7 = 10 ** 7
TAU_O5 = 0.10       # O5 advantage threshold (relative regret reduction)
TAU_EXP = 0.05      # O-exp relative advantage threshold


def _log10(x):
    return math.log10(float(x))


def _write_json(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, default=_jdef)


def _jdef(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    return str(o)


def _rel(a, b):
    """relative advantage of b over a for a lower-is-better metric (positive=better)."""
    return (float(a) - float(b)) / float(a) if a else 0.0


def find_crossover(curve, tau):
    """Smallest L from which the relative advantage is SUSTAINED >= tau."""
    pts = sorted(curve)
    if not pts:
        return {"exists": False, "N_star": None, "log10_N_star": None, "tau": tau}
    last_below = -1
    for i, (L, a) in enumerate(pts):
        if a < tau:
            last_below = i
    if last_below == len(pts) - 1:
        return {"exists": False, "N_star": None, "log10_N_star": None,
                "basis": "top_below_tau", "tau": tau}
    idx = last_below + 1
    L0, a0 = pts[idx]
    if last_below >= 0:
        Lp, ap = pts[last_below]
        if ap < tau <= a0:
            frac = (tau - ap) / (a0 - ap)
            Lx = 10 ** (_log10(Lp) + frac * (_log10(L0) - _log10(Lp)))
            return {"exists": True, "N_star": Lx, "log10_N_star": _log10(Lx),
                    "basis": "interp", "tau": tau}
    return {"exists": True, "N_star": float(L0), "log10_N_star": _log10(L0),
            "basis": "grid", "tau": tau}


def _redpair(name, red_fn, green_fn):
    red_raised, red_exc = False, ""
    try:
        red_fn()
    except AssertionError as e:
        red_raised, red_exc = True, str(e)
    green_ok, green_exc = False, ""
    try:
        green_fn()
        green_ok = True
    except AssertionError as e:
        green_exc = str(e)
    return {"name": name, "red_raised": bool(red_raised), "red_exception": red_exc,
            "green_passed": bool(green_ok), "green_exception": green_exc,
            "ok": bool(red_raised and green_ok)}


def run(out_dir, deadline_s=280.0):
    t0 = time.monotonic()
    os.makedirs(out_dir, exist_ok=True)
    cfg = dict(E.DEFAULT_CFG)

    def over():
        return (time.monotonic() - t0) > deadline_s

    # ---- §1/§2 canonical MC + frontier --------------------------------------
    main = {}
    frontier = {}
    seeds_used = {}
    for L in SCALES:
        if over():
            break
        ns = SEED_COUNTS[L]
        seeds = list(range(ns))
        main[L] = E.mc(L, cfg, seeds)
        frontier[L] = E.oracle_frontier_realized(L, cfg, seeds[:min(ns, FRONTIER_SEEDS)])
        seeds_used[L] = ns

    # optional 1e7 (only if budget remains)
    sim_1e7 = False
    if not over() and (time.monotonic() - t0) < deadline_s * 0.55:
        try:
            ns7 = 4
            main[SCALE_1E7] = E.mc(SCALE_1E7, cfg, list(range(ns7)))
            frontier[SCALE_1E7] = E.oracle_frontier_realized(
                SCALE_1E7, cfg, list(range(min(ns7, FRONTIER_SEEDS))))
            seeds_used[SCALE_1E7] = ns7
            sim_1e7 = True
        except Exception:  # noqa: BLE001
            pass

    avail_L = sorted(main)
    Lhi = max(avail_L)

    # ---- O5 regret per strategy per L --------------------------------------
    o5 = {}
    for L in avail_L:
        o5[L] = {}
        for s in E.STRATEGIES:
            gg = main[L][s]
            o5[L][s] = {
                "d5": E.regret_vc(gg["O_cov5"], gg["density"], frontier[L], key="V5"),
                "d19": E.regret_vc(gg["O_cov19"], gg["density"], frontier[L], key="V19"),
            }

    # ---- §1 advantage curves -----------------------------------------------
    def curve_strategy(qkey, metric):
        pts = []
        for L in avail_L:
            sd = main[L]["S-DP"]
            q = main[L][qkey]
            if metric == "O5":
                a = _rel(o5[L]["S-DP"]["d5"], o5[L][qkey]["d5"])
            else:
                a = _rel(sd["O_exp"], q["O_exp"])
            pts.append((L, a))
        return pts

    adv = {
        "qhat-rate-v2": {"O5_d5": curve_strategy("qhat-rate-v2", "O5"),
                         "O_exp": curve_strategy("qhat-rate-v2", "O_exp")},
        "qhat-hawkes-v2": {"O5_d5": curve_strategy("qhat-hawkes-v2", "O5"),
                           "O_exp": curve_strategy("qhat-hawkes-v2", "O_exp")},
        "qhat-v1": {"O5_d5": curve_strategy("qhat-v1", "O5"),
                    "O_exp": curve_strategy("qhat-v1", "O_exp")},
        "qhat-v2-anom": {"O5_d5": curve_strategy("qhat-v2-anom", "O5"),
                         "O_exp": curve_strategy("qhat-v2-anom", "O_exp")},
    }
    cross = {
        "qhat-rate-v2": {
            "O5_d5": find_crossover(adv["qhat-rate-v2"]["O5_d5"], TAU_O5),
            "O_exp": find_crossover(adv["qhat-rate-v2"]["O_exp"], TAU_EXP),
        },
        "qhat-hawkes-v2": {
            "O5_d5": find_crossover(adv["qhat-hawkes-v2"]["O5_d5"], TAU_O5),
            "O_exp": find_crossover(adv["qhat-hawkes-v2"]["O_exp"], TAU_EXP),
        },
    }

    # saturation (mean advantage over L>=1e4)
    def sat(pts):
        xs = [a for (L, a) in pts if L >= 10 ** 4]
        return float(np.mean(xs)) if xs else None

    saturation = {
        "qhat-rate-v2": {"O5_d5": sat(adv["qhat-rate-v2"]["O5_d5"]),
                         "O_exp": sat(adv["qhat-rate-v2"]["O_exp"])},
        "qhat-hawkes-v2": {"O5_d5": sat(adv["qhat-hawkes-v2"]["O5_d5"]),
                           "O_exp": sat(adv["qhat-hawkes-v2"]["O_exp"])},
        "qhat-v1": {"O5_d5": sat(adv["qhat-v1"]["O5_d5"]),
                    "O_exp": sat(adv["qhat-v1"]["O_exp"])},
        "qhat-v2-anom": {"O5_d5": sat(adv["qhat-v2-anom"]["O5_d5"]),
                         "O_exp": sat(adv["qhat-v2-anom"]["O_exp"])},
    }

    # extrapolation to 1e8 for O-exp saturation (flagged) if 1e7 not simulated
    extrap = {}
    bigs = [L for L in avail_L if L >= 10 ** 4]
    if len(bigs) >= 2:
        L6 = bigs[-1]
        s6 = main[L6]["S-stride"]["O_exp"]
        o6 = main[L6]["oracle"]["O_exp"]
        ceiling_rel = (s6 - o6) / s6
        a_last = _rel(s6, main[L6]["qhat-rate-v2"]["O_exp"])
        K = (ceiling_rel - a_last) * L6
        extrap["qhat-rate-v2_O_exp"] = {
            "model": "rel_adv(L)=ceiling_rel-K/L",
            "ceiling_rel": ceiling_rel,
            "rel_adv_1e8": ceiling_rel - K / 10 ** 8,
            "flagged": "ANALYTIC EXTRAPOLATION (not simulated)",
        }

    # ---- §3 E[p] & fixed-point density -------------------------------------
    kappa = float(cfg["kappa"])
    mu = float(cfg["mu"])
    ep = {}
    for L in avail_L:
        ep[L] = {}
        for s in ("qhat-rate-v2", "qhat-hawkes-v2", "qhat-v1", "qhat-v2-anom"):
            e = main[L][s]["E_p"]
            if e is not None:
                s_star = math.sqrt(2.0 * kappa / max(e, 1e-9))
                ep[L][s] = {
                    "E_p": e,
                    "abs_dev_from_mu": abs(e - mu),
                    "fp_spacing": s_star,
                    "fp_density": 1.0 / s_star if s_star > 0 else None,
                    "measured_density": main[L][s]["density"],
                }

    # ---- §4 Δ(X^) decomposition --------------------------------------------
    delta = {}
    for L in avail_L:
        reg_sd = o5[L]["S-DP"]["d5"]
        reg_q = o5[L]["qhat-rate-v2"]["d5"]
        reg_or = o5[L]["oracle"]["d5"]
        feas = reg_or                 # regret of the oracle placement (family floor)
        approx = max(0.0, reg_q - reg_or)  # extra regret from imperfect estimation
        e_sd = main[L]["S-DP"]["O_exp"]
        e_q = main[L]["qhat-rate-v2"]["O_exp"]
        e_or = main[L]["oracle"]["O_exp"]
        delta[L] = {
            "O5_d5_regret_qhat": reg_q,
            "O5_d5_regret_SDP": reg_sd,
            "O5_d5_regret_oracle": reg_or,
            "feasibility_cost": feas,
            "approximation_cost": approx,
            "fraction_of_SDP_regret": (reg_q / reg_sd) if reg_sd else None,
            "Eloss_ceiling_abs(struct-oracle)": e_sd - e_or,
            "Eloss_learning_gap(qhat-oracle)": e_q - e_or,
            "Eloss_adv_abs(struct-qhat)": e_sd - e_q,
            "Eloss_adv_rel": _rel(e_sd, e_q),
        }

    # ---- §5 sensitivity -----------------------------------------------------
    sensitivity = {"hawkes_beta": {}, "hawkes_alpha": {}, "signal_sets": {}}
    Lsens = 10 ** 5 if 10 ** 5 in avail_L else Lhi
    seeds_s = list(range(min(SEED_COUNTS.get(Lsens, 12), 16)))
    sd_exp = main[Lsens]["S-DP"]["O_exp"]
    for b in (0.025, 0.05, 0.10):
        if over():
            break
        m = E.mc(Lsens, cfg, seeds_s, beta=b)
        sensitivity["hawkes_beta"]["%.3f" % b] = {
            "O_exp_adv_%": 100 * _rel(sd_exp, m["qhat-hawkes-v2"]["O_exp"]),
            "E_p": m["qhat-hawkes-v2"]["E_p"],
        }
    for a in (0.0, 0.4, 0.8):
        if over():
            break
        m = E.mc(Lsens, cfg, seeds_s, alpha=a)
        sensitivity["hawkes_alpha"]["%.3f" % a] = {
            "O_exp_adv_%": 100 * _rel(sd_exp, m["qhat-hawkes-v2"]["O_exp"]),
            "E_p": m["qhat-hawkes-v2"]["E_p"],
        }
    for tag, key in (("v2(rate)", "qhat-rate-v2"), ("v1(+S3/S4/S5)", "qhat-v1"),
                     ("v2+anom", "qhat-v2-anom")):
        gg = main[Lsens][key]
        sensitivity["signal_sets"][tag] = {
            "O5_d5_regret": o5[Lsens][key]["d5"],
            "O5_adv_vs_SDP_%": 100 * _rel(o5[Lsens]["S-DP"]["d5"], o5[Lsens][key]["d5"]),
            "O_exp_adv_%": 100 * _rel(sd_exp, gg["O_exp"]),
            "density": gg["density"],
            "E_p": gg["E_p"],
        }

    # ---- §6 red-first -------------------------------------------------------
    pairs = []
    if Lhi in main:
        q_exp = main[Lhi]["qhat-rate-v2"]["O_exp"]
        s_exp = main[Lhi]["S-DP"]["O_exp"]
        q_o5 = o5[Lhi]["qhat-rate-v2"]["d5"]
        s_o5 = o5[Lhi]["S-DP"]["d5"]
        q_cov5 = main[Lhi]["qhat-rate-v2"]["O_cov5"]
        s_cov5 = main[Lhi]["S-DP"]["O_cov5"]
        s_cov19 = main[Lhi]["S-DP"]["O_cov19"]
        q_cov19 = main[Lhi]["qhat-rate-v2"]["O_cov19"]
        v1_o5 = o5[Lhi]["qhat-v1"]["d5"]

        def _mk(name, red_cond, red_msg, green_cond, green_msg):
            # RED asserts the FALSE claim (expected to raise); GREEN asserts the true one.
            def red(cond=red_cond, msg=red_msg):
                assert cond, msg
            def green(cond=green_cond, msg=green_msg):
                assert cond, msg
            return _redpair(name, red, green)

        pairs.append(_mk(
            "R1_O5_q_not_better_than_struct",
            q_o5 >= s_o5, "RED#1 false: qhat O5 %.5f >= struct %.5f" % (q_o5, s_o5),
            q_o5 < s_o5, "GREEN#1: qhat O5 %.5f !< struct %.5f" % (q_o5, s_o5)))
        pairs.append(_mk(
            "R2_struct_cov5_optimal",
            s_cov5 >= q_cov5, "RED#2 false: S-DP cov5 %.3f >= qhat %.3f" % (s_cov5, q_cov5),
            q_cov5 > s_cov5, "GREEN#2: qhat cov5 %.3f !> struct %.3f" % (q_cov5, s_cov5)))
        pairs.append(_mk(
            "R3_v1_contam_better_O5_than_v2",
            v1_o5 < q_o5, "RED#3 false: v1 O5 %.5f < v2 O5 %.5f" % (v1_o5, q_o5),
            v1_o5 >= q_o5, "GREEN#3: v1 O5 %.5f !>= v2 O5 %.5f" % (v1_o5, q_o5)))
        pairs.append(_mk(
            "R4_struct_cov19_not_optimal",
            s_cov19 < q_cov19, "RED#4 false: S-DP cov19 %.4f < qhat %.4f" % (s_cov19, q_cov19),
            s_cov19 >= q_cov19 - 1e-9, "GREEN#4: S-DP cov19 %.4f !>= qhat %.4f" % (s_cov19, q_cov19)))
        pairs.append(_mk(
            "R5_Eexp_no_advantage_at_Lhi",
            q_exp >= s_exp, "RED#5 false: qhat E[L] %.4f >= struct %.4f" % (q_exp, s_exp),
            q_exp < s_exp, "GREEN#5: qhat E[L] %.4f !< struct %.4f" % (q_exp, s_exp)))
    all_ok = all(p["ok"] for p in pairs)
    redfirst = {"pairs": pairs, "n_pairs": len(pairs),
                "n_ok": sum(1 for p in pairs if p["ok"]), "all_ok": bool(all_ok)}

    # ---- §7 apparatus self-check -------------------------------------------
    try:
        fs = E.M.fault_stats(10 ** 6, cfg, seed=cfg["seed"])
        measured_rate = fs["mean_rate"]
        fano = fs["fano_window"]
    except Exception:  # noqa: BLE001
        measured_rate, fano = None, None
    rate_ok = (measured_rate is not None and abs(measured_rate - mu) < 0.02)
    # reproduce W72-A: qhat-rate-v2 O-exp advantage ~20% at L>=1e5
    repro = [_rel(main[L]["S-DP"]["O_exp"], main[L]["qhat-rate-v2"]["O_exp"])
             for L in avail_L if L >= 10 ** 5]
    repro_ok = any(abs(a - 0.20) < 0.05 for a in repro) if repro else False
    # oracle placement O5 regret near 0 (frontier consistency)
    orc_reg = [o5[L]["oracle"]["d5"] for L in avail_L]
    frontier_ok = (max(orc_reg) < 0.02) if orc_reg else False
    selfcheck = {
        "mean_rate_measured": measured_rate, "target_rate": mu,
        "rate_within_0.02": bool(rate_ok),
        "fano_window": fano,
        "reproduce_W72A_Oexp_adv(~20%)": bool(repro_ok),
        "reproduced_adv_values": repro,
        "oracle_o5_regret_max": (max(orc_reg) if orc_reg else None),
        "frontier_consistent(<0.02)": bool(frontier_ok),
        "duration_s": None,
    }

    # ---- three-valued overall ----------------------------------------------
    if not redfirst["all_ok"]:
        status, reason = "FAIL", "red_first_failed"
    elif not (rate_ok and repro_ok and frontier_ok):
        status, reason = "UNDECIDABLE", "selfcheck_failed"
    elif len(avail_L) < len(SCALES):
        status, reason = "PARTIAL", "deadline_downgraded_scales"
    else:
        status, reason = "PASS", "apparatus_redfirst_selfcheck_ok"

    summary = {
        "label": "W73 integrated config · synthetic simulation · NOT product · NOT closure",
        "claim_level": "model-conditional",
        "product_conclusion": "NOT_RUN",
        "is_g3_evidence": False,
        "real_stack": False,
        "config": {"cfg": cfg, "D_LO(d=5)": E.D_LO, "D_HI_STRUCT(d=19)": E.D_HI_STRUCT,
                   "kappa": cfg["kappa"], "mu": cfg["mu"],
                   "R_ANTI": E.R_ANTI, "R_DUR": E.R_DUR},
        "scales": avail_L, "seeds": seeds_used, "sim_1e7": sim_1e7,
        "strategies": list(E.STRATEGIES),
        "tables": {str(L): {s: main[L][s] for s in E.STRATEGIES} for L in avail_L},
        "o5_regret": {str(L): o5[L] for L in avail_L},
        "advantage": {k: {m: [(int(L), float(a)) for (L, a) in v]
                          for m, v in d.items()} for k, d in adv.items()},
        "crossover": {k: {m: c for m, c in d.items()} for k, d in cross.items()},
        "saturation": saturation,
        "extrapolation": extrap,
        "E_p_decomposition": {str(L): ep[L] for L in avail_L},
        "delta_decomposition": {str(L): delta[L] for L in avail_L},
        "sensitivity": sensitivity,
        "redfirst": redfirst,
        "apparatus_selfcheck": selfcheck,
        "overall_status": status,
        "overall_reason": reason,
        "residual": [
            "Synthetic model-conditional; not G3 / product / causal.",
            "Hazard = two-point hot/cold region process (rate 6.8%, Fano~2.05, no burst); real Tier-1 fitted approximately.",
            "Signal-layer integration is at estimator level (parsimonious): v1 contamination = flat spurious obs at R_ANTI; v2+anom = hot precursor obs (R_DUR, W_DUR) + deny_retry bump (W_DENY). Magnitudes depend on these modelled rates (sensitivity-checked); direction (v1 worse in cost-adjusted O5; hawkes~=rate) robust.",
            "O5 uses V=coverage at d=5 (W72-D tolerance -> structure NOT coverage-optimal) as the primary non-degenerate regime; d=19 (W72-A structural tolerance) makes structure coverage-optimal and O5 degenerates to ~0 (reported).",
            "Oracle frontier is realised (same streaming lattice, kappa sweep), not an unconstrained optimum.",
            "10^8 extrapolation is analytic (flagged), not simulated. 1e7 simulated only if budget allowed.",
        ],
        "duration_s": None,
    }

    _write_json(os.path.join(out_dir, "summary.json"), summary)
    _write_json(os.path.join(out_dir, "table.json"),
                {"tables": summary["tables"], "o5_regret": summary["o5_regret"],
                 "advantage": summary["advantage"], "crossover": summary["crossover"],
                 "saturation": saturation, "delta": summary["delta_decomposition"],
                 "E_p": summary["E_p_decomposition"]})
    _write_json(os.path.join(out_dir, "redfirst.json"), redfirst)
    _write_json(os.path.join(out_dir, "selfcheck.json"), selfcheck)
    _write_json(os.path.join(out_dir, "sensitivity.json"), sensitivity)
    _write_summary_md(out_dir, summary)
    summary["duration_s"] = round(time.monotonic() - t0, 3)
    _write_json(os.path.join(out_dir, "summary.json"), summary)
    return summary


def _fmt(v, nd=3):
    return "  -  " if v is None else ("%." + str(nd) + "f") % v


def _write_summary_md(out_dir, s):
    out = []
    out.append("# W73 integrated config (synthetic · NOT product · NOT closure)\n")
    out.append("- status=**%s** reason=%s claim=%s\n" % (
        s["overall_status"], s["overall_reason"], s["claim_level"]))
    out.append("## §1 advantage qhat vs S-DP (%)\n")
    out.append("| L | q-rate O5% | q-rate O-exp% | hawkes O5% | hawkes O-exp% | v1 O5% | anom O5% |")
    out.append("|---|---|---|---|---|---|---|")
    adv = s["advantage"]
    for L in s["scales"]:
        def g(k, m):
            d = dict(adv[k][m])
            return 100 * d.get(L, float("nan"))
        out.append("| %g | %.1f | %.1f | %.1f | %.1f | %.1f | %.1f |" % (
            L, g("qhat-rate-v2", "O5_d5"), g("qhat-rate-v2", "O_exp"),
            g("qhat-hawkes-v2", "O5_d5"), g("qhat-hawkes-v2", "O_exp"),
            g("qhat-v1", "O5_d5"), g("qhat-v2-anom", "O5_d5")))
    out.append("\n## §2 crossover / saturation\n")
    c = s["crossover"]["qhat-rate-v2"]
    out.append("- q-rate O5 crossover: N*=%s (log10=%s, tau=%.2f)" % (
        _fmt(c["O5_d5"]["N_star"], 3), _fmt(c["O5_d5"]["log10_N_star"], 2), c["O5_d5"]["tau"]))
    out.append("- q-rate O-exp crossover: N*=%s (log10=%s)" % (
        _fmt(c["O_exp"]["N_star"], 3), _fmt(c["O_exp"]["log10_N_star"], 2)))
    sat = s["saturation"]
    out.append("- saturation (mean L>=1e4): q-rate O5=%.1f%%, O-exp=%.1f%% ; hawkes O-exp=%.1f%%" % (
        100 * sat["qhat-rate-v2"]["O5_d5"], 100 * sat["qhat-rate-v2"]["O_exp"],
        100 * sat["qhat-hawkes-v2"]["O_exp"]))
    if "qhat-rate-v2_O_exp" in s["extrapolation"]:
        e = s["extrapolation"]["qhat-rate-v2_O_exp"]
        out.append("- 1e8 (analytic, flagged): O-exp rel_adv~%.3f (ceiling_rel=%.3f)" % (
            e["rel_adv_1e8"], e["ceiling_rel"]))
    out.append("\n## §3 E[p] & fixed-point density (L=%g)\n" % s["scales"][-1])
    out.append("| variant | E[p] | |E[p]-mu| | fp_spacing | fp_density | measured_density |")
    out.append("|---|---|---|---|---|---|")
    lastL = s["scales"][-1]
    ep = s["E_p_decomposition"][str(lastL)]
    for k, v in ep.items():
        out.append("| %s | %.4f | %.4f | %.2f | %.4f | %.4f |" % (
            k, v["E_p"], v["abs_dev_from_mu"], v["fp_spacing"],
            v["fp_density"], v["measured_density"]))
    out.append("\n## §4 Δ(X^) decomposition (O5 d=5 + E[L])\n")
    out.append("| L | O5(q) | O5(SDP) | O5(oracle) | feas | approx | frac_of_SDP | E[L] ceiling | E[L] learn_gap | E[L] adv%% |")
    out.append("|---|---|---|---|---|---|---|---|---|---|")
    for L in s["scales"]:
        d = s["delta_decomposition"][str(L)]
        out.append("| %g | %.5f | %.5f | %.5f | %.5f | %.5f | %.3f | %.3f | %.3f | %.1f |" % (
            L, d["O5_d5_regret_qhat"], d["O5_d5_regret_SDP"], d["O5_d5_regret_oracle"],
            d["feasibility_cost"], d["approximation_cost"],
            (d["fraction_of_SDP_regret"] or 0.0),
            d["Eloss_ceiling_abs(struct-oracle)"], d["Eloss_learning_gap(qhat-oracle)"],
            100 * d["Eloss_adv_rel"]))
    out.append("\n## §5 sensitivity\n")
    out.append("- hawkes beta: " + ", ".join("%s:O_exp %.1f%% E_p %.4f" % (
        b, v["O_exp_adv_%"], v["E_p"]) for b, v in s["sensitivity"]["hawkes_beta"].items()))
    out.append("- hawkes alpha: " + ", ".join("%s:O_exp %.1f%% E_p %.4f" % (
        a, v["O_exp_adv_%"], v["E_p"]) for a, v in s["sensitivity"]["hawkes_alpha"].items()))
    out.append("- signal sets: " + "; ".join("%s: O5 %.5f (adv %.1f%%) E[L]adv %.1f%% den %.4f E_p %.4f" % (
        k, v["O5_d5_regret"], v["O5_adv_vs_SDP_%"], v["O_exp_adv_%"], v["density"], v["E_p"])
        for k, v in s["sensitivity"]["signal_sets"].items()))
    out.append("\n## §6 red-first proofs\n")
    for p in s["redfirst"]["pairs"]:
        out.append("- [%s] %s (RED raised=%s, GREEN passed=%s)" % (
            "OK" if p["ok"] else "XX", p["name"], p["red_raised"], p["green_passed"]))
    out.append("\n## §7 apparatus self-check\n")
    sc = s["apparatus_selfcheck"]
    out.append("- mean_rate=%s (target %.3f, within0.02=%s) ; fano=%s" % (
        _fmt(sc["mean_rate_measured"]), sc["target_rate"], sc["rate_within_0.02"],
        _fmt(sc["fano_window"])))
    out.append("- reproduce W72-A ~20%% O-exp adv=%s (vals %s)" % (
        sc["reproduce_W72A_Oexp_adv(~20%)"], [_fmt(x) for x in sc["reproduced_adv_values"]]))
    out.append("- oracle O5 regret max=%s frontier_consistent=%s" % (
        _fmt(sc["oracle_o5_regret_max"], 4), sc["frontier_consistent(<0.02)"]))
    out.append("\n_disclaimer: %s_\n" % s["label"])
    with open(os.path.join(out_dir, "SUMMARY.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def main(argv=None):
    ap = argparse.ArgumentParser(description="W73 integrated runner")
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
    print("overall_status=%s reason=%s duration_s=%s scales=%s" % (
        s.get("overall_status"), s.get("overall_reason"),
        s.get("duration_s"), s.get("scales")))
    c = s["crossover"]["qhat-rate-v2"]
    print("N*(O5)=%s N*(O-exp)=%s" % (c["O5_d5"]["N_star"], c["O_exp"]["N_star"]))
    print("redfirst_ok=%s" % s["redfirst"]["all_ok"])
    return 0 if s["overall_status"] in ("PASS", "PARTIAL") else 2


if __name__ == "__main__":
    sys.exit(main())
