# -*- coding: utf-8 -*-
"""e6b · 新实例归属核验（E1-restored 窗口判定）。"""
import datetime
import json
import os
import subprocess
import sys
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")


def ps(cmd):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd],
                       capture_output=True, timeout=25)
    return (r.stdout or b"").decode("gbk", "replace").strip()


def http_json(url, timeout=5):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:120]}


print("f17 STATUS tail:", open(r"D:\eureka_agent\test_reports\f17_r1\STATUS.md", encoding="utf-8").read()[-200:])
for p in (r"D:\eureka_agent\test_reports\runtime_ports.json",
          r"D:\eureka_agent\test_reports\runtime_ports_f17.json"):
    print(p, "->", datetime.datetime.fromtimestamp(os.path.getmtime(p)),
          open(p, encoding="utf-8").read()[:180].replace("\n", " "))
std = os.path.expandvars(r"%APPDATA%\CherryStudioDev\Data\agents.db")
print("std agents.db mtime:", datetime.datetime.fromtimestamp(os.path.getmtime(std)))
print("electron now:", ps("Get-Process electron -ErrorAction SilentlyContinue | ForEach-Object { $_.Id.ToString() + '@' + $_.StartTime.ToString('HH:mm:ss') }"))
print("cdp pages:", http_json("http://127.0.0.1:9333/json"))
