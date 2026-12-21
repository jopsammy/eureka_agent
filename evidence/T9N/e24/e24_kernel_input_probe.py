# -*- coding: utf-8 -*-
"""E24 独立源勘察 2：内核 prompt 准入账（session_input）+ 会话表 + 窗内事件。
只读。核心问题：第二轮指令是否被内核准入（admitted_seq / promoted_seq 是否存在）。"""
import sqlite3, json, sys, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
DB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_kernel_input_probe.json')


def iso(ms):
    try:
        return datetime.datetime.utcfromtimestamp(ms / 1000).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    except Exception:
        return str(ms)


con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

out = {}

# 1) session_input 全量（按 time_created）
rows = cur.execute(
    "select id, session_id, delivery, admitted_seq, promoted_seq, time_created, substr(prompt,1,120) as p from session_input order by time_created"
).fetchall()
out['session_input'] = [dict(r) | {'t_utc': iso(r['time_created'])} for r in rows]

# 2) 事故主会话 + 两个子会话 + 环内出现的会话
sids = ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f14597213ffey001KsI2S3arIS',
        'ses_f145fcfe8ffeNDVFw0Wxv6LMCd', 'ses_f146105efffeJxvTJX0WT7mZOg',
        'ses_f145f70feffe5bTLr0hADBIsgL']
out['sessions'] = []
for sid in sids:
    r = cur.execute("select id, parent_id, title, agent, time_created, time_updated from session where id=?", (sid,)).fetchone()
    out['sessions'].append(dict(r) | {'t_created_utc': iso(r['time_created']), 't_updated_utc': iso(r['time_updated'])} if r else {'id': sid, 'missing': True})

# 3) 窗内事件：event 表 seq 与 type（2026-09-29 05:30Z-05:40Z = 1790659800000..1790660400000）
#    event 表无时间列——用 aggregate_id=session 的 event 以 seq 关联 session_message；此处按 seq 全量取
#    近窗 —— 改用 session_message（有 time_created）
sm = cur.execute(
    "select session_id, type, seq, time_created from session_message where time_created between ? and ? order by time_created",
    (1790659800000, 1790660450000)
).fetchall()
out['session_message_in_window'] = [dict(r) | {'t_utc': iso(r['time_created'])} for r in sm]

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

# 摘要打印
print('session_input rows =', len(out['session_input']))
for r in out['session_input'][-8:]:
    print(f"  {r['t_utc']} sid={r['session_id']} delivery={r['delivery']} admitted_seq={r['admitted_seq']} promoted_seq={r['promoted_seq']} p={r['p'][:60]!r}")
print('window session_message count =', len(out['session_message_in_window']))
