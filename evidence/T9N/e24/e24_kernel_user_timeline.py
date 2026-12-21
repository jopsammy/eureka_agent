# -*- coding: utf-8 -*-
"""E24 独立源勘察 4：2026-09-29 全天 user 消息时序（跨会话）——定位「第二轮指令」是否落内核。
同时输出事故主会话 ses_f145c1585 全量消息与 session 元数据。只读。"""
import sqlite3, json, sys, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
DB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_kernel_user_timeline.json')


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

# 2026-09-29 全天（UTC）
LO, HI = 1790620800000, 1790707200000  # 2026-09-29T00:00Z .. 2026-09-30T00:00Z
rows = cur.execute("select id, session_id, time_created, data from message where time_created between ? and ? order by time_created", (LO, HI)).fetchall()
users, others = [], []
for r in rows:
    try:
        d = json.loads(r['data']); role = d.get('role')
    except Exception:
        role = '?'
    item = {'id': r['id'], 'session_id': r['session_id'], 't_utc': iso(r['time_created']), 'role': role}
    (users if role == 'user' else others).append(item)

out = {'day_utc': [iso(LO), iso(HI)], 'user_messages': users, 'total_messages': len(rows)}

# 事故主会话全量
SID = 'ses_f145c1585ffeA9pMs22iSVjQR4'
allm = cur.execute("select id, time_created, data from message where session_id=? order by time_created", (SID,)).fetchall()
sess_msgs = []
for r in allm:
    d = json.loads(r['data'])
    sess_msgs.append({'id': r['id'], 't_utc': iso(r['time_created']), 'role': d.get('role'), 'parentID': d.get('parentID')})
out['incident_main_session'] = {'session_id': SID, 'messages': sess_msgs, 'count': len(sess_msgs)}

# session 元数据（事故相关）
sids = ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f14597213ffey001KsI2S3arIS']
out['session_meta'] = []
for sid in sids:
    r = cur.execute("select id, parent_id, title, agent, model, time_created, time_updated from session where id=?", (sid,)).fetchone()
    if r:
        out['session_meta'].append(dict(r) | {'t_created_utc': iso(r['time_created']), 't_updated_utc': iso(r['time_updated'])})

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

print('total messages on 2026-09-29 =', len(rows))
print('--- user messages 2026-09-29 (UTC) ---')
for u in users:
    print(' ', u['t_utc'], u['session_id'])
print('--- incident main session messages ---')
for m in sess_msgs:
    print(' ', m['t_utc'], m['role'])
print('--- session meta ---')
for s in out['session_meta']:
    print(' ', s['id'], '| parent=', s['parent_id'], '| agent=', s['agent'], '| title=', s['title'], '| created', s['t_created_utc'], '| updated', s['t_updated_utc'])
