# -*- coding: utf-8 -*-
"""Run pnpm.cmd exec vitest in a module dir, capture full output to a report file.

先例：run_pnpm.py（PS 下 pnpm 包装器/管道重定向损坏输出 → python subprocess 捕获）。
用法：python f13_t9n_e25b_run_suite.py <module_dir> <out_txt> [extra vitest args...]
"""
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

mod_dir, out_txt = sys.argv[1], sys.argv[2]
extra = sys.argv[3:]
cmd = ['pnpm.cmd', 'exec', 'vitest', 'run'] + extra
print('>>>', ' '.join(cmd), '@', mod_dir, flush=True)
proc = subprocess.run(cmd, cwd=mod_dir, capture_output=True, text=True,
                      encoding='utf-8', errors='replace', shell=False)
out = (proc.stdout or '') + '\n===== stderr =====\n' + (proc.stderr or '')
Path(out_txt).write_text(out, encoding='utf-8')
tail = '\n'.join(out.splitlines()[-25:])
print(tail)
print('EXIT_CODE =', proc.returncode)
sys.exit(proc.returncode)
