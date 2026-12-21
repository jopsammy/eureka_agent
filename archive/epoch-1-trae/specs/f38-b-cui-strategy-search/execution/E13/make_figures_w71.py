# -*- coding: utf-8 -*-
"""
E13 / W71 叶1 —— 十张图（matplotlib，Microsoft YaHei，160dpi）
输出到 execution/E13/assets/。

数据口径：全部数字逐字取自 E12 报表 / E9 / E11 报表表格（未从原始 JSON 复算）。
每个绘图函数的注释给出 [波次 · 路径 §节] 来源。禁 emoji。
"""
import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib.patches import FancyArrowPatch, Rectangle

ROOT = Path(r"D:\eureka_agent")
OUT = ROOT / ".trae" / "specs" / "f38-b-cui-strategy-search" / "execution" / "E13" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
DPI = 160

# ---------- 字体 ----------
avail = {f.name for f in fm.fontManager.ttflist}
for cand in ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]:
    if cand in avail:
        plt.rcParams["font.sans-serif"] = [cand, "DejaVu Sans"]
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = DPI
plt.rcParams["savefig.dpi"] = DPI
plt.rcParams["axes.titlesize"] = 14
plt.rcParams["axes.labelsize"] = 12
plt.rcParams["xtick.labelsize"] = 10
plt.rcParams["ytick.labelsize"] = 10
plt.rcParams["legend.fontsize"] = 9.5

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


# ============================================================ FIG1 时间线
def fig1():
    # 来源：W45(E5/PLAN_AUDIT_W45)、W48(E6/EQUAL_BUDGET_W48)、W53(E7/SCALE_W53)、
    # W58(E7/DECOUPLE_W51、E10/FLIP_MAP_W58B2)、W61(E11/GROUP_CONTRACT_W61)、
    # W62(手记/VISION §10)、W67(E12/F1_CLUSTERING_W67)、W68(E12/CHANNEL_A_REDTEAM_W68)
    events = [
        ("W45\n度量纠偏", "存在性→丢失量 L\n画布补全断档"),
        ("W48\n等密度对照", "表面 +13.4pp\n等密度仅 +2.0pp"),
        ("W53\n扩画布", "n=400 ~+1.75pp\nn=1600 ~+1.5pp"),
        ("W58\n解耦/翻转图", "q⊥v（ρ=0）\n结块世界 +43.6pp"),
        ("W61\n三报告收敛", "六名不混称\nclaim=model-conditional"),
        ("W62\n手记转向", "d 不再是输入\n目标=代理信号概率"),
        ("W67\n结块度实测", "Fano 2.045\n散点非簇聚→结构表"),
        ("W68\n通道A+红队", "24/24 · 8/8\n全 PASS（进程内）"),
    ]
    fig, ax = plt.subplots(figsize=(13.8, 4.0))
    ax.set_xlim(-0.6, len(events) - 0.4)
    ax.set_ylim(-1.5, 1.6)
    ax.axis("off")
    ax.plot([0, len(events) - 1], [0, 0], color=C_BLUE, lw=2.2, zorder=1)
    for i, (head, body) in enumerate(events):
        up = (i % 2 == 0)
        y = 0.55 if up else -0.55
        ax.plot([i, i], [0, y], color=C_BLUE, lw=1.2, zorder=2)
        ax.plot([i], [0], marker="o", ms=10, color=C_ORANGE, zorder=3)
        va = "bottom" if up else "top"
        ax.text(i, y + (0.08 if up else -0.08), head, ha="center", va=va,
                fontsize=11, fontweight="bold", color=C_BLUE)
        ax.text(i, y + (0.42 if up else -0.42), body, ha="center", va=va,
                fontsize=8.6, color="#333")
    fig.suptitle("W1→W69 关键转折（本线局部：W45–W68）", y=0.99,
                 fontsize=13, fontweight="bold", color=C_BLUE)
    save(fig, "fig1_timeline.png",
         "W45/E5; W48/E6; W53/E7; W58/E7+E10; W61/E11; W62/手记; W67/W68 E12")


# ============================================================ FIG2 信号基率
def fig2():
    # 来源：W65 §2（union 0.4636 val / 0.4755 base；Tier-1 0.0502 val / 6.8% base）
    #       W70 §2.1/§2.2（Y 折叠 41–47%）
    labels = ["union\n(全量)", "折叠+加权\n最激进", "折叠+加权\n推荐(3,2)", "Tier-1\n(仅损失前兆)"]
    vals = [47.6, 41.4, 45.8, 6.8]
    colors = [C_GRAY, C_ORANGE, C_ORANGE, C_GREEN]
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    bars = ax.bar(labels, vals, color=colors, width=0.62)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.0, f"{v:.1f}%", ha="center",
                fontsize=11, fontweight="bold")
    ax.axhline(10.0, color=C_RED, ls="--", lw=1.0)
    ax.text(3.42, 10.6, "r0=10%", color=C_RED, fontsize=9, ha="right")
    ax.set_ylim(0, 56)
    ax.set_ylabel("信号基率（%）")
    ax.set_title("图2  决策率口径决定稀疏成败：union 47.6% vs Tier-1 6.8%")
    ax.grid(axis="y", ls=":", alpha=0.5)
    save(fig, "fig2_signalrate.png", "W65 §2; W70 §2.1/§2.2")


# ============================================================ FIG3 稀疏性
def fig3():
    # 来源：W65 §3（E[p] Tier-1=0.0638；union=0.4755）+ 临界线 1/(d+1)
    ds = list(range(1, 11))
    line = [1.0 / (d + 1) for d in ds]
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    ax.plot(ds, line, "-o", color=C_BLUE, lw=2, ms=6, label="结构临界线 1/(d+1)")
    ax.axhline(0.0638, color=C_GREEN, lw=2, label="Tier-1  E[p]=0.0638")
    ax.axhline(0.4755, color=C_GRAY, lw=1.4, ls="--", label="union  E[p]=0.476")
    ax.scatter([3], [0.0638], s=120, color=C_GREEN, zorder=5, edgecolor="white")
    ax.annotate("Tier-1 实测点\n(稀疏, d≤13)", (3, 0.0638), (4.2, 0.14),
                arrowprops=dict(arrowstyle="->", color=C_GREEN), color=C_GREEN,
                fontsize=9.5)
    ax.set_xlabel("可耐受损失 d（单位：打点间隔步）")
    ax.set_ylabel("打点概率 / 密度")
    ax.set_xticks(ds)
    ax.set_ylim(0, 0.55)
    ax.set_title("图3  稀疏性：Tier-1 的 E[p] 全程低于 1/(d+1)，union 在 d≥2 即越线")
    ax.legend(loc="upper right")
    ax.grid(ls=":", alpha=0.5)
    save(fig, "fig3_sparsity.png", "W65 §3; 临界线 E8/X_FRONTIER_W54")


# ============================================================ FIG4 结块度
def fig4():
    # 来源：W67 §1.2（signal 级 Fano 2.045 / burst 0.069 / adjacency 0.397；
    #       零假设 1.153 / -0.063 / 0.208；distinct 折叠后 1.883 / -0.017 / 0.277）
    import numpy as np
    metrics = ["会话级 Fano", "burstiness B", "adjacency(≤1)"]
    null = [1.153, -0.063, 0.208]
    meas = [2.045, 0.069, 0.397]
    fold = [1.883, -0.017, 0.277]
    x = np.arange(len(metrics))
    w = 0.26
    fig, ax = plt.subplots(figsize=(9.0, 4.8))
    ax.bar(x - w, null, w, label="均匀/泊松零假设", color=C_GRAY)
    ax.bar(x, meas, w, label="实测(signal 级)", color=C_ORANGE)
    ax.bar(x + w, fold, w, label="折叠同 step 后(distinct)", color=C_GREEN)
    for xi, v in zip(x, meas):
        ax.text(xi, v + 0.04, f"{v:.3f}", ha="center", fontsize=9, color=C_ORANGE)
    ax.axhline(0, color="#444", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics)
    ax.set_ylabel("统计量取值")
    ax.set_title("图4  真实 Tier-1：过度分散（Fano>1）但折叠后连续性≈0（非连续簇）", fontsize=12.5)
    ax.legend(loc="upper right")
    ax.grid(axis="y", ls=":", alpha=0.5)
    save(fig, "fig4_clustering.png", "W67 §1.2")


# ============================================================ FIG5 κ/ρ
def fig5():
    # 来源：W67 §3（spike A/B/C 10.2/9.7/11.3%，cluster D 33.5%；
    #       实测 spike 侧中心 10.4%，区间 [0,10.4]；r0=10%）
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    cats = ["散点(scatter)\n8–13%", "簇聚(cluster)\n33%", "真实信号实测\n10.4%"]
    vals = [10.5, 33.5, 10.4]
    colors = [C_GRAY, C_ORANGE, C_GREEN]
    bars = ax.bar(cats, vals, color=colors, width=0.55)
    # 真实信号误差区间 [0,10.4]
    ax.errorbar([2], [10.4], yerr=[[10.4], [0.0]], fmt="none", ecolor=C_GREEN,
                capsize=10, lw=2)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.1f}%", ha="center",
                fontweight="bold", fontsize=11)
    ax.axhline(10.0, color=C_RED, ls="--", lw=1.1)
    ax.text(2.42, 10.6, "r0=10%", color=C_RED, ha="right", fontsize=9)
    ax.set_ylim(0, 40)
    ax.set_ylabel("κ/ρ（同保护下 q 省下的相对密度）")
    ax.set_title("图5  q 的价值由结块度决定：实测落在散点侧，仅擦线 r0")
    ax.grid(axis="y", ls=":", alpha=0.5)
    save(fig, "fig5_kappa.png", "W67 §3; 锚点 E10/EXCHANGE_RATE_W58B3")


# ============================================================ FIG6 支配
def fig6():
    # 来源：W65 §4.2（line 密度预算 P：d1 0.826 / d2 0.978 / d3 0.957 / d5 0.957 / d10 0.957；
    #       structure P≡1.0；matched 密度 P：0.870/0.978/0.978/1.0/1.0）
    import numpy as np
    ds = [1, 2, 3, 5, 10]
    struct = [1.0, 1.0, 1.0, 1.0, 1.0]
    budget_line = [0.826, 0.978, 0.957, 0.957, 0.957]
    budget_match = [0.870, 0.978, 0.978, 1.0, 1.0]
    x = np.arange(len(ds))
    fig, ax = plt.subplots(figsize=(9.2, 4.8))
    ax.plot(x, struct, "-o", color=C_BLUE, lw=2, ms=10, label="结构间距表 P (=1.0)")
    ax.plot(x, budget_line, "-s", color=C_ORANGE, lw=2, ms=9, label="F1 预算(line 密度) P")
    ax.plot(x, budget_match, "-^", color=C_GREEN, lw=1.6, ms=8, ls="--",
            label="F1 预算(matched 密度) P")
    for xi, v in zip(x, budget_line):
        ax.text(xi, v - 0.018, f"{v:.3f}", ha="center", fontsize=8.6, color=C_ORANGE)
    ax.set_xticks(x)
    ax.set_xticklabels([f"d={d}" for d in ds])
    ax.set_ylim(0.78, 1.03)
    ax.set_ylabel("P(L≤d)（保护率）")
    ax.set_title("图6  同密度下 F1 预算被结构表支配：d≤3 严格更差，d≥5 仅地板饱和持平")
    ax.legend(loc="lower right")
    ax.grid(axis="y", ls=":", alpha=0.5)
    save(fig, "fig6_domination.png", "W65 §4.2")


# ============================================================ FIG7 性能
def fig7():
    # 来源：W69 §2（吞吐 f1_base 55692.7 / f1_ev 52245.0 / f1_busy 27830.7；
    #       p50/p99: base 13.9/34.1, ev 15.2/36.1, busy 14.4/41.6; busy p999 14591.1µs）
    import numpy as np
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.4, 4.6))
    arms = ["基线\n(无学习)", "事件驱动\n学习", "忙循环\n学习(反例)"]
    thr = [55692.7, 52245.0, 27830.7]
    bars = ax1.bar(arms, thr, color=[C_BLUE, C_GREEN, C_RED], width=0.6)
    for b, v in zip(bars, thr):
        ax1.text(b.get_x() + b.get_width() / 2, v + 900, f"{v:,.0f}", ha="center",
                 fontsize=10, fontweight="bold")
    ax1.axhline(55692.7, color=C_BLUE, ls=":", lw=1)
    ax1.set_ylabel("每核步决策吞吐（次/秒）")
    ax1.set_title("吞吐：忙循环砍半（0.50×）")
    ax1.set_ylim(0, 64000)
    ax1.grid(axis="y", ls=":", alpha=0.5)

    p50 = [13.9, 15.2, 14.4]
    p99 = [34.1, 36.1, 41.6]
    x = np.arange(3)
    w = 0.36
    ax2.bar(x - w / 2, p50, w, label="p50", color=C_SOFT, edgecolor=C_BLUE)
    ax2.bar(x + w / 2, p99, w, label="p99", color=C_ORANGE)
    for xi, v in zip(x, p99):
        ax2.text(xi + w / 2, v + 1.2, f"{v:.1f}", ha="center", fontsize=9)
    ax2.axhline(100, color=C_RED, ls="--", lw=1)
    ax2.text(2.45, 101, "判据 p99≤100µs", color=C_RED, ha="right", fontsize=9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(["基线", "事件驱动", "忙循环"])
    ax2.set_ylabel("每步决策延迟（µs）")
    ax2.set_title("延迟：p50/p99 均在预算内；忙循环 p999 达 14.6ms 尾")
    ax2.set_ylim(0, 115)
    ax2.legend(loc="upper left")
    ax2.grid(axis="y", ls=":", alpha=0.5)
    fig.suptitle("图7  真实栈性能（W69）：决策 O(1) 无 IO，学习线程必须事件驱动", fontsize=14,
                 fontweight="bold", color=C_BLUE)
    save(fig, "fig7_perf.png", "W69 §2")


# ============================================================ FIG8 CA/RT
def fig8():
    # 来源：W68 §1（L0:5 L1:6 L2:3 L3:3 L4:1 L5:6 → 24 PASS）/ §2（R1–R8 全 PASS）
    import numpy as np
    rows = ["L0 静态", "L1 单元", "L2 跨进程", "L3 集成", "L4 黄金", "L5 故障注入",
            "R1 假保护", "R2 事件丢失", "R3 权限绕过", "R4 q 污染",
            "R5 预算逃逸", "R6 存储/恢复", "R7 竞态", "R8 漂移"]
    counts = [5, 6, 3, 3, 1, 6, 1, 1, 1, 1, 1, 1, 1, 1]
    maxn = 6
    grid = np.full((len(rows), maxn), np.nan)
    for r, c in enumerate(counts):
        for k in range(c):
            grid[r, k] = 1.0  # PASS
    fig, ax = plt.subplots(figsize=(7.6, 6.4))
    cmap = matplotlib.colors.ListedColormap([C_GREEN])
    ax.imshow(np.nan_to_num(grid, nan=0.0), aspect="auto", cmap=matplotlib.colors.ListedColormap(
        ["#ededed", C_GREEN]), vmin=0, vmax=1)
    for r, c in enumerate(counts):
        for k in range(c):
            ax.text(k, r, "PASS", ha="center", va="center", color="white",
                    fontsize=7.6, fontweight="bold")
        for k in range(c, maxn):
            ax.text(k, r, "—", ha="center", va="center", color="#999", fontsize=9)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(rows, fontsize=9.5)
    ax.set_xticks(range(maxn))
    ax.set_xticklabels([f"#{i+1}" for i in range(maxn)], fontsize=9)
    ax.set_xlabel("同类用例序号（空白=该层无此序号）")
    ax.set_title("图8  通道 A（L0–L5，24/24）与红队（R1–R8，8/8）全 PASS（进程内受控）")
    save(fig, "fig8_ca_rt.png", "W68 §1/§2")


# ============================================================ FIG9 折叠示意
def fig9():
    # 来源：W70 §1.1/§2.2（n 步内 ≥m 次折叠为 1、加权；Tier-2 10297→9248/8730，只吸收 10–15%）
    import numpy as np
    fig, ax = plt.subplots(figsize=(11.2, 4.4))
    ax.set_xlim(0, 20)
    ax.set_ylim(0, 5)
    ax.axis("off")
    # 原始事件流
    ax.text(0.2, 4.5, "原始 Tier-2 事件流（重试/工具报错/打断）", fontsize=11,
            fontweight="bold", color=C_BLUE)
    rng = np.random.RandomState(7)
    xs = sorted(rng.uniform(0.6, 19.2, 26))
    for x in xs:
        ax.plot([x], [3.55], marker="|", ms=16, color=C_GRAY)
    # 折叠窗口 [n] 内 >= m -> 1
    for (a, b, keep) in [(1.0, 5.0, True), (7.0, 9.0, True), (12.0, 17.0, False), (18.0, 19.3, False)]:
        color = C_ORANGE if keep else "#c9c9c9"
        ax.add_patch(Rectangle((a, 3.1), b - a, 0.9, fill=False, ec=color, lw=1.8, ls="--"))
    ax.annotate("", xy=(9.5, 2.3), xytext=(5.5, 3.1),
                arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=2))
    ax.text(7.4, 1.95, "n 步内 ≥ m 次 → 折叠为 1 个（权重 w_fold）", fontsize=10.5, color=C_ORANGE)
    # 折叠后
    foldx = [3.0, 8.0, 4.0]  # 示意：少量折叠点
    ax.text(0.2, 1.35, "折叠后 + 加权", fontsize=11, fontweight="bold", color=C_GREEN)
    for i, x in enumerate([3.0, 8.0, 11.0, 15.0]):
        ax.plot([x], [0.7], marker="o", ms=13, color=C_GREEN)
        ax.text(x, 0.30, "w1", ha="center", fontsize=8, color=C_GREEN)
    ax.plot([5.0], [0.7], marker="s", ms=14, color=C_ORANGE)
    ax.text(5.0, 0.30, "w_fold", ha="center", fontsize=8, color=C_ORANGE)
    # 关键注释
    ax.text(10.2, 2.85, "实测：只吸收 10–15% 事件\n(10297 → 9248 / 8730)", fontsize=11,
            color=C_RED, fontweight="bold")
    ax.text(10.2, 2.35, "基率仍 41–47%（vs Tier-1 6.8%）", fontsize=10, color="#333")
    ax.set_title("图9  折叠+加权示意：折叠是“连续簇”压缩器，对“广度噪声”近乎无效")
    save(fig, "fig9_fold.png", "W70 §1.1/§2.2")


# ============================================================ FIG10 产品形态
def fig10():
    # 来源：W64 §1/§5（F1 默认 off、fail-closed、可回 S0）、F1_SPEC §6（固定点不可减）、
    #       W66/W69（无 IO、事件驱动学习）、W65 §4.1（ρ_max 密度钳位）
    fig, ax = plt.subplots(figsize=(11.6, 6.2))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 8)
    ax.axis("off")

    def box(x, y, w, h, text, fc, ec, fs=10, tc="#111"):
        ax.add_patch(Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=1.6, zorder=2))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
                color=tc, zorder=3, wrap=True)

    # 硬界
    box(3.4, 6.5, 5.2, 1.1,
        "固定点硬界（不可减，I-G7）\n三族五时点 + 人类新回合起点", "#eef4fa", C_BLUE, 10.5, C_BLUE)
    # 两臂
    box(0.6, 3.9, 4.4, 1.6,
        "默认臂：结构间距表\nX1 q-blind，P(L≤d)≡1.0\n（无需学习，直接交付）",
        "#f2f2f2", C_GRAY, 10)
    box(6.9, 3.9, 4.6, 1.6,
        "条件臂：F1(q) 概率打点\n默认 off · fail-closed · 可回 S0\n仅当信号足够稀有且对齐时启用",
        "#fff6e0", C_ORANGE, 9.8)
    # 三护栏
    box(0.6, 1.2, 3.5, 1.9, "护栏①\n每核步 O(1)\n无 IO（探针断言）", "#eaf1f8", C_BLUE, 9.6)
    box(4.35, 1.2, 3.5, 1.9, "护栏②\n学习线程必须\n事件驱动（禁忙循环）", "#eaf1f8", C_BLUE, 9.6)
    box(8.1, 1.2, 3.5, 1.9, "护栏③\nρ_max 密度钳位\n（只压不涨）", "#eaf1f8", C_BLUE, 9.6)
    # 箭头
    ax.annotate("", xy=(3.0, 5.5), xytext=(4.6, 6.5),
                arrowprops=dict(arrowstyle="->", color=C_GRAY, lw=2))
    ax.annotate("", xy=(9.2, 5.5), xytext=(7.9, 6.5),
                arrowprops=dict(arrowstyle="->", color=C_ORANGE, lw=2))
    ax.text(6.0, 7.95, "图10  产品形态决策：结构表为默认，F1 为条件臂，固定点硬界 + 三护栏",
            ha="center", fontsize=13, fontweight="bold", color=C_BLUE)
    save(fig, "fig10_form.png", "W64 §1/§5; F1_SPEC §6; W66/W69; W65 §4.1")


if __name__ == "__main__":
    fig1(); fig2(); fig3(); fig4(); fig5()
    fig6(); fig7(); fig8(); fig9(); fig10()
    prov = OUT.parent / "FIGURES_PROVENANCE_W71.md"
    with open(prov, "w", encoding="utf-8") as f:
        f.write("# E13 / W71 图表来源清单（fig1–fig10）\n\n")
        f.write("> 全部数字逐字取自 E12 / E9 / E11 报表表格；本脚本未从原始 JSON 复算。\n\n")
        f.write("| 图 | 来源 |\n|---|---|\n")
        for name, src in saved:
            f.write(f"| `{name}` | {src} |\n")
    print("done. wrote", len(saved), "figures")
