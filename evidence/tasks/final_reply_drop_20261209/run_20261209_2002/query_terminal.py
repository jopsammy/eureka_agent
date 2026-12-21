# -*- coding: utf-8 -*-
"""Read-only: reconstruct durable ordering around session.terminal for recent sessions.
Writes UTF-8 output to file (console is GBK).
"""
import json, sqlite3, io

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
OUT = r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\events_dump.txt"
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True, timeout=15)
con.row_factory = sqlite3.Row
cur = con.cursor()
buf = io.StringIO()

def p(*a): print(*a, file=buf)

def dget(data, *keys):
    try: d = json.loads(data)
    except Exception: d = {}
    out = {}
    for k in keys:
        if k in d:
            v = d[k]
            if isinstance(v, str) and len(v) > 34:
                v = f"<len={len(v)}>"
            out[k] = v
    return out

p("=== recent aggregates ===")
rows = list(cur.execute("""SELECT aggregate_id, COUNT(*) n, MAX(appended_at_ms) mx
                            FROM event GROUP BY aggregate_id ORDER BY mx DESC LIMIT 15"""))
for r in rows:
    p(f"  {r['mx']}  n={r['n']:<5} {r['aggregate_id']}")

p("\n=== ordering around session.terminal (each terminal: 14 before, 6 after) ===")
for r in rows:
    agg = r['aggregate_id']
    terms = list(cur.execute("""SELECT seq, data, appended_at_ms FROM event
                                WHERE aggregate_id=? AND type='session.terminal' ORDER BY seq""", (agg,)))
    if not terms:
        continue
    p(f"\n############ {agg}  (terminals={len(terms)}) ############")
    for t in terms:
        try: reason = json.loads(t['data']).get('reason')
        except Exception: reason = '?'
        lo, hi = t['seq']-14, t['seq']+6
        evs = list(cur.execute("""SELECT seq, type, appended_at_ms, data FROM event
                                  WHERE aggregate_id=? AND seq>=? AND seq<=? ORDER BY seq""",
                               (agg, lo, hi)))
        p(f"\n--- terminal seq={t['seq']} reason={reason} t={t['appended_at_ms']} ---")
        prev_t = None
        for e in evs:
            gap = '' if prev_t is None else f" (+{e['appended_at_ms']-prev_t}ms)"
            prev_t = e['appended_at_ms']
            if e['type'] in ('session.terminal','session.status','message.assistant','part.text','part.text.started','part.text.ended'):
                ex = json.dumps(dget(e['data'],'reason','text','message_id','status','state'), ensure_ascii=False)
            elif e['type']=='part.text.delta':
                d = dget(e['data'],'text'); ex = json.dumps(d, ensure_ascii=False)
            else:
                ex = ''
            mark = ' <== TERMINAL' if e['seq']==t['seq'] else ''
            p(f"  seq={e['seq']:<5} {e['type']:<22} {e['appended_at_ms']}{gap} {ex[:120]}{mark}")

con.close()
with open(OUT, 'w', encoding='utf-8') as f:
    f.write(buf.getvalue())
print("WROTE", OUT)
