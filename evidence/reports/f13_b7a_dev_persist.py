# -*- coding: utf-8 -*-
"""D-B7-A 活测：常驻直起 dev（devdiag 验证过的起法），日志持续落盘。"""
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
logf = open(r'd:\eureka_agent\test_reports\f13_b7a_dev_persist.log', 'a', encoding='utf-8')
logf.write(f"\n===== f13_b7a dev persist {__import__('time').strftime('%Y-%m-%d %H:%M:%S')} =====\n")
logf.flush()
proc = subprocess.Popen(
    ['C:\\Users\\jopsa\\AppData\\Roaming\\npm\\node_global\\pnpm.cmd', 'exec', 'electron-vite', 'dev'],
    cwd=r'd:\eureka_agent\cherry-studio-v1.9',
    stdout=logf, stderr=subprocess.STDOUT)
print('PID', proc.pid, flush=True)
