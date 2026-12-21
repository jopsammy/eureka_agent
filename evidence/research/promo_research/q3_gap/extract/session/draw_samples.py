# -*- coding: utf-8 -*-
"""Draw month-stratified samples for deep semantic reading.
  - candidate sample: from cls_auto in {human_L2,human_L3,human_other}; 80 per month (or all if <80)
  - probe audit sample: from cls_auto == probe; 20 per month (false-negative bound)
seed = 20261207
Outputs: _review_candidates.tsv (full), _review_probe_audit.tsv, _review_ids.json
"""
import json, os, random

OUTDIR = r'D:\eureka_agent\test_reports\promo_research\q3_gap\extract\session'
SEED = 20261207
CAND_MONTH_N = 80
PROBE_MONTH_N = 20

data = json.load(open(os.path.join(OUTDIR, '_work_all.json'), encoding='utf-8'))
recs = data['records']
rng = random.Random(SEED)

months = sorted({r['month'] for r in recs if r['month']})
cand_pool = {m: [] for m in months}
probe_pool = {m: [] for m in months}
for r in recs:
    if not r['month']:
        continue
    if r['cls_auto'] in ('human_L2', 'human_L3', 'human_other'):
        cand_pool[r['month']].append(r)
    elif r['cls_auto'] == 'probe':
        probe_pool[r['month']].append(r)

def draw(pool, n):
    pool = sorted(pool, key=lambda x: x['id'])
    if len(pool) <= n:
        return pool[:], False
    return rng.sample(pool, n), True

cand_sample = []
probe_sample = []
meta = {'seed': SEED, 'candidate': {}, 'probe_audit': {}, 'months': months}
for m in months:
    s, taken_all = draw(cand_pool[m], CAND_MONTH_N)
    meta['candidate'][m] = {'pool': len(cand_pool[m]), 'sample': len(s), 'all': taken_all}
    cand_sample.extend(s)
    sp, p_all = draw(probe_pool[m], PROBE_MONTH_N)
    meta['probe_audit'][m] = {'pool': len(probe_pool[m]), 'sample': len(sp), 'all': p_all}
    probe_sample.extend(sp)

def write_tsv(path, rows):
    with open(path, 'w', encoding='utf-8') as f:
        f.write('ridx\tmonth\tdate\tagent\tcls_auto\tprobe_tag\ttext80\n')
        for i, r in enumerate(rows):
            r['ridx'] = i
            txt = (r['text80'] or '').replace('\t', ' ').replace('\n', ' ')
            f.write('%d\t%s\t%s\t%s\t%s\t%s\t%s\n' % (
                i, r['month'], r['date'], r['agent'], r['cls_auto'], r['probe_tag'], txt))

write_tsv(os.path.join(OUTDIR, '_review_candidates.tsv'), cand_sample)
write_tsv(os.path.join(OUTDIR, '_review_probe_audit.tsv'), probe_sample)
json.dump({'meta': meta, 'candidate_ridx': [r['id'] for r in cand_sample],
           'probe_audit_ridx': [r['id'] for r in probe_sample]},
          open(os.path.join(OUTDIR, '_review_ids.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=2)

print(json.dumps(meta, ensure_ascii=False, indent=2))
print('cand_sample', len(cand_sample), 'probe_sample', len(probe_sample))
