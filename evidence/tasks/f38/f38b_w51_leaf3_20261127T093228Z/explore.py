import json, statistics

P = r'D:\eureka_agent\test_reports\f38\f38b_w51_group_20261127T092923Z\w51_results.json'
d = json.load(open(P, encoding='utf-8'))
cells = d['cells']
H = d['headroom_H_pp']

def parse(k):
    a = k.split('|')
    return dict(ds=a[0], tier=a[1], rho=float(a[2][3:]), val=a[3], k=int(a[4][1:]), d=int(a[5][1:]))

bad = 0
for k, c in cells.items():
    q = c['points']
    dq = (q['q_weighted']['point'] - q['value_oracle']['point']) * 100
    dc = (q['full_oracle']['point'] - q['value_oracle']['point']) * 100
    dh = (q['q_weighted_qhat']['point'] - q['value_oracle']['point']) * 100
    dd = (q['q_dp_qhat']['point'] - q['value_oracle']['point']) * 100
    if (abs(dq - c['delta_q_pp']) > 0.02 or abs(dc - c['delta_clean_pp']) > 0.02
            or abs(dh - c['delta_qhat_pp']) > 0.03 or abs(dd - c['delta_qdp_pp']) > 0.03):
        bad += 1
        if bad < 5:
            print('MISMATCH', k, c['delta_q_pp'], round(dq, 3), c['delta_clean_pp'], round(dc, 3), c['delta_qdp_pp'], round(dd, 3))
print('def mismatch count', bad, 'of', len(cells))
eq = sum(1 for c in cells.values() if abs(c['points']['q_weighted']['point'] - c['points']['full_oracle']['point']) < 1e-9)
print('q_weighted==full_oracle cells', eq)
print('H keys k=1 only?', all(parse(k)['k'] == 1 for k in H))

viol = []
mx = -1e9
for k, hv in H.items():
    c = cells[k]
    diff = c['delta_clean_pp'] - hv
    mx = max(mx, diff)
    if diff > 1e-6:
        viol.append((k, c['delta_clean_pp'], hv, diff))
print('H check: viol', len(viol), 'max(clean-H)', round(mx, 4))

print('\n== mean delta_clean_pp k1 d1 by rho,val (across ds,tier) ==')
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    row = {}
    for val in ['const', 'bytes', 'graded']:
        xs = [c['delta_clean_pp'] for k, c in cells.items() if (pa := parse(k))['rho'] == rho and pa['val'] == val and pa['k'] == 1 and pa['d'] == 1]
        row[val] = round(statistics.mean(xs), 3) if xs else None
    print(rho, row)

print('\n== high tier k1 d1 by rho, ds, val ==')
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    row = {}
    for ds in ['S3', 'S2k3']:
        row[ds] = {}
        for val in ['const', 'bytes', 'graded']:
            xs = [c['delta_clean_pp'] for k, c in cells.items() if (pa := parse(k))['ds'] == ds and pa['tier'] == 'high' and pa['rho'] == rho and pa['val'] == val and pa['k'] == 1 and pa['d'] == 1]
            row[ds][val] = round(xs[0], 3) if xs else None
    print(rho, row)

print('\n== delta_clean by d, all cells ==')
for dd in [1, 3, 6, 12]:
    xs = [c['delta_clean_pp'] for c in cells.values() if c['d'] == dd]
    print('d', dd, 'mean', round(statistics.mean(xs), 3), 'max', round(max(xs), 3), 'n', len(xs), 'n_nonzero', sum(1 for x in xs if x != 0))

print('\n== delta_clean by d,val (mean over ds,tier,rho,k) ==')
for dd in [1, 3, 6, 12]:
    row = {}
    for v in ['const', 'bytes', 'graded']:
        xs = [c['delta_clean_pp'] for k, c in cells.items() if c['d'] == dd and parse(k)['val'] == v]
        row[v] = round(statistics.mean(xs), 3)
    print('d', dd, row)

print('\n== delta_qdp by d,val (k1 only) ==')
for dd in [1, 3, 6, 12]:
    row = {}
    for v in ['const', 'bytes', 'graded']:
        xs = [c['delta_qdp_pp'] for k, c in cells.items() if c['d'] == dd and parse(k)['val'] == v and parse(k)['k'] == 1]
        row[v] = round(statistics.mean(xs), 3)
    print('d', dd, row)

print('\n== H stats by d,val (k1) ==')
for dd in [1, 3, 6, 12]:
    row = {}
    for v in ['const', 'bytes', 'graded']:
        xs = [hv for k, hv in H.items() if parse(k)['d'] == dd and parse(k)['val'] == v]
        row[v] = dict(mean=round(statistics.mean(xs), 2), min=round(min(xs), 2), max=round(max(xs), 2), n=len(xs))
    print('d', dd, row)

print('\n== counts: delta_clean thresholds ==')
for tau in [0.05, 0.5, 1.0, 2.0, 3.0]:
    n = sum(1 for c in cells.values() if c['delta_clean_pp'] < tau)
    print('tau', tau, 'cells with delta_clean<tau', n, '=', round(100 * n / len(cells), 2), '%')

print('\n== counts: H<threshold (k1 cells, n=360) ==')
for tau in [0.05, 0.5, 1.0, 2.0, 3.0, 5.0]:
    n = sum(1 for hv in H.values() if hv < tau)
    print('tau', tau, 'H<tau', n, '=', round(100 * n / len(H), 2), '%')

print('\n== saturation: cells with value_oracle==1.0 ==')
sat = [k for k, c in cells.items() if c['points']['value_oracle']['point'] >= 1.0 - 1e-9]
print('n value_oracle full coverage', len(sat), round(100 * len(sat) / len(cells), 2), '%')
print('by d', {dd: sum(1 for k in sat if parse(k)['d'] == dd) for dd in [1, 3, 6, 12]})

print('\n== cells with delta_clean==0 exactly ==')
z = [k for k, c in cells.items() if abs(c['delta_clean_pp']) < 1e-9]
print('n', len(z), round(100 * len(z) / len(cells), 2), '%', 'by d', {dd: sum(1 for k in z if parse(k)['d'] == dd) for dd in [1, 3, 6, 12]})

print('\n== corr_q_v stats by rho ==')
cors = d['corr_q_v']
byrho = {}
for k, v in cors.items():
    a = k.split('|')
    rho = float(a[2][3:])
    byrho.setdefault(rho, []).append(v)
for rho in sorted(byrho):
    print(rho, 'mean', round(statistics.mean(byrho[rho]), 4), 'min', round(min(byrho[rho]), 4), 'max', round(max(byrho[rho]), 4))
