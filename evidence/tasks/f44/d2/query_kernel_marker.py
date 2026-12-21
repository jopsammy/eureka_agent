import sqlite3, json, re
db = r'D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db'
c = sqlite3.connect('file:' + db + '?mode=ro', uri=True)

def head(s, n=260):
    return (s or '').replace('\n', ' ')[:n]

print("=== recent sessions ===")
for sid, agent, state, upd in c.execute(
        "SELECT session_id, agent, state, updated_at_ms FROM rm_session ORDER BY updated_at_ms DESC LIMIT 8"):
    print(sid, agent, state, upd)

# find any message/part mentioning MARKER across all
print("=== messages containing MARKER (last 10) ===")
for row in c.execute(
        "SELECT message_id, session_id, role, content FROM rm_message WHERE content LIKE '%MARKER%' ORDER BY seq DESC LIMIT 10"):
    print(row[0], row[1], row[2], head(row[3], 300))

print("=== parts containing MARKER (last 10) ===")
for row in c.execute(
        "SELECT part_id, session_id, type, data FROM rm_part WHERE data LIKE '%MARKER%' ORDER BY seq DESC LIMIT 10"):
    print(row[0], row[1], row[2], head(row[3], 300))

# dump roles per recent session
print("=== roles in last 3 sessions ===")
for sid, in c.execute("SELECT session_id FROM rm_session ORDER BY updated_at_ms DESC LIMIT 3"):
    print("--- session", sid)
    for role, cnt in c.execute("SELECT role, COUNT(*) FROM rm_message WHERE session_id=? GROUP BY role", (sid,)):
        print("   role", role, cnt)
    for pid, typ, data in c.execute("SELECT part_id, type, data FROM rm_part WHERE session_id=? ORDER BY seq DESC LIMIT 6", (sid,)):
        print("   part", typ, head(data, 200))
c.close()
