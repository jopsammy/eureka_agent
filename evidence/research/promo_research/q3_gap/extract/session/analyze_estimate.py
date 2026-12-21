# -*- coding: utf-8 -*-
"""R2 analysis: apply deep-read labels, estimate L2/L3 totals with 95% intervals.

Labels (per candidate sample ridx):
  L2 = directional decision (instruction / redirect / reject / scope / approval-with-direction / authorize)
  L3 = micro decision (short confirm / single choice / short question / small operational ask)
  P  = probe / mechanical-test artifact (excluded)
  ND = genuine but non-decision (greeting / social / pure meta)
  U  = undecided

Extrapolation: per-month candidate pool x observed (L2|C)/(L3|C), Beta-Jeffreys 95% interval,
finite-population correction. Probe-pool false-negative handled as sensitivity.
"""
import json, os, math, random, hashlib
from collections import defaultdict

OUTDIR = r'D:\eureka_agent\test_reports\promo_research\q3_gap\extract\session'
data = json.load(open(os.path.join(OUTDIR, '_work_all.json'), encoding='utf-8'))
records = data['records']

# ---- deep-read labels -----------------------------------------------------
labels = {}
def setrange(a, b, lab):
    for i in range(a, b + 1):
        labels[i] = lab

# Aug 0-79: all mechanical S3a/S3b cases & probes
setrange(0, 79, 'P')

# Sep 80-159
sept = {
    81:'L3', 82:'L3', 98:'L3', 133:'L3', 156:'L3',
}
for i in range(80, 160):
    labels[i] = sept.get(i, 'P')

# Oct 160-239
oct_l2 = {160,164,165,168,170,171,172,175,176,178,181,182,183,185,187,189,190,192,
          194,195,198,199,201,203,206,208,209,210,212,213,215,217,219,221,226,227,
          229,233,234,237}
oct_l3 = {161,173,174,193,202,205,216,222,225}
oct_nd = {167,200,214}
for i in range(160, 240):
    labels[i] = 'L2' if i in oct_l2 else 'L3' if i in oct_l3 else 'ND' if i in oct_nd else 'P'

# Nov 240-319
nov_l3 = {244,248,253,258,277,296,303,304,305,306,311,314}
nov_p = {246,259,262,273}
for i in range(240, 320):
    labels[i] = 'P' if i in nov_p else 'L3' if i in nov_l3 else 'L2'

# Dec 320-399
dec_l3 = {321,332,334,336,340,345,346,350,355,357,359,361,362,365,368,370,377,
          390,395,397,399}
for i in range(320, 400):
    labels[i] = 'L3' if i in dec_l3 else 'L2'

# ---- join sample records by ridx -----------------------------------------
ids = json.load(open(os.path.join(OUTDIR, '_review_ids.json'), encoding='utf-8'))
cand_recs = []
rec_by_id = {r['id']: r for r in records}
for ridx, mid in enumerate(ids['candidate_ridx']):
    r = rec_by_id[mid]
    cand_recs.append({'ridx': ridx, 'id': mid, 'month': r['month'], 'date': r['date'],
                      'agent': r['agent'], 'cls_auto': r['cls_auto'],
                      'probe_tag': r['probe_tag'], 'text80': r['text80'],
                      'judge': labels[ridx]})

# sanity: every ridx labelled
assert len(labels) == 400 and all(i in labels for i in range(400))

# ---- per-month candidate pools (from full data) --------------------------
CAND = ('human_L2', 'human_L3', 'human_other')
pool = defaultdict(int)
nonprobe_recs = defaultdict(list)
for r in records:
    if r['cls_auto'] in CAND:
        pool[r['month']] += 1
        nonprobe_recs[r['month']].append(r)

months = ['2026-08', '2026-09', '2026-10', '2026-11', '2026-12']

# observed sample counts per month
obs = {m: {'n': 0, 'L2': 0, 'L3': 0, 'P': 0, 'ND': 0, 'U': 0} for m in months}
for s in cand_recs:
    m = s['month']
    obs[m]['n'] += 1
    obs[m][s['judge']] += 1

# ---- extrapolation per month (point) -------------------------------------
def wilson_ci(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    den = 1 + z*z/n
    c = (p + z*z/(2*n)) / den
    half = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / den
    return (max(0.0, c - half), min(1.0, c + half))

# ---- dedupe rate on non-probe population (sha1 within same month) --------
dup_total = 0
uniq_total = 0
dup_by_month = {}
for m in months:
    seen = {}
    dup = 0
    for r in nonprobe_recs[m]:
        h = r['sha1']
        if h in seen:
            dup += 1
        else:
            seen[h] = 1
    dup_by_month[m] = {'dup': dup, 'total': len(nonprobe_recs[m]),
                       'dup_rate': round(dup / len(nonprobe_recs[m]), 4) if nonprobe_recs[m] else 0}
    dup_total += dup
    uniq_total += len(nonprobe_recs[m]) - dup
nonprobe_total = sum(pool.values())
dup_rate = dup_total / nonprobe_total if nonprobe_total else 0

# ---- Monte Carlo (Beta-Jeffreys per month, FPC) --------------------------
rng = random.Random(20261207)
NMC = 20000
def beta_sample(r, n):
    # r successes, n trials, Jeffreys prior Beta(r+0.5, n-r+0.5)
    a, b = r + 0.5, n - r + 0.5
    # use random.gammavariate
    x = rng.gammavariate(a, 1.0)
    y = rng.gammavariate(b, 1.0)
    return x / (x + y)

ext = {}
for m in months:
    n = obs[m]['n']
    N = pool[m]
    rows = {}
    for lab in ('L2', 'L3'):
        k = obs[m][lab]
        p = k / n if n else 0.0
        fpc = math.sqrt((N - n) / (N - 1)) if N > 1 and n < N else 1.0
        lo, hi = wilson_ci(k, n)
        # widen Wilson to include FPC (approx: shrink half-width by fpc)
        pmid = p
        hw = (hi - lo) / 2 * fpc
        rows[lab] = {'k': k, 'n': n, 'p': round(p, 4),
                     'point': round(N * p, 1),
                     'wilson_ci_p': [round(lo, 4), round(hi, 4)],
                     'fpc': round(fpc, 4),
                     'ci_extrap': [round(max(0.0, N*pmid - 1.96*N*math.sqrt(p*(1-p)/n)*fpc), 1) if n else 0.0,
                                   round(N*pmid + 1.96*N*math.sqrt(p*(1-p)/n)*fpc, 1) if n else 0.0]}
    rows['real'] = {'k': obs[m]['L2'] + obs[m]['L3'], 'n': n,
                    'p': round((obs[m]['L2'] + obs[m]['L3']) / n, 4) if n else 0.0,
                    'P_share': round(obs[m]['P'] / n, 4) if n else 0.0,
                    'ND_share': round(obs[m]['ND'] / n, 4) if n else 0.0}
    rows['pool'] = N
    ext[m] = rows

# Monte Carlo totals (candidate pool)
mcL2, mcL3, mcReal = [], [], []
for _ in range(NMC):
    tL2 = tL3 = 0.0
    for m in months:
        n = obs[m]['n']; N = pool[m]
        fpc = math.sqrt((N - n) / (N - 1)) if N > 1 and n < N else 1.0
        p2 = beta_sample(obs[m]['L2'], n)
        p3 = beta_sample(obs[m]['L3'], n)
        # shrink deviation from point by fpc (approx): pull toward point
        base2 = obs[m]['L2'] / n; base3 = obs[m]['L3'] / n
        p2 = base2 + (p2 - base2) * fpc
        p3 = base3 + (p3 - base3) * fpc
        tL2 += N * p2; tL3 += N * p3
    mcL2.append(tL2); mcL3.append(tL3); mcReal.append(tL2 + tL3)

def pct(a, q):
    a = sorted(a); i = int(q * (len(a) - 1)); return a[i]

summary = {
    'candidate_pool_total': nonprobe_total,
    'dup_rate_exact_text_within_month': round(dup_rate, 4),
    'dup_by_month': dup_by_month,
    'by_month': {m: {
        'pool': pool[m],
        'sample_n': obs[m]['n'],
        'L2': obs[m]['L2'], 'L3': obs[m]['L3'], 'P': obs[m]['P'],
        'ND': obs[m]['ND'], 'U': obs[m]['U'],
        'real_share': round((obs[m]['L2'] + obs[m]['L3']) / obs[m]['n'], 4) if obs[m]['n'] else 0,
        'L2_share_of_real': round(obs[m]['L2'] / (obs[m]['L2'] + obs[m]['L3']), 4) if (obs[m]['L2'] + obs[m]['L3']) else 0,
    } for m in months},
    'extrapolated_point': {m: {
        'real': round(pool[m] * (obs[m]['L2'] + obs[m]['L3']) / obs[m]['n'], 1) if obs[m]['n'] else 0,
        'L2': round(pool[m] * obs[m]['L2'] / obs[m]['n'], 1) if obs[m]['n'] else 0,
        'L3': round(pool[m] * obs[m]['L3'] / obs[m]['n'], 1) if obs[m]['n'] else 0,
    } for m in months},
    'totals': {
        'L2_point': round(sum(mcL2) / NMC, 1),
        'L2_ci95': [round(pct(mcL2, 0.025), 1), round(pct(mcL2, 0.975), 1)],
        'L3_point': round(sum(mcL3) / NMC, 1),
        'L3_ci95': [round(pct(mcL3, 0.025), 1), round(pct(mcL3, 0.975), 1)],
        'real_point': round(sum(mcReal) / NMC, 1),
        'real_ci95': [round(pct(mcReal, 0.025), 1), round(pct(mcReal, 0.975), 1)],
    },
}
# deterministic point (sum of per-month point) for cross-check
det_real = sum((pool[m] * (obs[m]['L2'] + obs[m]['L3']) / obs[m]['n']) if obs[m]['n'] else 0 for m in months)
det_L2 = sum((pool[m] * obs[m]['L2'] / obs[m]['n']) if obs[m]['n'] else 0 for m in months)
det_L3 = sum((pool[m] * obs[m]['L3'] / obs[m]['n']) if obs[m]['n'] else 0 for m in months)
summary['deterministic_point'] = {'real': round(det_real, 1), 'L2': round(det_L2, 1), 'L3': round(det_L3, 1)}
summary['deduped_estimate'] = {
    'note': 'apply exact-text-within-month dedupe rate to deterministic real/L2/L3',
    'real': round(det_real * (1 - dup_rate), 1),
    'L2': round(det_L2 * (1 - dup_rate), 1),
    'L3': round(det_L3 * (1 - dup_rate), 1),
}
# probe FN sensitivity (Beta(0.5,80.5))
fn_mean = 0.5 / 81.0
probe_pool_total = sum(1 for r in records if r['cls_auto'] == 'probe')
l2_share = det_L2 / det_real if det_real else 0.8
summary['probe_fn_sensitivity'] = {
    'probe_audit_n': 80, 'probe_audit_fn': 0,
    'fn_mean_jeffreys': round(fn_mean, 4),
    'probe_pool_total': probe_pool_total,
    'extra_real_mean': round(probe_pool_total * fn_mean, 1),
    'extra_L2_mean': round(probe_pool_total * fn_mean * l2_share, 1),
    'extra_L3_mean': round(probe_pool_total * fn_mean * (1 - l2_share), 1),
    'fn_upper_rule_of_three': round(3 / 80, 4),
}

out = {
    'generated_at': data['generated_at'],
    'scope': 'Q3 R2: conversation user-message directional/micro decisions (eureka project, top-level human sessions)',
    'filter': data['filter'],
    'method': {
        'source_dbs': ['opencode-dev.db', 'opencode.db (mode=ro, deadline, no full dump)'],
        'project_filter': "session.directory/path LIKE 'D:/eureka_agent%'",
        'top_level_only': 'parent_id IS NULL',
        'human_agents': sorted(['eureka','build','Lelouch','Lelouch-discuss','Lelouchomp','Lelouchomp2','Lelouchomp2-s','lelouch-a','schneizel-b','Entelechy','LelouchTest']),
        'dedupe_messages': 'by message id across two DBs',
        'full_classification': 'regex rules: probe (mechanical injection/tool receipt/filler/codeword/echo/governance receipt/rolewalk), then L2/L3 hints',
        'sampling': 'month-stratified from non-probe candidate pool; 80/month (seed=20261207); probe audit 20/month (0 in Dec)',
        'extrapolation': 'per-month pool * observed share; Beta-Jeffreys 95% interval; finite-population correction',
        'dedupe': 'exact text sha1 within same month counted once (approximates multi-round repeats); same-session short continuations noted separately',
        'judgment_standard': {
            'L2': 'instruction/redirect/reject/scope/priority/authorization/approval-with-direction',
            'L3': 'short confirmation/single choice/short question/small operational ask',
            'P': 'mechanical-test artifact or system injection (excluded)',
            'ND': 'genuine but non-decision (greeting/social/meta)',
        },
    },
    'candidate_classification_counts': {
        'by_month': {m: {c: sum(1 for r in records if r['month'] == m and r['cls_auto'] == c)
                         for c in ('human_L2', 'human_L3', 'human_other', 'probe', 'empty')}
                     for m in months},
        'totals': {c: sum(1 for r in records if r['cls_auto'] == c)
                   for c in ('human_L2', 'human_L3', 'human_other', 'probe', 'empty')},
    },
    'deep_read_labels_legend': {'L2': 'directional', 'L3': 'micro', 'P': 'probe(excluded)', 'ND': 'genuine non-decision', 'U': 'undecided'},
    'sample_judgments': [{
        'ridx': s['ridx'], 'month': s['month'], 'date': s['date'], 'agent': s['agent'],
        'auto_cls': s['cls_auto'], 'judge': s['judge'], 'text80': s['text80'],
    } for s in cand_recs],
    'estimates': summary,
    'residual_uncertainty': [
        'Aug candidate sample 80/80 probe -> real ~0; 95% upper via rule-of-three ~5 (Aug pool 139).',
        'Sep candidate sample 75/80 probe -> real ~6%; Sep is mostly f13 mechanical tests.',
        'Oct-Nov-Dec dominate real decisions; estimates sensitive to Oct (largest uncertainty).',
        'Probe-pool false negatives: 80/80 audit clear probes; FN upper (rule of three) 3.75% -> probe-FN sensitivity adds ~+? to totals.',
        'Exact-text dedupe only; semantic near-duplicates (same decision rephrased across rounds) may remain, so deduped estimate is a mild upper bound.',
        'Null-agent top-level sessions (300 user msgs) excluded from main count (secondary).',
        'Encoded/garbled messages (????) treated as probe/non-decision.',
        'L2/L3 boundary for short operational asks (e.g., restart dev) is judgment-dependent; treated as L3.',
    ],
}

with open(os.path.join(OUTDIR, 'session_decisions_raw.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=1)

print(json.dumps(summary, ensure_ascii=False, indent=2))
print('rows', len(records), 'candidate_pool', nonprobe_total)
