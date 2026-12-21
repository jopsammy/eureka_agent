# -*- coding: utf-8 -*-
"""Aggregate f43 P3b prebuilt Step1 file-observed samples -> PREBUILT_STEP1_STATS.json"""
import glob
import json
import math
import os
import random
import statistics

ROOT = r'D:\eureka_agent'
PAT = os.path.join(ROOT, 'test_reports', 'f43', 'p3b', '_runs', '*', '*', 'case_result.json')
OUT = os.path.join(ROOT, 'test_reports', 'f43', 'p3b', 'PREBUILT_STEP1_STATS.json')

rows = []
for p in glob.glob(PAT):
    try:
        j = json.load(open(p, encoding='utf-8'))
    except Exception:
        continue
    if j.get('measurement') != 'prebuilt_file_firstscreen':
        continue
    run = os.path.basename(os.path.dirname(os.path.dirname(p)))
    rows.append((run, j.get('status'), j.get('wall_ms'), j.get('phases') or {}, j.get('bbprobe') or {}))
rows.sort(key=lambda x: x[0])


def nr(v, p):
    k = math.ceil(p / 100 * len(v))
    k = min(max(k, 1), len(v))
    return v[k - 1]


vals = sorted(int(w) for _, s, w, _, _ in rows if s == 'PASS' and w is not None)
fails = [int(w) for _, s, w, _, _ in rows if s != 'PASS' and w is not None]
random.seed(42)
meds = []
for _ in range(5000):
    b = [random.choice(vals) for _ in vals]
    meds.append(statistics.median(b))
meds.sort()

# phase stats (from app-log second-precision relative)
def ph(key):
    xs = [ph.get(key) for _, s, _, ph, _ in rows if s == 'PASS' and isinstance(ph.get(key), (int, float))]
    return xs

out = {
    'measurement': 'prebuilt_file_firstscreen',
    'note': 'second evidence source: app-log strict first-screen gate; official chatbox_ready plumbing is dev-gated in prebuilt (CDP index.ts:isDev; LoggerService console if(isDev); ELECTRON_NO_ATTACH_CONSOLE=1)',
    'n_total': len(rows),
    'n_pass': len(vals),
    'n_fail': len(rows) - len(vals),
    'samples_pass_ms': vals,
    'fail_ms': fails,
    'min': min(vals) if vals else None,
    'max': max(vals) if vals else None,
    'p50': nr(vals, 50) if vals else None,
    'p95': nr(vals, 95) if vals else None,
    'mean': round(statistics.mean(vals), 1) if vals else None,
    'std': round(statistics.pstdev(vals), 1) if len(vals) > 1 else None,
    'bootstrap_ci95_median': [meds[int(0.025 * len(meds))], meds[int(0.975 * len(meds)) - 1]] if vals else None,
    'phases_s_median': {
        'migration_check_s': round(statistics.median(ph('migration_check_s')), 2) if ph('migration_check_s') else None,
        'api_started_s': round(statistics.median(ph('api_started_s')), 2) if ph('api_started_s') else None,
        'renderer_ready_s': round(statistics.median(ph('renderer_ready_s')), 2) if ph('renderer_ready_s') else None,
        'app_eval_to_ready_ms': round(statistics.median(ph('app_eval_to_ready_ms')), 1) if ph('app_eval_to_ready_ms') else None,
        'vite': 'skip(prebuilt)',
    },
    'dev_baseline_p0b': {'n': 9, 'n_pass': 7, 'p50': 95218, 'p95': 105666,
                          'note': 'dev renderer, contended upper bound (P0b STEP1_STATS.json)'},
    'rows': [{'run': r, 'status': s, 'wall_ms': w, 'phases': ph, 'hasInput': b.get('hasInput'),
              'strict': b.get('strict'), 'recentLongTaskMs': b.get('recentLongTaskMs')} for r, s, w, ph, b in rows],
}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(json.dumps({k: out[k] for k in ('n_total', 'n_pass', 'n_fail', 'min', 'max', 'p50', 'p95',
                                      'mean', 'std', 'bootstrap_ci95_median', 'phases_s_median')},
                 ensure_ascii=False, indent=2))
