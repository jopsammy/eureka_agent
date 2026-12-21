# -*- coding: utf-8 -*-
"""R11 instrument self-check counters from live timelines (read-only)."""
import glob
import json
import os

OUT = r'D:\eureka_agent\test_reports\f34\r11\harness\out'
tiers = ['single', 'tool-in-flight', 'chain', 'parent', 'deep', 'multi-session', 'long-tail']
summary = {}
tot = {k: 0 for k in ('samples', 'ok', 'frame_emit', 'render_start', 'commit', 'dom_hits', 'identity_ok')}
for t in tiers:
    files = glob.glob(os.path.join(OUT, 'r11_matrix_%s_*' % t.replace('-', '_'), 'timeline.json'))
    c = {k: 0 for k in tot}
    for f in files:
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            c['samples'] += 1
            if s.get('status') != 'OK':
                continue
            c['ok'] += 1
            if isinstance(s.get('frame_emit'), (int, float)):
                c['frame_emit'] += 1
            marks = (s.get('read') or {}).get('m') or {}
            tid = s.get('child_cherry')
            if isinstance((marks.get('render_start') or {}), dict) and tid and marks['render_start'].get(tid):
                c['render_start'] += 1
            if isinstance((marks.get('commit') or {}), dict) and tid and marks['commit'].get(tid):
                c['commit'] += 1
            if (s.get('dom_hits') or 0) > 0:
                c['dom_hits'] += 1
            if (s.get('r11_identity') or {}).get('ok'):
                c['identity_ok'] += 1
    summary[t] = c
    for k in tot:
        tot[k] += c[k]
summary['TOTAL'] = tot
json.dump(summary, open(r'D:\eureka_agent\test_reports\f34\r11\selfcheck_round11.json', 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps(summary['TOTAL'], ensure_ascii=False))
for t in tiers:
    print(t, json.dumps(summary[t], ensure_ascii=False))
