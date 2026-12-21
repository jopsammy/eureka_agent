# -*- coding: utf-8 -*-
"""Source D: .trae/documents human-decision document density (read-only).

Measures:
 - total .md files (recursive)
 - files containing a human-decision marker (human subject + decision verb, or [V])
 - monthly distribution
 - sample 40 docs for manual semantic coding (probe/test vs human-led change doc vs reference)
"""
import glob, os, re, json, random, datetime

BASE = r'D:\eureka_agent\.trae\documents'
OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\source_d_docs.json'
SAMPLE = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\sample_docs.tsv'

HUMAN = re.compile(r'(人类|用户|使用者|甲方|owner|需求方)')
VERB = re.compile(r'(裁决|批准|授权|否决|驳回|退回|指令|指示|要求修正|要求|决定|拍板|同意|确认|签收|签字|立项|闭合批准|重定向|叫停|否决)')
V_MARK = re.compile(r'\[V\]')

def main():
    files = sorted(glob.glob(BASE + r'\**\*.md', recursive=True))
    per_month = {}
    hit_human = []
    hit_v = []
    hit_both = []
    for f in files:
        try:
            t = open(f, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        base = os.path.basename(f)
        m = re.match(r'(\d{8})', base)
        month = '%s-%s' % (m.group(1)[:4], m.group(1)[4:6]) if m else 'other'
        per_month[month] = per_month.get(month, 0) + 1
        h = bool(HUMAN.search(t) and VERB.search(t))
        v = bool(V_MARK.search(t))
        if h: hit_human.append(f)
        if v: hit_v.append(f)
        if h and v: hit_both.append(f)

    # sample 40 from human-marker files for manual coding
    random.seed(20261207)
    pool = sorted(hit_human)
    picked = random.sample(pool, min(40, len(pool)))
    samples = []
    for f in picked:
        t = open(f, encoding='utf-8', errors='replace').read()
        lines = [l.strip() for l in t.splitlines() if l.strip()]
        # first human-decision-ish line
        quote = ''
        for l in lines:
            if HUMAN.search(l) and VERB.search(l):
                quote = l[:200]; break
        samples.append({'file': os.path.basename(f), 'month': re.match(r'(\d{8})', os.path.basename(f)).group(1)[:6] if re.match(r'(\d{8})', os.path.basename(f)) else 'other',
                        'size': len(t), 'quote': quote})

    result = {
        'total_md': len(files),
        'files_with_human_decision_marker': len(hit_human),
        'files_with_V_mark': len(hit_v),
        'files_with_both': len(hit_both),
        'by_month_total': dict(sorted(per_month.items())),
        'hit_human_ratio': round(len(hit_human) / max(1, len(files)), 4),
        'sample_size': len(samples),
        'samples': samples,
    }
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    with open(SAMPLE, 'w', encoding='utf-8') as fh:
        fh.write('idx\tmonth\tsize\tfile\tquote\n')
        for i, s in enumerate(samples):
            fh.write('%d\t%s\t%d\t%s\t%s\n' % (i, s['month'], s['size'], s['file'], s['quote']))
    print(json.dumps({k: v for k, v in result.items() if k != 'samples'}, ensure_ascii=False, indent=2))
    print('sample ->', SAMPLE)

if __name__ == '__main__':
    main()
