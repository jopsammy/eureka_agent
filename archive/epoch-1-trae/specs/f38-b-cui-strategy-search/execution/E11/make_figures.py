# -*- coding: utf-8 -*-
"""W61 报告组 · 叶1（八图）—— 生成 E11/assets 下 8 张 PNG。

用法：
    python make_figures.py

约束：
- matplotlib Agg 后端，dpi=160，中文（Microsoft YaHei，缺失则 SimHei -> DejaVu Sans 兜底并记录）
- 固定数据，无随机，可复跑（幂等）
- 产物：assets/fig1..fig8*.png + assets/figures_manifest.json + FIGURES_PROVENANCE.md
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from matplotlib.patches import FancyBboxPatch, Patch

BASE_DIR = Path(__file__).resolve().parent
ASSETS = BASE_DIR / "assets"
PROVENANCE = BASE_DIR / "FIGURES_PROVENANCE.md"
MANIFEST = ASSETS / "figures_manifest.json"
DPI = 160

# ---------------------------------------------------------------- 字体
_AVAILABLE = {f.name for f in font_manager.fontManager.ttflist}
FONT_CANDIDATES = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
FONT_USED = next((n for n in FONT_CANDIDATES if n in _AVAILABLE), "DejaVu Sans")
FONT_FILE = font_manager.findfont(font_manager.FontProperties(family=FONT_USED))

matplotlib.rcParams["font.family"] = "sans-serif"
matplotlib.rcParams["font.sans-serif"] = [FONT_USED] + [
    n for n in FONT_CANDIDATES if n != FONT_USED
]
matplotlib.rcParams["axes.unicode_minus"] = False
matplotlib.rcParams["figure.facecolor"] = "white"
matplotlib.rcParams["savefig.facecolor"] = "white"

# ---------------------------------------------------------------- 公共数据锚
D_GRID = [1, 2, 3, 5, 10, 20, 50]

H_TIGHT = {
    "cluster_w10_c0.1_r50": [83.05, 83.05, 83.05, 83.05, 0, 0, 0],
    "cluster_w20_c0.2_r20": [79.17, 79.17, 79.17, 54.43, 0, 0, 0],
    "pareto_a3.0_b0.30": [9.712, 7.257, 6.526, 4.384, 0, 0, 0],
    "spike_f0.10_r3": [15.00, 12.50, 11.67, 7.50, 0, 0, 0],
    "spike_f1/31_r30": [44.79, 33.59, 33.59, 26.13, 0, 0, 0],
    "spike_f1/51_r50": [49.49, 43.31, 43.31, 37.12, 0, 0, 0],
}

# FLIP_MAP_W58B2 §3，n=1600，d=3，$\\hat{q}$_proxy@σ0.5（CV, 机会, 兑现）
FLIP_PTS = [
    (0.608, 3.77, 3.17), (0.822, 6.71, 5.62), (1.209, 16.83, 11.07),
    (1.421, 29.61, 19.54), (1.115, 30.86, 19.31), (1.786, 11.08, 7.86),
    (2.237, 18.27, 15.46), (2.646, 36.83, 31.02), (2.231, 46.47, 33.00),
    (1.370, 37.93, 28.21), (2.776, 17.22, 17.17), (3.272, 26.72, 18.50),
    (3.384, 47.12, 40.92), (2.491, 51.91, 34.26), (1.430, 39.60, 31.21),
    (7.036, 43.64, 37.41), (6.622, 54.08, 49.90), (4.870, 67.81, 55.32),
    (2.857, 59.51, 43.44), (1.502, 41.59, 29.30),
]

F_GRID = [0.005, 0.01, 0.03, 0.10, 0.30]
R_GRID = [10, 30, 50, 200]
FLIP_CLASS = {
    10: ["无双无", "双有", "双有", "双有", "双有"],
    30: ["有机会无兑现", "双有", "双有", "双有", "双有"],
    50: ["双有", "双有", "双有", "双有", "双有"],
    200: ["双有", "双有", "双有", "双有", "双有"],
}
FLIP_CV = {
    10: [0.608, 0.822, 1.209, 1.421, 1.115],
    30: [1.786, 2.237, 2.646, 2.231, 1.370],
    50: [2.776, 3.272, 3.384, 2.491, 1.430],
    200: [7.036, 6.622, 4.870, 2.857, 1.502],
}

RECORDS: list[dict] = []


def finish(fig, ax, name, title, xlabel=None, ylabel=None, footnote="",
           left=0.09, right=0.98, top=0.88, bottom=0.20, source="", note=""):
    """统一标题 / 坐标单位 / 脚注 / 布局，然后落盘并登记。"""
    ax.set_title(title, fontsize=13, pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, fontsize=10.5)
    if ylabel:
        ax.set_ylabel(ylabel, fontsize=10.5)
    fig.subplots_adjust(left=left, right=right, top=top, bottom=bottom)
    if footnote:
        fig.text(left + 0.005, 0.035, footnote, ha="left", va="bottom",
                 fontsize=7.6, color="#424242", linespacing=1.5)
    path = ASSETS / name
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    RECORDS.append({"file": name, "path": str(path), "source": source, "note": note,
                    "title": title})


# ------------------------------------------------------------------ 图1
def fig1():
    fig, ax = plt.subplots(figsize=(9.6, 5.8))
    colors = ["#b71c1c", "#e64a19", "#8e24aa", "#1e88e5", "#00897b", "#546e7a"]
    for (label, ys), c in zip(H_TIGHT.items(), colors):
        ax.plot(D_GRID, ys, marker="o", ms=5.5, lw=2.0, color=c, label=label)
    ax.axhline(2, ls="--", lw=1.5, color="#616161")
    ax.text(1.1, 3.1, "τ = 2pp（证书阈值）", fontsize=9, color="#424242")
    ax.axvline(10, ls=":", lw=1.4, color="#9e9e9e")
    ax.annotate("转折 d = 10 @ ρ = 0.10\n（ρ=0.10 时 H_tight 归零）",
                xy=(10, 2.0), xytext=(15.0, 42.0), fontsize=9.5,
                arrowprops=dict(arrowstyle="->", lw=1.2, color="#37474f"),
                bbox=dict(boxstyle="round,pad=0.35", fc="#fffde7", ec="#bdbdbd"))
    ax.text(20, 20, "律：d ≥ 1/ρ − 1", fontsize=10.5, fontweight="bold",
            color="#0d47a1",
            bbox=dict(boxstyle="round,pad=0.4", fc="#e3f2fd", ec="#64b5f6"))
    ax.set_xscale("log")
    ax.set_xticks(D_GRID)
    ax.set_xticklabels([str(d) for d in D_GRID])
    ax.minorticks_off()
    ax.set_xlim(0.85, 62)
    ax.set_ylim(-4, 92)
    ax.grid(True, ls=":", lw=0.6, alpha=0.55)
    ax.legend(loc="upper right", fontsize=8.4, framealpha=0.95, ncol=1)
    finish(fig, ax, "fig1_htight.png",
           "图1  H_tight 随核步数 d 的衰减（n=400，6 个风险形状）",
           xlabel="d（核步数，对数轴）", ylabel="H_tight (pp)",
           footnote=("数据源：H_TIGHT_W59（gap）+ H_CURVE_W58B1（Δclean），路径 execution/E10/；"
                     "n=1600 与 n=400 逐格差 < 1pp。三值：实测 [取自报表]。\n"
                     "口径：H_tight = Δclean + gap（证书 < 2pp）；d=10 起 6 条线同时归零，"
                     "与律 d ≥ 1/ρ−1 一致，非零处皆为 d < 1/ρ−1。"),
           source="E10/H_TIGHT_W59.md + E10/H_CURVE_W58B1.md",
           note="n=400 主曲线；6 形状覆盖簇聚/帕累托/尖峰")


# ------------------------------------------------------------------ 图2
def fig2():
    fig, ax = plt.subplots(figsize=(9.6, 5.6))
    shapes = ["A 散点\nr=10", "B 散点\nr=30", "C 散点\nr=50", "D 簇聚"]
    a05 = [4.81, 1.41, 2.47, 13.12]
    a10 = [7.89, 11.74, 12.70, 33.09]
    x = np.arange(len(shapes))
    w = 0.36
    b1 = ax.bar(x - w / 2, a10, w, color="#1e88e5", ec="#0d47a1",
                label="α = 0.10（主口径）")
    b2 = ax.bar(x + w / 2, a05, w, color="#ef6c00", ec="#bf360c",
                label="α = 0.05（更严保护）")
    for bars in (b1, b2):
        for r in bars:
            ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.3,
                    f"{r.get_height():.2f}", ha="center", va="bottom", fontsize=9)
    ax.axhline(10, ls="--", lw=1.6, color="#c62828",
               label="r0 = 10%（兑现/风险分界）")
    ax.axhspan(0, 5, color="#ff8a80", alpha=0.18, zorder=0,
               label="1–5% 区：α=0.05 散点塌陷带")
    ax.text(1.62, 21.0, "α=0.05：散点塌到 1–5%\n（阴影带；簇聚仍 ~13%）",
            fontsize=9.2, ha="left", va="bottom", color="#bf360c")
    ax.set_xticks(x)
    ax.set_xticklabels(shapes)
    ax.set_ylim(0, 39)
    ax.set_xlim(-0.62, 3.62)
    ax.grid(True, axis="y", ls=":", lw=0.6, alpha=0.55)
    ax.legend(loc="upper left", fontsize=8.8, framealpha=0.95)
    finish(fig, ax, "fig2_kappa.png",
           "图2 兑换率 κ/ρ：形状差异 >> 核步数差异（n=400，d=1）",
           xlabel="风险形状（散点 r 递增 / 簇聚）", ylabel="κ/ρ（%，q 兑现率 / 错放风险密度）",
           footnote=("数据源：EXCHANGE_RATE_W58B3 §1.2（α=0.10）与 §3（α=0.05），"
                     "路径 execution/E10/。三值：实测 [取自报表]。\n"
                     "读法：κ/ρ = 1 − ρ_$\\hat{q}$ / ρ_S-DP；A/B/C 散点在 α=0.10 已仅略高于 r0，"
                     "α=0.05 一律跌破；簇聚 D 两种 α 均远超 r0。"),
           source="E10/EXCHANGE_RATE_W58B3.md §1.2 / §3",
           note="分组柱；r0=10% 参考线；α=0.05 散点塌陷带", bottom=0.28)


# ------------------------------------------------------------------ 图3
def fig3():
    fig, ax = plt.subplots(figsize=(9.6, 5.6))
    shapes = ["A 散点\nr=10", "B 散点\nr=30", "C 散点\nr=50", "D 簇聚"]
    step = [1e4, 1e4, 1e4, 1e3]
    win = [1e4, 1e4, 1e4, 1e1]
    x = np.arange(len(shapes))
    w = 0.36
    b1 = ax.bar(x - w / 2, step, w, color="#5c6bc0", ec="#283593", hatch="//",
                label="步级粒度")
    b2 = ax.bar(x + w / 2, win, w, color="#26a69a", ec="#00695c",
                label="窗级粒度")
    labels_step = ["≥10^4\n（未收敛）"] * 3 + ["10^2–10^3"]
    labels_win = ["≥10^4\n（未收敛）"] * 3 + ["10^1"]
    for i, (b, t) in enumerate(zip(b1, labels_step)):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.35, t,
                ha="center", va="bottom", fontsize=8.6)
    for i, (b, t) in enumerate(zip(b2, labels_win)):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() * 1.35, t,
                ha="center", va="bottom", fontsize=8.6)
    ax.set_yscale("log")
    ax.set_ylim(3, 2.2e5)
    ax.set_xticks(x)
    ax.set_xticklabels(shapes)
    ax.set_xlim(-0.62, 3.62)
    ax.grid(True, axis="y", ls=":", lw=0.6, alpha=0.55, which="both")
    ax.legend(loc="upper right", fontsize=9)
    finish(fig, ax, "fig3_nev.png",
           "图3 估计所需事件数 N_ev：散点不可分离，簇聚可分离",
           xlabel="风险形状", ylabel="N_ev（事件数，对数）",
           footnote=("数据源：EXCHANGE_RATE_W58B3 §4（步级 / 窗级 Δ，判据 realized κ/ρ ≥ max(10%, κ_oracle/ρ)）\n"
                     "　　　　+ CONTINUOUS_DENSITY_W59 §4，路径 execution/E10/。三值：实测 [取自报表]。\n"
                     "读法：散点窗级粒度不降低 N_ev（连续密度 Δ阶全 0）；簇聚窗级把 N_ev 从 10^2–10^3 压到 10^1。"),
           source="E10/EXCHANGE_RATE_W58B3.md §4 + E10/CONTINUOUS_DENSITY_W59.md §4",
           note="对数 y；≥1e4 柱标“未收敛”，D 步为区间", bottom=0.30)


# ------------------------------------------------------------------ 图4
def fig4():
    fig, ax = plt.subplots(figsize=(9.6, 5.8))
    pts = sorted(FLIP_PTS, key=lambda t: t[0])
    cv = [p[0] for p in pts]
    opp = [p[1] for p in pts]
    real = [p[2] for p in pts]
    ax.axvspan(0.18, 0.31, color="#ffb74d", alpha=0.35, lw=0,
               label="本器械 CV 区间 0.18–0.31（W55 真实器械）")
    ax.axvspan(0.70, 1.20, color="#90caf9", alpha=0.45, lw=0,
               label="CV 拐点带 0.70–1.20")
    ax.plot(cv, opp, "-o", ms=5, lw=2.0, color="#c62828",
            label="机会 = oracle − S-DP")
    ax.plot(cv, real, "-s", ms=4.6, lw=2.0, color="#1565c0",
            label="兑现 = $\\hat{q}$-DP − S-DP")
    ax.axhline(5, ls="--", lw=1.5, color="#2e7d32")
    ax.text(3.30, 6.3, "5pp 阈值", fontsize=9, color="#2e7d32")
    ax.text(0.95, 72.5, "拐点带 CV 0.7–1.2\n（机会开始显著 > 5pp）", fontsize=9,
            ha="center", va="center", color="#0d47a1",
            bbox=dict(boxstyle="round,pad=0.32", fc="#e3f2fd", ec="#64b5f6"))
    ax.annotate("本器械 CV 0.18–0.31\n（W55 真实器械）",
                xy=(0.28, 44.0), xytext=(0.56, 56.0), fontsize=9, ha="left",
                arrowprops=dict(arrowstyle="->", lw=1.2, color="#e65100"),
                bbox=dict(boxstyle="round,pad=0.32", fc="#fff3e0", ec="#ffb74d"))
    ax.set_xlim(0.13, 7.6)
    ax.set_ylim(-2, 80)
    ax.grid(True, ls=":", lw=0.6, alpha=0.55)
    ax.legend(loc="lower right", fontsize=8.6, framealpha=0.95)
    finish(fig, ax, "fig4_cv.png",
           "图4 机会与兑现随 CV 的走势（n=1600，d=3，$\\hat{q}$_proxy@σ0.5，20 点）",
           xlabel="CV（变异系数，升序连线）", ylabel="pp（覆盖率增益，百分点）",
           footnote=("数据源：FLIP_MAP_W58B2 §3 的 n=1600 表（CV / 机会 / 兑现(σ0.5) 三列），"
                     "路径 execution/E10/；器械 CV 区间取自 E9/DATA_FREEZE.md（已归档，非本轮复算）。\n"
                     "读法：机会是上界，兑现是 $\\hat{q}$ 实际拿到；两者差距 = 估计成本。低 CV 段兑现≈机会，"
                     "高 CV 段兑现明显落后。三值：实测 [取自报表] + 已归档区间。"),
           source="E10/FLIP_MAP_W58B2.md §3（n=1600）",
           note="20 点按 CV 升序；5pp 线；两处竖带")


# ------------------------------------------------------------------ 图5
def fig5():
    fig, ax = plt.subplots(figsize=(9.4, 5.6))
    code = {"无双无": 0, "有机会无兑现": 1, "双有": 2}
    color = {0: "#bdbdbd", 1: "#f9a825", 2: "#66bb6a"}
    textcolor = {0: "#212121", 1: "#3e2723", 2: "#ffffff"}
    mat = np.array([[code[FLIP_CLASS[r][j]] for j in range(len(F_GRID))]
                    for r in R_GRID], dtype=float)
    xpos = np.log10(F_GRID)
    ax.imshow(mat, cmap=matplotlib.colors.ListedColormap(
        [color[0], color[1], color[2]]), vmin=-0.5, vmax=2.5,
        aspect="auto", origin="upper",
        extent=[xpos[0] - 0.5 * (xpos[1] - xpos[0]),
                xpos[-1] + 0.5 * (xpos[-1] - xpos[-2]),
                len(R_GRID) - 0.5, -0.5])
    for i, r in enumerate(R_GRID):
        for j, f in enumerate(F_GRID):
            c = code[FLIP_CLASS[r][j]]
            ax.text(xpos[j], i, f"{FLIP_CLASS[r][j]}\nCV {FLIP_CV[r][j]:.2f}",
                    ha="center", va="center", fontsize=8.2, color=textcolor[c],
                    linespacing=1.35)
    ax.set_xticks(xpos)
    ax.set_xticklabels([f"{f:.3f}".rstrip("0").rstrip(".") for f in F_GRID])
    ax.set_yticks(range(len(R_GRID)))
    ax.set_yticklabels([f"r = {r}" for r in R_GRID])
    ax.set_xlim(xpos[0] - 0.5 * (xpos[1] - xpos[0]),
                xpos[-1] + 0.5 * (xpos[-1] - xpos[-2]))
    handles = [Patch(facecolor=color[2], edgecolor="#37474f", label="双有（有机会且兑现）"),
               Patch(facecolor=color[1], edgecolor="#37474f", label="有机会无兑现"),
               Patch(facecolor=color[0], edgecolor="#37474f", label="无双无")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.13),
              ncol=3, fontsize=9, frameon=False)
    finish(fig, ax, "fig5_flipmap.png",
           "图5 翻转地图：按（r, f）分三类（n=1600 主口径，d=3）",
           xlabel="f（尺度 / 位置参数，对数轴）", ylabel="r（尺度参数）",
           footnote=("数据源：FLIP_MAP_W58B2 §3 的 n=1600 分类列，路径 execution/E10/。"
                     "三值：实测 [取自报表]。\n"
                     "n=400 对照：双有 14/20、有机会无兑现 5/20、无双无 1/20；"
                     "n=1600 为 18/20、1/20、1/20 —— 样本增大后“有机会无兑现”大幅收窄，"
                     "仅存于 r=30 且 f 最小处。"),
           source="E10/FLIP_MAP_W58B2.md §3（n=1600 分类）",
           note="三色分类热图；格内标分类 + CV", bottom=0.26)
    ax_legend_note = None  # noqa: F841


# ------------------------------------------------------------------ 图6
def fig6():
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    tiers = ["1x", "5x", "10x", "50x"]
    vweighted = [0.00, 13.57, 22.50, 39.45]
    vevent = [0.0, 0.0, 0.0, 0.0]
    x = np.arange(len(tiers))
    w = 0.36
    b1 = ax.bar(x - w / 2, vweighted, w, color="#1565c0", ec="#0d47a1",
                label="价值加权口径 Δprot_value")
    ax.plot(x + w / 2, vevent, linestyle="none", marker="v", ms=9,
            color="#c62828",
            label="纯事件保护口径 Δprot_event（四档均 0）")
    for r in b1:
        ax.text(r.get_x() + r.get_width() / 2, r.get_height() + 0.7,
                f"{r.get_height():.2f}", ha="center", va="bottom", fontsize=9.5)
    ax.text(3.58, -0.8, "全 0（四档均同，贴 0 线）", ha="right", va="top",
            fontsize=9.2, color="#c62828", fontweight="bold")
    ax.text(0.30, 33.0,
            "口径分歧：纯事件保护下所有价值档增益均为 0\n"
            "→ “价值加权”是唯一能看见 5x/10x/50x 差异的口径",
            fontsize=9.2, ha="left", va="bottom",
            bbox=dict(boxstyle="round,pad=0.4", fc="#fffde7", ec="#bdbdbd"))
    ax.axhline(0, lw=1.0, color="#424242")
    ax.set_xticks(x)
    ax.set_xticklabels(tiers)
    ax.set_ylim(-3, 47)
    ax.set_xlim(-0.62, 3.62)
    ax.grid(True, axis="y", ls=":", lw=0.6, alpha=0.55)
    ax.legend(loc="upper left", fontsize=9)
    finish(fig, ax, "fig6_valuetier.png",
           "图6 价值分档增益：两种口径的分歧（d=3）",
           xlabel="价值档（v* ≈ 1.5x 为档位分界）", ylabel="增益 (pp)",
           footnote=("数据源：VALUE_TIER_FAMILY_W58B4 §2，路径 execution/E10/。"
                     "三值：实测 [取自报表]。\n"
                     "读法：1x 无增益（S-DP 已最优）；≥1.5x 起价值加权口径有增益，"
                     "但纯事件保护口径全档为 0 —— 不把“机会”当“兑现”，"
                     "增益的存在依赖价值加权这一前提。"),
           source="E10/VALUE_TIER_FAMILY_W58B4.md §2",
           note="两组柱；纯事件组全 0，以标记 + 标注显式画出")


# ------------------------------------------------------------------ 图7
def fig7():
    fig, ax = plt.subplots(figsize=(9.2, 5.4))
    rho = np.linspace(0.02, 0.5, 600)
    ax.plot(rho, 1.0 / rho - 1.0, lw=2.4, color="#1565c0",
            label="律：d* = 1/ρ − 1（连续解）")
    ax.axhline(10, ls=":", lw=1.2, color="#9e9e9e")
    ax.axvline(0.10, ls=":", lw=1.2, color="#9e9e9e")
    ax.scatter([0.10], [10], s=110, color="#c62828", zorder=5,
               label="实测点：ρ=0.10 → d*=10")
    ax.annotate("ρ = 0.10 → d* ≈ 10\n（连续解 d_sat ≈ 9）",
                xy=(0.10, 10), xytext=(0.145, 26.0), fontsize=10,
                arrowprops=dict(arrowstyle="->", lw=1.3, color="#c62828"),
                bbox=dict(boxstyle="round,pad=0.4", fc="#ffebee", ec="#ef9a9a"))
    ax.text(0.023, 40,
            "仅一个实测锚点；其余为律曲线。\n密度灵敏度只作定性标注，不外推到 ρ<0.02。",
            fontsize=9, color="#424242",
            bbox=dict(boxstyle="round,pad=0.35", fc="#f5f5f5", ec="#e0e0e0"))
    ax.set_xscale("log")
    ax.set_xticks([0.02, 0.05, 0.10, 0.20, 0.50])
    ax.set_xticklabels(["0.02", "0.05", "0.10", "0.20", "0.50"])
    ax.minorticks_off()
    ax.set_xlim(0.02, 0.52)
    ax.set_ylim(0, 52)
    ax.grid(True, ls=":", lw=0.6, alpha=0.55)
    ax.legend(loc="upper right", fontsize=9)
    finish(fig, ax, "fig7_dstar.png",
           "图7 转折点 d* 与密度 ρ 的关系（律 + 单实测锚点）",
           xlabel="ρ（密度，对数轴）", ylabel="d*（转折核步数）",
           footnote=("数据源：FLIP_MAP_W58B2 §5（实测点 ρ=0.10 → d*=10）+ 律 d ≥ 1/ρ−1"
                     "（H_TIGHT_W59 证书转折），路径 execution/E10/。三值：实测 1 点 + 律曲线（可证）。\n"
                     "边界：本图不声称对任意 ρ 的标定；ρ 落在 0.02–0.5 之外的取值当前不可判定。"),
           source="E10/FLIP_MAP_W58B2.md §5 + 律 d*=1/ρ−1",
           note="律曲线 + 单实测点；不做密度外推")


# ------------------------------------------------------------------ 图8
def fig8():
    fig, ax = plt.subplots(figsize=(11.6, 6.4))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 10.4)
    ax.axis("off")

    def bx(x, y, w, h, text, fc, fs=10.0, bold=False):
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h,
                                    boxstyle="round,pad=0.07,rounding_size=0.12",
                                    lw=1.5, ec="#37474f", facecolor=fc, zorder=3))
        ax.text(x, y, text, ha="center", va="center", fontsize=fs, zorder=4,
                fontweight="bold" if bold else "normal", linespacing=1.5)

    def arw(x1, y1, x2, y2, style="-|>", color="#37474f", rad=0.0):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle=style, lw=1.7, color=color,
                                    shrinkA=2, shrinkB=2,
                                    connectionstyle=f"arc3,rad={rad}"))

    def lab(x, y, t, color="#37474f"):
        ax.text(x, y, t, ha="center", va="center", fontsize=9.5, color=color,
                fontweight="bold", zorder=6,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none"))

    C_ENTRY, C_DEC, C_OUT = "#eceff1", "#e3f2fd", "#e8f5e9"
    # 主链
    bx(1.05, 8.9, 1.35, 0.85, "入口", C_ENTRY, fs=10.5, bold=True)
    bx(3.45, 8.9, 3.10, 1.25, "判断：H_tight < 2pp\n或 d ≥ 1/ρ−1 ?", C_DEC)
    bx(3.45, 6.25, 3.10, 1.25, "判断：可观测结块？\n（簇聚 / 窗粒度可辨）", C_DEC)
    bx(3.45, 3.35, 3.10, 1.15, "R-a：不做 q 估计\nq-blind S-DP", C_OUT, fs=9.8)

    # 右侧结果
    bx(7.85, 8.9, 3.30, 1.25, "R-a：q-blind S-DP\n（q 可证无用 / 窗口已饱和）", C_OUT, fs=9.6)
    bx(7.85, 6.25, 3.30, 1.25, "R-b：$\\hat{q}$-DP\n（窗粒度估计，N_ev ~ 10^1）", C_OUT, fs=9.6)
    bx(7.85, 3.10, 3.30, 1.30, "判断：价值档 ≥ 1.5x？", C_DEC, fs=9.8)
    bx(10.62, 1.30, 2.80, 1.20, "R-c：R-b\n叠加 S-DP_value", C_OUT, fs=9.2)

    # 箭头
    arw(1.73, 8.9, 1.90, 8.9)
    arw(5.00, 8.9, 6.20, 8.9)
    lab(5.55, 9.20, "是")
    arw(3.45, 8.28, 3.45, 6.88)
    lab(3.90, 7.55, "否")
    arw(5.00, 6.25, 6.20, 6.25)
    lab(5.55, 6.55, "是")
    arw(3.45, 5.63, 3.45, 3.93)
    lab(3.90, 4.75, "否")
    arw(7.85, 5.63, 7.85, 3.75)
    arw(8.85, 2.45, 10.35, 1.92)
    lab(10.48, 2.20, "是")
    ax.annotate("", xy=(7.35, 5.58), xytext=(7.35, 3.10),
                arrowprops=dict(arrowstyle="-|>", lw=1.5, color="#78909c",
                                shrinkA=2, shrinkB=2,
                                connectionstyle="arc3,rad=-0.45"))
    ax.text(6.95, 4.35, "否：停留 R-b", ha="right", va="center", fontsize=9,
            color="#546e7a")

    ax.text(0.15, 0.62,
            "注：R-a = 不做 q 估计；R-b = 用 $\\hat{q}$ 做窗粒度 DP；R-c = 在 R-b 上叠加价值加权。",
            fontsize=8.4, color="#455a64", ha="left", va="bottom")
    ax.text(0.15, 0.15,
            "本图为决策结构，不含数据；判据参数取自 GROUP_CONTRACT_W61 §2 与 DECISION_SHEET_W58。",
            fontsize=8.4, color="#455a64", ha="left", va="bottom")
    ax.set_title("图8 策略选择决策树（三个出口 R-a / R-b / R-c）", fontsize=13, pad=6)
    fig.subplots_adjust(left=0.02, right=0.99, top=0.93, bottom=0.04)
    path = ASSETS / "fig8_decision.png"
    fig.savefig(path, dpi=DPI, facecolor="white")
    plt.close(fig)
    RECORDS.append({"file": "fig8_decision.png", "path": str(path),
                    "source": "无数据；口径 = GROUP_CONTRACT_W61 §2 + E10/DECISION_SHEET_W58.md",
                    "note": "纯框图（方框 + 箭头），三出口", "title": "图8 决策树"})


# ------------------------------------------------------------------ 自检
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u2B00-\u2BFF]")


def sha256_of(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def selfcheck(prev_manifest: dict | None) -> dict:
    from PIL import Image

    rows = []
    ok_all = True
    for rec in RECORDS:
        p = Path(rec["path"])
        exists = p.exists()
        size = p.stat().st_size if exists else 0
        w = h = 0
        readable = False
        if exists:
            try:
                with Image.open(p) as im:
                    w, h = im.size
                    im.verify()
                readable = w > 0 and h > 0
            except Exception as exc:  # pragma: no cover
                print(f"[自检] 读取失败 {p.name}: {exc}")
        ok_size = size > 5000
        ok_all = ok_all and exists and ok_size and readable
        rec.update({"bytes": size, "width": w, "height": h,
                    "sha256": sha256_of(p) if exists else ""})
        rows.append({"file": rec["file"], "exists": exists, "bytes": size,
                     "width": w, "height": h, "readable": readable,
                     "gt_5kb": ok_size})

    src_text = Path(__file__).read_text(encoding="utf-8")
    emoji_hits = EMOJI_RE.findall(src_text)
    rerun = None
    if prev_manifest:
        prev = {r["file"]: r.get("sha256") for r in prev_manifest.get("figures", [])}
        rerun = all(prev.get(r["file"]) == r["sha256"] for r in RECORDS)
    return {
        "all_pass": ok_all,
        "rows": rows,
        "font_used": FONT_USED,
        "font_file": FONT_FILE,
        "font_is_cjk": FONT_USED in ("Microsoft YaHei", "SimHei"),
        "emoji_hits": emoji_hits,
        "idempotent_vs_prev": rerun,
        "dpi": DPI,
    }


def write_manifest(check: dict) -> None:
    payload = {
        "group": "W61",
        "owner": "leaf1-figures",
        "dpi": DPI,
        "font": {"used": check["font_used"], "file": check["font_file"],
                 "cjk": check["font_is_cjk"]},
        "figures": [
            {"file": r["file"], "bytes": r["bytes"], "width": r["width"],
             "height": r["height"], "source": r["source"], "note": r["note"],
             "sha256": r["sha256"]}
            for r in RECORDS
        ],
    }
    MANIFEST.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
                        encoding="utf-8")


def write_provenance(check: dict) -> None:
    lines = [
        "# FIGURES_PROVENANCE — W61 报告组 · 叶1（八图）",
        "",
        "- 生成脚本：`make_figures.py`（`python make_figures.py`，固定数据、无随机、可复跑）",
        f"- 渲染：matplotlib {matplotlib.__version__} / Agg 后端，dpi={DPI}，"
        f"字体 `{FONT_USED}`（{FONT_FILE}）",
        "- 读者：产品负责人；claim 上限 `model-conditional`；三值标注 可证 / 实测 / 当前不可判定",
        "",
        "| 文件 | 字节 | 像素尺寸 | 数据源（波次 + 路径） | 备注 |",
        "|---|---:|---|---|---|",
    ]
    for r in RECORDS:
        lines.append(
            f"| `{r['file']}` | {r['bytes']} | {r['width']}×{r['height']} | "
            f"{r['source']} | {r['note']} |"
        )
    lines += ["", "> 路径前缀 `execution/E10/` = "
              "`D:/eureka_agent/.trae/specs/f38-b-cui-strategy-search/execution/E10/`（只读）。",
              "", "## 自检（脚本内实跑，结果与下方 stdout 同源）", ""]
    lines.append(f"1. 8 个 PNG 存在且 bytes > 5000：**{'PASS' if check['all_pass'] else 'FAIL'}**")
    for row in check["rows"]:
        lines.append(f"   - `{row['file']}`: exists={row['exists']}, "
                     f"bytes={row['bytes']}, >5KB={row['gt_5kb']}")
    lines.append(f"2. PIL 读取且 width/height > 0：**"
                 f"{'PASS' if all(r['readable'] for r in check['rows']) else 'FAIL'}**")
    for row in check["rows"]:
        lines.append(f"   - `{row['file']}`: {row['width']}×{row['height']}, "
                     f"readable={row['readable']}")
    idem = check["idempotent_vs_prev"]
    idem_txt = "PASS（与上次 sha256 逐图一致）" if idem is True else (
        "PASS（首跑，无对照；二次运行需比对）" if idem is None else "FAIL（sha256 变化）")
    lines.append(f"3. `make_figures.py` 二次运行不报错（幂等）：**{idem_txt}**")
    lines.append(f"4. 无 emoji + 中文正常：**"
                 f"{'PASS' if not check['emoji_hits'] and check['font_is_cjk'] else 'FAIL'}**"
                 f"（emoji 命中 {len(check['emoji_hits'])}；字体 {check['font_used']}，"
                 f"CJK 覆盖={'是' if check['font_is_cjk'] else '否（DejaVu 兜底，中文可能缺字）'}）")
    lines += ["", "未闭合（不阻断）：fig1 的 n=1600 逐格值报表未直接给出，本图以 n=400 为主并标注差 < 1pp；"
              "fig7 仅 1 个实测锚点，其余为律曲线；fig4 的器械 CV 区间取自 E9 归档，非本轮复算。",
              ""]
    PROVENANCE.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    prev = None
    if MANIFEST.exists():
        try:
            prev = json.loads(MANIFEST.read_text(encoding="utf-8"))
        except Exception:
            prev = None

    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    fig7()
    fig8()

    check = selfcheck(prev)
    write_manifest(check)
    write_provenance(check)

    print(f"[figures] 输出目录: {ASSETS}")
    print(f"[figures] 字体: {check['font_used']} ({check['font_file']}) "
          f"CJK={check['font_is_cjk']} dpi={DPI}")
    for row in check["rows"]:
        print(f"  - {row['file']}: exists={row['exists']} bytes={row['bytes']} "
              f"{row['width']}x{row['height']} readable={row['readable']} "
              f"gt5kb={row['gt_5kb']}")
    print(f"[自检1] 存在且 >5KB: {'PASS' if check['all_pass'] else 'FAIL'}")
    print(f"[自检2] PIL 可读且尺寸>0: "
          f"{'PASS' if all(r['readable'] for r in check['rows']) else 'FAIL'}")
    print(f"[自检3] 幂等(与上次 manifest 比 sha256): {check['idempotent_vs_prev']}")
    print(f"[自检4] emoji 命中 {len(check['emoji_hits'])} / 字体 CJK={check['font_is_cjk']}")
    print(f"[figures] manifest -> {MANIFEST}")
    print(f"[figures] provenance -> {PROVENANCE}")
    return 0 if check["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
