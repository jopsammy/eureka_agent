# -*- coding: utf-8 -*-
"""
E15 / W80 叶1（图）—— 十二张图（matplotlib，Agg，Microsoft YaHei，160dpi）
输出到 execution/E15/assets/。

数据口径：全部数字逐字取自 W80 任务卡给定值（CROSS_TABLE / O5 曲线 / 信号 lift /
v1v2 / 五架构 / 真实栈 / 通道A / 红队 / 手记验收 / E[p] 固定点 / 产品形态）。
本脚本未从原始 JSON 复算，逐字照录；来源写 provenance 表与图注。禁 emoji。
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(r"D:\eureka_agent")
OUT = ROOT / ".trae" / "specs" / "f38-b-cui-strategy-search" / "execution" / "E15" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
DPI = 160

# ---------- 字体 ----------
avail = {f.name for f in fm.fontManager.ttflist}
chosen_font = None
for cand in ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]:
    if cand in avail:
        plt.rcParams["font.sans-serif"] = [cand, "DejaVu Sans"]
        chosen_font = cand
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = DPI
plt.rcParams["savefig.dpi"] = DPI
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.labelsize"] = 11
plt.rcParams["xtick.labelsize"] = 9.5
plt.rcParams["ytick.labelsize"] = 9.5
plt.rcParams["legend.fontsize"] = 9

C_BLUE = "#1f4e79"
C_ORANGE = "#c55a11"
C_GREEN = "#2e7d32"
C_GRAY = "#7f7f7f"
C_RED = "#b00020"
C_SOFT = "#eaf1f8"

saved = []


def save(fig, name, source):
    p = OUT / name
    fig.savefig(p, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    saved.append((name, source))
    print("[fig]", name)


def caption(fig, text, y=-0.05):
    fig.text(0.5, y, text, ha="center", va="top", fontsize=8.6, color="#333",
             wrap=True)


# ============================================================ FIG1 时间线
def fig1():
    # 来源：W45/W53/W58/W61/W62/W67/W68/W71/W72/W73/W74/W75/W76/W77/W78/W79
    events = [
        ("W45\n度量纠偏\n[转向①]", "存在性→丢失量 L", "turn"),
        ("W53\n扩画布\n[转向②]", "n=19→400→1600", "turn"),
        ("W58\n解耦/翻转图", "q⊥v，结块世界 +43.6pp", ""),
        ("W61\n三报告收敛", "claim=model-conditional", ""),
        ("W62\n手记转向", "d 不再是输入\n目标=代理信号概率", "note"),
        ("W67\n结块度实测", "Fano 2.045\n散点→结构表", ""),
        ("W68\n通道A+红队", "24/24、8/8（进程内）", ""),
        ("W71\n第三份总报告", "总报告合并", ""),
        ("W72\n四线结论反转\n[转向③]", "规模/目标/信号/线程", "turnD"),
        ("W73\n集成", "O5 N*≈1.9e3\n饱和 60–82%", ""),
        ("W74\nv2 信号层", "O5 +51.4%/+62.0%", ""),
        ("W75\n活体线程", "B3，真实回合", ""),
        ("W76\n默认臂切 F1-v2", "fail-closed", ""),
        ("W77\n真实通道A 20/20", "桥事件归一化(bug)", "bug"),
        ("W78\n红队 24/24", "全 PASS", ""),
        ("W79\n修两 bug", "--baseline-prefix(bug)", "bug"),
    ]
    n = len(events)
    fig, ax = plt.subplots(figsize=(22.0, 6.6))
    ax.set_xlim(-1.0, n + 0.3)
    ax.set_ylim(-2.35, 2.35)
    ax.axis("off")
    ax.plot([0, n - 1], [0, 0], color=C_BLUE, lw=2.4, zorder=1)
    ax.text(-0.7, 0.0, "W1", ha="right", va="center", fontsize=9,
            color=C_BLUE, fontweight="bold")
    for i, (head, body, tag) in enumerate(events):
        up = (i % 2 == 0)
        y = 1.05 if up else -1.05
        ax.plot([i, i], [0, y * 0.62], color=C_BLUE, lw=1.1, zorder=2)
        if tag in ("turn", "turnD"):
            ax.plot([i], [0], marker="o", ms=14, color=C_RED, zorder=4)
            ax.plot([i], [0], marker="o", ms=7, color="white", zorder=5)
        elif tag == "note":
            ax.plot([i], [0], marker="D", ms=11, color=C_ORANGE, zorder=4)
        elif tag == "bug":
            ax.plot([i], [0], marker="s", ms=9, color=C_RED, zorder=4)
        else:
            ax.plot([i], [0], marker="o", ms=8, color=C_ORANGE, zorder=3)
        va = "bottom" if up else "top"
        off = 0.12 if up else -0.12
        hcol = C_RED if tag in ("turn", "turnD") else C_BLUE
        ax.text(i, y + off, head, ha="center", va=va, fontsize=9.2,
                fontweight="bold", color=hcol)
        ax.text(i, y + off + (0.92 if up else -0.92), body, ha="center", va=va,
                fontsize=7.6, color="#333")

    # 图例（右上空白区），替代易撞的箭头注记
    legend_txt = ("节点图例：红环=三次转向（①度量 W45 / ②画布 W53 / ③目标 W72-D）；"
                  "菱形=手记(W62)；方块=两 bug（W77 桥事件归一化 / W79 --baseline-prefix）")
    ax.text(n - 0.4, 2.22, legend_txt, ha="right", va="top", fontsize=8.2,
            color="#333", bbox=dict(boxstyle="round,pad=0.35", fc=C_SOFT, ec="#bbb"))

    fig.suptitle("图1  W1→W79 关键转折时间线（含三次转向：度量 W45 / 画布 W53 / 目标 W72-D）",
                 y=1.02, fontsize=14, fontweight="bold", color=C_BLUE)
    save(fig, "fig1_timeline.png",
         "W45/W53/W58/W61/W62/W67/W68/W71/W72/W73/W74/W75/W76/W77/W78/W79 任务卡")


# ============================================================ FIG2 目标×q 优势
def fig2():
    # 来源：CROSS_TABLE 非均匀态，q 冠 / 结构冠次数（满分 4）
    cfgs = ["O1", "O2", "O3", "O5"]
    q_win = [4, 2, 0, 4]
    s_win = [0, 2, 4, 0]
    x = np.arange(len(cfgs))
    w = 0.36
    fig, ax = plt.subplots(figsize=(9.2, 5.0))
    ax.bar(x - w / 2, q_win, w, label="q 冠次数", color=C_ORANGE)
    ax.bar(x + w / 2, s_win, w, label="结构冠次数", color=C_BLUE)
    for xi, v in zip(x, q_win):
        ax.text(xi - w / 2, v + 0.08, f"{v}", ha="center", fontsize=11, fontweight="bold",
                color=C_ORANGE)
    for xi, v in zip(x, s_win):
        ax.text(xi + w / 2, v + 0.08, f"{v}", ha="center", fontsize=11, fontweight="bold",
                color=C_BLUE)
    notes = {0: "q 大幅赢(非均匀)", 1: "预算相关", 2: "结构恒优(尾部)", 3: "q 大幅赢(定义即 X*)"}
    for xi, cfg in zip(x, cfgs):
        ax.text(xi, 4.55, notes[xi], ha="center", fontsize=8.8, color="#333",
                bbox=dict(boxstyle="round,pad=0.22", fc=C_SOFT, ec="none"))
    ax.set_xticks(x)
    ax.set_xticklabels(cfgs)
    ax.set_ylim(0, 5.2)
    ax.set_yticks([0, 1, 2, 3, 4])
    ax.set_xlabel("配置（非均匀态）")
    ax.set_ylabel("胜出次数（满分 4）")
    ax.set_title("图2  目标×q 优势：4 配置中 q 冠 / 结构冠次数（CROSS_TABLE 非均匀态）")
    ax.legend(loc="upper center", ncol=2, frameon=True)
    ax.grid(axis="y", ls=":", alpha=0.5)
    caption(fig, "图注：O1 非均匀 oracle .565 vs stride .347；O2 E[L]-最优 6.24 < stride 7.95；"
                 "O3 stride CVaR 15.5 恒冠；O5 定义即 X*。", y=-0.09)
    save(fig, "fig2_objective.png", "CROSS_TABLE 非均匀态（任务卡逐字）")


# ============================================================ FIG3 O5 优势 vs log10 L
def fig3():
    # 来源：O5 优势% (d=5, vs S-DP) @ 1e3..1e7；W74 v2-anom 两点
    logL = np.array([3, 4, 5, 6, 7])
    o5 = [0.0, 34.7, 59.8, 64.7, 82.0]
    el = [2.0, 18.8, 19.1, 19.1, 20.0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.0))

    # 左：主
    ax1.plot(logL, o5, "-o", color=C_BLUE, lw=2.2, ms=8, label="O5 优势% (d=5, vs S-DP)")
    ax1.axvline(3.29, color=C_GREEN, ls="--", lw=1.2)
    ax1.text(3.36, 5, "N*≈1.9×10³\n(log10≈3.29)", color=C_GREEN, fontsize=8.8, va="bottom")
    ax1.axhspan(60, 65, color=C_SOFT, alpha=0.7, zorder=0)
    ax1.text(5.05, 52.0, "1e5 后饱和 60–65%", color=C_GRAY, fontsize=8.6)
    # W74 v2-anom 叠加两点
    ax1.scatter([4, 5], [51.4, 62.0], marker="^", s=95, color=C_ORANGE,
                zorder=5, edgecolor="white", label="W74 v2-anom")
    ax1.annotate("+51.4", (4, 51.4), (3.55, 58), color=C_ORANGE, fontsize=8.6,
                 arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.1))
    ax1.annotate("+62.0", (5, 62.0), (5.35, 70), color=C_ORANGE, fontsize=8.6,
                 arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=1.1))
    ax1.annotate("1e7=82%（n=4 有噪声）", (7, 82.0), (5.9, 88),
                 fontsize=8.6, color=C_BLUE,
                 arrowprops=dict(arrowstyle="->", color=C_BLUE, lw=1.0))
    for xi, v in zip(logL, o5):
        ax1.text(xi, v - 5.0, f"{v:.1f}", ha="center", fontsize=8.2, color=C_BLUE)
    ax1.set_xlabel("log10 L（L = 画布规模）")
    ax1.set_ylabel("O5 优势（%）")
    ax1.set_xticks(logL)
    ax1.set_ylim(-8, 98)
    ax1.set_title("O5 丢失量优势：N* 交叉后上升，1e5 后饱和")
    ax1.legend(loc="lower right")
    ax1.grid(ls=":", alpha=0.5)

    # 右：E[L] 优势
    ax2.plot(logL, el, "-s", color=C_GREEN, lw=2.2, ms=8, label="E[L] 优势% (rate-v2 vs S-DP)")
    ax2.axvline(3.18, color=C_RED, ls="--", lw=1.2)
    ax2.text(3.24, 5, "N*≈1.5×10³", color=C_RED, fontsize=8.8, va="bottom")
    ax2.axhline(20.0, color=C_GRAY, ls=":", lw=1.0)
    ax2.text(6.0, 20.7, "≈20% 饱和", color=C_GRAY, fontsize=9)
    for xi, v in zip(logL, el):
        ax2.text(xi, v + 0.9, f"{v:.1f}", ha="center", fontsize=8.4, color=C_GREEN)
    ax2.set_xlabel("log10 L（L = 画布规模）")
    ax2.set_ylabel("E[L] 优势（%）")
    ax2.set_xticks(logL)
    ax2.set_ylim(0, 27)
    ax2.set_title("E[L] 优势：≈20% 饱和")
    ax2.legend(loc="lower right")
    ax2.grid(ls=":", alpha=0.5)

    fig.suptitle("图3  O5 优势 vs log10 L（1×2：主=丢失量优势 / 右=E[L] 优势）",
                 fontsize=14, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：左为 d=5 vs S-DP 的 O5 优势%，叠加 W74 v2-anom 两点（1e4 +51.4、1e5 +62.0）；"
                 "右为 rate-v2 vs S-DP 的 E[L] 优势%。", y=-0.04)
    save(fig, "fig3_o5_scale.png", "O5 曲线（任务卡逐字）+ W74 v2-anom")


# ============================================================ FIG4 各信号 lift
def fig4():
    # 来源：信号 lift（log y），S3 反前兆
    main = [("deny_retry", 8.35), ("S6", 5.97), ("S2", 5.55),
            ("dur_anom", 2.67), ("S3", 0.596)]
    extra = [("edit_anom", 4.18), ("S5", 1.35)]
    names = [k for k, _ in extra] + [k for k, _ in main]
    vals = [v for _, v in extra] + [v for _, v in main]
    colors = [C_SOFT] * len(extra) + [C_BLUE if k not in ("S3",) else C_RED
                                      for k, _ in main]
    fig, ax = plt.subplots(figsize=(11.0, 5.2))
    xs = np.arange(len(names))
    bars = ax.bar(xs, vals, color=colors,
                  edgecolor=[C_GRAY] * len(extra) + [C_BLUE if k != "S3" else C_RED
                                                     for k, _ in main],
                  linewidth=[1.0] * len(extra) + [1.2] * len(main))
    ax.set_yscale("log")
    ax.axhline(1.0, color=C_GRAY, ls="--", lw=1.4)
    ax.text(len(names) - 0.6, 1.05, "1.0× 参考线", color=C_GRAY, fontsize=9, ha="right")
    for x, v, (k, _) in zip(xs, vals, list(zip(names, vals))):
        lbl = f"{v:.3f}×" if k == "S3" else f"{v:.2f}×"
        ax.text(x, v * 1.06, lbl, ha="center", fontsize=9,
                fontweight="bold" if k in ("S2", "S6", "S3", "deny_retry") else "normal",
                color=C_RED if k == "S3" else "#222")
    # S3 反前兆标注
    s3i = names.index("S3")
    ax.annotate("反前兆 <1×\n(S3 降级为『量』)", (s3i, 0.596), (s3i - 0.55, 0.30),
                ha="right", fontsize=9, color=C_RED, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.3))
    # refail 0.0× 无法上 log 轴，顶部左角文字标注
    ax.text(0.0, 9.6, "对照 refail 0.0×（低于下限，log 不可绘）",
            ha="left", fontsize=8.4, color=C_GRAY)
    ax.set_xticks(xs)
    ax.set_xticklabels(names, rotation=18, ha="right")
    ax.set_ylim(0.25, 20)
    ax.set_ylabel("信号 lift（倍，log 轴）")
    ax.set_title("图4  各信号 lift（log y，1.0 参考线）：S2/S6/deny_retry 强，S3 反前兆")
    ax.grid(axis="y", ls=":", alpha=0.5, which="both")
    caption(fig, "图注：S2/S6 保留 Tier-1；S3（0.596×）降级为『量』；浅色为对照信号 "
                 "edit_anom/S5，refail 0.0× 无法绘于 log 轴。", y=-0.18)
    save(fig, "fig4_signal_lift.png", "信号 lift 表（任务卡逐字）")


# ============================================================ FIG5 v1 vs v2
def fig5():
    # 来源：V2_ROLLOUT_W74：AUC/E[p]/ECE
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 4.8),
                                   gridspec_kw={"wspace": 0.52})
    arms = ["v1", "v2"]
    auc = [0.7212, 0.6723]
    ep = [0.0218, 0.0233]
    x = np.arange(2)
    # 左：双轴
    b = ax1.bar(x - 0.18, auc, 0.34, color=C_BLUE, label="AUC（左轴）")
    for xi, v in zip(x, auc):
        ax1.text(xi - 0.18, v + 0.003, f"{v:.4f}", ha="center", fontsize=10,
                 fontweight="bold", color=C_BLUE)
    ax1.set_ylim(0.60, 0.75)
    ax1.set_ylabel("AUC（排序能力）", color=C_BLUE)
    ax1.tick_params(axis="y", labelcolor=C_BLUE)
    ax1.set_xticks(x)
    ax1.set_xticklabels(arms)
    ax1.set_title("AUC（蓝柱，左轴）vs E[p]（橙点线，右轴）")
    ax1.grid(axis="y", ls=":", alpha=0.4)

    ax1b = ax1.twinx()
    ax1b.plot(x + 0.18, ep, "-o", color=C_ORANGE, lw=2, ms=9, label="E[p]（右轴）")
    for xi, v in zip(x, ep):
        ax1b.text(xi + 0.18, v + 0.0012, f"{v:.4f}", ha="center", fontsize=9.5,
                  color=C_ORANGE)
    ax1b.set_ylim(0, 0.03)
    ax1b.set_ylabel("E[p]（打点率）", color=C_ORANGE)
    ax1b.tick_params(axis="y", labelcolor=C_ORANGE)
    # 合并图例
    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax1b.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right")

    # 右：ECE 越低越好
    ece = [0.0046, 0.0030]
    bars = ax2.bar(arms, ece, color=C_GREEN, width=0.5)
    for bb, v in zip(bars, ece):
        ax2.text(bb.get_x() + bb.get_width() / 2, v + 0.00012, f"{v:.4f}",
                 ha="center", fontsize=10.5, fontweight="bold", color=C_GREEN)
    ax2.set_ylim(0, 0.006)
    ax2.set_ylabel("ECE（校准误差，越低越好）")
    ax2.set_title("ECE：v2 更低（校准更优）")
    ax2.grid(axis="y", ls=":", alpha=0.5)

    fig.suptitle("图5  v1 vs v2：v2 排序略降、校准更优、E[p] 基本持平",
                 fontsize=14, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：v2 排序略降、校准更优、E[p] 基本持平；来源 V2_ROLLOUT_W74。")
    save(fig, "fig5_v1v2.png", "V2_ROLLOUT_W74（任务卡逐字）")


# ============================================================ FIG6 五架构 B0–B4
def fig6():
    # 来源：W72-E mock replay
    arms = ["B0", "B1", "B2", "B3", "B4"]
    thr = [3589959.6, 784326.6, 253133.7, 994185.7, 1227836.0]
    p99 = [0.20, 0.90, 3.30, 1.00, 1.10]
    colors = [C_BLUE, C_GRAY, C_GRAY, C_GREEN, C_GREEN]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 5.0))

    bars = ax1.bar(arms, thr, color=colors, width=0.62)
    for bb, v in zip(bars, thr):
        ax1.text(bb.get_x() + bb.get_width() / 2, v + 60000, f"{v:,.0f}",
                 ha="center", fontsize=8.6, rotation=0)
    ax1.set_ylabel("吞吐（steps/s）")
    ax1.set_ylim(0, 4100000)
    ax1.set_title("吞吐 steps/s")
    ax1.grid(axis="y", ls=":", alpha=0.5)
    # 忙循环减半比
    ax1.annotate("native-anchor 忙循环\nB1/B0=0.4344≈0.43×\n（原生 F1Policy 锚，非架构桶）",
                 xy=(1, 784326.6), xytext=(1.55, 2420000), fontsize=8.2,
                 color=C_RED, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.3))
    ax1.annotate("B3 零分配 994k/s", xy=(3, 994185.7), xytext=(2.55, 2150000),
                 fontsize=8.8, color=C_GREEN, ha="center",
                 arrowprops=dict(arrowstyle="->", color=C_GREEN, lw=1.0))

    bars2 = ax2.bar(arms, p99, color=colors, width=0.62)
    for bb, v in zip(bars2, p99):
        ax2.text(bb.get_x() + bb.get_width() / 2, v + 0.06, f"{v:.2f}",
                 ha="center", fontsize=9.5, fontweight="bold")
    ax2.set_ylabel("p99 延迟（µs）")
    ax2.set_ylim(0, 4.0)
    ax2.set_title("p99 延迟 µs")
    ax2.grid(axis="y", ls=":", alpha=0.5)
    ax2.text(3.5, 3.5, "B4 覆盖率 100%\ndropped 0 → 推荐 B4",
             ha="center", fontsize=9, color=C_GREEN, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.3", fc="#eaf7ec", ec=C_GREEN))

    fig.suptitle("图6  五架构 B0–B4（吞吐 / p99）——W72-E mock replay，真实栈未验",
                 fontsize=14, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：W72-E mock replay（真实栈未验）。native-anchor 忙循环 B1/B0=0.4344≈0.43×"
                 "（原生 F1Policy 锚 43168.5/99363.8；非架构桶 B1/B0=0.78M/3.59M）；"
                 "B4 覆盖率 100%/dropped 0，推荐 B4；B3 零分配 994k/s。")
    save(fig, "fig6_threads.png", "W72-E mock replay（任务卡逐字）")


# ============================================================ FIG7 真实栈性能
def fig7():
    # 来源：W69
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 4.9))
    x = np.arange(3)
    w = 0.36
    p50 = [13.9, 15.2, 14.4]
    p99 = [34.1, 36.1, 41.6]
    ax1.bar(x - w / 2, p50, w, label="p50", color=C_SOFT, edgecolor=C_BLUE)
    ax1.bar(x + w / 2, p99, w, label="p99", color=C_ORANGE)
    for xi, v in zip(x, p50):
        ax1.text(xi - w / 2, v + 1.0, f"{v:.1f}", ha="center", fontsize=8.6)
    for xi, v in zip(x, p99):
        ax1.text(xi + w / 2, v + 1.0, f"{v:.1f}", ha="center", fontsize=8.6)
    ax1.axhline(100, color=C_RED, ls="--", lw=1.2)
    ax1.text(2.45, 101.5, "判据 p99≤100µs", color=C_RED, ha="right", fontsize=9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["基线", "事件驱动", "忙循环"])
    ax1.set_ylabel("每核步延迟（µs）")
    ax1.set_ylim(0, 118)
    ax1.set_title("三臂 p50 / p99（µs）")
    ax1.legend(loc="upper left")
    ax1.grid(axis="y", ls=":", alpha=0.5)

    # 右：O(1) 规模不变性，log 轴条形
    ax2.bar(["O(1) 实测\nratio", "线性外推\nratio"], [0.944, 20033],
            color=[C_GREEN, C_RED], width=0.5)
    ax2.set_yscale("log")
    ax2.text(0, 0.944 * 1.15, "0.944", ha="center", fontsize=10, fontweight="bold",
             color=C_GREEN)
    ax2.text(1, 20033 * 1.15, "20033×", ha="center", fontsize=10, fontweight="bold",
             color=C_RED)
    ax2.set_ylim(0.5, 60000)
    ax2.set_ylabel("规模比（log 轴）")
    ax2.set_title("O(1) 规模不变性（1,517,968 步，io_violations=0）")
    ax2.grid(axis="y", ls=":", alpha=0.5, which="both")
    ax2.text(0.5, 800, "O(1) 0.944 vs 线性 20033×\n≈四个量级差异", ha="center",
             fontsize=9, color="#333",
             bbox=dict(boxstyle="round,pad=0.3", fc=C_SOFT, ec="none"))

    fig.suptitle("图7  真实栈每核步性能（W69）：延迟在预算内、决策 O(1) 无 IO",
                 fontsize=14, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：W69。三臂 p50/p99 µs：基线 13.9/34.1、事件驱动 15.2/36.1、忙循环 14.4/41.6；"
                 "判据 p99≤100µs。右：O(1) ratio 0.944 vs 线性 20033×。")
    save(fig, "fig7_realperf.png", "W69（任务卡逐字）")


# ============================================================ FIG8 通道A 矩阵热图
def fig8():
    # 来源：W68 / W77 / W79
    rows = ["W68 进程内", "W77 真实路径", "W79 stock"]
    cols = ["L0", "L1", "L2", "L3", "L4", "L5"]
    cells = [
        ["5/5", "6/6", "3/3", "3/3", "1/1", "6/6"],
        ["5/5", "6/6", "2/2", "1/1", "1/1", "5/5"],
        ["—", "—", "2/2", "1/1", "1/1", "—"],
    ]
    grid = np.ones((3, 6))
    for r in range(3):
        for c in range(6):
            if cells[r][c] == "—":
                grid[r, c] = 0.0  # 灰
    fig, ax = plt.subplots(figsize=(9.6, 4.4))
    cmap = matplotlib.colors.ListedColormap(["#ededed", C_GREEN])
    ax.imshow(grid, aspect="auto", cmap=cmap, vmin=0, vmax=1)
    for r in range(3):
        for c in range(6):
            txt = cells[r][c]
            color = "white" if txt != "—" else "#888"
            ax.text(c, r, txt, ha="center", va="center", fontsize=12,
                    fontweight="bold", color=color)
    ax.set_xticks(range(6))
    ax.set_xticklabels(cols, fontsize=11)
    ax.set_yticks(range(3))
    ax.set_yticklabels(rows, fontsize=11)
    ax.set_xlabel("测试层级 L0–L5")
    totals = ["合计 24/24", "合计 20/20", "合计 4/4"]
    for r, t in enumerate(totals):
        ax.text(6.15, r, t, ha="left", va="center", fontsize=11,
                fontweight="bold", color=C_GREEN)
    ax.set_xlim(-0.5, 7.9)
    ax.set_title("图8  通道 A 矩阵（行=波次，列=L0–L5，单元=pass/total）：全绿")
    caption(fig, "图注：W68 进程内 24/24；W77 真实路径 20/20；W79 stock L2–L4 PASS（4/4）。")
    save(fig, "fig8_channelA.png", "W68 / W77 / W79（任务卡逐字）")


# ============================================================ FIG9 红队 24 案
def fig9():
    # 来源：W78；in-process 24/24（阳检出+阴通过）
    groups = list("ABCDEFGH")
    fig, ax = plt.subplots(figsize=(7.0, 6.4))
    ax.imshow(np.ones((8, 3)), aspect="auto",
              cmap=matplotlib.colors.ListedColormap([C_GREEN]), vmin=0, vmax=1)
    for r, g in enumerate(groups):
        for c in range(3):
            ax.text(c, r, "PASS", ha="center", va="center", color="white",
                    fontsize=10, fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(["案 1", "案 2", "案 3"], fontsize=10.5)
    ax.set_yticks(range(8))
    ax.set_yticklabels([f"{g} 组" for g in groups], fontsize=11)
    ax.set_xlabel("组内用例序号（A1..H3，共 24 案）")
    ax.set_title("图9  红队 24 案 A–H 分组：全 PASS（in-process 24/24）")
    caption(fig, "图注：W78。adapter 正式取证实测 PASS 8 / BLOCKED 16(resource) / FAIL 0 / "
                 "UNDECIDABLE 0（资源门，非产品红绿）；独立脚本 10/10。", y=-0.06)
    save(fig, "fig9_redteam.png", "W78（任务卡逐字）")


# ============================================================ FIG10 九项验收
def fig10():
    # 来源：手记 §117–130
    items = [
        ("①正式产品化", True, ""),
        ("②较优贝叶斯/类贝叶斯计算方式(Hawkes)", True, ""),
        ("③学习行为工程化", True, ""),
        ("④架构独立(B3/B4)", True, ""),
        ("⑤评估 X* 逼近度", False, "O5 仅 v5 合成/估计器级\nlive 无 oracle 不可测"),
        ("⑥性能代价可测", True, ""),
        ("⑦策略确实稀疏", True, ""),
        ("⑧完整接线", True, ""),
        ("⑨通道A+红队", True, ""),
    ]
    fig, ax = plt.subplots(figsize=(11.6, 7.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, len(items) + 0.4)
    ax.axis("off")
    for i, (label, ok, note) in enumerate(items):
        y = len(items) - i - 1
        fc = "#eaf7ec" if ok else "#fdf1dc"
        ec = C_GREEN if ok else C_ORANGE
        ax.add_patch(Rectangle((2.4, y + 0.10), 1.3, 0.74, facecolor=fc,
                               edgecolor=ec, lw=1.6))
        mark = "PASS" if ok else "WARN"
        ax.text(3.05, y + 0.47, mark, ha="center", va="center", fontsize=10.5,
                fontweight="bold", color=ec)
        ax.text(2.25, y + 0.47, label, ha="right", va="center", fontsize=9.6,
                color="#111")
        if note:
            ax.text(3.95, y + 0.47, note, ha="left", va="center", fontsize=8.4,
                    color=C_ORANGE, fontweight="bold")
    ax.text(0.3, len(items) + 0.05, "图10  手记 §117–130 九项验收（8 PASS + 1 WARN）",
            ha="left", fontsize=13, fontweight="bold", color=C_BLUE)
    ax.text(0.3, -0.15, "绿色=PASS；琥珀=WARN；⑤ 为唯一未闭合项（WARN）",
            ha="left", fontsize=9, color="#333")
    caption(fig, "图注：⑤评估 X* 逼近度：O5 仅 v5 合成/估计器级，live 无 oracle 不可测，"
                 "标 WARN（其余 8 项 PASS）。", y=-0.02)
    save(fig, "fig10_acceptance.png", "手记 §117–130（任务卡逐字）")


# ============================================================ FIG11 E[p] 与固定点密度
def fig11():
    # 来源：W73 §3
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.0, 5.4))
    # 左 E[p]
    labels = ["v1-contam\n(sim)", "qhat-rate-v2\n(sim)", "Hawkes-v2\n(sim)",
              "real v1_tier1", "real v2_tier1", "冷启动先验", "实测 live"]
    vals = [0.2203, 0.0704, 0.0638, 0.0218, 0.0233, 0.0638, 0.0205]
    colors = [C_GRAY, C_BLUE, C_BLUE, C_GREEN, C_GREEN, C_ORANGE, C_RED]
    bars = ax1.bar(range(len(vals)), vals, color=colors, width=0.62)
    for b, v in zip(bars, vals):
        ax1.text(b.get_x() + b.get_width() / 2, v + 0.004, f"{v:.4f}",
                 ha="center", fontsize=7.8, rotation=90, va="bottom")
    ax1.axhspan(0.02, 0.07, color=C_SOFT, alpha=0.7, zorder=0)
    ax1.text(6.4, 0.072, "2–7% 区间", color=C_GRAY, fontsize=8.6, ha="right")
    ax1.text(4.9, 0.009, "实测 p≈2%", color=C_RED, fontsize=8.6, ha="center")
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels(labels, rotation=18, ha="right", fontsize=8.0)
    ax1.set_ylabel("E[p]（打点概率）")
    ax1.set_ylim(0, 0.26)
    ax1.set_title("E[p]：模拟高、真实低（实测 p≈2%）")
    ax1.grid(axis="y", ls=":", alpha=0.5)

    # 右 固定点密度 1/s* vs 实测密度
    cats = ["v1-contam", "qhat-rate-v2", "Hawkes", "v2-anom"]
    fix = [0.0900, 0.0509, 0.0484, 0.0566]
    meas = [0.0888, 0.0433, 0.0437, 0.0499]
    x = np.arange(len(cats))
    w = 0.36
    ax2.bar(x - w / 2, fix, w, label="固定点密度 1/s*（理论）", color=C_BLUE)
    ax2.bar(x + w / 2, meas, w, label="实测密度", color=C_ORANGE)
    for xi, v in zip(x, fix):
        ax2.text(xi - w / 2, v + 0.002, f"{v:.4f}", ha="center", fontsize=7.8, rotation=90)
    for xi, v in zip(x, meas):
        ax2.text(xi + w / 2, v + 0.002, f"{v:.4f}", ha="center", fontsize=7.8, rotation=90)
    ax2.set_xticks(x)
    ax2.set_xticklabels(cats, rotation=15, ha="right")
    ax2.set_ylabel("密度（1/步）")
    ax2.set_ylim(0, 0.11)
    ax2.set_title("固定点密度 1/s* vs 实测密度（闭环）")
    ax2.legend(loc="upper right")
    ax2.grid(axis="y", ls=":", alpha=0.5)

    fig.suptitle("图11  E[p] 与固定点密度（W73 §3）：E[p]→固定点密度闭环",
                 fontsize=14, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：W73 §3；E[p]（左）→固定点密度（右）闭环。实测 live p≈0.0205。")
    save(fig, "fig11_sparsity.png", "W73 §3（任务卡逐字）")


# ============================================================ FIG12 产品形态
def fig12():
    # 来源：W64/W75/W76/F1_SPEC（硬界不可减、B3 活体线程）
    fig, ax = plt.subplots(figsize=(13.2, 7.4))
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 10)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec, fs=9.6, tc="#111", weight="normal"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=1.8, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                color=tc, zorder=3, fontweight=weight, wrap=True)

    # 顶部硬界
    box(2.4, 8.4, 9.2, 1.2,
        "固定点硬界（三族五时点 + 人类回合起点，不可减，I-G7）",
        "#eef4fa", C_BLUE, 10.5, C_BLUE, "bold")
    # 主臂
    box(3.2, 5.9, 7.6, 1.7,
        "默认 F1-v2：Hawkes + Tier-1(S2/S6)\n+ dur_anom / deny_retry + 有界 H=3\n每核步 O(1) 概率计数",
        "#fff6e0", C_ORANGE, 10)
    # 回退 → S0
    box(0.4, 5.9, 2.3, 1.7,
        "回退：结构表 / S0\n快照缺失/损坏/版本不符\n或 EUREKA_F1_DISABLE=1\n→ fail-closed",
        "#f2f2f2", C_GRAY, 8.4)
    # 三护栏
    box(0.4, 3.0, 4.1, 2.0, "①每核步 O(1)\n无 IO", "#eaf1f8", C_BLUE, 10)
    box(4.85, 3.0, 4.1, 2.0, "②学习线程事件驱动\n(禁忙循环)", "#eaf1f8", C_BLUE, 10)
    box(9.3, 3.0, 4.1, 2.0, "③ρ_max 密度钳位\n(只压不涨)", "#eaf1f8", C_BLUE, 10)
    # B3 活体线程
    box(3.2, 0.4, 7.6, 1.7,
        "B3 活体线程：SPSC 无锁环、事件驱动\n0.28s CPU、dropped 0（W75 真实回合）",
        "#eaf7ec", C_GREEN, 10, C_GREEN, "bold")

    # 箭头：硬界→主臂
    ax.annotate("", xy=(7.0, 7.6), xytext=(7.0, 8.4),
                arrowprops=dict(arrowstyle="-|>", color=C_BLUE, lw=2.4))
    # 主臂→回退（双向回退箭头）
    ax.annotate("", xy=(2.7, 6.75), xytext=(3.2, 6.75),
                arrowprops=dict(arrowstyle="-|>", color=C_GRAY, lw=2.0))
    ax.text(2.95, 6.9, "回退", ha="center", fontsize=8.4, color=C_GRAY)
    # 主臂→护栏
    for xc in [2.45, 6.9, 11.35]:
        ax.annotate("", xy=(xc, 5.0), xytext=(7.0, 5.9),
                    arrowprops=dict(arrowstyle="-|>", color=C_ORANGE, lw=1.6))
    # 护栏→活体线程
    for xc in [2.45, 6.9, 11.35]:
        ax.annotate("", xy=(7.0, 2.1), xytext=(xc, 3.0),
                    arrowprops=dict(arrowstyle="-|>", color=C_BLUE, lw=1.4,
                                    connectionstyle="arc3,rad=0.05"))

    ax.text(7.0, 9.85, "图12  产品形态：固定点硬界 → 主臂 F1-v2 → 三护栏 → B3 活体线程（回退→S0）",
            ha="center", fontsize=13, fontweight="bold", color=C_BLUE)
    caption(fig, "图注：硬界不可减；主臂 F1-v2 默认 fail-closed；回退结构表/S0；"
                 "B3 活体 0.28s CPU、dropped 0（W75）。", y=-0.01)
    save(fig, "fig12_form.png", "W64/W75/W76/F1_SPEC（任务卡逐字）")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5(); fig6()
    fig7(); fig8(); fig9(); fig10(); fig11(); fig12()
    prov = OUT.parent / "FIGURES_PROVENANCE_W80.md"
    with open(prov, "w", encoding="utf-8") as f:
        f.write("# E15 / W80 图表来源清单（fig1–fig12）\n\n")
        f.write("> 全部数字逐字取自 W80 任务卡给定值；本脚本未从原始 JSON 复算。"
                "字体命中：%s；DPI=160。\n\n" % chosen_font)
        f.write("| 图 | 文件 | 来源（波次 / 文件 / §） |\n|---|---|---|\n")
        for name, src in saved:
            f.write(f"| {name.split('_')[0]} | `{name}` | {src} |\n")
    print("done. wrote", len(saved), "figures; font =", chosen_font)
