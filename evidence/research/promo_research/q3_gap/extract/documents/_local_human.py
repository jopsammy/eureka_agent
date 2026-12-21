# -*- coding: utf-8 -*-
"""Scan absent-from-evidence docs for lines that plausibly record a LOCAL human decision
(explicit human + decision verb + a decision payload / date), to produce a candidate missed list."""
import json, os, re, io

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, '_evidence.json')
BASE = r'D:\eureka_agent\.trae\documents'
OUTJ = os.path.join(HERE, '_local_human_candidates.json')
OUTT = os.path.join(HERE, '_local_human_candidates.txt')

# human + decision verb + strong signal (colon/quote/paren/date/本批/本轮)
PAT = re.compile(r'人类[^\n]{0,8}(裁决|裁定|指令|决定|拍板|批准|选择|授权|否决|要求)[^\n]{0,60}(：|:|「|“|（2026|\(2026|本轮|本批|2026-1[012]|2026-0[89])')

d = json.load(open(EV, encoding='utf-8'))
absent = d['absent']

rows = []
for a in absent:
    f = os.path.join(BASE, a['members'][0])
    try:
        t = open(f, encoding='utf-8', errors='replace').read()
    except Exception:
        continue
    hits = []
    for i, line in enumerate(t.splitlines(), 1):
        s = line.strip()
        if len(s) < 6:
            continue
        if PAT.search(s):
            hits.append((i, s[:200]))
    if hits:
        rows.append({'date': a['date'], 'doc': a['members'][0], 'anyV': a['anyV'],
                     'n_hits': len(hits), 'hits': hits[:6]})

rows.sort(key=lambda z: (z['date'], z['doc']))
json.dump({'absent_total': len(absent), 'with_local_decision_line': len(rows), 'rows': rows},
          open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

L = ['absent_total=%d  with_local_decision_line=%d' % (len(absent), len(rows)), '']
for r in rows:
    L.append('#### [%s] V=%s %s (hits=%d)' % (r['date'], r['anyV'], r['doc'], r['n_hits']))
    for i, s in r['hits']:
        L.append('  L%d: %s' % (i, s))
    L.append('')
open(OUTT, 'w', encoding='utf-8').write('\n'.join(L))
print('absent', len(absent), 'with_local_decision_line', len(rows))
