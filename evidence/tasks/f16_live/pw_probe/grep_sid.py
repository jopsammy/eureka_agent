# -*- coding: utf-8 -*-
"""grep 指定 sessionId 的所有行（截断 420 字符显示）。"""
import sys
p = sys.argv[1]
needle = sys.argv[2]
limit = int(sys.argv[3]) if len(sys.argv) > 3 else 40
n = 0
for line in open(p, encoding="utf-16"):
    if "pw:protocol" in line and needle in line:
        n += 1
        if n <= limit:
            print(repr(line[:400]))
print(f"total lines containing {needle}: {n}")
