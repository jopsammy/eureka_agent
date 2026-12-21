import sqlite3, json
p = r'D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db'
c = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
SID = 'ses_vxjfgjknmmdtg3d3x2zfi7wk'
out = []
def w(*a): out.append(' '.join(str(x) for x in a))
w('=== events 105..121 ===')
for seq, typ, data, ts in c.execute("select seq,type,data,appended_at_ms from event where aggregate_id=? and seq between 105 and 121 order by seq", (SID,)):
    extra = ''
    try:
        d = json.loads(data)
        if typ == 'part.text':
            extra = ' textlen=%d' % len(d.get('text') or '')
        elif typ == 'message.assistant':
            extra = ' textlen=%d' % len(d.get('text') or '')
        elif typ == 'session.terminal':
            extra = ' reason=%s' % d.get('reason')
        elif typ == 'tool.call':
            extra = ' tool=%s' % (d.get('tool') or d.get('name'))
        elif typ == 'tool.result':
            extra = ' ok=%s' % d.get('ok')
    except Exception:
        pass
    w('seq', seq, typ, 'at', ts, extra)
w('\n=== rm_message after 105 ===')
for r in c.execute("select message_id,seq,created_at_ms,role,length(content),substr(content,1,80) from rm_message where session_id=? and seq>105 order by seq", (SID,)):
    w(r)
w('\n=== rm_session now ===')
for r in c.execute("select session_id,state,seq,terminal_reason,updated_at_ms from rm_session where session_id=?", (SID,)):
    w(r)
open(r'D:/eureka_agent/test_reports/final_reply_drop_20261208/truth_query3.txt','w',encoding='utf-8').write('\n'.join(out))
