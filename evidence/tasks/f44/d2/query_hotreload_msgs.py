import sqlite3, json
db = r'D:\eureka_agent\test_reports\instances\dev-251\userData\Data\agents.db'
sid = 'session_1796204804981_tbj9ffn77'
c = sqlite3.connect(db)
cols = [d[1] for d in c.execute('PRAGMA table_info(session_messages)')]
print('cols', cols)
rows = list(c.execute('SELECT * FROM session_messages WHERE session_id=? ORDER BY id', (sid,)))
print('rows', len(rows))
for r in rows:
    d = dict(zip(cols, r))
    content = d.get('content')
    try:
        content = json.loads(content) if isinstance(content, str) else content
    except Exception:
        pass
    print(json.dumps({k: d.get(k) for k in ('id', 'role', 'agent_session_id')}, ensure_ascii=False),
          'CONTENT=', json.dumps(content, ensure_ascii=False)[:500])
c.close()
