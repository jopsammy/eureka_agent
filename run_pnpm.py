# -*- coding: utf-8 -*-
"""Run pnpm.cmd via subprocess (precedent: PS pnpm.ps1 wrapper is access-denied)."""
import subprocess
import sys

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

cmd = ['pnpm.cmd'] + sys.argv[1:]
print('>>>', ' '.join(cmd), flush=True)
proc = subprocess.run(cmd, cwd=r'd:\eureka_agent\cherry-studio-v1.9', capture_output=True, text=True,
                      encoding='utf-8', errors='replace', shell=False, creationflags=(0x08000000 if __import__("os").name == "nt" else 0))
out = (proc.stdout or '') + (proc.stderr or '')
# print tail only to keep output bounded
lines = out.splitlines()
print('\n'.join(lines[-50:]))
print('EXIT_CODE =', proc.returncode)
sys.exit(proc.returncode)
