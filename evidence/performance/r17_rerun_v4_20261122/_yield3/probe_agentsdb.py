import json, os, sqlite3
base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
dbp = r'D:\eureka_agent\test_reports\r17\arms\clean\userData-70\Data\agents.db'
print("db mtime:", os.path.getmtime(dbp))
c = sqlite3.connect("file:%s?mode=ro" % dbp.replace('\\','/'), uri=True)
c.execute("PRAGMA query_only=ON")
print("=== schema sessions ===")
for r in c.execute("SELECT sql FROM sqlite_master WHERE name='sessions'"):
    print(r[0])
cols = [r[1] for r in c.execute("PRAGMA table_info(sessions)")]
print("cols:", cols)

samples = [json.loads(l) for l in open(os.path.join(base,'samples.jsonl'), encoding='utf-8')]
def root_cherry(cid):
    p = os.path.join(base, cid, 'run', 'stop_pilot.json')
    d = json.load(open(p, encoding='utf-8'))
    return (d.get('root') or {}).get('cherry'), d

print("\n=== per case: descendants registered in agents.db ===")
for s in samples:
    cid = s['case_id']
    rc, d = root_cherry(cid)
    if not rc:
        print(cid, "no root cherry"); continue
    rows = c.execute("WITH RECURSIVE t(id,parent,kid) AS (SELECT id,parent_session_id,agent_session_id FROM sessions WHERE id=? UNION ALL SELECT s.id,s.parent_session_id,s.agent_session_id FROM sessions s JOIN t ON s.parent_session_id=t.id) SELECT id,parent,kid FROM t",(rc,)).fetchall()
    reason = s.get('invalid_class') or ('PASS' if s.get('valid') else s.get('invalid_reason'))
    print(f"{cid} root={rc} cls={reason} max_node={s.get('max_node')} registered_desc={len(rows)} rows={rows[:8]}")
