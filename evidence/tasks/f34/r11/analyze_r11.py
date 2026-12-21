# -*- coding: utf-8 -*-
"""F34-R11 statistics: 7-tier matrix + paired A/B + B_render four-segment decomposition."""
import glob
import json
import math
import os
import statistics

ROOT = r'D:\eureka_agent\test_reports\f34\r11\harness'
OUT = os.path.join(ROOT, 'out')
TIERS = ['single', 'tool-in-flight', 'chain', 'parent', 'deep', 'multi-session', 'long-tail']
SEG_KEYS = ['frame_to_stream', 'stream_to_store', 'store_to_commit', 'render_wait', 'render_body',
            'render_commit', 'commit_to_ui']


def pct(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    k = max(0, min(len(xs) - 1, int(round((len(xs) - 1) * q))))
    return round(xs[k], 1)


def collect(files):
    vals = {k: [] for k in ('D_total_click', 'D_proj', 'B_render', 'A_main', 'D_abort')}
    segs = {k: [] for k in SEG_KEYS}
    status = {}
    n_samples = 0
    for f in files:
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            n_samples += 1
            st = s.get('status')
            status[st] = status.get(st, 0) + 1
            if st != 'OK':
                continue
            dd = s.get('deltas') or {}
            for k in vals:
                v = dd.get(k)
                if isinstance(v, (int, float)):
                    vals[k].append(v)
            br = s.get('B_render')
            if isinstance(br, (int, float)):
                vals['B_render'].append(br)
            sg = (s.get('r11_segments') or {}).get('segments') or {}
            for k in SEG_KEYS:
                v = sg.get(k)
                if isinstance(v, (int, float)):
                    segs[k].append(v)
    agg = {}
    for k, xs in vals.items():
        agg[k] = {'n': len(xs), 'p50': pct(xs, .5), 'p95': pct(xs, .95),
                  'mean': round(statistics.mean(xs), 1) if xs else None,
                  'min': round(min(xs), 1) if xs else None,
                  'max': round(max(xs), 1) if xs else None}
    for k, xs in segs.items():
        agg[k] = {'n': len(xs), 'p50': pct(xs, .5), 'p95': pct(xs, .95)}
    return agg, status, n_samples


result = {'tiers': {}, 'ab': {}, 'identity': {}, 'counts': {}}
for tier in TIERS:
    files = sorted(glob.glob(os.path.join(OUT, 'r11_matrix_%s_*' % tier.replace('-', '_'), 'timeline.json')))
    agg, status, n = collect(files)
    ident_ok = 0
    ident_bad = []
    for f in files:
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        ic = d.get('identity_check') or {}
        if ic.get('ok'):
            ident_ok += 1
        elif ic.get('evaluable') is False and (ic.get('n_unevaluable') or 0) > 0:
            ident_bad.append({'file': os.path.basename(os.path.dirname(f)),
                              'n_evaluated': ic.get('n_evaluated'), 'n_unevaluable': ic.get('n_unevaluable')})
        elif ic.get('ok') is False:
            ident_bad.append({'file': os.path.basename(os.path.dirname(f)), 'ic': ic})
    result['tiers'][tier] = {'files': len(files), 'samples': n, 'status': status, **agg}
    result['identity'][tier] = {'files_ok': ident_ok, 'files_total': len(files), 'not_ok': ident_bad[:6]}
    result['counts'][tier] = agg['D_total_click']['n']

# A/B paired (per-sample)
ab = {'on': collect(sorted(glob.glob(os.path.join(OUT, 'ab_entry_narrow_on_*', 'timeline.json'))))[0],
      'off': collect(sorted(glob.glob(os.path.join(OUT, 'ab_entry_narrow_off_*', 'timeline.json'))))[0]}
# pair-level
pairs = []
for i in range(1, 8):
    on_f = os.path.join(OUT, 'ab_entry_narrow_on_%d' % i, 'timeline.json')
    off_f = os.path.join(OUT, 'ab_entry_narrow_off_%d' % i, 'timeline.json')

    def med(path, key='D_total_click'):
        xs = []
        try:
            d = json.load(open(path, encoding='utf-8'))
        except Exception:
            return None
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            v = (s.get('deltas') or {}).get(key)
            if isinstance(v, (int, float)):
                xs.append(v)
        return round(statistics.mean(xs), 1) if xs else None

    a, b = med(on_f), med(off_f)
    if a is not None and b is not None:
        pairs.append({'pair': i, 'on': a, 'off': b, 'delta_on_minus_off': round(a - b, 1)})
deltas = [p['delta_on_minus_off'] for p in pairs]
if deltas:
    mean = statistics.mean(deltas)
    sd = statistics.stdev(deltas) if len(deltas) > 1 else 0.0
    t = mean / (sd / math.sqrt(len(deltas))) if sd else None
    ab['paired'] = {'n_pairs': len(deltas), 'mean_delta': round(mean, 1),
                    'sd': round(sd, 1), 't': round(t, 2) if t is not None else None,
                    'wins_on': sum(1 for x in deltas if x < 0), 'wins_off': sum(1 for x in deltas if x > 0),
                    'pairs': pairs}
result['ab'] = ab

insufficient = [t for t, c in result['counts'].items() if c < 20]
result['matrix_ok'] = not insufficient
result['insufficient_tiers'] = insufficient
result['under300'] = {t: {'n': result['tiers'][t]['D_total_click']['n'],
                          'p50': result['tiers'][t]['D_total_click']['p50'],
                          'pass': (result['tiers'][t]['D_total_click']['p50'] or 999) < 300}
                      for t in TIERS}
json.dump(result, open(os.path.join(ROOT, '..', 'stats_round11.json'), 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(json.dumps({'counts': result['counts'], 'matrix_ok': result['matrix_ok'],
                  'single': result['tiers']['single']['D_total_click'],
                  'ab_paired': result['ab']['paired']}, ensure_ascii=False, indent=1))
