# -*- coding: utf-8 -*-
"""E24 独立源勘察 6：
(1) 内核 event 表中 prompt.admitted/prompted 的时间分布（证明是否仅 legacy 期）；
(2) cherry agents.db sessions 表结构 + 2026-09-29 窗内会话的 updated_at（第二独立源）。
只读。"""
import sqlite3, json, sys, os, datetime
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
KDB = r'C:/Users/jopsa/.local/share/opencode/opencode-dev.db'
ADB = r'C:/Users/jopsa/AppData/Roaming/CherryStudioDev/Data/agents.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_admit_and_cherry_probe.json')


def iso(ms):
    try:
        return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.%f')[:-3] + 'Z'
    except Exception:
        return str(ms)


out = {}
# (1) admitted / prompted 事件时间
kc = sqlite3.connect(f'file:{KDB}?mode=ro', uri=True)
kc.row_factory = sqlite3.Row
items = []
for r in kc.execute("select aggregate_id, seq, type, data from event where type like 'session.next.prompt%' order by aggregate_id, seq"):
    try:
        d = json.loads(r['data'])
    except Exception:
        d = {}
    ts = d.get('timestamp') or (d.get('info') or {}).get('time', {}).get('created') if isinstance(d.get('info'), dict) else d.get('timestamp')
    items.append({'aggregate_id': r['aggregate_id'], 'seq': r['seq'], 'type': r['type'], 'ts': ts, 'data_keys': sorted(d.keys())})
out['admit_events'] = items
out['admit_ts_range'] = [min([i['ts'] for i in items if i['ts']], default=None), max([i['ts'] for i in items if i['ts']], default=None)]

# (2) cherry agents.db sessions
ac = sqlite3.connect(f'file:{ADB}?mode=ro', uri=True)
ac.row_factory = sqlite3.Row
cols = [c[1] for c in ac.execute('PRAGMA table_info(sessions)').fetchall()]
out['cherry_sessions_cols'] = cols
# 找时间列
tcols = [c for c in cols if 'time' in c.lower() or 'at' in c.lower() or 'created' in c.lower() or 'updated' in c.lower()]
out['cherry_time_cols'] = tcols
rows = ac.execute('select * from sessions').fetchall()
out['cherry_sessions_count'] = len(rows)
sess = []
for r in rows:
    d = dict(r)
    sid = d.get('id')
    # 只保留可能的更新时刻与 agent_session_id/source/parent
    rec = {k: d.get(k) for k in ['id', 'parent_session_id', 'source', 'agent_session_id', 'name', 'title', 'created_at', 'updated_at', 'last_active_at'] if k in d}
    # 找出所有可能的时间列
    for k in tcols:
        rec[f't_{k}'] = d.get(k)
    sess.append(rec)
out['cherry_sessions'] = sess
ac.close()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('admit events =', len(items), 'ts range =', out['admit_ts_range'])
for i in items[:6]:
    print('  ', i['aggregate_id'], i['seq'], i['type'], i['ts'])
print('cherry sessions cols =', cols)
print('cherry time cols =', tcols, 'count =', out['cherry_sessions_count'])
