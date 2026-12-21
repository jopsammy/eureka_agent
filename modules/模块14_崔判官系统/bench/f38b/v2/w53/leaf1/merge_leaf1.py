# -*- coding: utf-8 -*-
"""W53 leaf1 (INDEPENDENT) — merge four per-tier w53_leaf1_results.json.

This is the leaf1 aggregator: it only *reads* the per-tier result files produced
by ``run_leaf1.py`` (never re-runs / never changes instrument semantics) and
emits a single ``leaf1_aggregate.json`` + ``SUMMARY.md`` covering:

* rho=0 table over n in {19,100,400,1600} x arm in {bytes,graded}:
  Delta_clean(mean) / bootstrap95 / null_p95 / null_p99 / detect_count / reps;
* MDE curve = null_p95(n) per arm;
* rho in {0,0.5,1} sweep at n=1600 (Delta_clean vs null);
* red-first (within-session hazard permutation, n=1600): true Delta_clean vs
  perm_mean / perm_p95 and ``all_ok`` ("effect vanishes after permutation");
* frozen decision rule at n=1600 per arm (noise / real / undecidable) **plus**
  the mandatory honest ``middle_state`` registration when the effect crosses
  the null band but stays below the +3pp practical threshold
  (GROUP_CONTRACT.md §2: "能压过 null 但 < +3pp" must NOT be force-fitted into
  either pseudo-branch).

claim cap: model-conditional (v3 declared latent-risk crash model).  No
real-world / product / causal / closed claim.
"""

from __future__ import annotations

import argparse
import glob
import json
import os

ARMS = ("bytes", "graded")
RHOS = (0.0, 0.5, 1.0)
GOAL_PP = 3.0
RESULTS_NAME = "w53_leaf1_results.json"


# ---------------------------------------------------------------------------
# io helpers
# ---------------------------------------------------------------------------
def _r(x, nd=4):
    if x is None:
        return None
    try:
        return round(float(x), nd)
    except (TypeError, ValueError):
        return x


def _load_inputs(base, explicit):
    paths = []
    if explicit:
        paths = [os.path.abspath(p) for p in explicit]
    else:
        paths = sorted(glob.glob(os.path.join(base, "**", RESULTS_NAME), recursive=True))
    if not paths:
        raise SystemExit("no %s found under %r" % (RESULTS_NAME, base))
    reps = []
    for p in paths:
        with open(p, "r", encoding="utf-8") as fh:
            r = json.load(fh)
        r["_path"] = os.path.abspath(p)
        r["_dir"] = os.path.dirname(os.path.abspath(p))
        reps.append(r)
    return reps


def _tier_command(seeds):
    return ("python run_leaf1.py --ns %s --canvas-seeds %s --crash-seeds %s "
            "--null %s --boot %s --out <out>" % (
                ",".join(str(x) for x in (seeds.get("ns") or [])),
                ",".join(str(x) for x in (seeds.get("canvas_seeds") or [])),
                seeds.get("n_crash_seeds"), seeds.get("n_null"), seeds.get("n_boot")))


# ---------------------------------------------------------------------------
# frozen decision rule (+ honest middle state)
# ---------------------------------------------------------------------------
def judge(delta_pp, p95_pp, p99_pp, goal_pp=GOAL_PP):
    above_p95 = bool(delta_pp > p95_pp)
    above_p99 = bool(delta_pp > p99_pp)
    if delta_pp <= p95_pp:
        branch = "noise_close_q_line"
        middle = False
    elif (delta_pp >= goal_pp) and above_p99:
        branch = "real_effect"
        middle = False
    elif (delta_pp < goal_pp) and above_p95:
        branch = "middle_true_small_below_%gpp" % goal_pp
        middle = True
    else:
        branch = "undecidable_needs_n"
        middle = False
    return {
        "branch": branch,
        "middle_state": bool(middle),
        "above_null_p95": above_p95,
        "above_null_p99": above_p99,
        "above_goal_pp": bool(delta_pp >= goal_pp),
        "required_extra_pp_to_reach_%g" % goal_pp: _r(max(0.0, goal_pp - delta_pp), 4),
    }


# ---------------------------------------------------------------------------
# build aggregate
# ---------------------------------------------------------------------------
def build(reps, base):
    cells = {}
    tiers = {}
    for r in reps:
        sf = r.get("seeds_fixed") or {}
        ns = sf.get("ns") or []
        for k, c in (r.get("cells") or {}).items():
            key = (int(c["n_points"]), float(c["rho"]), str(c["arm"]))
            cells[key] = c
        ic = r.get("instrument_check") or {}
        for n in ns:
            tiers[int(n)] = {
                "n": int(n),
                "status": r.get("status"),
                "elapsed_s": r.get("elapsed_s"),
                "wall_ok": r.get("wall_ok"),
                "max_rss_mb": r.get("max_rss_mb"),
                "instrument_ok": ic.get("ok"),
                "instrument_delta_clean_pp": ic.get("delta_clean_pp"),
                "instrument_ref_w51": ic.get("ref_w51"),
                "instrument_n_points": ic.get("n_points"),
                "instrument_n_events": ic.get("n_events"),
                "canvas_seeds": sf.get("canvas_seeds"),
                "n_crash_seeds": sf.get("n_crash_seeds"),
                "n_null": sf.get("n_null"),
                "n_boot": sf.get("n_boot"),
                "tier": sf.get("tier"), "k": sf.get("k"), "d": sf.get("d"),
                "command": _tier_command(sf),
                "results_path": r.get("_path"),
            }
        # attach red-control from whichever result carries it (n=1600)
        if r.get("red_control"):
            tiers.setdefault("_red_control", {})["red_control"] = r["red_control"]
            tiers["_red_control"]["_from"] = r.get("_path")

    ns_sorted = sorted(n for n in tiers if isinstance(n, int))

    # ---- main rho=0 table ----
    main_rows = []
    for n in ns_sorted:
        for arm in ARMS:
            c = cells.get((n, 0.0, arm))
            if not c:
                continue
            main_rows.append({
                "n": n, "arm": arm, "rho": 0.0,
                "delta_clean_mean_pp": c["delta_clean_mean_pp"],
                "delta_clean_sd_pp": c.get("delta_clean_sd_pp"),
                "bootstrap_ci95_mean_pp": c.get("bootstrap_ci95_mean_pp"),
                "null_mean_mean_pp": c.get("null_mean_mean_pp"),
                "null_p95_mean_pp": c["null_p95_mean_pp"],
                "null_p99_mean_pp": c["null_p99_mean_pp"],
                "detect_count": c.get("detect_count"),
                "n_canvas_reps": c.get("n_canvas_reps"),
                "detect_frac": c.get("detect_frac"),
                "delta_clean_per_canvas_pp": c.get("delta_clean_per_canvas_pp"),
            })

    # ---- MDE curve (null_p95 per n) ----
    mde = {}
    for arm in ARMS:
        curve = []
        for n in ns_sorted:
            c = cells.get((n, 0.0, arm))
            if not c:
                continue
            curve.append({"n": n, "null_p95_pp": c["null_p95_mean_pp"],
                          "null_p99_pp": c["null_p99_mean_pp"]})
        mde[arm] = curve

    # ---- rho sweep at max n ----
    n_max = max(ns_sorted) if ns_sorted else None
    rho_rows = []
    if n_max is not None:
        for rho in RHOS:
            for arm in ARMS:
                c = cells.get((n_max, rho, arm))
                if not c:
                    continue
                rho_rows.append({
                    "n": n_max, "rho": rho, "arm": arm,
                    "delta_clean_mean_pp": c["delta_clean_mean_pp"],
                    "null_p95_mean_pp": c["null_p95_mean_pp"],
                    "null_p99_mean_pp": c["null_p99_mean_pp"],
                    "detect_count": c.get("detect_count"),
                    "n_canvas_reps": c.get("n_canvas_reps"),
                })

    # ---- red-first at max n ----
    red_src = (tiers.get("_red_control") or {}).get("red_control") or {}
    red = {}
    for arm in ARMS:
        rc = red_src.get(arm)
        if not rc:
            red[arm] = None
            continue
        per = rc.get("per_canvas") or []
        perm_means = [x["perm_mean_pp"] for x in per]
        perm_p95s = [x["perm_p95_pp"] for x in per]
        true_dcl = [x["delta_clean_pp"] for x in per]
        red[arm] = {
            "all_ok": bool(rc.get("all_ok")),
            "effect_vanishes_after_permutation": bool(rc.get("all_ok")),
            "n_perm_per_canvas": per[0]["n_perm"] if per else None,
            "perm_mean_pp_range": [_r(min(perm_means), 4), _r(max(perm_means), 4)] if perm_means else None,
            "perm_p95_max_pp": _r(max(perm_p95s), 4) if perm_p95s else None,
            "perm_max_max_pp": _r(max((x["perm_max_pp"] for x in per), default=None), 4),
            "true_delta_clean_mean_pp": _r(sum(true_dcl) / len(true_dcl), 4) if true_dcl else None,
            "per_canvas": per,
        }

    # ---- frozen-rule verdict at max n (rho=0) ----
    verdict = {}
    if n_max is not None:
        for arm in ARMS:
            c = cells.get((n_max, 0.0, arm))
            if not c:
                continue
            j = judge(c["delta_clean_mean_pp"], c["null_p95_mean_pp"], c["null_p99_mean_pp"])
            v = {
                "n": n_max, "arm": arm,
                "delta_clean_pp": c["delta_clean_mean_pp"],
                "null_p95_pp": c["null_p95_mean_pp"],
                "null_p99_pp": c["null_p99_mean_pp"],
                "detect_count": c.get("detect_count"),
                "n_canvas_reps": c.get("n_canvas_reps"),
            }
            v.update(j)
            if j["middle_state"]:
                v["middle_state_label"] = (
                    "真但小：越过 null 带（>p95%s）但 < +3pp 实用阈；不得压成 noise/real"
                    % ("，且 >p99" if j["above_null_p99"] else "，未过 p99"))
            verdict[arm] = v

    tiers.pop("_red_control", None)

    return {
        "experiment": "W53 leaf1 INDEPENDENT — canvas scaling, Delta_clean vs random-weight null (v3)",
        "role": "leaf1 画布放大 · 独立复现（新鲜独立 canvas 种子 11,12,13；n=1600 用 11,12）",
        "claim_cap": ("model-conditional (v3 declared latent-risk crash model); "
                      "no real-world / product / causal claim; not closed"),
        "base": base,
        "inputs": [r.get("_path") for r in reps],
        "recall": {"G0": "G0-zero-mask-meta-discipline-ritual (leaf)",
                   "M4": "M4-ringofamphoreus (single-branch write surface)",
                   "TSL": "cross-branch-coordination (shared surface read-only; no instance)"},
        "tiers": {str(k): v for k, v in tiers.items()},
        "main_table_rho0": main_rows,
        "mde_curve_null_p95": mde,
        "rho_sweep_n_max": rho_rows,
        "red_first_n_max": {"n": n_max, "arms": red},
        "frozen_rule_verdict_n_max": {"n": n_max, "goal_pp": GOAL_PP, "arms": verdict},
    }


# ---------------------------------------------------------------------------
# markdown
# ---------------------------------------------------------------------------
def _fmt_ci(ci):
    if not ci:
        return "n/a"
    return "[%+.2f,%+.2f]" % (ci[0], ci[1])


def to_markdown(agg):
    L = []
    L.append("# W53 leaf1 · 画布放大（独立复现）— merge summary")
    L.append("")
    L.append("claim cap: %s" % agg["claim_cap"])
    L.append("")
    L.append("种子：canvas 11,12,13（n=1600 用 11,12）；对照组 group lead 用 1,2,3。"
             "本文件由 `merge_leaf1.py` 只读四份 `w53_leaf1_results.json` 生成。")
    L.append("")

    # tier meta
    L.append("## 每档执行事实（status / elapsed / RSS / instrument）")
    L.append("| n | status | elapsed_s | wall_ok | RSS(MB) | instrument_ok | inst Δclean(bytes/graded) | canvas_seeds | crash_seeds | null / boot |")
    L.append("|---:|---|---:|---|---:|---|---|---|---:|---|")
    for n in sorted(agg["tiers"], key=lambda x: int(x)):
        t = agg["tiers"][n]
        ic = t.get("instrument_delta_clean_pp") or {}
        L.append("| %s | %s | %s | %s | %s | **%s** | %s / %s | %s | %s | %s / %s |" % (
            n, t.get("status"), t.get("elapsed_s"), t.get("wall_ok"), t.get("max_rss_mb"),
            t.get("instrument_ok"), ic.get("bytes"), ic.get("graded"),
            t.get("canvas_seeds"), t.get("n_crash_seeds"), t.get("n_null"), t.get("n_boot")))
    L.append("")

    # main table
    L.append("## 主表：Δclean vs null（rho=0, tier=high, k=1, d=1）")
    L.append("| n | arm | Δclean(mean pp) | boot95 | null_p95 | null_p99 | detect |")
    L.append("|---:|---|---:|---|---:|---:|---:|")
    for row in agg["main_table_rho0"]:
        L.append("| %d | %s | %+.2f | %s | %.2f | %.2f | %d/%d |" % (
            row["n"], row["arm"], row["delta_clean_mean_pp"],
            _fmt_ci(row["bootstrap_ci95_mean_pp"]),
            row["null_p95_mean_pp"], row["null_p99_mean_pp"],
            row["detect_count"], row["n_canvas_reps"]))
    L.append("")

    # MDE curve
    L.append("## MDE 曲线：null_p95(n)（可检测性阈值 = null_p95）")
    L.append("| n | bytes null_p95 | bytes null_p99 | graded null_p95 | graded null_p99 |")
    L.append("|---:|---:|---:|---:|---:|")
    by_n = {}
    for arm in ARMS:
        for pt in agg["mde_curve_null_p95"].get(arm, []):
            by_n.setdefault(pt["n"], {})[arm] = pt
    for n in sorted(by_n):
        row = by_n[n]
        b = row.get("bytes", {})
        g = row.get("graded", {})
        L.append("| %d | %.2f | %.2f | %.2f | %.2f |" % (
            n, b.get("null_p95_pp", float("nan")), b.get("null_p99_pp", float("nan")),
            g.get("null_p95_pp", float("nan")), g.get("null_p99_pp", float("nan"))))
    L.append("")

    # rho sweep
    L.append("## rho 扫描 @ n=%s（rho∈{0,0.5,1} × arm，Δclean vs null）" % agg["rho_sweep_n_max"][0]["n"]
             if agg["rho_sweep_n_max"] else "## rho 扫描 @ n_max")
    L.append("| rho | arm | Δclean | null_p95 | null_p99 | detect |")
    L.append("|---:|---|---:|---:|---:|---:|")
    for row in agg["rho_sweep_n_max"]:
        L.append("| %.2f | %s | %+.2f | %.2f | %.2f | %d/%d |" % (
            row["rho"], row["arm"], row["delta_clean_mean_pp"],
            row["null_p95_mean_pp"], row["null_p99_mean_pp"],
            row["detect_count"], row["n_canvas_reps"]))
    L.append("")

    # red-first
    rf = agg["red_first_n_max"]
    L.append("## 红先证（n=%s 会话内置换 hazard）— 『置换后效应消失？』" % rf["n"])
    for arm in ARMS:
        r = rf["arms"].get(arm)
        if not r:
            L.append("- %s: 无红先证数据" % arm)
            continue
        L.append("- **%s**: true Δclean=%+.2f pp; 置换 perm_mean∈[%+.2f,%+.2f] pp, perm_p95_max=%+.2f pp; "
                 "落在 null 带且 < 半数真效应 → all_ok=**%s**，effect_vanishes_after_permutation=**%s**" % (
                     arm, r["true_delta_clean_mean_pp"] or 0.0,
                     r["perm_mean_pp_range"][0], r["perm_mean_pp_range"][1],
                     r["perm_p95_max_pp"] or 0.0, r["all_ok"],
                     r["effect_vanishes_after_permutation"]))
    L.append("")

    # frozen rule
    fr = agg["frozen_rule_verdict_n_max"]
    L.append("## 冻结规则判决（n=%s, rho=0）— 含『中间态』如实登记" % fr["n"])
    L.append("| arm | Δclean | null_p95 | null_p99 | branch | 中间态 | >p95 | >p99 | 距 +3pp |")
    L.append("|---|---:|---:|---:|---|---|---|---|---:|")
    for arm in ARMS:
        v = fr["arms"].get(arm)
        if not v:
            continue
        L.append("| %s | %+.2f | %.2f | %.2f | **%s** | %s | %s | %s | %+.2f |" % (
            arm, v["delta_clean_pp"], v["null_p95_pp"], v["null_p99_pp"], v["branch"],
            ("**是**（%s）" % v["middle_state_label"]) if v["middle_state"] else "否",
            v["above_null_p95"], v["above_null_p99"],
            v.get("required_extra_pp_to_reach_3", 0.0)))
    L.append("")
    L.append("> 契约 §2：real = Δclean>null_p99 且 ≥+3pp；noise = Δclean≤null_p95；"
             "『能压过 null 但 <+3pp』必须登记为『真但小、越过 null 带、未达 +3pp 实用阈』，"
             "不得硬压进任一伪分支。")
    L.append("")

    L.append("## 诚实边界")
    L.append("- model-conditional（v3 声明式 latent-risk 崩溃模型）；不推真实世界 / 产品 / causal / 闭合。")
    L.append("- 画布 = 真实 S3 模板独立重采样（新 session_id → 新 v3 hash；bytes 从合并经验分布重抽）；"
             "real n=19 在 instrument_check 中作 W51 锚点，不进缩放曲线。")
    L.append("- 三值：[已证实]=脚本直算（本器械内）；[推断]=机理归因；[当前不可判定]=缺数据/越界。")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------
def main(argv=None):
    ap = argparse.ArgumentParser(description="W53 leaf1 independent merge")
    ap.add_argument("--base", default=None,
                    help="dir to recurse for w53_leaf1_results.json (per-tier out dirs)")
    ap.add_argument("--inputs", nargs="*", default=None,
                    help="explicit w53_leaf1_results.json paths (overrides --base discovery)")
    ap.add_argument("--out", default=None, help="output dir (default: --base)")
    args = ap.parse_args(argv)

    base = args.base
    if base is None and not args.inputs:
        raise SystemExit("need --base or --inputs")
    reps = _load_inputs(base or "", args.inputs)
    out_dir = args.out or base
    if not out_dir:
        raise SystemExit("cannot determine output dir; pass --out")
    os.makedirs(out_dir, exist_ok=True)

    agg = build(reps, base)

    jpath = os.path.join(out_dir, "leaf1_aggregate.json")
    with open(jpath, "w", encoding="utf-8") as fh:
        json.dump(agg, fh, ensure_ascii=False, indent=2)
    mpath = os.path.join(out_dir, "SUMMARY.md")
    with open(mpath, "w", encoding="utf-8") as fh:
        fh.write(to_markdown(agg))

    print("wrote %s" % jpath)
    print("wrote %s" % mpath)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
