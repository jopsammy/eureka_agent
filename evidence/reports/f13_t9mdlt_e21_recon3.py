# -*- coding: utf-8 -*-
"""f13 统一 MDLT 批 · E21 会话勘察 v3：part.data JSON 里找 read 工具（file.text）路径。"""
import json
import sqlite3

OP = r"C:\Users\jopsa\.local\share\opencode\opencode-dev.db"
AG = r"C:\Users\jopsa\AppData\Roaming\CherryStudioDev\Data\agents.db"
OUT = r"d:\eureka_agent\test_reports\f13_t9mdlt_e21_recon.json"

result = {}
con = sqlite3.connect(f"file:{OP}?mode=ro", uri=True, timeout=10)
cur = con.cursor()

# 最近 4000 个 part 里找 tool 型 read（data JSON 含 {"type":"tool","tool":"read"}）
rows = cur.execute(
    "SELECT session_id, data FROM part WHERE data LIKE '%\"tool\"%' ORDER BY time_created DESC LIMIT 4000"
).fetchall()
tool_by_session = {}
for sid, data in rows:
    try:
        d = json.loads(data)
    except Exception:
        continue
    tool = d.get("tool") or (d.get("state") or {}).get("tool")
    if tool in ("read", "edit", "grep", "glob"):
        # 路径提取：input.filePath / state.input.filePath
        inp = d.get("input") or (d.get("state") or {}).get("input") or {}
        fp = inp.get("filePath") or inp.get("path") or (inp.get("pattern") if tool == "grep" else None)
        if fp:
            tool_by_session.setdefault(sid, {"tools": [], "paths": []})
            tool_by_session[sid]["tools"].append(tool)
            tool_by_session[sid]["paths"].append(fp)
con.close()

# 只留 top 会话
top = dict(sorted(tool_by_session.items(), key=lambda kv: -len(kv[1]["tools"]))[:10])
result["sessions_with_tools"] = {
    sid: {"n_tools": len(v["tools"]), "paths_sample": list(dict.fromkeys(v["paths"]))[:10]} for sid, v in top.items()
}

# cherry 映射 + accessible_paths
con = sqlite3.connect(f"file:{AG}?mode=ro", uri=True, timeout=10)
cur = con.cursor()
mapping = []
for sid in top:
    rows = cur.execute(
        "SELECT id, name, configuration FROM sessions WHERE agent_session_id=? AND parent_session_id IS NULL",
        (sid,),
    ).fetchall()
    for r in rows:
        cfg = {}
        try:
            cfg = json.loads(r[2]) if r[2] else {}
        except Exception:
            pass
        mapping.append({
            "kernel": sid, "cherry": r[0], "name": (r[1] or "")[:40],
            "accessible_paths": cfg.get("accessiblePaths") or cfg.get("accessible_paths"),
            "mirror": cfg.get("mirror"), "source_cfg": cfg.get("kind"),
        })
con.close()
result["cherry_mapping"] = mapping

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(result, fh, ensure_ascii=False, indent=1)
for sid, v in result["sessions_with_tools"].items():
    print(sid, "n_tools:", v["n_tools"], "paths:", v["paths_sample"][:4])
print("---mapping---")
for m in mapping:
    print(json.dumps(m, ensure_ascii=False))
