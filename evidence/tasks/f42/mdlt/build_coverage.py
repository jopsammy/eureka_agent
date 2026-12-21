# -*- coding: utf-8 -*-
"""Build COVERAGE.md: inventory P0/P1/P2 -> case ids, explicit gaps (no silent drops)."""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(r"D:\eureka_agent")
MDLT = ROOT / "test_reports/f42/mdlt"
INV = json.load(open(ROOT / "test_reports/f42/semantics/inventory.json", encoding="utf-8"))
GAPS = {x["id"]: x for x in json.load(open(ROOT / "test_reports/f42/semantics/gaps.json", encoding="utf-8"))["items"]}

DOMAIN_FILE = {"shell": "shell", "session-view": "session_view",
               "stream-sync": "stream_sync", "prompt": "prompt",
               "dialog": "dialog", "chrome": "chrome"}

cases = []
for f in sorted((MDLT / "recipes").glob("*.yaml")):
    data = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    for c in (data.get("cases") or []):
        if c.get("id"):
            cases.append(c)

by_sid = {}
blocked_sid = {}
for c in cases:
    status = (c.get("expected") or {}).get("status", "PASS")
    blocked = isinstance(status, str) and (
        status.startswith("BLOCKED") or status.startswith("UNDECIDABLE"))
    target = blocked_sid if blocked else by_sid
    for sid in c.get("semantic_ids", []) or []:
        target.setdefault(sid, []).append(c["id"])

lines = []
lines.append("# f42 TUI MDLT · 覆盖矩阵（COVERAGE）")
lines.append("")
lines.append("> 自动生成：`test_reports/f42/mdlt/build_coverage.py`（源 = inventory.json + recipes/*.yaml）。")
lines.append("> 覆盖判据：case 的 `semantic_ids[]` 含该 item。缺口**显式列出**，不静默。")
lines.append("")

# domain stats
dom_stats = {}
for it in INV["items"]:
    d = it["domain"]
    dom_stats.setdefault(d, {"P0": [], "P1": [], "P2": [], "all": 0})
    dom_stats[d][it["priority"]].append(it["id"])
    dom_stats[d]["all"] += 1

lines.append("## 一、逐域统计（item 覆盖 / case 数）")
lines.append("")
lines.append("| 域 | 条目 | P0 | P1 | P2 | P0 已覆盖 | P0 覆盖% | case 数 |")
lines.append("|---|---|---|---|---|---|---|---|")
total_p0 = total_p0_cov = 0
for d, st in dom_stats.items():
    p0 = st["P0"]
    cov = [x for x in p0 if x in by_sid]
    total_p0 += len(p0); total_p0_cov += len(cov)
    ncase = sum(1 for c in cases if c.get("domain") == DOMAIN_FILE[d])
    pct = (100.0 * len(cov) / len(p0)) if p0 else 100.0
    lines.append("| %s | %d | %d | %d | %d | %d | %.0f%% | %d |" % (
        d, st["all"], len(p0), len(st["P1"]), len(st["P2"]), len(cov), pct, ncase))
lines.append("| **合计** | **%d** | **%d** | | | **%d** | **%.0f%%** | **%d** |" % (
    sum(s["all"] for s in dom_stats.values()), total_p0, total_p0_cov,
    100.0 * total_p0_cov / max(1, total_p0), len(cases)))
lines.append("")
if blocked_sid:
    # Honesty: a BLOCKED/UNDECIDABLE case references an item but does NOT verify
    # it, so it must not inflate the "covered" count.
    lines.append("> **BLOCKED/UNDECIDABLE cases (NOT counted as covered)**:")
    for sid in sorted(blocked_sid):
        lines.append("> - `%s` -> `%s`" % (sid, ", ".join(sorted(set(blocked_sid[sid])))))
    lines.append("")

lines.append("## 二、P0 逐项 → case（已覆盖）")
lines.append("")
for d in DOMAIN_FILE:
    lines.append("### %s" % d)
    lines.append("")
    cov = [x for x in dom_stats[d]["P0"] if x in by_sid]
    gap = [x for x in dom_stats[d]["P0"] if x not in by_sid]
    lines.append("- **已覆盖 (%d/%d)**：" % (len(cov), len(dom_stats[d]["P0"])))
    for sid in cov:
        sem = (GAPS.get(sid, {}).get("semantic") or "")[:48]
        lines.append("  - `%s` — %s → `%s`" % (sid, sem, ", ".join(sorted(set(by_sid[sid])))))
    if gap:
        lines.append("- **P0 缺口 (未建剧本, %d)**：" % len(gap))
        for sid in gap:
            g = GAPS.get(sid, {})
            lines.append("  - `%s` [%s] — %s" % (sid, g.get("status"), (g.get("semantic") or "")[:56]))
    lines.append("")

lines.append("## 三、P1/P2 抽样与说明")
lines.append("")
p1_cov = sum(1 for s in by_sid if GAPS.get(s, {}).get("priority") == "P1")
p2_cov = sum(1 for s in by_sid if GAPS.get(s, {}).get("priority") == "P2")
lines.append("- P1 已覆盖：%d 条；P2 已覆盖：%d 条（其余为未建模，非静默）。" % (p1_cov, p2_cov))
lines.append("- 设计原则：一 case 可覆盖同一行为簇的多个 semantic_id；功能断言 + 显示断言 + 反馈断言齐全。")
lines.append("- 未覆盖项 = 进入 W1–W6 的增量剧本 backlog（见 DEFECT_TRIAGE.md 的域归属）。")
lines.append("")

# prompt-domain P1 detail (W1): covered -> cases; gaps explicit with reason.
P1_GAP_REASON = {
    "PR-009": "补全可见时 Enter 选择（当前 Enter 走提交）",
    "PR-010": "并发/双击提交互斥（无 submitting 闸门）",
    "PR-013": "提交进行中续编辑（Phase2 真实流）",
    "PR-014": "disabled 态（无 disabled 概念）",
    "PR-016": "shell 模式（module16 无 shell 模式）",
    "PR-017": "shell 模式（module16 无 shell 模式）",
    "PR-018": "shell 模式（module16 无 shell 模式）",
    "PR-019": "shell 模式（module16 无 shell 模式）",
    "PR-021": "选区（无选择模型）",
    "PR-022": "选区（无选择模型）",
    "PR-023": "缓冲区首尾（Home/End 已覆盖行级；缓冲级未单独建模）",
    "PR-026": "选区/全选（无选择模型）",
    "PR-027": "选区（无选择模型）",
    "PR-028": "鼠标定位（未实现）",
    "PR-029": "鼠标拖拽选择（未实现）",
    "PR-030": "删除整行（Ctrl+Shift+D 未绑定）",
    "PR-033": "向后删词（Alt-d/Ctrl-Delete 未绑定）",
    "PR-035": "撤销（未实现）",
    "PR-036": "重做（未实现）",
    "PR-039": "历史持久化（仅内存）",
    "PR-044": "大段粘贴摘要（未实现）",
    "PR-046": "本地文件/图片附件（未实现）",
    "PR-048": "剪贴板图片（未实现）",
    "PR-050": "剪贴板文本粘贴（仅终端 paste）",
    "PR-053": "附件 part（未实现）",
    "PR-058": "补全模糊排序（本地静态表）",
    "PR-060": "补全 Enter 选择（未实现；Tab 已覆盖）",
    "PR-064": "@文件引用（未实现）",
    "PR-066": "@agent 引用（未实现）",
    "PR-068": "服务端斜杠命令执行（未实现）",
    "PR-077": "外部编辑器（未实现）",
    "PR-088": "footer agent/model（未实现）",
    "PR-092": "busy spinner/retry（Phase2 真实流）",
    "PR-093": "Esc 双击中断（Phase2 真实流）",
    "PR-094": "shell 模式 esc（module16 无 shell 模式）",
    "PR-097": "附件 extmark 同步（未实现）",
    "PR-098": "粘贴占位展开（未实现）",
    "PR-101": "选区复制（未实现）",
}
lines.append("## 四、prompt 域 P1 逐项 → case（W1）")
lines.append("")
p1_items = [it for it in INV["items"] if it["domain"] == "prompt" and it["priority"] == "P1"]
p1_cov_items = [it for it in p1_items if it["id"] in by_sid]
p1_gap_items = [it for it in p1_items if it["id"] not in by_sid]
lines.append("- **已覆盖 (%d/%d)**：" % (len(p1_cov_items), len(p1_items)))
for it in p1_cov_items:
    lines.append("  - `%s` — %s → `%s`" % (
        it["id"], (it.get("semantic") or "")[:40], ", ".join(sorted(set(by_sid[it["id"]])))))
lines.append("- **未覆盖 backlog (%d)，逐项显式列出**：" % len(p1_gap_items))
for it in p1_gap_items:
    reason = P1_GAP_REASON.get(it["id"], "未实现 / 非本波次")
    lines.append("  - `%s` — %s 〔%s〕" % (it["id"], (it.get("semantic") or "")[:44], reason))
lines.append("")

out = MDLT / "COVERAGE.md"
out.write_text("\n".join(lines), encoding="utf-8")
print("wrote", out)
print("cases", len(cases), "P0 covered", total_p0_cov, "/", total_p0,
      "P1 covered", p1_cov, "P2 covered", p2_cov)
# duplicate id check
ids = [c["id"] for c in cases]
dups = sorted({x for x in ids if ids.count(x) > 1})
print("duplicate_ids", dups)
