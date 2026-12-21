# -*- coding: utf-8 -*-
"""E15 / W86 叶1·图：十张中文报告图（matplotlib, Agg, Microsoft YaHei, DPI=160）。

所有数字逐字取自 W86 任务卡给定值，未从原始 JSON 复算。
运行：python make_figures_w86.py
"""
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import ft2font
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Patch
from matplotlib.colors import ListedColormap
import numpy as np

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "assets_w86")
os.makedirs(OUT, exist_ok=True)
DPI = 160

# ----------------------------------------------------------------------------
# 字体与全局样式
# ----------------------------------------------------------------------------
avail = {f.name for f in fm.fontManager.ttflist}
CHOSEN = None
for cand in ["Microsoft YaHei", "SimHei", "DejaVu Sans"]:
    if cand in avail:
        CHOSEN = cand
        break
if CHOSEN is None:
    CHOSEN = "DejaVu Sans"

plt.rcParams["font.family"] = "sans-serif"
plt.rcParams["font.sans-serif"] = [CHOSEN, "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = DPI
plt.rcParams["savefig.dpi"] = DPI
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.labelsize"] = 10.5
plt.rcParams["xtick.labelsize"] = 9.5
plt.rcParams["ytick.labelsize"] = 9.5
plt.rcParams["legend.fontsize"] = 9
plt.rcParams["axes.edgecolor"] = "#4a4a4a"
plt.rcParams["axes.linewidth"] = 0.9

C_BLUE = "#1f4e79"
C_RED = "#c00000"
C_GREEN = "#2e7d32"
C_ORANGE = "#c55a11"
C_GRAY = "#595959"
C_LIGHT = "#eef3f8"
C_YELLOW = "#bf9000"
C_DARK = "#1f2933"


def save(fig, name, footer=None):
    if footer:
        fig.text(0.5, 0.004, footer, ha="center", va="bottom",
                 fontsize=8.0, color="#444444")
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("[saved] {:<24s} {:>8d} bytes".format(name, os.path.getsize(path)))


def panel(ax, x, y, w, h, title, body, fc, ec, fs=8.7, aspect=1.0,
          tc=C_DARK, title_fs=10.3):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.006,rounding_size=0.012",
        fc=fc, ec=ec, lw=1.4, mutation_aspect=aspect))
    ax.text(x + 0.010, y + h - 0.024, title, ha="left", va="top",
            fontsize=title_fs, fontweight="bold", color=ec)
    ax.text(x + 0.010, y + h - 0.070, body, ha="left", va="top",
            fontsize=fs, color=tc, linespacing=1.5)


def wrap(txt, width):
    return textwrap.fill(txt, width=width, break_long_words=False,
                         break_on_hyphens=False)


def arrow(ax, p1, p2, text=None, color="#37474f", rad=0.0, fs=8.0,
          tx=0.0, ty=0.0, ls="-", lw=1.5):
    ax.add_patch(FancyArrowPatch(
        p1, p2, arrowstyle="-|>", mutation_scale=13, lw=lw, color=color,
        linestyle=ls, connectionstyle="arc3,rad={}".format(rad),
        shrinkA=2, shrinkB=2))
    if text:
        mx = (p1[0] + p2[0]) / 2.0 + tx
        my = (p1[1] + p2[1]) / 2.0 + ty
        ax.text(mx, my, text, ha="center", va="center", fontsize=fs,
                color=color,
                bbox=dict(boxstyle="round,pad=0.16", fc="white",
                          ec="none", alpha=0.92))


# ----------------------------------------------------------------------------
# 图1 B4 架构
# ----------------------------------------------------------------------------
def fig1():
    fig, ax = plt.subplots(figsize=(13.2, 8.5))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    asp = 13.2 / 8.5

    panel(ax, 0.020, 0.610, 0.290, 0.350, "决策进程（producer / 模块0）",
          "每核步读 q 快照\n→ 得 p\n→ Bernoulli 采样\n热路径零锁 / O(1)",
          "#eaf1f8", C_BLUE, aspect=asp)
    panel(ax, 0.670, 0.610, 0.310, 0.350, "学习进程（cui learner / 模块14）",
          "消费特征事件\n更新 Hawkes / Beta 后验\n发布 q 快照",
          "#eaf5ea", C_GREEN, aspect=asp)
    panel(ax, 0.355, 0.745, 0.285, 0.170, "共享环 SharedRing",
          "SPSC 无锁\nRawArray 载荷 + RawValue head / tail\n先载荷后发布 head",
          "#fff4e8", C_ORANGE, aspect=asp, fs=8.4)
    panel(ax, 0.355, 0.520, 0.285, 0.170, "双缓冲快照 QSnapshot",
          "两缓冲 + 单调版本 + 原子 active / published\n先写非活动缓冲 → 写版本 → 翻 active",
          "#f3eefa", "#6a3d9a", aspect=asp, fs=8.2)
    panel(ax, 0.020, 0.100, 0.440, 0.300, "看护与回退",
          "心跳检测；崩溃重启 max_restarts=3\n回退最近已发布快照\n无快照或陈旧 → S0 fail-closed",
          "#f6f6f6", C_GRAY, aspect=asp, fs=8.8)
    panel(ax, 0.500, 0.100, 0.480, 0.300, "关键不变量",
          "热路径零锁 / O(1)（B4 int 桶）\n先载荷后发布 head，版本单调 + 原子切换\n陈旧 / 坏快照 → S0 fail-closed\n环满如实上报 dropped，不阻塞生产者",
          "#f6f6f6", "#37474f", aspect=asp, fs=8.8)

    arrow(ax, (0.310, 0.805), (0.355, 0.805), "写事件", ty=0.030, fs=7.4)
    arrow(ax, (0.640, 0.805), (0.670, 0.805), "消费", ty=0.030, fs=7.4)
    arrow(ax, (0.720, 0.610), (0.640, 0.612), "发布 q 快照", ty=-0.042,
          tx=0.02, fs=7.6)
    arrow(ax, (0.360, 0.612), (0.240, 0.610), "读 q 快照", ty=-0.042,
          tx=-0.01, fs=7.6)
    arrow(ax, (0.150, 0.400), (0.150, 0.610), "心跳 / 重启", tx=-0.052,
          ty=0.0, fs=7.8)
    arrow(ax, (0.445, 0.405), (0.400, 0.515), "崩溃 → 回退快照",
          color=C_RED, rad=0.0, ls="--", ty=-0.012, tx=0.095, fs=7.2)

    ax.text(0.5, 1.015, "图1  B4 架构：两进程 + 共享面", ha="center",
            va="bottom", fontsize=15, fontweight="bold", color=C_BLUE)
    save(fig, "fig1_arch_b4.png",
         "决策热路径只读 q 快照且零锁；学习侧异步发布版本化快照；陈旧 / 坏快照 / 无快照统一降级 S0。")


# ----------------------------------------------------------------------------
# 图2 性能
# ----------------------------------------------------------------------------
def fig2():
    fig = plt.figure(figsize=(13.2, 8.9))
    gs = fig.add_gridspec(2, 2, height_ratios=[1.05, 1.0],
                          hspace=0.46, wspace=0.25)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[0, 1])
    ax3 = fig.add_subplot(gs[1, :])

    methods = ["native", "inline", "B3", "B4"]
    lat = {
        "native": [13.20, 27.20, 193.90],
        "inline": [24.30, 51.60, 335.20],
        "B3": [16.50, 38.40, 6077.60],
        "B4": [12.10, 30.20, 77.90],
    }
    colors = {"native": "#8c8c8c", "inline": "#9dc3e6",
              "B3": C_ORANGE, "B4": C_GREEN}
    labels = ["p50", "p99", "p999"]
    x = np.arange(3)
    w = 0.20
    for i, m in enumerate(methods):
        xs = x + (i - 1.5) * w
        bars = ax1.bar(xs, lat[m], width=w, color=colors[m], label=m,
                       edgecolor="white", linewidth=0.6)
        for b, v in zip(bars, lat[m]):
            ax1.text(b.get_x() + b.get_width() / 2, v * 1.12, "{:.2f}".format(v),
                     ha="center", va="bottom", fontsize=6.9, rotation=90,
                     color="#333333")
    ax1.set_yscale("log")
    ax1.set_ylim(8, 26000)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylabel("延迟（µs，对数轴）")
    ax1.set_title("（a）延迟分位对比", fontsize=12)
    ax1.legend(ncol=4, loc="upper left", frameon=False, fontsize=8.4)
    ax1.grid(axis="y", ls=":", color="#bbbbbb", alpha=0.6)
    ax1.set_axisbelow(True)
    ax1.text(0.02, 0.60, "B3/native p99 = 1.4237", transform=ax1.transAxes,
             fontsize=8.2, color=C_ORANGE)

    thr = {"native": 64360, "inline": 33227, "B3": 31378, "B4": 68493}
    xs = np.arange(4)
    bars = ax2.bar(xs, [thr[m] for m in methods],
                   color=[colors[m] for m in methods], width=0.6,
                   edgecolor="white", linewidth=0.8)
    for b, m in zip(bars, methods):
        ax2.text(b.get_x() + b.get_width() / 2, thr[m] + 1600,
                 "{:,}".format(thr[m]), ha="center", va="bottom",
                 fontsize=8.6, color="#222222")
    ax2.set_xticks(xs)
    ax2.set_xticklabels(methods)
    ax2.set_ylim(0, 80000)
    ax2.set_ylabel("吞吐（steps/s）")
    ax2.set_title("（a）吞吐对比", fontsize=12)
    ax2.grid(axis="y", ls=":", color="#bbbbbb", alpha=0.6)
    ax2.set_axisbelow(True)

    ratios = [0.8433, 1.3508, 1.0000, 1.0814, 1.2158]
    rounds = np.arange(1, 6)
    ax3.axhline(1.2, color=C_RED, ls="--", lw=1.4, label="1.2× 参考线")
    ax3.axhline(1.0814, color=C_GRAY, ls=":", lw=1.2, label="中位 1.0814")
    ax3.plot(rounds, ratios, "-", color=C_BLUE, lw=1.2, alpha=0.5)
    ax3.scatter(rounds, ratios, s=110, color=C_BLUE, zorder=3,
                edgecolor="white", linewidth=1.0)
    for r, v in zip(rounds, ratios):
        va = "bottom" if v >= 1.2 else "top"
        dy = 0.022 if va == "bottom" else -0.022
        ax3.text(r, v + dy, "{:.4f}".format(v), ha="center", va=va,
                 fontsize=8.4, color="#222222")
    ax3.set_xlim(0.5, 5.5)
    ax3.set_ylim(0.75, 1.44)
    ax3.set_xticks(rounds)
    ax3.set_xticklabels(["第{}轮".format(i) for i in rounds])
    ax3.set_ylabel("B4 / native p99 比值")
    ax3.set_title("（b）B4 / native p99 逐轮比值（5 轮）", fontsize=12)
    ax3.grid(axis="y", ls=":", color="#bbbbbb", alpha=0.6)
    ax3.set_axisbelow(True)
    ax3.legend(loc="lower right", frameon=False, fontsize=8.6)
    ax3.text(0.012, 0.955,
             "中位 1.0814   最高 1.3508   2/5 轮 > 1.2×",
             transform=ax3.transAxes, va="top", fontsize=9.2, color="#222222",
             bbox=dict(boxstyle="round,pad=0.3", fc="#f7f7f7", ec="#cccccc"))

    fig.suptitle("图2  性能：B4 与基线对照", fontsize=15,
                 fontweight="bold", color=C_BLUE, y=1.005)
    save(fig, "fig2_perf.png",
         "micro n=20000×5；同流不同计算（B4 为 O(1) int 桶）；吞吐与延迟均取自同一组测量。")


# ----------------------------------------------------------------------------
# 图3 通道 A
# ----------------------------------------------------------------------------
def fig3():
    fig, ax = plt.subplots(figsize=(9.6, 5.6))
    data = np.ones((2, 3))
    ax.imshow(data, cmap=ListedColormap(["#dff0e2"]), vmin=0.0, vmax=1.0,
              aspect="auto")
    cells = [("L0", "6/6"), ("L1", "10/10"), ("L2", "3/3"),
             ("L3", "1/1"), ("L4", "1/1"), ("L5", "7/7")]
    for idx, (lv, val) in enumerate(cells):
        r, c = divmod(idx, 3)
        ax.text(c, r - 0.08, lv, ha="center", va="center",
                fontsize=22, fontweight="bold", color="#1b5e20")
        ax.text(c, r + 0.16, val, ha="center", va="center",
                fontsize=18, color="#2e7d32")
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 2, 1), minor=True)
    ax.grid(which="minor", color="white", lw=4.0)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xticks([])
    ax.set_yticks([])
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("图3  通道 A 28/28", fontsize=15, fontweight="bold",
                 color=C_BLUE, pad=12)
    save(fig, "fig3_ca.png",
         "L0–L5 六层过饱和机械化测试；合计 28/28；FAIL / BLOCKED / UNDECIDABLE 全 0；每格 = 通过数 / 用例总数。")


# ----------------------------------------------------------------------------
# 图4 红队
# ----------------------------------------------------------------------------
def fig4():
    fig, ax = plt.subplots(figsize=(9.0, 6.4))
    data = np.ones((8, 3))
    cmap = ListedColormap(["#2e7d32"])
    ax.imshow(data, cmap=cmap, vmin=0.5, vmax=1.5, aspect="auto")
    rows = list("ABCDEFGH")
    cols = ["案1", "案2", "案3"]
    ax.set_xticks(np.arange(-0.5, 3, 1), minor=True)
    ax.set_yticks(np.arange(-0.5, 8, 1), minor=True)
    ax.grid(which="minor", color="white", lw=2.5)
    ax.tick_params(which="minor", bottom=False, left=False)
    ax.set_xticks(range(3))
    ax.set_xticklabels(cols, fontsize=10.5)
    ax.set_yticks(range(8))
    ax.set_yticklabels(rows, fontsize=10.5)
    for r in range(8):
        for c in range(3):
            ax.text(c, r, "PASS", ha="center", va="center",
                    fontsize=12, fontweight="bold", color="white")
    legend = [Patch(fc="#2e7d32", ec="none", label="PASS"),
              Patch(fc="#c62828", ec="none", label="FAIL"),
              Patch(fc="#bf9000", ec="none", label="BLOCKED"),
              Patch(fc="#6d4c9f", ec="none", label="UNDECIDABLE")]
    ax.legend(handles=legend, ncol=4, loc="upper center",
              bbox_to_anchor=(0.5, -0.055), frameon=False, fontsize=9.2)
    ax.set_title("图4  红队 24/24（A–H × 案1–3）", fontsize=15,
                 fontweight="bold", color=C_BLUE, pad=24)
    ax.text(0.5, 1.012, "总计 24/24    yang_detected=true ∧ yin_pass=true",
            transform=ax.transAxes, ha="center", va="bottom",
            fontsize=10.2, color="#222222")
    fig.text(0.5, 0.012,
             "含 W84 新增 E2B / E3B 后 dev 26/26（24 原案 + 2 原生案）；正式 adapter 证据仍为 24/24。",
             ha="center", va="bottom", fontsize=8.2, color="#444444")
    save(fig, "fig4_rt.png")


# ----------------------------------------------------------------------------
# 图5 GN-004 三项
# ----------------------------------------------------------------------------
def fig5():
    fig, ax = plt.subplots(figsize=(13.8, 7.2))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ex = [0.020, 0.100, 0.380, 0.715, 0.985]
    heads = ["项", "发现", "修复", "证据"]
    hcols = [C_BLUE, C_RED, C_GREEN, C_GRAY]

    ax.add_patch(FancyBboxPatch((0.015, 0.885), 0.970, 0.070,
                                boxstyle="round,pad=0.004,rounding_size=0.008",
                                fc="#e9eef4", ec="#b8c4d4", lw=1.0))
    for i, h in enumerate(heads):
        ax.text((ex[i] + ex[i + 1]) / 2, 0.920, h, ha="center", va="center",
                fontsize=11, fontweight="bold", color=hcols[i])

    rows = [
        ("H1", "陈旧 q 无升级",
         "q 快照陈旧时缺少升级路径",
         "W85：STALE_MAX 上界 + is_stale + f1_stale_q + 降级 S0（已修）",
         "GN004_FIX_W85.md；f1_stale_q 计数；S0 降级路径"),
        ("H2", "坏快照无校验 / 不隔离",
         "坏快照无校验、不隔离，可能污染决策",
         "W85：snapshot_guard 版本 / schema / 内容哈希校验 + 隔离 .bad + 冷启动（已修）",
         "snapshot_guard 用例；.bad 隔离目录；冷启动日志"),
        ("H3", "锚点路由分裂",
         "W81–W84 文档在仓库根 E15，报表在 spec E15",
         "已迁入 execution/E15（已修）",
         "目录清单与文件路径核对"),
    ]
    top = 0.870
    rh = 0.240
    for ridx, (tag, name, disc, fix, evid) in enumerate(rows):
        y = top - (ridx + 1) * rh
        fc = "#fbfbfb" if ridx % 2 == 0 else "#ffffff"
        ax.add_patch(FancyBboxPatch((0.015, y + 0.008), 0.970, rh - 0.016,
                                    boxstyle="round,pad=0.003,rounding_size=0.008",
                                    fc=fc, ec="#d5d5d5", lw=0.8))
        ax.text(ex[0] + 0.024, y + rh / 2 - 0.012, tag, ha="left", va="center",
                fontsize=14, fontweight="bold", color=C_BLUE)
        ax.text(ex[0] + 0.020, y + rh / 2 - 0.048,
                wrap(name, 6),
                ha="left", va="center", fontsize=6.8, color=C_GRAY,
                linespacing=1.35)
        for ci, txt in [(1, disc), (2, fix), (3, evid)]:
            wrapped = wrap(txt, 24 if ci == 1 else (26 if ci == 2 else 18))
            ax.text(ex[ci] + 0.010, y + rh / 2, wrapped, ha="left", va="center",
                    fontsize=8.5, color="#222222", linespacing=1.6)

    ax.text(0.5, 1.015, "图5  GN-004 三项：发现 → 修复 → 证据", ha="center",
            va="bottom", fontsize=15, fontweight="bold", color=C_BLUE)
    fig.text(0.5, 0.012,
             "每项按「发现 → 修复 → 证据」逐列登记；H1 / H2 为 W85 修复项，H3 为锚点路由迁移。",
             ha="center", va="bottom", fontsize=8.2, color="#444444")
    save(fig, "fig5_gn004.png")


# ----------------------------------------------------------------------------
# 图6 时间线
# ----------------------------------------------------------------------------
def fig6():
    events = [
        ("W45", "度量纠偏"),
        ("W53", "扩画布"),
        ("W62", "手记转向"),
        ("W72", "四线反转 / O5"),
        ("W74", "v2 信号层"),
        ("W75", "B3 活体"),
        ("W76", "默认切 F1-v2"),
        ("W77", "真实通道A + 桥归一化 bug"),
        ("W78", "红队 24/24"),
        ("W79", "--baseline-prefix bug"),
        ("W81", "B4 架构 + 真实栈"),
        ("W82", "通道A 28/28 + 红队 24/24"),
        ("W83", "MDLT + 性能"),
        ("W84", "查漏补缺 6修4登记"),
        ("W85", "GN-004 H1/H2 修复"),
    ]
    fig, ax = plt.subplots(figsize=(15.2, 6.8))
    ax.set_xlim(-0.8, len(events) - 0.2)
    ax.set_ylim(-1.55, 1.95)
    ax.axis("off")

    ax.annotate("", xy=(len(events) - 0.35, 0), xytext=(-0.55, 0),
                arrowprops=dict(arrowstyle="-|>", color="#455a64", lw=2.4))
    key = {"W72", "W76", "W78", "W81", "W82", "W85"}
    for i, (w, lab) in enumerate(events):
        col = C_RED if w in key else C_BLUE
        ax.plot([i], [0], "o", ms=10 if w in key else 7.5, color=col,
                markeredgecolor="white", markeredgewidth=1.2, zorder=3)
        above = (i % 2 == 0)
        lvl = 0.55 if (i // 2) % 2 == 0 else 0.92
        y_text = lvl if above else -lvl
        y_end = y_text - 0.05 if above else y_text + 0.05
        ax.plot([i, i], [0.10 if above else -0.10, y_end],
                color=col, lw=0.9, alpha=0.7, zorder=1)
        ax.text(i, y_text, w, ha="center",
                va="bottom" if above else "top",
                fontsize=10.2, fontweight="bold", color=col)
        lab_wrapped = wrap(lab, 11)
        ax.text(i, y_text + (0.17 if above else -0.17), lab_wrapped, ha="center",
                va="bottom" if above else "top", fontsize=7.6,
                color="#333333", linespacing=1.35)

    ax.text(len(events) / 2 - 0.5, 1.86, "图6  W1 → W85 关键转折时间线",
            ha="center", va="top", fontsize=15, fontweight="bold",
            color=C_BLUE)
    fig.text(0.5, 0.012,
             "红色节点为关键转折；其余为同阶段推进节点。W82 双通道同轮达成，W84 完成查漏补缺，W85 收口 GN-004 H1/H2。",
             ha="center", va="bottom", fontsize=8.2, color="#444444")
    save(fig, "fig6_timeline.png")


# ----------------------------------------------------------------------------
# 图7 验收清单
# ----------------------------------------------------------------------------
def fig7():
    items = [
        ("①", "正式产品化", "PASS", ""),
        ("②", "较优贝叶斯 / 类贝叶斯计算（Hawkes）", "PASS", ""),
        ("③", "学习行为工程化", "PASS", ""),
        ("④", "架构独立（B3 / B4）", "PASS", ""),
        ("⑤", "评估 X* 逼近度", "WARN",
         "O5 仅 v5 合成 / 估计器级；live 无 oracle 不可测"),
        ("⑥", "性能代价可测", "PASS", ""),
        ("⑦", "策略确实稀疏", "PASS", ""),
        ("⑧", "完整接线", "PASS", ""),
        ("⑨", "通道A + 红队", "PASS", ""),
    ]
    fig, ax = plt.subplots(figsize=(13.0, 7.4))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    ax.add_patch(FancyBboxPatch((0.010, 0.895), 0.980, 0.070,
                                boxstyle="round,pad=0.003,rounding_size=0.008",
                                fc="#e9eef4", ec="#b8c4d4", lw=1.0))
    ax.text(0.030, 0.930, "手记 §117–130 九项验收", ha="left", va="center",
            fontsize=12.5, fontweight="bold", color=C_BLUE)
    ax.text(0.970, 0.930, "8 PASS + 1 WARN", ha="right", va="center",
            fontsize=11, fontweight="bold", color=C_YELLOW)

    top = 0.875
    rh = 0.092
    for i, (num, name, status, note) in enumerate(items):
        y = top - (i + 1) * rh
        if status == "PASS":
            fc, ec, tc = "#e8f5e9", "#2e7d32", "#1b5e20"
        else:
            fc, ec, tc = "#fff3cd", "#bf9000", "#7a5c00"
        ax.add_patch(FancyBboxPatch((0.015, y + 0.006), 0.970, rh - 0.012,
                                    boxstyle="round,pad=0.002,rounding_size=0.006",
                                    fc="#fcfcfc", ec="#e0e0e0", lw=0.7))
        ax.text(0.040, y + rh / 2, num, ha="center", va="center",
                fontsize=12, fontweight="bold", color=C_GRAY)
        ax.text(0.070, y + rh / 2, name, ha="left", va="center",
                fontsize=11, color="#222222")
        ax.add_patch(FancyBboxPatch((0.665, y + rh / 2 - 0.026), 0.105, 0.052,
                                    boxstyle="round,pad=0.002,rounding_size=0.012",
                                    fc=fc, ec=ec, lw=1.1))
        ax.text(0.7175, y + rh / 2, status, ha="center", va="center",
                fontsize=9.6, fontweight="bold", color=tc)
        if note:
            ax.text(0.785, y + rh / 2, wrap(note, 22),
                    ha="left", va="center", fontsize=8.0, color=tc)

    ax.text(0.5, 1.010, "图7  手记九项验收：8 PASS + 1 WARN", ha="center",
            va="bottom", fontsize=15, fontweight="bold", color=C_BLUE)
    fig.text(0.5, 0.012,
             "WARN 仅表示评估口径未覆盖 live oracle，不代表实现失败；其余八项为 PASS。",
             ha="center", va="bottom", fontsize=8.2, color="#444444")
    save(fig, "fig7_acceptance.png")


# ----------------------------------------------------------------------------
# 图8 稀疏性
# ----------------------------------------------------------------------------
def fig8():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 7.6),
                                   gridspec_kw={"width_ratios": [1.35, 1.0],
                                                "wspace": 0.28})

    names = ["v1-contam\n(sim)", "qhat-rate-v2\n(sim)", "Hawkes-v2\n(sim)",
             "real\nv1_tier1", "real\nv2_tier1", "冷启动\n先验", "实测\nlive"]
    vals = [0.2203, 0.0704, 0.0638, 0.0218, 0.0233, 0.0638, 0.0205]
    cols = [C_BLUE, C_BLUE, C_BLUE, C_ORANGE, C_ORANGE, C_GRAY, C_RED]
    xs = np.arange(len(names))
    bars = ax1.bar(xs, vals, color=cols, width=0.62, edgecolor="white",
                   linewidth=0.7)
    ax1.axhspan(0.02, 0.07, color="#f1c40f", alpha=0.15,
                label="2–7% 区间")
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.006,
                 "{:.4f}".format(v), ha="center", va="bottom",
                 fontsize=8.6, color="#222222")
    ax1.set_xticks(xs)
    ax1.set_xticklabels(names, fontsize=8.4)
    ax1.set_ylim(0, 0.255)
    ax1.set_ylabel("E[p]")
    ax1.set_title("（a）E[p]：仿真 / 真实 / 实测", fontsize=12)
    ax1.grid(axis="y", ls=":", color="#bbbbbb", alpha=0.6)
    ax1.set_axisbelow(True)
    ax1.legend(loc="upper right", frameon=False, fontsize=9)
    ax1.text(0.985, 0.62, "实测 p≈2%", transform=ax1.transAxes,
             ha="right", va="center", fontsize=10.5, fontweight="bold",
             color=C_RED,
             bbox=dict(boxstyle="round,pad=0.3", fc="#fdecea",
                       ec="#e6b8b7"))

    groups = ["v1-contam", "qhat-rate-v2", "Hawkes", "v2-anom"]
    theory = [0.0900, 0.0509, 0.0484, 0.0566]
    meas = [0.0888, 0.0433, 0.0437, 0.0499]
    gx = np.arange(len(groups))
    w = 0.36
    b1 = ax2.bar(gx - w / 2, theory, width=w, color="#9dc3e6",
                 label="理论", edgecolor="white", linewidth=0.6)
    b2 = ax2.bar(gx + w / 2, meas, width=w, color=C_GREEN,
                 label="实测", edgecolor="white", linewidth=0.6)
    for bars in (b1, b2):
        for b in bars:
            ax2.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.0018,
                     "{:.4f}".format(b.get_height()), ha="center",
                     va="bottom", fontsize=8.0, color="#222222")
    ax2.set_xticks(gx)
    ax2.set_xticklabels(groups, fontsize=8.8)
    ax2.set_ylim(0, 0.108)
    ax2.set_ylabel("固定点密度")
    ax2.set_title("（b）固定点密度：理论 vs 实测", fontsize=12)
    ax2.grid(axis="y", ls=":", color="#bbbbbb", alpha=0.6)
    ax2.set_axisbelow(True)
    ax2.legend(frameon=False, fontsize=9, loc="upper right")

    fig.suptitle("图8  策略稀疏性：E[p] 与固定点密度", fontsize=15,
                 fontweight="bold", color=C_BLUE, y=1.005)
    save(fig, "fig8_sparsity.png",
         "E[p] 落在 2–7% 区间，实测 live ≈2%；固定点密度理论与实测同量级。")


# ----------------------------------------------------------------------------
# 图9 O5
# ----------------------------------------------------------------------------
def fig9():
    fig, ax = plt.subplots(figsize=(12.6, 7.6))
    logL = np.array([3, 4, 5, 6, 7])
    o5 = np.array([0.0, 34.7, 59.8, 64.7, 82.0])

    ax.plot(logL, o5, "-o", color=C_BLUE, lw=2.2, ms=8,
            label="O5（d=5 vs S-DP）", zorder=3)
    for x, y in zip(logL, o5):
        if x == 5:
            ax.text(x + 0.10, y - 3.6, "{:.1f}%".format(y), ha="left",
                    va="top", fontsize=9.0, color=C_BLUE)
        else:
            ax.text(x, y + 2.6, "{:.1f}%".format(y), ha="center", va="bottom",
                    fontsize=9.0, color=C_BLUE)

    ax.plot([4, 5], [51.4, 62.0], "s", color=C_ORANGE, ms=10,
            label="W74 v2-anom", zorder=4)
    ax.annotate("+51.4%", (4, 51.4), xytext=(4.18, 44.0),
                color=C_ORANGE, fontsize=9.0,
                arrowprops=dict(arrowstyle="-", color=C_ORANGE, lw=1.0))
    ax.annotate("+62.0%", (5, 62.0), xytext=(5.38, 74.5),
                color=C_ORANGE, fontsize=9.0,
                arrowprops=dict(arrowstyle="-", color=C_ORANGE, lw=1.0))

    lstar = np.log10(1.9e3)
    ax.axvline(lstar, color=C_GREEN, ls="--", lw=1.3)
    ax.text(lstar + 0.08, 3.6, "N*≈1.9×10³（交叉）", color=C_GREEN,
            fontsize=8.8, va="bottom", ha="left")

    ax.set_xlim(2.85, 7.25)
    ax.set_ylim(-2, 92)
    ax.set_xlabel("log10 L")
    ax.set_ylabel("O5 优势（%）")
    ax.set_xticks(logL)
    ax.set_xticklabels([r"$10^{3}$", r"$10^{4}$", r"$10^{5}$",
                        r"$10^{6}$", r"$10^{7}$"])
    ax.grid(ls=":", color="#bbbbbb", alpha=0.6)
    ax.set_axisbelow(True)
    ax.set_title("图9  O5 优势 vs log10 L", fontsize=15,
                 fontweight="bold", color=C_BLUE, pad=14)

    ax2 = ax.twinx()
    el = np.array([2.0, 18.8, 19.1, 19.1, 20.0])
    ax2.plot(logL, el, "--", color=C_GRAY, lw=1.5, marker="^", ms=6,
             label="E[L] 优势")
    ax2.set_ylim(0, 25)
    ax2.set_ylabel("E[L] 优势（%）", color=C_GRAY)
    ax2.tick_params(axis="y", colors=C_GRAY)
    ax2.text(6.15, 20.6, "≈20% 饱和", color=C_GRAY, fontsize=9.0,
             ha="right", va="bottom")

    ax.text(0.985, 0.055,
            "1e7 = 82%（n=4，有噪声）\nO5 仅合成 / 估计器级",
            transform=ax.transAxes, ha="right", va="bottom",
            fontsize=8.8, color="#333333",
            bbox=dict(boxstyle="round,pad=0.35", fc="#f7f7f7",
                      ec="#cccccc"))

    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper left", frameon=False, fontsize=9)

    save(fig, "fig9_o5.png",
         "主曲线为 d=5 vs S-DP 的 log L = 3..7；W74 两点叠加于 1e4 / 1e5；E[L] 优势约 20% 后饱和。")


# ----------------------------------------------------------------------------
# 图10 fail-closed 状态机
# ----------------------------------------------------------------------------
def fig10():
    fig, ax = plt.subplots(figsize=(14.2, 8.9))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    asp = 14.2 / 8.9

    panel(ax, 0.020, 0.740, 0.240, 0.200, "正常",
          "learner 存活\n读最新已发布 q 快照\n按 p 做 Bernoulli 采样",
          "#e8f5e9", C_GREEN, aspect=asp, fs=8.6)
    panel(ax, 0.360, 0.740, 0.240, 0.200, "短暂崩溃",
          "回退最近已发布快照\n未超 STALE_MAX → 仍可服务\n看护重启（max_restarts=3）",
          "#fff3cd", C_YELLOW, aspect=asp, fs=8.6)
    panel(ax, 0.700, 0.740, 0.240, 0.200, "陈旧",
          "超 STALE_MAX\nis_ready=False\nf1_stale_q + 降级 S0",
          "#fdecea", C_RED, aspect=asp, fs=8.6)
    panel(ax, 0.020, 0.420, 0.240, 0.200, "无快照 / 从未发布",
          "LearnerUnavailable\n→ S0 fail-closed",
          "#f6f6f6", C_GRAY, aspect=asp, fs=8.6)
    panel(ax, 0.360, 0.420, 0.240, 0.200, "环满",
          "如实上报 dropped\n不阻塞生产者\n按实际消费进度服务",
          "#eaf1f8", C_BLUE, aspect=asp, fs=8.6)
    panel(ax, 0.700, 0.420, 0.240, 0.200, "坏快照",
          "校验失败（版本 / schema / 哈希）\n隔离到 .bad\n回 S0 基线冷启动",
          "#f3eefa", "#6a3d9a", aspect=asp, fs=8.6)
    panel(ax, 0.340, 0.100, 0.320, 0.180, "降级 S0（fail-closed）",
          "is_ready=False；停止按学习策略服务\n以 S0 基线冷启动 / 兜底",
          "#eeeeee", "#37474f", aspect=asp, fs=8.8)

    # 正常 <-> 短暂崩溃
    arrow(ax, (0.260, 0.860), (0.360, 0.860), "崩溃", ty=0.028, fs=7.2)
    arrow(ax, (0.360, 0.778), (0.260, 0.778), "重启成功", ty=-0.030,
          color=C_GREEN, fs=6.6)
    # 短暂崩溃 -> 陈旧
    arrow(ax, (0.600, 0.860), (0.700, 0.860), "超\nSTALE_MAX", ty=0.040,
          color=C_RED, fs=6.8)
    # 快照校验失败进入坏快照
    ax.annotate("", xy=(0.820, 0.622), xytext=(0.820, 0.692),
                arrowprops=dict(arrowstyle="-|>", color="#6a3d9a", lw=1.3))
    ax.text(0.815, 0.706, "快照校验失败", ha="center", va="bottom",
            fontsize=6.9, color="#6a3d9a")
    # 陈旧 -> 降级 S0
    arrow(ax, (0.705, 0.740), (0.630, 0.282), "is_ready=False\n→ S0",
          color=C_RED, fs=6.5, tx=-0.020, ty=-0.130)
    # 坏快照 -> 降级 S0
    arrow(ax, (0.760, 0.420), (0.660, 0.282), "隔离 .bad\n→ 冷启动",
          color="#6a3d9a", fs=6.9, tx=0.045, ty=-0.035)
    # 无快照 -> 降级 S0
    arrow(ax, (0.200, 0.420), (0.360, 0.282), "LearnerUnavailable",
          color=C_GRAY, fs=6.9, tx=0.010, ty=0.000)
    # 环满：自环 + 说明
    ax.add_patch(FancyArrowPatch((0.545, 0.545), (0.585, 0.545),
                                 arrowstyle="-|>", mutation_scale=12, lw=1.2,
                                 color=C_BLUE,
                                 connectionstyle="arc3,rad=1.5"))
    ax.text(0.480, 0.386, "如实上报 dropped，不阻塞生产者", ha="center",
            va="center", fontsize=7.0, color=C_BLUE)
    # 降级 S0 -> 正常（恢复）
    ax.add_patch(FancyArrowPatch((0.400, 0.282), (0.150, 0.738),
                                 arrowstyle="-|>", mutation_scale=13, lw=1.3,
                                 color=C_GREEN, linestyle="--",
                                 connectionstyle="arc3,rad=0.0"))
    ax.text(0.150, 0.672, "恢复后按\n已发布快照", ha="center", va="center",
            fontsize=7.0, color=C_GREEN,
            bbox=dict(boxstyle="round,pad=0.14", fc="white", ec="none",
                      alpha=0.9))

    ax.text(0.5, 1.015, "图10  fail-closed 状态机", ha="center",
            va="bottom", fontsize=15, fontweight="bold", color=C_BLUE)
    fig.text(0.5, 0.012,
             "默认开启 F1-v2；任一不可信状态（陈旧 / 坏快照 / 无快照）均落入 S0 fail-closed，环满不阻塞生产者。",
             ha="center", va="bottom", fontsize=8.2, color="#444444")
    save(fig, "fig10_failclosed.png")


# ----------------------------------------------------------------------------
# 自检
# ----------------------------------------------------------------------------
EXPECT = [
    "fig1_arch_b4.png", "fig2_perf.png", "fig3_ca.png", "fig4_rt.png",
    "fig5_gn004.png", "fig6_timeline.png", "fig7_acceptance.png",
    "fig8_sparsity.png", "fig9_o5.png", "fig10_failclosed.png",
]


def selfcheck():
    from PIL import Image
    print("\n===== 自检 =====")
    print("可用字体候选:", sorted(avail & {"Microsoft YaHei", "SimHei",
                                           "DejaVu Sans"}))
    print("命中字体:", CHOSEN)

    font_path = fm.findfont(fm.FontProperties(family=CHOSEN))
    ft = ft2font.FT2Font(font_path)
    sample = ("图性能架构通道红队验收稀疏优势状态机决策学习快照陈旧坏环满"
              "无回退发布版本冻结数据占比正常短暂崩溃降级隔离心跳")
    missing = sorted({c for c in sample if ft.get_char_index(ord(c)) == 0})
    print("字体文件:", font_path)
    print("中文字形覆盖:", "完整" if not missing else "缺失 " + "".join(missing))

    ok_all = True
    print("{:<26s} {:>8s} {:>12s} {:>10s}".format("文件", "字节", "像素", "DPI"))
    for name in EXPECT:
        p = os.path.join(OUT, name)
        exists = os.path.exists(p)
        size = os.path.getsize(p) if exists else 0
        if not exists or size <= 0:
            ok_all = False
            print("{:<26s} {:>8d}   缺失或空".format(name, size))
            continue
        with Image.open(p) as im:
            dims = "{}x{}".format(*im.size)
            dpi = im.info.get("dpi", (None, None))
            dpi_s = "{:.0f}".format(dpi[0]) if dpi and dpi[0] else "无"
            if dpi and dpi[0] and round(float(dpi[0])) != DPI:
                ok_all = False
        print("{:<26s} {:>8d} {:>12s} {:>10s}".format(name, size, dims, dpi_s))

    print("结论:", "全部存在、可读回、DPI=160、字号命中" if ok_all
          else "存在异常项，见上表")
    return ok_all


if __name__ == "__main__":
    fig1()
    fig2()
    fig3()
    fig4()
    fig5()
    fig6()
    fig7()
    fig8()
    fig9()
    fig10()
    selfcheck()
