# -*- coding: utf-8 -*-
"""R17+ report generator: reads R17PLUS_DATA.json, writes 5 charts + self-contained HTML + MD.

Constraints:
  * no network / no CDN / no external JS; PNG embedded as base64.
  * A4 print friendly.
  * Must NOT contain the forbidden four-character marketing phrase; use 整体效果 / 技术归因.
"""
from __future__ import annotations

import base64
import csv
import io
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
CHARTS = os.path.join(HERE, "charts")
os.makedirs(CHARTS, exist_ok=True)

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

C_OLD = "#c0392b"
C_NEW = "#2e6fb7"
C_P5 = "#1f9d55"
C_GREY = "#95a5a6"
C_BAND = "#bdc3c7"


def load():
    with open(os.path.join(HERE, "R17PLUS_DATA.json"), encoding="utf-8") as fh:
        return json.load(fh)


def save(fig, name):
    path = os.path.join(CHARTS, name)
    fig.savefig(path, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def _p50(pt):
    return pt.get("d_total_p50")


def fig1(data):
    order = ["R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
             "R11", "R12-off", "R12-on", "R13", "R13.5-old", "R13.5-new",
             "R14.5", "R15.5e", "R15.5g", "R15.5f", "R17-P5"]
    labels = ["R1", "R2", "R3*", "R4", "R5", "R6", "R7", "R8", "R9", "R10",
              "R11", "R12\noff", "R12\non", "R13", "R13.5\nold", "R13.5\nnew",
              "R14.5", "R15.5e", "R15.5g", "R15.5f", "R17\nP5"]
    by_id = {p["id"]: p for p in data["child_stop"]}
    fig, ax = plt.subplots(figsize=(13.5, 6.2))
    # phase bands
    for x0, x1, lab, col in [
        (0.5, 3.5, "pre-O1\n(R1–R3)", "#d5d8dc"),
        (3.5, 5.5, "post-O1\n(R4–R5)", "#f5cba7"),
        (5.5, 16.5, "N++ / 优化\n(R6–R13.5)", "#d6e4f0"),
        (16.5, 17.5, "回归", "#f5b7b1"),
        (17.5, 20.5, "R15 修复", "#d4e6f1"),
        (20.5, 21.5, "R17 P5", "#abebc6"),
    ]:
        ax.axvspan(x0, x1, color=col, alpha=0.45, zorder=0)
        ax.text((x0 + x1) / 2, 2190, lab, ha="center", va="top", fontsize=7.5, color="#555")
    xs = list(range(1, len(order) + 1))
    ys = [_p50(by_id[i]) for i in order]
    for x, y, i in zip(xs, ys, order):
        p = by_id[i]
        if y is None:
            continue
        if i == "R17-P5":
            color, mk, ms = C_P5, "*", 21
        elif i in ("R1", "R2", "R3"):
            color, mk, ms = "#7f8c8d", "o", 8
        elif i in ("R4", "R5"):
            color, mk, ms = "#d68910", "o", 8
        elif i in ("R14.5",):
            color, mk, ms = "#e74c3c", "o", 9
        elif i in ("R6", "R7", "R8", "R9", "R10", "R11", "R12-off", "R12-on", "R13", "R13.5-old"):
            color, mk, ms = C_OLD, "o", 8
        else:
            color, mk, ms = C_NEW, "o", 8
        if i == "R3":  # same pooled sample as R2 -> hollow
            ax.plot([x], [y], marker="o", mfc="white", mec=color, mew=1.6,
                    markersize=ms, zorder=4, linestyle="None")
        else:
            ax.plot([x], [y], marker=mk, color=color, markersize=ms, zorder=4,
                    linestyle="None")
        if p.get("d_total_p95"):
            ax.vlines(x, y, p["d_total_p95"], color=color, alpha=0.35, lw=2, zorder=2)
            ax.plot([x, x], [p["d_total_p95"], p["d_total_p95"]], marker="_",
                    color=color, alpha=0.5, markersize=8)
        if p.get("n"):
            ax.annotate("n=%s" % p["n"], (x, y), textcoords="offset points",
                        xytext=(0, 9), ha="center", fontsize=6.4, color="#666")
    ax.plot(xs, ys, color="#7f8c8d", lw=1.4, alpha=0.7, zorder=1)
    # R2/R3 same pooled sample: dashed connector + note
    ax.plot([2, 3], [ys[1], ys[2]], color="#7f8c8d", lw=1.0, ls="--", alpha=0.9, zorder=2)
    ax.annotate("R2 = R3\n同一 pooled 样本", (2.5, ys[1]), textcoords="offset points",
                xytext=(0, -26), ha="center", fontsize=7.2, color="#444",
                bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#ccc", alpha=0.9))
    ann = {
        "R1": ("pre-O1 1553.3", 22),
        "R13.5-old": ("417.6", -26),
        "R13.5-new": ("352.1", 26),
        "R14.5": ("回归 1192.4", 18),
        "R17-P5": ("P5 207.3", 24),
    }
    for i, (txt, dy) in ann.items():
        x = xs[order.index(i)]
        y = by_id[i]["d_total_p50"]
        ax.annotate(txt, (x, y), textcoords="offset points", xytext=(0, dy),
                    ha="center", fontsize=7.8, color="#333",
                    bbox=dict(boxstyle="round,pad=0.2", fc="white", ec="#ccc", alpha=0.85))
    # cliff R9 -> R10
    ax.annotate("采集栈换代断崖\nR9 753.4 → R10 363.4",
                (9.5, 560), ha="center", fontsize=8, color="#8e44ad",
                bbox=dict(boxstyle="round,pad=0.25", fc="#f4ecf7", ec="#bb8fce", alpha=0.95))
    ax.plot([9, 10], [by_id["R9"]["d_total_p50"], by_id["R10"]["d_total_p50"]],
            color="#8e44ad", lw=1.2, ls=":", alpha=0.9, zorder=3)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=7.6, rotation=0)
    ax.set_ylabel("D_total p50 (ms)")
    ax.set_title("Fig1 · child-stop D_total p50（R1–R17，语义对齐；竖线=到 p95，n=样本数）", fontsize=11)
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, 2250)
    ax.text(0.99, 0.02,
            "读图：R1–R9 为早期采集代（pre-O1/post-O1/N++ early），与当前栈语义对齐；R2 2.08s → R10 0.36s 断崖；R14.5 回归 1.19s；P5 207.3ms。",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7.6, color="#555")
    fig.text(0.01, -0.02,
             "来源：R1–R13 见 f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv；R13.5+ 见各轮报告。R3* 与 R2 同一 pooled 样本（不新增）。",
             fontsize=7.2, color="#777")
    return save(fig, "fig1_child_stop_curve.png")


def fig2(data):
    by_id = {p["id"]: p for p in data["root_stop"]}
    old = by_id["R17-O-R-13n"]
    ten = by_id.get("R17-O-R-10n", {})
    news = [by_id[k] for k in ("R17-V13", "R17-V14", "R17-V15", "R17-V16")]
    fig, ax = plt.subplots(figsize=(11.8, 5.9))
    xs = [1, 2, 3, 4]
    for x, p in zip(xs, news):
        y = _p50(p)
        is_main = p["id"] == "R17-V16"
        color = C_P5 if is_main else C_NEW
        ax.plot([x], [y], marker="o", color=color, markersize=11 if is_main else 8,
                linestyle="None", zorder=4)
        if p.get("d_total_p95"):
            ax.vlines(x, y, p["d_total_p95"], color=color, alpha=0.35, lw=2, zorder=2)
            ax.plot([x, x], [p["d_total_p95"]] * 2, marker="_", color=color,
                    alpha=0.5, markersize=9)
        n = p.get("n")
        ax.annotate("n=%s" % n if n is not None else "", (x, y),
                    textcoords="offset points", xytext=(0, 12), ha="center",
                    fontsize=7, color="#555")
        ax.annotate("%.1f" % y, (x, y), textcoords="offset points",
                    xytext=(0, 26 if is_main else -20), ha="center", fontsize=7.4,
                    color="#333", bbox=dict(boxstyle="round,pad=0.18", fc="white",
                                            ec="#ccc", alpha=0.85))
    ax.plot(xs, [_p50(p) for p in news], color=C_NEW, lw=1.4, ls="--", alpha=0.7, zorder=1)
    # old 13n: semantic-invalid diagnostic (grey X, NOT connected / NOT compared)
    y_old = old["d_total_p50"]
    ax.plot([0], [y_old], marker="x", color="#7f8c8d", markersize=13, mew=2.2,
            linestyle="None", zorder=5)
    ax.annotate("旧核 13n 808.2\nsemantic INVALID\n(root DOM cancelled / waiting_children;\nnode_terminal=null)\n不连线、不参与比较",
                (0, y_old), textcoords="offset points", xytext=(6, -62), ha="center",
                fontsize=6.9, color="#666",
                bbox=dict(boxstyle="round,pad=0.25", fc="#f2f3f4", ec="#bdc3c7", alpha=0.96))
    # 10n O-R n=1 diagnostic
    if isinstance(ten.get("d_total_p50"), (int, float)):
        ax.plot([5], [ten["d_total_p50"]], marker="D", mfc="white", mec="#8e44ad",
                mew=1.8, markersize=10, linestyle="None", zorder=5)
        ax.annotate("10n O-R n=1\n1152.1（diagnostic）", (5, ten["d_total_p50"]),
                    textcoords="offset points", xytext=(0, 18), ha="center",
                    fontsize=7, color="#6c3483",
                    bbox=dict(boxstyle="round,pad=0.22", fc="#f5eef8", ec="#bb8fce", alpha=0.95))
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.set_xticklabels(["旧核 13n\nINVALID", "新核 V13\n(n=5)", "新核 V14\n(n=9)",
                        "新核 V15\n(n=4)", "新核 V16\n(n=21)", "10n O-R\n(n=1, diag)"],
                       fontsize=8)
    ax.set_ylabel("D_total p50 (ms)")
    ax.set_title("Fig2 · root-stop：新核各点 + 旧核诊断点（13n 语义无效，不作对照）", fontsize=11)
    ax.grid(axis="y", alpha=0.25)
    ax.set_ylim(0, 1900)
    ax.text(0.02, 0.97,
            "根终止旧/新同语义对照：NOT_ESTABLISHED\n"
            "13n 为 root DOM 早翻，非 root terminal；10n 仅 n=1 diagnostic；需重跑 R17+ O-R。",
            transform=ax.transAxes, va="top", ha="left", fontsize=7.4, color="#7b241c",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fdedec", ec="#e6b0aa", alpha=0.96))
    ax.text(0.99, 0.02,
            "读图：新核 V16 1179.6ms（n=21）为主值；旧核 13n 808.2 语义无效，仅诊断灰点。",
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7.6, color="#555")
    fig.text(0.01, -0.02,
             "来源：新核各轮报告；旧核 13n 见 runs/OR_N21_13node（activity=waiting_children/node_terminal=null）；10n 见 runs/OR_N21_10N/BLOCKED.json。",
             fontsize=7.1, color="#777")
    return save(fig, "fig2_root_stop_curve.png")


def fig3(data):
    a = data["attribution"]
    old = a["child_p50"]["old"]["value"]
    new = a["child_p50"]["new_same_era"]["value"]
    p5 = a["child_p50"]["new_ui_strategy"]["value"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.15]})
    labels = ["旧核基线", "新核同代", "R17 当前"]
    vals = [old, new, p5]
    colors = [C_OLD, C_NEW, C_P5]
    bars = ax1.bar(labels, vals, color=colors, width=0.55)
    tops = ["417.6", "352.1\n(−15.7%)", "207.3\n(−50.4%)"]
    for b, t in zip(bars, tops):
        ax1.text(b.get_x() + b.get_width() / 2, b.get_height() + 8, t,
                 ha="center", va="bottom", fontsize=9)
    ax1.set_ylabel("D_total p50 (ms)")
    ax1.set_ylim(0, 500)
    ax1.set_title("左：三柱对比（child-stop，p50）", fontsize=10)
    ax1.grid(axis="y", alpha=0.25)
    # waterfall
    ax2.bar(["旧核"], [old], bottom=[0], color=C_OLD, width=0.55)
    ax2.bar(["核同代"], [-(old - new)], bottom=[new], color=C_NEW, width=0.55)
    ax2.bar(["UI/策略"], [-(new - p5)], bottom=[p5], color=C_P5, width=0.55)
    ax2.plot([0.275, 0.725], [old, old], color="#999", lw=0.8, ls="--")
    ax2.plot([1.275, 1.725], [new, new], color="#999", lw=0.8, ls="--")
    ax2.text(0, old + 10, "417.6", ha="center", fontsize=9)
    ax2.text(1, old - 12, "−65.5ms / −15.7点", ha="center", fontsize=8, color=C_NEW)
    ax2.text(2, new - 12, "−144.8ms / −34.7点", ha="center", fontsize=8, color=C_P5)
    ax2.text(2, p5 + 10, "207.3", ha="center", fontsize=9)
    ax2.set_ylim(0, 500)
    ax2.set_ylabel("D_total p50 (ms)")
    ax2.set_title("右：瀑布（p50 近似，不用于逐样本恒等式）", fontsize=10)
    ax2.grid(axis="y", alpha=0.25)
    fig.suptitle("Fig3 · 旧 vs 新总差距与技术归因（child-stop）", fontsize=11)
    fig.text(0.01, -0.03,
             "读图：核同代贡献约 16 个点，UI/harness/策略贡献约 35 个点，合计约 50.4 个点。"
             " 来源：R13.5 B-old / B-new / R17-P5。", fontsize=7.8, color="#666")
    return save(fig, "fig3_old_vs_new_gap.png")


def fig4(data):
    by_id = {p["id"]: p for p in data["root_stop"]}
    old = by_id["R17-O-R-13n"]
    v16 = by_id["R17-V16"]
    ten = by_id.get("R17-O-R-10n") or {}
    new_p50, new_p95, n_new = v16["d_total_p50"], v16.get("d_total_p95"), v16.get("n")
    fig, ax = plt.subplots(figsize=(8.6, 5.6))
    ax.bar(["新核 V16\n(n=%s)" % n_new], [new_p50], color=C_P5, width=0.5)
    ax.errorbar([0], [new_p50], yerr=[[0], [(new_p95 - new_p50) if new_p95 else 0]],
                fmt="none", ecolor="#555", capsize=6, lw=1.4)
    ax.text(0, new_p50 + 22, "%.1f ms" % new_p50, ha="center", fontsize=10.5, fontweight="bold")
    if new_p95:
        ax.text(0, new_p95 + 45, "p95 %.1f" % new_p95, ha="center", fontsize=7.6, color="#555")
    # 10n n=1 diagnostic hollow point
    if isinstance(ten.get("d_total_p50"), (int, float)):
        ax.plot([1], [ten["d_total_p50"]], marker="D", mfc="white", mec="#8e44ad",
                mew=1.8, markersize=10, linestyle="None", zorder=5)
        ax.annotate("10n O-R n=1\n1152.1（diagnostic，不作柱/Δ）", (1, ten["d_total_p50"]),
                    textcoords="offset points", xytext=(0, 18), ha="center", fontsize=7.2,
                    color="#6c3483",
                    bbox=dict(boxstyle="round,pad=0.22", fc="#f5eef8", ec="#bb8fce", alpha=0.95))
    # 13n semantic-invalid grey marker (no bar, no delta)
    ax.plot([-1], [old["d_total_p50"]], marker="x", color="#7f8c8d", markersize=13,
            mew=2.2, linestyle="None", zorder=5)
    ax.annotate("旧核 13n 808.2\nsemantic INVALID\n(root DOM cancelled/\nwaiting_children;\nnode_terminal=null)",
                (-1, old["d_total_p50"]), textcoords="offset points", xytext=(0, -56),
                ha="center", fontsize=6.9, color="#666",
                bbox=dict(boxstyle="round,pad=0.25", fc="#f2f3f4", ec="#bdc3c7", alpha=0.96))
    ax.set_xticks([-1, 0, 1])
    ax.set_xticklabels(["旧核 13n\nINVALID", "新核 V16\n(n=%s)" % n_new,
                        "10n O-R\n(n=1, diag)"], fontsize=8)
    ax.set_ylim(0, max(1700, new_p50 * 1.5))
    ax.set_ylabel("D_total p50 (ms)")
    ax.set_title("Fig4 · root 终止对照：NOT_ESTABLISHED（新核 V16 主值 + 旧核诊断点）", fontsize=11)
    ax.text(0.02, 0.97,
            "根终止旧/新同语义对照未建立。旧核 13n 808.2 是 root DOM 早翻，不是根终止；\n"
            "10n n=1 1152.1 仅诊断；需重跑 R17+ O-R，不能用 808.2 替代。",
            transform=ax.transAxes, va="top", ha="left", fontsize=7.4, color="#7b241c",
            bbox=dict(boxstyle="round,pad=0.3", fc="#fdedec", ec="#e6b0aa", alpha=0.96))
    ax.grid(axis="y", alpha=0.25)
    fig.text(0.01, -0.02,
             "读图：新核 V16 1179.6ms（n=21，p95 1357.7）为唯一主值；旧核两点均不作根终止对照，且不计算 Δ。",
             fontsize=7.4, color="#666")
    return save(fig, "fig4_root_old_vs_new.png")


def b64(path):
    with open(path, "rb") as fh:
        return "data:image/png;base64," + base64.b64encode(fh.read()).decode("ascii")


def fmt(v, nd=1):
    return "—" if v is None else f"{v:.{nd}f}"


def data_rows(data):
    rows = []
    for p in data["child_stop"] + data["root_stop"]:
        rows.append({
            "轮次": p["round"], "scope": p["scope"], "臂": p["arm"], "核": p["kernel"],
            "策略": p["strategy"], "p50": fmt(p.get("d_total_p50")),
            "p95": fmt(p.get("d_total_p95")), "n": p.get("n") if p.get("n") is not None else "—",
            "来源": p["source"],
            "headline": "是" if p.get("headline") else "否",
        })
    return rows


def table_html(rows):
    head = [("轮次", "轮次"), ("scope", "scope"), ("臂", "臂"), ("核", "核"), ("策略", "策略"),
            ("D_total p50", "p50"), ("p95", "p95"), ("n", "n"), ("来源", "来源"),
            ("headline", "headline")]
    th = "".join(f"<th>{label}</th>" for label, _ in head)
    body = ""
    for r in rows:
        cls = ' class="hl"' if r["headline"] == "是" else ""
        body += ("<tr%s>" % cls) + "".join(
            f"<td>{r[key]}</td>" for _, key in head) + "</tr>"
    return f'<table class="dt"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def build_html(data):
    paths = {k: os.path.join(CHARTS, k) for k in [
        "fig1_child_stop_curve.png", "fig2_root_stop_curve.png",
        "fig3_old_vs_new_gap.png", "fig4_root_old_vs_new.png"]}
    imgs = {k: b64(v) for k, v in paths.items()}
    rows = data_rows(data)
    a = data["attribution"]
    seg = {s["name"]: s for s in a["segments"]}
    comp = a["components_child_p50"]

    css = """
    :root{--old:#c0392b;--new:#2e6fb7;--p5:#1f9d55;--ink:#222;--mut:#666;--line:#e3e6ea}
    *{box-sizing:border-box}
    body{margin:0;background:#f6f7f9;color:var(--ink);
         font-family:'Microsoft YaHei','SimHei',-apple-system,Segoe UI,Arial,sans-serif;
         font-size:14px;line-height:1.65}
    .page{max-width:1040px;margin:18px auto;background:#fff;padding:34px 40px;
          box-shadow:0 1px 6px rgba(0,0,0,.08);border-radius:6px}
    h1{font-size:25px;margin:0 0 6px}
    h2{font-size:18px;margin:30px 0 10px;border-left:5px solid var(--new);padding-left:10px}
    h3{font-size:15px;margin:18px 0 6px}
    .sub{color:var(--mut);font-size:12.5px;margin-bottom:18px}
    .hero{display:flex;gap:14px;flex-wrap:wrap;margin:18px 0}
    .kpi{flex:1;min-width:170px;border:1px solid var(--line);border-radius:8px;padding:14px 16px;background:#fbfcfd}
    .kpi .big{font-size:30px;font-weight:700;letter-spacing:.3px}
    .kpi .lbl{font-size:12px;color:var(--mut)}
    .kpi.good .big{color:var(--p5)}
    .kpi.info .big{color:var(--new)}
    .kpi.warn .big{color:var(--old);font-size:20px}
    .callout{border-radius:8px;padding:14px 18px;margin:14px 0;border:1px solid}
    .callout.effect{background:#eef8f1;border-color:#bfe3cc}
    .callout.tech{background:#eef3fb;border-color:#c4d5ee}
    .callout b{font-size:14.5px}
    .callout .tag{display:inline-block;font-size:11.5px;padding:1px 8px;border-radius:10px;margin-right:8px;color:#fff}
    .effect .tag{background:var(--p5)}
    .tech .tag{background:var(--new)}
    figure{margin:18px 0}
    figure img{width:100%;border:1px solid var(--line);border-radius:4px}
    figcaption{color:var(--mut);font-size:12px;margin-top:6px}
    table{border-collapse:collapse;width:100%;font-size:12px}
    table.two td,table.two th{border:1px solid var(--line);padding:6px 8px;text-align:right}
    table.two th:first-child,table.two td:first-child{text-align:left}
    table.two thead th{background:#f0f3f7}
    table.dt{font-size:11px;margin-top:8px}
    table.dt th,table.dt td{border:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
    table.dt thead th{background:#f0f3f7;position:sticky;top:0}
    table.dt tbody tr:nth-child(even){background:#fafbfc}
    table.dt tr.hl{background:#eef8f1}
    code{background:#f2f4f6;padding:1px 5px;border-radius:4px;font-size:11.5px}
    .bound{background:#fbf8ef;border:1px solid #ecd9a8;border-radius:8px;padding:12px 16px}
    ul{margin:6px 0 6px 22px}
    .foot{color:#888;font-size:11px;margin-top:26px;border-top:1px solid var(--line);padding-top:10px}
    @page{size:A4;margin:13mm}
    @media print{
      body{background:#fff;font-size:11.5px}
      .page{box-shadow:none;margin:0;max-width:none;padding:0;border-radius:0}
      h2{page-break-after:avoid}
      figure,table{page-break-inside:avoid}
      .hero .kpi{background:#fff}
    }
    """

    two = f"""
    <table class="two">
      <thead><tr><th>scope</th><th>旧核</th><th>新核同代</th><th>当前(P5/new UI)</th><th>Δ p50</th><th>Δ p95</th><th>n</th></tr></thead>
      <tbody>
        <tr><td>child-stop</td><td>{fmt(417.6)}</td><td>{fmt(352.1)}</td><td><b>{fmt(207.3)}</b></td>
            <td>−210.3ms（−50.4%）</td><td>692.8→258.6（−62.7%）</td><td>21</td></tr>
        <tr><td>root-stop</td><td><b>NOT_ESTABLISHED</b></td><td>—</td><td><b>1179.6</b></td>
            <td>—（不作 Δ）</td><td>p95 1357.7</td><td>21</td></tr>
            
      </tbody>
    </table>
    <p class="sub">* root-stop：旧/新同语义根终止对照 <b>NOT_ESTABLISHED</b>。旧核 13n 808.2 为 root DOM 早翻（activity=waiting_children / node_terminal=null / state=cancelled），不是 root terminal，仅附录诊断；10n O-R n=1（1152.1）仅 diagnostic；新核 V16 1179.6ms（n=21，p95 1357.7）为唯一主值。需重跑 R17+ O-R，不能用 808.2 替代。</p>
    """

    html = f"""<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>R17+ · 终止时延整体效果与技术归因报告</title>
<style>{css}</style></head>
<body><div class="page">

<h1>R17+ · 终止时延：整体效果与技术归因</h1>
<div class="sub">child-stop（R1–R17 主曲线）与 root-stop（新核 V16 + 旧核诊断）双池报告 ·
2026-11-23 · R17+ group lead</div>

<h2>首屏结论</h2>
<div class="hero">
  <div class="kpi good"><div class="big">−50.4%</div><div class="lbl">child-stop p50：417.6 → 207.3ms</div></div>
  <div class="kpi good"><div class="big">−62.7%</div><div class="lbl">child-stop p95：692.8 → 258.6ms</div></div>
  <div class="kpi info"><div class="big">1179.6ms</div><div class="lbl">root-stop 新核 V16（n=21）</div></div>
  <div class="kpi warn"><div class="big">NOT_ESTABLISHED</div><div class="lbl">root 旧/新同语义终止对照未建立</div></div>
</div>
<ol>
  <li><b>child-stop</b>：旧核基线 417.6ms → 当前 207.3ms，整体快 <b>50.4%</b>；p95 692.8 → 258.6，快 <b>62.7%</b>。</li>
  <li><b>root-stop</b>：<b>NOT_ESTABLISHED</b>。新核 V16 1179.6ms/1357.7（n=21）保留；旧核 10n n=1 1152.1 仅 diagnostic；旧核 13n 808.2 语义无效（root DOM cancelled / waiting_children，node_terminal=null），撤回其旧核根终止对照，不计算 Δ；需重跑 R17+ O-R。</li>
  <li><b>技术归因</b>：核同代约 <b>16 个点</b>，UI/harness/策略约 <b>35 个点</b>。</li>
</ol>

<div class="callout effect"><span class="tag">整体效果</span>
<b>以最终产品体验计。</b>包含 UI 结构、harness、虚拟化/懒渲染、C2、notify 合帧与主进程修复在内的全部策略调优：
child-stop p50 从 417.6ms 降到 207.3ms（<b>−50.4%</b>），p95 从 692.8ms 降到 258.6ms（<b>−62.7%</b>）。
这是面向读者的“整体产品快多少”。
<br><b>分场景边界</b>：root 旧/新同语义根终止对照 <b>NOT_ESTABLISHED</b>；808.2 为 root DOM 早翻、非根终止，已撤回；10n n=1 仅 diagnostic。</div>

<div class="callout tech"><span class="tag">技术归因</span>
<b>把整体收益拆开看。</b>同代可比链：旧核 417.6 → 新核同代 352.1（核贡献约 <b>−15.7 个点</b>）
→ 新 UI/harness/策略 207.3（UI/策略贡献约 <b>−34.7 个点</b>）。
合计约 <b>−50.4 个点</b>；此处为 p50 近似分解，用于叙事，不作逐样本恒等式。</div>

<h2>双角度总表</h2>
{two}

<h2>Fig1 · child-stop 主曲线</h2>
<figure><img src="{imgs['fig1_child_stop_curve.png']}" alt="Fig1 child-stop curve">
<figcaption>读图：R1–R9 为早期采集代（pre-O1 最高 1553–2080ms，post-O1 636/475ms，N++ early 485–753ms）；R2 2.08s → R10 0.36s 采集栈换代断崖；R14.5 回归 1.19s；R17-P5 207.3ms。
来源：R1–R13 见 f34/r12_equiv3/decision/R1_R13_PERFORMANCE.csv；R13.5+ 见各轮报告。R3 与 R2 同一 pooled 样本（不新增）。</figcaption></figure>

<h2>Fig2 · root-stop 曲线</h2>
<figure><img src="{imgs['fig2_root_stop_curve.png']}" alt="Fig2 root-stop curve">
<figcaption>读图：新核 V13/V14/V15/V16 = 869.4/1164.8/1086.2/1179.6（每点标 n）；旧核 13n 808.2 为灰色 <b>semantic INVALID</b> 诊断点（root DOM cancelled / waiting_children；node_terminal=null），不连线、不参与比较；旧核 10n n=1 1152.1 为空心诊断点。旧/新同语义根终止对照：NOT_ESTABLISHED，需重跑 R17+ O-R。</figcaption></figure>
13-node vs 10-node 树型不同：语义参照、非严格同树。来源：runs/OR_N21_13node、各轮报告、runs/OR_N21_10N/BLOCKED.json。</figcaption></figure>

<h2>Fig3 · 旧 vs 新总差距（child-stop）</h2>
<figure><img src="{imgs['fig3_old_vs_new_gap.png']}" alt="Fig3 old vs new gap">
<figcaption>读图：左三柱 417.6 / 352.1 / 207.3；右瀑布 417.6 →（核 −65.5ms）→ 352.1 →（UI/策略 −144.8ms）→ 207.3。
核约 16 点、UI/策略约 35 点。来源：R13.5 B-old、B-new、R17-P5。p50 近似，不严格相加。</figcaption></figure>

<h2>Fig4 · root 旧 vs 新</h2>
<figure><img src="{imgs['fig4_root_old_vs_new.png']}" alt="Fig4 root old vs new">
<figcaption>读图：新核 V16 1179.6ms（n=21，p95 1357.7）为唯一主值；旧核 10n n=1 1152.1 为空心诊断点（不作柱/Δ）；旧核 13n 808.2 为灰色 semantic INVALID 标记（root DOM 早翻，非根终止）。旧/新同语义根终止对照 NOT_ESTABLISHED，不能用 808.2 替代，需重跑 R17+ O-R。</figcaption></figure>

<h2>数据表（全部入图点）</h2>
<p class="sub">字段：轮次 / scope / 臂 / 核 / 策略 / D_total p50 / p95 / n / 来源 / 是否入 headline。绿色行 = headline（n≥21）。</p>
{table_html(rows)}

<h2>方法与边界（简短）</h2>
<div class="bound">
<ul>
  <li><b>唯一入口</b>：通道 A/B 正式执行经 <code>test_reports/_harness/test_entry_adapter.py</code>；本轮复用既有 n=21 基线，不重跑新核/child。</li>
  <li><b>真实指针</b>：root-stop 以 composer pause（trusted pointer）触发，禁止 DOM click 进入 KPI；child-stop 以 terminate + modal confirm。</li>
  <li><b>四值</b>：PASS / FAIL / BLOCKED / UNDECIDABLE；<code>UNDECIDABLE</code> 不入曲线、不当 0。</li>
  <li><b>p50 不相加</b>：逐样本 <code>D_total = A_main + B_render</code> 才成立；瀑布是 p50 近似。</li>
  <li><b>root/child 分池</b>：两条曲线、两张表；跨 scope 不写倍数结论。</li>
  <li><b>R1–R9</b>：早期采集代（pre-O1/post-O1/N++ early）；与当前栈语义对齐，不作严格同仪器等值；R2/R3 为同一 pooled 样本（R3 不新增）。</li>
  <li><b>R16.5</b>：经代码核对为 <b>child</b>（terminate 目标为 delegated child + modal confirm，node_count=2），只入 child 表一次，不入 root。</li>
  <li><b>O-R 边界</b>：10-node 协议（root1+3+6）旧核隔离实例（opencode-ai 1.19.0 serve @23342，独立 DB；bridge 8792；tag dev-22）：3/3 smoke PASS（max_node=10、terminal=1）；n=21 因系统内存低于 6144 硬门而 BLOCKED，仅 n=1 valid；13-node 运行归档为 protocol deviation，不冒充 10-node。</li>
</ul>
</div>

<h2>附录</h2>
<h3>复算命令</h3>
<pre><code>python test_reports/r17plus/make_r17plus_report.py
python test_reports/r17_rerun_v4_20261122/_harness/run_r17_root_n21_v4.py --check-only
# 旧核 root 复跑（需人类授权资源窗口）：
python test_reports/_harness/test_entry_adapter.py --mdlt-gate hard --script ... # 见 arms/old_root/README.md</code></pre>
<h3>证据路径</h3>
<ul>
  <li>O-R 证据：<code>test_reports/r17plus/arms/old_root/runs/OR_N21_10N/</code>（BLOCKED.json / SUMMARY.json / smoke_f40_10n）；13-node 归档 <code>runs/OR_N21_13node/</code>（semantic invalid：root DOM cancelled / waiting_children，node_terminal=null；仅诊断，不作对照）</li>
  <li>child 基线：<code>f34/r13_5/raw/b_old</code>、<code>f34/r13_5b/report.md</code>、<code>f701a/p5_20261121_final/REPORT.md</code></li>
  <li>root 基线：<code>runs/R17_ROOT_N21V16/REPORT.md</code>、<code>COMPARISON_MATRIX_V4.md</code></li>
</ul>
<h3>R17PLUS_DATA.json 字段说明</h3>
<ul>
  <li><code>child_stop[]</code> / <code>root_stop[]</code>：每点含 <code>d_total_p50/p95/n/n_attempted/source/headline</code>。</li>
  <li><code>attribution</code>：三段 delta 与分量 p50（A_main/B_render）。</li>
  <li><code>or_arm_10node</code>：10-node O-R 的 <code>verdict=UNDECIDABLE(insufficient_valid_samples)</code>、n=1 valid、smoke 3/3 PASS；<code>or_arm_13node_deviation</code> 仅诊断。</li>
</ul>

<div class="foot">本报告由 <code>make_r17plus_report.py</code> 从 <code>R17PLUS_DATA.json</code> 生成；自包含、无外网依赖、A4 可打印。
写面仅 <code>test_reports/r17plus/**</code> 与实施记录；未写 public/、主进程、桥、核源码、current-note、产品默认值。</div>
</div></body></html>"""
    return html


def build_md(data):
    a = data["attribution"]
    lines = []
    lines.append("# R17+ · 终止时延：整体效果与技术归因\n")
    lines.append("> 2026-11-23 · R17+ group lead · child-stop 与 root-stop 双池，不混线。\n")
    lines.append("## 首屏结论\n")
    lines.append("1. **child-stop**：旧核 417.6ms → 当前 207.3ms，整体快 **50.4%**；p95 692.8 → 258.6，快 **62.7%**。")
    lines.append("2. **root-stop**：**NOT_ESTABLISHED**。新核 V16 1179.6ms/1357.7（n=21）保留；旧核 10n n=1 1152.1 仅 diagnostic；旧核 13n 808.2 语义无效（root DOM cancelled / waiting_children，node_terminal=null），撤回其旧核根终止对照，不计算 Δ；需重跑 R17+ O-R。")
    lines.append("3. **技术归因**：核同代约 **16 个点**，UI/harness/策略约 **35 个点**。\n")
    lines.append("## 整体效果\n")
    lines.append("以最终产品体验计，含 UI 结构 / harness / 虚拟化 / 懒渲染 / C2 / notify 合帧 / 主进程修复："
                 "child-stop p50 417.6 → 207.3（−50.4%），p95 692.8 → 258.6（−62.7%）。\n")
    lines.append("## 技术归因\n")
    lines.append("| 段 | 变化 | 占旧基线 |\n|---|---:|---:|")
    for s in a["segments"]:
        lines.append(f"| {s['name']} | {s['from']} → {s['to']} | {s['delta_pct_points']:+.1f} 点 |")
    lines.append("\n（p50 近似分解，用于叙事，不作逐样本恒等式。）\n")
    lines.append("## 双角度总表\n")
    lines.append("| scope | 旧核 | 新核同代 | 当前 | Δ p50 | Δ p95 | n |")
    lines.append("|---|---:|---:|---:|---|---|---:|")
    lines.append("| child-stop | 417.6 | 352.1 | **207.3** | −210.3ms（−50.4%） | 692.8→258.6（−62.7%） | 21 |")
    lines.append("| root-stop | NOT_ESTABLISHED | — | **1179.6** | —（不作 Δ） | p95 1357.7 | 21 |")
    lines.append("\n\\* root-stop：旧/新同语义根终止对照 **NOT_ESTABLISHED**。旧核 13n 808.2 为 root DOM 早翻（waiting_children / node_terminal=null），非根终止，仅诊断；10n n=1 1152.1 仅 diagnostic；需重跑 R17+ O-R。\n")
    lines.append("## 图（见 charts/）\n")
    lines.append("- Fig1 child-stop 曲线：R1–R17（含 R1–R9 早期采集代，语义对齐）；R2/R3 同一 pooled 样本；R13.5 old/new、R17-P5。")
    lines.append("- Fig2 root-stop：新核各点 + 旧核 13n semantic INVALID 灰点 + 10n n=1 空心诊断点；不作旧/新对照。")
    lines.append("- Fig3 旧 vs 新：三柱 + 瀑布（核 −65.5ms / UI 策略 −144.8ms）。")
    lines.append("- Fig4 root：新核 V16 单柱 1179.6 + 旧核 10n n=1 空心点 + 13n semantic INVALID 灰标；不画旧柱、不写 Δ。")
    lines.append("## 数据表\n")
    lines.append("| 轮次 | scope | 臂 | 核 | 策略 | p50 | p95 | n | 来源 | headline |")
    lines.append("|---|---|---|---|---|---:|---:|---:|---|---|")
    for p in data["child_stop"] + data["root_stop"]:
        lines.append("| {r} | {sc} | {a} | {k} | {st} | {p50} | {p95} | {n} | {src} | {h} |".format(
            r=p["round"], sc=p["scope"], a=p["arm"], k=p["kernel"], st=p["strategy"],
            p50=fmt(p.get("d_total_p50")), p95=fmt(p.get("d_total_p95")),
            n=p.get("n") if p.get("n") is not None else "—", src=p["source"],
            h="是" if p.get("headline") else "否"))
    lines.append("\n## 方法与边界\n")
    lines.append("- 唯一入口 F40；真实指针；四值；UNDECIDABLE 不入曲线；p50 不相加；root/child 分池；R1–R9 早期采集代按语义对齐纳入，不作严格同仪器等值。")
    lines.append("- R16.5 经代码核对为 **child**（terminate 目标为 delegated child + modal confirm，node_count=2），只入 child 一次。")
    lines.append("- O-R：10-node 协议（root1+3+6）3/3 smoke PASS（max_node=10、terminal=1）；n=21 因内存低于 6144 硬门 BLOCKED，仅 n=1 valid；13-node 归档为 protocol deviation。\n")
    lines.append("## 附录\n")
    lines.append("- 复算：`python test_reports/r17plus/make_r17plus_report.py`")
    lines.append("- O-R 证据：`test_reports/r17plus/arms/old_root/`")
    return "\n".join(lines)


def main():
    data = load()
    fig1(data); fig2(data); fig3(data); fig4(data)
    with open(os.path.join(HERE, "R17PLUS_REPORT.html"), "w", encoding="utf-8") as fh:
        fh.write(build_html(data))
    with open(os.path.join(HERE, "R17PLUS_REPORT.md"), "w", encoding="utf-8") as fh:
        fh.write(build_md(data))
    print("OK charts+html+md written to", HERE)


if __name__ == "__main__":
    main()
