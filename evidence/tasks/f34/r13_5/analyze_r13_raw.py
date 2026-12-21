# -*- coding: utf-8 -*-
"""R13.5 read-only re-analysis of existing R13 raw (old kernel): per-sample identity + slow/fast composition.

This is NOT a new arm; it is evidence review of already-collected R13 data.
"""
import glob
import json
import os
import statistics

R13 = r'D:\eureka_agent\test_reports\f34\r13'
OUT = r'D:\eureka_agent\test_reports\f34\r13_5\analysis'
KEYS = ['D_total', 'A_main', 'B_render', 'f2s', 's2st', 's2c', 'c2u', 'D_commit', 'D_DOM']


def med(xs):
    return round(statistics.median(xs), 1) if xs else None


def load(arm):
    rows = []
    for f in sorted(glob.glob(os.path.join(R13, 'out', 'r13_%s_single_*' % arm, 'timeline.json'))):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            m = (s.get('r13_metrics') or {}).get('metrics') or {}
            val = lambda k: (m.get(k) or {}).get('value')
            seg = (s.get('r11_segments') or {}).get('segments') or {}
            row = {
                'sample': s.get('nonce'), 'path': s.get('path'),
                'D_total': val('D_total'), 'A_main': val('A_main'), 'B_render': val('B_render'),
                'f2s': seg.get('frame_to_stream'), 's2st': seg.get('stream_to_store'),
                's2c': seg.get('store_to_commit'), 'c2u': seg.get('commit_to_ui'),
                'D_commit': val('D_commit'), 'D_DOM': val('D_DOM'),
                'identity': s.get('r11_identity'),
            }
            rows.append(row)
    return rows


out = {'source': 'R13 existing raw (old kernel 4096); NOT a new R13.5 arm', 'arms': {}}
for arm in ('on', 'off'):
    rows = load(arm)
    diffs = []
    for r in rows:
        parts = [r['f2s'], r['s2st'], r['s2c'], r['c2u']]
        if all(isinstance(x, (int, float)) for x in parts) and isinstance(r['B_render'], (int, float)):
            diffs.append(abs(r['B_render'] - sum(parts)))
    slow = [r for r in rows if isinstance(r['D_DOM'], (int, float)) and r['D_DOM'] > 200]
    fast = [r for r in rows if not (isinstance(r['D_DOM'], (int, float)) and r['D_DOM'] > 200)]

    def agg(group):
        return {k: med([r[k] for r in group if isinstance(r[k], (int, float))]) for k in KEYS}

    out['arms'][arm] = {
        'n': len(rows),
        'identity_n': len(diffs),
        'identity_max_abs_err': round(max(diffs), 3) if diffs else None,
        'p50_of_B_render': med([r['B_render'] for r in rows if isinstance(r['B_render'], (int, float))]),
        'sum_of_segment_p50s': (lambda: None)(),
        'fast': {'n': len(fast), **agg(fast)},
        'slow': {'n': len(slow), **agg(slow)},
        'rows': rows,
    }
    seg_p50 = [med([r[k] for r in rows if isinstance(r[k], (int, float))]) for k in ('f2s', 's2st', 's2c', 'c2u')]
    out['arms'][arm]['sum_of_segment_p50s'] = round(sum(x for x in seg_p50 if x is not None), 1)

os.makedirs(OUT, exist_ok=True)
json.dump(out, open(os.path.join(OUT, 'r13_raw_identity.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({a: {k: v[k] for k in ('n', 'identity_n', 'identity_max_abs_err', 'p50_of_B_render', 'sum_of_segment_p50s')}
                  for a, v in out['arms'].items()}, ensure_ascii=False, indent=1))
for a, v in out['arms'].items():
    print(a, 'fast', {k: v['fast'][k] for k in KEYS})
    print(a, 'slow', {k: v['slow'][k] for k in KEYS})
