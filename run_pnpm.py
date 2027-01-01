# -*- coding: utf-8 -*-
"""Run pnpm via subprocess (precedent: PS pnpm.ps1 wrapper is access-denied)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

PNPM = shutil.which('pnpm') or ('pnpm.cmd' if os.name == 'nt' else 'pnpm')
CHERRY_DIR = str(Path(__file__).resolve().parent / 'cherry-studio-v1.9')

cmd = [PNPM] + sys.argv[1:]
print('>>>', ' '.join(cmd), flush=True)
proc = subprocess.run(cmd, cwd=CHERRY_DIR, capture_output=True, text=True,
                      encoding='utf-8', errors='replace', shell=False, creationflags=(0x08000000 if os.name == "nt" else 0))
out = (proc.stdout or '') + (proc.stderr or '')
# print tail only to keep output bounded
lines = out.splitlines()
print('\n'.join(lines[-50:]))
print('EXIT_CODE =', proc.returncode)
sys.exit(proc.returncode)
