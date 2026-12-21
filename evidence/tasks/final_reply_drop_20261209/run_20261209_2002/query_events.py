# -*- coding: utf-8 -*-
"""Read-only inspection of Prokaryon truth_eureka.db event table.
Reconstructs durable event ordering (step.ended / text / terminal) for recent sessions.
NO writes. Opens sqlite read-only via URI mode=ro.
"""
import json, sqlite3, sys, os

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True, timeout=10)
con.row_factory = sqlite3.Row
cur = con.cursor()

print("=== distinct event types (count, last day) ===")
q = """SELECT type, COUNT(*) c, MAX(appended_at_ms) mx
       FROM event GROUP BY type ORDER BY mx DESC"""
for r in cur.execute(q):
    print(f"{r['c']:>8}  {r['mx']}  {r['type']}")

print("\n=== recent aggregates (sessions) by last event ===")
q2 = """SELECT aggregate_id, COUNT(*) n, MAX(appended_at_ms) mx, MAX(seq) maxseq
        FROM event GROUP BY aggregate_id ORDER BY mx DESC LIMIT 12"""
rows = list(cur.execute(q2))
for r in rows:
    print(f"{r['mx']}  seq<={r['maxseq']:<6} n={r['n']:<5} {r['aggregate_id']}")

# dump ordering for the most recent aggregates that have text + terminal
print("\n=== per-session final ordering (relevant types) ===")
REL = ('%text%','%step.ended%','%step.failed%','%terminal%','%message%')
for agg in [r['aggregate_id'] for r in rows]:
    like = " OR ".join("type LIKE ?" for _ in REL)
    q3 = f"""SELECT seq, type, appended_at_ms, data FROM event
             WHERE aggregate_id=? AND ({like})
             ORDER BY seq"""
    evs = list(cur.execute(q3, (agg, *REL)))
    if not evs:
        continue
    # only show sessions that contain a step.ended or terminal AND some text/part.text
    types = {e['type'] for e in evs}
    has_term = any('terminal' in t or 'step.ended' in t for t in types)
    has_text = any('text' in t for t in types)
    if not (has_term and has_text):
        continue
    print(f"\n--- {agg} ---")
    for e in evs:
        try:
            d = json.loads(e['data'])
        except Exception:
            d = {}
        keys = {}
        for k in ('finish','text','delta','messageID','message_id','partID','part_id','sessionID','reason','terminal_reason'):
            if k in d:
                v = d[k]
                if isinstance(v, str) and len(v) > 40:
                    v = f"<len={len(v)}> " + v[:30].replace("\n"," ")
                keys[k] = v
        extra = json.dumps(keys, ensure_ascii=False)
        print(f"  seq={e['seq']:<6} t={e['appended_at_ms']} {e['type']:<28} {extra[:200]}")

con.close()
