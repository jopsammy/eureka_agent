# -*- coding: utf-8 -*-
"""diag: L-1 二跑 needle 未落地归因"""
import json, sys, time
sys.stdout.reconfigure(encoding="utf-8")
from wlib import (core_sessions, db_core_id, core_msg_count, main_log_json_lines,
                  latest_main_log, p_contains, CHERRY_DB)
import sqlite3

cherry_id = "session_1791270237321_fzt1z0qns"
print("agents.db mapping:", db_core_id(cherry_id))
con = sqlite3.connect(CHERRY_DB)
for r in con.execute("SELECT id, agent_session_id, name, source, created_at FROM sessions WHERE id=?", (cherry_id,)):
    print("row:", r)
con.close()

t0_ms = 1791270249077
news = [s for s in core_sessions() if (s.get("time") or {}).get("created", 0) >= t0_ms - 2000]
print("kernel sessions since t0:", json.dumps(news, ensure_ascii=False)[:600])

# main log errors since t0 window
jl = main_log_json_lines(latest_main_log(), 0)
errs = [j for j in jl if j.get("level") in ("error", "warn")][-25:]
for e in errs:
    print("LOG:", str(e.get("message"))[:140], "|", str(e.get("meta") or e.get("data") or "")[:160])

# agent related lines
agent_lines = p_contains(jl[-400:], "fzt1z0qns")
print("--- lines mentioning session:", len(agent_lines))
for a in agent_lines[-12:]:
    print("SES:", str(a.get("message"))[:150])
