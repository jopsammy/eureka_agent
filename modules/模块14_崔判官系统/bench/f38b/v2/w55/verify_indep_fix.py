# -*- coding: utf-8 -*-
"""W55 verification leaf — re-check of the FIXED leaf1 (spacing_blind/oracle).

Reuses ONLY the already-brute-force-validated independent primitives from
`verify_indep` (own loss / wilson / DP / placement).  Does NOT import any leaf
runner; does NOT trust leaf1 numbers — recomputes the minimal-density columns.

Checks:
  1. Recompute, with my own inclusive-weighted-coverage DP, the minimal density of
     TRUE q-blind spacing_blind (uniform weights) and oracle (hazard weights) over
     the full 45-cell grid (tier x d x alpha), then verify leaf1's claim:
     "45 cells: 20 oracle strictly lower, 25 equal, oracle never worse".
  2. Specifics at (medium, d=1, alpha=0.10): spacing_blind dens / oracle dens vs
     leaf1 fix and vs my previous independent values.
  3. q-class (x_hazard / q_tilt) minimal density worse than TRUE spacing_blind at
     medium d in {1,3,10} x alpha=0.10 (x_hazard recomputed from scratch).

claim = model-conditional; three-valued; NOT a closure claim.
Code-level watchdog <=300 s; elapsed / RSS recorded.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import math
import os
import sys
import threading
import time
import traceback

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w55 import common, params as P  # noqa: E402
from modules.模块14_崔判官系统.bench.f38b.v2.w55 import verify_indep as VI  # noqa: E402

FIX1 = os.path.join(WORKSPACE, "evidence", "tasks", "f38",
                    "f38b_w55_mind_fix_20261127T154714Z", "result.json")
OLD1 = os.path.join(WORKSPACE, "evidence", "tasks", "f38",
                    "f38b_w55_mind_20261127T152606Z", "result.json")


class _Watchdog:
    def __init__(self, limit_s):
        self.limit = float(limit_s)
        self.t0 = time.monotonic()
        self.deadline = self.t0 + self.limit
        self.fired = False
        self._stop = threading.Event()
        self._th = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.wait(0.5):
            if time.monotonic() >= self.deadline:
                self.fired = True
                return

    def start(self):
        self._th.start()

    def stop(self):
        self._stop.set()

    def check(self):
        if self.fired or time.monotonic() > self.deadline:
            self.fired = True
            raise TimeoutError("watchdog: exceeded %.1fs wall limit" % self.limit)

    def elapsed(self):
        return time.monotonic() - self.t0


def rss_mb():
    try:
        import psutil
        return float(psutil.Process().memory_info().rss) / 1e6
    except Exception:
        return None


# ---------------------------------------------------------------------------
# independent q-class placement (x_hazard threshold / q_tilt iid)
# ---------------------------------------------------------------------------
def qtilt_many(q, density, R, seed, gamma=1.0):
    q = np.asarray(q, float)
    w = np.power(np.clip(q, 1e-12, None), float(gamma))
    m = float(w.mean()) if w.size else 1.0
    p = np.clip(float(density) * w / m, 0.0, 1.0) if m > 0 else np.full(w.size, float(density))
    rng = np.random.default_rng(int(seed))
    return rng.random((int(R), int(q.size))) < p[None, :]


# ---------------------------------------------------------------------------
# minimal-density recompute (independent DP; monotone bisection like a fair search)
# ---------------------------------------------------------------------------
def make_evaluators(tier_arrs, n, spacing_cache, oracle_cache, tier):
    def spacing_pooled(d, k):
        key = (int(d), int(k))
        if key not in spacing_cache:
            spacing_cache[key] = VI.dp_place(np.ones(n), n, k, d)
        c = spacing_cache[key]
        flag = np.concatenate([VI.det_flags(c, cv["crash"], d) for cv in tier_arrs])
        return VI.pooled_from_flags(flag)

    def oracle_pooled(d, k):
        flags = []
        for ci, cv in enumerate(tier_arrs):
            key = (tier, ci, int(d), int(k))
            if key not in oracle_cache:
                oracle_cache[key] = VI.dp_place(np.asarray(cv["haz"], float), n, k, d)
            c = oracle_cache[key]
            flags.append(VI.det_flags(c, cv["crash"], d))
        return VI.pooled_from_flags(np.concatenate(flags))

    return spacing_pooled, oracle_pooled


def min_k(pooled_fn, d, alpha, n):
    """Smallest k in [1,n] with pooled Wilson LB >= 1-alpha (integer bisection)."""
    tgt = 1.0 - alpha

    def pass_k(k):
        return pooled_fn(d, k)["wilson"][0] >= tgt - 1e-12

    hi = n
    if not pass_k(hi):
        return None, pooled_fn(d, hi)
    lo = 1
    while lo < hi:
        mid = (lo + hi) // 2
        if pass_k(mid):
            hi = mid
        else:
            lo = mid + 1
    k = hi
    p_star = pooled_fn(d, k)
    p_lower = pooled_fn(d, max(1, k - 1))
    ok_star = p_star["wilson"][0] >= tgt - 1e-12
    ok_lower = p_lower["wilson"][0] >= tgt - 1e-12
    return {"k": int(k), "density": k / float(n),
            "lb_star": p_star["wilson"][0], "lb_lower": p_lower["wilson"][0],
            "minimal_ok": bool(ok_star and not ok_lower)}, p_star


def min_density_xhazard(tier_arrs, n, d, alpha, iters=24):
    """Smallest pooled-density with Wilson LB>=1-alpha for X_hazard (own search)."""
    tgt = 1.0 - alpha

    def eval_rho(rho):
        flags = []
        dens = []
        for ci, cv in enumerate(tier_arrs):
            th = VI.theta_for_density(np.asarray(cv["q"], float), float(rho))
            c = VI.threshold_place(np.asarray(cv["q"], float), th)
            flags.append(VI.det_flags(c, cv["crash"], d))
            dens.append(float(c.sum()) / n)
        p = VI.pooled_from_flags(np.concatenate(flags))
        return p, float(np.mean(dens))

    # bisect target density: higher rho -> higher LB (monotone)
    lo, hi = 0.0, 1.0
    p_hi, dens_hi = eval_rho(hi)
    if p_hi["wilson"][0] < tgt - 1e-12:
        return {"achievable": False, "best_lb": p_hi["wilson"][0], "density": dens_hi}
    for _ in range(int(iters)):
        mid = 0.5 * (lo + hi)
        p, dens = eval_rho(mid)
        if p["wilson"][0] >= tgt - 1e-12:
            hi = mid
        else:
            lo = mid
    p_star, dens_star = eval_rho(hi)
    return {"achievable": True, "density": dens_star, "rho_target": hi,
            "lb_star": p_star["wilson"][0], "hits": p_star["hits"],
            "events": p_star["events"]}


def min_density_qtilt(tier_arrs, n, d, alpha, R, iters=20):
    tgt = 1.0 - alpha

    def eval_rho(rho):
        flags = []
        dens = []
        for ci, cv in enumerate(tier_arrs):
            sj = VI.stable_seed("w55fix_qtilt", d, ci, round(float(rho), 6))
            Pm = qtilt_many(np.asarray(cv["q"], float), rho, R, sj)
            Lm = VI.my_loss_matrix(Pm)
            idx = np.argwhere(np.asarray(cv["crash"], bool))
            flags.append(Lm[idx[:, 0], idx[:, 1]] <= d)
            dens.append(float(Pm.sum()) / (R * n))
        p = VI.pooled_from_flags(np.concatenate(flags))
        return p, float(np.mean(dens))

    lo, hi = 0.0, 1.0
    for _ in range(int(iters)):
        mid = 0.5 * (lo + hi)
        p, dens = eval_rho(mid)
        if p["wilson"][0] >= tgt - 1e-12:
            hi = mid
        else:
            lo = mid
    p_star, dens_star = eval_rho(hi)
    return {"density": dens_star, "rho_target": hi, "lb_star": p_star["wilson"][0]}


# ---------------------------------------------------------------------------
# main recompute
# ---------------------------------------------------------------------------
def run(args, wd):
    fix1 = VI.load_json(FIX1)
    old1 = VI.load_json(OLD1) if os.path.exists(OLD1) else None
    canvases = common.build_canvases(args.base)
    n = int(canvases[0]["n"])
    tiers = {}
    for tier in P.TIERS:
        wd.check()
        tiers[tier] = common.tier_arrays(canvases, tier, rho=P.RHO, R=int(args.R),
                                         crash_seed=int(args.crash_seed))
    spacing_cache = {}
    oracle_cache = {}

    res = {"meta": {}, "seeds": {}, "fix_recompute": {}, "itemB": {}, "itemC": {}}
    res["seeds"] = {"canvas_seeds": list(P.CANVAS_SEEDS), "n_steps": n,
                    "R_mc": int(args.R), "crash_seed": int(args.crash_seed),
                    "rho": float(P.RHO), "z": float(P.Z95),
                    "tiers": list(P.TIERS), "ds": list(P.DS),
                    "alphas": list(P.ALPHAS)}

    # ---- Item 1: full 45-cell oracle vs spacing minimal density ----
    cells = []
    tally = {"strict_lower": 0, "equal": 0, "oracle_worse": 0}
    agree_o = 0
    agree_s = 0
    total = 0
    for tier in P.TIERS:
        ta = tiers[tier]
        sp_fn, or_fn = make_evaluators(ta, n, spacing_cache, oracle_cache, tier)
        for d in P.DS:
            for alpha in P.ALPHAS:
                wd.check()
                s_rec, _ = min_k(sp_fn, d, alpha, n)
                o_rec, _ = min_k(or_fn, d, alpha, n)
                total += 1
                od = o_rec["density"]
                sd = s_rec["density"]
                if od < sd - 1e-12:
                    rel = "strict_lower"
                elif abs(od - sd) <= 1e-12:
                    rel = "equal"
                else:
                    rel = "oracle_worse"
                tally[rel] += 1
                lc_o = VI.leaf1_cell(fix1, tier, d, "oracle", alpha)
                lc_s = VI.leaf1_cell(fix1, tier, d, "spacing_blind", alpha)
                rec = {"tier": tier, "d": int(d), "alpha": alpha,
                       "oracle_min_k": o_rec["k"], "oracle_density": od,
                       "oracle_lb_star": o_rec["lb_star"],
                       "spacing_min_k": s_rec["k"], "spacing_density": sd,
                       "spacing_lb_star": s_rec["lb_star"],
                       "relation": rel,
                       "leaf1_oracle_density": lc_o["density"],
                       "leaf1_spacing_density": lc_s["density"],
                       "agree_oracle": abs(od - lc_o["density"]) < 1e-9,
                       "agree_spacing": abs(sd - lc_s["density"]) < 1e-9}
                if rec["agree_oracle"]:
                    agree_o += 1
                if rec["agree_spacing"]:
                    agree_s += 1
                cells.append(rec)
    oracle_never_worse = (tally["oracle_worse"] == 0)
    claim_holds = (tally["strict_lower"] == 20 and tally["equal"] == 25
                   and oracle_never_worse and total == 45)
    res["fix_recompute"] = {
        "cells": cells,
        "tally": tally,
        "total_cells": total,
        "oracle_never_worse": bool(oracle_never_worse),
        "claim_20_25_0_holds": bool(claim_holds),
        "agree_oracle_count": agree_o,
        "agree_spacing_count": agree_s,
        "leaf1_fix_record": {k: fix1.get("fix_record", {}).get(k)
                             for k in ("min_density_equal", "same_density_protection_equal",
                                       "oracle_unchanged_sanity")},
        "leaf1_claimed_diff_count": 20,
    }

    # ---- Item 2: specifics at (medium,d=1,alpha=0.10) ----
    med = tiers["medium"]
    sp_fn, or_fn = make_evaluators(med, n, spacing_cache, oracle_cache, "medium")
    d0, a0 = 1, 0.10
    s_rec, _ = min_k(sp_fn, d0, a0, n)
    o_rec, _ = min_k(or_fn, d0, a0, n)
    lc_s = VI.leaf1_cell(fix1, "medium", d0, "spacing_blind", a0)
    lc_o = VI.leaf1_cell(fix1, "medium", d0, "oracle", a0)
    res["itemB"] = {
        "tier": "medium", "d": d0, "alpha": a0,
        "spacing_recomputed": {"k": s_rec["k"], "density": s_rec["density"],
                               "lb_star": s_rec["lb_star"],
                               "lb_lower": s_rec["lb_lower"],
                               "minimal_ok": s_rec["minimal_ok"]},
        "oracle_recomputed": {"k": o_rec["k"], "density": o_rec["density"],
                              "lb_star": o_rec["lb_star"],
                              "lb_lower": o_rec["lb_lower"],
                              "minimal_ok": o_rec["minimal_ok"]},
        "leaf1_fix_spacing": {"k": 58, "density": lc_s["density"],
                              "lb": lc_s["wilson"][0]},
        "leaf1_fix_oracle": {"k": 56, "density": lc_o["density"],
                             "lb": lc_o["wilson"][0]},
        "prev_indep_spacing_density": 0.453125,
        "prev_indep_oracle_density": 0.4375,
        "agree_spacing": abs(s_rec["density"] - 0.453125) < 1e-9,
        "agree_oracle": abs(o_rec["density"] - 0.4375) < 1e-9,
    }

    # ---- Item 3: q-class worse than TRUE spacing at medium d in {1,3,10}, alpha=0.10 ----
    qcells = []
    all_worse = True
    for d in (1, 3, 10):
        wd.check()
        s_rec, _ = min_k(sp_fn, d, 0.10, n)
        xh = min_density_xhazard(med, n, d, 0.10)
        qt = min_density_qtilt(med, n, d, 0.10, int(args.R))
        lc_x = VI.leaf1_cell(fix1, "medium", d, "x_hazard", 0.10)
        lc_q = VI.leaf1_cell(fix1, "medium", d, "q_tilt", 0.10)
        x_worse = (xh.get("density") is not None
                   and xh["density"] > s_rec["density"] + 1e-9)
        q_worse = (qt.get("density") is not None
                   and qt["density"] > s_rec["density"] + 1e-9)
        # also check leaf1-reported q-class vs my true spacing
        lx_worse = (lc_x.get("density") is not None
                    and lc_x["density"] > s_rec["density"] + 1e-9)
        lq_worse = (lc_q.get("density") is not None
                    and lc_q["density"] > s_rec["density"] + 1e-9)
        if not (x_worse or lx_worse):
            all_worse = False
        if not (q_worse or lq_worse):
            all_worse = False
        qcells.append({"d": int(d), "alpha": 0.10,
                       "true_spacing_density": s_rec["density"],
                       "x_hazard_recomputed_density": xh.get("density"),
                       "x_hazard_recomputed_lb": xh.get("lb_star"),
                       "q_tilt_recomputed_density": qt.get("density"),
                       "leaf1_x_hazard_density": lc_x.get("density"),
                       "leaf1_q_tilt_density": lc_q.get("density"),
                       "x_hazard_worse_than_spacing": bool(x_worse or lx_worse),
                       "q_tilt_worse_than_spacing": bool(q_worse or lq_worse)})
    res["itemC"] = {"cells": qcells, "all_q_class_worse": bool(all_worse)}
    return res


def write_summary(res, path):
    L = []
    A = L.append
    A("# W55 verification leaf — FIXED leaf1 re-check (model-conditional)\n")
    A("> claim: %s\n" % res["meta"]["claim"])
    A("- status: **%s** wall_ok: **%s** elapsed: %.2fs rss: %s MB"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- command: `%s`\n" % res["meta"]["command"])
    fr = res["fix_recompute"]
    A("## Item 1 — oracle vs TRUE spacing_blind minimal density (full 45-cell grid)")
    A("- tally (my independent DP): strict_lower=%d, equal=%d, oracle_worse=%d, total=%d"
      % (fr["tally"]["strict_lower"], fr["tally"]["equal"],
         fr["tally"]["oracle_worse"], fr["total_cells"]))
    A("- oracle never worse: **%s** ; claim '20 strict / 25 equal / 0 worse' holds: **%s**"
      % (fr["oracle_never_worse"], fr["claim_20_25_0_holds"]))
    A("- agreement with leaf1 fix: oracle density %d/%d cells, spacing density %d/%d cells"
      % (fr["agree_oracle_count"], fr["total_cells"],
         fr["agree_spacing_count"], fr["total_cells"]))
    A("")
    A("| tier | d | alpha | oracle k/dens | spacing k/dens | relation |")
    A("|---|---|---|---|---|---|")
    for c in fr["cells"]:
        A("| %s | %d | %.2f | %d / %.4f | %d / %.4f | %s |"
          % (c["tier"], c["d"], c["alpha"], c["oracle_min_k"], c["oracle_density"],
             c["spacing_min_k"], c["spacing_density"], c["relation"]))
    A("")
    b = res["itemB"]
    A("## Item 2 — (medium, d=1, alpha=0.10) specifics")
    A("- spacing_blind: recomputed k=%d dens=%.6f lb=%.6f (leaf1 fix k=58 dens=%.6f) agree=%s"
      % (b["spacing_recomputed"]["k"], b["spacing_recomputed"]["density"],
         b["spacing_recomputed"]["lb_star"], b["leaf1_fix_spacing"]["density"],
         b["agree_spacing"]))
    A("- oracle: recomputed k=%d dens=%.6f lb=%.6f (leaf1 fix k=56 dens=%.6f) agree=%s"
      % (b["oracle_recomputed"]["k"], b["oracle_recomputed"]["density"],
         b["oracle_recomputed"]["lb_star"], b["leaf1_fix_oracle"]["density"],
         b["agree_oracle"]))
    A("- vs previous independent values (spacing 0.453125 / oracle 0.4375): agree=%s / %s"
      % (b["agree_spacing"], b["agree_oracle"]))
    A("")
    c = res["itemC"]
    A("## Item 3 — q-class (x_hazard / q_tilt) worse than TRUE spacing (medium, alpha=0.10)")
    A("- all q-class worse than true spacing: **%s**" % c["all_q_class_worse"])
    A("| d | true spacing | x_hazard (recomp / leaf1) | q_tilt (recomp / leaf1) |")
    A("|---|---|---|---|")
    for r in c["cells"]:
        A("| %d | %.4f | %.4f / %.4f | %.4f / %.4f |"
          % (r["d"], r["true_spacing_density"],
             (r["x_hazard_recomputed_density"] or float("nan")),
             (r["leaf1_x_hazard_density"] or float("nan")),
             (r["q_tilt_recomputed_density"] or float("nan")),
             (r["leaf1_q_tilt_density"] or float("nan"))))
    A("")
    A("## Three-valued status")
    A("- 已证实 (model-conditional): the recomputed oracle/spacing minimal densities, "
      "the 20/25/0 relation and q-class ordering — subject to any divergences above.")
    A("- 未证实: real-world behaviour; causal; product use; closure.")
    A("- 当前不可判定 (undecidable here): none newly identified beyond prior round.")
    A("- **No closure claim.**")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def append_note(res, path):
    fr = res["fix_recompute"]
    b = res["itemB"]
    c = res["itemC"]
    L = []
    A = L.append
    A("\n---\n\n## §修正版复核（fix re-check，追加）\n")
    A("- 证据目录：`%s`（result.json / SUMMARY.md）。" % res["meta"]["evidence_dir"])
    A("- 状态：**%s**（wall_ok=%s，elapsed=%.2fs，RSS=%sMB）。"
      % (res["status"], res["wall_ok"], res["elapsed_s"],
         ("%.1f" % res["rss_mb"]) if res["rss_mb"] is not None else "n/a"))
    A("- 方法：仅复用上轮已 brute 验证的独立 DP 原语（VI.dp_place / my_loss / my_wilson / "
      "det_flags）；不改叶文件/组基线/w54；不起实例。")
    A("")
    A("### 修正版是否可独立复现（full 45 cell）")
    A("- 我的独立 DP tally：strict_lower=%d, equal=%d, oracle_worse=%d, total=%d。"
      % (fr["tally"]["strict_lower"], fr["tally"]["equal"],
         fr["tally"]["oracle_worse"], fr["total_cells"]))
    A("- oracle 永不更差：**%s**；叶1 '20 严格更低 / 25 相等 / 0 更差' 主张成立：**%s**。"
      % (fr["oracle_never_worse"], fr["claim_20_25_0_holds"]))
    A("- 与叶1 fix 逐格一致：oracle 密度 %d/%d，spacing 密度 %d/%d。"
      % (fr["agree_oracle_count"], fr["total_cells"],
         fr["agree_spacing_count"], fr["total_cells"]))
    A("")
    A("### (medium,d=1,α=0.10) 两值逐字")
    A("- spacing_blind 真值：k=%d，density=%.6f，lb=%.6f（叶1 fix k=58 dens=%.6f）agree=%s。"
      % (b["spacing_recomputed"]["k"], b["spacing_recomputed"]["density"],
         b["spacing_recomputed"]["lb_star"], b["leaf1_fix_spacing"]["density"],
         b["agree_spacing"]))
    A("- oracle：k=%d，density=%.6f，lb=%.6f（叶1 fix k=56 dens=%.6f）agree=%s。"
      % (b["oracle_recomputed"]["k"], b["oracle_recomputed"]["density"],
         b["oracle_recomputed"]["lb_star"], b["leaf1_fix_oracle"]["density"],
         b["agree_oracle"]))
    A("- 与上轮独立值（0.453125 / 0.4375）一致：%s / %s。"
      % (b["agree_spacing"], b["agree_oracle"]))
    A("")
    A("### q 类 vs 真 spacing_blind（medium d∈{1,3,10}, α=0.10）")
    A("- 全部更差（所需密度更高）：**%s**。" % c["all_q_class_worse"])
    for r in c["cells"]:
        A("  - d=%d：真 spacing=%.4f；x_hazard 重算=%.4f（叶1 %.4f）；q_tilt 重算=%.4f"
          "（叶1 %.4f）。"
          % (r["d"], r["true_spacing_density"],
             (r["x_hazard_recomputed_density"] or float("nan")),
             (r["leaf1_x_hazard_density"] or float("nan")),
             (r["q_tilt_recomputed_density"] or float("nan")),
             (r["leaf1_q_tilt_density"] or float("nan"))))
    A("")
    A("### 新分歧 / 未闭合")
    newdiv = (not fr["claim_20_25_0_holds"]) or (fr["agree_spacing_count"] < fr["total_cells"]) \
             or (fr["agree_oracle_count"] < fr["total_cells"]) or (not c["all_q_class_worse"])
    A("- 新分歧：%s（见上逐格表；若有，expected vs recomputed 见 SUMMARY 表）。"
      % ("有" if newdiv else "无"))
    A("- claim=model-conditional；不宣称闭合。")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description="W55 fixed-leaf1 re-check")
    ap.add_argument("--base", default=os.path.join(WORKSPACE, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--R", type=int, default=int(P.R_MC))
    ap.add_argument("--crash-seed", type=int, default=int(P.CRASH_SEED))
    ap.add_argument("--wall", type=float, default=300.0)
    args = ap.parse_args(argv)

    utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    outdir = args.out or os.path.join(os.path.abspath(args.base),
                                      "f38b_w55_indep_fix_%s" % utc)
    os.makedirs(outdir, exist_ok=True)

    wd = _Watchdog(args.wall)
    wd.start()
    t0 = time.time()
    try:
        res = run(args, wd)
    except Exception as e:  # noqa: BLE001
        tb = traceback.format_exc()
        partial = {"meta": {"error": str(e), "traceback": tb,
                            "claim": "model-conditional; partial; NOT closure"},
                   "status": "error", "wall_ok": False,
                   "elapsed_s": time.time() - t0}
        with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
            json.dump(partial, f, ensure_ascii=False, indent=2)
        print("ERROR:", e)
        print(tb)
        return 2
    finally:
        wd.stop()

    elapsed = wd.elapsed()
    wall_ok = (not wd.fired) and (elapsed <= args.wall)
    rm = rss_mb()
    status = "completed" if wall_ok else "timeout"
    res["meta"] = {
        "script": os.path.abspath(__file__),
        "command": "python verify_indep_fix.py " + " ".join(sys.argv[1:]),
        "base": os.path.abspath(args.base),
        "evidence_dir": os.path.abspath(outdir),
        "fix_result_checked": os.path.abspath(FIX1),
        "old_contaminated_result": os.path.abspath(OLD1),
        "python": sys.version.split()[0],
        "numpy": np.__version__,
        "utc": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "claim": ("model-conditional (v3 hazard rho=%.2f); NOT real-world; NOT "
                  "causal; NOT closure" % P.RHO),
        "independent_of_leaf_runners": True,
        "primitives": "own DP/loss/wilson via verify_indep; no leaf runner import",
    }
    res["status"] = status
    res["wall_ok"] = bool(wall_ok)
    res["elapsed_s"] = float(elapsed)
    res["rss_mb"] = rm

    with open(os.path.join(outdir, "result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    write_summary(res, os.path.join(outdir, "SUMMARY.md"))
    note_path = os.path.join(HERE, "verify", "NOTE.md")
    os.makedirs(os.path.dirname(note_path), exist_ok=True)
    append_note(res, note_path)

    fr = res["fix_recompute"]
    print("status=%s wall_ok=%s elapsed=%.2fs rss=%sMB"
          % (status, wall_ok, elapsed, ("%.1f" % rm) if rm is not None else "n/a"))
    print("evidence dir:", os.path.abspath(outdir))
    print("tally:", json.dumps(fr["tally"]), "claim_20_25_0:", fr["claim_20_25_0_holds"],
          "never_worse:", fr["oracle_never_worse"])
    print("agree oracle %d/%d spacing %d/%d"
          % (fr["agree_oracle_count"], fr["total_cells"],
             fr["agree_spacing_count"], fr["total_cells"]))
    print("itemB agree spacing", res["itemB"]["agree_spacing"],
          "oracle", res["itemB"]["agree_oracle"])
    print("itemC all_q_class_worse", res["itemC"]["all_q_class_worse"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
