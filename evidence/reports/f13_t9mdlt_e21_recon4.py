# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 会话勘察 v4：accessible_paths 实值列 + 深路径会话映射。"""
import json
import sqlite3

AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_recon4.json"

con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
cols = [r[1] for r in cur.execute("PRAGMA table_info(sessions)").fetchall()]
result = {"cols": cols}
ap_col = "accessible_paths" if "accessible_paths" in cols else None
result["has_ap_col"] = bool(ap_col)

if ap_col:
    rows = cur.execute(
        "SELECT id, agent_session_id, name, accessible_paths, parent_session_id IS NULL AS is_root, source "
        "FROM sessions WHERE accessible_paths IS NOT NULL AND accessible_paths != '[]' AND accessible_paths != '' "
        "ORDER BY updated_at DESC LIMIT 15"
    ).fetchall()
    result["sessions_with_ap"] = [
        {"cherry": r[0], "kernel": r[1], "name": (r[2] or "")[:36], "ap": (r[3] or "")[:200], "is_root": bool(r[4]), "source": r[5]}
        for r in rows
    ]
con.close()

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
print("cols:", cols)
for s in result.get("sessions_with_ap", []):
    print(json.dumps(s, ensure_ascii=False))
