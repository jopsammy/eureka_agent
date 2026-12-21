# -*- coding: utf-8 -*-
"""Final audit sample: 60 uniform from D1 + all predicted-L3 (small bucket). Full question."""
import json, os, random, sqlite3, io, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
HERE = os.path.dirname(os.path.abspath(__file__))
DBDIR = os.path.expanduser('~\\.local\\share\\opencode\\')
d = json.load(open(os.path.join(HERE, 'decisions_question.json'), encoding='utf-8'))
rs = d['sub_questions_within_session_dedup']
random.seed(4242)
uni = random.sample(rs, 60)
l3s = [r for r in rs if r['layer'] == 'L3']
sample = [(('U%02d' % (i + 1)), r) for i, r in enumerate(uni)] + [(('T%02d' % (i + 1)), r) for i, r in enumerate(l3s)]
part_ids = {r['part'] for _, r in sample}
full = {}
for name in ['opencode-dev.db', 'opencode.db']:
    con = sqlite3.connect('file:%s?mode=ro' % os.path.join(DBDIR, name).replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    cur = con.cursor()
    cur.execute('SELECT id, data FROM part WHERE id IN (%s)' % ','.join('?' * len(part_ids)), tuple(part_ids))
    for pid, data in cur:
        try: o = json.loads(data)
        except Exception: continue
        full[pid] = (o.get('state') or {}).get('input') or {}
    con.close()
lines = []
for tag, r in sample:
    inp = full.get(r['part'], {})
    qs = inp.get('questions') or []
    q = ''
    if isinstance(qs, list) and r['q_idx'] < len(qs) and isinstance(qs[r['q_idx']], dict):
        q = qs[r['q_idx']].get('question', '')
    lines.append('==== [%s] auto=%s basis=%s date=%s' % (tag, r['layer'], r['layer_basis'], r['date']))
    lines.append('Q: %s' % q.replace('\n', ' ')[:240])
    lines.append('OPT: %s' % ' | '.join(r['options']))
    lines.append('CHOSEN: %s' % (r['chosen'] or '(none)'))
    lines.append('')
open(os.path.join(HERE, '_audit_final.txt'), 'w', encoding='utf-8').write('\n'.join(lines))
print('wrote %d entries (%d uniform + %d L3)' % (len(sample), len(uni), len(l3s)))
