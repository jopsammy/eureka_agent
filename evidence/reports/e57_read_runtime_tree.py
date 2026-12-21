# -*- coding: utf-8 -*-
"""E57 dev 实测辅助：agents.db sessions 表读取（tree 一致性对照的运行时真相源）。"""
import io
import json
import sqlite3
import sys

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

DB = r"D:\eureka_agent\test_reports\e57_userdata\Data\agents.db"

con = sqlite3.connect(DB)
rows = con.execute(
    "select id, agent_session_id, parent_session_id, source, name, updated_at from sessions"
).fetchall()

total = len(rows)
children = [r for r in rows if r[2]]
print(f"sessions total={total} children={len(children)}")

# 运行时树重建（与 blackbox 同口径：cherry 行 id 边空间）
by_id = {r[0]: r for r in rows}
out_nodes = []
for r in rows:
    rid, kid, pid, source, name, updated = r
    # depth/rootId
    depth = None
    root = None
    cur = r
    seen = set()
    while True:
        if cur[0] in seen:
            break  # cycle
        seen.add(cur[0])
        if cur[2] is None or cur[2] == "" or cur[2] == cur[0]:
            root = cur[0]
            depth = 0 if depth is None else depth
            break
        parent = by_id.get(cur[2])
        if parent is None:
            root = None
            depth = None
            break
        depth = (depth or 0) + 1
        cur = parent
    if depth is not None:
        # 重算 depth（上面累加方向反了——重新走一遍从节点到根的步数）
        d = 0
        cur = r
        while cur[2] is not None and cur[2] != "" and cur[2] != cur[0]:
            p = by_id.get(cur[2])
            if p is None:
                d = None
                break
            d += 1
            cur = p
        depth = d if d is not None else None
        if depth is None:
            root = None
    out_nodes.append(
        {"id": rid, "kernelSessionId": kid, "parentId": pid, "depth": depth, "rootId": root,
         "origin": source, "agentName": name, "updatedAtMs": updated}
    )

with open(r"D:\eureka_agent\test_reports\e57_userdata\runtime_tree.json", "w", encoding="utf-8") as f:
    json.dump({"nodes": out_nodes, "totalCount": total}, f, ensure_ascii=False, indent=1)
print(f"runtime tree written: {len(out_nodes)} nodes -> runtime_tree.json")
