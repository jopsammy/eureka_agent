import json, statistics

P = r'D:\eureka_agent\test_reports\f38\f38b_w51_group_20261127T092923Z\w51_results.json'
d = json.load(open(P, encoding='utf-8'))
cells = d['cells']
H = d['headroom_H_pp']

def parse(k):
    a = k.split('|')
    return dict(ds=a[0], tier=a[1], rho=float(a[2][3:]), val=a[3], k=int(a[4][1:]), d=int(a[5][1:]))

print('== H in (0,2) count ==', sum(1 for hv in H.values() if 0 < hv < 2.0), 'H==0', sum(1 for hv in H.values() if hv == 0))

print('\n== E1 tau=2 by value arm ==')
for v in ['const', 'bytes', 'graded']:
    xs = [c for k, c in cells.items() if parse(k)['val'] == v]
    n = sum(1 for c in xs if c['delta_clean_pp'] < 2.0)
    print(v, 'prune', n, '/', len(xs), '=', round(100 * n / len(xs), 2), '%')

print('\n== E1 tau=2 by d (all) ==')
for dd in [1, 3, 6, 12]:
    xs = [c for k, c in cells.items() if parse(k)['d'] == dd]
    n = sum(1 for c in xs if c['delta_clean_pp'] < 2.0)
    print('d', dd, 'prune', n, '/', len(xs), '=', round(100 * n / len(xs), 2), '%')

print('\n== E1 tau=2 by rho (bytes/graded only) ==')
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    xs = [c for k, c in cells.items() if parse(k)['rho'] == rho and parse(k)['val'] in ('bytes', 'graded')]
    n = sum(1 for c in xs if c['delta_clean_pp'] < 2.0)
    print('rho', rho, 'prune', n, '/', len(xs), '=', round(100 * n / len(xs), 2), '%')

print('\n== H<2 among bytes/graded k1 (n=240) ==')
xs = [hv for k, hv in H.items() if parse(k)['val'] in ('bytes', 'graded')]
print('prune', sum(1 for hv in xs if hv < 2.0), '/', len(xs))
print('H<2 among const k1 (n=120):', sum(1 for k, hv in H.items() if parse(k)['val'] == 'const' and hv < 2.0))

print('\n== estimator rule Dqdp < 2 ==')
for v in ['const', 'bytes', 'graded']:
    xs = [c for k, c in cells.items() if parse(k)['val'] == v]
    n = sum(1 for c in xs if c['delta_qdp_pp'] < 2.0)
    print(v, 'prune', n, '/', len(xs))
xs = [c for c in cells.values()]
print('ALL prune', sum(1 for c in xs if c['delta_qdp_pp'] < 2.0), '/', len(xs), '=', round(100 * sum(1 for c in xs if c['delta_qdp_pp'] < 2.0) / len(xs), 2), '%')

print('\n== delta_qdp graded d3 detail (k1) ==')
for k, c in sorted(cells.items()):
    pa = parse(k)
    if pa['val'] == 'graded' and pa['d'] == 3 and pa['k'] == 1 and pa['ds'] == 'S3':
        print(k, 'qdp', c['delta_qdp_pp'], 'clean', c['delta_clean_pp'])

print('\n== delta_qdp d1 bytes/graded nonzero? ==')
nz = [(k, c['delta_qdp_pp']) for k, c in cells.items() if parse(k)['d'] == 1 and parse(k)['val'] in ('bytes', 'graded') and abs(c['delta_qdp_pp']) > 1e-9]
print('nonzero count', len(nz), nz[:5])

print('\n== S3 high bytes/graded d1 k1 CI overlap ==')
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    for v in ['bytes', 'graded']:
        k = f'S3|high|rho{rho:.2f}|{v}|k1|d1'
        c = cells[k]
        vo = c['points']['value_oracle']['wilson_ci']
        fo = c['points']['full_oracle']['wilson_ci']
        overlap = max(0.0, min(vo[1], fo[1]) - max(vo[0], fo[0]))
        print(rho, v, 'vo', vo, 'fo', fo, 'overlap', round(overlap, 4), 'dclean', c['delta_clean_pp'])

print('\n== union rule counts (all 1440): d>=6 OR dclean<2 ==')
n = sum(1 for k, c in cells.items() if parse(k)['d'] >= 6 or c['delta_clean_pp'] < 2.0)
print(n, '/', len(cells), round(100 * n / len(cells), 2), '%')
print('== intersect: dclean<2 AND val in bytes/graded ==')
n = sum(1 for k, c in cells.items() if parse(k)['val'] in ('bytes', 'graded') and c['delta_clean_pp'] < 2.0)
print(n, '/', len(cells), round(100 * n / len(cells), 2), '%')
tot_bg = sum(1 for k in cells if parse(k)['val'] in ('bytes', 'graded'))
print('  within bytes/graded:', n, '/', tot_bg, round(100 * n / tot_bg, 2), '%')

print('\n== kept (not pruned by dclean<2) ==')
kept = [(k, c['delta_clean_pp']) for k, c in cells.items() if c['delta_clean_pp'] >= 2.0]
print('n kept', len(kept))
from collections import Counter
print('by d', Counter(parse(k)['d'] for k, _ in kept))
print('by val', Counter(parse(k)['val'] for k, _ in kept))
print('by rho', Counter(parse(k)['rho'] for k, _ in kept))
print('max', max(x for _, x in kept))
