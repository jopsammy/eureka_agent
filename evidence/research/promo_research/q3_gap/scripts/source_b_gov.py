# -*- coding: utf-8 -*-
"""Source B: governance ledger human decisions (read-only).

Unit = submission_id that has at least one human_approved/human_rejected event.
Funnel: all submissions -> human-event submissions -> exclude auto/skip_human_review
        -> exclude mechanism probes -> genuine human decisions.
"""
import json, re, collections, os

P = r'D:\eureka_agent\modules\模块3_控制面闸门\data\submission_events.jsonl'
OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\source_b_gov.json'

# probe / mechanism-test signatures
PROBE_SID = re.compile(r'(case\d|case-|-case|probe|poc|demo|fixture|dummy|--test|-test|test-|_test|f13b|t16|step4|rand=|audit-tag|marker|reject-|reject_|blocked-test|smoke)', re.I)
PROBE_TEXT = re.compile(r'(验收|探针|复验|机制自测|测试性|治理机制|blocked test|probe|案例|样例|验证 write|验证治理|验证人类拒绝)')
PROBE_TARGET = re.compile(r'(sandbox/|/tmp/|x\.json|test[_-]|fixture|dummy)', re.I)


def main():
    rows = []
    for line in open(P, encoding='utf-8'):
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    subs = collections.OrderedDict()
    for o in rows:
        subs.setdefault(o['submission_id'], []).append(o)

    all_subs = len(subs)
    human_subs = []
    for sid, evs in subs.items():
        hev = [e for e in evs if e['event_type'] in ('human_approved', 'human_rejected')]
        if not hev:
            continue
        acc = [e for e in evs if e['event_type'] == 'accepted']
        pl = (acc[0]['payload'].get('payload', {}) if acc else {})
        human_subs.append({
            'submission_id': sid,
            'human_events': len(hev),
            'decisions': [e['event_type'] for e in hev],
            'sources': sorted(set(e.get('source') for e in hev)),
            'rationale': [e.get('payload', {}).get('rationale', '') for e in hev],
            'submission_type': pl.get('submission_type'),
            'target': pl.get('target', ''),
            'what': pl.get('what', ''),
            'why': pl.get('why', ''),
            'initiator': pl.get('initiator', ''),
            'skip_human_review': bool(pl.get('skip_human_review')),
        })

    # exclude auto (skip_human_review) and non-human source-only
    auto = [x for x in human_subs if x['skip_human_review']]
    after_auto = [x for x in human_subs if not x['skip_human_review']]
    # source: keep submissions where any human event source == 'human';
    # submissions driven only by madness_preauthorized are pre-authorized, exclude.
    nonhuman_src = [x for x in after_auto if 'human' not in x['sources']]
    after_src = [x for x in after_auto if 'human' in x['sources']]

    # probe classification
    genuine, probe = [], []
    for x in after_src:
        sig = ' '.join([x['submission_id'], x['target'], x['what'], x['why']])
        is_probe = bool(
            PROBE_SID.search(x['submission_id']) or
            PROBE_TARGET.search(x['target'] or '') or
            (PROBE_TEXT.search(x['what'] or '') and PROBE_TEXT.search(x['why'] or '')) or
            ('验收' in (x['why'] or '') and 'Case' in (x['why'] or ''))
        )
        (probe if is_probe else genuine).append(x)

    by_type = collections.Counter(x['submission_type'] for x in genuine)
    by_year_month = collections.Counter()
    # attach month from events
    sid_month = {}
    for sid, evs in subs.items():
        t = evs[0].get('occurred_at', '')
        sid_month[sid] = t[:7]
    for x in genuine:
        by_year_month[sid_month.get(x['submission_id'], '?')] += 1

    result = {
        'ledger_lines': len(rows),
        'all_submissions': all_subs,
        'human_event_submissions': len(human_subs),
        'human_events_raw': sum(x['human_events'] for x in human_subs),
        'funnel': {
            'human_event_submissions': len(human_subs),
            'minus_skip_human_review_auto': len(auto),
            'after_auto': len(after_auto),
            'minus_nonhuman_source': len(nonhuman_src),
            'after_source_human': len(after_src),
            'minus_probe': len(probe),
            'genuine_nontest': len(genuine),
        },
        'genuine_by_type': dict(by_type),
        'genuine_by_month': dict(sorted(by_year_month.items())),
        'genuine': genuine,
        'probe_sample': probe[:30],
    }
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps(result['funnel'], ensure_ascii=False, indent=2))
    print('by_type', dict(by_type))
    print('by_month', dict(sorted(by_year_month.items())))
    print('detail ->', OUT)

    print('\n--- 20 genuine non-test samples ---')
    for x in genuine[:20]:
        print('[%s] %s | %s | %s' % (x['submission_id'][:48], x['submission_type'], (x['target'] or '')[:60], (x['what'] or '')[:80]))
    print('\n--- 10 probe samples (excluded) ---')
    for x in probe[:10]:
        print('[%s] %s | %s' % (x['submission_id'][:48], (x['target'] or '')[:50], (x['what'] or '')[:70]))


if __name__ == '__main__':
    main()
