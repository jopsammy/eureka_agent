# -*- coding: utf-8 -*-
import io

src = r'D:\eureka_agent\test_reports\f26\w1\mdlt_20261103\scenario_c3.py'
dst = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\c3_run36.py'
s = io.open(src, encoding='utf-8').read()
s = s.replace(r'D:\eureka_agent\test_reports\f26\w1\mdlt_20261103',
              r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun')
s = s.replace('http://127.0.0.1:9358', 'http://127.0.0.1:9369')
s = s.replace('"5198" in t.get("url", "")', '"5209" in t.get("url", "")')
s = s.replace('port in (5198, 9358, 23358, 4096, 8770)', 'port in (5209, 9369, 23369, 4096, 8770)')

# after waiting for GN-004 child text, wait for terminal execution event
old = '''        # 6) U1 事件 + 桥快照
        await asyncio.sleep(1)'''
new = '''        # 5b) wait for terminal execution event (execution_succeeded/failed)
        term_deadline = time.time() + 90
        while time.time() < term_deadline:
            evs = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == NONCE]
            types = [e.get("event_type") for e in evs]
            if "execution_succeeded" in types or "execution_failed" in types:
                res["submission_events"] = evs
                break
            time.sleep(3)
        res["submission_events"] = [e for e in read_jsonl(SUB_EVENTS) if e.get("submission_id") == NONCE]

        # 6) U1 事件 + 桥快照
        await asyncio.sleep(1)'''
assert old in s
s = s.replace(old, new)

# verdict: require terminal execution + DUT exemption
old2 = '''    green = bool(dispatch) and any("GN-004" in json.dumps(e, ensure_ascii=False) for e in dispatch)'''
new2 = '''    green = bool(dispatch) and any("GN-004" in json.dumps(e, ensure_ascii=False) for e in dispatch)
    exec_ok = any(t in ("execution_succeeded",) for t in types)'''
assert old2 in s
s = s.replace(old2, new2)
old3 = '''    res["verdict"] = {
        "green_gn004_dispatch": green,'''
new3 = '''    _elapsed = round(time.monotonic() - T0, 1)
    if _elapsed > 120:
        res["dut_exemption"] = {"soft_s": 120, "actual_s": _elapsed,
                                "reason": "real GN-004 dispatch/execution turn; explicit DUT exemption; hard cap 240s under 5min"}
    res["verdict"] = {
        "green_gn004_dispatch": green,
        "execution_terminal_ok": exec_ok,'''
assert old3 in s
s = s.replace(old3, new3)
old4 = '''    elif green:
        res["verdict"]["three_value"] = "已闭合" if red_counterfactual_absent else "当前不可判定（红先证不成立）"'''
new4 = '''    elif green and not exec_ok:
        res["verdict"]["three_value"] = "当前不可判定（dispatch 成立但无终态 execution_succeeded/failed）"
    elif green:
        res["verdict"]["three_value"] = "已闭合" if red_counterfactual_absent else "当前不可判定（红先证不成立）"'''
assert old4 in s
s = s.replace(old4, new4)
io.open(dst, 'w', encoding='utf-8').write(s)
print('c3 written')
