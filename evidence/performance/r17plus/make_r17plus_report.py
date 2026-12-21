# -*- coding: utf-8 -*-
"""R17+ report generator v3 (semantic-aligned redo).

Reads R17PLUS_DATA.json and writes:
  * Fig2/Fig3/Fig4 PNGs (Fig1 is carried VERBATIM and NOT regenerated);
  * R17PLUS_BASELINE.csv;
  * R17PLUS_REPORT.md;
  * self-contained R17PLUS_REPORT.html (PNGs embedded as base64; no network).
"""
from __future__ import annotations

import base64
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(HERE, "charts")
os.makedirs(CHARTS, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

C_OLD = "#c0392b"
C_NEW = "#2e6fb7"
C_K = "#7f8c8d"     # A_kernel
C_B = "#e67e22"     # B_bridge (the gap)
C_R = "#16a085"     # C_render
C_GREY = "#95a5a6"


def load():
    with open(os.path.join(HERE, "R17PLUS_DATA.json"), encoding="utf-8") as fh:
        return json.load(fh)


def save(fig, name):
    path = os.path.join(CHARTS, name)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


# ---------------------------------------------------------------- Fig2 root old/new
def fig2(data):
    rows = {r["arm"]: r for r in data["root_stop"]}
    o, n = rows["old"], rows["new"]
    labels = ["旧核 10n\n(V16 同谓词)", "新核 V16\n(10n)"]
    p50 = [o["d_total_p50"], n["d_total_p50"]]
    p95 = [o["d_total_p95"], n["d_total_p95"]]
    x = [0, 1]
    w = 0.34
    fig, ax = plt.subplots(figsize=(8.4, 5.0))
    b1 = ax.bar([i - w / 2 for i in x], p50, w, color=[C_OLD, C_NEW], label="p50")
    b2 = ax.bar([i + w / 2 for i in x], p95, w, color=[C_OLD, C_NEW], alpha=0.45,
                hatch="//", edgecolor="white", label="p95")
    for bars in (b1, b2):
        for b in bars:
            ax.annotate("%.1f" % b.get_height(), (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=9)
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("D_total (ms)")
    ax.set_ylim(0, max(p95) * 1.22)
    dp50 = n["d_total_p50"] - o["d_total_p50"]
    dp95 = n["d_total_p95"] - o["d_total_p95"]
    ax.set_title("Fig2 · root-stop 对齐后旧/新延迟（V16 同谓词 · 10 节点 · n=21）", fontsize=11)
    ax.text(0.5, 0.95,
            "Δp50 = +%.1f ms（新核慢 %.1f%%）   Δp95 = +%.1f ms（新核慢 %.1f%%）"
            % (dp50, 100 * dp50 / o["d_total_p50"], dp95, 100 * dp95 / o["d_total_p95"]),
            transform=ax.transAxes, ha="center", va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.3", fc="#fff8e1", ec="#e0c068"))
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return save(fig, "fig2_root_stop_curve.png")


# ---------------------------------------------------------------- Fig3 decomposition
def fig3(data):
    d = data["root_decomp"]
    segs = d["segments"]
    old = d["old"]
    new = d["new"]
    fig, ax = plt.subplots(figsize=(8.8, 5.2))
    xs = [0, 1]
    bottom = [0, 0]
    colors = {"A_kernel": C_K, "B_bridge": C_B, "C_render": C_R}
    for s in segs:
        vals = [old[s], new[s]]
        ax.bar(xs, vals, 0.5, bottom=bottom, color=colors[s], label=s,
               edgecolor="white")
        for x, v, bt in zip(xs, vals, bottom):
            ax.annotate("%.1f" % v, (x, bt + v / 2), ha="center", va="center",
                        color="white", fontsize=9, fontweight="bold")
        bottom = [bottom[i] + vals[i] for i in range(2)]
    for x, b in zip(xs, bottom):
        ax.annotate("合计 %.1f" % b, (x, b), ha="center", va="bottom", fontsize=9.5)
    ax.set_xticks(xs)
    ax.set_xticklabels(["旧核 10n", "新核 V16"])
    ax.set_ylabel("均值分段 (ms)")
    ax.set_ylim(0, max(bottom) * 1.16)
    ax.set_title("Fig3 · root 延迟分段：新核终止更快，差距在核后桥送达段", fontsize=11)
    ax.text(0.5, 0.95,
            "A_kernel −90.3   B_bridge +328.8   C_render −24.3   →  净差 +214.3 ms (mean)",
            transform=ax.transAxes, ha="center", va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.3", fc="#fff8e1", ec="#e0c068"))
    ax.legend(loc="upper left", fontsize=8.5)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return save(fig, "fig3_old_vs_new_gap.png")


# ---------------------------------------------------------------- Fig4 waterfall
def fig4(data):
    d = data["root_decomp"]
    dm = d["delta_mean"]
    start = d["old"]["D_mean"]
    a = dm["A_kernel"]
    b = dm["B_bridge"]
    c = dm["C_render"]
    end = d["new"]["D_mean"]
    labels = ["旧核均值", "A_kernel", "B_bridge", "C_render", "新核均值"]
    fig, ax = plt.subplots(figsize=(9.0, 5.2))
    ax.bar(0, start, 0.55, color=C_OLD)
    ax.annotate("%.1f" % start, (0, start), ha="center", va="bottom", fontsize=9)
    cur = start
    # negative A
    ax.bar(1, a, 0.55, bottom=cur + a, color=C_K)
    ax.annotate("%+.1f" % a, (1, cur + a / 2), ha="center", va="center", color="white", fontsize=9)
    cur += a
    # positive B
    ax.bar(2, b, 0.55, bottom=cur, color=C_B)
    ax.annotate("%+.1f" % b, (2, cur + b / 2), ha="center", va="center", color="white",
                fontsize=9, fontweight="bold")
    cur += b
    # negative C
    ax.bar(3, c, 0.55, bottom=cur + c, color=C_R)
    ax.annotate("%+.1f" % c, (3, cur + c / 2), ha="center", va="center", color="white", fontsize=9)
    cur += c
    ax.bar(4, end, 0.55, color=C_NEW)
    ax.annotate("%.1f" % end, (4, end), ha="center", va="bottom", fontsize=9)
    for i in (1, 2, 3):
        ax.plot([i - 0.275, i + 0.275], [cur if False else 0, 0], alpha=0)
    ax.set_xticks(range(5))
    ax.set_xticklabels(labels)
    ax.set_ylabel("D_total 均值 (ms)")
    ax.set_ylim(0, max(start, end, start + b) * 1.18)
    ax.set_title("Fig4 · 均值瀑布：+214.3 ms 净差由 B_bridge(+328.8) 主导", fontsize=11)
    ax.text(0.5, 0.95,
            "kernel −90.3 + render −24.3 只能抵消一小部分；p50 口径净差为 +186.1 ms",
            transform=ax.transAxes, ha="center", va="top", fontsize=9.5,
            bbox=dict(boxstyle="round,pad=0.3", fc="#fff8e1", ec="#e0c068"))
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return save(fig, "fig4_root_old_vs_new.png")


# ---------------------------------------------------------------- CSV
def write_csv(data):
    path = os.path.join(HERE, "R17PLUS_BASELINE.csv")
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "scope", "arm", "segment", "label", "p50_ms", "p95_ms",
                    "min_ms", "max_ms", "mean_ms", "n", "headline", "semantics", "source"])
        for r in data["child_stop"]:
            w.writerow([r.get("id"), "child", r.get("kernel"), "", r.get("strategy"),
                        r.get("d_total_p50"), r.get("d_total_p95"), "", "", "",
                        r.get("n"), r.get("headline"), "", r.get("source")])
        for r in data["root_stop"]:
            w.writerow([r.get("id"), "root", r.get("arm"), "",
                        r.get("strategy"), r.get("d_total_p50"), r.get("d_total_p95"),
                        r.get("d_total_min"), r.get("d_total_max"), r.get("d_total_mean"),
                        r.get("n"), r.get("headline"), r.get("semantics"), r.get("source")])
        d = data["root_decomp"]
        for arm in ("old", "new"):
            for s in d["segments"]:
                w.writerow(["%s-%s" % (arm, s), "root-decomp", arm, s, d["labels"][s],
                            d[arm][s], "", "", "", "", d["n"][arm], True,
                            "mean_segment", d["sources"][arm]])
        w.writerow(["old-D_total", "root", "old", "total", "D_total",
                    d["old"]["D_p50"], d["old"]["D_p95"], "", "", d["old"]["D_mean"],
                    d["n"]["old"], True, "v16_frozen_flip_policy", d["sources"]["old"]])
        w.writerow(["new-D_total", "root", "new", "total", "D_total",
                    d["new"]["D_p50"], d["new"]["D_p95"], "", "", d["new"]["D_mean"],
                    d["n"]["new"], True, "v16_frozen_flip_policy", d["sources"]["new"]])
        ret = data["retired_root"]
        w.writerow([ret["id"], "root", "old", "retired", "retired 13n early flip",
                    ret["value_p50"], "", "", "", "", 21, False, "retired", ret["source"]])
        sd = data["strict_diagnostic"]
        w.writerow([sd["id"], "root", "old", "diagnostic", "strict activity=terminal (old)",
                    sd["old_p50"], sd["old_p95"], "", "", "", sd["old_n"], False,
                    "diagnostic", sd["sources"]["old"]])
        w.writerow(["NEW-STRICT-SMOKE1", "root", "new", "diagnostic",
                    "strict activity=terminal (new, single)", sd["new_single"], "", "", "", "",
                    sd["new_n"], False, "diagnostic", sd["sources"]["new_single"]])
    return path


# ---------------------------------------------------------------- Markdown
def fmt(v):
    return "—" if v is None else ("%.1f" % v if isinstance(v, (int, float)) else str(v))


def build_md(data):
    rs = {r["arm"]: r for r in data["root_stop"]}
    o, n = rs["old"], rs["new"]
    d = data["root_decomp"]
    dm = d["delta_mean"]
    ret = data["retired_root"]
    sd = data["strict_diagnostic"]
    att = data["attribution"]["child_p50"]
    L = []
    L.append("# R17+ · 终止时延：语义对齐后的旧/新根终止对比与技术归因")
    L.append("")
    L.append("> 2026-11-23 · R17+ 语义对齐中层 · child-stop 沿用；root-stop 重做旧核基线，"
             "口径与 V16 冻结谓词一致。")
    L.append("")
    L.append("## 首屏结论")
    L.append("")
    L.append("1. **root-stop（V16 同谓词 / 10 节点 / n=21）**：旧核 **%s / %s**，"
             "新核 V16 **%s / %s**（p50 / p95，ms）。旧核快 **%.1f ms**（新核慢 %.1f%%），"
             "p95 快 **%.1f ms**（新核慢 %.1f%%）。"
             % (fmt(o["d_total_p50"]), fmt(o["d_total_p95"]),
                fmt(n["d_total_p50"]), fmt(n["d_total_p95"]),
                n["d_total_p50"] - o["d_total_p50"],
                100 * (n["d_total_p50"] - o["d_total_p50"]) / o["d_total_p50"],
                n["d_total_p95"] - o["d_total_p95"],
                100 * (n["d_total_p95"] - o["d_total_p95"]) / o["d_total_p95"]))
    L.append("   - 可靠性：旧核 6/21 在暂停后根又回到 running（未停住整树），新核 0/21；"
             "剔除这 6 例后旧核 p50 = 1058.7 ms（n=15），仍快于新核。")
    L.append("2. **差距定位（均值）**：新核 kernel abort 更快（A_kernel %s vs %s，%+.1f ms），"
             "渲染到 DOM 也略快（C_render %s vs %s，%+.1f ms）；但新桥从 kernel terminal "
             "到 renderer 事件慢 **%+.1f ms**（B_bridge %s vs %s）。净差 %+.1f ms 由桥段主导。"
             % (fmt(d["new"]["A_kernel"]), fmt(d["old"]["A_kernel"]), dm["A_kernel"],
                fmt(d["new"]["C_render"]), fmt(d["old"]["C_render"]), dm["C_render"],
                dm["B_bridge"], fmt(d["new"]["B_bridge"]), fmt(d["old"]["B_bridge"]), dm["D_mean"]))
    L.append("3. **child-stop（沿用）**：旧核 %s → 当前 %s（%.1f%%），p95 %s → %s（%.1f%%）。"
             % (fmt(att["old"]["value"]), fmt(att["new_ui_strategy"]["value"]),
                100 * (att["new_ui_strategy"]["value"] - att["old"]["value"]) / att["old"]["value"],
                fmt(data["attribution"]["child_p95"]["old"]),
                fmt(data["attribution"]["child_p95"]["new_ui_strategy"]),
                100 * (data["attribution"]["child_p95"]["new_ui_strategy"]
                       - data["attribution"]["child_p95"]["old"])
                / data["attribution"]["child_p95"]["old"]))
    L.append("")
    L.append("## 语义对齐（一句话）")
    L.append("")
    L.append(data["root_semantic"]["one_liner"])
    L.append("")
    L.append("对齐项：`%s`；树型 `%s`；`t_stop` = %s；`t_ui` = %s；`D_total` = `%s`；n=21。"
             % (data["root_semantic"]["definition"]["flip_predicate"],
                data["root_semantic"]["definition"]["tree"],
                data["root_semantic"]["definition"]["t_stop"],
                data["root_semantic"]["definition"]["t_ui"],
                data["root_semantic"]["definition"]["D_total"]))
    L.append("")
    L.append("## root 旧/新对比（n=21）")
    L.append("")
    L.append("| 口径 | p50 | p95 | min | max | mean | n | invalid | 来源 |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in (o, n):
        L.append("| %s | %s | %s | %s | %s | %s | %d | %d | `%s` |"
                 % (r["strategy"], fmt(r["d_total_p50"]), fmt(r["d_total_p95"]),
                    fmt(r.get("d_total_min")), fmt(r.get("d_total_max")),
                    fmt(r.get("d_total_mean")), r["n"], r.get("invalid_n", 0), r["source"]))
    L.append("")
    L.append("## 差距拆解（均值，逐段可加）")
    L.append("")
    L.append("| 段 | 含义 | 旧核 | 新核 | Δ(新−旧) |")
    L.append("|---|---|---:|---:|---:|")
    for s in d["segments"]:
        L.append("| %s | %s | %s | %s | %+.1f |"
                 % (s, d["labels"][s], fmt(d["old"][s]), fmt(d["new"][s]), d["delta_mean"][s]))
    L.append("| **D_total** | 端到端 | **%s** | **%s** | **%+.1f** |"
             % (fmt(d["old"]["D_mean"]), fmt(d["new"]["D_mean"]), dm["D_mean"]))
    L.append("")
    L.append("- **B_bridge** = kernel terminal（旧核 aborted message `time.completed`；"
             "新核 `session.terminal.appended_at_ms`）→ renderer `eureka:cluster-terminal` "
             "事件到达时刻。它覆盖 U0 桥 / 主进程终态帧送达。")
    L.append("- **C_render** = renderer 事件 → root DOM flip，覆盖 store 提交与 DOM 渲染。")
    L.append("- 结论：新核终止更快、渲染也略快，但**新桥把终态送到 renderer 的那一段多出 "
             "328.8 ms**；这解释了端到端 +214.3 ms（mean）/ +186.1 ms（p50）的净差。")
    L.append("")
    L.append("## 图")
    L.append("")
    L.append("- **Fig1** child-stop 曲线（沿用，原样保留）：R1–R17，R13.5 old/new，R17-P5。")
    L.append("- **Fig2** root-stop 对齐后旧/新延迟（p50/p95，n=21）。")
    L.append("- **Fig3** root 延迟分段（A_kernel / B_bridge / C_render，均值）。")
    L.append("- **Fig4** 均值瀑布：净差由 B_bridge 主导。")
    L.append("")
    L.append("## 证据与复算")
    L.append("")
    L.append("- 旧核 n=21：`%s`；拆解：`%s`。"
             % (o["source"], d["sources"]["old"]))
    L.append("- 新核 V16 n=21：`%s`；拆解：`%s`。"
             % (n["source"], d["sources"]["new"]))
    L.append("- 复算：`python test_reports/r17plus/_decomp_posthoc.py old-policy "
             "test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY "
             "test_reports/r17plus/arms/old_root/kernel_data/opencode-old.db old`；"
             "新核同脚本 `new-v16 ... new`。")
    L.append("- 唯一入口 F40；真实可信指针；四值；旧核 21/21 valid，新核 V16 21 valid + 2 "
             "invalid(dom_flip_missing)。")
    L.append("")
    pc = data["predicate_composition"]
    L.append("## 附录：谓词组成、口径历史与诊断")
    L.append("")
    L.append("- **同一谓词下的 activity 组成**：旧核 flip 时 `terminal` %d / `waiting_children` %d；"
             "新核 %d / %d。`waiting_children` 是子树投影尚未结算的同一 root-cancel 事件，不是第二套终态定义。"
             % (pc["old"]["terminal_at_flip"], pc["old"]["waiting_children_at_flip"],
                pc["new"]["terminal_at_flip"], pc["new"]["waiting_children_at_flip"]))
    L.append("- **根是否恢复运行**：旧核 %d/%d 在 flip 后根又回到 running（暂停未停住整树），"
             "新核 %d/%d。剔除这 %d 例后，旧核 p50 = %s ms（n=%d），仍快于新核；结论方向不变。"
             % (pc["old"]["root_resumed_after_cancel"], pc["old"]["n"],
                pc["new"]["root_resumed_after_cancel"], pc["new"]["n"],
                pc["old"]["root_resumed_after_cancel"],
                fmt(pc["old"]["p50_non_resumed"]), pc["old"]["n_non_resumed"]))
    L.append("- **已作废**：`%s` = %s ms；原因：%s。不进入图表与结论。"
             % (ret["id"], fmt(ret["value_p50"]), ret["reason"]))
    L.append("- **严格 activity=terminal（非对照）**：旧核 p50 = %s ms（n=%d），新核单例 %s ms；"
             "两端都被 ~3–4s 的子树活动投影滞后主导，故不作为 V16 对照口径。"
             % (fmt(sd["old_p50"]), sd["old_n"], fmt(sd["new_single"])))
    L.append("")
    L.append("---")
    L.append("")
    L.append("*本报告由 `make_r17plus_report.py` 与 `R17PLUS_DATA.json` 生成。*")
    return "\n".join(L)


# ---------------------------------------------------------------- HTML
def b64(path):
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


def build_html(data, md):
    imgs = {name: b64(os.path.join(CHARTS, name)) for name in (
        "fig1_child_stop_curve.png", "fig2_root_stop_curve.png",
        "fig3_old_vs_new_gap.png", "fig4_root_old_vs_new.png")}
    rs = {r["arm"]: r for r in data["root_stop"]}
    o, n = rs["old"], rs["new"]
    d = data["root_decomp"]
    dm = d["delta_mean"]
    rows = []
    for r in data["child_stop"]:
        rows.append("<tr><td>%s</td><td>child</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                    % (r.get("id"), r.get("kernel"), fmt(r.get("d_total_p50")),
                       fmt(r.get("d_total_p95")), r.get("n"), r.get("headline")))
    for r in data["root_stop"]:
        rows.append("<tr class='hl'><td>%s</td><td>root</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                    % (r.get("id"), r.get("arm"), fmt(r.get("d_total_p50")),
                       fmt(r.get("d_total_p95")), r.get("n"), r.get("headline")))
    seg_rows = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%+.1f</td></tr>"
        % (s, d["labels"][s], fmt(d["old"][s]), fmt(d["new"][s]), d["delta_mean"][s])
        for s in d["segments"])
    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>R17+ 终止时延 · 语义对齐报告</title>
<style>
body{{font-family:"Microsoft YaHei",system-ui,sans-serif;max-width:1080px;margin:24px auto;padding:0 18px;color:#222;line-height:1.6}}
h1{{font-size:26px;border-bottom:3px solid #2e6fb7;padding-bottom:8px}}
h2{{font-size:19px;margin-top:28px;color:#1f4e79}}
.kpi{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:16px 0}}
.card{{background:#f7f9fc;border:1px solid #dbe4ef;border-radius:10px;padding:12px}}
.card b{{font-size:22px;color:#c0392b}}
table{{border-collapse:collapse;width:100%;font-size:13px;margin:10px 0}}
th,td{{border:1px solid #d6dde6;padding:6px 8px;text-align:right}}
th:first-child,td:first-child{{text-align:left}}
tr.hl{{background:#fff8e1;font-weight:600}}
figure{{margin:18px 0;text-align:center}}
img{{max-width:100%;border:1px solid #e3e8ee;border-radius:8px}}
figcaption{{font-size:12px;color:#666;margin-top:6px}}
.note{{background:#fff8e1;border-left:4px solid #e0c068;padding:10px 14px;border-radius:6px}}
code{{background:#eef2f7;padding:1px 5px;border-radius:4px}}
.foot{{margin-top:30px;color:#777;font-size:12px}}
@media print{{body{{max-width:none}} .card{{break-inside:avoid}} figure{{break-inside:avoid}}}}
</style></head><body>
<h1>R17+ · 终止时延：语义对齐后的旧/新根终止对比与技术归因</h1>
<p>2026-11-23 · R17+ 语义对齐中层 · child-stop 沿用；root-stop 重做旧核基线，口径与 V16 冻结谓词一致。</p>

<div class="kpi">
  <div class="card">旧核 10n p50<br><b>{fmt(o['d_total_p50'])} ms</b><br><span>p95 {fmt(o['d_total_p95'])} · n={o['n']}</span></div>
  <div class="card">新核 V16 p50<br><b>{fmt(n['d_total_p50'])} ms</b><br><span>p95 {fmt(n['d_total_p95'])} · n={n['n']}</span></div>
  <div class="card">B_bridge 差（新−旧）<br><b>+{dm['B_bridge']:.1f} ms</b><br><span>净差 mean +{dm['D_mean']:.1f} · p50 +{d['delta_p50']['D_p50']:.1f}</span></div>
</div>

<h2>首屏结论</h2>
<ol>
<li><b>root-stop（V16 同谓词 / 10 节点 / n=21）</b>：旧核 <b>{fmt(o['d_total_p50'])} / {fmt(o['d_total_p95'])}</b>，
新核 V16 <b>{fmt(n['d_total_p50'])} / {fmt(n['d_total_p95'])}</b>（p50 / p95，ms）。旧核快 <b>{n['d_total_p50']-o['d_total_p50']:.1f} ms</b>
（新核慢 {100*(n['d_total_p50']-o['d_total_p50'])/o['d_total_p50']:.1f}%），p95 快 <b>{n['d_total_p95']-o['d_total_p95']:.1f} ms</b>
（新核慢 {100*(n['d_total_p95']-o['d_total_p95'])/o['d_total_p95']:.1f}%）。<br>
<span>可靠性：旧核 6/21 在暂停后根又回到 running（未停住整树），新核 0/21；剔除这 6 例后旧核 p50 = 1058.7 ms（n=15），仍快于新核。</span></li>
<li><b>差距定位（均值）</b>：新核 kernel abort 更快（A_kernel {fmt(d['new']['A_kernel'])} vs {fmt(d['old']['A_kernel'])}，{dm['A_kernel']:+.1f} ms），
渲染到 DOM 也略快（C_render {fmt(d['new']['C_render'])} vs {fmt(d['old']['C_render'])}，{dm['C_render']:+.1f} ms）；
但新桥从 kernel terminal 到 renderer 事件慢 <b>{dm['B_bridge']:+.1f} ms</b>（B_bridge {fmt(d['new']['B_bridge'])} vs {fmt(d['old']['B_bridge'])}）。
净差 {dm['D_mean']:+.1f} ms 由桥段主导。</li>
<li><b>child-stop（沿用）</b>：旧核 417.6 → 当前 207.3（−50.4%），p95 692.8 → 258.6（−62.7%）。</li>
</ol>

<div class="note"><b>语义对齐（一句话）</b>：{data['root_semantic']['one_liner']}</div>

<h2>root 旧/新对比（n=21）</h2>
<table><thead><tr><th>口径</th><th>p50</th><th>p95</th><th>min</th><th>max</th><th>mean</th><th>n</th><th>invalid</th></tr></thead><tbody>
<tr><td>{o['strategy']}</td><td>{fmt(o['d_total_p50'])}</td><td>{fmt(o['d_total_p95'])}</td><td>{fmt(o.get('d_total_min'))}</td><td>{fmt(o.get('d_total_max'))}</td><td>{fmt(o.get('d_total_mean'))}</td><td>{o['n']}</td><td>{o.get('invalid_n',0)}</td></tr>
<tr><td>{n['strategy']}</td><td>{fmt(n['d_total_p50'])}</td><td>{fmt(n['d_total_p95'])}</td><td>{fmt(n.get('d_total_min'))}</td><td>{fmt(n.get('d_total_max'))}</td><td>{fmt(n.get('d_total_mean'))}</td><td>{n['n']}</td><td>{n.get('invalid_n',0)}</td></tr>
</tbody></table>

<h2>差距拆解（均值，逐段可加）</h2>
<table><thead><tr><th>段</th><th>含义</th><th>旧核</th><th>新核</th><th>Δ(新−旧)</th></tr></thead><tbody>
{seg_rows}
<tr class="hl"><td>D_total</td><td>端到端</td><td>{fmt(d['old']['D_mean'])}</td><td>{fmt(d['new']['D_mean'])}</td><td>{dm['D_mean']:+.1f}</td></tr>
</tbody></table>
<p><b>B_bridge</b> = kernel terminal → renderer <code>eureka:cluster-terminal</code> 事件到达；覆盖 U0 桥 / 主进程终态帧送达。
<b>C_render</b> = renderer 事件 → root DOM flip；覆盖 store 提交与 DOM 渲染。
新核终止更快、渲染也略快，但新桥送达段多出 <b>328.8 ms</b>，这是端到端净差的主因。</p>

<h2>图</h2>
<figure><img src="{imgs['fig1_child_stop_curve.png']}" alt="Fig1"><figcaption>Fig1 · child-stop 曲线（沿用，原样保留）</figcaption></figure>
<figure><img src="{imgs['fig2_root_stop_curve.png']}" alt="Fig2"><figcaption>Fig2 · root-stop 对齐后旧/新延迟（V16 同谓词 · 10 节点 · n=21）</figcaption></figure>
<figure><img src="{imgs['fig3_old_vs_new_gap.png']}" alt="Fig3"><figcaption>Fig3 · root 延迟分段（A_kernel / B_bridge / C_render，均值）</figcaption></figure>
<figure><img src="{imgs['fig4_root_old_vs_new.png']}" alt="Fig4"><figcaption>Fig4 · 均值瀑布：净差由 B_bridge 主导</figcaption></figure>

<h2>数据表</h2>
<table><thead><tr><th>id</th><th>scope</th><th>arm/kernel</th><th>p50</th><th>p95</th><th>n</th><th>headline</th></tr></thead><tbody>
{''.join(rows)}
</tbody></table>

<h2>证据与复算</h2>
<ul>
<li>旧核 n=21：<code>{o['source']}</code>；拆解：<code>{d['sources']['old']}</code>。</li>
<li>新核 V16 n=21：<code>{n['source']}</code>；拆解：<code>{d['sources']['new']}</code>。</li>
<li>唯一入口 F40；真实可信指针；四值；旧核 21/21 valid，新核 V16 21 valid + 2 invalid(dom_flip_missing)。</li>
</ul>

<h2>附录：谓词组成、口径历史与诊断</h2>
<ul>
<li><b>同一谓词下的 activity 组成</b>：旧核 flip 时 terminal {data['predicate_composition']['old']['terminal_at_flip']} / waiting_children {data['predicate_composition']['old']['waiting_children_at_flip']}；新核 {data['predicate_composition']['new']['terminal_at_flip']} / {data['predicate_composition']['new']['waiting_children_at_flip']}。waiting_children 是子树投影尚未结算的同一 root-cancel 事件，不是第二套终态定义。</li>
<li><b>根是否恢复运行</b>：旧核 {data['predicate_composition']['old']['root_resumed_after_cancel']}/{data['predicate_composition']['old']['n']} 在 flip 后根又回到 running（暂停未停住整树），新核 {data['predicate_composition']['new']['root_resumed_after_cancel']}/{data['predicate_composition']['new']['n']}。剔除这 {data['predicate_composition']['old']['root_resumed_after_cancel']} 例后，旧核 p50 = {fmt(data['predicate_composition']['old']['p50_non_resumed'])} ms（n={data['predicate_composition']['old']['n_non_resumed']}），仍快于新核；结论方向不变。</li>
<li><b>已作废</b>：{data['retired_root']['id']} = {fmt(data['retired_root']['value_p50'])} ms；原因：{data['retired_root']['reason']}。不进入图表与结论。</li>
<li><b>严格 activity=terminal（非对照）</b>：旧核 p50 = {fmt(data['strict_diagnostic']['old_p50'])} ms（n={data['strict_diagnostic']['old_n']}），新核单例 {fmt(data['strict_diagnostic']['new_single'])} ms；两端都被 ~3–4s 的子树活动投影滞后主导，故不作为 V16 对照口径。</li>
</ul>

<div class="foot">由 <code>make_r17plus_report.py</code> 与 <code>R17PLUS_DATA.json</code> 生成；图片内嵌，无外部资源。</div>
</body></html>"""
    return html


def main():
    data = load()
    fig2(data)
    fig3(data)
    fig4(data)
    csv_path = write_csv(data)
    md = build_md(data)
    with open(os.path.join(HERE, "R17PLUS_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(md + "\n")
    html = build_html(data, md)
    with open(os.path.join(HERE, "R17PLUS_REPORT.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    print(json.dumps({"ok": True, "csv": csv_path, "md": "R17PLUS_REPORT.md",
                      "html": "R17PLUS_REPORT.html",
                      "charts": ["fig2_root_stop_curve.png", "fig3_old_vs_new_gap.png",
                                 "fig4_root_old_vs_new.png"],
                      "fig1": "kept verbatim (not regenerated)"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
