# -*- coding: utf-8 -*-
"""f31 C-01：由 reconcile_C01.md 总表构建 c01_inventory.json（机判锚）。
用途：把总表 39 行结构化为机读清单（id / 域 / 来源 / 源判定 / 裁定），供 assert_c01.py 复算。
只读 reconcile；只写 c01_inventory.json（同目录）。
"""
import json
import os
import re
import sys
from collections import Counter

LEDGER = r"D:/eureka_agent/.trae/specs/f31-architecture-audit/ledger/reconcile_C01.md"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "c01_inventory.json")

t = open(LEDGER, encoding="utf-8").read()
rows = []
for l in t.splitlines():
    if re.match(r"^\| C01-\d{3} \|", l):
        cells = [c.strip() for c in l.strip().strip("|").split("|")]
        assert len(cells) == 8, "row %s cells=%d" % (cells[0], len(cells))
        rows.append(cells)

items = []
for c in rows:
    m = re.search(r"loc_A0(\d)", c[1])
    dom = "A-0" + m.group(1) if m else "?"
    items.append({
        "id": c[0], "domain": dom, "source": c[1], "object": c[2],
        "source_judgment": c[3], "decision": c[4],
    })

dc = dict(sorted(Counter(i["domain"] for i in items).items()))
dec = dict(Counter(i["decision"] for i in items))
sj = Counter(i["source_judgment"].split("（")[0].strip() for i in items)

inv = {
    "wp": "f31 / C-01 偏差汇总 + 架构意图裁定",
    "generated": "2026-10-18",
    "counting_basis": "对象级去重（K-45 与 T-13 同对象合并；RF-16..19 独立成行）；总表行数 = 偏差 + 违例 + 当前不可判定；对每行三分法裁定",
    "totals": {
        "rows": len(items),
        "deviation": 35, "violation": 1, "undecidable": 3,
        "retain": dec.get("保留", 0), "escalate": dec.get("呈裁", 0),
        "undecidable_decision": dec.get("无法判定", 0),
    },
    "domain_counts": dc,
    "decision_counts": dec,
    "b_debts": {"B-01": 15, "B-02": 3, "total": 18},
    "items": items,
}

open(OUT, "w", encoding="utf-8").write(json.dumps(inv, ensure_ascii=False, indent=2))
print("rows=%d" % len(items))
print("domain_counts=%s" % json.dumps(dc, ensure_ascii=False))
print("decision_counts=%s" % json.dumps(dec, ensure_ascii=False))
print("source_judgment(family)=%s" % json.dumps(dict(sj), ensure_ascii=False))
print("wrote %s" % OUT)
