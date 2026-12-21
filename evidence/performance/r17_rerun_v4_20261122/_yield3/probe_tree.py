import json, os, glob
base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
samples = [json.loads(l) for l in open(os.path.join(base, 'samples.jsonl'), encoding='utf-8')]
tree = [s for s in samples if s.get('invalid_reason') == 'tree_short_model' or s.get('invalid_class') == 'invalid(other:tree_short_model)']
print("tree_short cases:", len(tree))
for s in tree:
    cid = s['case_id']
    p = os.path.join(base, cid, 'run', 'stop_pilot.json')
    d = json.load(open(p, encoding='utf-8'))
    print("\n=================", cid)
    print("gate_class=", d.get('gate_class'), "gate_subreason=", d.get('gate_subreason'))
    print("tree_short_model=", d.get('tree_short_model'))
    print("root_k_pending_polls=", d.get('root_k_pending_polls'))
    print("fanout_nudge_used=", d.get('fanout_nudge_used'), "fanout_nudge=", json.dumps(d.get('fanout_nudge'), ensure_ascii=False))
    print("prompt_children=", json.dumps(d.get('prompt_children'), ensure_ascii=False))
    print("prompt_ping_n=", d.get('prompt_ping_n'), "root_keepalive_n=", d.get('root_keepalive_n'), "style=", d.get('root_keepalive_style'))
    print("tree_prompt_style=", d.get('tree_prompt_style'))
    print("poll_trace_summary=", json.dumps(d.get('poll_trace_summary'), ensure_ascii=False))
    print("root=", json.dumps(d.get('root'), ensure_ascii=False)[:1500])
    print("truth_at_gate_end=", json.dumps(d.get('truth_at_gate_end'), ensure_ascii=False)[:2500])
    print("gate_polls_required=", d.get('gate_polls_required'), "gate_stable_polls=", d.get('gate_stable_polls'), "gate_budget_s=", d.get('gate_budget_s'), "gate_window_end_s=", d.get('gate_window_end_s'))
    print("root_mapping=", json.dumps(d.get('root_mapping'), ensure_ascii=False)[:800])
    print("wall_actual_s=", d.get('wall_actual_s'))
    inj = d.get('inject') or {}
    print("inject keys=", list(inj.keys()) if isinstance(inj, dict) else type(inj))
    print("inject=", json.dumps(inj, ensure_ascii=False)[:1200])
