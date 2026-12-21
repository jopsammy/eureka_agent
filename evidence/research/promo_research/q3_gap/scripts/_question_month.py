# -*- coding: utf-8 -*-
"""Question calls per month (distinct text) + top-session sample (read-only)."""
import sqlite3, os, json, collections, datetime, hashlib

def ro(name):
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    return con

rows = []
for name in ['opencode-dev.db', 'opencode.db']:
    con = ro(name); cur = con.cursor()
    q = ("SELECT p.session_id, p.time_created, p.data FROM part p JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for sid, tc, data in cur.execute(q):
        try:
            o = json.loads(data)
        except Exception:
            continue
        inp = (o.get('state') or {}).get('input') or {}
        qs = inp.get('questions')
        if isinstance(qs, list):
            qt = ' | '.join((x.get('question', '') if isinstance(x, dict) else str(x)) for x in qs)
        else:
            qt = str(qs or '')
        rows.append((sid, tc, qt))
    con.close()

bym = collections.defaultdict(lambda: {'calls': 0, 'texts': set(), 'sub': 0})
for sid, tc, qt in rows:
    m = datetime.datetime.fromtimestamp(tc / 1000, datetime.timezone.utc).strftime('%Y-%m')
    bym[m]['calls'] += 1
    bym[m]['texts'].add(hashlib.md5(qt.encode()).hexdigest())
    # sub count unavailable here; calls only
print('month  calls  distinct_texts')
for m in sorted(bym):
    print('%s  %4d  %4d' % (m, bym[m]['calls'], len(bym[m]['texts'])))

# top session sample
top = 'ses_e5340c683ffe1OdHz6hMQz0sjM'
print('\n--- top session %s first 12 questions ---' % top)
n = 0
for sid, tc, qt in sorted(rows, key=lambda r: r[1]):
    if sid == top and n < 12:
        print(datetime.datetime.fromtimestamp(tc / 1000, datetime.timezone.utc).strftime('%m-%d %H:%M'), '|', qt[:170])
        n += 1
