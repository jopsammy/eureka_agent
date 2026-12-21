# -*- coding: utf-8 -*-
"""Independent re-run of targeted vitest suites (Python subprocess -> node)."""
import os
import subprocess
import sys
import time

sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

CWD = r'D:\eureka_agent\cherry-studio-v1.9'
args = sys.argv[1:]
out_path = None
label = 'run'
if '--out' in args:
    i = args.index('--out')
    out_path = args[i + 1]
    del args[i:i + 2]
if '--label' in args:
    i = args.index('--label')
    label = args[i + 1]
    del args[i:i + 2]
timeout = 240
cmd = ['node', 'node_modules/vitest/vitest.mjs', 'run'] + args
env = dict(os.environ)
env.pop('EUREKA_DIAG_EVIDENCE_DIR', None)
print('>>>', ' '.join(cmd), flush=True)
t0 = time.time()
try:
    proc = subprocess.run(
        cmd,
        cwd=CWD,
        env=env,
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
elapsed = round(time.time() - t0, 2)
if out_path:
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(f'# label={label} rc={rc} elapsed={elapsed}\n# cmd={" ".join(cmd)}\n')
        f.write(out)
print(out[-6000:])
print('RC=', rc, 'elapsed=', elapsed)
with open(out_path + '.meta.json', 'w', encoding='utf-8') as f:
    f.write('{"label":"%s","rc":%d,"elapsed":%.2f,"timeout":%d}' % (label, rc, elapsed, timeout))
sys.exit(rc)
