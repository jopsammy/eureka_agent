#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W72-A red-first proofs (red-before-green).

Each proof is a PAIR:
  * RED   = a counter-factual assertion that is expected to *raise*
            ``AssertionError`` (it encodes the claim that must be FALSE).
  * GREEN = the forward assertion that must *pass*.

A pair is "ok" only if RED raises AND GREEN passes.  This proves the check is not
tautological (MDLT red-first discipline).  All numbers are taken from the primary
MC table (``results``: ``{L: {strategy: {O_cov,O_exp,O_cvar,...}}}``) unless the
proof needs a special control run.

The MANDATORY red proof is #1: "O_cov: qhat beats structural at 1e7" MUST throw
(structural is coverage-optimal at 1.0; qhat concentrates and drops below 1).
"""

from __future__ import annotations

import math

import numpy as np

try:
    from . import scale_model as M
except ImportError:  # direct-execution fallback
    import scale_model as M  # type: ignore


def _get(results: dict, L: int, strat: str, obj: str) -> float:
    return float(results[int(L)][strat][obj])


def _pair(name: str, red_fn, green_fn) -> dict:
    red_raised = False
    red_exc = ""
    try:
        red_fn()
    except AssertionError as e:  # expected
        red_raised = True
        red_exc = str(e)
    green_ok = False
    green_exc = ""
    try:
        green_fn()
        green_ok = True
    except AssertionError as e:  # should not happen
        green_exc = str(e)
    return {
        "name": name,
        "red_raised": bool(red_raised),
        "red_exception": red_exc,
        "green_passed": bool(green_ok),
        "green_exception": green_exc,
        "ok": bool(red_raised and green_ok),
    }


def run_redgreen(results: dict, cfg: dict | None = None) -> dict:
    """Run all red-first proof pairs; return per-pair verdicts + overall."""
    cfg = dict(M.DEFAULT_CFG if cfg is None else cfg)
    pairs = []

    Lhi = max(int(k) for k in results)
    Llo = min(int(k) for k in results)

    # 1) MANDATORY: O_cov -- qhat beats structural at 1e7 (must be FALSE).
    def red1():
        q = _get(results, Lhi, "qhat-DP", "O_cov")
        s = _get(results, Lhi, "S-stride", "O_cov")
        assert q > s, "RED#1 (should be false): qhat O_cov %.4f > struct %.4f at L=%d" % (q, s, Lhi)

    def green1():
        q = _get(results, Lhi, "qhat-DP", "O_cov")
        s = _get(results, Lhi, "S-stride", "O_cov")
        assert s >= q - 1e-9, "GREEN#1: structural O_cov %.4f >= qhat %.4f at L=%d" % (s, q, Lhi)

    pairs.append(_pair("R1_O_cov_q_never_beats_struct@1e7", red1, green1))

    # 2) O_exp -- no advantage at the smallest scale (floor), but a real one large.
    def red2():
        q = _get(results, Llo, "qhat-DP", "O_exp")
        s = _get(results, Llo, "S-stride", "O_exp")
        assert q < s - 0.1, "RED#2 (should be false): qhat O_exp %.3f < struct-0.1 %.3f at L=%d" % (q, s - 0.1, Llo)

    def green2():
        q = _get(results, Llo, "qhat-DP", "O_exp")
        s = _get(results, Llo, "S-stride", "O_exp")
        assert abs(q - s) < 0.1, "GREEN#2: floor -> qhat ~ struct at L=%d (%.3f vs %.3f)" % (Llo, q, s)

    pairs.append(_pair("R2_O_exp_no_advantage_at_floor", red2, green2))

    # 3) O_exp -- advantage strictly grows with scale.
    Lmid = 10 ** 3
    def red3():
        a_hi = _get(results, Lhi, "S-stride", "O_exp") - _get(results, Lhi, "qhat-DP", "O_exp")
        a_mid = _get(results, Lmid, "S-stride", "O_exp") - _get(results, Lmid, "qhat-DP", "O_exp")
        assert a_hi <= a_mid, "RED#3 (should be false): adv@1e7 %.3f <= adv@1e3 %.3f" % (a_hi, a_mid)

    def green3():
        a_hi = _get(results, Lhi, "S-stride", "O_exp") - _get(results, Lhi, "qhat-DP", "O_exp")
        a_mid = _get(results, Lmid, "S-stride", "O_exp") - _get(results, Lmid, "qhat-DP", "O_exp")
        assert a_hi > a_mid + 0.2, "GREEN#3: adv grows %.3f > %.3f" % (a_hi, a_mid)

    pairs.append(_pair("R3_O_exp_advantage_grows_with_N", red3, green3))

    # 4) O_cvar -- qhat beats structural at 1e7 (must be FALSE; concentration hurts tail).
    def red4():
        q = _get(results, Lhi, "qhat-DP", "O_cvar")
        s = _get(results, Lhi, "S-stride", "O_cvar")
        assert q < s - 1e-9, "RED#4 (should be false): qhat CVaR %.3f < struct %.3f at L=%d" % (q, s, Lhi)

    def green4():
        q = _get(results, Lhi, "qhat-DP", "O_cvar")
        s = _get(results, Lhi, "S-stride", "O_cvar")
        assert q >= s - 1e-9, "GREEN#4: structural CVaR %.3f <= qhat %.3f at L=%d" % (s, q, Lhi)

    pairs.append(_pair("R4_O_cvar_q_never_beats_struct@1e7", red4, green4))

    # 5) Overdispersion drives the ceiling: uniform hazard -> zero O_exp ceiling.
    Lprobe = 10 ** 5
    uni_cfg = dict(cfg)
    uni_cfg["h_lo"] = cfg["mu"]
    uni_cfg["h_hi"] = cfg["mu"]
    uni = M.mc_objectives(Lprobe, uni_cfg, list(range(12)), online=False)
    uni_ceiling = float(uni["S-stride"]["O_exp"]) - float(uni["oracle"]["O_exp"])
    disp_ceiling = _get(results, Lprobe, "S-stride", "O_exp") - _get(results, Lprobe, "oracle", "O_exp")

    def red5():
        assert uni_ceiling > 0.1, "RED#5 (should be false): uniform-hazard O_exp ceiling %.4f > 0.1" % uni_ceiling

    def green5():
        assert disp_ceiling > 0.5, "GREEN#5: overdispersed O_exp ceiling %.3f > 0.5" % disp_ceiling

    pairs.append(_pair("R5_overdispersion_drives_ceiling", red5, green5))

    # 6) Floor suppresses the ceiling: at L=1e2 oracle == structural (no room).
    def red6():
        o = _get(results, Llo, "oracle", "O_exp")
        s = _get(results, Llo, "S-stride", "O_exp")
        assert o < s - 0.1, "RED#6 (should be false): oracle O_exp %.3f < struct-0.1 %.3f at floor L=%d" % (o, s - 0.1, Llo)

    def green6():
        o = _get(results, Llo, "oracle", "O_exp")
        s = _get(results, Llo, "S-stride", "O_exp")
        assert abs(o - s) < 0.1, "GREEN#6: floor -> oracle ~ struct at L=%d (%.3f vs %.3f)" % (Llo, o, s)

    pairs.append(_pair("R6_floor_suppresses_ceiling", red6, green6))

    ok = all(p["ok"] for p in pairs)
    return {
        "pairs": pairs,
        "n_pairs": len(pairs),
        "n_ok": sum(1 for p in pairs if p["ok"]),
        "all_ok": bool(ok),
        "controls": {
            "uniform_ceiling_O_exp": uni_ceiling,
            "overdispersed_ceiling_O_exp": disp_ceiling,
        },
    }


if __name__ == "__main__":
    # standalone smoke: compute a tiny table then run proofs
    cfg = M.DEFAULT_CFG
    res = {}
    for L in (10 ** 2, 10 ** 3, 10 ** 5):
        res[L] = M.mc_objectives(L, cfg, list(range(6)), online=True)
    out = run_redgreen(res, cfg)
    print("all_ok=%s n_ok=%d/%d" % (out["all_ok"], out["n_ok"], out["n_pairs"]))
    for p in out["pairs"]:
        print("  %-45s red=%s green=%s ok=%s" % (p["name"], p["red_raised"], p["green_passed"], p["ok"]))
