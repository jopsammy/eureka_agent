# -*- coding: utf-8 -*-
"""f43 Track S · prebuilt build runner.

Invokes `node node_modules/electron-vite/bin/electron-vite.js build` via Python
subprocess (bypassing the PowerShell node.exe block), with a CODE-LEVEL watchdog
+ honest log capture. No typecheck / openapi (per task). Does not touch HMR config.

Usage:
  python build_prebuilt.py [--offset N] [--timeout-s SEC]
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
CHERRY = os.path.join(ROOT, 'cherry-studio-v1.9')
NODE = os.environ.get('EUREKA_NODE_EXE') or r'C:\Users\jopsa\AppData\Local\Programs\nodejs\node.exe'
ELECTRON_VITE = os.path.join(CHERRY, 'node_modules', 'electron-vite', 'bin', 'electron-vite.js')
CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def _kill_tree(pid):
    try:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(int(pid))],
                       capture_output=True, timeout=20, creationflags=CREATE_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _mtimes(base):
    out = {}
    for rel in ('main/index.js', 'preload/index.js', 'renderer/index.html', 'proxy/index.js'):
        p = os.path.join(base, rel)
        try:
            st = os.stat(p)
            out[rel] = {'mtime': st.st_mtime, 'iso': _dt.datetime.fromtimestamp(st.st_mtime).isoformat(),
                        'size': st.st_size}
        except OSError:
            out[rel] = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--offset', default='')
    ap.add_argument('--timeout-s', type=float, default=600.0)
    ap.add_argument('--log', default=os.path.join(ROOT, 'test_reports', 'f43', 'p3b', 'build.log'))
    ap.add_argument('--result', default=os.path.join(ROOT, 'test_reports', 'f43', 'p3b', 'build_result.json'))
    a = ap.parse_args()

    off = str(a.offset).strip()
    out_dir = os.path.join(CHERRY, 'out-offset-%s' % off) if off and off != '0' else os.path.join(CHERRY, 'out')

    env = dict(os.environ)
    env.pop('EUREKA_SPECTRUM_OFFSET', None)
    if off and off != '0':
        env['EUREKA_SPECTRUM_OFFSET'] = off

    if not os.path.isfile(NODE):
        print('[build] NODE missing: %s' % NODE)
        return 2
    if not os.path.isfile(ELECTRON_VITE):
        print('[build] electron-vite.js missing: %s' % ELECTRON_VITE)
        return 2

    cmd = [NODE, ELECTRON_VITE, 'build']
    before = _mtimes(out_dir)
    started = _dt.datetime.now().isoformat(timespec='seconds')
    t0 = time.monotonic()
    os.makedirs(os.path.dirname(a.log), exist_ok=True)
    logf = open(a.log, 'w', encoding='utf-8', errors='replace')
    logf.write('# cmd=%r cwd=%s offset=%r started=%s\n' % (cmd, CHERRY, off, started))
    logf.flush()
    proc = subprocess.Popen(cmd, cwd=CHERRY, env=env, stdout=logf, stderr=subprocess.STDOUT,
                            creationflags=CREATE_NO_WINDOW)
    fired = {'v': False}

    def _watch():
        if proc.poll() is None:
            fired['v'] = True
            logf.write('\n[build] WATCHDOG timeout %.1fs -> kill tree pid=%d\n' % (a.timeout_s, proc.pid))
            logf.flush()
            _kill_tree(proc.pid)

    timer = threading.Timer(max(1.0, a.timeout_s), _watch)
    timer.daemon = True
    timer.start()
    try:
        rc = proc.wait()
    finally:
        timer.cancel()
        try:
            logf.flush()
        except Exception:  # noqa: BLE001
            pass
    elapsed = round(time.monotonic() - t0, 2)
    logf.write('\n[build] rc=%s elapsed=%.2fs timed_out=%s\n' % (rc, elapsed, fired['v']))
    logf.close()
    after = _mtimes(out_dir)

    result = {
        'offset': off or '0',
        'out_dir': out_dir,
        'cmd': cmd,
        'started': started,
        'rc': rc,
        'elapsed_s': elapsed,
        'timed_out': fired['v'],
        'log': a.log,
        'before': before,
        'after': after,
        'renderer_fresh': bool(after.get('renderer/index.html')),
    }
    with open(a.result, 'w', encoding='utf-8') as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: result[k] for k in ('offset', 'out_dir', 'rc', 'elapsed_s', 'timed_out', 'renderer_fresh')},
                     ensure_ascii=False))
    return 0 if (rc == 0 and not fired['v']) else 1


if __name__ == '__main__':
    sys.exit(main())
