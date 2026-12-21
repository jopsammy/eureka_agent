# -*- coding: utf-8 -*-
"""Topic-similarity mapping work-items -> decision entries (better than date window)."""
import glob, os, re, json, collections
from datetime import datetime

BASE = r'D:\eureka_agent\.trae\documents'
HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\decisions_final.json'
OUTJ = os.path.join(HERE, '_map2.json')
OUTT = os.path.join(HERE, '_map2_readable.txt')

HUMAN = re.compile(r'(人类|用户|使用者|甲方|owner|需求方)')
VERB = re.compile(r'(裁决|批准|授权|否决|驳回|退回|指令|指示|要求修正|要求|决定|拍板|同意|确认|签收|签字|立项|闭合批准|重定向|叫停)')
V_MARK = re.compile(r'\[V\]')
DATE_RE = re.compile(r'^(\d{8})')
STOP = ["草案","初稿","追补","增补","追加","MDLT","mdlt","复跑","收口","收尾","登记","方案","复盘","对齐","勘察","补强","定稿","汇报","调查","分析","设计","实现批","执行批","修复批","批"]


def norm_topic(name):
    n = os.path.basename(name)
    n = re.sub(r'\.md$', '', n)
    n = re.sub(r'^\d{8}_', '', n)
    n = re.sub(r'[_ ]?v\d+(\.\d+)*', '', n)
    n = re.sub(r'[_ ]?[-—]?\d+$', '', n)
    for s in STOP:
        n = n.replace(s, '')
    n = re.sub(r'[\s_\-—/（）()]+', '', n)
    return n[:24]


def bigrams(s):
    s = re.sub(r'[\s_\-—/（）()、,，。.:;]+', '', s)
    return set(s[i:i+2] for i in range(len(s)-1)) if len(s) >= 2 else set([s])


def sim(a, b):
    A, B = bigrams(a), bigrams(b)
    if not A or not B:
        return 0.0
    return len(A & B) / len(A | B)


def d8(s):
    return datetime.strptime(s, '%Y%m%d')


def is_snapshot(p):
    p = p.replace('\\', '/').lower()
    return any(k in p for k in ['/archive/', '/assets/', '/skills_pre/', 'purification_',
                               '/branches/', '/legacy/', '/methodology/', 'userdata/',
                               '/baselines/', '_pre_snapshot', '_backup', '.snap'])


def main():
    files = sorted(glob.glob(BASE + r'\**\*.md', recursive=True))
    docs = []
    for f in files:
        if is_snapshot(f):
            continue
        b = os.path.basename(f)
        m = DATE_RE.match(b)
        if not m:
            continue
        try:
            t = open(f, encoding='utf-8', errors='replace').read()
        except Exception:
            continue
        if not (HUMAN.search(t) and VERB.search(t)):
            continue
        docs.append({'date': m.group(1), 'base': b, 'topic': norm_topic(b),
                     'V': bool(V_MARK.search(t))})
    clusters = collections.defaultdict(list)
    for x in docs:
        clusters[(x['date'], x['topic'])].append(x)

    fin = json.load(open(FINAL, encoding='utf-8'))
    ents = []
    for e in fin['entries']:
        p = (e.get('source_main') or {}).get('path', '')
        basen = os.path.basename(p.replace('\\', '/'))
        key = norm_topic(basen) if basen.endswith('.md') else norm_topic(e.get('summary', '')[:30])
        try:
            dts = d8(e.get('date', '').replace('-', ''))
        except Exception:
            dts = None
        ents.append({'id': e['id'], 'date': e.get('date', ''), 'dt': dts, 'key': key,
                     'basename': basen, 'summary': e.get('summary', '')})

    TH = 0.30
    cluster_rows = []
    best_count = collections.Counter()
    for (date, topic), members in sorted(clusters.items()):
        cd = d8(date)
        cands = [e for e in ents if e['dt'] and abs((e['dt'] - cd).days) <= 4]
        scored = []
        for e in cands:
            s = sim(topic, e['key'])
            s2 = sim(topic, e['summary'][:60])
            scored.append((round(max(s, s2), 3), e['id']))
        scored.sort(reverse=True)
        best = scored[0] if scored else (0.0, None)
        matched = [eid for s, eid in scored if s >= TH]
        if matched:
            best_count[best[1]] += 1
        cluster_rows.append({'date': date, 'topic': topic, 'n': len(members),
                             'members': [x['base'] for x in members], 'anyV': any(x['V'] for x in members),
                             'best_sim': best[0], 'best_id': best[1], 'matched_ids': matched})

    unmatched = [c for c in cluster_rows if not c['matched_ids']]
    matched = [c for c in cluster_rows if c['matched_ids']]
    # over-merge: entries with most best-match clusters
    over = best_count.most_common(25)

    res = {'as_of': '2026-12-07',
           'threshold': TH,
           'workitems': {'docs': len(docs), 'clusters': len(clusters),
                         'matched': len(matched), 'unmatched': len(unmatched)},
           'unmatched': unmatched,
           'over_merged_bestmatch': [{'id': i, 'n': n} for i, n in over if n >= 2]}
    json.dump(res, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    L = []
    for k, v in res['workitems'].items():
        L.append('%s: %s' % (k, v))
    L.append('')
    L.append('=== UNMATCHED (sim<%.2f vs any entry +/-4d) : %d ===' % (TH, len(unmatched)))
    for c in unmatched:
        L.append('[%s] V=%s n=%d best=%.2f(%s) %s' % (c['date'], c['anyV'], c['n'], c['best_sim'], c['best_id'], ' ; '.join(c['members'])))
    L.append('')
    L.append('=== OVER-MERGED (best-match cluster count >=2) ===')
    for o in res['over_merged_bestmatch']:
        L.append('%s : %d' % (o['id'], o['n']))
    open(OUTT, 'w', encoding='utf-8').write('\n'.join(L))
    print(json.dumps(res['workitems'], ensure_ascii=False))
    print('unmatched', len(unmatched))


if __name__ == '__main__':
    main()
