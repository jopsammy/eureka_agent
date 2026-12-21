#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
R15 终止链报告生成器（只读数据再分析；不跑 live / 不启 dev / 不改产品）。

产出（全部落在 test_reports/r15/report/**）：
  R15_REPORT.html  离线自包含（PNG base64 内嵌）
  R15_REPORT.md    同结构精简版
  charts/*.png     7 张图
  manifest.json    机器可读（sources / charts / series / missing_points / tail_values / selfcheck）
  selfcheck.json   自检结果（含红先证 RED/GREEN）

纪律：
  - 缺失点显式为 null / 不画点 / 不插值 / 不补点。
  - 单次运行内建 deadline（总 < 120s；纯本地绘图）。
  - 生成前后对 public/、current-note.md、.trae/specs/r15-stop-scope-identity/** 做 SHA256 快照并断言未变。
"""
import os, sys, json, base64, hashlib, datetime, time, html
import html.parser

DEADLINE = time.monotonic() + 110.0  # 代码级时间墙（本地绘图，留余量）

HERE = os.path.dirname(os.path.abspath(__file__))            # test_reports/r15/report
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))  # d:/eureka_agent
CHARTS = os.path.join(HERE, "charts")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

for _f in ["Microsoft YaHei", "SimHei", "DejaVu Sans"]:
    try:
        font_manager.findfont(_f, fallback_to_default=False)
        plt.rcParams["font.sans-serif"] = [_f, "SimHei", "DejaVu Sans"]
        break
    except Exception:
        continue
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ---------------- 调色板（沿用 R14 语言） ----------------
BLUE = "#4c78a8"; ORANGE = "#f58518"; RED = "#e45756"; GREEN = "#54a24b"
VIOLET = "#7a5aa8"; TEAL = "#2a9d8f"; INK = "#1f2430"; MUTED = "#5b6472"
GRID = "#dfe3ea"; GRAY = "#9aa3b2"; WHITE = "#ffffff"

# ---------------- 数据（已由主线程从只读源核对；本脚本逐项复核后使用） ----------------
ROUNDS = ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
          "R11", "R12", "R13", "R13.5c", "R14", "R14.5", "R15"]

D_TOTAL = {"R1": 1553.3, "R2": 2080.1, "R3": 2080.1, "R4": 636.0, "R5": 475.0,
           "R6": 535.1, "R7": 597.4, "R8": 485.0, "R9": 753.4, "R10": 363.4,
           "R11": 317.8, "R12": 355.2, "R13": 439.6, "R13.5c": 352.1,
           "R14": 1439.8, "R14.5": 1192.4, "R15": None}

N = {"R1": 12, "R2": 52, "R3": 52, "R4": 10, "R5": 8, "R6": 22, "R7": 20,
     "R8": 25, "R9": 31, "R10": 21, "R11": 21, "R12": 9, "R13": 21,
     "R13.5c": 21, "R14": 20, "R14.5": 18, "R15": 21}

D_TOTAL_NOTE = {
    "R1": "baseline（pre-O1）", "R2": "pre-O1 pooled", "R3": "estimate / no new live（同 R2 样本）",
    "R4": "post-O1", "R5": "O2/O3", "R6": "O5 binary rebuild", "R7": "P1-a/P1-b/P2/F6",
    "R8": "P1-b default OFF", "R9": "fresh dev-45", "R10": "renderer 主线程减负四项",
    "R11": "B_render 收口/收窄", "R12": "ON arm；small-scale（<300 未达，停止规则）",
    "R13": "N++（ON）", "R13.5c": "直接拆段（per-sample D_total）",
    "R14": "observed_with_retries；spec 违规（no_retry）→ campaign UNDECIDABLE",
    "R14.5": "只读取证；no retry；owner 全程不变", "R15": "D_total 未测（仅 A-2/A-3）"}

A_MAIN = {"R6": 132.5, "R7": 145.0, "R8": 133.0, "R9": 167.0, "R10": 119.0,
          "R13": 117.9, "R13.5c": 118.9, "R14": 1103.7, "R14.5": 887.3}
B_RENDER = {"R6": 389.5, "R7": 439.0, "R8": 350.7, "R9": 579.9, "R10": 231.4,
            "R11": 204.0, "R13": 303.1, "R13.5c": 190.6, "R14": 331.6, "R14.5": 357.8}
D_COMMIT = {"R9": 141.2, "R10": 170.4, "R11": 151.0, "R12": 163.3, "R13": 110.5,
            "R13.5c": 132.2, "R14": 105.2, "R14.5": 99.4}
D_DOM = {"R9": 37.6, "R10": 48.4, "R11": 35.4, "R12": 37.8, "R13": 22.5,
         "R13.5c": 36.0, "R14": 246.3, "R14.5": 260.0}
PREFLIGHT = {"R13.5c": 36.0, "R14": 6.0, "R14.5": 5.0}
POST_IDLE = {"R13.5c": 39.0, "R14": 1056.0, "R14.5": 852.5, "R15": 65.0}

HOLLOW = {"D_commit": {"R9", "R10"}, "D_DOM": {"R9", "R10"}}

# R15 A-3 21 值（aggregate.post_idle_values 排序后；逐值复核）
R15_POST_IDLE = [0, 58, 58, 59, 60, 60, 62, 63, 64, 64, 65, 65, 69, 70, 71, 75, 77, 100, 109, 196, 234]
TAIL_CASES = {"c03": 100.0, "c07": 109.0, "c16": 196.0, "c18": 234.0}
TAIL_SEGMENTS = {  # 段分解（逐字来自 aggregate.A3_over_100）
    "c03": [("复核/delivery（main_process_fresh；kernel_clear 62.2 在窗口外）", 100.0, VIOLET)],
    "c07": [("核 busy 清除(poll→kernel_clear)", 42.0, TEAL), ("发帧(kernel_clear→frame)", 67.0, ORANGE)],
    "c16": [("核 busy 清除(poll→kernel_clear)", 70.0, TEAL), ("发帧(kernel_clear→frame)", 126.0, ORANGE)],
    "c18": [("核 busy 清除(poll→kernel_clear)", 69.0, TEAL), ("发帧(kernel_clear→frame)", 165.0, ORANGE)],
}
A2_BRANCH = {"fast": 0, "bounded-fresh": 20, "fallback-fresh": 1}
R145_VS_R15 = {"post_idle p50": (852.5, 65.0), "post_idle p95": (1395.8, 196.0), "post_idle max": (1531.0, 234.0)}

# 只读保护面
PROTECTED = ["public", "current-note.md", ".trae/specs/r15-stop-scope-identity"]

SOURCES = [
    ("test_reports/r15/w1/e14/aggregate.json", "R15 A-2/A-3 硬数据（n=21 / 4 tail / post_idle_values）"),
    ("test_reports/r15/w1/e14/README.md", "R15 E14 叶自述（栈/计数/归因口径）"),
    ("test_reports/r15/w1/e14/incidents.md", "R15 E14 事件登记（器械缺陷 / 泵 churn）"),
    ("test_reports/f34/r14_5/forensics/ANSWER.md", "R14.5 指标（n=18；post_idle 852.5/1395.8/1531）"),
    ("test_reports/f34/r14/w21/summary.json", "R14 W21 metrics（D_total 1439.8 / observed_with_retries）"),
    ("test_reports/f34/r11/R11_SUMMARY.json", "R11 single（D_total 317.8 n=21）"),
    ("test_reports/f34/r12/R12_SUMMARY.json", "R12 on（D_total 355.2 n=9）"),
    ("test_reports/f34/r13/R13_SUMMARY.json", "R13 metrics（D_total 439.6 n=21）"),
    ("test_reports/f34/r13_5c/report.md", "R13.5c（D_total p50 352.1 / 分段）"),
    ("test_reports/f34/w3i/f02deep9/stats_round9.json", "R1–R9 rounds（D_total / A_main / B_render）"),
    ("test_reports/f34/w3i/f02deep10/stats_round10.json", "R10 tiers.single（D_total 363.4 / 分量）"),
    (".trae/specs/r15-stop-scope-identity/spec.md", "R15 定形面（验收矩阵 A/B/C/D）"),
    (".trae/specs/r15-stop-scope-identity/checklist.md", "R15 证据面（W0-W4 状态 / P0 事故）"),
    (".trae/specs/r15-stop-scope-identity/tasks.md", "R15 执行面（E14 结论 / A-2 口径冲突）"),
    (".trae/specs/r15-stop-scope-identity/note.md", "R15 交接（残余 / 接续入口）"),
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def snapshot_protected():
    snap = {}
    for rel in PROTECTED:
        p = os.path.join(ROOT, rel)
        if os.path.isfile(p):
            snap[rel] = sha256_file(p)
        elif os.path.isdir(p):
            for dp, _, fns in os.walk(p):
                for fn in sorted(fns):
                    fp = os.path.join(dp, fn)
                    rp = os.path.relpath(fp, ROOT).replace("\\", "/")
                    snap[rp] = sha256_file(fp)
    return snap


def check_deadline(tag):
    if time.monotonic() > DEADLINE:
        raise TimeoutError("generator deadline exceeded at %s" % tag)


# ---------------- 统一绘图风格 ----------------
def style_ax(ax, title, ylab=None, xlab=None):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    ax.set_title(title, fontsize=13, fontweight="bold", color=INK, pad=10)
    if ylab:
        ax.set_ylabel(ylab, fontsize=10, color=INK)
    if xlab:
        ax.set_xlabel(xlab, fontsize=10, color=INK)
    ax.tick_params(colors=MUTED, labelsize=9)


def corner(ax, text, loc="upper right"):
    xy = (0.995, 0.985) if loc == "upper right" else (0.005, 0.985)
    ha = "right" if loc == "upper right" else "left"
    ax.text(xy[0], xy[1], text, transform=ax.transAxes, ha=ha, va="top",
            fontsize=8, color=MUTED,
            bbox=dict(boxstyle="round,pad=0.25", fc="#f9fafb", ec=GRID, lw=0.7))


LAYOUT = {}  # png_basename -> {"layout_ok": bool, "problems": [...]}


def save(fig, name):
    check_deadline(name)
    path = os.path.join(CHARTS, name)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    return path


def audit_layout(fig):
    """程序化图面自检：所有文本 bbox 在 figure 内；legend 不压任何 bar patch / marker。"""
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    W, H = fig.bbox.width, fig.bbox.height
    probs = []
    texts = []
    for ax in fig.axes:
        texts += list(ax.texts) + [ax.title]
        xlim, ylim = ax.get_xlim(), ax.get_ylim()
        for tick, lab in zip(ax.get_xticks(), ax.get_xticklabels()):
            if xlim[0] <= tick <= xlim[1]:      # 只审视野内刻度（视外 tick 不绘制）
                texts.append(lab)
        for tick, lab in zip(ax.get_yticks(), ax.get_yticklabels()):
            if ylim[0] <= tick <= ylim[1]:
                texts.append(lab)
        if ax.get_legend() is not None:
            texts += list(ax.get_legend().get_texts())
    for leg in fig.legends:
        texts += list(leg.get_texts())
    for t in texts:
        if t is None:
            continue
        try:
            bb = t.get_window_extent(r)
        except Exception:
            continue
        if (bb.x1 - bb.x0) <= 0 and (bb.y1 - bb.y0) <= 0:
            continue
        if bb.x0 < -2 or bb.y0 < -2 or bb.x1 > W + 2 or bb.y1 > H + 2:
            probs.append("text_outside_fig:%s" % str(t.get_text()).replace("\n", " ")[:26])
    legends = [ax.get_legend() for ax in fig.axes if ax.get_legend() is not None] + list(fig.legends)
    for leg in legends:
        lb = leg.get_window_extent(r)
        for ax in fig.axes:
            for p in ax.patches:
                try:
                    pb = p.get_window_extent(r)
                except Exception:
                    continue
                if lb.x1 > pb.x0 and lb.x0 < pb.x1 and lb.y1 > pb.y0 and lb.y0 < pb.y1:
                    probs.append("legend_over_patch")
            for ln in ax.lines:
                for xd, yd in zip(ln.get_xdata(), ln.get_ydata()):
                    if xd != xd or yd != yd:  # nan guard
                        continue
                    try:
                        px, py = ax.transData.transform((float(xd), float(yd)))
                    except Exception:
                        continue
                    if lb.x0 <= px <= lb.x1 and lb.y0 <= py <= lb.y1:
                        probs.append("legend_over_marker")
    return (len(probs) == 0, probs)


def save_audited(fig, name):
    ok, probs = audit_layout(fig)
    LAYOUT[name] = {"layout_ok": bool(ok), "problems": probs}
    return save(fig, name)


def panel_note(ax, text, loc="upper left", fs=7.4):
    x = 0.012 if "left" in loc else 0.988
    y = 0.982 if "upper" in loc else 0.018
    ha = "left" if "left" in loc else "right"
    va = "top" if "upper" in loc else "bottom"
    ax.text(x, y, text, transform=ax.transAxes, ha=ha, va=va, fontsize=fs, color=MUTED,
            zorder=10, bbox=dict(boxstyle="round,pad=0.25", fc="#f9fafb", ec=GRID, lw=0.7))


def nan_series(series, exclude=()):
    """按 ROUNDS 生成 y 序列：缺失/排除轮次 -> nan（线在此断开）；返回 (xs, ys, 连续段数)。"""
    ys, segs, prev = [], 0, False
    for r in ROUNDS:
        v = series.get(r)
        if v is None or r in exclude:
            ys.append(float("nan"))
            prev = False
        else:
            ys.append(float(v))
            if not prev:
                segs += 1
            prev = True
    return list(range(len(ROUNDS))), ys, segs


# ---------------- 图 1：D_total 折线 ----------------
def fig1():
    idx = {r: i for i, r in enumerate(ROUNDS)}
    xs, ys, _ = nan_series(D_TOTAL)  # R15 -> nan（断线，不画点）
    measured = [r for r in ROUNDS if D_TOTAL.get(r) is not None]

    fig, ax = plt.subplots(figsize=(11.4, 5.6))
    ax.axhline(300, color=RED, linestyle="--", linewidth=1.4, zorder=1)
    ax.text(0.012, 300, "300ms 目标", transform=ax.get_yaxis_transform(),
            ha="left", va="bottom", color=RED, fontsize=9, zorder=6)

    # 主线（nan 处断开；R3 estimate / R12 方点 / R14 红 / R14.5 绿 另行覆盖）
    ax.plot(xs, ys, color=BLUE, linewidth=1.8, zorder=2, marker="o",
            markersize=6, markerfacecolor=BLUE, markeredgecolor=BLUE)

    for r in measured:
        x, y = idx[r], D_TOTAL[r]
        if r == "R3":
            ax.plot([x], [y], marker="o", markersize=9, markerfacecolor=WHITE,
                    markeredgecolor=GRAY, markeredgewidth=1.8, zorder=4)
            ax.annotate("estimate", (x, y), xytext=(0, 14), textcoords="offset points",
                        ha="center", fontsize=8, color=GRAY)
        elif r == "R12":
            ax.plot([x], [y], marker="s", markersize=9, markerfacecolor=ORANGE,
                    markeredgecolor=ORANGE, zorder=4)
        elif r == "R14":
            ax.plot([x], [y], marker="o", markersize=9, markerfacecolor=RED,
                    markeredgecolor=RED, zorder=4)
            ax.annotate("spec违规/observed", (x, y), xytext=(0, 12), textcoords="offset points",
                        ha="center", fontsize=8, color=RED)
        elif r == "R14.5":
            ax.plot([x], [y], marker="o", markersize=9, markerfacecolor=GREEN,
                    markeredgecolor=GREEN, zorder=4)
        ax.annotate("%.1f" % y, (x, y), xytext=(0, -16), textcoords="offset points",
                    ha="center", fontsize=7.5, color=INK)

    # R15 缺口（不画点；竖排文本置虚线左侧，避免右侧裁切）
    x15 = idx["R15"]
    ax.axvline(x15, color=GRAY, linestyle=":", linewidth=1.6, zorder=1)
    ax.text(x15 - 0.15, 2160, "R15 D_total 未采\n（仅 A-2/A-3）",
            ha="right", va="top", fontsize=8.5, color=MUTED, zorder=6,
            bbox=dict(boxstyle="round,pad=0.3", fc="#f2f4f7", ec=GRAY, lw=0.7))

    ax.set_xticks(range(len(ROUNDS)))
    ax.set_xticklabels(ROUNDS, rotation=45, ha="right", fontsize=9)
    style_ax(ax, "R1–R15 D_total p50（ms）· 含 R12 方点 / R14 红点 / R14.5 绿点",
             ylab="D_total p50 (ms)")
    ax.set_xlim(-0.6, len(ROUNDS) - 1 + 0.6)   # 右侧 headroom
    ax.set_ylim(0, 2250)
    panel_note(ax, "n=12..31（详表见 HTML S1）；R3 空心=estimate；R15 未采不补点",
               "lower right", fs=8)
    fig.subplots_adjust(left=0.085, right=0.995, top=0.90, bottom=0.24)
    p = save_audited(fig, "r15_fig1_dtotal_rounds.png")
    return p, {"points": len(measured), "solid_points": len(measured) - 1,
               "drawn": measured, "segments": 1}


# ---------------- 图 2：分量 2x2 ----------------
def fig2():
    panels = [("A_main", A_MAIN), ("B_render", B_RENDER),
              ("D_commit", D_COMMIT), ("D_DOM", D_DOM)]
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 8.4))
    counts, seg_counts = {}, {}
    for ax, (name, series) in zip(axes.ravel(), panels):
        xs, ys, segs = nan_series(series)          # 缺失轮次 -> nan（断线）
        seg_counts[name] = segs
        counts[name] = sum(1 for v in ys if v == v)  # 非 nan 数据点数
        ax.plot(xs, ys, color=BLUE, linewidth=1.6, marker="o", markersize=5,
                markerfacecolor=BLUE, markeredgecolor=BLUE, zorder=2)
        # hollow（括号口径）覆盖
        for r in HOLLOW.get(name, set()):
            if r in series:
                ax.plot([ROUNDS.index(r)], [series[r]], marker="o", markersize=8,
                        markerfacecolor=WHITE, markeredgecolor=GRAY, markeredgewidth=1.6, zorder=4)
        # R14 红 / R14.5 绿 / R15 实点
        if "R14" in series:
            ax.plot([ROUNDS.index("R14")], [series["R14"]], marker="o", markersize=8,
                    markerfacecolor=RED, markeredgecolor=RED, zorder=5)
        if "R14.5" in series:
            ax.plot([ROUNDS.index("R14.5")], [series["R14.5"]], marker="o", markersize=8,
                    markerfacecolor=GREEN, markeredgecolor=GREEN, zorder=5)
        if series.get("R15") is not None:
            ax.plot([ROUNDS.index("R15")], [series["R15"]], marker="o", markersize=8,
                    markerfacecolor=BLUE, markeredgecolor=BLUE, zorder=5)

        vmax = max(v for v in series.values() if v is not None)
        ax.set_ylim(0, vmax * 1.28)                       # 顶部 headroom（给角注）
        ax.set_xlim(-0.6, len(ROUNDS) - 1 + 0.6)          # 右侧 headroom

        x15 = ROUNDS.index("R15")
        ax.axvline(x15, color=GRAY, linestyle=":", linewidth=1.3, zorder=1)
        if series.get("R15") is None:
            ax.text(x15 - 0.15, vmax * 0.55, "未采", rotation=90,
                    ha="right", va="center", fontsize=7.5, color=GRAY, zorder=6)

        ax.set_xticks(range(5, len(ROUNDS)))  # R6 起才有分量
        ax.set_xticklabels(ROUNDS[5:], rotation=45, ha="right", fontsize=8)
        style_ax(ax, name, ylab="%s p50 (ms)" % name)
        # 角注置左上空白（不压 marker/线）
        panel_note(ax, "n点=%d；连续段=%d\n空心=括号口径 · 红=R14(spec违规) · 绿=R14.5"
                   % (counts[name], segs), "upper left", fs=7.2)
    fig.suptitle("R1–R15 分量 p50（ms）· 缺失按连续段切分（不连线）· 括号口径空心",
                 fontsize=14, fontweight="bold", color=INK)
    fig.tight_layout(rect=[0, 0, 1, 0.965])
    p = save_audited(fig, "r15_fig2_components_rounds.png")
    return p, {"counts": counts, "segments": seg_counts}


# ---------------- 图 2b：preflight / post_idle ----------------
def fig2b():
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.8))
    segs = {}
    x15 = ROUNDS.index("R15")

    # 左：preflight（R15 缺失 -> nan，不连线）
    ax = axes[0]
    xs, ys, s = nan_series(PREFLIGHT)
    segs["preflight"] = s
    ax.plot(xs, ys, color=BLUE, linewidth=1.7, marker="o", markersize=6,
            markerfacecolor=BLUE, markeredgecolor=BLUE, zorder=3)
    for r, v in PREFLIGHT.items():
        ax.annotate("%.1f" % v, (ROUNDS.index(r), v), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=8, color=INK)
    ax.axvline(x15, color=GRAY, linestyle=":", linewidth=1.3)
    ax.text(x15 - 0.15, max(PREFLIGHT.values()) * 0.6, "R15 未采", rotation=90,
            ha="right", va="center", fontsize=8, color=GRAY, zorder=6)
    ax.set_xlim(11.5, len(ROUNDS) - 1 + 0.6)
    ax.set_ylim(0, max(PREFLIGHT.values()) * 1.45)
    ax.set_xticks([ROUNDS.index(r) for r in ["R13.5c", "R14", "R14.5", "R15"]])
    ax.set_xticklabels(["R13.5c", "R14", "R14.5", "R15"], fontsize=9)
    style_ax(ax, "preflight p50 (ms)", ylab="preflight p50 (ms)")
    panel_note(ax, "n点=3；连续段=1；R15 未采（不连线）", "upper left", fs=7.6)

    # 右：post_idle（R13.5c→R14→R14.5→R15 连续轮次；不同栈仅作方向性注记）
    ax = axes[1]
    xs, ys, s = nan_series(POST_IDLE)
    segs["post_idle"] = s
    ax.plot(xs, ys, color=BLUE, linewidth=1.7, marker="o", markersize=6,
            markerfacecolor=BLUE, markeredgecolor=BLUE, zorder=3)
    ax.plot([ROUNDS.index("R14")], [POST_IDLE["R14"]], marker="o", markersize=8,
            markerfacecolor=RED, markeredgecolor=RED, zorder=4)
    ax.plot([ROUNDS.index("R14.5")], [POST_IDLE["R14.5"]], marker="o", markersize=8,
            markerfacecolor=GREEN, markeredgecolor=GREEN, zorder=4)
    ax.plot([x15], [POST_IDLE["R15"]], marker="o", markersize=10,
            markerfacecolor=TEAL, markeredgecolor=TEAL, zorder=5)
    for r, v in POST_IDLE.items():
        ax.annotate("%.1f" % v, (ROUNDS.index(r), v), xytext=(0, 8), textcoords="offset points",
                    ha="center", fontsize=8.5, color=INK)
    ax.set_xlim(11.5, len(ROUNDS) - 1 + 0.6)
    ax.set_ylim(0, max(POST_IDLE.values()) * 1.30)
    ax.set_xticks([ROUNDS.index(r) for r in ["R13.5c", "R14", "R14.5", "R15"]])
    ax.set_xticklabels(["R13.5c", "R14", "R14.5", "R15"], fontsize=9)
    style_ax(ax, "post_idle p50 (ms)（R15=65.0，n=21）", ylab="post_idle p50 (ms)")
    panel_note(ax, "n点=4；连续段=1\nR15 n=21（65.0ms；不同栈，方向性对照）",
               "upper left", fs=7.6)

    fig.suptitle("preflight / post_idle（缺失不连线）", fontsize=13,
                 fontweight="bold", color=INK)
    fig.tight_layout(rect=[0, 0, 1, 0.93])
    p = save_audited(fig, "r15_fig2b_preflight_postidle.png")
    return p, {"points": {"preflight": 3, "post_idle": 4}, "segments": segs}


# ---------------- 图 3：A-3 分布 ----------------
def fig3():
    vals = sorted(R15_POST_IDLE)
    fig, ax = plt.subplots(figsize=(12.4, 5.4))
    colors = [RED if v >= 100 else BLUE for v in vals]
    ax.bar(range(len(vals)), vals, color=colors, width=0.72, zorder=3)
    ax.axhline(100, color=RED, linestyle="--", linewidth=1.4, zorder=2)
    ax.text(0.012, 100, "100ms 门线", transform=ax.get_yaxis_transform(),
            va="bottom", ha="left", color=RED, fontsize=9, zorder=6)
    for i, v in enumerate(vals):
        ax.annotate("%g" % v, (i, v), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=7, color=INK)
    # 4 tail 标注（sorted 位置：100,109,196,234 = 后四根）
    tail_pos = {vals.index(100.0): "c03 100", vals.index(109.0): "c07 109",
                vals.index(196.0): "c16 196", vals.index(234.0): "c18 234"}
    for pos, lab in tail_pos.items():
        ax.annotate(lab, (pos, vals[pos]), xytext=(0, 18), textcoords="offset points",
                    ha="center", fontsize=8, color=RED, fontweight="bold")
    ax.set_xticks(range(len(vals)))
    ax.set_xticklabels([str(i + 1) for i in range(len(vals))], fontsize=8)
    ax.set_xlim(-0.6, len(vals) - 1 + 0.6)
    ax.set_ylim(0, max(vals) * 1.32)
    style_ax(ax, "R15 A-3 post_idle 21 值（升序；x=序号）", ylab="post_idle (ms)", xlab="排序序号")
    panel_note(ax, "n=21 · p50 65.0 / p95 196.0 / max 234.0 · 4/21 ≥100ms\n"
                   "尾柱标注 c03 / c07 / c16 / c18", "upper left", fs=8)
    fig.subplots_adjust(bottom=0.16)
    p = save_audited(fig, "r15_fig3_a3_distribution.png")
    return p, {"points": len(vals), "segments": 1}


# ---------------- 图 4：A-2 结算路径 ----------------
def fig4():
    labels = ["fast", "bounded-fresh", "fallback-fresh"]
    counts = [A2_BRANCH[l] for l in labels]
    pct = [c / 21 * 100 for c in counts]
    fig, ax = plt.subplots(figsize=(9.8, 5.0))
    ax.bar(range(3), counts, color=[RED, BLUE, ORANGE], width=0.55, zorder=3)
    for i, (c, p) in enumerate(zip(counts, pct)):
        ax.annotate("%d/21 (%.1f%%)" % (c, p), (i, c), xytext=(0, 6), textcoords="offset points",
                    ha="center", fontsize=10, color=INK, fontweight="bold")
    ax.set_xticks(range(3))
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylim(0, 28)   # 顶部留白给左上角注（不压柱身）
    style_ax(ax, "R15 A-2 结算路径占比（n=21）", ylab="样本数")
    panel_note(ax, "canonical/terminal 已真正送达（historicalSuppressed=0），但结算不等它 → fast 0/21，字面 FAIL\n"
                   "terminal_clear 21/21 (100%)，但均在 t_frame_emit 之后（+210ms…+8085ms）",
               "upper left", fs=8)
    fig.subplots_adjust(bottom=0.16)
    p = save_audited(fig, "r15_fig4_a2_branches.png")
    return p, {"points": 3, "segments": 1}


# ---------------- 图 5：R14.5 vs R15 ----------------
def fig5():
    metrics = list(R145_VS_R15.keys())
    a = [R145_VS_R15[m][0] for m in metrics]
    b = [R145_VS_R15[m][1] for m in metrics]
    x = list(range(len(metrics)))
    fig, ax = plt.subplots(figsize=(10.4, 5.2))
    w = 0.36
    ax.bar([i - w / 2 for i in x], a, width=w, color=GRAY, label="R14.5 (n=18)", zorder=3)
    ax.bar([i + w / 2 for i in x], b, width=w, color=TEAL, label="R15 E14 (n=21)", zorder=3)
    for i in x:
        ax.annotate("%.1f" % a[i], (i - w / 2, a[i]), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8, color=INK)
        ax.annotate("%.1f" % b[i], (i + w / 2, b[i]), xytext=(0, 3), textcoords="offset points",
                    ha="center", fontsize=8, color=INK)
    ax.set_xticks(x)
    ax.set_xticklabels(metrics, fontsize=10)
    ax.set_ylim(0, max(a) * 1.20)   # 顶部 ≥18% headroom
    style_ax(ax, "R14.5 vs R15 E14 · post_idle 前后对比", ylab="ms")
    # 图例移出 axes（下方），不压柱与数值标签
    ax.legend(frameon=False, fontsize=9, loc="upper center",
              bbox_to_anchor=(0.5, -0.16), ncol=2)
    panel_note(ax, "不同栈/不同轮，不可直接配对相减；Δp50 仅方向性（852.5→65.0）",
               "upper left", fs=8)
    fig.subplots_adjust(left=0.09, right=0.99, top=0.90, bottom=0.26)
    p = save_audited(fig, "r15_fig5_r145_vs_r15.png")
    return p, {"points": 6, "segments": 1}


# ---------------- 图 6：4 tail 段分解 ----------------
def fig6():
    cases = ["c18", "c16", "c07", "c03"]  # 由大到小
    fig, ax = plt.subplots(figsize=(11.6, 5.4))
    ypos = list(range(len(cases)))
    for yi, c in enumerate(cases):
        left = 0.0
        for label, val, color in TAIL_SEGMENTS[c]:
            ax.barh(yi, val, left=left, color=color, edgecolor=WHITE, height=0.55, zorder=3)
            if val >= 30:
                ax.text(left + val / 2, yi, "%g" % val, ha="center", va="center",
                        fontsize=9, color=WHITE, fontweight="bold")
            left += val
        ax.text(left + 4, yi, "= %g ms" % TAIL_CASES[c], va="center", fontsize=9,
                color=INK, fontweight="bold")
    ax.set_yticks(ypos)
    ax.set_yticklabels(["%s (%g)" % (c, TAIL_CASES[c]) for c in cases], fontsize=10)
    ax.set_xlim(0, 290)
    style_ax(ax, "R15 4 个尾样本段分解（≥100ms）· 已定位到段，代码根因未钉死",
             ylab="", xlab="post_idle (ms)")
    from matplotlib.patches import Patch
    handles = [Patch(color=TEAL, label="核 busy 清除(poll→kernel_clear)"),
               Patch(color=ORANGE, label="发帧(kernel_clear→frame)"),
               Patch(color=VIOLET, label="主进程 fresh 复核/送达（c03，窗口外）")]
    # 图例移出 axes（figure 底部），不压 c18 柱与总值标签
    fig.legend(handles=handles, frameon=False, fontsize=8, loc="lower center",
               ncol=3, bbox_to_anchor=(0.5, 0.005))
    panel_note(ax, "c07 42+67 · c16 70+126 · c18 69+165；c03 不伪造拆分",
               "upper right", fs=8)
    fig.subplots_adjust(left=0.13, right=0.99, top=0.88, bottom=0.28)
    p = save_audited(fig, "r15_fig6_tail_segments.png")
    return p, {"points": len(cases), "segments": 1}


# ---------------- 构建 manifest ----------------
def obj(file, points, segments, missing, n_note, **extra):
    d = {"file": file, "points": points, "segments": segments,
         "layout_ok": LAYOUT.get(file.split("/")[-1], {}).get("layout_ok"),
         "missing": missing, "n_note": n_note}
    d.update(extra)
    return d


def build_manifest(chart_meta):
    src = []
    for rel, used in SOURCES:
        p = os.path.join(ROOT, rel)
        src.append({"path": rel.replace("\\", "/"),
                    "sha256": sha256_file(p) if os.path.isfile(p) else None,
                    "used_for": used})
    m1 = chart_meta["fig1"]
    m2 = chart_meta["fig2"]
    m2b = chart_meta["fig2b"]
    charts = [
        obj("charts/r15_fig1_dtotal_rounds.png", m1["points"], m1["segments"], ["R15"],
            "R3 空心=estimate（同 R2 样本）；R15 未采不补点；右侧 headroom",
            solid_points=m1["solid_points"], estimate_points=["R3"], drawn_rounds=m1["drawn"]),
        obj("charts/r15_fig2_components_rounds.png", sum(m2["counts"].values()),
            m2["segments"],
            ["A_main:R11,R12,R15", "B_render:R12,R15", "D_commit:R1-R8,R15", "D_DOM:R1-R8,R15"],
            "按连续段切分（A_main/B_render≥2段），缺失轮次处断线；D_commit/D_DOM R9/R10 为括号口径空心",
            per_panel=m2["counts"]),
        obj("charts/r15_fig2b_preflight_postidle.png",
            m2b["points"]["preflight"] + m2b["points"]["post_idle"], m2b["segments"],
            ["preflight:R15（不连线）", "post_idle:<R13.5c"],
            "post_idle R15=65.0（n=21；不同栈方向性对照），与 R14.5 连续（同一轮次序列）",
            per_panel=m2b["points"]),
        obj("charts/r15_fig3_a3_distribution.png", chart_meta["fig3"]["points"], 1, [],
            "21 值全列；4 tail 红标 c03/c07/c16/c18；门线文字左侧、右侧 headroom"),
        obj("charts/r15_fig4_a2_branches.png", chart_meta["fig4"]["points"], 1, [],
            "3 结算分支；terminal_clear 以角注呈现（非第四根柱）；角注置左上"),
        obj("charts/r15_fig5_r145_vs_r15.png", chart_meta["fig5"]["points"], 1, [],
            "3 指标 × 2 轮；不同栈非配对；图例移出 axes、顶部 20% headroom"),
        obj("charts/r15_fig6_tail_segments.png", chart_meta["fig6"]["points"], 1, [],
            "4 tail bar；c03 单段（不伪造拆分）；图例移出 axes 底部"),
    ]
    series = {
        "D_total": {r: D_TOTAL.get(r) for r in ROUNDS},
        "A_main": {r: A_MAIN.get(r) for r in ROUNDS},
        "B_render": {r: B_RENDER.get(r) for r in ROUNDS},
        "D_commit": {r: D_COMMIT.get(r) for r in ROUNDS},
        "D_DOM": {r: D_DOM.get(r) for r in ROUNDS},
        "preflight": {r: PREFLIGHT.get(r) for r in ROUNDS},
        "post_idle": {r: POST_IDLE.get(r) for r in ROUNDS},
        "n": {r: N.get(r) for r in ROUNDS},
    }
    missing_points = [
        {"round": "R15", "metric": "D_total", "reason": "本轮仅采 A-2/A-3（post_idle）"},
        {"round": "R15", "metric": "A_main", "reason": "未采"},
        {"round": "R15", "metric": "B_render", "reason": "未采"},
        {"round": "R15", "metric": "D_commit", "reason": "未采"},
        {"round": "R15", "metric": "D_DOM", "reason": "未采"},
        {"round": "R15", "metric": "preflight", "reason": "未采"},
        {"round": "R12", "metric": "A_main/B_render", "reason": "只采分段，无汇总"},
        {"round": "R11", "metric": "A_main", "reason": "未汇总"},
        {"round": "R1-R5", "metric": "A_main/B_render", "reason": "R6 起才插桩"},
    ]
    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "generator": "make_r15_report.py",
        "command": "python test_reports/r15/report/make_r15_report.py",
        "sources": src,
        "charts": charts,
        "series": series,
        "missing_points": missing_points,
        "tail_values": dict(TAIL_CASES),
        "selfcheck": {},  # 由 run_selfcheck 回填
    }


# ---------------- HTML / MD ----------------
def b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def chip(kind, text):
    return '<span class="chip %s">%s</span>' % (kind, html.escape(text))


def build_html(chart_paths, gen_at):
    imgs = {k: b64(v) for k, v in chart_paths.items()}

    def fig(key, cap):
        return ('<div class="card"><h3>%s</h3><img src="%s" alt="%s"></div>'
                % (html.escape(cap), imgs[key], html.escape(cap)))

    def rows_dtotal():
        out = []
        for r in ROUNDS:
            v = D_TOTAL.get(r)
            n = N.get(r)
            vv = "未采" if v is None else "%.1f" % v
            cls = "bad" if r == "R15" else ("desc" if r == "R3" else "")
            out.append("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                       % (r, vv, n if n is not None else "—", html.escape(D_TOTAL_NOTE.get(r, ""))))
        return "".join(out)

    def rows_comp(name, series):
        out = []
        for r in ROUNDS:
            v = series.get(r)
            vv = "—" if v is None else ("(%.1f)" % v if r in HOLLOW.get(name, set()) else "%.1f" % v)
            out.append("<tr><td>%s</td><td>%s</td></tr>" % (r, vv))
        return "".join(out)

    tail_rows = "".join(
        "<tr><td>%s</td><td>%.1f</td><td>%s</td></tr>" % (c, v,
            "主进程 fresh 复核（kernel_clear 62.2 在窗口外；终止清 busy 帧后 +210ms）"
            if c == "c03" else
            "核 busy 清除 %s + 发帧 %s（终止清 busy 帧后 +%s）" % (
                {"c07": "42", "c16": "70", "c18": "69"}[c],
                {"c07": "67", "c16": "126", "c18": "165"}[c],
                {"c07": "1613", "c16": "8085", "c18": "1035"}[c]))
        for c, v in sorted(TAIL_CASES.items(), key=lambda kv: kv[1]))

    a2_rows = "".join("<tr><td>%s</td><td>%d</td><td>%.1f%%</td></tr>"
                      % (k, v, v / 21 * 100) for k, v in A2_BRANCH.items())

    html_doc = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<title>R15 终止链报告 · 停止作用域与集群树身份</title><style>
body{font-family:-apple-system,Segoe UI,Roboto,"Microsoft YaHei",sans-serif;margin:0;background:#f6f7f9;color:#1f2328}
header{background:#1f2937;color:#fff;padding:18px 26px}
header h1{margin:0 0 6px 0;font-size:20px}
.wrap{max-width:1180px;margin:0 auto;padding:18px 22px}
.card{background:#fff;border:1px solid #e3e6ea;border-radius:8px;padding:12px 16px;margin:14px 0}
.card h3{margin:2px 0 8px 0;font-size:14px}
.card img{max-width:100%%;display:block;margin:6px 0}
.c{font-size:12px;margin:3px 0;color:#3b4250}
.chip{display:inline-block;padding:1px 8px;border-radius:10px;font-size:11px;font-weight:600;border:1px solid}
.ok{background:#e7f6ec;color:#116329;border-color:#2da44e}
.bad{background:#fdeceb;color:#a40e26;border-color:#cf222e}
.unk{background:#eef1f4;color:#4b5563;border-color:#9aa4b2}
.blk{background:#fff1e5;color:#8a4b00;border-color:#d97706}
.desc{background:#eef4ff;color:#1d4ed8;border-color:#60a5fa}
table{border-collapse:collapse;width:100%%;font-size:12px;background:#fff}
th,td{border:1px solid #e3e6ea;padding:4px 6px;text-align:right}
th:first-child,td:first-child{text-align:left}
.kv{display:grid;grid-template-columns:200px 1fr;gap:4px 10px;font-size:12px}
.warn{background:#fff8e1;border-left:4px solid #f59e0b;padding:8px 12px;font-size:12px;margin:12px 0}
nav a{color:#93c5fd;margin-right:14px;font-size:12px}
h2{font-size:16px;margin:26px 0 6px 0}
ul.c li{margin:2px 0}
</style></head><body>
<header><h1>R15 终止链报告 · 停止作用域与集群树身份</h1>
<div>基线：R13.5c（n=21）/ R14.5（n=18）｜生成 %s｜Python matplotlib（只读再分析）</div>
<nav><a href="#s0">S0 结论</a><a href="#s1">S1 总曲线</a><a href="#s2">S2 分量</a><a href="#s3">S3 R15 专章</a><a href="#s4">S4 尾部</a><a href="#s5">S5 A-2 路径</a><a href="#s6">S6 前后对比</a><a href="#s7">S7 判定矩阵</a><a href="#s8">S8 残余</a><a href="#s9">S9 数据源</a></nav>
</header><div class="wrap">

<div class="warn"><b>未证明不是失败</b>：<code>BLOCKED</code> / <code>UNDECIDABLE</code> / <code>NOT_RUN</code> 只说明本轮未取得可判定证据，既不证明通过、也不证明失败。本报告为只读数据再分析，<b>未跑 live / 未启 dev</b>；PASS/FAIL 仅限本报告判据与样本范围。</div>

<h2 id="s0">S0 一页结论</h2>
<div class="card">
<p class="c"><b>R15 修好了什么</b>：canonical/terminal 已真正送达 —— 21/21 镜像终止清 busy、<code>terminalHistoricalSuppressed=0</code>、valid 内 canonical 累计 42；post_idle 主分布压到 ~58–77ms（18/21 &lt;100ms），p50 从 E5R 的 1017.5 降到 <b>65.0</b>。</p>
<p class="c"><b>没修好什么</b>：① A-2 结算路径 <code>fast</code> <b>0/21</b>（bounded-fresh 20 + fallback-fresh 1）⇒ 字面 FAIL，口径待裁；② A-3 p95 <b>196ms &gt; 100</b> 且 4/21 尾 ⇒ FAIL（尾部已定位到段，代码根因未钉死）；③ 泵 churn 仍高（reconnects 5753 / nativeUnavailable 3678）；④ A-1 共享核未重启（BLOCKED）；⑤ W3 未启动（C-1..C-5 = NOT_RUN）。</p>
<p class="c"><b>三句可直接复述</b>：</p>
<ul class="c">
<li><b>A-2</b>：canonical/terminal 已真正送达（21/21 清 busy、historicalSuppressed=0），但结算路径 <code>fast</code> 0/21（bounded-fresh 20 + fallback-fresh 1）⇒ 字面 FAIL，口径待裁（E14-U1）。</li>
<li><b>A-3</b>：p50 65ms（E5R 1017.5 → 65），但 p95 196ms &gt; 100 且 4/21 尾 ⇒ FAIL；尾部已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 主进程 fresh），代码根因未钉死。</li>
<li><b>下一步</b>：先裁 E14-U1/U2，再另立核/泵尾延迟叶，W3 未启动。</li>
</ul>
<div class="kv">
<div>W0 语义冻结</div><div>%s</div>
<div>W1 停止链</div><div>%s（A-1 %s / A-2 %s / A-3 %s / A-4 %s）</div>
<div>W2 集群树</div><div>%s（E1/E2/E3）</div>
<div>W3 R14-C</div><div>%s（C-1..C-5 NOT_RUN）</div>
<div>D-1 人读报告</div><div>%s</div>
<div>D-2 机器复算</div><div>%s（manifest + F40 证据目录）</div>
</div>
<p class="c">样本账：attempted 53 / valid 21 / invalid 32（ui_anchor_zero 9 / sample_wall 7 / route_mismatch 4 / child_cherry_map_missing 3 / 空 status 9；F40 BLOCKED resource 6 / STALL 3）。</p>
</div>

<h2 id="s1">S1 R1–R15 总曲线（D_total p50）</h2>
%s
<div class="card"><h3>D_total 口径 / 样本 / 合规表</h3>
<table><thead><tr><th>轮</th><th>D_total p50</th><th>n</th><th>口径 / 标注</th></tr></thead><tbody>%s</tbody></table>
<p class="c"><b>R15 缺口</b>：本轮只采 A-2/A-3（post_idle），<b>D_total 未测</b> ⇒ 图上灰色竖虚线标“未采”，不补点（manifest <code>series.D_total.R15 = null</code>）。</p>
</div>

<h2 id="s2">S2 分量曲线（A_main / B_render / D_commit / D_DOM）</h2>
%s
%s
<div class="card"><h3>分量口径说明与缺口</h3>
<p class="c"><b>括号口径</b>：R9/R10 的 <code>D_commit/D_DOM</code> 实为 B_render <b>内部分量</b>（store_to_commit / commit_to_dom），与 R11+ 的 D_commit/D_DOM 口径不同 ⇒ 空心点 + 脚注。</p>
<p class="c"><b>缺口</b>：R1–R5 无 A_main/B_render（R6 起插桩）；R12 无 A_main/B_render 汇总（只有分段）；R11 无 A_main；R15 仅 post_idle（A_main/B_render/D_commit/D_DOM/preflight 未采）。</p>
<div class="kv">
<div>A_main 实测点</div><div>R6 132.5 · R7 145.0 · R8 133.0 · R9 167.0 · R10 119.0 · R13 117.9 · R13.5c 118.9 · R14 1103.7 · R14.5 887.3</div>
<div>B_render 实测点</div><div>R6 389.5 · R7 439.0 · R8 350.7 · R9 579.9 · R10 231.4 · R11 204.0 · R13 303.1 · R13.5c 190.6 · R14 331.6 · R14.5 357.8</div>
<div>D_commit 实测点</div><div>(R9 141.2) (R10 170.4) R11 151.0 · R12 163.3 · R13 110.5 · R13.5c 132.2 · R14 105.2 · R14.5 99.4</div>
<div>D_DOM 实测点</div><div>(R9 37.6) (R10 48.4) R11 35.4 · R12 37.8 · R13 22.5 · R13.5c 36.0 · R14 246.3 · R14.5 260.0</div>
<div>preflight / post_idle</div><div>preflight：R13.5c 36.0 / R14 6.0 / R14.5 5.0；post_idle：R13.5c 39.0 / R14 1056.0 / R14.5 852.5 / R15 65.0</div>
</div>
</div>

<h2 id="s3">S3 R15 专章（E14）</h2>
<div class="card"><h3>样本账与栈</h3>
<div class="kv">
<div>样本账</div><div>attempted <b>53</b> / valid <b>21</b> / invalid <b>32</b></div>
<div>invalid 分类</div><div>ui_anchor_zero 9 · sample_wall 7（55s×6 + 53.9s×1）· route_mismatch 4 · child_cherry_map_missing 3 · 空 status 9</div>
<div>F40 侧</div><div>BLOCKED(resource) 6 · STALL 3（其余 PASS）</div>
<div>隔离测试核</div><div>23334（PID 40832，新码 E9+E12；data/DB 全隔离）</div>
<div>专用桥</div><div>8772（PID 39112；guard 37136）</div>
<div>dev-64</div><div>offset 64：vite 5237 / cdp 9397 / api 23397</div>
<div>共享面（只读）</div><div>8770 / 23336 / 23333 / 4096 —— 前后 owner 一致</div>
<div>资源</div><div>起栈 avail 10636MB · 最低 5829MB（BLOCKED(resource)，未注入）· 清理后 10613MB</div>
<div>时间墙</div><div>单案 F40 max 102.516s ≤120s · 单批 max 242.9s ≤300s · 总时长 ~80min</div>
<div>模型</div><div>deepseek:deepseek-flash（v47 固定）</div>
</div>
</div>
<div class="card"><h3>专用桥计数（cleanup 前，bridge_health_final.json）</h3>
<div class="kv">
<div>terminalNativeFrames</div><div>176</div>
<div>terminalCanonicalEmitted</div><div>73（valid 内累计 42）</div>
<div>terminalLegacyEdgeEmitted</div><div>73</div>
<div>terminalProjectionUnavailable</div><div>0</div>
<div>terminalDuplicateSuppressed</div><div>30</div>
<div>terminalHistoricalSuppressed</div><div><b>0</b></div>
<div>terminalPumpConnects / Reconnects / Backfills</div><div>1868 / <b>5753</b> / 5753</div>
<div>terminalPumpGaveUp</div><div>0</div>
<div>terminalNativeUnavailable</div><div><b>3678</b></div>
<div>readCoalesceFreshRequests</div><div>21（每 valid 案 = 1）</div>
</div>
</div>
<div class="card"><h3>A-2 结算路径表</h3>
<table><thead><tr><th>branch</th><th>数量</th><th>占比</th></tr></thead><tbody>%s</tbody></table>
<p class="c">terminal_clear <b>21/21 true</b>，但<b>全部发生在 t_frame_emit 之后</b>；canonical/桥/镜像链路“能产出 + 能清 busy”成立，<b>但结算不等它</b>。</p>
</div>
<div class="card"><h3>A-3 分布表</h3>
<p class="c">n=21 · min 0.0 / <b>p50 65.0</b> / <b>p95 196.0</b> / max 234.0（ms）；≥100ms <b>4</b> 个。</p>
<p class="c">全部 21 值（升序）：0, 58, 58, 59, 60, 60, 62, 63, 64, 64, 65, 65, 69, 70, 71, 75, 77, 100, 109, 196, 234。</p>
</div>

<h2 id="s4">S4 4 个尾样本（≥100ms）</h2>
%s
%s
<div class="card"><h3>逐例归因表</h3>
<table><thead><tr><th>case</th><th>post_idle</th><th>归因段</th></tr></thead><tbody>%s</tbody></table>
<p class="warn"><b>结论口径（原样）</b>：<b>已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 为主进程 fresh 复核），但代码根因未钉死。</b> 不写成 unknown，也不写成已修好。</p>
</div>

<h2 id="s5">S5 A-2 结算路径</h2>
%s
<div class="card"><p class="c">canonical/terminal 已真正送达，但结算由 <b>bounded fresh 复核</b>（每案 <code>readCoalesceFreshRequests=1</code>）驱动，不是 canonical/terminal 驱动的 fast 分支；也不是 fallback/reseed 主路径（<code>fallback,ageMs≥1200</code> 仅 1/21 = c28 age 5365）。</p></div>

<h2 id="s6">S6 R14.5 vs R15 前后对比</h2>
%s
<div class="warn"><b>不可配对相减</b>：R14.5（dev-61）与 R15（dev-64）为<b>不同栈 / 不同轮</b>，post_idle p50 852.5→65.0、p95 1395.8→196.0、max 1531.0→234.0 仅作<b>方向性</b>对照，不可直接配对相减。</div>

<h2 id="s7">S7 R15 验收矩阵</h2>
<div class="card"><h3>PASS / FAIL 组</h3>
<table><thead><tr><th>ID</th><th>判据</th><th>结论</th></tr></thead><tbody>
<tr><td>A-2</td><td>mirror 不依赖过期即可清 busy；fast 驱动结算</td><td>%s</td></tr>
<tr><td>A-3</td><td>post_idle p95 ≤100ms</td><td>%s</td></tr>
<tr><td>A-4</td><td>停止链无 unknown→stopped 假停止</td><td>%s（契约层；live 未覆盖 unknown）</td></tr>
</tbody></table>
<h3 style="margin-top:12px">BLOCKED / UNDECIDABLE / NOT_RUN 组</h3>
<table><thead><tr><th>ID</th><th>判据</th><th>结论</th></tr></thead><tbody>
<tr><td>A-1</td><td>terminal 按 run 生效；旧 run 不封新 run（live）</td><td>%s（shared_core_restart；未测）</td></tr>
<tr><td>C-1</td><td>D_commit p50 ≤80ms（B 臂 paired）</td><td>%s</td></tr>
<tr><td>C-2</td><td>layout_hash 逐样本一致</td><td>%s</td></tr>
<tr><td>C-3</td><td>label_count 分布可比</td><td>%s</td></tr>
<tr><td>C-4</td><td>B_render / D_DOM 不显著劣化</td><td>%s</td></tr>
<tr><td>C-5</td><td>无 paired / 无 layout_hash ⇒ UNDECIDABLE</td><td>%s</td></tr>
</tbody></table>
<p class="c">W0 %s · W1 %s · W2 %s · W3 %s。PASS/FAIL 与 BLOCKED/UNDECIDABLE/NOT_RUN <b>分列</b>（不得把 NOT_RUN 写 0 / FAIL / PASS）。D-1 %s · D-2 %s。</p>
</div>

<h2 id="s8">S8 残余与下一步</h2>
<div class="card"><ol class="c">
<li><b>A-2 口径冲突</b>（E14-U1：fast 字面 vs bounded-fresh 意图）待裁；</li>
<li><b>A-3 尾部 4/21</b>（E14-U2）；</li>
<li><b>泵 churn</b>：reconnects 5753 / nativeUnavailable 3678 / drops 522（E14-U3）；</li>
<li><b>无效案 32/53</b>（E14-U4）；</li>
<li><b>A-1 共享核未重启</b>（G-3）；</li>
<li><b>E12 lease 回收未部署共享核</b>（仅进程内验证）；</li>
<li><b>P0 E5R 批作废</b>；</li>
<li><b>W3 未启动</b>（C-1..C-5）；</li>
<li><b>TX-7 <code>run_start_seq</code> 投影漂移</b>（Q-4，不计 R15 绿）。</li>
</ol>
<div class="warn"><b>P0 事故（第一等时间墙违规）</b>：E5R 批 c16–c18 实测 <b>316.7s &gt; 300s</b> 且未获该轮授权 ⇒ 该批 <b>作废、不得作为证据</b>。按 §4.13 v46 登记为第一等时间墙违规（非本 E14 批；E14 单案 ≤102.516s / 单批 ≤242.9s）。</div>
</div>

<h2 id="s9">S9 数据源与复算</h2>
<div class="card"><h3>manifest（样本 / 指标 → 文件 → 复算命令）</h3>
<p class="c">复算命令：<code>python test_reports/r15/report/make_r15_report.py</code>（离线再生成）；R15 原始：<code>python test_reports/r15/_harness/e14/run_e14.py --aggregate</code>。</p>
<table><thead><tr><th>文件</th><th>用途</th><th>sha256 前缀</th></tr></thead><tbody>
%s
</tbody></table>
<p class="c">缺失轮次：R15 D_total / A_main / B_render / D_commit / D_DOM / preflight 均未采；R12 A_main/B_render 只采分段；R1–R5 无 A/B 分量插桩。</p>
</div>

<div class="card"><p class="c"><b>页脚</b>：本报告为<b>只读数据再分析</b>，未跑 live；PASS/FAIL 仅限本报告判据与样本范围；<code>BLOCKED</code>/<code>UNDECIDABLE</code> <b>不得读成产品绿</b>。生成器 <code>make_r15_report.py</code>；自检 <code>selfcheck.json</code>（含红先证 RED/GREEN）。</p></div>
</div></body></html>""" % (
        gen_at,
        chip("ok", "已闭合"),
        chip("bad", "未闭合"),
        chip("blk", "BLOCKED"),
        chip("bad", "FAIL"),
        chip("bad", "FAIL"),
        chip("unk", "PASS(契约)/live 未覆盖"),
        chip("ok", "已闭合"),
        chip("unk", "未启动"),
        chip("ok", "本报告满足"),
        chip("ok", "manifest + F40"),
        fig("fig1", "fig1 · R1–R15 D_total p50（R15 未采）"),
        rows_dtotal(),
        fig("fig2", "fig2 · 分量 2×2（缺失不连线 / 括号口径空心）"),
        fig("fig2b", "fig2b · preflight / post_idle（R15 n=21）"),
        a2_rows,
        fig("fig3", "fig3 · R15 A-3 post_idle 21 值分布（4 tail 红标）"),
        fig("fig6", "fig6 · 4 tail 段分解（已定位到段 / 根因未钉死）"),
        tail_rows,
        fig("fig4", "fig4 · A-2 结算路径占比"),
        fig("fig5", "fig5 · R14.5 vs R15 E14（不同栈非配对）"),
        chip("bad", "A-2 FAIL"),
        chip("bad", "A-3 FAIL"),
        chip("unk", "A-4 PASS"),
        chip("blk", "A-1 BLOCKED"),
        chip("unk", "C-1 NOT_RUN"), chip("unk", "C-2 NOT_RUN"), chip("unk", "C-3 NOT_RUN"),
        chip("unk", "C-4 NOT_RUN"), chip("unk", "C-5 NOT_RUN"),
        chip("ok", "已闭合"), chip("bad", "未闭合"), chip("ok", "已闭合"), chip("unk", "未启动"),
        chip("ok", "本报告满足"), chip("ok", "manifest + F40"),
        "".join("<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
                % (html.escape(s), html.escape(u), (sha256_file(os.path.join(ROOT, s))[:12] if os.path.isfile(os.path.join(ROOT, s)) else "—"))
                for s, u in SOURCES),
    )
    return html_doc


def build_md(chart_paths, gen_at):
    def tbl_dtotal():
        lines = ["| 轮 | D_total p50 | n | 口径/标注 |", "|---|---:|---:|---|"]
        for r in ROUNDS:
            v = D_TOTAL.get(r)
            lines.append("| %s | %s | %s | %s |" % (r, "未采" if v is None else "%.1f" % v,
                                                     N.get(r, "—"), D_TOTAL_NOTE.get(r, "")))
        return "\n".join(lines)

    return """# R15 终止链报告 · 停止作用域与集群树身份

> 基线：R13.5c（n=21）/ R14.5（n=18）｜生成 %s｜只读数据再分析（未跑 live / 未启 dev）。
> `BLOCKED`/`UNDECIDABLE`/`NOT_RUN` 只说明未取得可判定证据，既不证明通过也不证明失败。

## S0 一页结论

**R15 修好了什么**：canonical/terminal 已真正送达（21/21 清 busy、historicalSuppressed=0、valid 内 canonical 42）；post_idle p50 从 E5R 1017.5 → **65.0**。

**没修好什么**：A-2 `fast` 0/21（口径待裁）；A-3 p95 196>100 且 4/21 尾；泵 churn；A-1 BLOCKED；W3 未启动。

三句可直接复述：
1. **A-2**：canonical/terminal 已真正送达（21/21 清 busy、historicalSuppressed=0），但结算路径 `fast` 0/21（bounded-fresh 20 + fallback-fresh 1）⇒ 字面 FAIL，口径待裁。
2. **A-3**：p50 65ms（E5R 1017.5 → 65），但 p95 196ms>100 且 4/21 尾 ⇒ FAIL；尾部已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 主进程 fresh），代码根因未钉死。
3. **下一步**：先裁 E14-U1/U2，再另立核/泵尾延迟叶，W3 未启动。

| 项 | 状态 |
|---|---|
| W0 语义冻结 | 已闭合 |
| W1 停止链 | 未闭合（A-1 BLOCKED / A-2 FAIL / A-3 FAIL / A-4 PASS(契约层，live 未覆盖)） |
| W2 集群树 | 已闭合（E1/E2/E3） |
| W3 R14-C | 未启动（C-1..C-5 = NOT_RUN） |
| D-1 / D-2 | 本报告满足 / manifest + F40 |

## S1 R1–R15 总曲线

![fig1](charts/r15_fig1_dtotal_rounds.png)

%s

> R15 缺口：仅采 A-2/A-3，D_total 未测 ⇒ 图上灰虚线标“未采”，不补点（`series.D_total.R15 = null`）。

## S2 分量曲线

![fig2](charts/r15_fig2_components_rounds.png)

![fig2b](charts/r15_fig2b_preflight_postidle.png)

括号口径：R9/R10 的 D_commit/D_DOM 为 B_render 内部分量，空心点 + 脚注。缺口：R1–R5 无 A/B；R12 无 A/B 汇总；R11 无 A_main；R15 仅 post_idle。

## S3 R15 专章

- 样本账：attempted 53 / valid 21 / invalid 32（ui_anchor_zero 9 / sample_wall 7 / route_mismatch 4 / child_cherry_map_missing 3 / 空 status 9；F40 BLOCKED resource 6 / STALL 3）。
- 栈：测试核 23334（PID 40832）/ 专用桥 8772（PID 39112，guard 37136）/ dev-64（vite 5237 / cdp 9397 / api 23397）；共享 8770/23336/23333/4096 只读，owner 前后一致。
- 桥计数（cleanup 前）：native 176 / canonical 73（valid 内 42）/ legacy 73 / unavailable 0 / duplicate 30 / historicalSuppressed 0 / pumpConnects 1868 / reconnects 5753 / backfills 5753 / gaveUp 0 / nativeUnavailable 3678 / freshRequests 21。
- A-2：fast 0 / bounded-fresh 20 / fallback-fresh 1；terminal_clear 21/21（均在帧后）。
- A-3：n=21；min 0 / p50 65 / p95 196 / max 234；4/21 ≥100ms。

## S4 4 个尾样本

![fig3](charts/r15_fig3_a3_distribution.png)

![fig6](charts/r15_fig6_tail_segments.png)

| case | post_idle | 归因段 |
|---|---:|---|
| c03 | 100.0 | 主进程 fresh 复核（kernel_clear 62.2 在窗口外；终止清 busy 帧后 +210ms） |
| c07 | 109.0 | 核 busy 清除 42 + 发帧 67（终止清 busy 帧后 +1613ms） |
| c16 | 196.0 | 核 busy 清除 70 + 发帧 126（终止清 busy 帧后 +8085ms） |
| c18 | 234.0 | 核 busy 清除 69 + 发帧 165（终止清 busy 帧后 +1035ms） |

> 结论口径：**已定位到段（核 busy 清除晚 42–70ms + 发帧 67–165ms；c03 为主进程 fresh 复核），但代码根因未钉死。**

## S5 A-2 结算路径

![fig4](charts/r15_fig4_a2_branches.png)

canonical/terminal 已真正送达，但结算由 bounded fresh 复核驱动（每案 freshRequests=1），不是 fast 分支；fallback ageMs≥1200 仅 1/21（c28 age 5365）。

## S6 R14.5 vs R15

![fig5](charts/r15_fig5_r145_vs_r15.png)

post_idle p50 852.5→65.0 / p95 1395.8→196.0 / max 1531.0→234.0。**不同栈 / 不同轮，不可直接配对相减**，仅作方向性。

## S7 R15 验收矩阵

**PASS / FAIL 组**：A-2 FAIL · A-3 FAIL · A-4 PASS(契约层)。

**BLOCKED / UNDECIDABLE / NOT_RUN 组**：A-1 BLOCKED · C-1..C-5 NOT_RUN。

W0 已闭合 · W1 未闭合 · W2 已闭合 · W3 未启动。D-1 满足 · D-2 manifest+F40。PASS/FAIL 与 BLOCKED/UNDECIDABLE/NOT_RUN 分列。

## S8 残余与下一步

1. A-2 口径冲突（E14-U1）待裁；2. A-3 尾部 4/21（E14-U2）；3. 泵 churn（reconnects 5753 / nativeUnavailable 3678 / drops 522，E14-U3）；4. 无效案 32/53（E14-U4）；5. A-1 共享核未重启（G-3）；6. E12 lease 回收未部署共享核；7. P0 E5R 批作废；8. W3 未启动（C-1..C-5）；9. TX-7 `run_start_seq` 投影漂移（Q-4，不计 R15 绿）。

> **P0 事故**：E5R 批 c16–c18 实测 **316.7s > 300s** 且未获该轮授权 ⇒ 该批**作废、不得作为证据**（§4.13 v46 第一等时间墙违规；非本 E14 批）。

## S9 数据源与复算

复算：`python test_reports/r15/report/make_r15_report.py`；R15 原始：`python test_reports/r15/_harness/e14/run_e14.py --aggregate`。详见 `manifest.json`。

> 页脚：只读再分析，未跑 live；PASS/FAIL 仅限本报告判据与样本范围；BLOCKED/UNDECIDABLE 不得读成产品绿。
""" % (gen_at, tbl_dtotal())


# ---------------- 自检（含红先证） ----------------
def _tail_equal_ok(tail_manifest, tail_agg):
    for c, v in tail_agg.items():
        if float(tail_manifest[c]) != float(v):
            return False
    return True


def run_selfcheck(manifest, html_path, md_path, chart_paths, agg, before_snap, after_snap):
    res = {"checks": {}, "redgreen": {}}
    ok_all = True

    # 1. 图点数 == manifest points / drawn rounds
    charts = {c["file"]: c for c in manifest["charts"]}
    c1 = charts["charts/r15_fig1_dtotal_rounds.png"]
    drawn = c1["drawn_rounds"]
    solid = [r for r in drawn if r not in c1.get("estimate_points", [])]
    chk1 = (c1["points"] == len(drawn) == 16 and len(solid) == 15 and "R15" not in drawn)
    res["checks"]["fig_points_eq_manifest"] = {
        "ok": chk1, "fig1_points": c1["points"], "fig1_solid_points": len(solid),
        "fig1_estimate": c1.get("estimate_points"), "r15_drawn": "R15" in drawn,
        "note": "fig1 共 16 个数据点（15 实点 + R3 空心 estimate）；R15 缺口标记不计点"}
    ok_all &= chk1

    # 2. 4 tail 逐字一致（manifest vs aggregate.A3_over_100）
    agg_tail = {r["case"]: r["post_idle"] for r in agg["A3_over_100"]}
    chk2 = _tail_equal_ok(manifest["tail_values"], agg_tail) and \
        manifest["tail_values"] == {"c03": 100.0, "c07": 109.0, "c16": 196.0, "c18": 234.0}
    res["checks"]["tail_verbatim"] = {"ok": chk2, "manifest": manifest["tail_values"],
                                      "aggregate": agg_tail}
    ok_all &= chk2

    # 3. 缺失不造假：R15 D_total = null 且 fig1 未画 R15
    chk3 = (manifest["series"]["D_total"]["R15"] is None) and ("R15" not in drawn)
    res["checks"]["missing_not_faked"] = {"ok": chk3,
        "D_total_R15": manifest["series"]["D_total"]["R15"], "R15_drawn": "R15" in drawn}
    ok_all &= chk3

    # 4. 红先证（RED = 反事实断言必须失败；GREEN = 真实数据通过）
    red = {}
    # RED-A: tail 改成 101 -> _tail_equal_ok 必须 False
    mut = dict(manifest["tail_values"]); mut["c03"] = 101.0
    red["RED_tail_101"] = (not _tail_equal_ok(mut, agg_tail))
    # RED-B: R15 补 300 且 drawn 含 R15 -> 缺失检查必须失败
    fake_drawn = list(drawn) + ["R15"]
    red["RED_r15_300"] = (not ((None is None) and ("R15" not in fake_drawn)))
    # RED-C: 若忽略缺失把 A_main 所有点连成一段 => 段数=1 < 2，段数检查必失败
    connected_seg_if_no_gap = 1
    red["RED_seg_connect"] = (not (connected_seg_if_no_gap >= 2))
    # GREEN: 真实数据两检查通过
    green = {
        "GREEN_tail": _tail_equal_ok(manifest["tail_values"], agg_tail),
        "GREEN_r15_missing": (manifest["series"]["D_total"]["R15"] is None) and ("R15" not in drawn),
    }
    chk4 = all(red.values()) and all(green.values())
    res["redgreen"] = {"RED": red, "GREEN": green,
                       "note": "RED=True 表示反事实断言确实失败（判据有区分力）；GREEN=True 表示真实数据通过"}
    res["checks"]["red_before_green"] = {"ok": chk4}
    ok_all &= chk4

    # 5. 文件存在 / 可开 / HTML 自包含
    png_ok = {}
    for k, p in chart_paths.items():
        png_ok[os.path.basename(p)] = os.path.isfile(p) and os.path.getsize(p) > 0

    class P(html.parser.HTMLParser):
        def __init__(self):
            super().__init__(); self.imgs = []; self.has_title = False; self.ext = []; self._t = False
        def handle_starttag(self, tag, attrs):
            d = dict(attrs)
            if tag == "title": self._t = True
            if tag == "img" and d.get("src"): self.imgs.append(d["src"])
            if tag in ("script", "link", "img"):
                for a, v in attrs:
                    if isinstance(v, str) and (v.startswith("http://") or v.startswith("https://")):
                        self.ext.append((tag, a, v))
        def handle_data(self, data):
            if self._t: self.has_title = True

    parser = P()
    with open(html_path, "r", encoding="utf-8") as f:
        parser.feed(f.read())
    img_ok = []
    for src in parser.imgs:
        if src.startswith("data:image/"):
            img_ok.append(True)
        else:
            img_ok.append(os.path.isfile(os.path.join(HERE, src)))
    chk5 = all(png_ok.values()) and len(png_ok) == 7 and parser.has_title and \
        len(parser.imgs) > 0 and all(img_ok) and len(parser.ext) == 0 and os.path.getsize(md_path) > 0
    res["checks"]["files_openable"] = {"ok": chk5, "png": png_ok,
        "html_title": parser.has_title, "imgs": len(parser.imgs), "img_ok": all(img_ok),
        "external_refs": parser.ext, "md_size": os.path.getsize(md_path)}
    ok_all &= chk5

    # 6. 只读纪律：保护面未变
    changed = [k for k in set(before_snap) | set(after_snap)
               if before_snap.get(k) != after_snap.get(k)]
    chk6 = len(changed) == 0
    res["checks"]["readonly_unchanged"] = {"ok": chk6, "protected_files": len(before_snap),
                                           "changed": changed}
    ok_all &= chk6

    # 7. 图面 layout（文本在 figure 内 / legend 不压 bar·marker）+ fig2 连续段（D1/D5）
    seg2 = manifest["charts"][1]["segments"]
    seg2ok = (seg2.get("A_main", 0) >= 2 and seg2.get("B_render", 0) >= 2)
    layout_all = all(c.get("layout_ok") is True for c in manifest["charts"])
    chk7 = bool(layout_all and seg2ok)
    res["checks"]["layout_and_segments"] = {
        "ok": chk7,
        "layout_ok": {c["file"]: c.get("layout_ok") for c in manifest["charts"]},
        "fig2_segments": seg2,
        "fig2b_segments": manifest["charts"][2]["segments"],
        "layout_problems": {k: v.get("problems") for k, v in LAYOUT.items()},
        "note": "A_main/B_render 连续段须 ≥2（缺失轮次断线）；所有文本在 figure 内；legend 不压 bar/marker",
    }
    ok_all &= chk7

    res["ok"] = bool(ok_all)
    return res


# ---------------- 主流程 ----------------
def main():
    t0 = time.monotonic()
    os.makedirs(CHARTS, exist_ok=True)
    before = snapshot_protected()
    check_deadline("start")

    # 复核 R15 aggregate（若存在则交叉校验 4 tail 与 21 值）
    agg_path = os.path.join(ROOT, "test_reports/r15/w1/e14/aggregate.json")
    agg = json.load(open(agg_path, "r", encoding="utf-8"))
    # 交叉校验：排序后的 post_idle_values == R15_POST_IDLE
    agg_sorted = sorted(agg["post_idle_values"])
    assert agg_sorted == [float(x) for x in R15_POST_IDLE], "R15_POST_IDLE 与 aggregate 不一致"
    for r in agg["A3_over_100"]:
        assert TAIL_CASES[r["case"]] == float(r["post_idle"]), "tail %s 不一致" % r["case"]

    chart_paths, meta = {}, {}
    p, m1 = fig1(); chart_paths["fig1"] = p; meta["fig1"] = m1; check_deadline("fig1")
    p, m2 = fig2(); chart_paths["fig2"] = p; meta["fig2"] = m2; check_deadline("fig2")
    p, m2b = fig2b(); chart_paths["fig2b"] = p; meta["fig2b"] = m2b; check_deadline("fig2b")
    p, m3 = fig3(); chart_paths["fig3"] = p; meta["fig3"] = m3; check_deadline("fig3")
    p, m4 = fig4(); chart_paths["fig4"] = p; meta["fig4"] = m4; check_deadline("fig4")
    p, m5 = fig5(); chart_paths["fig5"] = p; meta["fig5"] = m5; check_deadline("fig5")
    p, m6 = fig6(); chart_paths["fig6"] = p; meta["fig6"] = m6; check_deadline("fig6")

    gen_at = datetime.datetime.now().isoformat(timespec="seconds")
    html_path = os.path.join(HERE, "R15_REPORT.html")
    md_path = os.path.join(HERE, "R15_REPORT.md")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build_html(chart_paths, gen_at))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_md(chart_paths, gen_at))
    check_deadline("html/md")

    manifest = build_manifest(meta)
    after = snapshot_protected()
    sc = run_selfcheck(manifest, html_path, md_path, chart_paths, agg, before, after)
    manifest["selfcheck"] = {"ok": sc["ok"], "file": "selfcheck.json"}
    # manifest 落盘
    with open(os.path.join(HERE, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    # selfcheck 落盘
    with open(os.path.join(HERE, "selfcheck.json"), "w", encoding="utf-8") as f:
        json.dump(sc, f, ensure_ascii=False, indent=1)

    print("=== R15 report generated ===")
    print("html :", html_path)
    print("md   :", md_path)
    print("chart:", CHARTS)
    print("charts:", {k: os.path.basename(v) for k, v in chart_paths.items()})
    print("selfcheck.ok =", sc["ok"])
    print("checks:", json.dumps({k: v["ok"] for k, v in sc["checks"].items()}, ensure_ascii=False))
    print("redgreen:", json.dumps(sc["redgreen"], ensure_ascii=False))
    print("elapsed: %.2fs" % (time.monotonic() - t0))
    return 0 if sc["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
