# -*- coding: utf-8 -*-
"""Render analysis/run4_ab.md from analysis/run4_ab.json (no shell escaping)."""
import json
import os

ROOT = r"D:\eureka_agent"
ANA = os.path.join(ROOT, "test_reports", "r15_5f", "analysis")
ab = json.load(open(os.path.join(ANA, "run4_ab.json"), encoding="utf-8"))

L = []


def w(s=""):
    L.append(s)


w("# R15.5f · RUN4 A/B（相机 bail 实验开关：`__eureka_camera_bailout` OFF vs ON）")
w()
w("> 角色：RUN4 叶。只交同实例同输入 A/B 数据；**不下产品结论、不自闭合**。")
w("> 口径：seg-only（未开 prof）；五分量 = `D_total / A_main / B_render / D_commit / D_DOM`；另报 `t_ui→paint`（产品 `paint` 标记 − `t_ui`）。")
w("> 数据源（可复算）：`analysis/run4_ab.json` ← `arms/clean/out/cNN/timeline.json` + `arms/clean/cases/cNN/case.json`。")
w()
w("## 1. A/B 主表（逐值 + p50 + 均值 + 相对差）")
w()
w("| 指标 | OFF 逐值 | OFF p50 | OFF 均值 | ON 逐值 | ON p50 | ON 均值 | p50 相对差 | 均值相对差 |")
w("|---|---:|---:|---:|---|---:|---:|---:|---:|")
for k in ("D_DOM", "D_total", "A_main", "B_render", "D_commit"):
    v = ab["ab_table"][k]
    w("| %s | %s | %s | %s | %s | %s | %s | %s%% | %s%% |" % (
        k, v["OFF_values"], v["OFF_p50"], v["OFF_mean"], v["ON_values"],
        v["ON_p50"], v["ON_mean"], v["p50_rel_diff_pct"], v["mean_rel_diff_pct"]))
uo = ab["arms"]["OFF"]["ui_to_paint"]
un = ab["arms"]["ON"]["ui_to_paint"]
rel_ui = round((un["p50"] - uo["p50"]) / uo["p50"] * 100, 1) if (un["p50"] and uo["p50"]) else None
w("| t_ui→paint(ms) | %s | %s | %s | %s | %s | %s | %s%% | — |" % (
    uo["values"], uo["p50"], uo["mean"], un["values"], un["p50"], un["mean"], rel_ui))
w()
w("> 单位 ms；p50 = 线性插值分位（redfirst.percentile）。相对差 = (ON−OFF)/OFF。")
w("> **离群**：ON `c26` 的 `D_total=753.2 / A_main=493.5` 明显偏离（其余 ON 样本 D_total 372.7–423.0）→ 该样本拉高 ON 的 `D_total/A_main` 均值；p50 不受其主导。原样保留，不剔除。")
w()
w("## 2. 逐样本五分量 + 器械自检（仅 valid）")
w()
w("| case | 臂 | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | 臂回读(bailout) | seg 自检 |")
w("|---|---|---:|---:|---:|---:|---:|---:|---|---|")
for arm in ("OFF", "ON"):
    for r in ab["rows"][arm]:
        if not r["valid_for_ab"]:
            continue
        st = r["arm_state"]
        bail = st["bailout_value"] if st["bailout_present"] else "absent"
        w("| %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], arm, r["metrics"]["D_DOM"], r["metrics"]["D_total"],
            r["metrics"]["A_main"], r["metrics"]["B_render"], r["metrics"]["D_commit"],
            r["ui_to_paint_ms"], bail, "PASS" if r["seg_selfcheck"]["ok"] else "FAIL"))
w()
w("## 3. 红/绿判据跨阈（原文数值，仅报告是否成立）")
w()
rg = ab["red_green"]
w("| 判据 | 口径 | 结果 |")
w("|---|---|---|")
w("| 基线 RED（OFF） | D_DOM p50 > 100 | %s（OFF p50=%s, n=%s） |" % (
    rg["baseline_RED_off_p50_gt100"], rg["OFF_D_DOM_p50"], rg["OFF_D_DOM_n"]))
w("| 基线 RED（ON） | D_DOM p50 > 100 | %s（ON p50=%s, n=%s） |" % (
    rg["baseline_RED_on_p50_gt100"], rg["ON_D_DOM_p50"], rg["ON_D_DOM_n"]))
w("| 实验 GREEN（ON） | D_DOM p50 ≤ 100 | %s（ON p50=%s） |" % (
    rg["experimental_GREEN_on_p50_le100"], rg["ON_D_DOM_p50"]))
w()
w("## 4. 「未显著」量化口径（ON 未跨过 100）")
w()
w("- D_DOM：OFF p50=%s (n=%s) → ON p50=%s (n=%s)；差值 = **%s ms**，相对 = **%s%%**；**两臂均 >100，ON 未跨过 100ms 线**。" % (
    rg["OFF_D_DOM_p50"], rg["OFF_D_DOM_n"], rg["ON_D_DOM_p50"], rg["ON_D_DOM_n"],
    rg["p50_diff_ms"], ab["ab_table"]["D_DOM"]["p50_rel_diff_pct"]))
w("- 冻结判据旁证（CONTRACT §2 clean 带）：p50 ∈ [36,100] = CONTAMINATION，≥300 = PRODUCT_PATH，(100,300) = UNDECIDABLE_AMBIGUOUS_BAND。本轮 OFF/ON 的 D_DOM p50 均落在 (100,300) 区间 → 按冻结判据属 ambiguous band，既非 clean 带也非 product 路径（**仅陈述落区，不作产品裁决**）。")
w("- 防「只挪测量点」：`t_ui→paint` OFF p50=%s → ON p50=%s（相对 %s%%）；ON 的 D_DOM 下降未伴随 paint 提前，反而 paint 更晚（数据，非结论）。" % (
    uo["p50"], un["p50"], rel_ui))
w()
w("## 5. attempted / valid / invalid（原文 reason）")
w()
for arm in ("OFF", "ON"):
    s = ab["arms"][arm]
    w("- **%s**：attempted=%s，valid=%s（%s）。invalid=%s。" % (
        arm, s["attempted"], s["valid"], ",".join(s["valid_cases"]), len(s["invalid"])))
    for iv in s["invalid"]:
        w("  - %s：status=%s，f40=%s，sample_reason=%s，f40_reason=%s，arm_applied=%s，seg_ok=%s" % (
            iv["case"], iv["status"], iv["f40"], iv["reason"], iv["f40_reason"],
            iv["arm_applied"], iv["seg_ok"]))
w()
w("## 6. 复算（独立核对入口；本叶数字为自算，未独立复算 → 待上游/GN-004 盲复算）")
w()
w("```")
w("python test_reports/r15_5f/analysis/run4_ab.py   # 重算并覆写 run4_ab.json + cases/cNN/r155f_seg.json")
w("```")
w()
w("> 未把探测候选写成结论；不产产品红/绿。RUN4 批次外的旧样本 c07–c15 未纳入本表。")

open(os.path.join(ANA, "run4_ab.md"), "w", encoding="utf-8").write("\n".join(L))
print("wrote run4_ab.md", len(L), "lines")
