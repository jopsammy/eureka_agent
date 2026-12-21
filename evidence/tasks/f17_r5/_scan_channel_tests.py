# -*- coding: utf-8 -*-
"""B3 排查：扫历史日志中 ChannelManager/ChannelMessageHandler 测试结果（基线判定）。"""
import io
import os
import re
import sys
import time

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

ROOT = r"D:\eureka_agent\test_reports"
for dp, dn, fn in os.walk(ROOT):
    for f in fn:
        if not f.endswith((".log", ".txt")):
            continue
        p = os.path.join(dp, f)
        try:
            t = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if "ChannelMessageHandler.test" in t or "ChannelManager.test" in t:
            t2 = re.sub(r"\x1b\[[0-9;]*m", "", t)
            mt = time.strftime("%Y-%m-%d %H:%M", time.localtime(os.path.getmtime(p)))
            print("=" * 20, mt, p)
            for m in re.finditer(r"(✓|×|❯|FAIL)[^\n]*Channel(Manager|MessageHandler)[^\n]*", t2):
                print("   ", m.group(0).strip()[:180])
            for m in re.finditer(r"Tests[^\n]*\d+ failed[^\n]*", t2):
                print("   SUMMARY:", m.group(0).strip()[:160])
