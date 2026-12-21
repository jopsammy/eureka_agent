# -*- coding: utf-8 -*-
import io, os, shutil

src = r'D:\eureka_agent\test_reports\f25\k6_channelB_20261103\k6b_run.py'
dst = r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\k6b_run36.py'
s = io.open(src, encoding='utf-8').read()
s = s.replace(r'D:\eureka_agent\test_reports\f25\k6_channelB_20261103',
              r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun')
s = s.replace('CDP = "http://127.0.0.1:9358"', 'CDP = "http://127.0.0.1:9369"')
s = s.replace('VITE_PORT = "5198"', 'VITE_PORT = "5209"')
s = s.replace('PORTS = (4096, 8770, 5198, 9358, 23358, 23333)',
              'PORTS = (4096, 8770, 5209, 9369, 23369, 23333)')
s = s.replace('DEADLINE_S = 240', 'DEADLINE_S = 180\nDUT_SOFT_S = 120')

old = '''    rec["verdict"] = {
        "three_value": three,'''
new = '''    _elapsed = round(time.monotonic() - t0, 2)
    if _elapsed > DUT_SOFT_S:
        rec["dut_exemption"] = {"soft_s": DUT_SOFT_S, "actual_s": _elapsed,
                                "reason": "real GN-004/model turn; explicit DUT exemption, hard cap 180s under 5min"}
    rec["verdict"] = {
        "three_value": three,'''
assert old in s
s = s.replace(old, new)
old2 = '''        "elapsed_s": round(time.monotonic() - t0, 2),
    }
    return rec'''
new2 = '''        "elapsed_s": round(time.monotonic() - t0, 2),
        "dut_exemption": _elapsed > DUT_SOFT_S,
    }
    return rec'''
assert old2 in s
s = s.replace(old2, new2)
io.open(dst, 'w', encoding='utf-8').write(s)
os.makedirs(r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\fixtures', exist_ok=True)
shutil.copy(r'D:\eureka_agent\test_reports\f25\k6_channelB_20261103\fixtures\neg_code_change.diff',
            r'D:\eureka_agent\test_reports\mdlt_v2_20261104\f25f26_rerun\fixtures\neg_code_change.diff')
print('written')
for l in s.splitlines():
    if 'CDP =' in l or 'VITE_PORT' in l or 'PORTS =' in l or 'DEADLINE_S' in l or 'DUT_SOFT_S' in l:
        print(l)
