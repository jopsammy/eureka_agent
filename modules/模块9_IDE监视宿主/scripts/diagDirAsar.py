# -*- coding: utf-8 -*-
"""diagDirAsar.py——一次性诊断：仅含 foo.asar 目录（无 bogus.asar 文件）的投毒树红跑，
验证 F7 精确形态（目录名 .asar → Invalid package）。复用 runElectronProbes 的 red 模式。
"""
import os
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE9 = os.path.dirname(HERE)
REPO_ROOT = os.path.dirname(os.path.dirname(MODULE9))
def _electron_bin():
    dist = os.path.join(REPO_ROOT, 'cherry-studio-v1.9', 'node_modules', 'electron', 'dist')
    if sys.platform == 'darwin':
        return os.path.join(dist, 'Electron.app', 'Contents', 'MacOS', 'Electron')
    return os.path.join(dist, 'electron.exe' if os.name == 'nt' else 'electron')


ELECTRON = _electron_bin()
PROBE_MAIN = os.path.join(HERE, 'electron', 'probeMain.cjs')
TREE = os.path.join(REPO_ROOT, 'modules', '模块9_IDE监视宿主', 'tests', 'fixtures', 'f7_stress_asar', 'trees', 'poison_dironly')
LOG = os.path.join(REPO_ROOT, 'evidence', 'tasks', 'f7_stress_20260912', 'asar', 'red_dironly_electron.log')

sys.stdout.reconfigure(encoding='utf-8', errors='replace')

shutil.rmtree(TREE, ignore_errors=True)
os.makedirs(os.path.join(TREE, 'foo.asar'), exist_ok=True)
with open(os.path.join(TREE, 'foo.asar', 'inner.txt'), 'w', encoding='utf-8') as f:
    f.write('inside-asar-dir')
with open(os.path.join(TREE, 'normal_seed.txt'), 'w', encoding='utf-8') as f:
    f.write('seed')
print(f'[DIAG] dir-only 投毒树就位 {TREE}', flush=True)

env = dict(os.environ)
env.pop('ELECTRON_RUN_AS_NODE', None)
proc = subprocess.Popen(
    [ELECTRON, PROBE_MAIN, '--mode=red', f'--tree={TREE}'],
    cwd=MODULE9, env=env,
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace',
    creationflags=(0x08000000 if os.name == "nt" else 0),
    start_new_session=(os.name != "nt"))
t0 = time.time()
with open(LOG, 'w', encoding='utf-8') as tee:
    while True:
        line = proc.stdout.readline()
        if line:
            sys.stdout.write(line)
            sys.stdout.flush()
            tee.write(line)
        if proc.poll() is not None and not line:
            break
        if time.time() - t0 > 60:
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(proc.pid), '/T', '/F'], capture_output=True, creationflags=0x08000000)
            else:
                # POSIX：start_new_session 建独立进程组 → 整组 SIGTERM → SIGKILL
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                except OSError:
                    proc.terminate()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    try:
                        os.killpg(proc.pid, signal.SIGKILL)
                    except OSError:
                        proc.kill()
                    try:
                        proc.wait(timeout=3)
                    except Exception:
                        pass
            break
code = proc.wait()
print(f'[DIAG] exit={code} log={LOG}', flush=True)
sys.exit(0 if code == 0 else 1)
