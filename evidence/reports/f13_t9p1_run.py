# -*- coding: utf-8 -*-
"""f13 T9-P1 统一命令执行器：python subprocess → cmd /c pnpm.cmd exec <args>。
用法: python f13_t9p1_run.py <cwd> <arg1> <arg2> ...
输出原样打印（含 vitest 退出码）。"""
import subprocess, sys, os
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
cwd = sys.argv[1]
args = sys.argv[2:]
cmd = ['cmd', '/c', 'pnpm.cmd'] + args
print(f'[RUN] cwd={cwd}\n[CMD] {" ".join(cmd)}', flush=True)
p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding='utf-8', errors='replace')
print('--- STDOUT ---')
print(p.stdout)
print('--- STDERR ---')
print(p.stderr)
print(f'--- EXIT={p.returncode} ---')
sys.exit(p.returncode)
