# -*- coding: utf-8 -*-
"""补丁 v5：异常轮 stream-close 等待的基准计数改为轮前捕捉（防 timeout 轮 watchdog 已先收口导致空等）。"""
from pathlib import Path
import py_compile

p = Path(r"d:\eureka_agent\test_reports\f17_r4\c\f17_r4c_run_arm.py")
s = p.read_text(encoding="utf-8")

old1 = "                sent = False\n"
assert s.count(old1) == 1, s.count(old1)
s = s.replace(old1, '                fc_round_pre = count_in_log(tag, "Eureka stream finished")\n                sent = False\n')

old2 = ('                if r_rec.get("converged") or r_rec.get("timeout"):\n'
        '                    _fc0 = count_in_log(tag, "Eureka stream finished")')
assert s.count(old2) == 1, s.count(old2)
s = s.replace(old2, ('                if r_rec.get("converged") or r_rec.get("timeout"):\n'
                     '                    _fc0 = fc_round_pre'))

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("v5 OK + syntax OK")
