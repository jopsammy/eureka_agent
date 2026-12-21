import sqlite3, os, glob, json

root = r'D:\eureka_agent\modules'
cands = glob.glob(os.path.join(root, '*EurekaProkaryon', 'data', 'truth_eureka.db'))
print('candidates:', cands)
db = cands[0]
print('db:', db, 'size:', os.path.getsize(db))
uri = 'file:' + db.replace('\\', '/') + '?mode=ro'
con = sqlite3.connect(uri, uri=True)
cur = con.cursor()
print('tables:', [r[0] for r in cur.execute("SELECT name FROM sqlite_master WHERE type='table'")])
for t in ['event', 'outbox']:
    try:
        cols = [r[1] for r in cur.execute(f'PRAGMA table_info({t})')]
        print(t, 'cols:', cols)
    except Exception as e:
        print(t, 'err', e)

def win(start_ms, end_ms, label):
    print('\n===', label, '===')
    try:
        rows = cur.execute("SELECT count(*), max(length(CAST(data AS BLOB))), max(length(data)) FROM event WHERE appended_at_ms >= ? AND appended_at_ms < ?", (start_ms, end_ms)).fetchone()
        print('event count,max_bytes,max_chars:', rows)
        top = cur.execute("SELECT event_id, type, aggregate_id, seq, appended_at_ms, length(CAST(data AS BLOB)) AS n FROM event WHERE appended_at_ms >= ? AND appended_at_ms < ? ORDER BY length(CAST(data AS BLOB)) DESC LIMIT 8", (start_ms, end_ms)).fetchall()
        for r in top:
            print('TOP', r)
    except Exception as e:
        print('event query err', e)
    try:
        # inspect outbox schema based on columns
        cols = [r[1] for r in cur.execute('PRAGMA table_info(outbox)')]
        pcol = 'payload' if 'payload' in cols else None
        tcol = next((c for c in cols if 'time' in c.lower() or 'ms' in c.lower() or 'created' in c.lower()), None)
        if pcol and tcol:
            rows = cur.execute(f"SELECT count(*), max(length(CAST({pcol} AS BLOB))), max(length({pcol})) FROM outbox WHERE {tcol} >= ? AND {tcol} < ?", (start_ms, end_ms)).fetchone()
            print(f'outbox({tcol}) count,max_bytes,max_chars:', rows)
    except Exception as e:
        print('outbox query err', e)

win(1797522300000, 1797522840000, '23:45-23:54')
win(1797521640000, 1797522840000, '23:34-23:54')

# Also max over 23:30-23:54 and 23:45-23:54 event type counts for context
print('\n=== type counts 23:45-23:54 ===')
for r in cur.execute("SELECT type, count(*), max(length(CAST(data AS BLOB))) FROM event WHERE appended_at_ms >= 1797522300000 AND appended_at_ms < 1797522840000 GROUP BY type ORDER BY 3 DESC LIMIT 15"):
    print(r)
con.close()
