# -*- coding: utf-8 -*-
"""P4 第二阶段（F3）：共享核 4096 受控重启 → live 复核 GN-004 键序。

人类 2026-10-19 裁决「现在由我重启核」。无 dev 实例在跑（影响面为零）。
遵 R2：全脱离（DETACHED_PROCESS|CREATE_NEW_PROCESS_GROUP|CREATE_NO_WINDOW + stdin=DEVNULL
+ stdout/stderr 重定向到文件 + close_fds=True），launcher 自身快速退出；
轮询单发（≤60s），不长循环、不同调用等待长驻进程。
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

EXE = r"D:\eureka_agent\opencode\packages\opencode\dist\opencode-windows-x64\bin\opencode.exe"
PORT = 4096
LOG = r"D:\eureka_agent\test_reports\f24\close_gap\kernel_restart_4096.log"


def owner(port):
    out = subprocess.run(
        ["netstat", "-ano", "-p", "tcp"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    ).stdout
    for line in out.splitlines():
        if (":%d " % port) in line and "LISTENING" in line:
            return int(line.split()[-1])
    return None


for attempt in range(3):
    pid = owner(PORT)
    print("current owner of %d: %s" % (PORT, pid))
    if pid is None:
        break
    r = subprocess.run(["taskkill", "/PID", str(pid), "/F"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    print("taskkill:", (r.stdout or r.stderr).strip())
    time.sleep(2)
else:
    raise SystemExit("failed to free port")

DETACHED = 0x00000008
NEWGRP = 0x00000200
NOWIN = 0x08000000
lf = open(LOG, "ab")
p = subprocess.Popen(
    [EXE, "serve", "--port", str(PORT)],
    stdin=subprocess.DEVNULL, stdout=lf, stderr=lf,
    creationflags=DETACHED | NEWGRP | NOWIN, close_fds=True,
)
print("launched pid:", p.pid)

raw = None
for _ in range(30):
    time.sleep(2)
    try:
        raw = urllib.request.urlopen("http://127.0.0.1:%d/config" % PORT, timeout=3).read().decode("utf-8")
        break
    except Exception:
        raw = None
print("ready:", raw is not None)
if raw:
    c = json.loads(raw)
    d = c.get("agent", {}).get("GN-004", {}).get("permission", {}).get("write", {})
    print("live GN-004 write keys:")
    for i, k in enumerate(d.keys()):
        print("  %2d %s = %s" % (i, k, d[k]))
else:
    print("kernel not ready within 60s; log tail:")
    try:
        with open(LOG, "r", encoding="utf-8", errors="replace") as fh:
            print("".join(fh.readlines()[-15:]))
    except Exception:
        pass
