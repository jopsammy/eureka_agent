# -*- coding: utf-8 -*-
"""detached 起 dev（DK-1/DK-2 修复后重启用，主线程）。
δ 教训：禁止 subprocess.run(capture_output) 拉永不退出进程——Popen DETACHED 后立即返回。
日志 → test_reports/dev_relaunch_latest.log
"""
import os
import subprocess
import sys

LOG = r"d:\eureka_agent\test_reports\dev_relaunch_latest.log"
NODE = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe"
NPM_CLI = r"C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js"
CWD = r"d:\eureka_agent\cherry-studio-v1.9"

DETACHED = 0x00000008 | 0x00000200  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP

with open(LOG, "w", encoding="utf-8") as f:
    p = subprocess.Popen(
        [NODE, NPM_CLI, "run", "dev"],
        cwd=CWD,
        stdout=f,
        stderr=subprocess.STDOUT,
        creationflags=DETACHED,
        close_fds=True,
    )
print(f"detached dev pid={p.pid} log={LOG}")
sys.exit(0)
