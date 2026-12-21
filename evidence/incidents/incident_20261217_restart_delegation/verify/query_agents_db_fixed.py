import json
import sqlite3

DB = r"C:\Users\jopsa\AppData\Roaming\EurekaAgent\Data\agents.db"
OUT = r"D:\eureka_agent\test_reports\incident_20261217_restart_delegation\raw\agents_db_readonly_fixed.json"
MAIN = "session_1797491930006_22ecwt7mt"
MAIN_KERNEL = "ses_k2wqv4ykh6vmzbqhfwrs57py"
CHILD_KERNEL = "ses_vuvcq2khqkvmc4hmoiunxbnb"

c = sqlite3.connect("file:" + DB.replace("\\", "/") + "?mode=ro", uri=True)
c.row_factory = sqlite3.Row
out = {}


def rows(sql, params=()):
    return [dict(r) for r in c.execute(sql, params).fetchall()]


out["sessions_cols"] = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
out["sessions_count"] = c.execute("SELECT count(*) FROM sessions").fetchone()[0]
out["main_row"] = rows("SELECT * FROM sessions WHERE id=?", (MAIN,))
out["main_row_count"] = c.execute("SELECT count(*) FROM sessions WHERE id=?", (MAIN,)).fetchone()[0]
out["direct_children"] = rows("SELECT * FROM sessions WHERE parent_session_id=? ORDER BY created_at", (MAIN,))
out["direct_children_count"] = len(out["direct_children"])
out["children_count_by_source"] = rows(
    "SELECT source, count(*) n FROM sessions WHERE parent_session_id=? GROUP BY source", (MAIN,)
)
out["main_kernel_bindings"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,accessible_paths,agent_session_id,created_at,updated_at,configuration "
    "FROM sessions WHERE agent_session_id=? OR agent_session_id LIKE ?",
    (MAIN_KERNEL, "%k2wqv4ykh6vmzbqhfwrs57py%"),
)
out["vuvcq_bindings"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,accessible_paths,agent_session_id,created_at,updated_at,configuration "
    "FROM sessions WHERE agent_session_id=? OR id LIKE ?",
    (CHILD_KERNEL, "%m22qnwxxn%"),
)
out["duplicate_agent_session_ids"] = rows(
    "SELECT agent_session_id, count(*) n, group_concat(id) ids FROM sessions "
    "WHERE agent_session_id IS NOT NULL AND agent_session_id<>'' "
    "GROUP BY agent_session_id HAVING n>1 ORDER BY n DESC LIMIT 30"
)
out["duplicate_ids"] = rows(
    "SELECT id, count(*) n FROM sessions GROUP BY id HAVING n>1"
)
out["rows_with_parent_ref_main"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,agent_session_id,configuration "
    "FROM sessions WHERE configuration LIKE ? ORDER BY created_at",
    ('%"parentRef":"' + MAIN + '"%',),
)
out["rows_same_workspace_recent"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,agent_session_id,created_at,updated_at "
    "FROM sessions WHERE workspace_key=? ORDER BY created_at DESC LIMIT 40",
    ("d:/\u89c6\u9891\u4e0e\u97f3\u4e50\u4ea7\u51fa\u6a21\u5757",),
)
out["rows_null_workspace_count"] = c.execute("SELECT count(*) FROM sessions WHERE workspace_key IS NULL").fetchone()[0]
out["rows_null_workspace_recent"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,accessible_paths,agent_session_id,created_at "
    "FROM sessions WHERE workspace_key IS NULL ORDER BY created_at DESC LIMIT 20"
)
out["rows_main_accessible_path"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,accessible_paths,agent_session_id "
    "FROM sessions WHERE accessible_paths LIKE ? OR accessible_paths LIKE ? LIMIT 60",
    ("%eureka_agent%", "%\u89c6\u9891\u4e0e\u97f3\u4e50%"),
)
out["rows_created_today"] = rows(
    "SELECT id,parent_session_id,source,name,workspace_key,agent_session_id,created_at,updated_at "
    "FROM sessions WHERE created_at >= '2026-12-17' ORDER BY created_at DESC LIMIT 60"
)
out["session_messages_cols"] = [r[1] for r in c.execute("PRAGMA table_info(session_messages)")]
out["message_counts_for_main_tree"] = rows(
    "SELECT session_id, count(*) n FROM session_messages WHERE session_id IN "
    "(SELECT id FROM sessions WHERE parent_session_id=? OR id=?) GROUP BY session_id",
    (MAIN, MAIN),
)
out["main_messages"] = rows(
    "SELECT id,session_id,role,created_at,length(content) content_len,substr(content,1,600) content_head "
    "FROM session_messages WHERE session_id=? ORDER BY created_at",
    (MAIN,),
)
out["migrations_recent"] = rows(
    "SELECT * FROM migrations WHERE version>=10000 ORDER BY version"
)
out["probe_rows_today"] = rows(
    "SELECT id,name,agent_session_id,source,parent_session_id,configuration,created_at FROM sessions "
    "WHERE agent_session_id LIKE 'ses_probe%' ORDER BY created_at DESC LIMIT 10"
)
out["rows_config_parentCherry_main"] = rows(
    "SELECT id,parent_session_id,source,name,configuration FROM sessions "
    "WHERE configuration LIKE ? ORDER BY created_at",
    ('%"parentCherryId":"' + MAIN + '"%',),
)

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1, default=str)

print("written", OUT)
print("count", out["sessions_count"], "main_count", out["main_row_count"])
print("children", out["direct_children_count"], [r["id"] for r in out["direct_children"]])
print("dup_kernel", len(out["duplicate_agent_session_ids"]), "dup_id", len(out["duplicate_ids"]))
print("null_ws", out["rows_null_workspace_count"])
print("msg_counts", out["message_counts_for_main_tree"])
print("migrations", out["migrations_recent"])
print("bindings", len(out["main_kernel_bindings"]), len(out["vuvcq_bindings"]))
print("parentRef rows", len(out["rows_with_parent_ref_main"]), "parentCherry rows", len(out["rows_config_parentCherry_main"]))
print("probe_rows", len(out["probe_rows_today"]))
