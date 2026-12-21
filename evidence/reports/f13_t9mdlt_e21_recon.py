# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 会话勘察：找带 read/edit 工具卡（文件 chip）的会话 + accessible_paths。"""
import json
import sqlite3
import sys

OP = r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_recon.json"

result = {}

# 1) 核库：表结构 + 最近会话 + read 工具调用消息（含文件路径）
con = sqlite3.connect(f"file:{OP}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
tabs = [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
result["op_tables"] = tabs

# messages 表里 tool 调用一般存 parts JSON——先看消息样本结构
if "messages" in tabs:
    cols = [r[1] for r in cur.execute("PRAGMA table_info(messages)").fetchall()]
    result["msg_cols"] = cols
    # 最近 20 条会话
    sess = cur.execute(
        "SELECT id, datetime(time_created/1000,'unixepoch','localtime') FROM sessions ORDER BY time_created DESC LIMIT 15"
    ).fetchall()
    result["recent_kernel_sessions"] = [{"id": r[0], "created": r[1]} for r in sess]
con.close()

# 2) cherry 库：核会话↔cherry 会话映射 + accessible_paths
con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
ks = [s["id"] for s in result.get("recent_kernel_sessions", [])]
mapping = []
for k in ks:
    rows = cur.execute(
        "SELECT id, name, substr(configuration,1,300) FROM sessions WHERE agent_session_id=? AND parent_session_id IS NULL",
        (k,),
    ).fetchall()
    for r in rows:
        mapping.append({"kernel": k, "cherry": r[0], "name": r[1], "cfg": r[2]})
result["cherry_mapping"] = mapping
con.close()

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
print(json.dumps({k: result[k] for k in ("op_tables", "msg_cols")}, ensure_ascii=False))
print("recent kernel sessions:", json.dumps(result.get("recent_kernel_sessions", [])[:6], ensure_ascii=False))
print("mapping (first 8):", json.dumps(mapping[:8], ensure_ascii=False, indent=1))
