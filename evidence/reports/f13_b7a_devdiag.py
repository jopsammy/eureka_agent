# -*- coding: utf-8 -*-
"""裸跑 electron-vite dev 捕获前 90s 原始输出（D-B7-A 活测环境故障诊断）。"""
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

proc = subprocess.Popen(
    ['C:\\Users\\jopsa\\AppData\\Roaming\\npm\\node_global\\pnpm.cmd', 'exec', 'electron-vite', 'dev'],
    cwd=r'd:\eureka_agent\cherry-studio-v1.9',
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace')
t0 = time.time()
lines = []
try:
    while time.time() - t0 < 90:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                lines.append(f'[PROC EXITED rc={proc.returncode} at {round(time.time()-t0,1)}s]')
                break
            time.sleep(0.2)
            continue
        lines.append(f'[{round(time.time()-t0,1)}s] ' + line.rstrip()[:300])
finally:
    if proc.poll() is None:
        proc.kill()
out = '\n'.join(lines[-120:])
print(out)
with open(r'd:\eureka_agent\test_reports\f13_b7a_devdiag.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
