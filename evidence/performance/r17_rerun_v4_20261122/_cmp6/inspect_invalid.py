import json, os
base = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rows = [json.loads(l) for l in open(os.path.join(base, 'runs', 'R17_ROOT_N21V14', 'samples.jsonl'), encoding='utf-8') if l.strip()]
want = ['R17ROOTV4-S1-02-20261123T025742Z','R17ROOTV4-S7-03-20261123T033814Z',
        'R17ROOTV4-S2-02-20261123T030501Z','R17ROOTV4-S2-05-20261123T031001Z',
        'R17ROOTV4-S4-03-20261123T032345Z','R17ROOTV4-S2-03-20261123T030632Z',
        'R17ROOTV4-S6-02-20261123T032938Z','R17ROOTV4-S4-01-20261123T031912Z']
keys = ['case_id','verdict','reason','adapter_status','adapter_reason','adapter_rc','adapter_timed_out',
        'invalid_class','invalid_reason','terminal_reason','terminal_count','max_node','max_label','tree_short',
        'pointer_mode','trusted_n','hit_inAnchor','D_total','flip_wait_ms','flip_first_observed_at_s',
        'root_dom_no_flip','pre_stop_root_terminal_reason','select_gate_ok','action_gate_ok','confirm_gate_ok',
        'terminate_modal_open','product_anomaly','fs_exit_for_pause_reason']
for w in want:
    r = next((x for x in rows if x.get('case_id') == w), None)
    print('=' * 15, w, '=' * 15)
    if r is None:
        print('MISSING'); continue
    for k in keys:
        if k in r:
            print('  ', k, '=', json.dumps(r.get(k), ensure_ascii=False))
    ev = r.get('evidence_path')
    print('   evidence_exists=', os.path.exists(ev) if ev else None, ev if ev else '')
