# -*- coding: utf-8 -*-
"""f13 E21 取证6b：日志时间格式勘察 + idepanel 相关行宽搜。"""
import os

LOG = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs\app.2026-09-29.log")
lines = open(LOG, encoding="utf-8", errors="replace").read().splitlines()
print("total lines:", len(lines))
print("--- first 3 lines ---")
for l in lines[:3]:
    print(l[:200])
print("--- last 3 lines ---")
for l in lines[-3:]:
    print(l[:200])
# 宽搜
for kw in ("listTree", "IdePanel", "ide-panel", "展开链", "reveal"):
    hits = [l for l in lines if kw in l]
    print(f"kw={kw}: {len(hits)}")
    for l in hits[-5:]:
        print("   ", l[:230])
