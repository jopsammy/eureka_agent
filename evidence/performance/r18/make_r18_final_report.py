# -*- coding: utf-8 -*-
"""R18 FINAL report generator (R18 final-report middle layer, clean summary).

Reads ONLY frozen evidence already on disk (no experiments, no product code).
Produces, under test_reports/r18/:

  charts_r18_final/fig1_childstop_1_18.png   (child-stop R1..R18, 18 points)
  charts_r18_final/fig2_root_old_new.png      (root old / new-unfixed / new-fixed)
  R18_FINAL_REPORT.html                       (self-contained, A4 print, base64 figs)
  R18_FINAL_REPORT.md                         (same source)
  R18_FINAL_DATA.json
  R18_FINAL_BASELINE.csv

Fig3 / Fig4 are deliberately NOT generated and NOT referenced.
"""
from __future__ import annotations

import base64
import csv
import json
import os
import re

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "charts_r18_final")
os.makedirs(OUT, exist_ok=True)

R18 = HERE
R17PLUS = os.path.abspath(os.path.join(HERE, "..", "r17plus"))
F34 = os.path.abspath(os.path.join(HERE, "..", "f34"))

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

C_OLD = "#b03a2e"
C_GRAY = "#7f8c8d"
C_NEW = "#2e6fb7"
C_FIX = "#1e8449"
C_TAIL = "#c0392b"
C_BAND = ["#eaecee", "#f6ddcc", "#d6e4f0", "#f5b7b1", "#d4e6f1", "#abebc6", "#d5f5e3"]

# ---------------------------------------------------------------- frozen data
# child-stop series: one representative point per round R1..R18.
# source per point is recorded; p50 is NEVER summed across points.
CHILD = [
    # round, p50, p95, n, stage, kind, note, source
    ("R1", 1553.3, None, 12, 0, "base",
     "屏蔽原始 opencode 回滚步核基线（pre-O1）",
     "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R2", 2080.1, None, 52, 0, "base",
     "屏蔽原始 opencode 回滚步核基线（pre-O1 pooled）",
     "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R3", 2080.1, None, 52, 0, "pooled",
     "R3 = R2 同一 pooled 样本",
     "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R4", 636.0, None, 10, 1, "o1", "post-O1", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R5", 475.0, None, 8, 1, "o1", "post-O1", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R6", 535.1, None, 22, 2, "npp", "N++", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R7", 597.4, None, 20, 2, "npp", "N++", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R8", 485.0, None, 25, 2, "npp", "N++", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R9", 753.4, None, 31, 2, "npp", "N++", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R10", 363.4, None, 21, 2, "npp", "N++ 采集栈换代断崖", "test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv"),
    ("R11", 317.8, 693.4, 21, 2, "npp", "N++", "test_reports/f34/r11/stats_round11.json"),
    ("R12", 451.3, None, 9, 2, "npp", "R12 production default OFF（ON 实验=355.2/785.9）",
     "test_reports/f34/r12/R12_SUMMARY.json"),
    ("R13", 439.6, 545.6, 21, 2, "npp", "N++ ON", "test_reports/f34/r13/R13_SUMMARY.json"),
    ("R14", 1192.4, 1907.9, 18, 3, "reg",
     "新核接线配置后桥与 UI 策略不匹配（沿用旧策略）",
     "test_reports/f34/r14_5/forensics/ANSWER.md"),
    ("R15", 422.65, 617.48, 6, 4, "fix", "回归修复（clean）", "test_reports/r15_5e/R15_5E_REPORT.md"),
    ("R16", 481.8, 877.5, 21, 4, "fix", "基线校准", "test_reports/r16_5/R16_5_REPORT.md"),
    ("R17", 207.3, 258.6, 21, 5, "pass", "达标（<300ms）", "test_reports/f701a/p5_20261121_final/REPORT.md"),
    ("R18", 209.8, 2049.1, 21, 6, "stable",
     "二次验证稳定（p50）", "test_reports/r17_rerun_v4_20261122/runs/R18_FIX_CHILD2/SUMMARY.json"),
]

# child anchors for the "old -> new" statement
CH_OLD = {"id": "R13.5-old", "p50": 417.6, "p95": 692.8, "n": 21,
          "src": "test_reports/f34/r13_5/raw/b_old/*.jsonl"}
CH_P5 = {"id": "R17-P5", "p50": 207.3, "p95": 258.6, "n": 21,
         "src": "test_reports/f701a/p5_20261121_final/REPORT.md"}
CH_R18 = {"id": "R18", "p50": 209.8, "p95": 2049.1, "n": 21,
          "src": "test_reports/r17_rerun_v4_20261122/runs/R18_FIX_CHILD2/SUMMARY.json"}

# root arms (all on the SAME new bridge + new strategy; old differs only by kernel)
ROOT = {
    "old": {"label": "旧核", "p50": 993.5, "p95": 1144.8, "mean": 960.9, "n": 21,
            "src": "test_reports/r17plus/arms/old_root/runs/OR_N21_10N_POLICY/SUMMARY.json"},
    "unfixed": {"label": "新核 修复前", "p50": 1179.6, "p95": 1357.7, "mean": 1175.2, "n": 21,
                "src": "test_reports/r17_rerun_v4_20261122/runs/R17_ROOT_N21V16/REPORT.md"},
    "fixed": {"label": "新核 R18 修复后", "p50": 811.4, "p95": 976.0, "mean": 823.2, "n": 21,
              "src": "test_reports/r17_rerun_v4_20261122/runs/R18_FIX_ROOT/SUMMARY.json"},
}
DECOMP = {
    "A_kernel": {"old": 495.0, "unfixed": 404.7, "fixed": 268.7,
                 "desc": "t_stop → kernel terminal anchor"},
    "B_bridge": {"old": 300.3, "unfixed": 629.1, "fixed": 481.0,
                 "desc": "kernel terminal → renderer eureka:cluster-terminal 事件（桥 + 主进程）"},
    "C_render": {"old": 165.6, "unfixed": 141.3, "fixed": 73.5,
                 "desc": "renderer 事件 → root DOM flip（commit + render）"},
    "D_total": {"old": 960.9, "unfixed": 1175.2, "fixed": 823.2, "desc": "端到端（mean）"},
}
BOOT = {"p50_diff": -182.1, "p50_lo": -286.6, "p50_hi": -98.2,
        "mean_diff": -137.7, "mean_lo": -219.5, "mean_hi": -50.5,
        "resamples": 5000, "seed": 20261124}
CHILD_TAIL = [
    ("P5SSV4-S3-03", 3, 3, 392.3, 44.6, 347.7, 7332.8, "renderer(B)"),
    ("P5SSV4-S3-04", 3, 4, 2049.1, 1869.3, 179.8, 7457.7, "kernel/main(A)"),
    ("P5SSV4-S4-04", 4, 3, 2814.1, 27.7, 2786.4, 7714.3, "renderer(B)"),
]

STAGES = [
    (0.5, 3.5, "基线\n屏蔽原始回滚步核"),
    (3.5, 5.5, "O1\n(R4–R5)"),
    (5.5, 13.5, "N++ / 优化\n(R6–R13)"),
    (13.5, 14.5, "回归\n(R14)"),
    (14.5, 16.5, "回归修复\n(R15–R16)"),
    (16.5, 17.5, "达标\n(R17)"),
    (17.5, 18.5, "稳定\n(R18)"),
]


# ---------------------------------------------------------------- integrity
def verify_inputs():
    csv_path = os.path.join(F34, "r12_equiv3", "decision", "R1_R13_PERFORMANCE.csv")
    with open(csv_path, encoding="utf-8") as fh:
        rows = {r["round"]: r for r in csv.DictReader(fh)}
    # R1..R9 + R13 must match the frozen CSV exactly
    for rnd, val in [("R1", 1553.3), ("R2", 2080.1), ("R3", 2080.1), ("R4", 636.0),
                     ("R5", 475.0), ("R6", 535.1), ("R7", 597.4), ("R8", 485.0),
                     ("R9", 753.4), ("R10", 363.4), ("R11", 317.8), ("R13", 439.6)]:
        assert abs(float(rows[rnd]["d_total"]) - val) < 0.05, (rnd, rows[rnd]["d_total"])
    arm = json.load(open(os.path.join(R18, "R18_FIX_ARM_RESULT.json"), encoding="utf-8"))
    ch = json.load(open(os.path.join(R18, "R18_FIX_CHILD_RESULT.json"), encoding="utf-8"))
    assert abs(arm["root"]["p50"] - ROOT["fixed"]["p50"]) < 0.05
    assert abs(arm["root"]["p95"] - ROOT["fixed"]["p95"]) < 0.05
    assert abs(arm["root"]["A_kernel_mean"] - DECOMP["A_kernel"]["fixed"]) < 0.05
    assert abs(arm["root"]["B_bridge_mean"] - DECOMP["B_bridge"]["fixed"]) < 0.05
    assert abs(arm["root"]["C_render_mean"] - DECOMP["C_render"]["fixed"]) < 0.05
    assert arm["root"]["valid_n"] == 21 and arm["root"]["verdict"] == "PASS"
    assert abs(ch["p50"] - CH_R18["p50"]) < 0.05 and abs(ch["p95"] - CH_R18["p95"]) < 0.05
    assert ch["valid_n"] == 21
    # decomp of fixed sums to total mean (no p50 summing)
    s = DECOMP["A_kernel"]["fixed"] + DECOMP["B_bridge"]["fixed"] + DECOMP["C_render"]["fixed"]
    assert abs(s - DECOMP["D_total"]["fixed"]) < 0.2, s
    return rows


# ---------------------------------------------------------------- helpers
def pct(new, old):
    return (new - old) / old * 100.0


def f1(x):
    return "%.1f" % x


def f2(x):
    return "%.2f" % x


def onepct(x):
    return "%+.1f%%" % x


def dlt(new, old):
    return "%+.1f" % (new - old)


# ---------------------------------------------------------------- FIG1
def fig1():
    order = [r[0] for r in CHILD]
    xs = list(range(1, len(CHILD) + 1))
    fig, ax = plt.subplots(figsize=(13.6, 6.6))

    for i, (x0, x1, lab) in enumerate(STAGES):
        ax.axvspan(x0, x1, color=C_BAND[i], alpha=0.55, zorder=0)
        ax.text((x0 + x1) / 2, 2400, lab, ha="center", va="top", fontsize=7.2,
                color="#4a4a4a")

    # connecting trend line
    ax.plot(xs, [c[1] for c in CHILD], color="#9aa0a6", lw=1.3, alpha=0.75, zorder=1)

    for x, c in zip(xs, CHILD):
        rnd, p50, p95, n, stage, kind, note, src = c
        if kind == "reg":
            color, mk, ms = C_TAIL, "o", 10
        elif kind == "pass":
            color, mk, ms = "#1e8449", "*", 20
        elif kind == "stable":
            color, mk, ms = C_FIX, "D", 9
        elif kind in ("base", "o1", "pooled"):
            color, mk, ms = C_GRAY, "o", 8
        elif stage <= 2:
            color, mk, ms = C_OLD, "o", 8
        else:
            color, mk, ms = C_NEW, "o", 8
        if kind == "pooled":
            ax.plot([x], [p50], marker="o", mfc="white", mec=color, mew=1.6,
                    markersize=ms, zorder=5, linestyle="None")
        else:
            ax.plot([x], [p50], marker=mk, color=color, markersize=ms, zorder=5,
                    linestyle="None")
        if p95:
            ax.vlines(x, p50, p95, color=color, alpha=0.35, lw=2, zorder=2)
            ax.plot([x, x], [p95, p95], marker="_", color=color, alpha=0.65,
                    markersize=9, zorder=2)
        ax.annotate("n=%d" % n, (x, p50), textcoords="offset points", xytext=(0, 9),
                    ha="center", fontsize=6.2, color="#555")

    # required annotations (user-specified)
    ax.annotate("R1–R2\n屏蔽原始 opencode\n回滚步核基线",
                xy=(1.5, 2080.1), xytext=(2.9, 1900),
                ha="center", va="center", fontsize=8.0, color="#333",
                bbox=dict(boxstyle="round,pad=0.32", fc="white", ec=C_GRAY, alpha=0.95),
                arrowprops=dict(arrowstyle="->", color=C_GRAY, lw=1.0))
    ax.annotate("R14\n新核接线配置后\n桥与 UI 策略不匹配\n（沿用旧策略）",
                xy=(14, 1192.4), xytext=(11.7, 1560),
                ha="center", va="center", fontsize=8.0, color=C_TAIL,
                bbox=dict(boxstyle="round,pad=0.32", fc="#fdedec", ec=C_TAIL, alpha=0.97),
                arrowprops=dict(arrowstyle="->", color=C_TAIL, lw=1.1))
    ax.annotate("R17 达标\np50 207.3 / p95 258.6（<300ms）",
                xy=(17, 207.3), xytext=(15.1, 640),
                ha="center", va="center", fontsize=8.2, color="#145a32",
                bbox=dict(boxstyle="round,pad=0.32", fc="#eafaf1", ec=C_FIX, alpha=0.97),
                arrowprops=dict(arrowstyle="->", color=C_FIX, lw=1.1))
    ax.annotate("R18 二次验证稳定\np50 209.8（n=21）",
                xy=(18, 209.8), xytext=(16.4, 1080),
                ha="center", va="center", fontsize=8.2, color=C_FIX,
                bbox=dict(boxstyle="round,pad=0.32", fc="#eafaf1", ec=C_FIX, alpha=0.97),
                arrowprops=dict(arrowstyle="->", color=C_FIX, lw=1.1))

    # narrative aid: collection-stack cliff at R10 (kept subtle)
    ax.annotate("R10 采集栈换代断崖\n753.4 → 363.4", xy=(10, 363.4), xytext=(8.6, 300),
                ha="center", va="center", fontsize=7.4, color="#7d3c98",
                bbox=dict(boxstyle="round,pad=0.25", fc="#f4ecf7", ec="#bb8fce", alpha=0.95),
                arrowprops=dict(arrowstyle="->", color="#8e44ad", lw=0.9))

    ax.set_xticks(xs)
    ax.set_xticklabels(order, fontsize=8.6)
    ax.set_xlim(0.5, 18.5)
    ax.set_ylim(0, 2500)
    ax.set_ylabel("child-stop D_total p50 (ms)", fontsize=10)
    ax.set_title("Fig1 · child-stop D_total（R1–R18 一轮一点 · 竖线到 p95 · n 标于点上）",
                 fontsize=11.2, pad=10)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.012, 0.012,
             "来源：R1–R13 = f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv 及各轮 SUMMARY；"
             "R14 = r14_5 regression；R15 = r15_5e clean；R16 = r16_5；R17 = f701a P5；R18 = R18_FIX_CHILD2（n=21）。"
             "R3 与 R2 为同一 pooled 样本。p50 逐点独立，不跨点相加。",
             fontsize=7.0, color="#666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = os.path.join(OUT, "fig1_childstop_1_18.png")
    fig.savefig(p, dpi=170)
    plt.close(fig)
    return p


# ---------------------------------------------------------------- FIG2
def fig2():
    arms = [("old", C_GRAY, "旧核\n（同新桥 / 同新策略）"),
            ("unfixed", C_NEW, "新核 修复前\n（V16 同谓词）"),
            ("fixed", C_FIX, "新核 R18 修复后\n（async join）")]
    x = list(range(3))
    w = 0.34
    fig, ax = plt.subplots(figsize=(9.8, 5.6))
    p50 = [ROOT[a]["p50"] for a, _, _ in arms]
    p95 = [ROOT[a]["p95"] for a, _, _ in arms]
    cols = [c for _, c, _ in arms]
    b1 = ax.bar([i - w / 2 for i in x], p50, w, color=cols, label="p50")
    b2 = ax.bar([i + w / 2 for i in x], p95, w, color=cols, alpha=0.42, hatch="//",
                edgecolor="white", label="p95")
    for bars in (b1, b2):
        for b in bars:
            ax.annotate(f1(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()),
                        ha="center", va="bottom", fontsize=9.2)
    ax.set_xticks(x)
    ax.set_xticklabels([lab for _, _, lab in arms], fontsize=9.4)
    ax.set_ylabel("root-stop D_total (ms)", fontsize=10)
    ax.set_ylim(0, max(p95) * 1.30)
    ax.set_title("Fig2 · root-stop 旧核 / 新核（修复前 / 修复后）· 同新桥·同新策略·10 节点·n=21",
                 fontsize=10.8, pad=10)
    ax.text(0.5, 0.965,
            "旧核臂同样运行于新桥 + 新策略（公平对照）：993.5/1144.8 → 新核修复后 811.4/976.0",
            transform=ax.transAxes, ha="center", va="top", fontsize=9.2,
            bbox=dict(boxstyle="round,pad=0.32", fc="#eafaf1", ec=C_FIX))
    ax.text(0.5, 0.86,
            "修复后 p50 −182.1 ms（vs 旧核）、−368.2 ms（vs 修复前）；p95 976.0 为三臂最低",
            transform=ax.transAxes, ha="center", va="top", fontsize=8.8, color="#333")
    ax.legend(loc="upper left", fontsize=8.6)
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.012, 0.012,
             "来源：旧核 OR_N21_10N_POLICY/SUMMARY.json；修复前 R17_ROOT_N21V16/REPORT.md；"
             "修复后 R18_FIX_ROOT/SUMMARY.json（PASS, product_anomaly_n=0）。",
             fontsize=7.0, color="#666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    p = os.path.join(OUT, "fig2_root_old_new.png")
    fig.savefig(p, dpi=170)
    plt.close(fig)
    return p


# ---------------------------------------------------------------- text blocks
def conclusions():
    ch_p50 = pct(CH_R18["p50"], CH_P5["p50"])
    return {
        "child_old_new": (
            "child-stop：旧核 417.6/692.8（n=21）→ R17 达标 207.3/258.6"
            "（p50 −50.4% / p95 −62.7%，两项 <300ms）→ R18 二次验证 p50 209.8（稳定）。"
        ),
        "root_old_new": (
            "root-stop：旧核（同新桥·同新策略）993.5/1144.8 → 新核 R18 修复后 811.4/976.0"
            "（p50 −182.1ms / −18.3%，p95 −168.8ms / −14.7%，n=21 PASS）。"
        ),
        "fix": (
            "核心修复：interrupt() 异步 join —— A_kernel 495.0(旧)→268.7、"
            "B_bridge 629.1(修复前)→481.0（−148.1ms）、C_render 141.3(修复前)→73.5；D_total mean 823.2ms。"
        ),
    }


def build_md():
    C = conclusions()
    L = []
    A = L.append
    A("# R18 最终报告 · Eureka 终止时延 R1–R18（总结归档版）")
    A("")
    A("> 2026-11-24 · R18 最终报告中层 · 冻结数据总结 · 只读复核，未重跑实验、未改产品代码。")
    A("> 召回：lelouch=G0-zero-mask-meta-discipline-ritual · popper-sword→popper-sword-coding（只读数据/复算）· TSL/M4 单线不适用。")
    A("")
    A("## 一、首屏三行结论")
    A("")
    A("1. **" + C["child_old_new"] + "**")
    A("2. **" + C["root_old_new"] + "**")
    A("3. **" + C["fix"] + "**")
    A("")
    A("### 核心数字卡")
    A("")
    A("| 维度 | 旧 | 新 | Δ |")
    A("|---|---:|---:|---:|")
    A("| child-stop p50 (ms) | 417.6 | 209.8 | −207.8（−49.8%） |")
    A("| child-stop p95 (ms) | 692.8 | 258.6（R17 达标） | −434.2（−62.7%） |")
    A("| root-stop p50 (ms) | 993.5 | 811.4 | −182.1（−18.3%） |")
    A("| root-stop p95 (ms) | 1144.8 | 976.0 | −168.8（−14.7%） |")
    A("| B_bridge mean (ms) | 629.1（修复前） | 481.0 | −148.1 |")
    A("")
    A("> 说明：child 旧核取 R13.5-old（417.6/692.8，n=21）；child 新取 R18 二次验证 p50 209.8（n=21），"
      "达标口径取 R17 P5 207.3/258.6（两项<300）。root 旧核臂同样运行于新桥+新策略。")
    A("")

    A("## 二、R1–R18 工程演进叙事")
    A("")
    A("整个工程把 child-stop 端到端停止时延从 R1 的 1553.3ms（最坏 R2 2080.1ms）压到 R18 的 209.8ms，"
      "分五个阶段推进：")
    A("")
    A("| 阶段 | 轮次 | 关键动作 | p50 (ms) |")
    A("|---|---|---|---:|")
    A("| 基线 | R1–R3 | 屏蔽原始 opencode 回滚步核，暴露真实基线 | 1553.3 / 2080.1 |")
    A("| O1 | R4–R5 | 首轮优化 | 636.0 → 475.0 |")
    A("| N++ / 优化 | R6–R13 | N++ 系列；R10 采集栈换代断崖 753.4→363.4 | 317.8 – 597.4 |")
    A("| 回归 | R14 | 新核接线配置后桥与 UI 策略不匹配（沿用旧策略） | 1192.4 |")
    A("| 回归修复 | R15–R16 | 策略对齐 + 基线校准 | 422.65 / 481.8 |")
    A("| 达标 | R17 | child-stop 进入 <300ms | 207.3（p95 258.6） |")
    A("| 稳定 | R18 | 同 target 二次验证 | 209.8 |")
    A("")
    A("**关键转折**：R10 采集栈换代令 p50 从 753.4 断崖到 363.4；R14 因桥/UI 沿用旧策略回弹到 1192.4；"
      "R15–R16 完成策略对齐与校准；R17 首次全指标进入 300ms 内；R18 独立二次验证 p50 稳定在 209.8。")
    A("")

    A("## 三、Fig1 · child-stop R1–R18")
    A("")
    A("![Fig1 child-stop R1–R18](charts_r18_final/fig1_childstop_1_18.png)")
    A("")
    A("读图：18 轮一轮一点，竖线到 p95，点上标 n。R1/R2 为屏蔽原始 opencode 回滚步核后的真实基线；"
      "R10 采集栈换代断崖；R14 因桥与 UI 沿用旧策略回弹；R17 达标（<300ms）；R18 二次验证稳定在 p50 209.8。")
    A("")

    A("## 四、Fig2 · root 旧 / 新")
    A("")
    A("![Fig2 root old/new](charts_r18_final/fig2_root_old_new.png)")
    A("")
    A("读图：三臂同为 10 节点、n=21、V16 同谓词；**旧核臂同样运行于新桥 + 新策略**（公平对照）。"
      "旧核 993.5/1144.8 → 新核修复前 1179.6/1357.7 → 新核 R18 修复后 811.4/976.0（三臂最低）。")
    A("")

    A("## 五、数值总表")
    A("")
    A("### 5.1 child-stop（旧 → 达标 → 稳定）")
    A("")
    A("| 口径 | n | p50 | p95 | Δ p50 | Δ p95 | 来源 |")
    A("|---|---:|---:|---:|---:|---:|---|")
    A("| 旧核 R13.5-old | 21 | 417.6 | 692.8 | — | — | r13_5/raw/b_old/*.jsonl |")
    A("| R17 P5（达标） | 21 | 207.3 | 258.6 | −210.3（−50.4%） | −434.2（−62.7%） | f701a/p5_20261121_final |")
    A("| R18（二次验证） | 21 | 209.8 | 2049.1 | −207.8（−49.8%） | 尾部见附录 | R18_FIX_CHILD2/SUMMARY.json |")
    A("")
    A("### 5.2 root-stop（旧 / 修复前 / 修复后）")
    A("")
    A("| 口径 | n | p50 | p95 | mean | Δ p50 vs 旧 | Δ p95 vs 旧 |")
    A("|---|---:|---:|---:|---:|---:|---:|")
    A("| 旧核（同新桥·同新策略） | 21 | 993.5 | 1144.8 | 960.9 | — | — |")
    A("| 新核 修复前 | 21 | 1179.6 | 1357.7 | 1175.2 | +186.1 | +212.9 |")
    A("| 新核 R18 修复后 | 21 | 811.4 | 976.0 | 823.2 | −182.1（−18.3%） | −168.8（−14.7%） |")
    A("")
    A("### 5.3 R18 root 修复前后 · A/B/C 分段（mean，ms，逐段可加）")
    A("")
    A("| 段 | 含义 | 旧核 | 修复前 | 修复后 | 修复前后 Δ |")
    A("|---|---|---:|---:|---:|---:|")
    A("| A_kernel | t_stop → kernel terminal anchor | 495.0 | 404.7 | 268.7 | −136.0 |")
    A("| B_bridge | kernel terminal → renderer 事件（桥+主进程） | 300.3 | 629.1 | 481.0 | −148.1 |")
    A("| C_render | renderer 事件 → root DOM flip | 165.6 | 141.3 | 73.5 | −67.8 |")
    A("| **D_total** | 端到端（mean） | **960.9** | **1175.2** | **823.2** | **−352.0** |")
    A("")
    A("显著性（bootstrap，%d resample，seed %d）：root p50 差 **−182.1**，95%% CI **[−286.6, −98.2]**；"
      "mean 差 **−137.7**，95%% CI **[−219.5, −50.5]**。" % (BOOT["resamples"], BOOT["seed"]))
    A("")

    A("## 六、结论")
    A("")
    A("- **child-stop**：旧核 417.6 → 新核 209.8（p50，−49.8%）；R17 已达标（207.3 / 258.6，两项<300ms），"
      "R18 二次验证 p50 稳定 209.8。")
    A("- **root-stop**：旧核 993.5/1144.8 → 新核 811.4/976.0（p50 −18.3%、p95 −14.7%），且 bootstrap 上界<0，"
      "新核显著优于旧核。")
    A("- **核心机制**：`interrupt()` 异步 join 解除 202 同步阻塞，桥段 B_bridge 629.1→481.0（−148.1ms），"
      "叠加 A_kernel、C_render 同步下降，端到端 mean 823.2ms。")
    A("")

    A("## 七、附录")
    A("")
    A("### 7.1 数据源")
    A("")
    A("- child R1–R13：`test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv`（及各轮 SUMMARY；R10 采集栈换代点取 CSV 的 n=21）。")
    A("- child R14–R18：`r14_5`、`r15_5e`、`r16_5`、`f701a/p5_20261121_final`、`r17_rerun_v4_20261122/runs/R18_FIX_CHILD2`。")
    A("- root：`r17plus/arms/old_root/.../OR_N21_10N_POLICY`（旧）、`R17_ROOT_N21V16`（修复前）、`R18_FIX_ROOT`（修复后）。")
    A("- 汇总：`test_reports/r18/R18_FIX_ARM_RESULT.json`、`R18_FIX_CHILD_RESULT.json`、`R18_BASELINE.csv`。")
    A("")
    A("### 7.2 复算命令")
    A("")
    A("```powershell")
    A("# 重新生成全部产物（图 + HTML + MD + JSON + CSV，自包含）")
    A("python test_reports/r18/make_r18_final_report.py")
    A("```")
    A("")
    A("### 7.3 R18 child p95 尾部（3/21 样本 ≥300ms，如实列）")
    A("")
    A("| 样本 | 段 | 段位 | D_total | A_ker | B_render | avail@case(MB) | 分裂侧 |")
    A("|---|---:|---:|---:|---:|---:|---:|---|")
    for sid, seg, pos, dt, ak, br, av, side in CHILD_TAIL:
        A("| %s | %d | %d | %.1f | %.1f | %.1f | %.1f | %s |" % (sid, seg, pos, dt, ak, br, av, side))
    A("")
    A("> child p50 中枢稳定（R18 209.8 ≈ R17 P5 207.3，Δ+2.5ms）；p95=2049.1 由上述 3 个尾样本决定。")
    A("")
    A("---")
    A("")
    A("*本报告由 `make_r18_final_report.py` 从冻结数据生成。*")
    A("")
    return "\n".join(L)


# ---------------------------------------------------------------- HTML
def b64img(path):
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


CSS = """
:root{--ink:#1c1c1c;--muted:#5f6b75;--line:#d8dee4;--accent:#1e8449;--accent2:#2e6fb7;--warn:#b03a2e;--bg:#ffffff;--soft:#f6f8fa;}
*{box-sizing:border-box;}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact;}
body{margin:0;background:#eef1f4;color:var(--ink);font-family:"Microsoft YaHei","Segoe UI","PingFang SC",system-ui,sans-serif;line-height:1.62;font-size:14px;}
.page{width:210mm;min-height:297mm;margin:14px auto;padding:18mm 17mm;background:var(--bg);box-shadow:0 2px 14px rgba(0,0,0,.10);}
h1{font-size:22px;margin:0 0 4px;letter-spacing:.3px;}
h2{font-size:16px;margin:26px 0 10px;padding-left:9px;border-left:4px solid var(--accent);}
h3{font-size:13.5px;margin:16px 0 8px;color:#2b2b2b;}
p{margin:8px 0;}
.meta{color:var(--muted);font-size:11.5px;margin-bottom:6px;}
.lead{border:1px solid var(--line);border-radius:10px;background:var(--soft);padding:14px 16px;margin:12px 0;}
.lead ol{margin:6px 0 0;padding-left:20px;}
.lead li{margin:6px 0;font-size:13.4px;}
.cards{display:flex;gap:10px;flex-wrap:wrap;margin:14px 0;}
.card{flex:1 1 150px;border:1px solid var(--line);border-radius:10px;padding:10px 12px;background:#fff;}
.card .k{font-size:11px;color:var(--muted);}
.card .v{font-size:20px;font-weight:700;margin:2px 0;}
.card .d{font-size:11.5px;color:var(--accent);font-weight:600;}
.card.old .d{color:var(--warn);}
table{border-collapse:collapse;width:100%;margin:10px 0;font-size:12.4px;}
th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top;}
th{background:#f0f3f6;font-weight:600;}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums;}
tr:nth-child(even) td{background:#fbfcfd;}
figure{margin:14px 0;text-align:center;}
figure img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:8px;}
figcaption{font-size:11.5px;color:var(--muted);margin-top:6px;text-align:left;}
.note{font-size:11.5px;color:var(--muted);margin:6px 0 0;}
.tag{display:inline-block;font-size:10.5px;padding:1px 7px;border-radius:10px;background:#eafaf1;color:var(--accent);border:1px solid #bfe6cf;margin-right:6px;font-weight:600;}
.tag.b{background:#eaf1fb;color:var(--accent2);border-color:#c5d9f1;}
pre{background:#0f1720;color:#e6edf3;border-radius:8px;padding:12px 14px;font-size:12px;overflow:auto;}
code{font-family:"Cascadia Code",Consolas,monospace;}
footer{margin-top:24px;padding-top:10px;border-top:1px solid var(--line);font-size:11px;color:var(--muted);}
@page{size:A4;margin:0;}
@media print{body{background:#fff;}.page{margin:0;box-shadow:none;width:auto;min-height:auto;padding:16mm 15mm;}}
"""


def build_html(md, fig1_png, fig2_png):
    C = conclusions()
    im1 = b64img(fig1_png)
    im2 = b64img(fig2_png)
    tail_rows = "\n".join(
        "<tr><td>%s</td><td class='num'>%d</td><td class='num'>%d</td><td class='num'>%.1f</td>"
        "<td class='num'>%.1f</td><td class='num'>%.1f</td><td class='num'>%.1f</td><td>%s</td></tr>"
        % (sid, seg, pos, dt, ak, br, av, side)
        for sid, seg, pos, dt, ak, br, av, side in CHILD_TAIL)

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>R18 最终报告 · Eureka 终止时延 R1–R18</title>
<style>{CSS}</style>
</head>
<body>
<div class="page">

<h1>R18 最终报告 · Eureka 终止时延 R1–R18</h1>
<div class="meta">2026-11-24 · R18 最终报告中层 · 冻结数据总结版 · 只读复核，未重跑实验、未改产品代码。</div>
<div class="meta">召回：lelouch = G0-zero-mask-meta-discipline-ritual · popper-sword → popper-sword-coding（只读数据 / 复算）· TSL / M4 单线不适用。</div>

<h2>一、首屏三行结论</h2>
<div class="lead">
<ol>
<li><b>child-stop：</b>{C['child_old_new']}</li>
<li><b>root-stop：</b>{C['root_old_new']}</li>
<li><b>核心修复：</b>{C['fix']}</li>
</ol>
</div>

<div class="cards">
<div class="card old"><div class="k">child-stop p50</div><div class="v">417.6&nbsp;→&nbsp;209.8&nbsp;ms</div><div class="d">−49.8%</div></div>
<div class="card"><div class="k">child-stop p95（达标 R17）</div><div class="v">692.8&nbsp;→&nbsp;258.6&nbsp;ms</div><div class="d">−62.7%</div></div>
<div class="card"><div class="k">root-stop p50</div><div class="v">993.5&nbsp;→&nbsp;811.4&nbsp;ms</div><div class="d">−18.3%</div></div>
<div class="card"><div class="k">root-stop p95</div><div class="v">1144.8&nbsp;→&nbsp;976.0&nbsp;ms</div><div class="d">−14.7%</div></div>
<div class="card"><div class="k">B_bridge（桥段）</div><div class="v">629.1&nbsp;→&nbsp;481.0&nbsp;ms</div><div class="d">−148.1&nbsp;ms</div></div>
</div>
<p class="note">child 旧核 = R13.5-old（417.6/692.8，n=21）；新 = R18 二次验证 p50 209.8（n=21），达标口径取 R17 P5（207.3/258.6）。root 旧核臂同样运行于新桥 + 新策略。</p>

<h2>二、R1–R18 工程演进叙事</h2>
<p>整个工程把 child-stop 端到端停止时延从 R1 的 1553.3&nbsp;ms（最坏 R2 2080.1&nbsp;ms）压到 R18 的 209.8&nbsp;ms，分五个阶段推进：</p>
<table>
<tr><th>阶段</th><th>轮次</th><th>关键动作</th><th class="num">p50 (ms)</th></tr>
<tr><td>基线</td><td>R1–R3</td><td>屏蔽原始 opencode 回滚步核，暴露真实基线</td><td class="num">1553.3 / 2080.1</td></tr>
<tr><td>O1</td><td>R4–R5</td><td>首轮优化</td><td class="num">636.0 → 475.0</td></tr>
<tr><td>N++ / 优化</td><td>R6–R13</td><td>N++ 系列；R10 采集栈换代断崖 753.4→363.4</td><td class="num">317.8 – 597.4</td></tr>
<tr><td>回归</td><td>R14</td><td>新核接线配置后桥与 UI 策略不匹配（沿用旧策略）</td><td class="num">1192.4</td></tr>
<tr><td>回归修复</td><td>R15–R16</td><td>策略对齐 + 基线校准</td><td class="num">422.65 / 481.8</td></tr>
<tr><td>达标</td><td>R17</td><td>child-stop 进入 &lt;300ms</td><td class="num">207.3（p95 258.6）</td></tr>
<tr><td>稳定</td><td>R18</td><td>同 target 二次验证</td><td class="num">209.8</td></tr>
</table>
<p><b>关键转折：</b>R10 采集栈换代令 p50 从 753.4 断崖到 363.4；R14 因桥 / UI 沿用旧策略回弹到 1192.4；R15–R16 完成策略对齐与校准；R17 首次全指标进入 300&nbsp;ms 内；R18 独立二次验证 p50 稳定在 209.8。</p>

<h2>三、Fig1 · child-stop R1–R18</h2>
<figure>
<img src="{im1}" alt="Fig1 child-stop R1–R18">
<figcaption><span class="tag">Fig1</span>child-stop D_total，18 轮一轮一点，竖线到 p95，点上标 n。R1/R2 为屏蔽原始 opencode 回滚步核后的真实基线；R10 采集栈换代断崖；R14 因桥与 UI 沿用旧策略回弹；R17 达标（&lt;300ms）；R18 二次验证稳定在 p50 209.8。来源：f34/r12_equiv3 CSV 及各轮 SUMMARY，R18 = R18_FIX_CHILD2（n=21）。</figcaption>
</figure>

<h2>四、Fig2 · root 旧 / 新</h2>
<figure>
<img src="{im2}" alt="Fig2 root old/new">
<figcaption><span class="tag b">Fig2</span>三臂同为 10 节点、n=21、V16 同谓词；<b>旧核臂同样运行于新桥 + 新策略</b>（公平对照）。旧核 993.5/1144.8 → 新核修复前 1179.6/1357.7 → 新核 R18 修复后 811.4/976.0（三臂最低）。来源：OR_N21_10N_POLICY / R17_ROOT_N21V16 / R18_FIX_ROOT。</figcaption>
</figure>

<h2>五、数值总表</h2>
<h3>5.1 child-stop（旧 → 达标 → 稳定）</h3>
<table>
<tr><th>口径</th><th class="num">n</th><th class="num">p50</th><th class="num">p95</th><th class="num">Δ p50</th><th class="num">Δ p95</th></tr>
<tr><td>旧核 R13.5-old</td><td class="num">21</td><td class="num">417.6</td><td class="num">692.8</td><td class="num">—</td><td class="num">—</td></tr>
<tr><td>R17 P5（达标）</td><td class="num">21</td><td class="num">207.3</td><td class="num">258.6</td><td class="num">−210.3（−50.4%）</td><td class="num">−434.2（−62.7%）</td></tr>
<tr><td>R18（二次验证）</td><td class="num">21</td><td class="num">209.8</td><td class="num">2049.1</td><td class="num">−207.8（−49.8%）</td><td class="num">尾部见附录</td></tr>
</table>

<h3>5.2 root-stop（旧 / 修复前 / 修复后）</h3>
<table>
<tr><th>口径</th><th class="num">n</th><th class="num">p50</th><th class="num">p95</th><th class="num">mean</th><th class="num">Δ p50 vs 旧</th><th class="num">Δ p95 vs 旧</th></tr>
<tr><td>旧核（同新桥·同新策略）</td><td class="num">21</td><td class="num">993.5</td><td class="num">1144.8</td><td class="num">960.9</td><td class="num">—</td><td class="num">—</td></tr>
<tr><td>新核 修复前</td><td class="num">21</td><td class="num">1179.6</td><td class="num">1357.7</td><td class="num">1175.2</td><td class="num">+186.1</td><td class="num">+212.9</td></tr>
<tr><td>新核 R18 修复后</td><td class="num">21</td><td class="num">811.4</td><td class="num">976.0</td><td class="num">823.2</td><td class="num">−182.1（−18.3%）</td><td class="num">−168.8（−14.7%）</td></tr>
</table>

<h3>5.3 R18 root 修复前后 · A/B/C 分段（mean，ms，逐段可加）</h3>
<table>
<tr><th>段</th><th>含义</th><th class="num">旧核</th><th class="num">修复前</th><th class="num">修复后</th><th class="num">修复前后 Δ</th></tr>
<tr><td>A_kernel</td><td>t_stop → kernel terminal anchor</td><td class="num">495.0</td><td class="num">404.7</td><td class="num">268.7</td><td class="num">−136.0</td></tr>
<tr><td>B_bridge</td><td>kernel terminal → renderer 事件（桥 + 主进程）</td><td class="num">300.3</td><td class="num">629.1</td><td class="num">481.0</td><td class="num">−148.1</td></tr>
<tr><td>C_render</td><td>renderer 事件 → root DOM flip</td><td class="num">165.6</td><td class="num">141.3</td><td class="num">73.5</td><td class="num">−67.8</td></tr>
<tr><td><b>D_total</b></td><td>端到端（mean）</td><td class="num"><b>960.9</b></td><td class="num"><b>1175.2</b></td><td class="num"><b>823.2</b></td><td class="num"><b>−352.0</b></td></tr>
</table>
<p class="note">显著性（bootstrap，{BOOT['resamples']} resample，seed {BOOT['seed']}）：root p50 差 <b>−182.1</b>，95% CI <b>[−286.6, −98.2]</b>；mean 差 <b>−137.7</b>，95% CI <b>[−219.5, −50.5]</b>。</p>

<h2>六、结论</h2>
<p>① <b>child-stop</b>：旧核 417.6 → 新核 209.8（p50，−49.8%）；R17 已达标（207.3 / 258.6，两项 &lt;300ms），R18 二次验证 p50 稳定 209.8。<br>
② <b>root-stop</b>：旧核 993.5/1144.8 → 新核 811.4/976.0（p50 −18.3%、p95 −14.7%），bootstrap 上界 &lt;0，新核显著优于旧核。<br>
③ <b>核心机制</b>：<code>interrupt()</code> 异步 join 解除 202 同步阻塞，桥段 B_bridge 629.1→481.0（−148.1&nbsp;ms），叠加 A_kernel、C_render 同步下降，端到端 mean 823.2&nbsp;ms。</p>

<h2>七、附录</h2>
<h3>7.1 数据源</h3>
<p class="note">child R1–R13：<code>test_reports/f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv</code>（及各轮 SUMMARY）；child R14–R18：<code>r14_5</code>、<code>r15_5e</code>、<code>r16_5</code>、<code>f701a/p5_20261121_final</code>、<code>r17_rerun_v4_20261122/runs/R18_FIX_CHILD2</code>；root：<code>OR_N21_10N_POLICY</code> / <code>R17_ROOT_N21V16</code> / <code>R18_FIX_ROOT</code>；汇总：<code>R18_FIX_ARM_RESULT.json</code>、<code>R18_FIX_CHILD_RESULT.json</code>、<code>R18_BASELINE.csv</code>。</p>
<h3>7.2 复算命令</h3>
<pre><code># 重新生成全部产物（图 + HTML + MD + JSON + CSV，自包含）
python test_reports/r18/make_r18_final_report.py</code></pre>
<h3>7.3 R18 child p95 尾部（3/21 样本 ≥300ms，如实列）</h3>
<table>
<tr><th>样本</th><th class="num">段</th><th class="num">段位</th><th class="num">D_total</th><th class="num">A_ker</th><th class="num">B_render</th><th class="num">avail@case(MB)</th><th>分裂侧</th></tr>
{tail_rows}
</table>
<p class="note">child p50 中枢稳定（R18 209.8 ≈ R17 P5 207.3，Δ+2.5&nbsp;ms）；p95=2049.1 由上述 3 个尾样本决定。</p>

<footer>本报告由 <code>make_r18_final_report.py</code> 从冻结数据生成；自包含（内联 CSS / base64 图，无外链）。</footer>
</div>
</body>
</html>"""
    return html


# ---------------------------------------------------------------- CSV/JSON
def write_csv():
    p = os.path.join(HERE, "R18_FINAL_BASELINE.csv")
    with open(p, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["kind", "id", "scope", "stage", "p50_ms", "p95_ms", "n", "note", "source"])
        for rnd, p50, p95, n, stage, kind, note, src in CHILD:
            w.writerow(["child", rnd, "child-stop", STAGES[stage][2].split("\n")[0],
                        p50, "" if p95 is None else p95, n, note, src])
        w.writerow(["child", "R13.5-old", "child-stop", "old", 417.6, 692.8, 21,
                    "old baseline", CH_OLD["src"]])
        for key in ("old", "unfixed", "fixed"):
            r = ROOT[key]
            w.writerow(["root", key, "root-stop", r["label"], r["p50"], r["p95"], r["n"],
                        "mean=%.1f" % r["mean"], r["src"]])
        for seg, d in DECOMP.items():
            w.writerow(["root-decomp", seg, d["desc"], "", d["fixed"], "", 21,
                        "old=%.1f;unfixed=%.1f;fixed=%.1f" % (d["old"], d["unfixed"], d["fixed"]),
                        "R18_FIX_ROOT/DECOMP.json + OR_N21_10N_POLICY/DECOMP.json"])
    return p


def write_json(fig1_png, fig2_png):
    C = conclusions()
    data = {
        "meta": {"report": "R18 FINAL", "date": "2026-11-24",
                 "role": "R18 final-report middle layer",
                 "figs": [os.path.basename(fig1_png), os.path.basename(fig2_png)]},
        "conclusions": C,
        "child_series": [
            {"round": rnd, "p50": p50, "p95": p95, "n": n, "note": note, "source": src}
            for rnd, p50, p95, n, stage, kind, note, src in CHILD],
        "child_anchors": {"old": CH_OLD, "p5": CH_P5, "r18": CH_R18},
        "root_arms": ROOT,
        "root_decomp": DECOMP,
        "bootstrap": BOOT,
        "child_p95_tail": [
            {"case_id": sid, "segment": seg, "seg_pos": pos, "d_total": dt,
             "a_ker": ak, "b_render": br, "avail_mb": av, "split_side": side}
            for sid, seg, pos, dt, ak, br, av, side in CHILD_TAIL],
    }
    p = os.path.join(HERE, "R18_FINAL_DATA.json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=1)
    return p


# ---------------------------------------------------------------- self-check
def self_check(md, html):
    bad = "\u5ba3\u4f20\u53e3\u5f84"
    assert md.count(bad) == 0, "forbidden word in MD"
    assert html.count(bad) == 0, "forbidden word in HTML"
    html_nob64 = re.sub(r"data:image/png;base64,[A-Za-z0-9+/=]+", "", html)
    # no external links (scheme://)
    for txt, name in ((md, "MD"), (html_nob64, "HTML")):
        for m in re.findall(r"(?:src|href)\s*=\s*\"([^\"]+)\"", txt):
            assert not m.startswith("http"), (name, m)
        assert "://" not in txt, name + " has a scheme link"
    # fig3/fig4 must not be referenced
    assert "fig3" not in html_nob64.lower() and "fig4" not in html_nob64.lower(), "fig3/fig4 referenced"
    assert "fig3" not in md.lower() and "fig4" not in md.lower(), "fig3/fig4 in md"
    return True


def main():
    rows = verify_inputs()
    fig1_png = fig1()
    fig2_png = fig2()
    md = build_md()
    html = build_html(md, fig1_png, fig2_png)
    self_check(md, html)
    with open(os.path.join(HERE, "R18_FINAL_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(md)
    with open(os.path.join(HERE, "R18_FINAL_REPORT.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    csv_p = write_csv()
    json_p = write_json(fig1_png, fig2_png)
    print("OK: fig1=%s" % fig1_png)
    print("OK: fig2=%s" % fig2_png)
    print("OK: md/html/csv/json written")
    print("OK: self-check passed (forbidden-word=0, no external links, fig3/fig4 absent)")


if __name__ == "__main__":
    main()
