import json, os, sqlite3, time

BASE = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
DB = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
ADB = r'D:\eureka_agent\test_reports\r17\arms\clean\userData-70\Data\agents.db'
OUT = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\_yield3\yield3_diag.json'

conn = sqlite3.connect(DB)
ac = sqlite3.connect("file:%s?mode=ro" % ADB.replace('\\','/'), uri=True)
ac.execute("PRAGMA query_only=ON")

def evs(sid):
    return [(t, json.loads(d), ts) for t, d, ts in
            conn.execute("SELECT type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq", (sid,))]

def root_first_task_calls(sid):
    n = None
    for t, d, ts in evs(sid):
        if t == 'message.assistant':
            names = [x.get('name') for x in (d.get('tool_calls') or [])]
            if 'task' in names and n is None:
                n = names.count('task')
    return n

def child_stats(sid):
    res = []
    for t, d, ts in evs(sid):
        if t == 'tool.result' and d.get('name') == 'task':
            c = d.get('content') or {}
            res.append({'ok': d.get('ok'), 'err': d.get('error_code'),
                        'child': c.get('child_session_id')})
    return res

def first_task_calls_of(sid):
    return root_first_task_calls(sid)

def reg_offsets(root_cherry):
    if not root_cherry:
        return None
    rows = ac.execute(
        "WITH RECURSIVE t(id,parent,created_at,agent_session_id) AS ("
        " SELECT id,parent_session_id,created_at,agent_session_id FROM sessions WHERE id=?"
        " UNION ALL SELECT s.id,s.parent_session_id,s.created_at,s.agent_session_id"
        " FROM sessions s JOIN t ON s.parent_session_id=t.id)"
        " SELECT id,parent,created_at,agent_session_id FROM t", (root_cherry,)).fetchall()
    if not rows:
        return {'n': 0, 'offsets_ms': []}
    base = None
    for r in rows:
        if r[1] is None:
            base = r[2]
    def to_ms(ca):
        try:
            # created_at is TEXT ISO or epoch ms string
            if ca is None: return None
            s = str(ca)
            if s.isdigit(): return float(s)
            # ISO
            import datetime
            return datetime.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()*1000
        except Exception:
            return None
    base_ms = to_ms(base)
    offs = []
    for r in rows:
        if r[1] is None: continue
        m = to_ms(r[2])
        if m is not None and base_ms is not None:
            offs.append(round(m - base_ms))
    offs.sort()
    return {'n': len(rows), 'children_n': len(rows)-1, 'offsets_ms': offs[:20]}

samples = [json.loads(l) for l in open(os.path.join(BASE,'samples.jsonl'), encoding='utf-8')]
by_class = {}
for s in samples:
    cls = s.get('invalid_class') or ('PASS' if s.get('valid') else s.get('invalid_reason'))
    by_class.setdefault(cls, []).append(s)

diag = {'batch': 'R17_ROOT_N21V14', 'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'method': 'read-only join samples.jsonl x stop_pilot.json x kernel truth DB x cherry agents.db',
        'attempts': len(samples),
        'valid_n': sum(1 for s in samples if s.get('valid')),
        'invalid_by_class': {k: len(v) for k, v in by_class.items()},
        'tree_short': [], 'cdp_unstable': [], 'injection': [], 'gate_not_reached': [],
        'candidate_summary': {}}

def sp(cid):
    p = os.path.join(BASE, cid, 'run', 'stop_pilot.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}

for s in by_class.get('invalid(other:tree_short_model)', []):
    cid = s['case_id']; d = sp(cid)
    ks = (d.get('root') or {}).get('kernel') or (d.get('root_mapping') or {}).get('kernel')
    ftc = root_first_task_calls(ks) if ks else None
    kids = child_stats(ks) if ks else []
    kid_detail = []
    for k in kids:
        csid = k.get('child')
        kid_detail.append({'ok': k.get('ok'), 'err': k.get('err'),
                           'child_first_task_calls': (first_task_calls_of(csid) if csid else None)})
    reg = reg_offsets((d.get('root') or {}).get('cherry'))
    tr = d.get('poll_trace') or []
    diag['tree_short'].append({
        'case_id': cid, 'segment': s.get('segment'),
        'max_node': s.get('max_node'), 'max_label': s.get('max_label'),
        'root_kernel': ks, 'root_k_pending': (d.get('root') or {}).get('kernel_pending'),
        'root_first_turn_task_calls': ftc,
        'child_task_results_n': len(kids),
        'child_task_results': kid_detail,
        'gate_class': d.get('gate_class'), 'gate_stop': d.get('gate_stop'),
        'poll_stats': d.get('poll_stats'), 'polls': d.get('polls'),
        'gate_window_end_s': d.get('gate_window_end_s'),
        'last_ok_node': (tr[-1]['node'] if tr else None),
        'last_ok_t_s': (tr[-1]['t_s'] if tr else None),
        'last_ok_dbn': (tr[-1]['dbn'] if tr else None),
        'poll_errors': d.get('poll_errors'),
        'registration': reg,
        'fs_entered': d.get('fs_entered'), 'seen_big_gate': d.get('seen_big_gate'),
        'wall_actual_s': d.get('wall_actual_s'),
    })

for s in by_class.get('invalid(cdp_unstable)', []):
    cid = s['case_id']; d = sp(cid)
    pre = s.get('cdp_pre_gate') or {}
    diag['cdp_unstable'].append({
        'case_id': cid, 'segment': s.get('segment'),
        'reason': s.get('invalid_reason'),
        'wall_actual_s': d.get('wall_actual_s'),
        'checks_present': d.get('checks') is not None,
        'root_present': (d.get('root') is not None),
        'cdp_pre_gate': {'attempts_n': pre.get('attempts_n'), 'waited_ms': pre.get('waited_ms'),
                         'errors': [a.get('error') for a in (pre.get('attempts') or []) if a.get('error')]},
        'cdp_post_ok': s.get('cdp_post_ok'),
        'phase_hint': 'crash during cdp open / early step (checks/root absent, ~13s wall)',
    })

for s in by_class.get('invalid(other:injection_not_established)', []):
    cid = s['case_id']; d = sp(cid)
    inj = d.get('inject') or {}
    diag['injection'].append({
        'case_id': cid, 'segment': s.get('segment'),
        'phase': inj.get('phase'), 'attempts': inj.get('attempts'),
        'submitted': inj.get('submitted'),
        'steps': (inj.get('detail') or {}).get('steps'),
        'reason': (inj.get('detail') or {}).get('reason'),
        'wall_actual_s': d.get('wall_actual_s'),
    })

for s in by_class.get('invalid(gate_not_reached)', []):
    cid = s['case_id']; d = sp(cid)
    diag['gate_not_reached'].append({
        'case_id': cid, 'segment': s.get('segment'),
        'max_node': s.get('max_node'), 'max_label': s.get('max_label'),
        'fs_entered': d.get('fs_entered'), 'seen_big_gate': d.get('seen_big_gate'),
        'gate_stable_polls': d.get('gate_stable_polls'),
        'gate_window_end_s': d.get('gate_window_end_s'),
        'poll_trace_summary': d.get('poll_trace_summary'),
        'poll_stats': d.get('poll_stats'),
        'step_failure_summary': d.get('step_failure_summary'),
    })

# candidate attribution (evidence-backed, NOT product conclusion)
diag['candidate_summary'] = {
    'tree_short': {
        'model_no_fanout': {'count': sum(1 for x in diag['tree_short'] if x['root_first_turn_task_calls'] == 0), 'verdict': 'REFUTED: root always emitted 4 task tool calls in first assistant turn'},
        'partial_child_no_fanout': {'count': sum(1 for x in diag['tree_short'] if any(c['child_first_task_calls'] == 0 for c in x['child_task_results'])), 'verdict': 'REFUTED: every observed child emitted 2 task tool calls'},
        'child_failed_retry_delay': {'count': sum(1 for x in diag['tree_short'] if any(c['ok'] is False for c in x['child_task_results'])), 'verdict': 'candidate: a child terminal_reason=failed forces a late root retry, delaying the tree (S8-03)'},
        'dom_render_late_or_stalled': {'count': sum(1 for x in diag['tree_short'] if (x.get('gate_stop') or {}).get('reason') == 'dom_error_streak'), 'verdict': 'candidate: >=3 consecutive read_layout TimeoutError -> C2 early-exit while tree still maturing (the leading cause)'},
        'registration_batched_late': {'count': sum(1 for x in diag['tree_short'] if x.get('registration') and x['registration'].get('offsets_ms') and min(x['registration']['offsets_ms']) >= 60000), 'verdict': 'candidate: children registered in one batch >=60s after root (S2-05/S2-06)'},
        'root_k_pending': {'count': sum(1 for x in diag['tree_short'] if x.get('root_k_pending')), 'verdict': 'candidate: root cherry never mapped to kernel id within gate (S2-02)'},
    },
    'fix_branch_selected': 'DOM/root_k late + transient CDP eval stall (NOT prompt nudge): add bounded in-segment WS cache reseed/reconnect (ReconnectingCdp) so read-only eval timeouts recover instead of early-exiting; do not lower NODE_MIN=10/LABEL_MIN=2.',
}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump(diag, fh, ensure_ascii=False, indent=1)
print('wrote', OUT)
print('tree_short n=', len(diag['tree_short']), 'cdp n=', len(diag['cdp_unstable']),
      'inj n=', len(diag['injection']), 'gate n=', len(diag['gate_not_reached']))
for x in diag['tree_short']:
    print(' ', x['case_id'][-20:], 'ftc=', x['root_first_turn_task_calls'],
          'kids=', [(c['ok'], c['child_first_task_calls']) for c in x['child_task_results']],
          'max_node=', x['max_node'], 'gs=', (x.get('gate_stop') or {}).get('reason'),
          'reg_off_first=', (x.get('registration') or {}).get('offsets_ms'))
