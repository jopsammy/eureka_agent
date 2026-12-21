# -*- coding: utf-8 -*-
import json
d = json.load(open(r'D:\eureka_agent\test_reports\f17_r1\pilot_A0.json', encoding='utf-8'))
print('tag', d['tag'], 'arm', d['arm'], 'wall', d['wall_total_s'])
print('page_url', d.get('page_url'))
print('window_fix', d.get('window_visible_fix'))
print('refresh', {k: d['refresh'].get(k) for k in ('inferred_hz', 'refresh_budget_ms', 'raf_healthy')})
print('early_align', d.get('early_port_align'))
print('probe_alignment', d.get('probe_alignment'))
print('session_mode', d.get('session_mode'), 'n_before', d.get('n_before'))
print('baseline presented', d.get('baseline_trace', {}).get('presented'))
print('baseline_lt', d.get('baseline_lt'))
print('final_lt', d.get('final_lt'))
print('asserts', json.dumps(d['asserts'], ensure_ascii=False))
print('anomalies', json.dumps(d['anomalies'], ensure_ascii=False)[:700])
print('--- rounds ---')
for r in d['rounds']:
    p = r.get('present') or {}
    lt = r.get('lt') or {}
    tm = r.get('trace_meta') or {}
    print(f"r{r['i']}: done={r.get('t_done_s')} wall={r.get('wall_s')} fb={r.get('t_first_byte_s')} "
          f"reply_len={r.get('reply_len')} lt_sum={lt.get('round_sum_ms')} lt_max={lt.get('round_max_ms')} "
          f"frames={p.get('frames_n')} jank={p.get('jank_ratio')} p99={p.get('frame_gap_p99_ms')} "
          f"tfp={p.get('t_first_present_ms')} f2m={p.get('t_fire_to_mut_ms')} m2p={p.get('t_mut_to_present_ms')} "
          f"flush={tm.get('flush_wait_s')} kept={tm.get('kept_events')} loss={tm.get('dataLossOccurred')} "
          f"tmo={tm.get('tracingComplete_timeout')}")
