# -*- coding: utf-8 -*-
"""Sample question-tool parts + monthly counts (read-only)."""
import sqlite3, os, json, datetime, collections

OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\sample_questions.tsv'
rows = []
for name in ['opencode-dev.db', 'opencode.db']:
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    cur = con.cursor()
    q = ("SELECT p.session_id, p.time_created, p.data FROM part p "
         "JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for sid, tc, data in cur.execute(q):
        try:
            o = json.loads(data)
        except Exception:
            continue
        st = o.get('state') or {}
        inp = st.get('input') or {}
        qs = inp.get('questions') or inp.get('question') or ''
        if isinstance(qs, list):
            qtxt = ' | '.join((x.get('question', '') if isinstance(x, dict) else str(x)) for x in qs)
        else:
            qtxt = str(qs)
        rows.append({'db': name, 'session': sid, 'time': tc, 'agent': o.get('agent', ''),
                     'q': qtxt.replace('\n', ' ')[:220]})
    con.close()

rows.sort(key=lambda r: r['time'])
bym = collections.Counter(datetime.datetime.fromtimestamp(r['time'] / 1000, datetime.timezone.utc).strftime('%Y-%m') for r in rows)
print('total question parts', len(rows))
print('by month', dict(sorted(bym.items())))
with open(OUT, 'w', encoding='utf-8') as f:
    f.write('idx\tdate\tdb\tq\n')
    step = max(1, len(rows) // 150)
    for i, r in enumerate(rows[::step][:150]):
        f.write('%d\t%s\t%s\t%s\n' % (i, datetime.datetime.fromtimestamp(r['time'] / 1000, datetime.timezone.utc).isoformat(), r['db'], r['q'][:180]))
print('sample ->', OUT)
print('\n--- 30 spread samples ---')
step = max(1, len(rows) // 30)
for r in rows[::step][:30]:
    print(datetime.datetime.fromtimestamp(r['time'] / 1000, datetime.timezone.utc).strftime('%m-%d'), '|', r['q'][:160])
