# -*- coding: utf-8 -*-
"""f13 T7.5 / D9 回归 runner（串行，防负载 flake）：
  a) cherry main 套件（带 filter 全量口径，OB-5）：pnpm vitest run src/main
  b) 模块8/9/10：pnpm test（vitest run）
  c) renderer-browser 逐文件口径由 f13_t75_d9_browser_batch.py 单独跑（耗时长，分开）。
原始输出落 evidence/T75/d9_fix/regress_{cherry_main,m8,m9,m10}.txt
用法：python test_reports/f13_t75_d9_regress.py
"""
import re
import subprocess
import sys
import time

PNPM = r'C:\Users\jopsa\AppData\Roaming\npm\node_global\pnpm.cmd'
CHERRY = r'd:\eureka_agent\cherry-studio-v1.9'
EV = r'd:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T75\d9_fix'

JOBS = [
    ("cherry_main", CHERRY, ['vitest', 'run', 'src/main']),
    ("m8", r'd:\eureka_agent\modules\模块8_IDE协同面', ['test']),
    ("m9", r'd:\eureka_agent\modules\模块9_IDE监视宿主', ['test']),
    ("m10", r'd:\eureka_agent\modules\模块10_黑盒真相感知', ['test']),
]

ANSI = re.compile(r'\x1b\[[0-9;]*m')

for tag, cwd, args in JOBS:
    t0 = time.time()
    r = subprocess.run([PNPM] + args, cwd=cwd, capture_output=True, text=True,
                       encoding='utf-8', errors='replace', timeout=1800)
    text = ANSI.sub('', (r.stdout or '') + '\n[stderr]\n' + (r.stderr or ''))
    with open(fr'{EV}\regress_{tag}.txt', 'w', encoding='utf-8') as f:
        f.write(f"# {tag} | cwd={cwd} | cmd=pnpm {' '.join(args)} | exit={r.returncode} | "
                f"elapsed={time.time()-t0:.1f}s | {time.strftime('%Y-%m-%d %H:%M:%S')}\n\n" + text)
    tail = [ln.strip()[:200] for ln in text.splitlines()
            if re.search(r'Test Files|Tests\s+\d|failed', ln)]
    print(f"[{tag}] exit={r.returncode} elapsed={time.time()-t0:.0f}s :: "
          + ' | '.join(tail[-4:]), flush=True)
print('[regress] all done')
sys.exit(0)
