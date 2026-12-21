# -*- coding: utf-8 -*-
"""e6b · main 源最近改动面 + electron 启动时刻（encoding-safe）。"""
import datetime
import os
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, timeout=25)
    return r.stdout.decode("gbk", "replace").strip()


print("=== electron 12956 StartTime ===")
print(ps("(Get-Process -Id 12956).StartTime.ToString('yyyy-MM-dd HH:mm:ss')"))
print(ps("(Get-Process -Id 29776).StartTime.ToString('yyyy-MM-dd HH:mm:ss')"), "(vite)")
print("=== main services 最近 3h 改动的 .ts ===")
base = r"D:\eureka_agent\cherry-studio-v1.9\src\main"
now = datetime.datetime.now().timestamp()
for root, dirs, files in os.walk(base):
    dirs[:] = [d for d in dirs if d not in ("__tests__", "node_modules")]
    for fn in files:
        if fn.endswith(".ts"):
            p = os.path.join(root, fn)
            m = os.path.getmtime(p)
            if now - m < 3 * 3600:
                print(" ", datetime.datetime.fromtimestamp(m).strftime("%H:%M:%S"),
                      p.replace(base, ""))
