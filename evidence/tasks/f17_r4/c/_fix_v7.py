# -*- coding: utf-8 -*-
"""补丁 v7：X 臂注入 kill-delay 6.0 → 2.5（实际 kill ≈ fire+8s；R3 口径 ~11.5s 对快回合常整击落空）。
依据：XG2/XA1 主进程日志实测 turn 于 fire+8.6/9.6s 收口（POST duration 11.0/9.5s @ fire+1.5 提交），
kill@11.5s 落在 turn 结束之后 = 注入未命中。命中条件 = kill ∈ (受理 ~1.5-4.3s, turn_end ~8-25s) ⇒ 取 ~8s。"""
from pathlib import Path
import py_compile

p = Path(r"d:\eureka_agent\test_reports\f17_r4\c\f17_r4c_seq.py")
s = p.read_text(encoding="utf-8")
old = 'extra = ["--inject-round", "4", "--kill-delay-s", "6.0", "--down-s", "30.0"]'
new = 'extra = ["--inject-round", "4", "--kill-delay-s", "2.5", "--down-s", "30.0"]'
assert s.count(old) == 1, s.count(old)
p.write_text(s.replace(old, new), encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("v7 OK (kill-delay 2.5) + syntax OK")
