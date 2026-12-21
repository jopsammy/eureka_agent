# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 会话勘察 v2：part 表找 read/edit 工具卡（文件路径）+ 深度。"""
import json
import sqlite3

OP = r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_recon.json"

result = {}
con = sqlite3.connect(f"file:{OP}?mode=ro", uri=True, timeout=10)
cur = con.cursor()

part_cols = [r[1] for r in cur.execute("PRAGMA table_info(part)").fetchall()]
result["part_cols"] = part_cols

# 找 read 工具调用（part.type=tool，tool 名 read；payload/输入在列里）
sample = cur.execute("SELECT * FROM part WHERE type='tool' ORDER BY rowid DESC LIMIT 2").fetchall()
result["tool_part_sample"] = [dict(zip(part_cols, [str(x)[:200] for x in row])) for row in sample]

# read 工具的输入路径：在 part 的 JSON 列里。先粗查含 'read' 的行
read_parts = cur.execute(
    "SELECT session_id, substr(data, 1, 400) FROM part WHERE type='tool' AND data LIKE '%\"read\"%' "
    "ORDER BY rowid DESC LIMIT 10"
).fetchall() if "data" in part_cols else []
result["read_tool_parts"] = [list(r) for r in read_parts]
con.close()

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
print("part_cols:", part_cols)
print("read parts n:", len(read_parts))
for r in read_parts[:6]:
    print(r[0], "|", (r[1] or "")[:180])
