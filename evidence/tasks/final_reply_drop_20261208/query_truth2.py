import sqlite3
p = r'D:/eureka_agent/modules/模块i_EurekaProkaryon/data/truth_eureka.db'
c = sqlite3.connect('file:' + p + '?mode=ro', uri=True)
SID = 'ses_vxjfgjknmmdtg3d3x2zfi7wk'
out = []
def w(*a): out.append(' '.join(str(x) for x in a))
mx = list(c.execute("select max(seq), count(*) from event where aggregate_id=?", (SID,)))[0]
w('max_seq,event_count =', mx)
w('rm_session seq =', list(c.execute("select seq from rm_session where session_id=?", (SID,))))
for uid in ('b90f763b-7ed6-4fe1-b26e-29b7af254767','f75d0485-ea3a-4e65-b3f2-94961158e00e','fa47bf1a-7780-49fd-afd1-b7f3039b671e','round_msg_syx4ssvw4sob3fazwgwce7a3'):
    n = list(c.execute("select count(*) from event where aggregate_id=? and data like ?", (SID, '%'+uid+'%')))
    m = list(c.execute("select count(*) from rm_message where session_id=? and message_id=?", (SID, uid)))
    w('uid', uid, 'event_hits', n[0][0], 'rm_message_hits', m[0][0])
# created_at of final matching messages
for r in c.execute("select message_id, seq, created_at_ms, role, length(content) from rm_message where session_id=? order by seq", (SID,)):
    w('rm_message', r)
open(r'D:/eureka_agent/test_reports/final_reply_drop_20261208/truth_query2.txt','w',encoding='utf-8').write('\n'.join(out))
