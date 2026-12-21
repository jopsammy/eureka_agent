import json
s=[json.loads(l) for l in open(r'D:\eureka_agent\test_reports\r17_rerun_v4_20261122\runs\R17_ROOT_N21V14\samples.jsonl',encoding='utf-8')]
for x in s:
    cls=x.get('invalid_class') or ('PASS' if x.get('valid') else x.get('invalid_reason'))
    pre=x.get('cdp_pre_gate') or {}
    print("%-22s seg%d %-46s post_ok=%s pre_att=%s pre_wait=%.1fs ws_pre=%s" % (
        x['case_id'][-22:], x['segment'], str(cls)[:46], x.get('cdp_post_ok'),
        pre.get('attempts_n'), (pre.get('waited_ms') or 0)/1000, x.get('ws_pre')))
