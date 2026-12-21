# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 会话勘察 v5：ap 非空会话的消息流中是否有 read 工具（双条件交叉）。"""
import json
import sqlite3

OP = r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_recon5.json"

# ap 非空的核会话集
con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
ap_kernels = [
    r[0]
    for r in con.execute(
        "SELECT agent_session_id FROM sessions WHERE accessible_paths IS NOT NULL AND accessible_paths != '[]' "
        "AND agent_session_id IS NOT NULL AND agent_session_id != ''"
    ).fetchall()
]
con.close()

result = {"ap_kernel_n": len(ap_kernels)}
hits = []
con = sqlite3.connect(f"file:{OP}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
for k in ap_kernels:
    rows = cur.execute(
        "SELECT data FROM part WHERE session_id=? AND data LIKE '%\"tool\"%' LIMIT 200", (k,)
    ).fetchall()
    read_paths = []
    for (data,) in rows:
        try:
            d = json.loads(data)
        except Exception:
            continue
        tool = d.get("tool") or (d.get("state") or {}).get("tool")
        if tool in ("read", "edit", "grep", "glob"):
            inp = d.get("input") or (d.get("state") or {}).get("input") or {}
            fp = inp.get("filePath") or inp.get("path") or inp.get("pattern")
            if fp:
                read_paths.append(f"{tool}:{fp}")
    if read_paths:
        hits.append({"kernel": k, "n": len(read_paths), "paths": read_paths[:8]})
con.close()

# 全部核会话（不限 ap）里 read 工具路径深度 top——找 depth>3 的
deep = []
con = sqlite3.connect(f"file:{OP}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
rows = cur.execute(
    "SELECT session_id, data FROM part WHERE data LIKE '%\"tool\":\"read\"%' OR data LIKE '%\\\"tool\\\": \\\"read\\\"%' LIMIT 3000"
).fetchall()
for sid, data in rows:
    try:
        d = json.loads(data)
    except Exception:
        continue
    tool = d.get("tool")
    if tool != "read":
        continue
    inp = d.get("input") or {}
    fp = inp.get("filePath") or inp.get("path")
    if fp and fp.count("/") + fp.count("\\") >= 5:
        deep.append({"kernel": sid, "path": fp})
con.close()
result["ap_sessions_with_tools"] = hits
result["deep_read_paths"] = deep[:12]

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
print("ap kernels:", len(ap_kernels), "| with tools:", len(hits))
for h in hits[:8]:
    print(json.dumps(h, ensure_ascii=False))
print("--- deep read paths ---")
for d in deep[:8]:
    print(json.dumps(d, ensure_ascii=False))
