# -*- coding: utf-8 -*-
"""B3 排查：全 test_reports 扫 xterm.css 失败日志（含 mtime），定位该环境形态的最早出现批次。"""
import io
import os
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent\test_reports"
hits = []
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if f.endswith((".log", ".txt", ".md")):
            p = os.path.join(dp, f)
            try:
                t = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if "xterm.css" in t or ("xterm" in t and "Cannot find module" in t):
                hits.append((os.path.getmtime(p), p))

hits.sort()
for m, p in hits:
    print(time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(m)), p)
print("total:", len(hits))
