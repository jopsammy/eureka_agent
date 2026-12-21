# -*- coding: utf-8 -*-
"""D-B5-1 探针11：reload 窗口（22:01 后）主进程 AgentMessage_GetHistory / SUBAGENT 取回相关日志。"""
import glob
import json

KEYS = ['AgentMessage', 'GetHistory', 'SUBAGENT', 'subagent', 'Loaded', 'fetchKernel']
files = sorted(glob.glob(r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\logs\app.2026-09-23.log*'))
for p in files:
    for line in open(p, encoding='utf-8', errors='replace'):
        try:
            j = json.loads(line)
        except Exception:
            continue
        t = j.get('timestamp') or ''
        if t < '2026-09-23 22:01':
            continue
        msg = j.get('message', '')
        if any(k in msg for k in KEYS):
            print(t, j.get('level'), '|', msg[:150], '|', {k: v for k, v in j.items() if k not in ('level', 'message', 'timestamp')} if isinstance(j, dict) else '')
