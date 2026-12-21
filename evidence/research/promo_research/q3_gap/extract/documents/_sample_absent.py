# -*- coding: utf-8 -*-
"""Sample absent-from-evidence workitems (6/month) and dump digests for manual A/B/C coding."""
import json, os, io, collections

HERE = os.path.dirname(os.path.abspath(__file__))
EV = os.path.join(HERE, '_evidence.json')
OUTD = os.path.join(HERE, '_sample_absent_digest.txt')

d = json.load(open(EV, encoding='utf-8'))
absent = d['absent']
bym = collections.defaultdict(list)
for a in absent:
    bym[a['date'][:6]].append(a)

picks = []
for month in sorted(bym):
    lst = sorted(bym[month], key=lambda z: z['date'])
    # deterministic stride of 6
    n = len(lst)
    idxs = sorted(set(int(round(i*(n-1)/5)) for i in range(6))) if n >= 6 else list(range(n))
    for i in idxs:
        picks.append(lst[i])

lines = []
for a in picks:
    f = os.path.join(r'D:\eureka_agent\.trae\documents', a['members'][0])
    t = ''
    try:
        t = open(f, encoding='utf-8', errors='replace').read()
    except Exception:
        continue
    head = [x.rstrip() for x in t.splitlines() if x.strip()][:40]
    lines.append('################ %s' % a['members'][0])
    lines.append('date=%s cluster_n=%d anyV=%s' % (a['date'], a['n'], a['anyV']))
    lines.append('\n'.join(head))
    lines.append('')
open(OUTD, 'w', encoding='utf-8').write('\n'.join(lines))
print('picked', len(picks), '->', OUTD)
