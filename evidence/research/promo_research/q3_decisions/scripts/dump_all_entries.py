# -*- coding: utf-8 -*-
"""导出所有 Wave2 条目 + Phase-1 注册表条目为按日期排序的紧凑清单，供跨片去重判定。"""
import json, io, os, glob

BASE = r"D:\eureka_agent\test_reports\promo_research\q3_decisions"
W2 = os.path.join(BASE, "wave2")
OUT = os.path.join(BASE, "out")

def get_entries(d):
    for k in ("decisions", "entries", "items", "events", "decisions"):
        if isinstance(d, dict) and k in d and isinstance(d[k], list):
            return d[k]
    if isinstance(d, list):
        return d
    return []

rows = []
# registry
reg = json.load(io.open(os.path.join(BASE, "decisions_draft.json"), encoding="utf-8"))
for e in reg["entries"]:
    rows.append(("REGISTRY", e))

# shards
for fp in sorted(glob.glob(W2 + r"\**\decisions_*.json", recursive=True)):
    sh = os.path.basename(os.path.dirname(fp))
    d = json.load(io.open(fp, encoding="utf-8"))
    for e in get_entries(d):
        rows.append((sh, e))

def norm_date(s):
    return s or ""

rows.sort(key=lambda t: (norm_date(t[1].get("date")), t[0], t[1].get("id","")))

def already(e):
    a = e.get("already_in_registry")
    if a is True: return "TRUE"
    if a is False or a is None: return "-"
    if isinstance(a, str): return a
    if isinstance(a, list): return "list:"+",".join(a)
    return str(a)

lines = []
lines.append(f"# 全部条目：{len(rows)}（registry {len(reg['entries'])} + shards {len(rows)-len(reg['entries'])}）\n")
for sh, e in rows:
    sm = e.get("source_main") or {}
    path = sm.get("path") if isinstance(sm, dict) else str(sm)
    if isinstance(path, str):
        path = os.path.basename(path.replace("\\","/"))
    summ = (e.get("summary") or "")[:70]
    lines.append(f"{sh}|{e.get('id')}|{e.get('date')}|{e.get('tier')}|{e.get('confidence')}|{already(e)}|{summ}")
io.open(os.path.join(OUT, "all_entries_sorted.txt"), "w", encoding="utf-8").write("\n".join(lines))
print("wrote all_entries_sorted.txt rows", len(rows))

# already distribution per shard
import collections
dist = collections.defaultdict(collections.Counter)
for sh, e in rows:
    a = e.get("already_in_registry")
    if a is True: dist[sh]["true"] += 1
    elif isinstance(a, str) and a.startswith("Q3"): dist[sh]["id:"+a] += 1
    elif isinstance(a, str): dist[sh]["str"] += 1
    elif a in (False, None): dist[sh]["false"] += 1
    else: dist[sh]["other"] += 1
with io.open(os.path.join(OUT, "already_dist.txt"), "w", encoding="utf-8") as f:
    for sh in sorted(dist):
        f.write(f"{sh}: {dict(dist[sh])}\n")
print("wrote already_dist.txt")
