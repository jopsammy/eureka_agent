# -*- coding: utf-8 -*-
"""Manual coding of the 200-message user-turn sample + monthly rates.

Coding (semantic read of sample_user_msgs.tsv):
 REAL = human-authored turn (not automated probe / filler / governance echo)
 L3   = confirmation / micro-question / short ack among REAL
 L2   = directional instruction / decision / redirect / scope / approval among REAL
 PROBE = automated test injection, filler essay, governance echo, tool-result echo
"""
import json, math, collections, datetime, csv, os

BASE = r'D:\eureka_agent\test_reports\promo_research\q3_gap'
TSV = os.path.join(BASE, 'out', 'sample_user_msgs.tsv')

REAL = {21,23,28,29,38,45,47,48,49,57,60,66,68,74,75,78,81,85,87,89,90,95,96,102,104,
        105,106,110,116,122,127,128,132,134,138,141,147,150,162,163,170,173,175,177,
        180,181,186,187,191,199}
L3 = {29,38,66,75,87,132,175,180,187,199}
L2 = REAL - L3

def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z*z/n
    centre = (p + z*z/(2*n)) / denom
    half = z * math.sqrt((p*(1-p) + z*z/(4*n)) / n) / denom
    return (max(0, centre-half), min(1, centre+half))

rows = []
with open(TSV, encoding='utf-8') as f:
    next(f, None)  # header
    for line in f:
        line = line.rstrip('\n')
        if not line.strip():
            continue
        parts = line.split('\t', 3)
        if len(parts) < 4:
            parts = parts + [''] * (4 - len(parts))
        rows.append({'idx': parts[0], 'date': parts[1], 'agent': parts[2], 'text': parts[3]})

n = len(rows)
cats = collections.Counter()
month = collections.defaultdict(lambda: collections.Counter())
for r in rows:
    i = int(r['idx'])
    if i in L2: c = 'L2'
    elif i in L3: c = 'L3'
    elif i in REAL: c = 'REAL?'
    else: c = 'PROBE'
    cats[c] += 1
    m = r['date'][:7]
    month[m][c] += 1

real_n = len(REAL)
lo, hi = wilson(real_n, n)
print('n=%d REAL=%d (%.1f%%) CI=[%.1f%%, %.1f%%] L2=%d L3=%d PROBE=%d' % (
    n, real_n, 100*real_n/n, 100*lo, 100*hi, len(L2), len(L3), cats['PROBE']))
print('monthly:')
for m in sorted(month):
    c = month[m]; tot = sum(c.values())
    print('  %s total=%d real=%d probe=%d' % (m, tot, c['L2']+c['L3'], c['PROBE']))

TOTAL_USER_MSGS = 7384
est = TOTAL_USER_MSGS * real_n / n
est_lo = TOTAL_USER_MSGS * lo
est_hi = TOTAL_USER_MSGS * hi
l2_ratio = len(L2) / real_n
l3_ratio = len(L3) / real_n
out = {
    'sample_n': n,
    'real_human_turns': real_n,
    'real_ratio': real_n / n,
    'real_ratio_ci95': [lo, hi],
    'probe_turns': cats['PROBE'],
    'L2_count': len(L2), 'L3_count': len(L3),
    'L2_share_of_real': l2_ratio, 'L3_share_of_real': l3_ratio,
    'total_user_role_msgs': TOTAL_USER_MSGS,
    'extrapolated_real_turns': {'point': round(est), 'ci95': [round(est_lo), round(est_hi)]},
    'extrapolated_L2': {'point': round(est*l2_ratio), 'ci95': [round(est_lo*l2_ratio), round(est_hi*l2_ratio)]},
    'extrapolated_L3': {'point': round(est*l3_ratio), 'ci95': [round(est_lo*l3_ratio), round(est_hi*l3_ratio)]},
    'monthly_sample': {m: dict(c) for m, c in sorted(month.items())},
    'coded_indices': {'L2': sorted(L2), 'L3': sorted(L3)},
}
json.dump(out, open(os.path.join(BASE, 'out', 'source_c_coding.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)
print(json.dumps({k: v for k, v in out.items() if k not in ('coded_indices',)}, ensure_ascii=False, indent=2))
