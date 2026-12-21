# -*- coding: utf-8 -*-
"""diagAsarEvents.py——diagAsarEvents.cjs 的注入配对驱动（一次性诊断用）。
订阅建立后（DIAG_SUBSCRIBED marker）写入 .asar 段路径，观察引擎原始事件是否投递。
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))  # scripts → 模块9 → modules → 仓根
POISON = os.path.join(REPO_ROOT, 'modules', '模块9_IDE监视宿主', 'tests', 'fixtures', 'f7_stress_asar', 'trees', 'poison')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

proc = subprocess.Popen(
    [sys.executable, os.path.join(os.path.dirname(HERE), 'launcher.py'), 'node',
     os.path.join(HERE, 'electron', 'diagAsarEvents.cjs'), POISON],
    cwd=os.path.dirname(HERE),
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace'
, creationflags=(0x08000000 if os.name == "nt" else 0))
injected = False
t0 = time.time()
while time.time() - t0 < 15:
    line = proc.stdout.readline()
    if line:
        sys.stdout.write(line)
        sys.stdout.flush()
        if not injected and 'DIAG_SUBSCRIBED' in line:
            time.sleep(0.3)  # 订阅落定的最小间隔（诊断用，非断言依据）
            with open(os.path.join(POISON, 'foo.asar', 'inner.txt'), 'w', encoding='utf-8') as f:
                f.write('diag-v3')
            with open(os.path.join(POISON, 'foo.asar', 'inner_diag.txt'), 'w', encoding='utf-8') as f:
                f.write('diag-new')
            with open(os.path.join(POISON, 'bogus.asar'), 'w', encoding='utf-8') as f:
                f.write('bogus-v3')
            with open(os.path.join(POISON, 'normal', 'seed.txt'), 'w', encoding='utf-8') as f:
                f.write('seed-diag-v2')
            print('[DIAG] 注入完成（foo.asar×2 + bogus.asar + normal 对照）', flush=True)
            injected = True
    if proc.poll() is not None and not line:
        break
proc.wait()
print('[DIAG] exit', proc.returncode, flush=True)
