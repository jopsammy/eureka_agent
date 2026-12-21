# -*- coding: utf-8 -*-
"""T9-N6c：dev 重启启动器（python subprocess，禁 node 裸直调；镜像 start_dev.py 的 dev 启动）。

用法：python test_reports/f13_t9n6c_dev.py
产出：PID + 日志 test_reports/dev_restart_t9n6c.log
"""
import os
import subprocess
import sys

NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
LOG = r'd:\eureka_agent\test_reports\dev_restart_t9n6c.log'

logf = open(LOG, 'w', encoding='utf-8')
p = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CHERRY,
                     stdout=logf, stderr=subprocess.STDOUT,
                     text=True, encoding='utf-8', errors='replace',
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
print(f"DEV_PID={p.pid}")
