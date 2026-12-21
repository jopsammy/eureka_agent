# -*- coding: utf-8 -*-
"""Manual coding of the 40-document sample (human-led decision doc vs other)."""
import json, os, csv

BASE = r'D:\eureka_agent\test_reports\promo_research\q3_gap'
TSV = os.path.join(BASE, 'out', 'sample_docs.tsv')

# 0-39: semantic coding from sample_docs.tsv
HUMAN_LED = {0,1,2,3,7,8,9,11,12,13,14,17,20,24,26,30,31,32,34,35,36,38,39}
IMPL_RECORD = {18,19,29,33}
REFERENCE = {4,5,6,10,15,16,21,22,23,25,27,28,37}

rows = []
with open(TSV, encoding='utf-8') as f:
    next(f, None)
    for line in f:
        p = line.rstrip('\n').split('\t', 4)
        if len(p) < 5:
            p += [''] * (5 - len(p))
        rows.append({'idx': int(p[0]), 'month': p[1], 'size': p[2], 'file': p[3], 'quote': p[4]})

cat = {}
for r in rows:
    i = r['idx']
    cat[i] = 'human_led' if i in HUMAN_LED else ('impl_record' if i in IMPL_RECORD else 'reference')

n = len(rows)
counts = {k: sum(1 for v in cat.values() if v == k) for k in ('human_led', 'impl_record', 'reference')}
dated = sum(1 for r in rows if r['month'] != 'other')
dated_human = sum(1 for r in rows if r['month'] != 'other' and cat[r['idx']] == 'human_led')
out = {
    'sample_n': n,
    'counts': counts,
    'dated_n': dated,
    'dated_human_led': dated_human,
    'human_led_share_all': counts['human_led'] / n,
    'human_led_share_dated': dated_human / max(1, dated),
    'coded': cat,
}
json.dump(out, open(os.path.join(BASE, 'out', 'source_d_coding.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print(json.dumps({k: v for k, v in out.items() if k != 'coded'}, ensure_ascii=False, indent=2))
