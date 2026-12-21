# -*- coding: utf-8 -*-
import io
import re

p = r"D:\eureka_agent\test_reports\guardian_land\live2\w4_acceptance.py"
s = io.open(p, encoding="utf-8").read()


def dec(m):
    return chr(int(m.group(1), 16))


s2 = re.sub(r"\\u([0-9a-fA-F]{4})", dec, s)
io.open(p, "w", encoding="utf-8").write(s2)
print("replaced", s.count("\\u"), "sequences")
