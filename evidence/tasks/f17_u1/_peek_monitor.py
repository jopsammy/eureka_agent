# -*- coding: utf-8 -*-
"""中间体检：monitor jsonl 现状摘要（hooks/计数/marks）——不写任何产品面。"""
import json
import sys
from pathlib import Path

p = Path(r"d:\eureka_agent\test_reports\f17_u1\monitor_U1.jsonl")
hooks = {}
selftest = None
arr = disp = mut = 0
anim_samples = 0
anim_nonzero = 0
marks = set()
arr_types = {}
last_to = None
n = 0
for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
    try:
        rec = json.loads(line)
    except ValueError:
        continue
    d = rec.get("dump") or {}
    if d.get("missing"):
        continue
    n += 1
    last_to = d.get("timeOrigin")
    if d.get("hooks"):
        hooks.update(d["hooks"])
    if d.get("selftest"):
        selftest = d["selftest"]
    arr += len(d.get("arr") or [])
    for x in (d.get("arr") or []):
        arr_types[x[1]] = arr_types.get(x[1], 0) + 1
    disp += len(d.get("disp") or [])
    mut += len(d.get("mut") or [])
    for a in (d.get("anim") or []):
        anim_samples += 1
        if a[1]:
            anim_nonzero += 1
    for m in (d.get("marks") or []):
        marks.add(m[0])
print(json.dumps({
    "dumps": n, "last_timeOrigin": last_to, "hooks": hooks, "selftest": selftest,
    "arr_total": arr, "arr_types": dict(sorted(arr_types.items(), key=lambda x: -x[1])[:12]),
    "disp_total": disp, "mut_total": mut,
    "anim_samples": anim_samples, "anim_nonzero": anim_nonzero,
    "fire_marks": sorted(m for m in marks if m.endswith("fire")),
}, ensure_ascii=False, indent=1))
