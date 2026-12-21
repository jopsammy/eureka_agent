# -*- coding: utf-8 -*-
"""R13 stats: seven metrics per arm, path split, bimodal accounting."""
import glob
import json
import os
import statistics

R13 = r'D:\eureka_agent\test_reports\f34\r13'
OUT = os.path.join(R13, 'out')
KEYS = ['D_total', 'D_proj', 'D_abort', 'A_main', 'B_render', 'D_commit', 'D_DOM']


def p(xs, q):
    if not xs:
        return None
    xs = sorted(xs)
    return round(xs[max(0, min(len(xs) - 1, int(round((len(xs) - 1) * q))))], 1)


def collect(tag):
    per = {k: [] for k in KEYS}
    paths = {}
    ddom_slow = 0
    n_ok = 0
    for f in sorted(glob.glob(os.path.join(OUT, 'r13_%s_single_*' % tag, 'timeline.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            rm = s.get('r13_metrics') or {}
            m = rm.get('metrics') or {}
            if not m:
                continue
            n_ok += 1
            pth = s.get('path') or 'unknown'
            paths[pth] = paths.get(pth, 0) + 1
            for k in KEYS:
                v = (m.get(k) or {}).get('value')
                if isinstance(v, (int, float)):
                    per[k].append(v)
            if isinstance((m.get('D_DOM') or {}).get('value'), (int, float)) and m['D_DOM']['value'] > 200:
                ddom_slow += 1
    agg = {k: {'n': len(v), 'p50': p(v, .5), 'p95': p(v, .95),
               'mean': round(statistics.mean(v), 1) if v else None,
               'min': min(v) if v else None, 'max': max(v) if v else None}
           for k, v in per.items()}
    return agg, paths, ddom_slow, n_ok


on, on_path, on_slow, on_n = collect('on')
off, off_path, off_slow, off_n = collect('off')

# path split for ON
on_iso = {k: [] for k in KEYS}
for f in sorted(glob.glob(os.path.join(OUT, 'r13_on_single_*', 'timeline.json'))):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    for s in d.get('samples') or []:
        if s.get('status') != 'OK':
            continue
        rm = s.get('r13_metrics') or {}
        if (s.get('path') or '') != 'iso':
            continue
        for k in KEYS:
            v = ((rm.get('metrics') or {}).get(k) or {}).get('value')
            if isinstance(v, (int, float)):
                on_iso[k].append(v)
on_iso_agg = {k: {'n': len(v), 'p50': p(v, .5), 'p95': p(v, .95)} for k, v in on_iso.items()}

# fallback attempt
fb = {'n_valid': 0, 'path_counts': {}, 'honored': False, 'note': 'force-fallback attempt stalled'}
for f in sorted(glob.glob(os.path.join(OUT, 'r13_fb_single_*', 'timeline.json'))):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    fb['path_counts'] = d.get('path_counts') or {}
    fb['n_valid'] = d.get('n_valid')
    ff = d.get('force_fallback') or {}
    fb['honored'] = bool(ff.get('honored'))
    fb['observed_paths'] = ff.get('observed_paths')
    fb['honored_samples'] = ff.get('honored_samples')

out = {
    'round': 'R13',
    'arm': 'N++',
    'criterion': 'single D_total p50 < 300ms',
    'on': {'n': on_n, 'metrics': on, 'paths': on_path, 'd_dom_gt200': on_slow,
           'under_300': sum(1 for v in [] )},
    'off': {'n': off_n, 'metrics': off, 'paths': off_path, 'd_dom_gt200': off_slow},
    'on_iso': on_iso_agg,
    'fallback': fb,
}
# under-300 counts
for arm, agg in (('on', on), ('off', off)):
    vals = []
    for f in sorted(glob.glob(os.path.join(OUT, 'r13_%s_single_*' % arm, 'timeline.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            v = (((s.get('r13_metrics') or {}).get('metrics') or {}).get('D_total') or {}).get('value')
            if isinstance(v, (int, float)):
                vals.append(v)
    out[arm]['under_300'] = sum(1 for v in vals if v < 300)
    out[arm]['d_total_values'] = vals

out['verdict'] = 'PASS' if (on['D_total']['p50'] or 999) < 300 else 'NOT_MET'
json.dump(out, open(os.path.join(R13, 'stats_r13.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({'on_n': on_n, 'on': {k: on[k]['p50'] for k in KEYS}, 'on_paths': on_path,
                  'on_ddom_gt200': on_slow, 'on_under300': out['on']['under_300'],
                  'off_n': off_n, 'off': {k: off[k]['p50'] for k in KEYS}, 'off_ddom_gt200': off_slow,
                  'fallback': fb, 'verdict': out['verdict']}, ensure_ascii=False, indent=1))
