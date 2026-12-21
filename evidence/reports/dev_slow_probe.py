# -*- coding: utf-8 -*-
"""dev 启动慢速归因探针：带毫秒时间戳代理 npm run dev，逐行落盘。
仅观测用；停止 = StopCommand / taskkill。"""
import subprocess
import sys
import datetime

LOG = r'd:\eureka_agent\test_reports\dev_slow_probe_20260920.log'
NODE = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
NPMCLI = r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node_modules\npm\bin\npm-cli.js'
CWD = r'd:\eureka_agent\cherry-studio-v1.9'

t0 = datetime.datetime.now()
f = open(LOG, 'w', encoding='utf-8', errors='replace')


def stamp(line):
    dt = (datetime.datetime.now() - t0).total_seconds()
    f.write(f'[+{dt:7.1f}s] {line}')
    f.flush()


stamp(f'probe start {t0.isoformat()}\n')
p = subprocess.Popen([NODE, NPMCLI, 'run', 'dev'], cwd=CWD,
                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     text=True, encoding='utf-8', errors='replace', bufsize=1)
for line in p.stdout:
    stamp(line)
p.wait()
stamp(f'process exited rc={p.returncode}\n')
f.close()
sys.exit(p.returncode or 0)
