# -*- coding: utf-8 -*-
"""E24 独立源勘察 3：内核 message 表——事故主会话/子会话在窗内的用户/助手消息时序。
判定 (b)：第二轮指令是否作为 user 消息落到内核库（=是否送达内核）。只读。"""
import sqlite3, json, sys, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
DB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_kernel_message_probe.json')


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


con = sqlite3.connect(f'file:{DB}?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()


def msg_rows(sid, lo, hi):
    rows = cur.execute(
        "select id, session_id, time_created, time_updated, data from message where session_id=? and time_created between ? and ? order by time_created",
        (sid, lo, hi)
    ).fetchall()
    res = []
    for r in rows:
        try:
            d = json.loads(r['data'])
            role = d.get('role')
            text = ''
            # data.info? or data.role
        except Exception:
            role, text = '?', ''
        res.append({'id': r['id'], 't_utc': iso(r['time_created']), 't_upd_utc': iso(r['time_updated']), 'role': role})
    return res


LO, HI = 1790658000000, 1790662200000  # 2026-09-29 04:40Z .. 05:50Z
out = {'window_utc': [iso(LO), iso(HI)], 'sessions': {}}
for sid in ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f14597213ffey001KsI2S3arIS',
            'ses_f145fcfe8ffeNDVFw0Wxv6LMCd', 'ses_f146105efffeJxvTJX0WT7mZOg',
            'ses_f145f70feffe5bTLr0hADBIsgL', 'ses_f146030d2ffe3G2cIQOhNhb2Yo']:
    out['sessions'][sid] = msg_rows(sid, LO, HI)

# 全库在窗内的所有消息（不限会话）——看是否有其他会话在窗内有 user 消息
allrows = cur.execute(
    "select id, session_id, time_created, data from message where time_created between ? and ? order by time_created", (LO, HI)
).fetchall()
allm = []
for r in allrows:
    try:
        d = json.loads(r['data']); role = d.get('role')
    except Exception:
        role = '?'
    allm.append({'id': r['id'], 'session_id': r['session_id'], 't_utc': iso(r['time_created']), 'role': role})
out['all_messages_in_window'] = allm

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('all messages in window =', len(allm))
for m in allm:
    print(' ', m['t_utc'], m['session_id'], m['role'])
print('--- per-session counts ---')
for sid, v in out['sessions'].items():
    print(' ', sid, len(v), [(x['t_utc'], x['role']) for x in v])
