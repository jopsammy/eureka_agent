# -*- coding: utf-8 -*-
"""Render analysis/run5_nplus.md from analysis/run5_nplus.json (no new data)."""
import json
import os

BASE = os.path.join(r"D:\eureka_agent", "test_reports", "r15_5f", "analysis")
J = os.path.join(BASE, "run5_nplus.json")
MD = os.path.join(BASE, "run5_nplus.md")
METRICS = ("D_DOM", "D_total", "A_main", "B_render", "D_commit")


def f(v):
    if v is None:
        return "null"
    return ("%.1f" % v) if isinstance(v, float) else str(v)


def main():
    d = json.load(open(J, encoding="utf-8"))
    p = d["run5"]
    prim = d["primary_instance"]
    off = d["run4_off_reference"]
    sb = d["side_by_side"]
    crit = d["criteria"]
    L = []
    A = L.append
    A("# R15.5f · RUN5（N++ 杠杆臂 `__eureka_r13_nplus=on`，seg-only）")
    A("")
    A("> 角色：RUN5 叶。**只跑不改码**；只交同实例数据、器械自检、不可判定项；**不产产品结论、不自闭合**。")
    A("> 臂：`__eureka_r13_nplus=on`（seg-only，未开 prof）；实例 offset 66 / dev-66；端口 vite 5239 / cdp 9399 / api 23399；"
      "专属桥 8776；隔离核 23338；共享 8770/23336/23333/4096 只读不重启。")
    A("> 判定口径：seg 探针 + F40 唯一入口；五分量 = D_DOM / D_total / A_main / B_render / D_commit；另报 `t_ui→paint`。")
    A("> 数据源（可复算）：`analysis/run5_nplus.json` ← `arms/clean/{out,cases}/cNN/**`；RUN4 OFF 参照 ← `analysis/run4_ab.json`。")
    A("")
    A("## 0. 一句话状态")
    A("")
    A("- **同实例 valid 集 = `%s`，n=%d（满足 ≥4）**；valid cases = `%s`。"
      % (prim, p["valid"], "`, `".join(p["valid_cases"])))
    A("- **中途重启**：`instance_restarted=%s`（共 %d 个实例：%s）。批次 C 曾对已 `--stop` 的实例发起注入 → `BLOCKED(dedicated_bridge_not_healthy)`，"
      "重启后以**未跑过编号**续跑（c09+、c28+），无同号 retry。"
      % (str(d.get("instance_restarted")).lower(), len(d.get("instances_used") or []),
         " / ".join(d.get("instances_used") or [])))
    A("- **D_DOM p50 = %s**（n=%d）；**D_total p50 = %s**（n=%d）。"
      % (f(crit["D_DOM_p50"]), crit["D_DOM_n"], f(crit["D_total_p50"]), crit["D_total_n"]))
    A("- 只交数据；**不产产品红/绿**。")
    A("")
    A("## 1. 逐样本五分量 + 器械自检（主同实例集 `%s`，仅 valid）" % prim)
    A("")
    A("| case | 臂回读 `__eureka_r13_nplus` | D_DOM | D_total | A_main | B_render | D_commit | t_ui→paint | seg 自检 |")
    A("|---|---|---:|---:|---:|---:|---:|---:|---|")
    primary_rows = [r for r in d["rows"]
                    if r.get("valid_for_run5") and r["case"] in p["valid_cases"]]
    primary_rows.sort(key=lambda r: p["valid_cases"].index(r["case"]))
    for r in primary_rows:
        rb = (r.get("arm_state") or {}).get("readback") or {}
        m = r["metrics"]
        A("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["case"], str(rb.get("__eureka_r13_nplus")), f(m["D_DOM"]), f(m["D_total"]),
            f(m["A_main"]), f(m["B_render"]), f(m["D_commit"]),
            f(r.get("ui_to_paint_ms")),
            "PASS" if (r.get("seg_selfcheck") or {}).get("ok") else "FAIL"))
    A("")
    A("## 2. 与 RUN4 OFF 批并排（`cross_batch (not paired)`）")
    A("")
    A("> RUN4 OFF 参照：cases = `%s`，源 = `%s`。**不同批、非逐样本配对**，只作近似对照，不作 paired 统计。"
      % ("`, `".join(off.get("cases") or []), off.get("source")))
    A("")
    A("| 指标 | RUN5 逐值 | RUN5 p50 | RUN5 均值(n) | RUN4 OFF 逐值 | OFF p50 | OFF 均值(n) | p50 差(ms) | p50 相对差 | 均值相对差 |")
    A("|---|---|---:|---:|---|---:|---:|---:|---:|---:|")
    for k in METRICS + ("t_ui_to_paint",):
        c = sb.get(k) or {}
        A("| %s | [%s] | %s | %s (%s) | [%s] | %s | %s (%s) | %s | %s%% | %s%% |" % (
            k, ", ".join(f(v) for v in (c.get("RUN5_values") or [])),
            f(c.get("RUN5_p50")), f(c.get("RUN5_mean")), f(c.get("RUN5_n")),
            ", ".join(f(v) for v in (c.get("RUN4_OFF_values") or [])),
            f(c.get("RUN4_OFF_p50")), f(c.get("RUN4_OFF_mean")), f(c.get("RUN4_OFF_n")),
            f(c.get("p50_diff_ms")), f(c.get("p50_rel_diff_pct")), f(c.get("mean_rel_diff_pct"))))
    A("")
    A("> 相对差 = (RUN5 − OFF)/OFF × 100%。**`*_rel_diff_pct` 已由脚本按未取整值计算**；表内显示保留 1 位。")
    A("")
    A("## 3. 判据（原文数值，仅报告是否成立）")
    A("")
    A("| 判据 | 口径 | 结果 | 原文数值 |")
    A("|---|---|---|---|")
    A("| D_DOM p50 ≤ 100 | GREEN | **%s** | p50=%s（n=%d） |"
      % ("True" if crit["D_DOM_p50_le_100"] else "False", f(crit["D_DOM_p50"]), crit["D_DOM_n"]))
    A("| D_total p50 < 352.1 | G-D 硬门 | **%s** | p50=%s（n=%d） |"
      % ("True" if crit["D_total_p50_lt_352.1"] else "False", f(crit["D_total_p50"]), crit["D_total_n"]))
    A("| 同实例 valid ≥ 4 | 样本量门 | **%s** | valid=%d |"
      % ("True" if crit["valid_ge_4"] else "False", p["valid"]))
    A("")
    A("> 同表列出 A_main / B_render / D_commit / t_ui→paint（§2），用于防「只挪测量点」。")
    A("")
    A("## 4. 各实例 valid 概览（同栈分实例；仅主集 `%s` 参与 §2/§3）" % prim)
    A("")
    A("| 实例 | kernel pid | valid | valid cases |")
    A("|---|---:|---:|---|")
    for name, s in d["instances"].items():
        spec = s.get("spec") or {}
        A("| %s%s | %s | %d | `%s` |" % (name, " (primary)" if name == prim else "",
                                         spec.get("kernel_pid"), s["valid"],
                                         "`, `".join(s["valid_cases"])))
    A("")
    A("- `combined_all_instances_reference_only`（跨实例合并，**不作同实例证据**）：valid=%d，D_DOM p50=%s。"
      % (d["combined_all_instances_reference_only"]["valid"],
         f(d["combined_all_instances_reference_only"]["metrics"]["D_DOM"]["p50"])))
    A("")
    A("## 5. attempted / valid / invalid（原文 reason；全实例）")
    A("")
    for name, s in d["instances"].items():
        A("- **%s**：attempted=%d，valid=%d。%s" % (
            name, s["attempted"], s["valid"], ""))
        for iv in s["invalid"]:
            A("  - `%s`：status=%s，f40=%s，reason=%s，f40_reason=%s，timeline_fresh=%s，arm_applied=%s(%s)，seg_ok=%s%s" % (
                iv["case"], iv["status"], iv["f40"], iv["reason"], iv["f40_reason"],
                iv["timeline_fresh"], iv["arm_applied"], iv["arm_reason"], iv["seg_ok"],
                ("，seg_reason=%s" % iv["seg_reason"]) if iv.get("seg_reason") else ""))
    A("")
    A("> 失败族：`ui_anchor_zero`（DOM 锚点 0 命中，**不判渲染缺陷**）、`route_mismatch`、`sample_wall`（TIMEOUT）、"
      "`stall_no_heartbeat`（F40 STALL → timeline 可能为旧残文，已按 `timeline_stale_pre_run5` 排除，不读旧值）；"
      "**器械自检失败**（`wraps` 缺 `setAttribute`/`removeAttribute`，虽 present+attrs>0）按规则判 UNDECIDABLE，不入 valid。")
    A("")
    A("## 6. 复算")
    A("")
    A("```")
    A("python test_reports/r15_5f/analysis/run5_nplus.py      # 重算 run5_nplus.json + cases/cNN/r155f_seg.json")
    A("python test_reports/r15_5f/analysis/run5_nplus_md.py   # 由 json 重生成本表")
    A("```")
    A("")
    A("> 未把探测候选写成结论；不产产品红/绿。RUN4 旧样本（c16–c27）未被本轮覆盖。")
    open(MD, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("wrote", MD)


if __name__ == "__main__":
    main()
