# -*- coding: utf-8 -*-
"""补丁 v2：修 run_arm sys.path（三级 dirname → test_reports）+ seq EUREKA_RUNTIME_PORTS_FILE 落 c。"""
from pathlib import Path

C = Path(r"d:\eureka_agent\test_reports\f17_r4\c")

ra = C / "f17_r4c_run_arm.py"
s = ra.read_text(encoding="utf-8")
old = "sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))"
new = "sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))"
assert s.count(old) == 1, s.count(old)
ra.write_text(s.replace(old, new), encoding="utf-8")
print("run_arm path fixed")

q = C / "f17_r4c_seq.py"
s2 = q.read_text(encoding="utf-8")
old2 = '"EUREKA_RUNTIME_PORTS_FILE": r"d:\\eureka_agent\\test_reports\\f17_r3\\runtime_ports.json",'
new2 = '"EUREKA_RUNTIME_PORTS_FILE": r"d:\\eureka_agent\\test_reports\\f17_r4\\c\\runtime_ports.json",'
assert s2.count(old2) == 1, s2.count(old2)
q.write_text(s2.replace(old2, new2), encoding="utf-8")
print("seq runtime path fixed")
