# -*- coding: utf-8 -*-
"""D-B5-1 归因探针6c：当日全部日志段首尾时间 + children 请求全量（防轮转漏段）。"""
import glob
import json

files = sorted(glob.glob(r'C:\Users\jopsa\AppData\Roaming\CherryStudioDev\logs\app.2026-09-23.log*'))
print('segments:', [f.split('\\')[-1] for f in files])
for p in files:
    ts = []
    hits = []
    for line in open(p, encoding='utf-8', errors='replace'):
        try:
            j = json.loads(line)
        except Exception:
            continue
        t = j.get('timestamp')
        if t:
            ts.append(t)
        if 'Child sessions listed' in j.get('message', ''):
            hits.append((t, j.get('sessionId', '?')[:26], j.get('returned')))
    print(f'{p.split(chr(92))[-1]}: {ts[0] if ts else "-"} .. {ts[-1] if ts else "-"}  children_hits={hits}')
