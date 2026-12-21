# -*- coding: utf-8 -*-
"""临时核对：B1/B3/B5 envelope 逐阶段 tx/th 计数（判断 512 是否为计数上限/封顶）。"""
import json
import os

R1 = r"d:\eureka_agent\test_reports\f17_r1"
for tag in ["B1", "B3", "B5", "A5", "A1"]:
    row = []
    for stage in ["baseline"] + [f"r{i}" for i in range(1, 9)] + ["final"]:
        base = os.path.join(R1, f"pack_{tag}_{stage}")
        if not os.path.isdir(base):
            row.append(f"{stage}=MISS")
            continue
        inner = [x for x in os.listdir(base) if x.startswith("blackbox_")][0]
        d = json.load(open(os.path.join(base, inner, "envelope-metrics.json"), encoding="utf-8"))
        c = {x["type"]: x["count"] for x in d["byteMetric"]["byType"]}
        row.append(f"{stage}:tx={c.get('session.next.text.delta')},th={c.get('session.next.reasoning.delta')},tot={d['byteMetric']['totalEvents']}")
    print(tag, " | ".join(row))
    print()
