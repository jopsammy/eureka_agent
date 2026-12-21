# -*- coding: utf-8 -*-
import sqlite3, os, json

db = r"D:\eureka_agent\test_reports\instances\dev-47\userData\Data\agents.db"
con = sqlite3.connect("file:%s?mode=ro" % db.replace("\\", "/"), uri=True)
try:
    out = {}
    out["agents"] = con.execute("SELECT id,type,model,plan_model,small_model FROM agents").fetchall()
    rows = con.execute(
        "SELECT id,agent_type,agent_id,model,name,created_at FROM sessions "
        "ORDER BY created_at DESC LIMIT 12").fetchall()
    out["recent_sessions"] = rows
    # distinct non-empty models
    out["session_models"] = con.execute(
        "SELECT model, COUNT(*) FROM sessions GROUP BY model").fetchall()
finally:
    con.close()
print(json.dumps(out, ensure_ascii=False, indent=1))
