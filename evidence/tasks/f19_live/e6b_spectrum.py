# -*- coding: utf-8 -*-
"""e6b · 全端口谱扫描（vite/cdp/kernel/api/桥）+ 双核会话对比 + 实例清单。"""
import json
import socket
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")


def tcp(port, host="127.0.0.1", timeout=0.6):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def http_json(url, timeout=4):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read())
    except Exception as e:  # noqa: BLE001
        return {"err": str(e)[:120]}


print("=== port spectrum ===")
for p in (list(range(5173, 5181)) + list(range(9333, 9341)) + list(range(4096, 4101))
          + list(range(23333, 23341)) + [8770, 8771, 8772]):
    if tcp(p):
        owner = ""
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            f"(Get-NetTCPConnection -State Listen -LocalPort {p} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess -Unique) -join ','"],
                           capture_output=True, timeout=15)
        owner = (r.stdout or b"").decode("gbk", "replace").strip()
        print(f"  {p} LISTEN owner={owner}")

for k in (4096, 4097, 4098):
    if tcp(k):
        d = http_json(f"http://127.0.0.1:{k}/session")
        if isinstance(d, list):
            dirs = {}
            latest = None
            for s in d:
                dirs[s.get("directory", "?")] = dirs.get(s.get("directory", "?"), 0) + 1
                t = (s.get("time") or {}).get("created", 0)
                if latest is None or t > latest[0]:
                    latest = (t, (s.get("title") or "")[:40])
            print(f"kernel {k}: sessions={len(d)} dirs={dirs} latest={latest}")
        else:
            print(f"kernel {k}: {d}")
print("=== electron trees ===")
r = subprocess.run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_Process -Filter \"Name='electron.exe'\" | ForEach-Object { $_.ProcessId.ToString() + ' ppid=' + $_.ParentProcessId + ' start=' + $_.CreationDate.ToString('HH:mm:ss') }"],
                    capture_output=True, timeout=20)
print((r.stdout or b"").decode("gbk", "replace").strip()[:1200])
