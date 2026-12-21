# -*- coding: utf-8 -*-
"""Compare document work-items against every doc used as decision evidence by the pipeline
(wave2 shards + draft registry + final). Answer: which dated human-led work-items were never
used as a decision evidence doc (candidate doc-level misses)."""
import glob, os, re, json, collections
from datetime import datetime

BASE = r'D:\eureka_agent\.trae\documents'
HERE = os.path.dirname(os.path.abspath(__file__))
Q3 = r'D:\eureka_agent\test_reports\promo_research\q3_decisions'
OUTJ = os.path.join(HERE, '_evidence.json')
OUTT = os.path.join(HERE, '_evidence_readable.txt')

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
    return n[:20]


def is_snapshot(p):
    p = p.replace('\\', '/').lower()
    return any(k in p for k in ['/archive/', '/assets/', '/skills_pre/', 'purification_',
                               '/branches/', '/legacy/', '/methodology/', 'userdata/',
                               '/baselines/', '_pre_snapshot', '_backup', '.snap'])


def find_decision_lists(obj):
    """recursively find lists whose elements look like decisions (have source_main & summary)."""
    out = []
    if isinstance(obj, list):
        if obj and isinstance(obj[0], dict) and 'source_main' in obj[0] and 'summary' in obj[0]:
            out.append(obj)
        else:
            for x in obj:
                out += find_decision_lists(x)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if k in ('decisions', 'entries') and isinstance(v, list) and v and isinstance(v[0], dict) == False:
                pass
            out += find_decision_lists(v)
    return out


def basen(p):
    if not p:
        return ''
    return os.path.basename(p.replace('\\', '/'))


def main():
    # workitems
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
        docs.append({'date': m.group(1), 'base': b, 'topic': norm_topic(b), 'V': bool(V_MARK.search(t))})
    clusters = collections.defaultdict(list)
    for x in docs:
        clusters[(x['date'], x['topic'])].append(x)

    # evidence docs
    evidence = collections.Counter()
    per_source = collections.Counter()
    json_files = []
    json_files += glob.glob(os.path.join(Q3, 'wave2', '*', 'decisions_*.json'))
    json_files += [os.path.join(Q3, 'decisions_draft.json'), os.path.join(Q3, 'decisions_final.json')]
    for p in json_files:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for lst in find_decision_lists(d):
            for e in lst:
                sm = e.get('source_main') or {}
                b = basen(sm.get('path') if isinstance(sm, dict) else sm)
                if b:
                    evidence[b] += 1
                    per_source[os.path.basename(os.path.dirname(p)) or os.path.basename(p)] += 0
                for a in (e.get('source_aux') or []):
                    bb = basen(a.get('path') if isinstance(a, dict) else a)
                    if bb:
                        evidence[bb] += 1

    # clusters fully absent from evidence
    absent = []
    for (date, topic), members in sorted(clusters.items()):
        bs = [m['base'] for m in members]
        if not any(b in evidence for b in bs):
            absent.append({'date': date, 'topic': topic, 'members': bs, 'n': len(members),
                           'anyV': any(m['V'] for m in members)})

    res = {'as_of': '2026-12-07',
           'workitems': {'docs': len(docs), 'clusters': len(clusters)},
           'evidence': {'distinct_doc_basenames': len(evidence),
                        'json_files': [os.path.basename(p) for p in json_files]},
           'clusters_absent_from_all_evidence': len(absent),
           'absent_by_month': dict(sorted(collections.Counter(a['date'][:6] for a in absent).items())),
           'absent': absent}
    json.dump(res, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    L = []
    for k, v in res['workitems'].items():
        L.append('%s: %s' % (k, v))
    for k, v in res['evidence'].items():
        L.append('%s: %s' % (k, v))
    L.append('absent_from_evidence: %d' % len(absent))
    L.append('by_month: %s' % json.dumps(res['absent_by_month'], ensure_ascii=False))
    L.append('')
    for a in absent:
        L.append('[%s] V=%s n=%d %s' % (a['date'], a['anyV'], a['n'], ' ; '.join(a['members'])))
    open(OUTT, 'w', encoding='utf-8').write('\n'.join(L))
    print(json.dumps(res['workitems'], ensure_ascii=False))
    print(json.dumps(res['evidence'], ensure_ascii=False))
    print('absent', len(absent), res['absent_by_month'])


if __name__ == '__main__':
    main()
