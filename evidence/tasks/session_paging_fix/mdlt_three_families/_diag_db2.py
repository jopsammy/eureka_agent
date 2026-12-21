# -*- coding: utf-8 -*-
"""DIAGNOSTIC ONLY (non-evidence): agents table + sessions mapping for dev-58."""
import json
import sqlite3

LOCAL_DB = r"D:\eureka_agent\test_reports\instances\dev-58\userData\Data\agents.db"
OUT = r"D:\eureka_agent\test_reports\session_paging_fix\mdlt_three_families\_diag_db2.json"
c = sqlite3.connect("file:%s?mode=ro" % LOCAL_DB, uri=True, timeout=5)
c.row_factory = sqlite3.Row
out = {}
out["agents_cols"] = [d[1] for d in c.execute("pragma table_info(agents)")]
out["agents_rows"] = [dict(r) for r in c.execute("select * from agents")]
out["sessions_recent"] = [dict(r) for r in c.execute(
    "select id, agent_type, agent_id, name, source, parent_session_id, agent_session_id, created_at "
    "from sessions order by rowid desc limit 15")]
out["sessions_by_source"] = [dict(r) for r in c.execute(
    "select source, count(*) n from sessions group by source order by n desc")]
out["paren_pairs"] = [dict(r) for r in c.execute(
    "select id, name, source, parent_session_id, agent_session_id from sessions "
    "where parent_session_id is not null and parent_session_id <> '' order by rowid desc limit 10")]
with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=2, default=str)
print("WROTE", OUT, list(out.keys()))
