# -*- coding: utf-8 -*-
"""F19 Task6 · backfill 候选父会话分析（离线只读：kernel list × agents.db × Dexie 需页面，先做前两者）。

目标：找「核侧在册 task 签名子会话 → 父 kernel id → agents.db 可打开行（eureka agent）」候选，
供 E1 新鲜 restored 投递构造（打开父会话 + 等下一自然 GES 边沿跑 backfill）。
"""
import json
import os
import re
import sqlite3
import sys
import urllib.request
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

CORE = "http://127.0.0.1:4096"
AGENTS_DB = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
TASK_SIG = re.compile(r"\(@\S+ subagent\)\s*$")
AGENT_ID = "agent_1786455138768_4d2dad0c"

klist = json.loads(urllib.request.urlopen(f"{CORE}/session", timeout=8).read())
c = sqlite3.connect(AGENTS_DB)
rows = list(c.execute("SELECT id, agent_id, agent_session_id, parent_session_id, name, updated_at FROM sessions"))
c.close()
k2row = {r[2]: r for r in rows if r[2]}

children = [s for s in klist if s.get("parentID") and TASK_SIG.search(s.get("title") or "")]
by_parent = defaultdict(list)
for ch in children:
    by_parent[ch["parentID"]].append(ch)

print(f"kernel total={len(klist)} task_children={len(children)} parents={len(by_parent)}")
cand = []
for pk, chs in sorted(by_parent.items(), key=lambda kv: -len(kv[1])):
    row = k2row.get(pk)
    info = {
        "parent_kernel": pk,
        "n_children": len(chs),
        "row": row[0] if row else None,
        "row_agent": row[1] if row else None,
        "row_name": (row[4] or "")[:40] if row else None,
        "row_updated": row[5] if row else None,
        "openable_eureka": bool(row and row[1] == AGENT_ID),
        "children": [{"kernel": ch["id"], "title": (ch.get("title") or "")[:60],
                      "agent": ch.get("agent")} for ch in chs],
    }
    cand.append(info)

openable = [x for x in cand if x["openable_eureka"]]
print(f"parents with cherry row: {sum(1 for x in cand if x['row'])}; openable(eureka agent): {len(openable)}")
for x in openable[:10]:
    print(json.dumps({k: x[k] for k in ('row', 'row_name', 'n_children', 'row_updated')}, ensure_ascii=False))
    for ch in x["children"][:4]:
        print("   child:", ch["kernel"][:28], ch["title"][:56])
# 无行父也列前几个（判是否 task 工具子会话的父本身也是 subagent）
print("--- top no-row parents ---")
for x in [y for y in cand if not y["row"]][:6]:
    print(f"  {x['parent_kernel'][:30]} n={x['n_children']} children[0]={x['children'][0]['title'][:50]}")

out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "e6_backfill_candidates.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump({"ts": __import__("time").strftime("%Y-%m-%d %H:%M:%S"), "candidates": cand}, f, ensure_ascii=False, indent=1)
print("written", out)
