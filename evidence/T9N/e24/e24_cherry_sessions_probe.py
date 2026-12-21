# -*- coding: utf-8 -*-
"""E24 独立源勘察 7：cherry agents.db sessions 表——事故窗（2026-09-29 +08 13:20~13:45）
及该日全天会话的 created/updated 时序，交叉核验「第二轮指令」对应的 cherry 会话是否被触碰。
只读。"""
import sqlite3, json, sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
ADB = r'C:/Users/jopsa/AppData/Roaming/CherryStudioDev/Data/agents.db'
OUT = Path(r'd:\eureka_agent\evidence\T9N\e24\e24_cherry_sessions_probe.json')

ac = sqlite3.connect(f'file:{ADB}?mode=ro', uri=True)
ac.row_factory = sqlite3.Row

rows = ac.execute(
    "select id, name, agent_type, source, parent_session_id, agent_session_id, created_at, updated_at "
    "from sessions where updated_at like '2026-09-29%' or created_at like '2026-09-29%' "
    "order by updated_at"
).fetchall()
sess = [dict(r) for r in rows]
out = {'count_20260929': len(sess), 'sessions': sess}

# 事故内核会话对应的 cherry 行
for kid in ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f14597213ffey001KsI2S3arIS']:
    r = ac.execute("select id, name, agent_type, source, parent_session_id, agent_session_id, created_at, updated_at from sessions where agent_session_id=?", (kid,)).fetchall()
    out[f'map_{kid}'] = [dict(x) for x in r]

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
print('2026-09-29 cherry sessions =', len(sess))
for s in sess:
    print(' ', s['updated_at'], '|', s['created_at'], '| id=', s['id'], '| src=', s['source'], '| parent=', s['parent_session_id'], '| agent_sid=', s['agent_session_id'], '|', (s['name'] or '')[:24])
print('--- kernel->cherry map ---')
for k in ['ses_f145c1585ffeA9pMs22iSVjQR4', 'ses_f14597213ffey001KsI2S3arIS']:
    print(k, out[f'map_{k}'])
