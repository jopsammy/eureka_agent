# -*- coding: utf-8 -*-
"""E24 独立源勘察 5：内核 event 表（durable 聚合事件）类型普查 + 事故根聚合窗内/窗后事件。
另查 cherry agents.db 是否存在（第二独立源）。只读。"""
import sqlite3, json, sys, os, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
KDB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_kernel_event_probe.json')


def iso(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'


con = sqlite3.connect(f'file:{KDB}?mode=ro', uri=True)
con.row_factory = sqlite3.Row
cur = con.cursor()

out = {}
# 1) event type 普查
types = cur.execute("select type, count(*) c from event group by type order by c desc").fetchall()
out['event_types'] = [{'type': r['type'], 'count': r['c']} for r in types]

# 2) 事件表有 aggregate_id + seq；data 里带时间
#    取事故主会话 与 聊天会话 的全量事件（含 data 里的 timestamp），按 data 时间排序
for agg in ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f130220dfffer9L4NLl2Qe91zc']:
    rows = cur.execute("select seq, type, data from event where aggregate_id=? order by seq", (agg,)).fetchall()
    items = []
    for r in rows:
        try:
            d = json.loads(r['data'])
        except Exception:
            d = {}
        items.append({'seq': r['seq'], 'type': r['type'], 'data_keys': sorted(d.keys())[:12],
                      'data_type': d.get('type'), 'ts': d.get('timestamp') or d.get('time') or d.get('time_created')})
    out[agg] = items

# 3) cherry agents.db 探测
cand = [os.path.expanduser(r'~\AppData\Roaming\CherryStudioDev\Data\agents.db'),
        os.path.expanduser(r'~\AppData\Roaming\cherrystudioDev\Data\agents.db')]
out['agents_db'] = []
for p in cand:
    ex = os.path.exists(p)
    rec = {'path': p, 'exists': ex}
    if ex:
        try:
            c2 = sqlite3.connect(f'file:{p}?mode=ro', uri=True)
            t = [r[0] for r in c2.execute("select name from sqlite_master where type='table'")]
            rec['tables'] = t
            if 'session_messages' in t:
                rec['session_messages_count'] = c2.execute('select count(*) from session_messages').fetchone()[0]
            c2.close()
        except Exception as e:
            rec['err'] = str(e)
    out['agents_db'].append(rec)

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('event types:', [(x['type'], x['count']) for x in out['event_types']][:30])
print('agents.db:', json.dumps(out['agents_db'], ensure_ascii=False))
print('incident session event count:', len(out['ses_f145c1585ffeA9pMs22iSVjQR4']))
print('incident session last 12 events:')
for e in out['ses_f145c1585ffeA9pMs22iSVjQR4'][-12:]:
    print('  seq=', e['seq'], e['type'], e['data_type'], e['ts'])
print('chat session event count:', len(out['ses_f130220dfffer9L4NLl2Qe91zc']))
