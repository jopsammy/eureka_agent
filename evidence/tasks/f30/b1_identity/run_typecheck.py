import json
import os
import pathlib
import subprocess
import sys
import time

CHERRY = pathlib.Path(r'D:\eureka_agent\cherry-studio-v1.9')
EV = pathlib.Path(r'D:\eureka_agent\test_reports\f30\b1_identity\evidence')
TSGO = CHERRY / 'node_modules' / '@typescript' / 'native-preview' / 'bin' / 'tsgo.js'
NO_WINDOW = 0x08000000

CONFIGS = [
    ('node', ['--noEmit', '-p', 'tsconfig.node.json', '--composite', 'false'], EV / 'typecheck_node.txt'),
    ('web', ['--noEmit', '-p', 'tsconfig.web.json', '--composite', 'false'], EV / 'typecheck_web.txt'),
]

results = []
if not TSGO.exists():
    print('TSGO MISSING:', TSGO)
    sys.exit(2)

for name, args, out_path in CONFIGS:
    cmd = ['node', str(TSGO)] + args
    t0 = time.time()
    timed_out = False
    try:
        p = subprocess.run(
            cmd, cwd=str(CHERRY), capture_output=True, text=True,
            encoding='utf-8', errors='replace', timeout=240,
            creationflags=NO_WINDOW if os.name == 'nt' else 0,
        )
        code = p.returncode
        stdout, stderr = p.stdout, p.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        code = None
        stdout = (exc.stdout or b'').decode('utf-8', 'replace') if isinstance(exc.stdout, bytes) else (exc.stdout or '')
        stderr = (exc.stderr or b'').decode('utf-8', 'replace') if isinstance(exc.stderr, bytes) else (exc.stderr or '')
    elapsed = round(time.time() - t0, 1)
    body = f'# tsgo {name} (cwd={CHERRY})\n# cmd: {" ".join(cmd)}\n# elapsed={elapsed}s timeout=240s\n'
    body += f'# exit_code={code} timed_out={timed_out}\n\n'
    body += stdout
    if stderr:
        body += '\n--- stderr ---\n' + stderr
    out_path.write_text(body, encoding='utf-8')
    results.append({'config': name, 'exit_code': code, 'timed_out': timed_out,
                    'elapsed_sec': elapsed, 'output': str(out_path)})
    print(name, 'exit=', code, 'timed_out=', timed_out, 'elapsed=', elapsed)

(EV / 'typecheck_summary.json').write_text(
    json.dumps(results, indent=2), encoding='utf-8')
sys.exit(0 if all(r['exit_code'] == 0 for r in results) else 1)
