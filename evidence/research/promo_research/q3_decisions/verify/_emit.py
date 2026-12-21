# -*- coding: utf-8 -*-
"""Emit final sample_checks.json merging auto-locate results with manual adjudication."""
import json, os, io
BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
VER = os.path.join(Q3, "verify")
loc = json.load(open(os.path.join(VER, "_locate_out.json"), encoding="utf-8"))
recs = loc["sample_recs"]

# Manual adjudication overrides: id -> dict
#   final: VALID | LINE_OFF | QUOTE_MISSING | NOT_A_DECISION
#   relocated_line, note, dup_with
OVR = {
    # ----- QUOTE_MISSING -> paraphrase located -----
    "DEC-202612-015": dict(final="VALID", note="paraphrase: 引文用『…』省略 SHA256 且 17559 缺千分位; 目标行含等价内容(用户指定 EVALUATION.md 增强)"),
    "Q3-S09-02":      dict(final="VALID", note="paraphrase: 引文省略括号『(VSCode…137行参照)』; 目标行含等价内容(v1 被否决→意图链 v2)"),
    "Q3-S09-21":      dict(final="VALID", note="paraphrase: 引文把 Q1-Q9 表格压成一行; 目标行是同表头，正文紧随"),
    "Q3-S09-39":      dict(final="VALID", note="paraphrase: 引文含细节『I7/I8+逐个裁决』; 目标行『来源=人类2026-09-24显式指令』"),
    "Q3-S09-52":      dict(final="VALID", note="paraphrase: 引文跨两行且实际文本有笔误『是是IDE』; 语义一致(G/H 裁定)"),
    "Q3W2-202610b-02":dict(final="VALID", note="paraphrase: 引文合并 V5 与 f27 两行; 目标行含 V5 应用名批准"),
    "Q3W2-202610b-24":dict(final="VALID", note="paraphrase: 引文把表 H1/H2/H3 压成一行; 目标行是同表"),
    "Q3W2-202610b-30":dict(final="VALID", note="paraphrase: 引文把裁决表压成一行; 目标行是同表(Tier B 完整)"),
    "W2A-010":        dict(final="VALID", note="paraphrase: E5 六点引文省略表格/梗文案; 目标行含 E5 Blackbox 内藏按钮决策"),
    # ----- QUOTE_EMPTY with verified decision / relocation -----
    "Q3-007":  dict(final="VALID", note="无 quote; 手工定位 ANCHORSHISTORY §四-3(~L205/208)『人类裁决 D1~D4 全做』+ 20261012 详档存在 → 决策真实，仅指针不精确"),
    "Q3-008":  dict(final="VALID", note="无 quote; L238『人类 2026-10-13 裁决：S4.5正式全部闭合』"),
    "Q3-014":  dict(final="LINE_OFF", relocated_line=563, note="引用 L535=回退计划(错位); 实定位 current-note L563『f38-cui-panguan-system 已立项(2026-11-03)』→ 可重定位"),
    "Q3-017":  dict(final="VALID", note="无 quote; L480『F701 裁决：F701 纳入 S5，F34 立即冻结』"),
    "Q3-018":  dict(final="VALID", note="无 quote; L502『人类裁决(F701 性能证据升级)：N=20 解锁门』"),
    "Q3-028":  dict(final="LINE_OFF", relocated_line=510, note="引用 L482=F702 program-level 收口(错位); 实定位 current-note L510『F702规划基线…36点/6波/9[P]组…V1–V12』→ 可重定位"),
    "Q3-037":  dict(final="LINE_OFF", relocated_line=229, note="引用 L201=空行(错位); 实定位 current-note L229『人类2026-12-02指令…[V]A3/B1/C1/D1/E1；契约2.2.0批准』→ 可重定位"),
    "Q3-055":  dict(final="VALID", note="无 quote; task 行『[x] F12 微调批：锚点体系分册校正(2026-09-22 人类指令+两道选择题裁决)』"),
    "Q3-067":  dict(final="NOT_A_DECISION", note="无 quote; 目标行是证据行『证据：ledger/...；人类 2026-11-08 裁决』——非干净人类决策，属证据指针"),
    "Q3-076":  dict(final="VALID", note="无 quote; L4『授权：人类 D-PL-4 受控窗口授权(2026-11-08 本轮人类指令)』"),
    "Q3-100":  dict(final="NOT_A_DECISION", note="无 quote; L16 为 spec 状态/口径更正行(『已闭合(2026-08-13)…口径更正登记』)，属纯状态(边界；METHOD 排除纯进度状态)"),
    "Q3-103":  dict(final="VALID", note="无 quote; L35 表行含『V-URSL-3 人类裁决已回灌：2026-11-05 裁 C 混合』"),
    # ----- AT_LINE but not a discrete human decision -----
    "DEC-202612-010": dict(final="NOT_A_DECISION", note="AT_LINE 但引文是实验『主终点选择理由』(方法学理由)，人类仅提了问题；属实验设计记录而非离散人类决策(边界)"),
}

DUPS = {
    "Q3-030": "Q3-104 (同一 f42 permission 语义切除, 2026-11-27)",
    "Q3-104": "Q3-030",
    "Q3-055": "Q3-S09-33 (同一『锚点体系分册校正』, 2026-09-22)",
    "Q3-S09-33": "Q3-055",
    "Q3-068": "W2-202611a-13 (同一 f26-Q1 疯狂档=治理权委托)",
    "W2-202611a-13": "Q3-068",
    "Q3-069": "W2-202611a-14 (同一『重载运行器 2048MB 人类批准例外』)",
    "W2-202611a-14": "Q3-069",
    "Q3-015": "W2-202611a-10 (同一『元纪律/仪式落地』, 2026-11-04)",
    "W2-202611a-10": "Q3-015",
    "Q3-014": "W2-202611a-02 (同一 f38 崔判官系统, 11-02/11-03)",
    "W2-202611a-02": "Q3-014",
}

out = []
for r in recs:
    i = r["id"]
    o = OVR.get(i, {})
    auto = r["match_status"]
    if "final" in o:
        final = o["final"]
    elif auto in ("AT_LINE",):
        final = "VALID"
    elif auto in ("LINE_OFF",):
        final = "LINE_OFF"
    elif auto == "QUOTE_MISSING":
        final = "QUOTE_MISSING"
    elif auto == "QUOTE_EMPTY":
        final = "QUOTE_EMPTY_UNVERIFIED"
    else:
        final = auto
    item = {
        "id": i, "tier": r["tier"], "date": None,
        "path": r["path"], "target_line": r["target_line"],
        "quote_present": bool(r["quote"].strip()),
        "auto_match_status": auto,
        "final_verdict": final,
        "relocated_line": o.get("relocated_line"),
        "note": o.get("note", ""),
        "duplicate_with": DUPS.get(i) if i in DUPS else None,
        "closest_line": r.get("closest_line"),
        "context_snippet": (r.get("context") or "")[:280],
    }
    out.append(item)

# attach dates from decisions_final
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
by = {e["id"]: e for e in d["entries"]}
for it in out:
    it["date"] = by[it["id"]].get("date")

from collections import Counter
summary = Counter(it["final_verdict"] for it in out)
payload = {
    "generated_by": "verify/_verify.py + manual adjudication",
    "sample_method": loc["sample_method"],
    "seed": 20261205,
    "n_sampled": len(out),
    "n_key": loc["n_key"],
    "n_other": loc["n_other"],
    "key_ids": loc["key_ids"],
    "picked_other": loc["picked_other"],
    "verdict_counts": dict(summary),
    "duplicate_pairs_total": 6,
    "duplicate_pairs_strong": 3,
    "duplicate_pairs_medium": 3,
    "checks": out,
}
io.open(os.path.join(VER, "sample_checks.json"), "w", encoding="utf-8").write(
    json.dumps(payload, ensure_ascii=False, indent=1))
print("wrote sample_checks.json", dict(summary), "total", len(out))
