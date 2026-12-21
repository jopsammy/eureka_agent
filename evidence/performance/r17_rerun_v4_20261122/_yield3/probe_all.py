import json, os, sqlite3

base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
db = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
conn = sqlite3.connect(db)

def load_events(sid):
    out = []
    for seq, typ, data, ts in conn.execute(
        "SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)):
        out.append((seq, typ, json.loads(data), ts))
    return out

def analyze_session(sid):
    evs = load_events(sid)
    # group assistant messages by message_id, tool_calls
    first_asst_task_calls = None
    child_sessions = []
    child_terminal = {}
    asst_msgs = []
    for seq, typ, d, ts in evs:
        if typ == 'message.assistant':
            tcs = d.get('tool_calls') or []
            names = [t.get('name') for t in tcs]
            asst_msgs.append((seq, ts, names, len(tcs)))
            if first_asst_task_calls is None and 'task' in names:
                first_asst_task_calls = names.count('task')
        if typ == 'tool.result' and d.get('name') == 'task':
            c = d.get('content') or {}
            if c.get('child_session_id'):
                child_sessions.append((d.get('tool_call_id'), c['child_session_id'], d.get('ok'), d.get('error_code')))
        if typ == 'session.terminal':
            child_terminal['_self_reason'] = d.get('reason')
    # children created where parentID == sid
    kids = []
    for seq, typ, d, ts in evs:
        if typ == 'session.created':
            pass
    return dict(first_task_calls=first_asst_task_calls, child_sessions=child_sessions,
                asst_msgs=asst_msgs, self_terminal=child_terminal.get('_self_reason'))

samples = [json.loads(l) for l in open(os.path.join(base,'samples.jsonl'), encoding='utf-8')]
for s in samples:
    cid = s['case_id']
    p = os.path.join(base, cid, 'run', 'stop_pilot.json')
    d = json.load(open(p, encoding='utf-8'))
    ksess = (d.get('root') or {}).get('kernel') or (d.get('root_mapping') or {}).get('kernel')
    reason = s.get('invalid_class') or ('PASS' if s.get('valid') else s.get('invalid_reason'))
    print(f"\n### {cid} seg={s['segment']} valid={s.get('valid')} cls={reason} max_node={s.get('max_node')} max_label={s.get('max_label')} root_kernel={ksess}")
    if not ksess:
        print("  [no kernel session mapped]")
        continue
    a = analyze_session(ksess)
    print(f"  root first_turn_task_calls={a['first_task_calls']} asst_msgs={[(n,c) for _,_,n,c in a['asst_msgs']]}")
    print(f"  child task results: {a['child_sessions']}")
    # analyze children grandchildren
    for tcid, csid, ok, err in a['child_sessions']:
        if not csid: continue
        ca = analyze_session(csid)
        # count child's first-turn task calls and its children
        print(f"    child {csid} ok={ok} err={err} first_task_calls={ca['first_task_calls']} self_term={ca['self_terminal']} grandchildren_results={[x[1] for x in ca['child_sessions']]}")
