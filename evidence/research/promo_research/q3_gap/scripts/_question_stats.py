# -*- coding: utf-8 -*-
"""Question-tool parts: agent / top-level / distinct-text stats (read-only)."""
import sqlite3, os, json, collections, hashlib

def ro(name):
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    return con

stats = collections.Counter()
agents = collections.Counter()
sess = collections.Counter()
texts = {}
per_session = {}
for name in ['opencode-dev.db', 'opencode.db']:
    con = ro(name); cur = con.cursor()
    q = ("SELECT p.session_id, p.time_created, p.data, s.agent, s.parent_id FROM part p "
         "JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for sid, tc, data, agent, parent in cur.execute(q):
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
        h = hashlib.md5(qtxt.encode('utf-8')).hexdigest()[:12]
        texts[h] = qtxt[:120]
        agents[agent] += 1
        sess[sid] += 1
        per_session.setdefault(sid, []).append(h)
        stats['total'] += 1
        if parent is None:
            stats['top_level'] += 1
        else:
            stats['child'] += 1
    con.close()

print('total', stats['total'], 'top', stats['top_level'], 'child', stats['child'])
print('distinct question texts', len(texts))
all_h = [h for hs in per_session.values() for h in hs]
print('distinct (session,text) pairs', len(set((sid, h) for sid, hs in per_session.items() for h in hs)))
print('agents', agents.most_common(12))
print('sessions with questions', len(sess), 'max per session', max(sess.values()) if sess else 0)
print('top sessions', sess.most_common(8))
