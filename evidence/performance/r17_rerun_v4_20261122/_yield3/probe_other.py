import json, os
base = r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14'
cases = ['R17ROOTV4-S4-03-20261123T032345Z','R17ROOTV4-S6-04-20261123T033338Z','R17ROOTV4-S7-05-20261123T034102Z',
         'R17ROOTV4-S4-01-20261123T031912Z','R17ROOTV4-S1-02-20261123T025742Z','R17ROOTV4-S7-03-20261123T033814Z']
for cid in cases:
    p = os.path.join(base, cid, 'run', 'stop_pilot.json')
    print("\n=====", cid)
    if not os.path.exists(p):
        print("  NO stop_pilot.json"); continue
    d = json.load(open(p, encoding='utf-8'))
    print("  verdict=", d.get('verdict'), "reason=", d.get('reason'), "gate_class=", d.get('gate_class'))
    print("  step_failure_summary=", json.dumps(d.get('step_failure_summary'), ensure_ascii=False))
    print("  bind_error=", d.get('bind_error'), "bind_failure=", json.dumps(d.get('bind_failure'), ensure_ascii=False)[:300])
    print("  inject.ok=", (d.get('inject') or {}).get('ok'), "phase=", (d.get('inject') or {}).get('phase'), "submitted=", (d.get('inject') or {}).get('submitted'))
    print("  checks=", json.dumps(d.get('checks'), ensure_ascii=False))
    print("  fullscreen_error=", d.get('fullscreen_error'), "root=", json.dumps(d.get('root'), ensure_ascii=False))
    print("  preflight.checks_fail? bridge_healthy=", (d.get('checks') or {}).get('bridge_healthy'), "kernel_api_200=", (d.get('checks') or {}).get('kernel_api_200'))
    print("  wall=", d.get('wall_actual_s'))
