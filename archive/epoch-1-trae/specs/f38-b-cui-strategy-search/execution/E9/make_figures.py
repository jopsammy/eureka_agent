# -*- coding: utf-8 -*-
"""
E9 / W57 叶1 - 图表生成（可复跑）
生成 6 张中文 PNG 到 execution/E9/assets/，并产出 FIGURES_PROVENANCE.md。

数据来源优先级：
  - 能从原始 JSON 抽取 -> [JSON]（路径见各图注释）
  - 抽不到/口径不一致 -> DATA_FREEZE 冻结表兜底，并在图注与 provenance 标
    「取自 W 报表，未从原始 JSON 复算」
"""
import json
import os
import io
import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.ticker import FuncFormatter

# ---------------------------------------------------------------- 路径
ROOT = Path(r"D:\eureka_agent")
F38 = ROOT / "test_reports" / "f38"
OUT_DIR = ROOT / "execution" / "E9" / "assets"
OUT_DIR.mkdir(parents=True, exist_ok=True)

FRONTIER = F38 / "f38b_w54_frontier_20261127T150530Z" / "result.json"
MIND     = F38 / "f38b_w55_mind_fix_20261127T154714Z" / "result.json"
QVALUE   = F38 / "f38b_w55_qvalue_20261127T152750Z" / "result.json"
CLOSED   = F38 / "f38b_w54_closedloop_20261127T150126Z" / "results.json"

DPI = 160
NOW = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ---------------------------------------------------------------- 字体
def pick_font():
    avail = {f.name for f in fm.fontManager.ttflist}
    order = ["Microsoft YaHei", "SimHei", "SimSun", "DengXian", "KaiTi",
             "Arial Unicode MS", "DejaVu Sans"]
    chosen = None
    chain = []
    for name in order:
        ok = name in avail
        chain.append(f"{name}:{'OK' if ok else 'MISS'}")
        if ok and chosen is None:
            chosen = name
    if chosen is None:
        chosen = "DejaVu Sans"
    plt.rcParams["font.sans-serif"] = [chosen, "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False
    return chosen, " -> ".join(chain)

FONT, FONT_CHAIN = pick_font()


def load_json(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def cap(fig, text, y=0.005):
    """图注（底部 fig.text），禁 emoji。"""
    fig.text(0.5, y, text, ha="center", va="bottom", fontsize=8, wrap=True)


saved = []  # 记录每图 {file, fig_meta, verify, source_text}

def save(fig, fname, source_text, caption=None):
    path = OUT_DIR / fname
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    saved.append({"file": str(path), "name": fname,
                  "source": source_text, "caption": caption or ""})


# ================================================================ FIG1
def fig1():
    d = load_json(FRONTIER)["tiers"]["medium"]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    colors = {"uniform": "#1f77b4", "x_hazard": "#ff7f0e",
              "spacing_blind": "#2ca02c", "oracle_placement": "#d62728",
              "dense": "#7f7f7f"}
    labels = {"uniform": "uniform（均匀）", "x_hazard": "X_hazard（风险代理）",
              "spacing_blind": "spacing_blind（q-blind）",
              "oracle_placement": "oracle（理想）", "dense": "dense（稠密基线）"}
    for ax, dkey in zip(axes, ["1", "3"]):
        dval = int(dkey)
        # uniform 列表：每个点有 density + prot[d]
        ux = [p["density"] for p in d["uniform"]]
        uy = [p["prot"][dkey] for p in d["uniform"]]
        ax.plot(ux, uy, "-o", ms=4, color=colors["uniform"], label=labels["uniform"])
        # x_hazard_scan 列表
        xx = [p["density"] for p in d["x_hazard_scan"]]
        xy = [p["prot"][dkey] for p in d["x_hazard_scan"]]
        ax.plot(xx, xy, "-s", ms=4, color=colors["x_hazard"], label=labels["x_hazard"])
        # spacing_blind / oracle_placement：dict[d] -> list of {density, prot}
        for key, style, mk in [("spacing_blind", "-^", "^"), ("oracle_placement", "-D", "D")]:
            pts = d[key][dkey]
            px = [q["density"] for q in pts]
            py = [q["prot"] for q in pts]
            ax.plot(px, py, style, ms=4, color=colors[key], label=labels[key])
        # dense 单点 (1.0, 1.0)
        ax.scatter([d["dense"]["density"]], [d["dense"]["prot"][dkey]],
                   color=colors["dense"], s=60, zorder=5, label=labels["dense"])
        # 1/(d+1) 竖虚线
        ref = 1.0 / (dval + 1)
        ax.axvline(ref, ls="--", color="k", lw=1.0, alpha=0.7,
                   label=f"1/(d+1) = {ref:.3f}")
        ax.set_title(f"密度-保护前沿（d = {dval}）", fontsize=12)
        ax.set_xlabel("密度（density，占比）")
        ax.set_ylabel("保护率（protection rate）")
        ax.set_xlim(0, 1.02)
        ax.set_ylim(0, 1.02)
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=7.5, loc="lower right")
    fig.suptitle("图1  密度-保护前沿：X_hazard 同密度优于 uniform，q-blind 以更低密度逼近 oracle", fontsize=12)
    cap(fig, "数据源：原始 JSON（f38b_w54_frontier result.json, tiers.medium）；tier=medium（rho=0.5）model-conditional 口径。")
    save(fig, "fig1_frontier.png",
         "RAW_JSON: f38b_w54_frontier_20261127T150530Z/result.json "
         "tiers.medium.{uniform[],x_hazard_scan[],spacing_blind[d],oracle_placement[d],dense}",
         "tier=medium; 竖虚线 1/(d+1); dense 点=(1.0,1.0)")


# ================================================================ FIG2
def fig2():
    d = load_json(MIND)["tiers"]["medium"]["grids"]
    ds = [1, 2, 3, 5, 10]
    strategies = ["uniform_even", "jitter_uniform", "x_hazard", "spacing_blind"]
    s_labels = {"uniform_even": "uniform_even", "jitter_uniform": "jitter_uniform",
                "x_hazard": "x_hazard", "spacing_blind": "spacing_blind (X1)"}
    s_colors = {"uniform_even": "#1f77b4", "jitter_uniform": "#9467bd",
                "x_hazard": "#ff7f0e", "spacing_blind": "#2ca02c"}
    α_list = ["0.05", "0.1"]  # JSON 键为 '0.05' / '0.1'
    α_label = {"0.05": "α = 0.05", "0.1": "α = 0.10"}
    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
    for ax, α in zip(axes, α_list):
        for strat in strategies:
            ys = [d[str(x)]["cells"][strat][α]["density"] for x in ds]
            ax.plot(ds, ys, "-o", ms=5, color=s_colors[strat], label=s_labels[strat])
        ref = [1.0 / (x + 1) for x in ds]
        ax.plot(ds, ref, "--", color="k", lw=1.2, label="参考线 1/(d+1)")
        ax.set_xscale("log")
        ax.set_xticks(ds)
        ax.set_xticklabels([str(x) for x in ds])
        ax.set_title(f"最小密度 vs d（{α_label[α]}）", fontsize=12)
        ax.set_xlabel("维度 d（对数轴）")
        ax.set_ylabel("最小密度（min density，占比）")
        ax.grid(True, alpha=0.3, which="both")
        ax.legend(fontsize=8)
    fig.suptitle("图2  最小密度 vs d：α=0.05 贴 1/(d+1) 临界线，α=0.10 结构表压到线下方", fontsize=12)
    cap(fig, "数据源：原始 JSON（f38b_w55_mind_fix result.json, tiers.medium.grids[d].cells[strategy][alpha].density）；"
             "Wilson 下界 >= 1-α 判据；tier=medium（rho=0.5）model-conditional。")
    save(fig, "fig2_mindensity.png",
         "RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json "
         "tiers.medium.grids[d].cells[strategy][alpha].density; alpha in {0.05,0.10}; d in {1,2,3,5,10}",
         "ref=1/(d+1); Wilson 下界>=1-alpha")


# ================================================================ FIG3
def fig3():
    q = load_json(QVALUE)
    eb = q["experiment_B"]
    pts = eb["spike"][0]["points"]["1"]
    cv = [p["cv"] for p in pts]
    lift = [p["oracle_lift"] * 100.0 for p in pts]  # pp
    cross = eb["thresholds"]["spike_crossing"]["f=0.15"]["1"]
    cv_star = cross["x"]
    # 器械实测 CV 区间
    cvs = [rs["per_d"]["1"]["hazard_cv"] for rs in eb["rho_sweep"]]
    cv_lo, cv_hi = min(cvs), max(cvs)

    fig, ax = plt.subplots(figsize=(11, 6))
    # 器械实测 CV 阴影带
    ax.axvspan(cv_lo, cv_hi, color="#ffcccc", alpha=0.4,
               label=f"本器械实测 CV 区间 {cv_lo:.2f}-{cv_hi:.2f}")
    ax.plot(cv, lift, "-o", color="#d62728", ms=5, label="oracle - blind 保护提升")
    ax.axhline(5.0, ls="--", color="#1f77b4", lw=1.4, label="5pp 判据阈值")
    ax.axvline(cv_star, ls="--", color="k", lw=1.2,
               label=f"CV* ≈ {cv_star:.2f}")
    # 标注阈值穿越点
    ax.annotate(f"5pp 穿越 CV*≈{cv_star:.2f}\n(x_hi≈{cross['x_hi']:.2f})",
                xy=(cv_star, 5.0), xytext=(cv_star - 1.2, 3.0),
                fontsize=8, arrowprops=dict(arrowstyle="->", color="k"))
    # 器械实测区间内 oracle 最高仅约 +1.9pp
    ax.annotate(f"本器械 CV {cv_lo:.2f}-{cv_hi:.2f}\n(阴影带内 oracle <= +1.9pp)",
                xy=(0.25, 1.9), xytext=(0.15, 3.6), fontsize=8,
                arrowprops=dict(arrowstyle="->", color="#d62728"))
    ax.set_title("图3  q 的价值 vs 风险异质性：需 CV >≈2.3 才达 5pp，本器械 CV 仅 0.18-0.31", fontsize=12)
    ax.set_xlabel("风险异质性 hazard CV")
    ax.set_ylabel("保护提升 oracle - blind（百分点 pp）")
    ax.set_xlim(0, 3.0)
    ax.set_ylim(-0.5, 6.0)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    cap(fig, "数据源：原始 JSON（f38b_w55_qvalue result.json, experiment_B.spike[0].points['1'] + "
             "thresholds.spike_crossing['f=0.15']['1'] + rho_sweep[*].per_d['1'].hazard_cv）；f=0.15, seed=7。")
    save(fig, "fig3_qvalue_vs_cv.png",
         "RAW_JSON: f38b_w55_qvalue_20261127T152750Z/result.json "
         "experiment_B.spike[0].points['1'](cv,oracle_lift); "
         "thresholds.spike_crossing['f=0.15']['1'].x; rho_sweep[*].per_d['1'].hazard_cv",
         "5pp 阈值线; CV*≈2.2754; 器械实测 CV 阴影带")


# ================================================================ FIG4
# 来源：DATA_FREEZE §1.4 表 = [W报表]（execution/E7/SCALE_W53.md），未从原始 JSON 复算
FIG4_TABLE = {
    "n":       [100, 400, 1600],
    "bytes_dclean":  [2.14, 1.75, 1.51],
    "bytes_nullp95": [1.64, 0.94, 0.17],
    "graded_dclean": [2.53, 1.83, 1.64],
    "graded_nullp95":[2.10, 0.68, 0.10],
}

def fig4():
    t = FIG4_TABLE
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(t["n"], t["bytes_dclean"], "-o", color="#1f77b4", ms=5, label="bytes: Δclean")
    ax.plot(t["n"], t["bytes_nullp95"], "--o", color="#1f77b4", ms=4, alpha=0.6,
            label="bytes: null_p95")
    ax.plot(t["n"], t["graded_dclean"], "-s", color="#d62728", ms=5, label="graded: Δclean")
    ax.plot(t["n"], t["graded_nullp95"], "--s", color="#d62728", ms=4, alpha=0.6,
            label="graded: null_p95")
    ax.set_xscale("log")
    ax.set_xticks(t["n"])
    ax.set_xticklabels([str(x) for x in t["n"]])
    ax.axhline(0, color="k", lw=0.6, alpha=0.5)
    ax.set_xlim(70, 2000)
    ax.set_ylim(0, 3.2)
    ax.set_title("图4  画布放大后效应收敛：n≥400 稳定 ~+1.5pp；n=19 的 +5~7pp 是抽样膨胀", fontsize=12)
    ax.set_xlabel("画布规模 n（对数轴）")
    ax.set_ylabel("效应量（百分点 pp）")
    ax.grid(True, alpha=0.3, which="both")
    # 注释：n=19 真实锚 +5.319/+7.092；n=19 合成落在 null 带内（置于轴内左上）
    ax.annotate("n=19 真实锚（W51 原值）\nbytes +5.319pp / graded +7.092pp\n"
                "= 抽样膨胀（落在同尺寸 null 带内）",
                xy=(100, 2.52), xytext=(78, 2.98), fontsize=8.5,
                arrowprops=dict(arrowstyle="->", color="k"),
                bbox=dict(boxstyle="round", fc="#fff8dc", ec="gray"))
    ax.legend(fontsize=8, ncol=2, loc="lower left")
    cap(fig, "数据源：取自 W 报表（execution/E7/SCALE_W53.md §2/§6 = DATA_FREEZE §1.4），"
             "未从原始 JSON 复算；n=19 原值以注释标出，不计入放大曲线点。")
    save(fig, "fig4_canvas_scale.png",
         "[W报表] DATA_FREEZE §1.4 (execution/E7/SCALE_W53.md §2/§6) - 取自 W 报表，未从原始 JSON 复算",
         "n in {100,400,1600}; n=19 真实锚以注释标出")


# ================================================================ FIG5
def fig5():
    cells = load_json(CLOSED)["cells"]
    ds = [1, 3, 5]
    fig, ax = plt.subplots(figsize=(11, 6))
    colors = {1: "#1f77b4", 3: "#ff7f0e", 5: "#2ca02c"}
    for dv in ds:
        cell = next(c for c in cells if c["tier"] == "medium" and c["d"] == dv)
        oracle = cell["oracle"]["prot_heldout"]["point"]
        rs = [r for r in cell["rounds"] if 1 <= r["round"] <= 5]
        rounds = [r["round"] for r in rs]
        ratios = [r["prot_heldout"]["point"] / oracle * 100.0 for r in rs]
        ax.plot(rounds, ratios, "-o", ms=5, color=colors[dv], label=f"d = {dv}")
    ax.axhline(100.0, ls="--", color="k", lw=1.0, alpha=0.6, label="oracle 基准 100%")
    ax.axhspan(90.0, 99.0, color="#fff3cd", alpha=0.5)
    ax.annotate("1-2 轮即达 90-99%", xy=(1.5, 94), xytext=(2.2, 80),
                fontsize=9, arrowprops=dict(arrowstyle="->", color="k"))
    ax.set_title("图5  闭环收敛：q0=0.5 起步，1-2 轮即达 oracle 的 90-99%", fontsize=12)
    ax.set_xlabel("轮次（round）")
    ax.set_ylabel("保护率相对 oracle 的比值（%）")
    ax.set_xticks([1, 2, 3, 4, 5])
    ax.set_ylim(75, 110)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)
    cap(fig, "数据源：原始 JSON（f38b_w54_closedloop results.json, cells[tier=medium,d]); "
             "ratio(r)=rounds[r].prot_heldout.point / oracle.prot_heldout.point; r=1..5。")
    save(fig, "fig5_closedloop.png",
         "RAW_JSON: f38b_w54_closedloop_20261127T150126Z/results.json "
         "cells[tier=medium,d in {1,3,5}]: rounds[r].prot_heldout.point / oracle.prot_heldout.point, r=1..5",
         "100% oracle 基准; 90-99% 带")


# ================================================================ FIG6
def fig6():
    d = load_json(MIND)["tiers"]["medium"]["grids"]
    ds = [1, 2, 3, 5, 10]
    alphas = ["0.01", "0.05", "0.1"]  # JSON 键为 '0.1'
    labels = {"0.01": "α=0.01", "0.05": "α=0.05", "0.1": "α=0.10"}
    colors = {"0.01": "#1f77b4", "0.05": "#ff7f0e", "0.1": "#2ca02c"}
    fig, ax = plt.subplots(figsize=(11, 6))
    for α in alphas:
        ys = [d[str(x)]["cells"]["spacing_blind"][α]["density"] / 1.0 * 100.0 for x in ds]
        ax.plot(ds, ys, "-o", ms=5, color=colors[α], label=labels[α])
    # 数值区间标注
    allv = [d[str(x)]["cells"]["spacing_blind"][α]["density"] * 100.0
            for α in alphas for x in ds]
    ax.annotate(f"数值区间 {min(allv):.2f}% - {max(allv):.2f}%",
                xy=(5, 10), xytext=(6.0, 30), fontsize=9,
                arrowprops=dict(arrowstyle="->", color="k"))
    ax.set_title("图6  X1（spacing_blind）相对稠密密度：7.81%-49.22%，随 d 增大而下降", fontsize=12)
    ax.set_xlabel("维度 d")
    ax.set_ylabel("密度比（相对稠密 1.0，%）")
    ax.set_xticks(ds)
    ax.set_ylim(0, 55)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=9)
    cap(fig, "数据源：原始 JSON（f38b_w55_mind_fix result.json, tiers.medium.grids[d].cells.spacing_blind[alpha].density）/1.0*100%；"
             "与 DATA_FREEZE §1.2 一致。")
    save(fig, "fig6_x1_vs_dense.png",
         "RAW_JSON: f38b_w55_mind_fix_20261127T154714Z/result.json "
         "tiers.medium.grids[d].cells.spacing_blind[alpha].density / 1.0 * 100%",
         "alpha in {0.01,0.05,0.10}; 区间 7.81%-49.22%")


# ================================================================ 校验 + provenance
def verify():
    from PIL import Image
    for rec in saved:
        im = Image.open(rec["file"])
        im.load()
        rec["verify"] = {
            "format": im.format,
            "mode": im.mode,
            "pixels": f"{im.width}x{im.height}",
            "ok": im.width > 0 and im.height > 0,
        }
        im.close()


def write_provenance():
    lines = []
    lines.append("# E9 / W57 叶1 - 图表来源（FIGURES_PROVENANCE）")
    lines.append("")
    lines.append(f"- 生成时间：{NOW}")
    lines.append(f"- 生成脚本：`execution/E9/make_figures.py`（可复跑）")
    lines.append(f"- 中文字体：`{FONT}`（回退链：{FONT_CHAIN}）")
    lines.append(f"- 统一 DPI：{DPI}（>= 160，满足要求）")
    lines.append("- 数据口径：tier=medium（v3 hazard rho=0.5）model-conditional；"
                 "不推真实世界 / 不宣称产品可用 / 不宣称 causal / 不宣称闭合。")
    lines.append("")
    lines.append("| 图 | 文件 | 像素(WxH) | dpi | 字体 | 数据源 | 校验 |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in saved:
        v = r.get("verify", {})
        lines.append(
            f"| {r['name']} | `assets/{r['name']}` | {v.get('pixels','?')} | {DPI} | "
            f"{FONT} | {r['source']} | {v.get('format','?')} 可读={v.get('ok')} |")
    lines.append("")
    lines.append("## 逐图说明")
    lines.append("")
    for r in saved:
        v = r.get("verify", {})
        lines.append(f"### {r['name']}")
        lines.append(f"- 数据源：{r['source']}")
        lines.append(f"- 图注要点：{r['caption']}")
        lines.append(f"- 像素：{v.get('pixels','?')}（dpi={DPI}，mode={v.get('mode','?')}，"
                     f"重新打开校验={'通过' if v.get('ok') else '失败'}）")
        lines.append("")
    lines.append("## 字体回退链")
    lines.append("")
    lines.append(f"探测顺序（Microsoft YaHei 优先，缺字回退 SimHei，再缺回退并记录）：`{FONT_CHAIN}`。")
    lines.append(f"实际采用：`{FONT}`。")
    if FONT != "Microsoft YaHei":
        lines.append(f"> 注意：Microsoft YaHei 不可用，已回退采用 `{FONT}`，缺字风险已记录。")
    else:
        lines.append("> Microsoft YaHei 可用，主字体生效，未触发回退。")
    lines.append("")
    lines.append("## 数据来源类别汇总")
    lines.append("")
    lines.append("- `[JSON]`（由 `test_reports/f38/` 原始结果 JSON 抽取）：fig1 / fig2 / fig3 / fig5 / fig6。")
    lines.append("- `[W报表]`（取自 W 报表，未从原始 JSON 复算）：fig4（DATA_FREEZE §1.4，"
                 "源自 execution/E7/SCALE_W53.md §2/§6）。")
    lines.append("")
    path = ROOT / "execution" / "E9" / "assets" / "FIGURES_PROVENANCE.md"
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    return path


def main():
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()
    verify()
    prov = write_provenance()
    print("FONT:", FONT)
    print("FONT_CHAIN:", FONT_CHAIN)
    print("DPI:", DPI)
    for r in saved:
        v = r.get("verify", {})
        print(f"{r['name']}: {v.get('pixels')} {v.get('format')} readable={v.get('ok')}")
    print("PROVENANCE:", prov)


if __name__ == "__main__":
    main()
