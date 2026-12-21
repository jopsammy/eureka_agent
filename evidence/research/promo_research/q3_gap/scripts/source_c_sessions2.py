# -*- coding: utf-8 -*-
"""Source C: count + sample human user messages in eureka sessions (read-only).

Rules:
 - project dir starts with D:/eureka_agent
 - top-level sessions only (parent_id IS NULL) -> human-facing; child 'user' rows are agent prompts
 - human-facing agents: eureka / build / Lelouch* / Entelechy / lelouch-a / schneizel-b
 - dedupe by session id / message id across the two DBs (they overlap in Oct-Nov)
 - sample 200 user messages (seed) and fetch first text part (<=240 chars)
No long text stored; sample kept short for semantic coding.
"""
import sqlite3, os, json, datetime, random, time

MAX_SECONDS = 240  # code-level wall for read-only audit queries

DBS = [
    ('opencode.db', os.path.expanduser(r'~\.local\share\opencode\opencode.db')),
    ('opencode-dev.db', os.path.expanduser(r'~\.local\share\opencode\opencode-dev.db')),
]
OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\source_c_sessions.json'
SAMPLE = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\sample_user_msgs.tsv'

HUMAN_AGENTS = {'eureka', 'build', 'Lelouch', 'Lelouch-discuss', 'Lelouchomp',
                'Lelouchomp2', 'Lelouchomp2-s', 'lelouch-a', 'schneizel-b',
                'Entelechy', 'LelouchTest'}

def ro(path):
    con = sqlite3.connect('file:%s?mode=ro' % path.replace('\\', '/'), uri=True, timeout=60)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=60000')
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > MAX_SECONDS else 0, 10000)
    return con

def ts(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).isoformat()
    except Exception:
        return None

def main():
    sids = {}
    msgs = {}
    per_db = {}
    for name, path in DBS:
        con = ro(path); cur = con.cursor()
        row = {}
        q = ("SELECT id, agent, parent_id, directory, time_created FROM session "
             "WHERE directory LIKE 'D:/eureka_agent%'")
        for sid, agent, parent, directory, tc in cur.execute(q):
            row[sid] = (agent, parent, directory, tc)
        per_db[name] = {'sessions_all': len(row)}
        n_top_human = 0
        for sid, (agent, parent, directory, tc) in row.items():
            if sid in sids:
                continue
            sids[sid] = (name, agent, parent, directory, tc)
            if parent is None and agent in HUMAN_AGENTS:
                n_top_human += 1
        per_db[name]['top_human_sessions'] = n_top_human
        con.close()

    # messages: query per DB, dedupe by message id
    for name, path in DBS:
        con = ro(path); cur = con.cursor()
        q = ("SELECT m.id, m.session_id, m.time_created, m.data FROM message m "
             "JOIN session s ON m.session_id=s.id "
             "WHERE s.directory LIKE 'D:/eureka_agent%' "
             "AND m.data LIKE '%\"role\":\"user\"%'")
        n = 0
        for mid, sid, tc, data in cur.execute(q):
            if mid in msgs:
                continue
            meta = sids.get(sid)
            if not meta:
                continue
            dbname, agent, parent, directory, stc = meta
            if parent is not None:
                continue
            if agent not in HUMAN_AGENTS:
                continue
            if '"role":"user"' not in data:
                continue
            msgs[mid] = {'id': mid, 'session_id': sid, 'time': tc, 'agent': agent}
            n += 1
        per_db[name]['user_msgs_kept'] = n
        con.close()

    # monthly distribution
    by_month = {}
    for m in msgs.values():
        key = datetime.datetime.fromtimestamp(m['time'] / 1000, datetime.timezone.utc).strftime('%Y-%m')
        by_month[key] = by_month.get(key, 0) + 1

    # sample
    random.seed(20261207)
    ids = sorted(msgs.keys())
    picked = random.sample(ids, min(200, len(ids)))
    samples = []
    # fetch text part per picked message from the DB that owns the session
    dbmap = {n: ro(p) for n, p in DBS}
    for mid in picked:
        m = msgs[mid]
        dbname = sids[m['session_id']][0]
        con = dbmap[dbname]; cur = con.cursor()
        txt = ''
        try:
            q = ("SELECT data FROM part WHERE message_id=? "
                 "AND (data LIKE '%\"type\":\"text\"%' OR data LIKE '%\"text\"%') LIMIT 5")
            for (pd,) in cur.execute(q, (mid,)):
                try:
                    o = json.loads(pd)
                except Exception:
                    continue
                t = o.get('text')
                if t:
                    txt = t
                    break
            if not txt:
                # fallback: any part text field
                for (pd,) in cur.execute("SELECT data FROM part WHERE message_id=? LIMIT 8", (mid,)):
                    try:
                        o = json.loads(pd)
                    except Exception:
                        continue
                    if o.get('text'):
                        txt = o['text']; break
        except Exception:
            pass
        samples.append({'id': mid, 'session': m['session_id'], 'time': ts(m['time']),
                        'agent': m['agent'], 'text': (txt or '').replace('\n', ' ')[:240]})
    for n, c in dbmap.items():
        c.close()

    result = {
        'per_db': per_db,
        'combined': {
            'sessions_all_eureka_dir': len(sids),
            'top_level_human_sessions': sum(1 for v in sids.values() if v[2] is None and v[1] in HUMAN_AGENTS),
            'user_messages_top_human': len(msgs),
            'by_month': dict(sorted(by_month.items())),
        },
        'sample_size': len(samples),
        'samples': samples,
    }
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    json.dump(result['combined'], open(os.path.join(os.path.dirname(OUT), 'source_c_sessions_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    with open(SAMPLE, 'w', encoding='utf-8') as f:
        f.write('idx\tdate\tagent\ttext\n')
        for i, s in enumerate(samples):
            f.write('%d\t%s\t%s\t%s\n' % (i, s['time'], s['agent'], s['text']))
    print(json.dumps(result['combined'], ensure_ascii=False, indent=2))
    print('per_db', json.dumps(per_db, ensure_ascii=False))
    print('sample ->', SAMPLE)

if __name__ == '__main__':
    main()
