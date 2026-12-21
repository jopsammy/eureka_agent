# -*- coding: utf-8 -*-
"""f13 E21 取证6：主进程日志里 ide-panel listTree/reveal 行（01:40 后）。"""
import os

LOG_DIR = os.path.expandvars(r"%APPDATA%\cherrystudioDev\logs")
target = None
for f in sorted(os.listdir(LOG_DIR)):
    if f.startswith("app.2026-09-29"):
        target = os.path.join(LOG_DIR, f)
print("log:", target)
lines = open(target, encoding="utf-8", errors="replace").read().splitlines()
hits = [l for l in lines if ("listTree" in l or "reveal" in l.lower() or "IdePanel" in l or "展开链" in l) and any(t in l for t in ("01:4", "01:5", "02:0"))]
print(f"hits={len(hits)}")
for l in hits[-60:]:
    print(l[:240])
