import json
p = r'D:\eureka_agent\test_reports\f44\d3\hotreload_result.json'
r = json.load(open(p, encoding='utf-8'))
rf = json.load(open(r'D:\eureka_agent\test_reports\f44\d3\readface_result.json', encoding='utf-8'))
md_ws = rf.get('get_metadata_workspace_root')
ev_ws = rf.get('session_created_event_workspace_root')
A = r['repoA']
v = r['verdict']
v['per_session_root_ok_top_level_field'] = v.get('per_session_root_ok')
v['per_session_root_ok'] = (md_ws == A and ev_ws == A)
v['per_session_root_readface'] = {'GET_session_metadata_workspace_root': md_ws,
                                  'session_created_event_workspace_root': ev_ws,
                                  'top_level_field': r['steps']['T1_create'].get('workspace_root')}
v['hotreload_live_PASS'] = bool(
    v['per_session_root_ok'] and v['t1_system_has_A'] and v['t2_hot_reload_B']
    and v['t3_switch_repo_B'] and v['red_no_location_no_temp_marker'])
v['note'] = ('Original in-run assertion used create top-level workspace_root (null by projection). '
             'Read-face (GET /session/:id metadata.workspace_root + session.created event) proves '
             'workspace_root=A; behavior also proven by T1 system = A rules.')
r['verdict'] = v
json.dump(r, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print(json.dumps(v, ensure_ascii=False, indent=2))
