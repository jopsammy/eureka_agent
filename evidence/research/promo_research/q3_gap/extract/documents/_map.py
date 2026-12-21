# -*- coding: utf-8 -*-
"""Map document work-items -> 314 decision entries.

Views:
  V1 calendar coverage: dated human-led work-items with NO decision within +/-3 days = orphan (missed lower-bound)
  V2 over-merge: entries whose +/-3 day window covers >= N distinct work-items
  V3 workitem count per decision / unmatched-by-basename
Read-only. Writes only in this dir.
"""
import glob, os, re, json, collections
from datetime import datetime, timedelta

BASE = r'D:\eureka_agent\.trae\documents'
HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\decisions_final.json'
OUTJ = os.path.join(HERE, '_map.json')
OUTT = os.path.join(HERE, '_map_readable.txt')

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


def d8(s):
    return datetime.strptime(s, '%Y%m%d')


def is_snapshot(p):
    p = p.replace('\\', '/').lower()
    return any(k in p for k in ['/archive/', '/assets/', '/skills_pre/', 'purification_',
                               '/branches/', '/legacy/', '/methodology/', 'userdata/',
                               '/baselines/', '_pre_snapshot', '_backup', '.snap'])


def main():
    # ---- build workitems from top-level human-led dated docs ----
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
                     'V': bool(V_MARK.search(t)), 'path': f})

    clusters = collections.defaultdict(list)
    for x in docs:
        clusters[(x['date'], x['topic'])].append(x)

    # ---- entries ----
    fin = json.load(open(FINAL, encoding='utf-8'))
    ents = []
    for e in fin['entries']:
        p = (e.get('source_main') or {}).get('path', '')
        basen = os.path.basename(p.replace('\\', '/'))
        date = e.get('date', '')
        try:
            dts = d8(date.replace('-', ''))
        except Exception:
            dts = None
        ents.append({'id': e['id'], 'date': date, 'dt': dts, 'basename': basen,
                     'summary': e.get('summary', ''), 'tier': e.get('tier'),
                     'merged_from': e.get('merged_from', []), 'sub_options': e.get('sub_options', 0),
                     'path': p})
    base_to_ent = {}
    for e in ents:
        base_to_ent.setdefault(e['basename'], []).append(e['id'])

    # ---- V3 basename match per cluster ----
    cluster_rows = []
    for (date, topic), members in sorted(clusters.items()):
        basenames = [m['base'] for m in members]
        hit_entries = sorted({eid for b in basenames for eid in base_to_ent.get(b, [])})
        cluster_rows.append({'date': date, 'topic': topic, 'n_members': len(members),
                             'members': basenames, 'basename_matched_entries': hit_entries,
                             'anyV': any(m['V'] for m in members)})

    # ---- V1 orphan clusters: no entry within +/-3 days ----
    ent_dts = sorted([e['dt'] for e in ents if e['dt']])
    orphans = []
    for cr in cluster_rows:
        cd = d8(cr['date'])
        near = [e for e in ents if e['dt'] and abs((e['dt'] - cd).days) <= 3]
        if not near:
            orphans.append(cr)

    # ---- V2 over-merge: entries covering >=5 clusters in +/-3d ----
    covered = collections.defaultdict(list)
    for cr in cluster_rows:
        cd = d8(cr['date'])
        for e in ents:
            if e['dt'] and abs((e['dt'] - cd).days) <= 3:
                covered[e['id']].append((cr['date'], cr['topic']))
    over = sorted([(eid, len(v), v) for eid, v in covered.items() if len(v) >= 5], key=lambda z: -z[1])

    # ---- V3 stats ----
    matched_clusters = [cr for cr in cluster_rows if cr['basename_matched_entries']]
    unmatched_clusters = [cr for cr in cluster_rows if not cr['basename_matched_entries']]
    unmatched_orphan = [cr for cr in unmatched_clusters if cr in orphans]

    res = {
        'as_of': '2026-12-07',
        'workitems': {
            'top_level_human_dated_docs': len(docs),
            'clusters': len(clusters),
            'clusters_basename_matched': len(matched_clusters),
            'clusters_unmatched_by_basename': len(unmatched_clusters),
            'orphan_clusters_no_entry_pm3d': len(orphans),
            'unmatched_and_orphan': len(unmatched_orphan),
        },
        'entries': {'n': len(ents), 'date_coverable': sum(1 for e in ents if e['dt'])},
        'orphan_clusters': orphans,
        'unmatched_clusters': [{k: cr[k] for k in ['date', 'topic', 'n_members', 'anyV']} for cr in unmatched_clusters],
        'over_merged_entries': [{'id': eid, 'n_clusters_pm3d': n,
                                 'clusters': [{'date': d, 'topic': t} for d, t in v]}
                                for eid, n, v in over],
    }
    json.dump(res, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    L = []
    L.append('=== WORKITEM MAP ===')
    for k, v in res['workitems'].items():
        L.append('%s: %s' % (k, v))
    L.append('')
    L.append('=== ORPHAN CLUSTERS (no entry within +/-3d) : %d ===' % len(orphans))
    for cr in sorted(orphans, key=lambda z: z['date']):
        L.append('[%s] V=%s n=%d %s' % (cr['date'], cr['anyV'], cr['n_members'], ' ; '.join(cr['members'])))
    L.append('')
    L.append('=== OVER-MERGED ENTRIES (>=5 clusters within +/-3d) : %d ===' % len(over))
    for eid, n, v in over:
        L.append('%s n=%d | %s' % (eid, n, ' ; '.join('%s/%s' % (d, t) for d, t in v[:8])))
    L.append('')
    L.append('=== UNMATCHED-BY-BASENAME CLUSTERS (top 80, date sorted) : %d total ===' % len(unmatched_clusters))
    for cr in sorted(unmatched_clusters, key=lambda z: z['date'])[:80]:
        L.append('[%s] V=%s n=%d %s' % (cr['date'], cr['anyV'], cr['n_members'], ' ; '.join(cr['members'])))
    open(OUTT, 'w', encoding='utf-8').write('\n'.join(L))
    print(json.dumps(res['workitems'], ensure_ascii=False, indent=1))
    print('orphans', len(orphans), 'over', len(over), 'unmatched', len(unmatched_clusters))


if __name__ == '__main__':
    main()
