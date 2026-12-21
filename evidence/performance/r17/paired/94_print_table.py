# -*- coding: utf-8 -*-
"""Print a compact W3 round-2 table (read-only helper)."""
import json

P = r"D:\eureka_agent\test_reports\r17\paired\cases_desc.json"
data = json.load(open(P, encoding="utf-8"))
hdr = ("case", "arm", "c2", "verdict", "node", "label", "D_total", "depth")
print("%-16s %-22s %-4s %-14s %-4s %-5s %-8s %-5s" % hdr)
for r in data:
    print("%-16s %-22s %-4s %-14s %-4s %-5s %-8s %-5s" % (
        r.get("case"), (r.get("arm") or "")[:22], str(r.get("c2"))[:4],
        str(r.get("verdict"))[:14], r.get("node"), r.get("label"),
        r.get("D_total"), r.get("terminated_depth")))
