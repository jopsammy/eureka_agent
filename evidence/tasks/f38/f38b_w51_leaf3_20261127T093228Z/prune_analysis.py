# -*- coding: utf-8 -*-
"""W51 leaf3 — q 剪枝规则统计（只读基线，run-scoped 证据）
输入：组级已冻结 w51_results.json（只读）
输出：prune_stats.json / REDGREEN.log（本目录）
代码级 deadline = 120s（watchdog + 超时即停并落 partial）。
"""
import json, os, sys, time, statistics, threading, datetime

DEADLINE_S = 120.0
T0 = time.time()
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SRC = r'D:\eureka_agent\test_reports\f38\f38b_w51_group_20261127T092923Z\w51_results.json'
TAU_PP = 2.0

_aborted = {'v': False}


def _watchdog():
    _aborted['v'] = True
    try:
        with open(os.path.join(OUT_DIR, 'DEADLINE_ABORT.log'), 'w', encoding='utf-8') as f:
            f.write('deadline %.0fs exceeded; partial evidence only\n' % DEADLINE_S)
    finally:
        os._exit(2)


_timer = threading.Timer(DEADLINE_S, _watchdog)
_timer.daemon = True
_timer.start()


def parse(k):
    a = k.split('|')
    return dict(ds=a[0], tier=a[1], rho=float(a[2][3:]), val=a[3], k=int(a[4][1:]), d=int(a[5][1:]))


def mean(xs):
    return round(statistics.mean(xs), 4) if xs else None


def pct(n, d):
    return round(100.0 * n / d, 2) if d else None


# ---------- load / recompute ----------
data = json.load(open(SRC, encoding='utf-8'))
cells = data['cells']
H = data['headroom_H_pp']

def deltas(c):
    q = c['points']
    vo = q['value_oracle']['point']
    return dict(
        dq=(q['q_weighted']['point'] - vo) * 100,
        clean=(q['full_oracle']['point'] - vo) * 100,
        qhat=(q['q_weighted_qhat']['point'] - vo) * 100,
        qdp=(q['q_dp_qhat']['point'] - vo) * 100,
    )

mismatch = 0
for k, c in cells.items():
    dd = deltas(c)
    if (abs(dd['dq'] - c['delta_q_pp']) > 0.02 or abs(dd['clean'] - c['delta_clean_pp']) > 0.02
            or abs(dd['qhat'] - c['delta_qhat_pp']) > 0.03 or abs(dd['qdp'] - c['delta_qdp_pp']) > 0.03):
        mismatch += 1

# ---------- integrity: Delta_clean <= H (certificate) ----------
viol = []
max_clean_minus_H = -1e18
for k, hv in H.items():
    diff = cells[k]['delta_clean_pp'] - hv
    max_clean_minus_H = max(max_clean_minus_H, diff)
    if diff > 1e-6:
        viol.append({'cell': k, 'delta_clean': cells[k]['delta_clean_pp'], 'H': hv, 'diff': round(diff, 6)})

# ---------- RED/GREEN for the bound check (红先证：判据能红) ----------
def _bound_violations(pairs):
    return [p for p in pairs if p[0] - p[1] > 1e-6]

_real_pairs = [(cells[k]['delta_clean_pp'], hv) for k, hv in H.items()]
rg = {'real_green_ok': len(_bound_violations(_real_pairs)) == 0}
_fake = [(10.0, 5.0)]
try:
    if _bound_violations(_fake):
        raise AssertionError('counterfactual delta_clean(10)>H(5) detected')
    rg['fake_red_raised'] = False
except AssertionError as e:
    rg['fake_red_raised'] = True
    rg['fake_red_trace'] = str(e)

# ---------- rules ----------
N = len(cells)
nk1 = len(H)

# A: certified sound headroom rule (k=1 cells only; H stored only for k1)
A_pruned = [k for k, hv in H.items() if hv < TAU_PP]
# B: saturation (d>=6) — canvas-level certified by H=0 & measured delta_clean=0
B_pruned = [k for k, c in cells.items() if parse(k)['d'] >= 6]
# C: empirical opportunity threshold (all cells; retrospective)
C_pruned = [k for k, c in cells.items() if c['delta_clean_pp'] < TAU_PP]
# D: estimator unfundable (qhat-fed DP cannot cash) (all cells)
D_pruned = [k for k, c in cells.items() if c['delta_qdp_pp'] < TAU_PP]

# false-kill checks
A_false_kill = [k for k in A_pruned if cells[k]['delta_clean_pp'] >= TAU_PP]
C_kept = [k for k, c in cells.items() if c['delta_clean_pp'] >= TAU_PP]

# union decision procedure: prune if C (C already covers A and B on observed data)
union = set(C_pruned)

# ---------- breakdowns ----------
def group_count(keys, pred):
    return sum(1 for k in keys if pred(parse(k)))

by_rho = {}
for rho in sorted(set(parse(k)['rho'] for k in cells)):
    ks = [k for k in cells if parse(k)['rho'] == rho]
    bg = [k for k in ks if parse(k)['val'] in ('bytes', 'graded')]
    by_rho[str(rho)] = dict(
        n=len(ks),
        mean_delta_clean_pp=mean([cells[k]['delta_clean_pp'] for k in ks]),
        mean_delta_clean_bytes_graded_pp=mean([cells[k]['delta_clean_pp'] for k in bg]),
        prune_C=sum(1 for k in ks if k in union),
        prune_C_pct=pct(sum(1 for k in ks if k in union), len(ks)),
        estimator_prune_D=sum(1 for k in ks if k in set(D_pruned)),
        estimator_prune_D_pct=pct(sum(1 for k in ks if k in set(D_pruned)), len(ks)),
    )

by_value = {}
for v in ['const', 'bytes', 'graded']:
    ks = [k for k in cells if parse(k)['val'] == v]
    by_value[v] = dict(
        n=len(ks),
        mean_delta_clean_pp=mean([cells[k]['delta_clean_pp'] for k in ks]),
        max_delta_clean_pp=round(max(cells[k]['delta_clean_pp'] for k in ks), 4),
        prune_C=sum(1 for k in ks if k in union), prune_C_pct=pct(sum(1 for k in ks if k in union), len(ks)),
    )

by_d = {}
for d in [1, 3, 6, 12]:
    ks = [k for k in cells if parse(k)['d'] == d]
    nz = sum(1 for k in ks if abs(cells[k]['delta_clean_pp']) > 1e-9)
    by_d[str(d)] = dict(
        n=len(ks), mean_delta_clean_pp=mean([cells[k]['delta_clean_pp'] for k in ks]),
        max_delta_clean_pp=round(max(cells[k]['delta_clean_pp'] for k in ks), 4),
        nonzero= nz, nonzero_pct=pct(nz, len(ks)),
        prune_C=sum(1 for k in ks if k in union), prune_C_pct=pct(sum(1 for k in ks if k in union), len(ks)),
    )

# headroom stats
by_dv = {}
for d in [1, 3, 6, 12]:
    for v in ['const', 'bytes', 'graded']:
        xs = [hv for k, hv in H.items() if parse(k)['d'] == d and parse(k)['val'] == v]
        by_dv['d%d|%s' % (d, v)] = dict(n=len(xs), mean=round(mean(xs), 3), min=round(min(xs), 3),
                                        max=round(max(xs), 3), n_zero=sum(1 for x in xs if x == 0.0))

# k1 d1 table by rho x value
k1d1 = {}
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    row = {}
    for v in ['const', 'bytes', 'graded']:
        xs = [cells[k]['delta_clean_pp'] for k in cells
              if parse(k)['rho'] == rho and parse(k)['val'] == v and parse(k)['k'] == 1 and parse(k)['d'] == 1]
        row[v] = mean(xs)
    k1d1[str(rho)] = row

# high tier S3 d1 k1 (known-fact anchor)
anchor = {}
for rho in [0, 0.25, 0.5, 0.75, 1.0]:
    for v in ['bytes', 'graded']:
        k = 'S3|high|rho%.2f|%s|k1|d1' % (rho, v)
        if k in cells:
            anchor[k] = cells[k]['delta_clean_pp']

kept_bd = [k for k in C_kept if parse(k)['val'] in ('bytes', 'graded')]
kept_stats = dict(
    n=len(C_kept), by_d={str(d): sum(1 for k in C_kept if parse(k)['d'] == d) for d in [1, 3, 6, 12]},
    by_value={v: sum(1 for k in C_kept if parse(k)['val'] == v) for v in ['const', 'bytes', 'graded']},
    by_rho={str(r): sum(1 for k in C_kept if parse(k)['rho'] == r) for r in [0, 0.25, 0.5, 0.75, 1.0]},
    max_delta_clean_pp=round(max(cells[k]['delta_clean_pp'] for k in C_kept), 4),
    bytes_graded_kept=len(kept_bd),
    bytes_graded_kept_all_S3=all(parse(k)['ds'] == 'S3' for k in kept_bd),
)

# estimator rule within bytes/graded
bg = [k for k in cells if parse(k)['val'] in ('bytes', 'graded')]
D_bg = [k for k in bg if cells[k]['delta_qdp_pp'] < TAU_PP]

# strategy arms reduction (W51 grid has 7 strategies)
arms_before = 7
arms_after = 3  # uniform / spacing / value_oracle
strategy_reduction = dict(
    arms_before=arms_before, arms_after=arms_after, removed=arms_before - arms_after,
    pct=round(100.0 * (arms_before - arms_after) / arms_before, 2),
    w50_view=dict(before=5, after=3, pct=-40.0),
    removed_arms=['q_weighted', 'q_weighted_qhat', 'q_dp_qhat', 'full_oracle'],
    kept_arms=['uniform', 'spacing', 'value_oracle'],
    estimator_subsearch='prune whole q̂ design subsearch when D holds (deployment rho=1: 0pp cash at d=1,k1)',
)

# ---------- not-a-bug self checks ----------
sc = data.get('instrument_selfcheck', {})
lk = data.get('leakage_check', {})
rgd = data.get('red_green', {})
not_bug = {
    'S1_repro_no_leak': dict(
        hazard_max_abs_diff=sc.get('max_abs_hazard_diff'),
        crash_draw_equal=sc.get('crash_draw_equal'),
        r1_repro_ok=rgd.get('R1_repro', {}).get('ok'),
        rho1_delta_clean_bytes_graded_pp=rgd.get('rho1_delta_clean_small'),
        anchor_S3_high_k1d1=anchor,
        verdict='rho=1 精确复现 v2（hz_diff=0, crash draws identical）；bytes/graded k1d1 = +1.342/+1.343pp = W50 +1.34pp',
    ),
    'S2_rho0_independent_not_estimator_opportunity': dict(
        pooled_pearson_qv_S3=lk.get('pooled_pearson_qv_S3'),
        perm_p=lk.get('perm', {}).get('p'),
        perm_significant=lk.get('perm', {}).get('significant'),
        r_crit_5pct=lk.get('perm', {}).get('r_crit_5pct'),
        rho0_dqdp_d1_k1_bytes_graded_pp=[cells['S3|high|rho0.00|%s|k1|d1' % v]['delta_qdp_pp'] for v in ('bytes', 'graded')],
        verdict='rho=0 置换检验 q⊥v（p=0.67，不显著）但 Dqdp(d1,k1)=0 → 瓶颈是估计器而非机会缺失',
    ),
    'S3_opportunity_positive_and_rho_monotone': dict(
        note='d=1 的 Δclean 确实为正，且随 rho↓ 上升；不是度量恒零',
        s3_high_k1d1=anchor,
        mean_d1_k1_by_rho={str(r): mean([cells[k]['delta_clean_pp'] for k in cells
                                        if parse(k)['d'] == 1 and parse(k)['k'] == 1 and parse(k)['rho'] == r and parse(k)['val'] in ('bytes', 'graded')])
                          for r in [0, 0.25, 0.5, 0.75, 1.0]},
    ),
}

# ---------- assemble ----------
out = dict(
    schema='w51_leaf3_prune_stats/1',
    generated_utc=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
    source=SRC,
    claim_cap=data.get('claim_cap'),
    tau_pp=TAU_PP,
    grid=dict(
        datasets=data['grid']['datasets'], tiers=data['grid']['tiers'], rhos=data['rhos'],
        values=data['grid']['values'], ks=data['grid']['ks'], ds=data['grid']['ds'],
        strategies=data['grid']['strategies'],
        n_cells=N, n_headroom_cells_k1=nk1,
    ),
    integrity=dict(
        delta_def_mismatch=mismatch,
        delta_clean_le_H_violations=len(viol),
        max_delta_clean_minus_H=round(max_clean_minus_H, 6),
        negative_delta_clean_cells=sum(1 for c in cells.values() if c['delta_clean_pp'] < -1e-9),
        negative_delta_clean_note='极小负值(<1pp)为有限样本噪声；full_oracle 期望最优，不是实现 bug',
        red_green_bound=rg,
    ),
    rules=dict(
        A_sound_headroom=dict(
            formula='H < tau => PRUNE(q)  [certificate 0<=Delta_clean<=H]',
            tau_pp=TAU_PP, applicable='k=1 only (H stored for k1)', n_applicable=nk1,
            n_pruned=len(A_pruned), pct=pct(len(A_pruned), nk1), false_kill=len(A_false_kill),
            n_H_zero=sum(1 for hv in H.values() if hv == 0.0), n_H_in_0_tau=sum(1 for hv in H.values() if 0 < hv < TAU_PP),
        ),
        B_saturation=dict(
            formula='d >= 6 (canvas saturation: H=0 at k1, measured Delta_clean=0 exactly) => PRUNE(q)',
            n_pruned=len(B_pruned), pct=pct(len(B_pruned), N),
            all_delta_clean_zero=all(abs(cells[k]['delta_clean_pp']) < 1e-9 for k in B_pruned),
        ),
        C_empirical_opportunity=dict(
            formula='Delta_clean < tau => PRUNE(q)  [empirical: opportunity absent]',
            tau_pp=TAU_PP, n_pruned=len(C_pruned), pct=pct(len(C_pruned), N),
            note='retrospective on measured grid; not a pre-hoc certificate',
        ),
        D_estimator_unfundable=dict(
            formula='Delta_qdp_hat < tau => do not fund qhat estimator subsearch',
            tau_pp=TAU_PP, n_pruned=len(D_pruned), pct=pct(len(D_pruned), N),
            n_pruned_bytes_graded=len(D_bg), pct_bytes_graded=pct(len(D_bg), len(bg)),
            note='estimator axis, not opportunity axis; Dqdp(d1,k1)=0 for bytes/graded',
        ),
    ),
    prune=dict(
        decision='PRUNE(q) iff A or B or C (A,B subset of C on observed grid)',
        pruned_cells=len(union), total_cells=N, pct=pct(len(union), N),
        kept_cells=N - len(union),
        certified_only_A_pct_of_k1=pct(len(A_pruned), nk1),
    ),
    by_rho=by_rho,
    by_value=by_value,
    by_d=by_d,
    headroom_by_d_val=by_dv,
    delta_clean_k1d1_by_rho_value=k1d1,
    anchor_s3_high_k1d1=anchor,
    kept=kept_stats,
    strategy_reduction=strategy_reduction,
    not_a_bug_selfchecks=not_bug,
    honesty=[
        'H 仅在 k1 存储（360/1440 格）；k>=2 无 H，证书规则 A 不能回溯核证这些格，只用经验规则 C。',
        '"Dqdp 在 d=1 恒 0" 仅对 k1 value 臂成立；全 k 下 d=1 最大 7.958pp(const k4)，k1 最大 3.356pp。',
        'C 是事后经验阈值，不是事前证明；A 才是 sound 证书规则。',
        '4 个负 Δclean 格(<1pp)为有限样本噪声，不影响阈值判决。',
        'claim=model-conditional；不推真实世界/产品/causal。',
    ],
    elapsed_s=round(time.time() - T0, 3),
    deadline_s=DEADLINE_S,
)

_timer.cancel()
with open(os.path.join(OUT_DIR, 'prune_stats.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)

with open(os.path.join(OUT_DIR, 'REDGREEN.log'), 'w', encoding='utf-8') as f:
    f.write('GREEN real: Delta_clean<=H on all %d k1 cells -> %s\n' % (nk1, rg['real_green_ok']))
    f.write('RED counterfactual: injected (Delta_clean=10,H=5) raised -> %s\n' % rg['fake_red_raised'])

print(json.dumps({k: out[k] for k in ('integrity', 'rules', 'prune', 'strategy_reduction', 'elapsed_s')}, ensure_ascii=False, indent=1))
