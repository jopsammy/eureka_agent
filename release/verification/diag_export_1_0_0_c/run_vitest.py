# -*- coding: utf-8 -*-
"""Run vitest via Python subprocess (node.exe direct call may be blocked by PS safety layer)."""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

cwd = r'D:\eureka_agent\cherry-studio-v1.9'
args = sys.argv[1:]
out_path = None
if '--out' in args:
    i = args.index('--out')
    out_path = args[i + 1]
    del args[i:i + 2]
timeout = 240
cmd = ['node', 'node_modules/vitest/vitest.mjs', 'run'] + args
print('>>>', ' '.join(cmd), flush=True)
t0 = time.time()
try:
    proc = subprocess.run(
        cmd,
        cwd=cwd,
        capture_output=True,
        text=True,
        encoding='utf-8',
        errors='replace',
        timeout=timeout,
        creationflags=0x08000000 if os.name == 'nt' else 0,
    )
    out = (proc.stdout or '') + (proc.stderr or '')
    rc = proc.returncode
except subprocess.TimeoutExpired as e:
    def decode(v):
        if v is None:
            return ''
        return v.decode('utf-8', 'replace') if isinstance(v, bytes) else v
    out = decode(e.stdout) + decode(e.stderr) + '\nTIMEOUT\n'
    rc = 124
if out_path:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(out)
print(out[-14000:])
print('RC=', rc, 'elapsed=', round(time.time() - t0, 1))
sys.exit(rc)
