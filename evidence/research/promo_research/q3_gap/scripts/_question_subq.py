# -*- coding: utf-8 -*-
"""Count sub-questions inside question-tool calls (read-only)."""
import sqlite3, os, json, collections

dist = collections.Counter(); total_sub = 0; total_calls = 0
for name in ['opencode-dev.db', 'opencode.db']:
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    cur = con.cursor()
    q = ("SELECT p.data FROM part p JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for (data,) in cur.execute(q):
        try:
            o = json.loads(data)
        except Exception:
            continue
        inp = (o.get('state') or {}).get('input') or {}
        qs = inp.get('questions')
        if isinstance(qs, list):
            k = len(qs)
        elif qs:
            k = 1
        else:
            k = 0
        dist[k] += 1; total_sub += k; total_calls += 1
    con.close()
print('calls', total_calls, 'sub-questions', total_sub, 'avg', round(total_sub / max(1, total_calls), 2))
print('distribution of sub-questions per call:', dict(sorted(dist.items())))
