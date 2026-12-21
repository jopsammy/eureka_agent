# -*- coding: utf-8 -*-
"""R12 small-scale stats: single tier, 3 paired A/B cases per arm (9 samples/arm)."""
import glob
import json
import math
import os
import statistics

OUT = r'D:\eureka_agent\test_reports\f34\r12\out'
R12 = r'D:\eureka_agent\test_reports\f34\r12'


def samples(pat):
    xs = []
    seg = {}
    ident = []
    for f in glob.glob(os.path.join(OUT, pat, 'timeline.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        ident.append((d.get('identity_check') or {}).get('ok'))
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            v = (s.get('deltas') or {}).get('D_total_click')
            if isinstance(v, (int, float)):
                xs.append(v)
            sg = (s.get('r11_segments') or {}).get('segments') or {}
            for k, val in sg.items():
                if isinstance(val, (int, float)):
                    seg.setdefault(k, []).append(val)
    return xs, seg, ident


def p(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[max(0, min(len(xs) - 1, int(round((len(xs) - 1) * q))))], 1)


on, onseg, onid = samples('r12_ab_r12_cube_memo_on_*')
off, offseg, offid = samples('r12_ab_r12_cube_memo_off_*')

pairs = []
for i in (1, 2, 3):
    def case_mean(arm):
        f = os.path.join(OUT, 'r12_ab_r12_cube_memo_%s_%d' % (arm, i), 'timeline.json')
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            return None
        vals = [(s.get('deltas') or {}).get('D_total_click') for s in (d.get('samples') or [])
                if s.get('status') == 'OK']
        vals = [v for v in vals if isinstance(v, (int, float))]
        return round(statistics.mean(vals), 1) if vals else None
    a, b = case_mean('on'), case_mean('off')
    if a is not None and b is not None:
        pairs.append({'pair': i, 'on_mean': a, 'off_mean': b, 'delta': round(a - b, 1)})

deltas = [x['delta'] for x in pairs]
mean = statistics.mean(deltas) if deltas else None
sd = statistics.stdev(deltas) if len(deltas) > 1 else 0.0
t = round(mean / (sd / math.sqrt(len(deltas))), 2) if deltas and sd else None

out = {
    'tier': 'single', 'arm': 'r12_cube_memo', 'n_on': len(on), 'n_off': len(off),
    'on': {'p50': p(on, .5), 'p95': p(on, .95), 'mean': round(statistics.mean(on), 1) if on else None,
           'min': min(on) if on else None, 'max': max(on) if on else None,
           'under300': sum(1 for v in on if v < 300)},
    'off': {'p50': p(off, .5), 'p95': p(off, .95), 'mean': round(statistics.mean(off), 1) if off else None,
            'min': min(off) if off else None, 'max': max(off) if off else None,
            'under300': sum(1 for v in off if v < 300)},
    'segments_on': {k: {'n': len(v), 'p50': p(v, .5), 'p95': p(v, .95)} for k, v in onseg.items()},
    'segments_off': {k: {'n': len(v), 'p50': p(v, .5), 'p95': p(v, .95)} for k, v in offseg.items()},
    'identity_on': {'cases': len(onid), 'ok': sum(1 for x in onid if x)},
    'identity_off': {'cases': len(offid), 'ok': sum(1 for x in offid if x)},
    'pairs': pairs, 'paired': {'n': len(deltas), 'mean_delta': round(mean, 1) if mean is not None else None,
                               'sd': round(sd, 1), 't': t},
    'pass_under300_on_p50': (p(on, .5) or 999) < 300,
}
json.dump(out, open(os.path.join(R12, 'stats_small.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
