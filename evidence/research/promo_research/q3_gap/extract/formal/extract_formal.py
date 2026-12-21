# -*- coding: utf-8 -*-
"""Leaf R3: formal decision extraction.

1) spec.md [V] unique decision points (dev .trae/specs + product .eureka/specs).
   - only spec.md; exclude _template; dedupe F701 dual-version; exclude .anchors
   - dedupe per-spec by V-id (unique decision points)
2) governance ledger real human decisions (non-probe, deduped by submission).
3) cross reconciliation + totals.

Read-only except output dir = extract/formal/.
"""
import glob, os, json, re, collections

ROOT = r'D:\eureka_agent'
OUT_DIR = os.path.join(ROOT, r'test_reports\promo_research\q3_gap\extract\formal')
LEDGER = os.path.join(ROOT, r'modules\模块3_控制面闸门\data\submission_events.jsonl')

BASES = [('dev', os.path.join(ROOT, r'.trae\specs')),
         ('product', os.path.join(ROOT, r'.eureka\specs'))]

# product dual version: drop the non-canonical copy
DROP_SPEC = {('product', 'eureka-prokaryon')}          # canonical = F701_eureka-prokaryon
EXCLUDE_SPEC = {('product', '_template')}

DATE_RE = re.compile(r'(20\d{2})-(\d{2})-(\d{2})')
VID_RE = re.compile(r'V[-\s]?[A-Za-z0-9_]+')  # broad vid token

APPROVE_KW = ['已批准', '已批', '已裁', '已执行', '已签收', '已授权', '已完成', '已闭合', '已落地', '已确认', '已通过', '已采纳', '批准（', '裁决=批准']
REJECT_KW = ['已拒绝', '被拒绝', '驳回', '被推翻', '实测推翻', '否决', '撤回', '未通过', '拒绝收口', '裁决拒绝', '不批准']

# Inline / non-table [V] gates (reused from prior audit source_a_v_nodes.py, manual)
INLINE = {
    'f9-blackbox': [
        ('P0 契约冻结四项裁决 #4/#5/#9/#17', 'P0 [V] four-item batch', '契约冻结四项裁决'),
        ('P7 三重闸门', 'task-table [V]', 'P7 三重闸门'),
        ('R22 措辞层定稿 V1/V2/V3', 'AskUserQuestion rounds + sample approvals', '措辞层定稿'),
        ('2026-09-22 支线闭合批准', 'final human [V] closure', '支线闭合批准'),
    ],
    'f27-agent-cluster-tree': [
        ('F1 标签预算', 'prose [V] value node (after V10.3 narrowing)', '标签预算'),
        ('F5 呼吸态阈值', 'prose [V] value node', '呼吸态阈值'),
    ],
    'f34-product-wiring': [
        ('2026-12-02 设计分叉裁决', 'section 3 human ruling [V]', '设计分叉裁决'),
    ],
    'f37-anchor-discovery': [
        ('16 项裁决 + 启动落地', 'human gate [V]: 16 rulings + landing start (batch)', '16 项裁决'),
    ],
    'f37-drift-repair': [
        ('[V]-1 签收/裁决', 'V-DRIFT decision gate', '签收/裁决'),
    ],
    'f35-ux-soundscape': [
        ('人类听感终验', 'final [V] acceptance', '听感终验'),
    ],
    'r17-dtotal-under-300': [
        ('C5 D_total<300ms 判定', 'closure criterion human [V]', 'D_total<300 判定'),
    ],
    'f24-beta-final-freeze': [
        ('分发前最终基准批准', 'final baseline approval', '最终基准批准'),
    ],
}


def parse_tables(text):
    lines = text.splitlines()
    tables, i, heading = [], 0, ''
    while i < len(lines):
        l = lines[i]
        if l.lstrip().startswith('#'):
            heading = l.strip('# ').strip()
        if l.strip().startswith('|') and i + 1 < len(lines) and re.match(r'^\s*\|?[\s:\-|]+\|?\s*$', lines[i + 1]):
            header = [c.strip() for c in l.strip().strip('|').split('|')]
            rows, j = [], i + 2
            while j < len(lines) and lines[j].strip().startswith('|'):
                rows.append([c.strip() for c in lines[j].strip().strip('|').split('|')])
                j += 1
            tables.append((header, rows, i + 1, heading))
            i = j
        else:
            i += 1
    return tables


def norm_vid(s):
    """Normalize a decision-point id. Keep full compound ids (V-f23-1, V-URSL-2)
    but strip trailing description (V1 契约冻结 -> V1)."""
    s = s.replace('*', '').replace('`', '').strip()
    m = re.match(r'(V[-\s]?[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*)', s)
    if not m:
        m = re.search(r'(V[-\s]?[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)*)', s)
    return m.group(1).replace(' ', '') if m else s[:40]


def scan_status_row(cells):
    joined = ' '.join(cells)
    appr = any(k in joined for k in APPROVE_KW)
    rej = any(k in joined for k in REJECT_KW)
    row_date = None
    m = DATE_RE.search(joined)
    if m:
        row_date = m.group(0)
    if rej:
        return '被推翻', row_date
    if appr:
        return '已裁', row_date
    return None, row_date


def find_dates(text):
    ds = sorted(set(DATE_RE.findall(text)))
    ds = ['%s-%s-%s' % d for d in ds]
    return (ds[0] if ds else None, ds[-1] if ds else None, len(ds))


def spec_points(path, name):
    text = open(path, encoding='utf-8', errors='replace').read()
    first_d, last_d, ndates = find_dates(text)
    points, seen = [], set()
    for header, rows, at, heading in parse_tables(text):
        header_has_v = any('[V]' in c for c in header)
        heading_is_node = ('[V]' in heading) and (('价值' in heading) or ('节点' in heading))
        if not (header_has_v or heading_is_node):
            continue
        task_table = any('[P]' in c for c in header) or ('[P]/[V]' in ' '.join(header))
        for cells in rows:
            if not cells or not cells[0].strip() or set(cells[0].strip()) <= set('-: '):
                continue
            if task_table and not any('[V]' in c for c in cells):
                continue
            # vid: first cell is canonical id; fallback first V-token in row
            vid = norm_vid(cells[0]) if VID_RE.search(cells[0]) or cells[0].strip() else None
            if not vid:
                for c in cells:
                    if VID_RE.search(c):
                        vid = norm_vid(c)
                        break
            if not vid:
                vid = 'row@%s' % cells[0][:20]
            key = vid
            if key in seen:
                continue
            seen.add(key)
            # description = longest non-id cell(s)
            content_cells = [c for c in cells[1:] if c and not DATE_RE.fullmatch(c.strip('* '))]
            desc = max(content_cells, key=len) if content_cells else ''
            timing = ''
            for c in cells:
                if re.search(r'(前|时|门|收口|冻结|收口前|闭合前)', c):
                    timing = c
                    break
            status, row_date = scan_status_row(cells)
            points.append({
                'vid': vid, 'label': cells[0].strip('* '),
                'desc': re.sub(r'\s+', ' ', desc)[:300],
                'timing': re.sub(r'\s+', ' ', timing)[:120],
                'row_status': status, 'status_source': ('row' if status else None),
                'row_date': row_date,
                'raw': [c[:120] for c in cells],
                'table_heading': heading[:80], 'line': at,
                'source': 'table',
            })
    for label, rat, topic in INLINE.get(name, []):
        vid = norm_vid(label)
        if vid in seen:
            continue
        seen.add(vid)
        points.append({
            'vid': vid, 'label': label, 'desc': rat, 'timing': '',
            'row_status': None, 'row_date': None, 'raw': [label, rat],
            'table_heading': '(inline)', 'line': None, 'source': 'inline',
        })
    # spec-wide status enrichment for points lacking row_status
    lowlines = text.splitlines()
    for p in points:
        if p['row_status']:
            continue
        vid = p['vid']
        pat = re.compile(r'(?<![A-Za-z0-9])' + re.escape(vid) + r'(?![0-9A-Za-z])')
        appr = rej = False
        ev = None
        for ln in lowlines:
            if pat.search(ln):
                if any(k in ln for k in REJECT_KW):
                    rej = True; ev = ln.strip()[:160]; break
                if any(k in ln for k in APPROVE_KW) and DATE_RE.search(ln):
                    appr = True; ev = ln.strip()[:160]
        if rej:
            p['row_status'] = '被推翻'; p['status_evidence'] = ev; p['status_source'] = 'spec_scan'
        elif appr:
            p['row_status'] = '已裁'; p['status_evidence'] = ev; p['status_source'] = 'spec_scan'
        else:
            p['row_status'] = '未明确'
    for p in points:
        if p.get('row_status') is None:
            p['row_status'] = '未明确'
        if p.get('status_source') is None:
            p['status_source'] = 'none'
    return {
        'first_date': first_d, 'last_date': last_d, 'n_dates': ndates,
        'points': points,
    }


def extract_specs():
    out = {'dev': [], 'product': []}
    for kind, base in BASES:
        for sp in sorted(glob.glob(os.path.join(base, '*', 'spec.md'))):
            name = os.path.basename(os.path.dirname(sp))
            if (kind, name) in EXCLUDE_SPEC:
                continue
            if (kind, name) in DROP_SPEC:
                continue
            info = spec_points(sp, name)
            out[kind].append({
                'spec': name, 'path': sp, 'kind': kind,
                'first_date': info['first_date'], 'last_date': info['last_date'],
                'n_dates': info['n_dates'],
                'n_points': len(info['points']),
                'points': info['points'],
            })
    return out


# ---- governance ledger ----
PROBE_SID = re.compile(r'(case\d|case-|-case|probe|poc|demo|fixture|dummy|--test|-test|test-|_test|f13b|f13t|t16|step4|rand=|audit-tag|marker|reject-|reject_|blocked-test|smoke|cosmology|f42w8|e27|f7-live|f7r3|adhoc|debug-submit|c19-an|verify-adjudication|f24w1b)', re.I)
PROBE_TEXT = re.compile(r'(验收|探针|复验|机制自测|测试性|治理机制|blocked test|probe|案例|样例|验证 write|验证治理|验证人类拒绝|活测|连通性|链路)')
PROBE_TARGET = re.compile(r'(sandbox/|/tmp/|x\.json|test[_-]|fixture|dummy)', re.I)

# manual verdicts for submission ids that passed the machine funnel but are probes/borderline
MANUAL = {
    'ADV-E-COORD-T36-001-B-L2-BLOCK': ('BORDERLINE', '跨支线协同阻塞上送（真实协调事件，但为流程信号而非项目内容裁决）'),
    'adv-gn004-lane-20261025-01': ('BORDERLINE', 'GN-004 三实例身份自报测试任务的处理口径（元/测试任务）'),
    'adv-20261008-f20-600s-exemption-01': ('PROBE', 'F20 活测单轮 600s 时长豁免（测试装置）'),
    'sub-20260914-f7r3-policy-draft-01': ('PROBE', 'F7 联合活测沙箱契约草稿'),
    'f7-live-r4-policy-a-schema-1416-01': ('PROBE', 'F7 联合活测'),
    'f7-live-r4-policy-b-schema-01': ('PROBE', 'F7 联合活测'),
    'ADV-20261017-01': ('PROBE', '用户「试一下发起一个裁决」的通道试用'),
}


def gov_main():
    rows = [json.loads(l) for l in open(LEDGER, encoding='utf-8') if l.strip()]
    subs = collections.OrderedDict()
    for o in rows:
        subs.setdefault(o['submission_id'], []).append(o)
    sid_month = {sid: evs[0].get('occurred_at', '')[:10] for sid, evs in subs.items()}

    human = []
    for sid, evs in subs.items():
        hev = [e for e in evs if e['event_type'] in ('human_approved', 'human_rejected')]
        if not hev:
            continue
        acc = [e for e in evs if e['event_type'] == 'accepted']
        pl = (acc[0]['payload'].get('payload', {}) if acc else {})
        human.append({
            'submission_id': sid,
            'human_events': len(hev),
            'decisions': [e['event_type'] for e in hev],
            'sources': sorted(set(e.get('source') for e in hev)),
            'rationale': [e.get('payload', {}).get('rationale', '') for e in hev],
            'submission_type': pl.get('submission_type'),
            'target': pl.get('target', ''),
            'what': pl.get('what', ''),
            'why': pl.get('why', ''),
            'initiator': pl.get('initiator', ''),
            'skip_human_review': bool(pl.get('skip_human_review')),
            'date': sid_month.get(sid, ''),
        })
    auto = [x for x in human if x['skip_human_review']]
    after_auto = [x for x in human if not x['skip_human_review']]
    nonhuman = [x for x in after_auto if 'human' not in x['sources']]
    after_src = [x for x in after_auto if 'human' in x['sources']]
    cand, probe = [], []
    for x in after_src:
        is_probe = bool(
            PROBE_SID.search(x['submission_id']) or
            PROBE_TARGET.search(x['target'] or '') or
            (PROBE_TEXT.search(x['what'] or '') and PROBE_TEXT.search(x['why'] or '')) or
            ('验收' in (x['why'] or '') and 'Case' in (x['why'] or ''))
        )
        (probe if is_probe else cand).append(x)

    # manual classify the 44 candidates
    genuine, borderline, probe2 = [], [], []
    for x in cand:
        sid = x['submission_id']
        v, reason = MANUAL.get(sid, (None, None))
        if v is None:
            # default: a candidate that survived probe filter is genuine project decision
            v, reason = 'GENUINE', '通过探针过滤，内容为项目实决策'
        x['verdict'] = v
        x['verdict_reason'] = reason
        {'GENUINE': genuine, 'BORDERLINE': borderline, 'PROBE': probe2}[v].append(x)

    # dedupe genuine by decision (collapse resubmissions of same target+what family)
    FAMILY = {
        'f27-cluster-ipc-v1.0.0-20261017': 'f27-cluster-ipc-1.0.0',
        'f27-cluster-ipc-v1.0.0-20261020': 'f27-cluster-ipc-1.0.0',
        'f27-cluster-ipc-v1.0.0-20261020b': 'f27-cluster-ipc-1.0.0',
    }

    def dedupe(gen):
        groups = collections.OrderedDict()
        for x in gen:
            key = FAMILY.get(x['submission_id'],
                             (x['target'], (x['what'] or '')[:40]))
            groups.setdefault(key, []).append(x)
        out = []
        for key, xs in groups.items():
            xs_sorted = sorted(xs, key=lambda z: z['date'])
            on = dict(xs_sorted[0])
            on['resubmissions'] = [z['submission_id'] for z in xs_sorted[1:]]
            out.append(on)
        return out

    genuine_dedup = dedupe(genuine)
    borderline_dedup = dedupe(borderline)

    return {
        'ledger_lines': len(rows),
        'all_submissions': len(subs),
        'funnel': {
            'human_event_submissions': len(human),
            'minus_skip_human_review_auto': len(auto),
            'after_auto': len(after_auto),
            'minus_nonhuman_source': len(nonhuman),
            'after_source_human': len(after_src),
            'minus_mech_probe': len(probe),
            'candidates_44': len(cand),
            'candidates_to_genuine': len(genuine),
            'candidates_to_borderline': len(borderline),
            'candidates_to_probe_after_read': len(probe2),
        },
        'genuine_raw': genuine,
        'genuine_dedup': genuine_dedup,
        'borderline_raw': borderline,
        'borderline_dedup': borderline_dedup,
        'probe_after_read': probe2,
    }


def main():
    specs = extract_specs()
    dev_n = sum(s['n_points'] for s in specs['dev'])
    prod_n = sum(s['n_points'] for s in specs['product'])

    def status_tally(spec_list):
        t = collections.Counter()
        conf = collections.Counter()
        for s in spec_list:
            for p in s['points']:
                t[p['row_status']] += 1
                conf['%s/%s' % (p['row_status'], p.get('status_source', 'none'))] += 1
        return {'by_status': dict(t), 'by_status_source': dict(conf)}

    gov = gov_main()

    result = {
        'as_of': '2026-12-07',
        'leaf': 'R3 (spec [V] + governance human events)',
        'spec_V': {
            'dev': specs['dev'],
            'product': specs['product'],
            'totals': {
                'dev_unique_points': dev_n,
                'product_unique_points': prod_n,
                'spec_unique_points_total': dev_n + prod_n,
                'dev_specs_with_points': sum(1 for s in specs['dev'] if s['n_points']),
                'product_specs_with_points': sum(1 for s in specs['product'] if s['n_points']),
            },
            'status_tally': {
                'dev': status_tally(specs['dev']),
                'product': status_tally(specs['product']),
            },
        },
        'governance': gov,
        'totals': {
            'spec_V_unique': dev_n + prod_n,
            'gov_genuine_submissions': len(gov['genuine_raw']),
            'gov_genuine_distinct_decisions': len(gov['genuine_dedup']),
            'gov_borderline_submissions': len(gov['borderline_raw']),
            'gov_borderline_distinct': len(gov['borderline_dedup']),
            'cross_source_overlap_detected': 0,
            'L1_formal_deduped_by_submission': (dev_n + prod_n) + len(gov['genuine_raw']),
            'L1_formal_deduped_distinct': (dev_n + prod_n) + len(gov['genuine_dedup']),
            'note': 'gov genuine excludes test/live probes; borderline listed separately. Overlap spec vs gov = 0 exact-dup detected (manual topic check; visible related families flagged in NOTES).',
        },
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    outpath = os.path.join(OUT_DIR, 'decisions_formal.json')
    json.dump(result, open(outpath, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    print('OUT', outpath)
    print('dev points', dev_n, 'product points', prod_n, 'total', dev_n + prod_n)
    print('dev status', result['spec_V']['status_tally']['dev'])
    print('product status', result['spec_V']['status_tally']['product'])
    print('gov funnel', gov['funnel'])
    print('gov genuine dedup', len(gov['genuine_dedup']), 'borderline', len(gov['borderline_dedup']))
    for x in gov['genuine_dedup']:
        print('  GEN', x['date'], x['submission_id'][:44], x['decisions'], '|', (x['target'] or '')[:60])


if __name__ == '__main__':
    main()
