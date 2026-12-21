# -*- coding: utf-8 -*-
"""Finalize decisions_session.json from raw analysis.
Moves encoding-garbled sampled items to explicit 'U' (undecided); does not change L2/L3 counts.
"""
import json, os
from collections import defaultdict

OUTDIR = r'D:\eureka_agent\test_reports\promo_research\q3_gap\extract\session'
raw = json.load(open(os.path.join(OUTDIR, 'session_decisions_raw.json'), encoding='utf-8'))

GARBLED = {50, 79, 119, 163}  # ridx of non-UTF8 / encoding-damaged text
sample = raw['sample_judgments']
for s in sample:
    if s['ridx'] in GARBLED:
        s['judge'] = 'U'
        s['note'] = 'encoding-garbled text; content unreadable -> undecided'

# recompute ALL per-month label counts from sample (keep L2/L3 unchanged, ensure P+U consistency)
by_month = raw['estimates']['by_month']
for m, rec in by_month.items():
    for lab in ('L2', 'L3', 'P', 'ND', 'U'):
        rec[lab] = sum(1 for s in sample if s['month'] == m and s['judge'] == lab)

undecided = [{'ridx': s['ridx'], 'month': s['month'], 'date': s['date'],
              'agent': s['agent'], 'text80': s['text80'],
              'reason': 'encoding-garbled; cannot determine decision'} for s in sample if s['judge'] == 'U']

final = {
    'meta': {
        'leaf': 'R2',
        'scope': 'Q3 gap re-extraction: user-role conversation messages -> directional (L2) / micro (L3) decisions',
        'generated_at': raw['generated_at'],
        'project': 'D:/eureka_agent',
        'writes_only_here': True,
        'privacy': 'only <=80-char summaries + counts persisted; no long transcripts / no secrets',
    },
    'filter': raw['filter'],
    'method': raw['method'],
    'candidate_classification': raw['candidate_classification_counts'],
    'deep_read': {
        'sample_seed': 20261207,
        'candidate_sample_total': len(sample),
        'per_month_sample_n': {m: sum(1 for s in sample if s['month'] == m) for m in by_month},
        'probe_audit': {'n': 80, 'false_negatives': 0,
                        'note': '80/80 audited probe messages were genuine probes; FN upper (rule of three) ~3.75%'},
        'label_legend': raw['deep_read_labels_legend'],
    },
    'sample_judgments': sample,
    'undecided': undecided,
    'estimates': {
        'per_month': by_month,
        'extrapolated_point': raw['estimates']['extrapolated_point'],
        'date_distribution_monthly': {
            m: {'candidate_pool': by_month[m]['pool'],
                'real_point': raw['estimates']['extrapolated_point'][m]['real'],
                'L2_point': raw['estimates']['extrapolated_point'][m]['L2'],
                'L3_point': raw['estimates']['extrapolated_point'][m]['L3']}
            for m in by_month
        },
        'totals_gross': raw['estimates']['totals'],
        'deterministic_point': raw['estimates']['deterministic_point'],
        'deduped': raw['estimates']['deduped_estimate'],
        'dup_rate_by_month': raw['estimates']['dup_by_month'],
        'probe_fn_sensitivity': raw['estimates']['probe_fn_sensitivity'],
    },
    'dedupe_rules': [
        'message dedupe across two DBs by message id (before classification)',
        'exact-text dedupe: sha1(text) identical within same month counted once (approx multi-round repeats)',
        'same-session consecutive short continuations are NOT merged across different days (each is a distinct continuation act); reported as gross',
        'gross estimate = upper bound of distinct decision turns; deduped = lower bound (mild over-dedupe possible for legitimate repeated 继续/批准)',
    ],
    'residual_uncertainty': raw['residual_uncertainty'],
    'key_findings': [
        'Overall real-turn ratio 1,808/7,384 = 24.5%, matching the prior uniform 25% estimate.',
        'But composition is strongly month-skewed: Aug ~0% real (all S3a/S3b mechanical cases), Sep ~6% (f13 tests), Oct ~61%, Nov ~95%, Dec ~100%.',
        'Real decision mass concentrates in Oct (≈586) and Nov (≈1,034); Dec partial month ≈171.',
        'L2 dominates real turns (~82%); L3 ~18% in Oct/Nov, higher (~26%) in Dec (many 续接/收口 confirmations).',
        'L2 point 1,471 (1,332–1,604); L3 point 337 (241–450); consistent with gap-analysis 1,477 / 369.',
        'Exact-text dedupe rate 16.8% (mostly repeated test/continuation strings); deduped lower bound: L2 ≈1,226, L3 ≈271.',
        'Probe-pool false negatives negligible: +~29 real (+24 L2) mean under Jeffreys FN prior.',
    ],
}

with open(os.path.join(OUTDIR, 'decisions_session.json'), 'w', encoding='utf-8') as f:
    json.dump(final, f, ensure_ascii=False, indent=1)

print('wrote decisions_session.json')
print('sample', len(sample), 'undecided', len(undecided))
print('U per month', {m: by_month[m]['U'] for m in by_month})
print('totals', json.dumps(raw['estimates']['totals'], ensure_ascii=False))
print('deduped', json.dumps(raw['estimates']['deduped_estimate'], ensure_ascii=False))
