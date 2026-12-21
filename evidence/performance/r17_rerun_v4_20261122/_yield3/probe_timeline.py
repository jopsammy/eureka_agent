import json, os
base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
cases = ['R17ROOTV4-S1-01-20261123T025643Z','R17ROOTV4-S2-05-20261123T031001Z','R17ROOTV4-S6-03-20261123T033036Z','R17ROOTV4-S8-03-20261123T034750Z','R17ROOTV4-S7-04-20261123T033917Z','R17ROOTV4-S2-02-20261123T030501Z']
for cid in cases:
    p = os.path.join(base, cid, 'run', 'stop_pilot.json')
    if not os.path.exists(p): 
        print(cid,'NO stop_pilot'); continue
    d = json.load(open(p, encoding='utf-8'))
    tr = d.get('poll_trace') or []
    print(f"\n===== {cid} reason={d.get('reason')} gate_class={d.get('gate_class')} wall={d.get('wall_actual_s')}")
    print(f"  root_k_resolved_at_s={d.get('root_k_resolved_at_s')} fs_entered={d.get('fs_entered')} seen_big_gate={d.get('seen_big_gate')} seen_node_ge_min={d.get('seen_node_ge_min')} gate_early_exit={d.get('gate_early_exit')} gate_stop={d.get('gate_stop')}")
    print(f"  pause_probe_counts={d.get('pause_probe_counts')} kernel_new_at_poll(last)={(d.get('poll_trace') or [{}])[-1].get('knew') if tr else None}")
    print(f"  gate_polls_required={d.get('gate_polls_required')} gate_stable_polls={d.get('gate_stable_polls')} gate_budget_s={d.get('gate_budget_s')} gate_window_end_s={d.get('gate_window_end_s')}")
    print("  node timeline (t_s:node/label/busy/busy_n/dbn/knew):")
    for p2 in tr:
        print(f"    t={p2.get('t_s'):>6} node={p2.get('node')} label={p2.get('label')} busy={p2.get('busy')} busy_n={p2.get('busy_n')} dbn={p2.get('dbn')} knew={p2.get('knew')} fs={p2.get('fs')}")
