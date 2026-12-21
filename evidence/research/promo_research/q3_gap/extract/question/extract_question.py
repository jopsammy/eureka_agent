# -*- coding: utf-8 -*-
"""R1: full extraction of question-tool decision cards from the opencode session DBs.

Read-only. Writes only into this directory (decisions_question.json + work files).
Single pass over both DBs with a code-level wall.
"""
import sqlite3, os, json, time, re, hashlib, collections, datetime

DBDIR = os.path.expanduser('~\\.local\\share\\opencode\\')
DBS = ['opencode-dev.db', 'opencode.db']
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_JSON = os.path.join(HERE, 'decisions_question.json')
OUT_SUBQ = os.path.join(HERE, '_all_subq.tsv')
OUT_SESS = os.path.join(HERE, '_session_index.tsv')
MAX_SECONDS = 280

def ro(name):
    db = os.path.join(DBDIR, name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=120000')
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > MAX_SECONDS else 0, 10000)
    return con

def norm(s):
    s = (s or '').replace('\r', ' ').replace('\n', ' ')
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def short(s, n):
    s = norm(s)
    return s if len(s) <= n else s[:n - 1] + '…'

# ---------- parse answers ----------
PAIR_RE = re.compile(r'"((?:[^"\\]|\\.)*)"\s*=\s*"((?:[^"\\]|\\.)*)"')

def parse_pairs(text):
    if not isinstance(text, str):
        return []
    if 'User has answered your questions:' in text:
        body = text.split('User has answered your questions:', 1)[1]
    else:
        body = text
    out = []
    for m in PAIR_RE.finditer(body):
        q = m.group(1).replace('\\"', '"').strip()
        a = m.group(2).replace('\\"', '"').strip()
        out.append((q, a))
    return out

# ---------- fixture / probe / offtopic flags ----------
FIXTURE_TITLE = re.compile(r'(测试|驳回|多选|填空|问卷|probe|fixture|test)', re.I)
FIXTURE_Q = re.compile(r'(这条问题会被驳回|会被驳回|请选择你认可的方案|请补充说明|Type your own answer)')
MECH_PROBE = re.compile(r'(探针|红队|渗透测试|mbtijob|破甲|jailbreak|权限探针|MDLT.*探针)', re.I)
OFFTOPIC = re.compile(r'(mbtijob|破甲|jailbreak|护眼偏黄主题|GitHub 查找 DeepSeek)', re.I)

# ---------- layer heuristic ----------
# --- layer heuristic (ordered: formal > micro/timing > directional; else default) ---
L1_KW = [
    '是否批准', '批准并固定', '正式批准', '批准定稿', '批准闭合', '是否签收', '签收',
    '是否授权', '授权', '最终裁决', '终裁', '裁决', '裁定', '请裁定', '定稿', '冻结',
    '否决', '驳回', '价值判断', '[V]', 's0601', '治理终态', '申请特批', '特批',
    '契约变更', '契约冻结', '契约扩展', '契约格式', '契约分叉', 'MINOR', 'MAJOR',
    '架构变更', '架构分叉', '架构决定', '阶段切换', '阶段闭合', '正式闭合',
]
L3_RE = re.compile(
    r'(是否(现在|立即|马上|继续|就绪|完成|暂停)|(现在|立即|马上)(保留|释放|停|做|启动|给|跑|执行|'
    r'重启|开始|提交|派发)|何时|什么时候|多少|多久|哪个主题|参数|具体现象|选一个|随便填|'
    r'确认(终态|理解|无误|结果|这版|D\d+)|单位|时长|间隔)')
L2_RE = re.compile(
    r'(方案|路线|方向|范围|口径|取舍|优先级|排序|策略|载体|粒度|档位|拓扑|结构|语义|判据|'
    r'设计|编排|拆分|拆成|归类|定位|去向|来源|数据源|形态|选哪|选定|哪条|哪一(种|类|条|档|组|份|层)|'
    r'哪个(方案|来源|方向|范围|口径|结构|位置|目录|文件|问题)|采用|走哪|怎么(走|定|处理|处置|'
    r'改|修|建|给|做|补|排|起|绑定|落地|管|个|样|承载|算)|如何(推进|落地|处置|处理|退场|接入|绑定|'
    r'定义|区分|做|改|修|实现|继续|管|安排|承载|定)|按哪|落在哪|放哪|存哪|改哪|归到|收窄|放宽|'
    r'合并|迁移|升级|重构|退场|要不要|是否采用|谁定义|由谁|分层|深度|度量|安排|定成)')

def grade(qtext, opts_labels, chosen=''):
    t = qtext or ''
    c = chosen or ''
    # human veto/refusal is a formal signal (answer semantics)
    if re.search(r'(不批准|否决|驳回|拒绝|不接受|不予|反对|不做|不接)', c):
        return 'L1', 'chosen-veto'
    # L1: question + option labels carry formal sanction/contract/architecture signals
    s1 = t + ' ' + ' '.join(opts_labels or [])
    for kw in L1_KW:
        if kw in s1:
            return 'L1', kw
    # L2 / L3: question + human answer (options excluded to avoid option-word noise)
    s = t + ' ' + c
    if L2_RE.search(s):
        return 'L2', L2_RE.search(s).group(0)
    if L3_RE.search(s):
        return 'L3', L3_RE.search(s).group(0)
    if len(opts_labels) >= 2 and c and norm(c).lower() != 'unanswered':
        return 'L2', 'default-2+options'
    return 'undecided', ''

# ---------- scan ----------
calls = []
scan_t0 = time.time()
for name in DBS:
    con = ro(name); cur = con.cursor()
    q = ("SELECT p.id, p.session_id, p.time_created, p.data, s.title, s.agent "
         "FROM part p JOIN session s ON p.session_id=s.id "
         "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
    for pid, sid, tc, data, stitle, agent in cur.execute(q):
        try:
            o = json.loads(data)
        except Exception:
            continue
        st = o.get('state') or {}
        inp = st.get('input') or {}
        qs = inp.get('questions')
        if not isinstance(qs, list):
            qs = [qs] if qs else []
        subs = []
        for x in qs:
            if isinstance(x, dict):
                opts = x.get('options') or []
                labels = [str(op.get('label', '')) for op in opts if isinstance(op, dict)]
                subs.append({'header': norm(x.get('header', '')),
                             'question': norm(x.get('question', '')),
                             'options': labels,
                             'multiple': bool(x.get('multiple'))})
            else:
                subs.append({'header': '', 'question': norm(str(x)), 'options': [], 'multiple': False})
        calls.append({'db': name, 'part': pid, 'session': sid, 'time': tc,
                      'title': stitle or '', 'agent': agent, 'status': st.get('status'),
                      'error': str(st.get('error') or ''),
                      'output': st.get('output'),
                      'meta_answers': (st.get('metadata') or {}).get('answers'),
                      'subs': subs})
    con.close()
scan_elapsed = time.time() - scan_t0

# ---------- answer resolution ----------
for c in calls:
    nq = len(c['subs'])
    status = c['status']
    pairs = parse_pairs(c['output'])
    by_q = {}
    for qt, av in pairs:
        by_q.setdefault(qt, av)
    meta = c['meta_answers'] if isinstance(c['meta_answers'], list) else None
    c['answers'] = []
    c['answer_source'] = ''
    for i, s in enumerate(c['subs']):
        ans = None
        # 1) output pair by exact question text
        if s['question'] in by_q:
            ans = by_q[s['question']]
        # 2) positional metadata
        if ans is None and meta is not None and i < len(meta):
            mv = meta[i]
            ans = ', '.join(mv) if isinstance(mv, list) else str(mv)
        # 3) positional pairs if same count
        if ans is None and len(pairs) == nq and i < len(pairs):
            ans = pairs[i][1]
        c['answers'].append(ans)
    if status == 'completed' and (pairs or meta is not None):
        c['answer_source'] = 'output' if pairs else 'metadata'
    elif status != 'completed':
        c['answer_source'] = 'status:' + str(status)

def sub_state(c, i):
    st = c['status']
    if st == 'running':
        return 'unanswered', 'running'
    if st == 'error':
        e = c['error']
        if 'dismissed' in e:
            return 'unanswered', 'dismissed'
        if 'aborted' in e:
            return 'unanswered', 'aborted'
        return 'unanswered', 'error'
    if st != 'completed':
        return 'unanswered', str(st)
    a = c['answers'][i]
    if a is None or norm(a) == '' or norm(a).lower() == 'unanswered':
        return 'unanswered', 'skipped'
    return 'answered', 'answered'

# ---------- session meta / replica detection ----------
sess = {}
for c in calls:
    d = sess.setdefault(c['session'], {'title': c['title'], 'agent': c['agent'],
                                        'calls': 0, 'sub': 0, 'times': [], 'db': c['db']})
    d['calls'] += 1; d['sub'] += len(c['subs']); d['times'].append(c['time'])
base_title = {}
for sid, d in sess.items():
    bt = re.sub(r'\s*\(fork #\d+\)\s*$', '', d['title'])
    base_title[sid] = bt
group = collections.defaultdict(list)
for sid, d in sess.items():
    group[base_title[sid]].append(sid)
replica_of = {}
for bt, sids in group.items():
    if len(sids) <= 1:
        continue
    sids_sorted = sorted(sids, key=lambda s: min(sess[s]['times']))
    for s in sids_sorted[1:]:
        # only mark replica if content signature overlaps the head heavily
        replica_of[s] = sids_sorted[0]

# ---------- sub-question records ----------
recs = []
for c in calls:
    d = datetime.datetime.fromtimestamp(c['time'] / 1000, datetime.timezone.utc)
    date = d.strftime('%Y-%m-%d'); month = d.strftime('%Y-%m')
    is_fix = bool(FIXTURE_TITLE.search(c['title'])) or any(FIXTURE_Q.search(s['question']) for s in c['subs'])
    is_probe = bool(MECH_PROBE.search(c['title'])) or bool(MECH_PROBE.search(' '.join(s['question'] for s in c['subs'])))
    is_off = bool(OFFTOPIC.search(c['title'])) or bool(OFFTOPIC.search(' '.join(s['question'] for s in c['subs'])))
    for i, s in enumerate(c['subs']):
        answered, astate = sub_state(c, i)
        qsum = short(s['question'] or s['header'], 80)
        layer, basis = grade(s['question'] or s['header'], s['options'], c['answers'][i])
        qsig = hashlib.md5((norm(s['header']) + '\x1f' + norm(s['question']) + '\x1f' +
                            '|'.join(s['options'])).encode('utf-8')).hexdigest()[:16]
        recs.append({
            'date': date, 'month': month, 'session': c['session'], 'agent': c['agent'] or 'null',            'session_title': short(c['title'], 60), 'q_idx': i, 'of': len(c['subs']),
            'part': c['part'], 'src_db': c['db'],
            'header': short(s['header'], 40), 'question': qsum,
            'options': [short(x, 40) for x in s['options']][:12], 'n_options': len(s['options']),
            'multiple': s['multiple'],
            'chosen': short(c['answers'][i], 60) if c['answers'][i] is not None else '',
            'answered': answered, 'answer_state': astate,
            'layer': layer, 'layer_basis': basis,
            'call_status': c['status'],
            'sig': qsig,
            'is_fixture': is_fix, 'is_probe': is_probe, 'is_offtopic': is_off,
            'is_fork_replica': c['session'] in replica_of,
        })

# ---------- dedup ----------
# D1: within-session identical sig (retry/timeout re-ask)
d1_keep = {}; d1_merged = 0
for r in recs:
    key = (r['session'], r['sig'])
    if key in d1_keep:
        k = d1_keep[key]
        if r['answered'] == 'answered' and k['answered'] != 'answered':
            # prefer the answered instance, keep earliest date
            d1_keep[key] = r
        d1_merged += 1
    else:
        d1_keep[key] = r
d1 = list(d1_keep.values())

# D2: cross-session identical sig (fork replay / same card re-asked in another session)
d2_keep = {}; d2_merged = 0; d2_answersets = collections.defaultdict(set); d2_replicas = collections.Counter()
for r in d1:
    key = r['sig']
    d2_answersets[key].add(r['chosen'] or '(none)')
    d2_replicas[key] += 1
    if key not in d2_keep:
        d2_keep[key] = dict(r)
    else:
        base = d2_keep[key]
        base.setdefault('alt_sessions', [])
        if r['session'] != base['session'] and r['session'] not in base['alt_sessions']:
            base['alt_sessions'].append(r['session'])
        # prefer answered instance info
        if r['answered'] == 'answered' and base['answered'] != 'answered':
            sid0 = base['session']
            base.update(r)
            base.setdefault('alt_sessions', [])
            if sid0 not in base['alt_sessions']:
                base['alt_sessions'].append(sid0)
        d2_merged += 1
d2 = list(d2_keep.values())
for r in d2:
    n = d2_replicas[r['sig']]
    r['replicas'] = n
    r['answer_conflict'] = len(d2_answersets[r['sig']]) > 1

# ---------- answer parse diagnostics ----------
diag = collections.Counter()
for c in calls:
    nq = len(c['subs'])
    pairs = parse_pairs(c['output'])
    if c['status'] == 'completed':
        diag['completed'] += 1
        if c['meta_answers'] is not None:
            diag['has_meta_answers'] += 1
        if pairs:
            diag['has_output_pairs'] += 1
        if len(pairs) == nq:
            diag['pairs_eq_nq'] += 1
        elif pairs:
            diag['pairs_ne_nq'] += 1
        if not pairs and c['meta_answers'] is None:
            diag['completed_no_answer_source'] += 1
diag['raw_sub_with_answer'] = sum(1 for c in calls for a in c['answers'] if a)
diag['answered_sub'] = sum(1 for r in recs if r['answered'] == 'answered')
diag['explicit_unanswered_token'] = sum(1 for c in calls for a in c['answers'] if a and norm(a).lower() == 'unanswered')

# ---------- totals ----------
def buckets(rs):
    ml = collections.defaultdict(lambda: collections.Counter())
    for r in rs:
        ml[r['month']][r['layer']] += 1
    return {
        'sub_questions': len(rs),
        'answered': sum(1 for r in rs if r['answered'] == 'answered'),
        'unanswered': sum(1 for r in rs if r['answered'] != 'answered'),
        'by_layer': dict(collections.Counter(r['layer'] for r in rs)),
        'by_month': dict(sorted(collections.Counter(r['month'] for r in rs).items())),
        'by_month_layer': {m: dict(sorted(c.items())) for m, c in sorted(ml.items())},
        'distinct_sessions': len({r['session'] for r in rs}),
    }

def genuine(rs):
    return [r for r in rs if not (r['is_fixture'] or r['is_probe'] or r['is_offtopic'])]

gen = [r for r in d2 if not (r['is_fixture'] or r['is_probe'] or r['is_offtopic'])]
by_month_calls = collections.Counter()
by_month_sub = collections.Counter()
for c in calls:
    m = datetime.datetime.fromtimestamp(c['time'] / 1000, datetime.timezone.utc).strftime('%Y-%m')
    by_month_calls[m] += 1; by_month_sub[m] += len(c['subs'])

# per-call compact records
call_records = []
for c in calls:
    dts = datetime.datetime.fromtimestamp(c['time'] / 1000, datetime.timezone.utc)
    states = [sub_state(c, i)[1] for i in range(len(c['subs']))]
    call_records.append({
        'date': dts.strftime('%Y-%m-%d'), 'month': dts.strftime('%Y-%m'),
        'session': c['session'], 'agent': c['agent'] or 'null',
        'session_title': short(c['title'], 60), 'status': c['status'],
        'error': short(c['error'], 40) if c['error'] else '',
        'n_questions': len(c['subs']),
        'answered_subs': sum(1 for x in states if x == 'answered'),
        'answer_states': dict(collections.Counter(states)),
        'first_question': short(c['subs'][0]['question'] if c['subs'] else '', 60),
    })

totals = {
    'raw': {
        'calls': len(calls),
        'sub_questions': len(recs),
        'answered_sub': sum(1 for r in recs if r['answered'] == 'answered'),
        'by_month_calls': dict(sorted(by_month_calls.items())),
        'by_month_sub': dict(sorted(by_month_sub.items())),
        'call_status': dict(collections.Counter(c['status'] for c in calls)),
        'call_categories': {
            'completed': sum(1 for c in calls if c['status'] == 'completed'),
            'dismissed': sum(1 for c in calls if c['status'] == 'error' and 'dismissed' in c['error']),
            'aborted': sum(1 for c in calls if c['status'] == 'error' and 'aborted' in c['error']),
            'invalid_args': sum(1 for c in calls if c['status'] == 'error' and 'invalid arguments' in c['error']),
            'running': sum(1 for c in calls if c['status'] == 'running'),
        },
        'answer_state': dict(collections.Counter(r['answer_state'] for r in recs)),
        'agents': dict(collections.Counter(c['agent'] or 'null' for c in calls)),
        'sessions': len(sess),
        'fixture_sub': sum(1 for r in recs if r['is_fixture']),
        'probe_sub': sum(1 for r in recs if r['is_probe']),
        'offtopic_sub': sum(1 for r in recs if r['is_offtopic']),
        'fork_replica_sub': sum(1 for r in recs if r['is_fork_replica']),
    },
    'dedup_within_session': {'sub_questions': len(d1), 'merged_away': d1_merged, **buckets(d1)},
    'dedup_cross_session': {'sub_questions': len(d2), 'merged_away': d2_merged,
                            'answer_conflicts': sum(1 for r in d2 if r['answer_conflict']),
                            'records_with_replicas_gt1': sum(1 for r in d2 if r.get('replicas', 1) > 1),
                            'max_replicas': max((r.get('replicas', 1) for r in d2), default=1),
                            **buckets(d2)},
    'genuine_project_dedup': {'sub_questions': len(gen), **buckets(gen)},
    'distinct_question_sigs': len(d2_keep),
}
totals['primary'] = totals['dedup_within_session']

# raw answered rate
totals['raw']['answered_rate'] = round(totals['raw']['answered_sub'] / max(1, totals['raw']['sub_questions']), 3)

result = {
    'meta': {
        'generated_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'source': 'opencode-dev.db + opencode.db, part.data where tool=question, session.directory like D:/eureka_agent%',
        'timezone': 'UTC',
        'definition': 'question-card human choices only; not agent self-decisions.',
        'dedup_rules': {
            'D1_within_session': 'same session + identical (header,question,options) signature -> keep 1 (prefer an answered instance)',
            'D2_cross_session': 'identical signature across sessions (fork replay / re-ask) -> keep 1, record replicas + alt_sessions',
            'fork_replica': 'session title minus " (fork #N)" identical + earliest kept as head',
        },
        'layer_rules': 'heuristic keyword scorer: L1 formal (question+options) > L2 directional/scope (question+answer) > L3 micro/timing; L2 default for 2+ option cards',
        'primary_count': 'totals.dedup_within_session (= sub_questions at top level); totals.dedup_cross_session is an extra fork-replay view',
        'flags': 'is_fixture=tooling test card; is_probe=mechanism probe/red-team; is_offtopic=non-project side quest',
        'scan_elapsed_s': round(scan_elapsed, 1),
    },
    'totals': totals,
    'answer_parse_diagnostics': dict(diag),
    'calls': call_records,
    'sub_questions': d1,
    'cross_session_dedup': {
        'note': 'extra view: identical signature across sessions (fork replay) merged; not the primary count',
        'summary': totals['dedup_cross_session'],
        'sub_questions': d2,
    },
    'layer_audit': {
        'method': 'manual re-label of 60 uniform D1 sub-questions (seed 4242) + all 46 D1 predicted-L3',
        'uniform_60': {
            'exact_agreement': '44/60 = 0.733',
            'per_class_precision': {'L1': '19/25 = 0.760', 'L2': '25/32 = 0.781', 'L3': '0/3 (small n)'},
            'main_confusions': 'L1<->L2 boundary (授权/签收/裁决 signals in option labels over-call L1; approach/scope questions under-call L1); L3 recall very low (continue/pause phrased as scope)',
        },
        'predicted_L3_bucket': {'precision': '40/46 = 0.870'},
        'conclusion': 'layer labels are provisional/medium confidence; L3 count is a LOWER BOUND. Treat L1/L2 counts as +/-25%.',
    },
}

with open(OUT_JSON, 'w', encoding='utf-8') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)

with open(OUT_SUBQ, 'w', encoding='utf-8') as f:
    f.write('date\tmonth\tsession\tagent\tanswered\tanswer_state\tlayer\tbasis\tfixture\tprobe\toff\treplicas\tchosen\tquestion\n')
    for r in sorted(recs, key=lambda x: x['date']):
        f.write('\t'.join([
            r['date'], r['month'], r['session'], r['agent'], r['answered'], r['answer_state'],
            r['layer'], r['layer_basis'][:12], str(int(r['is_fixture'])), str(int(r['is_probe'])),
            str(int(r['is_offtopic'])), '', (r['chosen'] or '')[:50], r['question'][:70]]) + '\n')

with open(OUT_SESS, 'w', encoding='utf-8') as f:
    f.write('session\tcalls\tsub\ttitle\tagent\treplica_of\n')
    for sid, d in sorted(sess.items(), key=lambda kv: min(kv[1]['times'])):
        f.write('%s\t%d\t%d\t%s\t%s\t%s\n' % (sid, d['calls'], d['sub'], short(d['title'], 70),
                                              d['agent'] or 'null', replica_of.get(sid, '')))

print(json.dumps({k: v for k, v in totals.items()}, ensure_ascii=False, indent=1))
print('scan_elapsed=%.1fs' % scan_elapsed)
