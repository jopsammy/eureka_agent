import json, os
base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
inj = ['R17ROOTV4-S6-02-20261123T032938Z','R17ROOTV4-S7-02-20261123T033659Z','R17ROOTV4-S8-02-20261123T034648Z']
gate = ['R17ROOTV4-S2-03-20261123T030632Z','R17ROOTV4-S2-04-20261123T030819Z','R17ROOTV4-S7-06-20261123T034213Z']
for title, cases in [("INJECTION", inj), ("GATE_NOT_REACHED", gate)]:
    print("\n########################", title)
    for cid in cases:
        d = json.load(open(os.path.join(base,cid,'run','stop_pilot.json'), encoding='utf-8'))
        print(f"\n===== {cid}")
        print(" reason=", d.get('reason'), "gate_class=", d.get('gate_class'), "gate_subreason=", d.get('gate_subreason'), "wall=", d.get('wall_actual_s'))
        print(" verdict=", d.get('verdict'), "inject.attempts=", (d.get('inject') or {}).get('attempts'), "inject.ok=", (d.get('inject') or {}).get('ok'), "phase=", (d.get('inject') or {}).get('phase'))
        print(" inject detail=", json.dumps((d.get('inject') or {}).get('detail'), ensure_ascii=False)[:1400])
        print(" inject_step_log=", json.dumps(d.get('inject_step_log'), ensure_ascii=False)[:600])
        print(" step_failure_summary=", json.dumps(d.get('step_failure_summary'), ensure_ascii=False)[:500])
        print(" fs_entered=", d.get('fs_entered'), "seen_big_gate=", d.get('seen_big_gate'), "pause_probe_counts=", d.get('pause_probe_counts'), "gate_stop=", d.get('gate_stop'))
        ps = d.get('poll_trace_summary') or {}
        print(" poll_trace_summary=", json.dumps(ps, ensure_ascii=False))
        print(" gate_polls_required=", d.get('gate_polls_required'), "gate_stable_polls=", d.get('gate_stable_polls'), "gate_window_end_s=", d.get('gate_window_end_s'), "root_busy_at_gate=", d.get('root_busy_at_gate'))
        tr = d.get('poll_trace') or []
        print(" last 6 trace:", json.dumps(tr[-6:], ensure_ascii=False)[:900] if tr else None)
