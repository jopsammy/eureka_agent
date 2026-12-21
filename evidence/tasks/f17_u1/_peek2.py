# -*- coding: utf-8 -*-
"""深挖：arr 明细 / disp action 分布 / env 明细（mid-run 体检）。"""
import json
from collections import Counter
from pathlib import Path

p = Path(r"d:\eureka_agent\test_reports\f17_u1\monitor_U1.jsonl")
arrs = []
envs = []
disp = Counter()
mut_n = 0
for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        rec = json.loads(line)
    except ValueError:
        continue
    d = rec.get("dump") or {}
    if d.get("missing"):
        continue
    arrs.extend(d.get("arr") or [])
    envs.extend(d.get("env") or [])
    for x in (d.get("disp") or []):
        disp[x[1]] += 1
    mut_n += len(d.get("mut") or [])
print("ARR entries (last 30):")
for x in arrs[-30:]:
    print("  ", x)
print()
print("ENV entries (last 10):")
for x in envs[-10:]:
    print("  ", x)
print()
print("DISP top 15:", disp.most_common(15))
print("DISP total:", sum(disp.values()), "MUT total:", mut_n)
