#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""E2b chart builder (E2B-REPORT).

Reads e2b/stats/e2b_stats.json + read-only raw evidence, writes
e2b/report/charts/*.png.

Fixes vs E2 v1:
  * fig1 / fig2 / fig4 no longer use a cps-only axis. W1:M2 is drawn with an
    explicit DUAL axis: effective_events_per_s (left, design primary) and
    completed_turns_per_s (right, secondary, labelled).
  * fig2 now plots REAL N points (20/50/100) for W1 and W2, both arms, with
    explicit annotations on baseline-collapsed points. The N points are
    capacity points (steady windows differ), never a scaling curve.
  * fig8 (new) shows A0 capacity per N against the baseline cps.
  * N/A cells (W2 has no M3/M4) stay grey labels, never drawn as 0.
  * W1 and W2 are never merged into one number.

Chart text is ASCII to avoid missing-glyph boxes.
"""

from __future__ import annotations

import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

E2B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(E2B, "report", "charts")
os.makedirs(OUT, exist_ok=True)

SEED = 20261111
BOOT_N = 10000

BASE_C = "#7f8c8d"
TREAT_C = "#2c6fbb"
EFF_C = "#1f6f4a"
CPS_C = "#d68910"
GREY = "#9e9e9e"
PASS_C = "#2e8b57"
FAIL_C = "#c0392b"
DEV_C = "#d68910"
BOTH_C = "#b9770e"

plt.rcParams.update({
    "figure.dpi": 130,
    "savefig.dpi": 130,
    "font.size": 9,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "axes.spines.top": False,
    "axes.spines.right": False,
})


def load(*parts):
    with open(os.path.join(E2B, *parts), "r", encoding="utf-8") as fh:
        return json.load(fh)


def find_resources(rel):
    import glob
    pat = os.path.join(E2B, rel, "case", "**", "resources.json")
    hits = [p for p in glob.glob(pat, recursive=True) if "node_modules" not in p]
    return hits[0] if hits else None


def save(fig, name):
    path = os.path.join(OUT, name)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print("WROTE", path)


def annot_not_run(ax, x, y, label="NOT_RUN"):
    ax.text(x, y, label, ha="center", va="center", fontsize=8, color="#555",
            rotation=90, bbox=dict(boxstyle="round,pad=0.25", fc="#eeeeee", ec=GREY, lw=0.8))


def ratio_ci(base, treat, block=False, seed=SEED, n=BOOT_N):
    """Bootstrap 95% CI of the ratio treat_mean/base_mean."""
    rng = np.random.default_rng(seed)
    b = np.asarray(base, float)
    t = np.asarray(treat, float)
    out = np.empty(n)
    for i in range(n):
        bb = b[rng.integers(0, len(b), len(b))]
        tt = t[rng.integers(0, len(t), len(t))]
        out[i] = tt.mean() / bb.mean()
    return np.percentile(out, [2.5, 97.5])


# ---------------------------------------------------------------------------
# Fig 1: four metrics x two workloads (never merged)
# ---------------------------------------------------------------------------
def fig1(stats):
    m1 = stats["metrics"]["M1"]["workloads"]
    m2 = stats["metrics"]["M2"]["workloads"]
    m3 = stats["metrics"]["M3"]
    m4 = stats["metrics"]["M4"]

    fig, axes = plt.subplots(2, 4, figsize=(14.2, 6.8))

    # ---- M1 latency (both workloads) ----
    for row, wl in enumerate(["W1", "W2"]):
        c = m1[wl]
        ax = axes[row, 0]
        vals = [c["baseline"]["p50_ms"], c["treatment"]["p50_ms"]]
        ax.bar([0, 1], vals, color=[BASE_C, TREAT_C], width=0.58)
        for x, v in zip([0, 1], vals):
            ax.text(x, v, "%.1f" % v, ha="center", va="bottom", fontsize=8)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["baseline", "fixed"])
        ax.set_title("M1 stop latency (%s)\n%.2fx faster" % (wl, c["ratio_base_over_treat"]), fontsize=9)
        ax.set_ylabel("p50 ms (lower better)")
        ax.set_ylim(0, max(vals) * 1.28)

    # ---- M2 throughput: W1 = dual axis (eff primary + cps secondary);
    #      W2 = cps axis only (per axis policy, eff left to the tables) ----
    for row, wl in enumerate(["W1", "W2"]):
        c = m2[wl]
        ax = axes[row, 1]
        eff_b = c["baseline"]["effective_per_s"]["mean"]
        eff_t = c["treatment"]["effective_per_s"]["mean"]
        cps_b = c["baseline"]["completed_turns_per_s"]["mean"]
        cps_t = c["treatment"]["completed_turns_per_s"]["mean"]
        if wl == "W1":
            ax.bar([0, 1], [eff_b, eff_t], color=[BASE_C, EFF_C], width=0.5)
            ax.set_ylabel("effective_events/s (primary)", color=EFF_C)
            ax.tick_params(axis="y", labelcolor=EFF_C)
            ax.set_ylim(0, max(eff_b, eff_t) * 1.35)
            ax2 = ax.twinx()
            ax2.plot([0, 1], [cps_b, cps_t], "o--", color=CPS_C, lw=1.6, ms=6,
                     label="completed_turns/s (cps)")
            ax2.set_ylabel("completed_turns/s (secondary)", color=CPS_C)
            ax2.tick_params(axis="y", labelcolor=CPS_C)
            ax2.spines.right.set_visible(True)
            ax2.set_ylim(0, max(cps_b, cps_t) * 1.35)
            ax2.grid(False)
            ax.set_title("M2 throughput (W1)\neff %.2fx / cps %.2fx"
                         % (c["ratio"]["effective_events_per_s"],
                            c["ratio"]["completed_turns_per_s_cps"]), fontsize=9)
            ax2.legend(loc="upper left", fontsize=7, frameon=False)
        else:
            ax.bar([0, 1], [cps_b, cps_t], color=[BASE_C, TREAT_C], width=0.55)
            for x, v in zip([0, 1], [cps_b, cps_t]):
                ax.text(x, v, "%.2f" % v, ha="center", va="bottom", fontsize=8)
            ax.set_ylabel("completed_turns/s (cps)", color=CPS_C)
            ax.tick_params(axis="y", labelcolor=CPS_C)
            ax.set_ylim(0, max(cps_b, cps_t) * 1.35)
            ax.set_title("M2 throughput (W2)\ncps %.2fx (axis = cps)"
                         % c["ratio"]["completed_turns_per_s_cps"], fontsize=9)
            ax.text(0.02, 0.97, "eff %.2fx (table only)" % c["ratio"]["effective_events_per_s"],
                    transform=ax.transAxes, fontsize=7, color=EFF_C, va="top")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["baseline", "fixed"])

    # ---- M3 memory per session (W1 only) ----
    ax = axes[0, 2]
    ns = [20, 50, 100]
    bvals = [m3["baseline"]["value"][str(n)] for n in ns]
    tvals = [m3["treatment"]["value"][str(n)] for n in ns]
    thr = [m3["threshold_mb"][str(n)] for n in ns]
    x = np.arange(len(ns))
    ax.bar(x - 0.19, bvals, width=0.36, color=BASE_C, label="baseline")
    ax.bar(x + 0.19, tvals, width=0.36, color=TREAT_C, label="fixed")
    ax.plot(x, thr, "k_", ms=16, mew=2, label="threshold")
    ax.set_xticks(x)
    ax.set_xticklabels(["N=%d" % n for n in ns])
    ax.axhline(0, color="#888", lw=0.7)
    ax.set_title("M3 mem/session (W1)\nall under threshold", fontsize=9)
    ax.set_ylabel("MB/session (lower better)")
    ax.legend(fontsize=7, frameon=False)
    axes[1, 2].text(0.5, 0.5, "N/A\n(M3 is W1-only)", ha="center", va="center",
                    fontsize=11, color=GREY, transform=axes[1, 2].transAxes)
    axes[1, 2].set_axis_off()

    # ---- M4 crash recovery (W1 only) ----
    ax = axes[0, 3]
    vals = [m4["baseline"]["affected_ratio"], m4["treatment"]["affected_ratio"]]
    ax.bar([0, 1], vals, color=[BASE_C, TREAT_C], width=0.58)
    for xx, v in zip([0, 1], vals):
        ax.text(xx, v, "%.2f" % v, ha="center", va="bottom", fontsize=9)
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["baseline", "fixed"])
    ax.set_ylim(0, 1.25)
    ax.set_title("M4 affected ratio (W1)\n2/4 isolated, fail-closed", fontsize=9)
    ax.set_ylabel("affected / total (lower better)")
    ax.text(0.5, 0.06, "total_sessions = 4 (both)", ha="center", fontsize=8,
            color="#555", transform=ax.transAxes)
    axes[1, 3].text(0.5, 0.5, "N/A\n(M4 is W1-only)", ha="center", va="center",
                    fontsize=11, color=GREY, transform=axes[1, 3].transAxes)
    axes[1, 3].set_axis_off()

    save(fig, "fig1_four_metrics_two_workloads.png")


# ---------------------------------------------------------------------------
# Fig 2: N sweep with REAL N points (20/50/100) x W1/W2 x both arms.
# W1 uses the dual semantic (cps axis + effective_events secondary); W2 uses cps.
# Baseline-collapsed points are annotated, never presented as a scaling curve.
# ---------------------------------------------------------------------------
def _nscale(stats, wl):
    return stats["metrics"]["N_SCALE"]["workloads"][wl]["cells"]


def _annot_collapsed(ax, x, y, dx=-26, dy=40):
    ax.annotate("baseline collapsed\n%.4g cps" % y, xy=(x, y),
                xytext=(dx, dy), textcoords="offset points",
                ha="center", fontsize=7, color=FAIL_C,
                arrowprops=dict(arrowstyle="->", color=FAIL_C, lw=1.0),
                bbox=dict(boxstyle="round,pad=0.22", fc="#fdecea", ec=FAIL_C, lw=0.7))


def fig2(stats):
    m3 = stats["metrics"]["M3"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(15.0, 4.9))
    ns = [20, 50, 100]
    xs = np.arange(3)

    # Panel A: W1 cps (log, both arms) + effective_events/s (secondary, dashed)
    cw1 = _nscale(stats, "W1")
    cps_b = [c["baseline"]["cps"] for c in cw1]
    cps_t = [c["treatment"]["cps"] for c in cw1]
    eff_b = [c["baseline"]["effective_per_s"] for c in cw1]
    eff_t = [c["treatment"]["effective_per_s"] for c in cw1]
    ax1.set_yscale("log")
    ax1.plot(xs, cps_b, "o", color=BASE_C, lw=1.8, ms=7, label="baseline cps")
    ax1.plot(xs, cps_t, "s", color=TREAT_C, lw=1.8, ms=7, label="fixed cps")
    for x, v in zip(xs, cps_b):
        ax1.annotate("%.4g" % v, (x, v), textcoords="offset points", xytext=(0, 9),
                     ha="center", fontsize=7, color=BASE_C, clip_on=False)
    for x, v in zip(xs, cps_t):
        ax1.annotate("%.4g" % v, (x, v), textcoords="offset points", xytext=(0, 9),
                     ha="center", fontsize=7, color=TREAT_C, clip_on=False)
    ax1.set_ylim(0.008, 120)
    ax1.set_xticks(xs)
    ax1.set_xticklabels(["N=20", "N=50", "N=100"])
    ax1.set_ylabel("completed_turns/s (cps, log)", color=CPS_C)
    ax1.tick_params(axis="y", labelcolor=CPS_C)
    ax1b = ax1.twinx()
    ax1b.plot(xs, eff_b, "o", color="#9aa4ad", lw=1.2, ms=4, label="baseline eff (right)")
    ax1b.plot(xs, eff_t, "s", color=EFF_C, lw=1.2, ms=4, label="fixed eff (right)")
    ax1b.set_ylabel("effective_events/s (secondary)", color=EFF_C)
    ax1b.tick_params(axis="y", labelcolor=EFF_C)
    ax1b.spines.right.set_visible(True)
    ax1b.set_ylim(0, 140)
    ax1b.grid(False)
    _annot_collapsed(ax1, 2, cps_b[2], dx=-30, dy=46)
    ax1.set_title("W1 (fake) throughput vs N\ncps axis + effective (dashed, right)", fontsize=9)
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax1b.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, fontsize=7, frameon=False, loc="lower left")

    # Panel B: W2 cps only (real provider)
    cw2 = _nscale(stats, "W2")
    cps_b2 = [c["baseline"]["cps"] for c in cw2]
    cps_t2 = [c["treatment"]["cps"] for c in cw2]
    ax2.set_yscale("log")
    ax2.plot(xs, cps_b2, "o", color=BASE_C, lw=1.8, ms=7, label="baseline cps")
    ax2.plot(xs, cps_t2, "s", color=TREAT_C, lw=1.8, ms=7, label="fixed cps")
    for x, v in zip(xs, cps_b2):
        ax2.annotate("%.4g" % v, (x, v), textcoords="offset points", xytext=(0, 9),
                     ha="center", fontsize=7, color=BASE_C, clip_on=False)
    for x, v in zip(xs, cps_t2):
        ax2.annotate("%.4g" % v, (x, v), textcoords="offset points", xytext=(0, 9),
                     ha="center", fontsize=7, color=TREAT_C, clip_on=False)
    ax2.set_ylim(0.03, 60)
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["N=20", "N=50", "N=100"])
    ax2.set_ylabel("completed_turns/s (cps, log)", color=CPS_C)
    ax2.tick_params(axis="y", labelcolor=CPS_C)
    _annot_collapsed(ax2, 2, cps_b2[2], dx=-30, dy=46)
    ax2.legend(fontsize=7, frameon=False, loc="lower left")
    ax2.set_title("W2 (real deepseek-flash) throughput vs N\ncps axis only", fontsize=9)

    # Panel C: M3 lightweight RSS probe at N=20/50/100 (measured, separate)
    bvals = [m3["baseline"]["value"][str(n)] for n in ns]
    tvals = [m3["treatment"]["value"][str(n)] for n in ns]
    thr = [m3["threshold_mb"][str(n)] for n in ns]
    x = np.arange(3)
    ax3.bar(x - 0.19, bvals, width=0.36, color=BASE_C, label="baseline")
    ax3.bar(x + 0.19, tvals, width=0.36, color=TREAT_C, label="fixed")
    ax3.plot(x, thr, "k_", ms=15, mew=2, label="threshold")
    ax3.axhline(0, color="#888", lw=0.7)
    ax3.set_xticks(x)
    ax3.set_xticklabels(["N=%d" % n for n in ns])
    ax3.set_title("M3 mem/session (W1 lightweight probe)\nseparate from load sweep", fontsize=9)
    ax3.set_ylabel("MB/session (lower better)")
    ax3.legend(fontsize=7, frameon=False)

    fig.text(0.5, -0.02,
             "N=20 = mean of 3 reps (5 s steady window); N=50/100 = single rep each "
             "(steady window 20/30/60 s depending on case).\n"
             "SUPERSEDED_WINDOW_MISMATCH: these N=50/100 points used different steady "
             "windows across arms and were replaced by fig9 like-for-like data. "
             "Kept for traceability only; ratios are not extensibility claims.",
             ha="center", fontsize=7.5, color="#555")
    fig.text(0.5, 0.5, "SUPERSEDED_WINDOW_MISMATCH", ha="center", va="center",
             fontsize=22, color="#c0392b", alpha=0.16, rotation=18, weight="bold")
    save(fig, "fig2_n_sweep.png")


# ---------------------------------------------------------------------------
# Fig 3: M1 latency distributions (recorded samples + p50/p95)
# ---------------------------------------------------------------------------
def fig3(stats):
    m1 = stats["metrics"]["M1"]["workloads"]
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6))

    for ax, wl in zip(axes, ["W1", "W2"]):
        c = m1[wl]
        bs = np.array(c["baseline"]["reps"], float)
        ts = np.array(c["treatment"]["reps"], float)
        rng = np.random.default_rng(SEED + (0 if wl == "W1" else 1))
        xb = 0 + rng.uniform(-0.09, 0.09, len(bs))
        xt = 1 + rng.uniform(-0.09, 0.09, len(ts))
        ax.scatter(xb, bs, s=38, color=BASE_C, alpha=0.75, label="baseline samples")
        ax.scatter(xt, ts, s=38, color=TREAT_C, alpha=0.75, label="fixed samples")
        ax.hlines(c["baseline"]["p50_ms"], 0 - 0.26, 0 + 0.26, color="black", lw=2, label="p50")
        ax.hlines(c["treatment"]["p50_ms"], 1 - 0.26, 1 + 0.26, color="black", lw=2)
        ax.scatter([0], [c["baseline"]["p95_ms"]], marker="^", s=70, facecolor="none",
                   edgecolor="black", label="p95 (reported)")
        ax.scatter([1], [c["treatment"]["p95_ms"]], marker="^", s=70, facecolor="none",
                   edgecolor="black")
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["baseline", "fixed"])
        ax.set_ylabel("m1_ms (lower better)")
        ax.set_title("M1 latency (%s)  %d samples shown of %d"
                     % (wl, len(bs), c["baseline"]["samples_total"]), fontsize=9)
        ax.set_ylim(0, max(bs.max(), ts.max()) * 1.15)
        ax.legend(fontsize=7, frameon=False, loc="upper right")

    save(fig, "fig3_latency_distributions.png")


# ---------------------------------------------------------------------------
# Fig 4: bootstrap CI forest (ratio treat/base, log scale)
# ---------------------------------------------------------------------------
def fig4(stats):
    m1 = stats["metrics"]["M1"]["workloads"]
    m2 = stats["metrics"]["M2"]["workloads"]

    rows = []
    # M1 latency: ratio base/treat (faster factor). Use ratio treat/base <1 as speed-up.
    for wl in ["W1", "W2"]:
        c = m1[wl]
        b = np.array(c["baseline"]["reps"], float)
        t = np.array(c["treatment"]["reps"], float)
        lo, hi = ratio_ci(b, t)          # treat/base latency ratio (<1 = faster)
        rows.append(("M1 %s latency (treat/base, <1 faster)" % wl,
                     c["treatment"]["p50_ms"] / c["baseline"]["p50_ms"], lo, hi, "latency"))
    # M2 effective events: W1 only (W2 axis policy = cps; W2 eff stays in tables)
    c = m2["W1"]
    b = np.array(c["baseline"]["effective_per_s"]["values"], float)
    t = np.array(c["treatment"]["effective_per_s"]["values"], float)
    lo, hi = ratio_ci(b, t)
    rows.append(("M2 W1 effective_events (treat/base, >1 better)",
                 c["treatment"]["effective_per_s"]["mean"] / c["baseline"]["effective_per_s"]["mean"],
                 lo, hi, "throughput"))
    # M2 cps (both workloads)
    for wl in ["W1", "W2"]:
        c = m2[wl]
        b = np.array(c["baseline"]["completed_turns_per_s"]["values"], float)
        t = np.array(c["treatment"]["completed_turns_per_s"]["values"], float)
        lo, hi = ratio_ci(b, t)
        rows.append(("M2 %s cps (treat/base, >1 better)" % wl,
                     c["treatment"]["completed_turns_per_s"]["mean"] / c["baseline"]["completed_turns_per_s"]["mean"],
                     lo, hi, "cps"))

    fig, ax = plt.subplots(figsize=(10.4, 5.2))
    ys = np.arange(len(rows))[::-1]
    colors = {"latency": TREAT_C, "throughput": EFF_C, "cps": CPS_C}
    for y, (label, point, lo, hi, kind) in zip(ys, rows):
        ax.plot([lo, hi], [y, y], color=colors[kind], lw=2)
        ax.plot([point], [y], "o", color=colors[kind], ms=7)
        ax.text(hi, y + 0.16, "%.2fx  [%.2f, %.2f]" % (point, lo, hi),
                fontsize=8, color="#333", va="bottom")
    ax.axvline(1.0, color="black", lw=1, ls="--")
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8)
    ax.set_xscale("log")
    ax.set_xlabel("ratio (log scale); dashed line = 1.0 (no change)")
    ax.set_title("Bootstrap 95% CI of treatment/baseline ratios\n"
                 "(percentile, 10k resamples, seed 20261111)", fontsize=9)
    fig.text(0.5, -0.02, "Axis policy: W1 = cps + effective dual; W2 = cps "
                         "(W2 effective ratio 4.42x is tabulated, not forested). "
                         "N=50/100 omitted: single rep -> no CI (n=1).",
             ha="center", fontsize=7.5, color="#555")
    save(fig, "fig4_forest_ci.png")


# ---------------------------------------------------------------------------
# Fig 5: equivalence matrix (SEM fields + AEP invariants + M4 checks)
# ---------------------------------------------------------------------------
def fig5(stats):
    sem = stats["metrics"]["SEM"]
    aep = stats["metrics"]["AEP"]
    m4 = stats["metrics"]["M4"]

    sem_fields = ["seq_gapless_equal", "text_equal", "text_normalized_equal",
                  "terminal_equal", "event_types_equal", "tool_sequence_equal"]
    aep_keys = aep["checked_keys"]
    m4_checks = ["affected<=base", "fail_closed", "recovery_bounded", "total_sessions==4"]

    # rows: (label, {column: value}) ; value 1=pass/equal, 0.4=registered deviation, 0=fail
    rows = []
    for r in sem["reps"]:
        rows.append(("SEM r%d" % r["rep"],
                     {f: (1.0 if r["fields"].get(f) else 0.4) for f in sem_fields}))
    for arm in ["fixed", "adaptive"]:
        rows.append(("AEP " + arm,
                     {k: (1.0 if aep[arm]["values"].get(k) == "PASS" else 0.0) for k in aep_keys}))
    rows.append(("M4 checks", {
        "affected<=base": 1.0 if m4["treatment"]["affected_ratio"] <= m4["baseline"]["affected_ratio"] else 0.0,
        "fail_closed": 1.0 if m4["treatment"]["fail_closed"] else 0.0,
        "recovery_bounded": 1.0 if m4["treatment"]["recovery_bounded"] else 0.0,
        "total_sessions==4": 1.0 if m4["total_sessions_equal"] else 0.0,
    }))

    cols = sem_fields + aep_keys + m4_checks
    labels = [r[0] for r in rows]
    width = len(cols)
    padded = [[rows[i][1].get(c, np.nan) for c in cols] for i in range(len(rows))]

    fig, ax = plt.subplots(figsize=(14.2, 4.6))
    from matplotlib.colors import ListedColormap
    cmap = ListedColormap(["#c0392b", "#d68910", PASS_C])
    arr = np.array(padded, float)
    # map: 0->0 (fail), 0.4->1 (deviation), 1->2 (pass); nan stays masked
    disp = np.where(np.isnan(arr), np.nan, np.where(arr >= 1.0, 2, np.where(arr > 0, 1, 0)))
    masked = np.ma.masked_invalid(disp)
    ax.imshow(masked, cmap=cmap, vmin=-0.5, vmax=2.5, aspect="auto")
    ax.set_xticks(range(width))
    ax.set_xticklabels(cols, rotation=55, ha="right", fontsize=7)
    ax.set_yticks(range(len(padded)))
    ax.set_yticklabels(labels, fontsize=8)
    ax.set_title("Equivalence / invariant matrix  (green=PASS/equal, amber=registered deviation, red=FAIL, blank=N/A)",
                 fontsize=9)
    ax.grid(False)
    for i in range(len(padded)):
        for j in range(width):
            v = padded[i][j]
            if not np.isnan(v):
                txt = "P" if v >= 1.0 else ("D" if v > 0 else "F")
                ax.text(j, i, txt, ha="center", va="center", fontsize=7, color="white")
    save(fig, "fig5_equivalence_matrix.png")


# ---------------------------------------------------------------------------
# Fig 6: queue + resources + M4 recovery
# ---------------------------------------------------------------------------
def fig6(stats):
    m2 = stats["metrics"]["M2"]["workloads"]
    m4 = stats["metrics"]["M4"]

    fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(14.6, 4.5))

    # queue depth max
    x = np.arange(2)
    qb = [m2["W1"]["baseline"]["queue_depth_max"]["mean"], m2["W2"]["baseline"]["queue_depth_max"]["mean"]]
    qt = [m2["W1"]["treatment"]["queue_depth_max"]["mean"], m2["W2"]["treatment"]["queue_depth_max"]["mean"]]
    ax1.bar(x - 0.19, qb, width=0.36, color=BASE_C, label="baseline")
    ax1.bar(x + 0.19, qt, width=0.36, color=TREAT_C, label="fixed")
    for i in range(2):
        ax1.text(i - 0.19, qb[i], "%.1f" % qb[i], ha="center", va="bottom", fontsize=8)
        ax1.text(i + 0.19, qt[i], "%.1f" % qt[i], ha="center", va="bottom", fontsize=8)
    ax1.set_xticks(x)
    ax1.set_xticklabels(["W1", "W2"])
    ax1.set_ylim(0, 26)
    ax1.set_title("Queue depth max (closed loop N=20)", fontsize=9)
    ax1.set_ylabel("sessions in queue")
    ax1.legend(fontsize=7, frameon=False)

    # harness child RSS peak + available min
    res = {
        "W1 base": find_resources("baseline/fake_loop_r1"),
        "W1 fixed": find_resources("treatment_v2/fake_loop_r1"),
        "W2 base": find_resources("baseline/real_loop_r1"),
        "W2 fixed": find_resources("treatment_v2/real_loop_r1"),
    }
    rss, avail, lbl = [], [], []
    for k, p in res.items():
        if p:
            d = json.load(open(p, encoding="utf-8"))
            rss.append(d.get("child_rss_mb_max"))
            avail.append(d.get("avail_mb_min"))
            lbl.append(k)
    xx = np.arange(len(lbl))
    colors = [BASE_C if "base" in l else TREAT_C for l in lbl]
    ax2.bar(xx, rss, color=colors, width=0.6)
    for i, v in enumerate(rss):
        ax2.text(i, v, "%.0f" % v, ha="center", va="bottom", fontsize=8)
    ax2.set_xticks(xx)
    ax2.set_xticklabels(lbl, rotation=20, ha="right", fontsize=7)
    ax2.set_title("Harness child peak RSS\n(different process archs; not M3)", fontsize=9)
    ax2.set_ylabel("MB")

    # M4 recovery elapsed + affected
    rec = [m4["baseline"]["recovery_elapsed_ms"], m4["treatment"]["recovery_elapsed_ms"]]
    ax3.bar([0, 1], rec, color=[BASE_C, TREAT_C], width=0.55)
    for i, v in enumerate(rec):
        ax3.text(i, v, "%d ms" % v, ha="center", va="bottom", fontsize=8)
    ax3.set_xticks([0, 1])
    ax3.set_xticklabels(["baseline", "fixed"])
    ax3.set_title("M4 recovery time (bounded, deadline 30s)", fontsize=9)
    ax3.set_ylabel("ms")
    ax3.set_ylim(0, max(rec) * 1.3)

    save(fig, "fig6_queue_resources.png")


# ---------------------------------------------------------------------------
# Fig 7: AEP ablation fixed vs adaptive
# ---------------------------------------------------------------------------
def fig7(stats, ablation):
    keys = stats["metrics"]["AEP"]["checked_keys"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.6))

    # invariant pass matrix
    fixed = [1 if stats["metrics"]["AEP"]["fixed"]["values"].get(k) == "PASS" else 0 for k in keys]
    adapt = [1 if stats["metrics"]["AEP"]["adaptive"]["values"].get(k) == "PASS" else 0 for k in keys]
    y = np.arange(len(keys))
    ax1.barh(y - 0.19, fixed, height=0.36, color=EFF_C, label="fixed")
    ax1.barh(y + 0.19, adapt, height=0.36, color=CPS_C, label="adaptive")
    ax1.set_yticks(y)
    ax1.set_yticklabels(keys, fontsize=8)
    ax1.set_xlim(0, 1.15)
    ax1.set_xlabel("1 = PASS")
    ax1.set_title("AEP invariants: fixed vs adaptive (9/9 both)", fontsize=9)
    ax1.legend(fontsize=8, frameon=False)

    # elapsed + drain latency
    elapsed = [ablation["timing"]["elapsed_s"]["fixed"], ablation["timing"]["elapsed_s"]["adaptive"]]
    ax2.bar([0, 1], elapsed, color=[EFF_C, CPS_C], width=0.55)
    for i, v in enumerate(elapsed):
        ax2.text(i, v, "%.2f s" % v, ha="center", va="bottom", fontsize=8)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["fixed", "adaptive"])
    ax2.set_ylim(0, max(elapsed) * 1.3)
    ax2.set_title("AEP bundle elapsed (n=1; no perf claim)", fontsize=9)
    ax2.set_ylabel("seconds")

    save(fig, "fig7_ablation_aep.png")


# ---------------------------------------------------------------------------
# Fig 8: capacity fix, dual axis (cps + n_shards), Tier A vs Tier B colours.
# Tier A = same-params baseline/fixed (warmup 1 s); Tier B = A0 steady (15 s).
# covers_n is annotated on every Tier A point; STALL units are never drawn as 0.
# ---------------------------------------------------------------------------
def _lfl(stats, wl):
    return stats["metrics"]["N_SCALE_LFL"]["workloads"][wl]["cells"]


def fig8(stats):
    cap = stats["metrics"]["CAPACITY_FIX_LFL"]
    ta = {}
    for c in cap["tier_a"]["pairs"]:
        ta.setdefault(c["workload"], {})[c["n"]] = c
    ta_meta = {(c["workload"], c["n"]): c for c in cap["tier_a"]["cells"]
               if c["arm"] == "fixed"}
    tb = {}
    for c in cap["tier_b"]["measured"]:
        tb.setdefault(c["workload"], {})[c["n"]] = c
    tb_stall = {c["workload"] for c in cap["tier_b"]["stall"]
                if c.get("n") == 50}

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 5.2))
    for ax, wl in zip(axes, ["W1", "W2"]):
        ns = [50, 100]
        xa = np.arange(2)
        xb = xa + 2.35
        base = [ta[wl][n]["baseline_cps"] for n in ns]
        fixed = [ta[wl][n]["fixed_cps"] for n in ns]
        shards_a = [ta_meta[(wl, n)]["n_shards"] for n in ns]
        capa = [ta_meta[(wl, n)]["capacity"] for n in ns]

        ax.set_yscale("log")
        ax.plot(xa, base, "o", color=BASE_C, lw=1.5, ms=7, label="Tier A baseline cps")
        ax.plot(xa, fixed, "s", color=TREAT_C, lw=1.9, ms=8, label="Tier A A0 cps (warmup 1 s)")
        for x, vb, vt, sh, cp in zip(xa, base, fixed, shards_a, capa):
            ax.annotate("%.3f" % vt, (x, vt), textcoords="offset points", xytext=(0, 8),
                        ha="center", fontsize=8, color=TREAT_C, clip_on=False)
            ax.annotate("%.3f" % vb, (x, vb), textcoords="offset points", xytext=(0, -14),
                        ha="center", fontsize=8, color=BASE_C, clip_on=False)
            ax.annotate("%d shards / cap %d\ncovers_n=true" % (sh, cp), (x, 0.012),
                        ha="center", fontsize=6.8, color="#444",
                        bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="#bbb", lw=0.5))

        xs_b, cps_b, shards_b = [], [], []
        for n, x in zip(ns, xb):
            if wl in tb_stall and n == 50:
                ax.text(x, 0.02, "STALL\nUNDECIDABLE", ha="center", va="bottom",
                        fontsize=7.5, color=FAIL_C, rotation=90,
                        bbox=dict(boxstyle="round,pad=0.2", fc="#fdecea", ec=FAIL_C, lw=0.6))
                continue
            r = tb[wl][n]
            xs_b.append(x)
            cps_b.append(r["cps"])
            shards_b.append(r["n_shards"])
        if xs_b:
            ax.plot(xs_b, cps_b, "^", color=BOTH_C, lw=1.9, ms=9,
                    label="Tier B A0 cps (warmup 15 s)")
            for x, v in zip(xs_b, cps_b):
                ax.annotate("%.3f" % v, (x, v), textcoords="offset points", xytext=(0, 9),
                            ha="center", fontsize=8, color=BOTH_C, clip_on=False)

        ax.set_xticks(list(xa) + list(xb))
        ax.set_xticklabels(["A N=%d" % ns[0], "A N=%d" % ns[1],
                            "B N=%d" % ns[0], "B N=%d" % ns[1]])
        ax.set_ylim(0.008, 90)
        ax.set_xlim(-0.45, 3.75)
        ax.set_ylabel("completed_turns/s (cps, log)", color=CPS_C)
        ax.tick_params(axis="y", labelcolor=CPS_C)
        ax.axvline(1.55, color="#bbb", lw=0.8, ls=":")

        ax2 = ax.twinx()
        ax2.plot(xa, shards_a, "s", color="#8e44ad", lw=1.4, ms=6,
                 label="Tier A n_shards (right)")
        if xs_b and shards_b:
            ax2.plot(xs_b, shards_b, "^", color="#b07cc6", lw=1.4, ms=7,
                     label="Tier B n_shards (right)")
        for x, sh in zip(xa, shards_a):
            ax2.annotate("%d" % sh, (x, sh), textcoords="offset points", xytext=(11, 0),
                         ha="left", fontsize=7.5, color="#8e44ad")
        for x, sh in zip(xs_b, shards_b):
            ax2.annotate("%d" % sh, (x, sh), textcoords="offset points", xytext=(11, 0),
                         ha="left", fontsize=7.5, color="#b07cc6")
        ax2.set_ylim(0, 12)
        ax2.set_ylabel("n_shards (right axis)", color="#8e44ad")
        ax2.tick_params(axis="y", labelcolor="#8e44ad")
        ax2.spines.right.set_visible(True)
        ax2.grid(False)

        ax.set_title("%s capacity: shard count vs cps\n"
                     "Tier A baseline collapses; Tier B warm plateau" % wl, fontsize=9)
        h1, l1 = ax.get_legend_handles_labels()
        h2, l2 = ax2.get_legend_handles_labels()
        ax.legend(h1 + h2, l1 + l2, fontsize=6.5, loc="upper left",
                  frameon=True, facecolor="white", framealpha=0.85, edgecolor="#cccccc")
    fig.text(0.5, -0.05,
             "Tier A (warmup 1 s): 8 units, identical 45 s params, all PASS. Tier B "
             "(warmup 15 s): A0 steady, W2 N=50 = STALL (UNDECIDABLE). n_shards 5->8, "
             "capacity 80->128, covers_n=true. A0 cps plateaus (8.8-37 cps depending on "
             "warmup/workload) -> no extensibility claim.",
             ha="center", fontsize=7.2, color="#555")
    save(fig, "fig8_scale_capacity.png")


# ---------------------------------------------------------------------------
# Fig 10: shard-fix ledger — blocking SHARD_DOWN 200 -> 0 + failure composition.
# Left: previous round per-degraded-case HTTP errors (200; 166/175 are
# SHARD_DOWN) vs current blocking shard-down cases (0) and non-blocking 409s.
# Right: residual failure composition stacked by tier (blocking = 0).
# ---------------------------------------------------------------------------
def fig10(stats):
    cap = stats["metrics"]["CAPACITY_FIX_LFL"]
    sf = cap["shard_fix"]
    fc = cap["failure_composition"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 4.8))

    labels = ["prev round\nHTTP errors / degraded case",
              "current\nblocking shard-down",
              "current\ntransient 409 (non-blocking)"]
    vals = [sf["prev_http_errors_per_case"], sf["blocking_shard_down"],
            fc["transient_409"]]
    colors = [FAIL_C, PASS_C, DEV_C]
    ax1.bar([0, 1, 2], vals, color=colors, width=0.55)
    for x, v in zip([0, 1, 2], vals):
        ax1.text(x, v, "%d" % v, ha="center", va="bottom", fontsize=10, weight="bold")
    ax1.set_xticks([0, 1, 2])
    ax1.set_xticklabels(labels, fontsize=7.5)
    ax1.set_ylim(0, max(vals) * 1.32)
    ax1.set_ylabel("count")
    ax1.set_title("Blocking SHARD_DOWN removed: 200/case -> 0 blocking\n"
                  "(prev breakdown 166/200 N=50, 175/200 N=100)", fontsize=9)
    ax1.axhline(0, color="#888", lw=0.7)

    comp_keys = ["transient_409", "not_ready_503", "client_10048", "other"]
    comp_labels = ["transient 409 SHARD_DOWN", "EUREKA_NOT_READY 503",
                   "client WinError 10048 (D-T2 instrument)", "other"]
    comp_colors = [DEV_C, "#8e6bbf", FAIL_C, GREY]
    tiers = ["tier_a", "tier_b"]
    tier_labels = ["Tier A (warmup 1 s)", "Tier B (warmup 15 s)"]
    bottoms = np.zeros(len(tiers))
    for key, lab, col in zip(comp_keys, comp_labels, comp_colors):
        vals = np.array([fc["by_tier"][t][key] for t in tiers], float)
        ax2.bar([0, 1], vals, bottom=bottoms, color=col, width=0.5, label=lab)
        bottoms += vals
    for x, tot in zip([0, 1], bottoms):
        ax2.text(x, tot + 8, "blocking=0\n%d residual" % int(tot), ha="center",
                 va="bottom", fontsize=8)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(tier_labels, fontsize=8)
    ax2.set_ylabel("error lines (raw detail.errors)")
    ax2.set_ylim(0, bottoms.max() * 1.32)
    ax2.set_title("Residual failure composition (blocking shard-down = 0)\n"
                  "instrument/startup failures, not capacity", fontsize=9)
    ax2.legend(fontsize=7, frameon=False, loc="upper right")

    fig.text(0.5, -0.05,
             "200 = previous round's HTTP errors per degraded W2 case (166/200 and "
             "175/200 were EUREKA_SHARD_DOWN). 0 = current blocking shard-down cases. "
             "Residual 503/10048/409 lines are startup-window and client port "
             "exhaustion (D-T2 instrument); they do not abort a case.",
             ha="center", fontsize=7.2, color="#555")
    save(fig, "fig10_shard_fix.png")


# ---------------------------------------------------------------------------
# Fig 9: like-for-like N scale only (this round); old e2b/scale points excluded.
# ---------------------------------------------------------------------------
def fig9(stats):
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.9), sharey=True)
    for ax, wl in zip(axes, ["W1", "W2"]):
        cells = _lfl(stats, wl)
        ns = [c["n"] for c in cells]
        xs = np.arange(len(ns))
        base = [c["baseline"]["cps"] for c in cells]
        treat = [c["treatment"]["cps"] for c in cells]
        ax.set_yscale("log")
        ax.plot(xs, treat, "s-", color=TREAT_C, lw=1.8, ms=8, label="A0 fixed cps")
        ax.plot(xs, base, "o-", color=BASE_C, lw=1.6, ms=7, label="baseline cps")
        for x, vb, vt, c in zip(xs, base, treat, cells):
            ax.annotate("%.3f" % vt, (x, vt), textcoords="offset points", xytext=(0, 9),
                        ha="center", fontsize=8, color=TREAT_C)
            ax.annotate("%.3f" % vb, (x, vb), textcoords="offset points", xytext=(0, -15),
                        ha="center", fontsize=8, color=BASE_C)
            flags = []
            if c["baseline_collapsed"]:
                flags.append("collapsed")
            if c["baseline_floor"]:
                flags.append("floor")
            if flags:
                ax.annotate(" / ".join(flags), (x, vb), textcoords="offset points",
                            xytext=(0, -30), ha="center", fontsize=7, color=FAIL_C,
                            clip_on=False)
            ax.annotate("x%.1f" % (c["ratio"] or 0), (x, (vb * vt) ** 0.5),
                        ha="center", fontsize=8, color="#555",
                        bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#bbb", lw=0.6))
        ax.set_xticks(xs)
        ax.set_xticklabels(["N=%d" % n for n in ns])
        ax.set_xlim(-0.4, len(ns) - 0.6)
        ax.set_ylim(0.006, 80)
        ax.set_ylabel("completed_turns/s (cps, log)", color=CPS_C)
        ax.tick_params(axis="y", labelcolor=CPS_C)
        ax.set_title("%s like-for-like N scale (only this round)\n"
                     "same 45 s params; ratio denominator-flagged" % wl, fontsize=9)
        ax.legend(fontsize=7, loc="upper center", frameon=True, ncol=2,
                  facecolor="white", framealpha=0.85, edgecolor="#cccccc")
    fig.text(0.5, -0.03,
             "Only e2b/scale_lfl/** (this round). Old e2b/scale/** is "
             "SUPERSEDED_WINDOW_MISMATCH and is excluded here. "
             "No cross-N extrapolation; no exceed claim.",
             ha="center", fontsize=7.5, color="#555")
    save(fig, "fig9_lfl_n_scale.png")


def main():
    stats = load("stats", "e2b_stats.json")
    ablation = load("stats", "e2b_ablation.json")
    fig1(stats)
    fig2(stats)
    fig3(stats)
    fig4(stats)
    fig5(stats)
    fig6(stats)
    fig7(stats, ablation)
    fig8(stats)
    fig9(stats)
    fig10(stats)
    print("charts done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

