# -*- coding: utf-8 -*-
"""Finalize R13 stats: add fast/slow split, write R13_SUMMARY + decision/R13.json, run chart."""
import glob
import json
import os
import statistics

R13 = r'D:\eureka_agent\test_reports\f34\r13'
DEC = r'D:\eureka_agent\test_reports\f34\r12_equiv3\decision'
S = json.load(open(os.path.join(R13, 'stats_r13.json'), encoding='utf-8'))
KEYS = ['D_total', 'D_proj', 'D_abort', 'A_main', 'B_render', 'D_commit', 'D_DOM']


def split(arm):
    fast, slow, commit, ddom = [], [], [], []
    for f in glob.glob(os.path.join(R13, 'out', 'r13_%s_single_*' % arm, 'timeline.json')):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for s in d.get('samples') or []:
            if s.get('status') != 'OK':
                continue
            m = (s.get('r13_metrics') or {}).get('metrics') or {}
            dt = (m.get('D_total') or {}).get('value')
            dd = (m.get('D_DOM') or {}).get('value')
            dc = (m.get('D_commit') or {}).get('value')
            if not isinstance(dt, (int, float)):
                continue
            (slow if isinstance(dd, (int, float)) and dd > 200 else fast).append(dt)
            if isinstance(dd, (int, float)):
                ddom.append(dd)
            if isinstance(dc, (int, float)):
                commit.append(dc)
    med = lambda xs: round(statistics.median(xs), 1) if xs else None
    return {'n_fast': len(fast), 'fast_p50': med(fast), 'n_slow': len(slow), 'slow_p50': med(slow),
            'd_dom_p50': med(ddom), 'd_commit_p50': med(commit)}


S['fast_slow'] = {'on': split('on'), 'off': split('off')}
json.dump(S, open(os.path.join(R13, 'stats_r13.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

on = S['on']['metrics']
on[''] = None
def m(arm, k):
    return S[arm]['metrics'][k]['p50']

summary = {
    'round': 'R13',
    'arm': 'N++ (DOM/SVG incremental)',
    'date': '2026-11-13',
    'path': 'iso',
    'criterion': 'single D_total p50 < 300ms',
    'verdict': 'NOT_MET',
    'n': S['on']['n'],
    'metrics': {k: {'p50': m('on', k), 'p95': S['on']['metrics'][k]['p95'], 'n': S['on']['metrics'][k]['n']}
                for k in KEYS},
    'control_off': {'n': S['off']['n'],
                    'metrics': {k: {'p50': m('off', k), 'p95': S['off']['metrics'][k]['p95']} for k in KEYS}},
    'fast_slow': S['fast_slow'],
    'under_300': {'on': S['on']['under_300'], 'off': S['off']['under_300']},
    'paths': {'on': S['on']['paths'], 'off': S['off']['paths']},
    'fallback': S['fallback'],
    'a_main': {'f34_r13': m('on', 'A_main'), 'r10_reference': 119.0,
               'f701_a_main_kernel': {'value_ms': 31.5, 'baseline_ms': 409.0,
                                      'note': 'different event semantics; not mixed with F34 A_main'}},
    'nplus': {
        'switch': '__eureka_r13_nplus (default OFF)',
        'files': [
            'modules/模块12_集群树可视化/src/domain/structureState.ts (new)',
            'modules/模块12_集群树可视化/src/domain/clusterTree.ts (+re-exports)',
            'modules/模块12_集群树可视化/src/view/ClusterTreeCanvas.tsx (node memo/refs/camera/rails/desc/force-fallback)',
            'modules/模块12_集群树可视化/src/view/ClusterTreeIso.tsx (structural memo/points reuse/desc/fallback hook)',
            'modules/模块12_集群树可视化/src/view/LabelLayer.tsx (placement/state split, per-label bail)',
            'modules/模块12_集群树可视化/src/view/ClusterTreePanel.tsx (panel memo)',
            'modules/模块12_集群树可视化/src/view/r13PanelMemo.ts (new comparator)',
            'cherry .../components/ClusterTreeTrigger.tsx (vm stabilization, layout by structuralKey, stable navigate)',
        ],
        'tests': 'module12 tsc RC0; vitest 37 files / 395 tests PASS; cherry typecheck:web RC0',
    },
    'root_cause': {
        'slow_mode': 'D_DOM > 200ms in ~43% ON samples (9/21) and ~23% OFF (5/22); arm-independent post-commit DOM-flip delay',
        'fast_mode': 'when D_DOM<=200, ON p50 268.9 (n=12) vs OFF 253.4 (n=17): N++ neutral',
        'conclusion': 'N++ cut/neutralized commit but the end-to-end blocker is the slow post-commit mode; A_main unchanged (117.9 vs R10 119.0) => renderer-layer only',
    },
    'environment': {'offset': 51, 'ports': {'vite': 5224, 'cdp': 9384, 'api': 23384},
                    'shared_kernel_pid': 29028, 'shared_bridge_pid': 17960,
                    'human_cherry_pid': 32184, 'shared_restarted': False},
    'gn004': {'status': 'PENDING', 'submission_id': None},
    'report': 'test_reports/f34/r13/F02_TERMINATION_REPORT_ROUND13.html',
    'decision_doc': 'test_reports/f34/r12_equiv3/decision/DECISION_NPLUSPLUS_R13.md',
}
json.dump(summary, open(os.path.join(R13, 'R13_SUMMARY.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

r13_json = {
    'round': 'R13', 'arm': 'N++', 'date': '2026-11-13', 'path': 'iso', 'n': S['on']['n'],
    'd_total': m('on', 'D_total'), 'd_proj': m('on', 'D_proj'), 'd_abort': m('on', 'D_abort'),
    'a_main': m('on', 'A_main'), 'b_render': m('on', 'B_render'), 'd_commit': m('on', 'D_commit'),
    'd_dom': m('on', 'D_DOM'), 'p50': m('on', 'D_total'), 'p95': S['on']['metrics']['D_total']['p95'],
    'measured': True, 'source': 'test_reports/f34/r13/R13_SUMMARY.json',
    'note': ('NOT_MET: single p50 %s >= 300; fast-mode (D_DOM<=200) p50 %s; slow post-commit D_DOM mode %d/%d'
             % (m('on', 'D_total'), S['fast_slow']['on']['fast_p50'], S['fast_slow']['on']['n_slow'], S['on']['n'])),
}
json.dump(r13_json, open(os.path.join(DEC, 'R13.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(json.dumps({'summary_verdict': summary['verdict'], 'd_total': m('on', 'D_total'),
                  'fast_slow': S['fast_slow'], 'r13_json': r13_json}, ensure_ascii=False, indent=1))
