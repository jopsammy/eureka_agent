import sqlite3, json
p = r'D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db'
c = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
SID = 'ses_vxjfgjknmmdtg3d3x2zfi7wk'
out = []
def w(*a):
    out.append(' '.join(str(x) for x in a))

w('=== rm_session ===')
for r in c.execute("select session_id,state,version,seq,agent,terminal_reason from rm_session where session_id=?", (SID,)):
    w(r)
w('\n=== event seq 100..108 ===')
for r in c.execute("select seq,type,durable,length(data) from event where aggregate_id=? and seq between 100 and 108 order by seq", (SID,)):
    w(r)
w('\n=== event seq 95..115 (full data for text-ish) ===')
for seq, typ, data in c.execute("select seq,type,data from event where aggregate_id=? and seq between 95 and 115 order by seq", (SID,)):
    if 'text' in typ or 'message' in typ or 'terminal' in typ:
        w('seq', seq, typ, 'datalen', len(data or ''))
        if seq in (103, 104):
            w('  data:', (data or '')[:600])
w('\n=== rm_message tail ===')
for r in c.execute("select message_id,role,seq,created_at_ms,length(content) from rm_message where session_id=? order by seq desc limit 6", (SID,)):
    w(r)
w('\n=== rm_part tail ===')
for r in c.execute("select part_id,message_id,seq,type,length(data) from rm_part where session_id=? order by seq desc limit 8", (SID,)):
    w(r)
w('\n=== rm_terminal ===')
for r in c.execute("select * from rm_terminal where session_id=?", (SID,)):
    w(r)
open(r'D:/eureka_agent/test_reports/final_reply_drop_20261208/truth_query.txt', 'w', encoding='utf-8').write('\n'.join(out))
# also dump the content of seq103/104 rm rows
