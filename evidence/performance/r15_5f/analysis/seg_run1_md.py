"""Emit analysis/seg_run1.md from analysis/seg_run1.json (no interpretation beyond labels)."""

from __future__ import annotations

import json
from pathlib import Path

A = Path(r"D:\eureka_agent\test_reports\r15_5f\analysis")
d = json.load(open(A / "seg_run1.json", encoding="utf-8"))
health = {r["case"]: r for r in json.load(open(A / "seg_health.json", encoding="utf-8"))["rows"]}

L = []
w = L.append
w("# R15.5f · RUN1 分段探针数据（A_clean，`--r155f-seg on`）")
w("")
w("> 角色：RUN1 叶（红测执行）。**本文件只交测量与候选段标签**；不含产品红/绿结论。")
w("> 归因与修复归本中层 + FIX 叶；候选标签只按数据形态给，不写原因结论。")
w("> 源数据：`analysis/seg_run1.json`（脚本 `analysis/seg_run1.py`，可复算）· 逐样本原文 "
  "`arms/clean/cases/cNN/r155f_seg.json` · 器械自检 `analysis/seg_health.json`。")
w("")
w("## 1. 计数")
w("")
w("| 项 | 值 |")
w("|---|---|")
w("| attempted | %d |" % d["attempted"])
w("| valid | %d |" % d["valid"])
w("| invalid | %s |" % (", ".join("%s(%s)" % (x["case"], x["verdict"]) for x in d["invalid"]) or "—"))
w("")
w("有效样本 p50（本臂，seg 开启）：`D_DOM=%s` · `D_commit=%s` · `A_main=%s` · `B_render=%s` · `D_total=%s`"
  % (d["p50"]["D_DOM"], d["p50"]["D_commit"], d["p50"]["A_main"], d["p50"]["B_render"], d["p50"]["D_total"]))
w("")
w("> ⚠️ 口径警告（不作结论，只作使用约束）：本批 **全部五分量同时高于 R15.5e A_clean p50**"
  "（R15.5e: D_DOM 165.65 / D_commit 134.0 / A_main 125.2 / B_render 294.2 / D_total 422.65）。"
  "跨轮绝对水平不可直接对比；本批的可用输出是**同批内结构**（commit 后各段形状），不是总门判定。"
  "差异是否来自 seg 插桩副作用 / 机器负载 / 会话状态，本轮**未分离**（无 seg-off 同批对照）。")
w("")
w("## 2. 逐样本主表")
w("")
w("| case | D_DOM | D_commit | A_main | B_render | D_total | t_commit | t_ui |")
w("|---|---:|---:|---:|---:|---:|---:|---:|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    m = r["metrics"]
    w("| %s | %.1f | %.1f | %.1f | %.1f | %.1f | %s | %s |" % (
        r["case"], m["D_DOM"], m["D_commit"], m["A_main"], m["B_render"], m["D_total"],
        r["t_commit"], r["t_ui"]))
w("")
w("## 3. 分段结构（相对 commit，ms）")
w("")
w("| case | commit→vm（passive 首打点） | vm→t_ui（承重段） | commit→t_ui = D_DOM | t_ui→paint | paint 相对 commit |")
w("|---|---:|---:|---:|---:|---:|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    s = r["segments_rel"]
    w("| %s | %s | %s | %s | %s | %s |" % (r["case"], s["commit_to_vm"], s["vm_to_ui"],
                                           s["commit_to_ui"], s["ui_to_paint"], s["paint_rel_commit"]))
w("")
w("## 4. commit 后的属性写")
w("")
w("窗口 = `[t_commit-60, t_ui+80]`。`pre_commit` = 写时刻 ≤ commit；`in_task` = commit < t ≤ t_ui；"
  "`after_task` = t > t_ui（提交任务已让出主线程后的下一任务）。")
w("")
w("| case | 窗口内写数 | by_name | 首写(ms) | 末写(ms) | pre/in/after | "
  "`data-cluster-state` 写时刻 | `data-cluster-terminated` 写时刻 |")
w("|---|---:|---|---:|---:|---|---|---|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    a, sp = r["attrs"], r["attrs_split"]
    w("| %s | %d | %s | %s | %s | %d/%d/%d | %s | %s |" % (
        r["case"], a["n_in_window"], ", ".join("%s×%d" % (k, v) for k, v in sorted(a["by_name"].items())),
        a["first_ms"], a["last_ms"], sp["pre_commit_n"], sp["in_task_n"], sp["after_task_n"],
        a["terminal_times_rel_commit"]["data-cluster-state"] or "**窗口内无**",
        a["terminal_times_rel_commit"]["data-cluster-terminated"] or "**窗口内无**"))
w("")
w("### 4.1 pre_commit 批（mutation phase）与 in_task / after_task 明细")
w("")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    sp = r["attrs_split"]
    w("- **%s** in_task: `%s` · after_task: `%s`" % (
        r["case"],
        ", ".join("%s=%s@%s" % (x["name"], x["v"], x["ms"]) for x in sp["in_task"]) or "—",
        ", ".join("%s=%s@%s" % (x["name"], x["v"], x["ms"]) for x in sp["after_task"]) or "—"))
w("")
w("## 5. 5ms 写批次（top 10，bucket 原点 = commit）")
w("")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    w("- **%s**: %s" % (r["case"], ", ".join("%+dms×%d" % (b["bucket_rel_ms"], b["count"])
                                             for b in r["write_batches_5ms_top10"])))
w("")
w("## 6. 最慢 10 条读（窗口内）")
w("")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    w("")
    w("**%s**（窗口读 %d 条；窗口内读时合计 %s ms；其中落在 [commit,t_ui] 的仅 %s ms = %s%% of D_DOM）"
      % (r["case"], r["reads"]["n_in_window"], r["reads"]["dur_sum_ms"],
         r["reads"]["in_d_dom_ms"], r["reads"]["pct_of_D_DOM"]))
    w("")
    w("| # | dur(ms) | t0 相对 commit | id | tag | sel |")
    w("|---:|---:|---:|---|---|---|")
    for i, x in enumerate(r["reads"]["slowest10"], 1):
        w("| %d | %s | %s | %s | %s | %s |" % (i, x["dur"], x["t0_rel_commit"],
                                               x["id"] or "—", x["tag"] or "—", x["sel"] or "—"))
w("")
w("## 7. storage / events / mut / longtask / dropped")
w("")
w("| case | storage | events（相对 commit） | mut 批 / MO 记录数 | longtask（start 相对 commit, dur） | raf | dropped |")
w("|---|---|---|---|---|---|---:|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    w("| %s | %d | %s | %d / %d | %s | %d | %s |" % (
        r["case"], r["storage"]["n"],
        ", ".join("%s@%s" % (e["type"], e["t_rel_commit"]) for e in r["events"]["items"]) or "—",
        r["mut"]["n_batches"], r["mut"]["records"],
        ", ".join("(%s,%s)" % (x["start_rel_commit"], x["dur"]) for x in r["lt"]["items"]) or "—",
        r["raf"]["n"], r["dropped"]))
w("")
w("## 8. 记账（overlap 到 [commit, t_ui] 的同步调用时长）")
w("")
w("| case | read 在窗内(ms) | attr(ms) | storage(ms) | accounted(ms) | unaccounted(ms) | unaccounted% of D_DOM |")
w("|---|---:|---:|---:|---:|---:|---:|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    a = r["accounting"]
    w("| %s | %s | %s | %s | %s | %s | %s%% |" % (
        r["case"], a["read_ms_in_dom"], a["attr_ms_in_dom"], a["storage_ms_in_dom"],
        a["accounted_ms"], a["unaccounted_ms"], a["unaccounted_pct"]))
w("")
w("## 9. 候选段标签（仅形状；原因结论不在本叶）")
w("")
w("判据：`W1` = 终态属性（`data-cluster-state`/`data-cluster-terminated`）写 ≤ commit+3ms；"
  "`W2` = 同类写 > commit+3ms；`R` = 窗内读累积 ≥ 60% D_DOM；`S` = 窗内有 storage 或 eureka 事件；"
  "`U` = 未被包裹调用覆盖的时长 > 20% D_DOM。")
w("")
w("| case | 标签 |")
w("|---|---|")
for r in d["samples"]:
    if not r["seg_health"]["ok"]:
        continue
    w("| %s | %s |" % (r["case"], ", ".join("`%s`" % x for x in r["labels"]) or "—"))
w("")
w("标签分布：%s" % ", ".join("`%s`×%d" % (k, v) for k, v in sorted(d["label_counts"].items())))
w("")
w("## 10. 器械自检（逐样本）")
w("")
w("| case | 自检 | 失败项 | 结果 |")
w("|---|---|---|---|")
for cid, h in health.items():
    w("| %s | %s | %s | %s |" % (cid, "PASS" if h["ok"] else "FAIL",
                                 ", ".join(h["failures"]) or "—", h["verdict"]))
w("")
w("## 11. 不可判定 / 未闭合")
w("")
w("1. `c03`：探针在 `measure_start` 阶段 `BLOCKED(kernel_face_mismatch:prokaryon)`，证据字段 "
  "`session_http_code=0`（GET `/session/<sample_sid>` 抛异常，详见 "
  "`arms/clean/f40/c03/01_probe_r155c.py/stdout.log`）。该次无 `r155f_seg`、无 `t_commit/t_ui`；"
  "**器械自检 FAIL（seg 未安装）→ D-T2/D-T3 类，不作产品红/绿**。")
w("2. `c03` 的替代样本编号已前移（未做同号 retry），后续 c04–c07 均 valid。")
w("3. 本轮**没有** seg-off 同批对照样本：插桩副作用与真实回归**未分离** → 「D_DOM 高于 R15.5e」"
  "**当前不可判定**归因（不写成本轮结论）。")
w("4. `c01` 窗口内**无** `data-cluster-state`/`data-cluster-terminated` 写（仅 `data-cluster-zoom-percent@+293.3`），"
  "故 c01 无 W1/W2 标签；该样本不能用于判「第一次 commit vs 第二次 commit」的终态写位置。")
w("")

(A / "seg_run1.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("wrote", A / "seg_run1.md", len(L), "lines")
