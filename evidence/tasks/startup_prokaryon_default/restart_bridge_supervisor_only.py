# -*- coding: utf-8 -*-
"""dev-58 共享桥精确重启（严格 supervisor-only；禁手动兜底）。

- 杀：只 `taskkill /PID <bridge> /F`（不用 /T），随后按枚举到的**子 PID**逐个 /F。
- 等：≤90s 轮询 8770 LISTENING + 新 pid ≠ 旧 pid + /healthz 200 + sidecar pid 同步 +
  kernelBaseUrl=http://127.0.0.1:23336；stall 60s 无进展 → BLOCKED（**不自行 spawn**）。
- 证据：`.../<stamp>/bridge_restart/{restart.json,restart.log,start_dev_supervisor_lines.txt}`。
"""
from __future__ import annotations

import datetime
import io
import json
import os
import socket
import subprocess
import sys
import threading
import time

ROOT = r'D:\eureka_agent'
OUT_DIR = os.environ.get('BRIDGE_RESTART_OUT') or os.path.join(
    ROOT, 'test_reports', 'startup_prokaryon_default', '20261117_1012', 'bridge_restart')
os.makedirs(OUT_DIR, exist_ok=True)
OUT_JSON = os.path.join(OUT_DIR, 'restart.json')
OUT_LOG = os.path.join(OUT_DIR, 'restart.log')
SD_LOG = os.path.join(OUT_DIR, 'start_dev_supervisor_lines.txt')

EXPECTED_BRIDGE_PID = 30492
BRIDGE_PORT = 8770
KERNEL_PORT = 23336
EXPECTED_KERNEL_BASE = 'http://127.0.0.1:%d' % KERNEL_PORT
SIDECAR = os.path.join(ROOT, 'test_reports', 'instances', 'dev-58', 'logs', 'bridge_instance.json')
DEV58_LOG = os.path.join(ROOT, 'test_reports', 'start_dev_dev-58.log')
EVENTS = os.path.join(ROOT, 'test_reports', 'instances', 'dev-58', 'bridge_guardian_events.log')
MODULE_FILE = os.path.join(ROOT, 'modules', '模块0_核适配层', 'u0_kernel_adapter.py')

DEADLINE_S = 90.0
STALL_S = 60.0
POLL_S = 1.0
NO_WINDOW = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0

ev = {'startedAt': datetime.datetime.now().astimezone().isoformat(), 'steps': []}
timer = threading.Timer(115.0, lambda: (json.dump(ev, io.open(OUT_JSON, 'w', encoding='utf-8'),
                                                  ensure_ascii=False, indent=2), os._exit(3)))
timer.daemon = True
timer.start()


def log(msg):
    line = '%s %s' % (datetime.datetime.now().strftime('%H:%M:%S'), msg)
    print(line, flush=True)
    with io.open(OUT_LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def dump():
    with io.open(OUT_JSON, 'w', encoding='utf-8') as f:
        json.dump(ev, f, ensure_ascii=False, indent=2)


def owner(port):
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True,
                         encoding='utf-8', errors='replace', creationflags=NO_WINDOW).stdout
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].startswith('TCP')
                and parts[1].endswith(':%d' % port) and parts[3] == 'LISTENING'):
            return int(parts[4])
    return None


def healthz(port, timeout_s=3.0):
    import urllib.request
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/healthz' % port, timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def sidecar():
    try:
        with io.open(SIDECAR, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def snap(tag):
    sc = sidecar()
    pid = owner(BRIDGE_PORT)
    return {
        'tag': tag,
        'at': datetime.datetime.now().astimezone().isoformat(),
        'owner': pid,
        'healthz200': healthz(BRIDGE_PORT),
        'sidecarPid': sc.get('pid'),
        'sidecarKernelBase': sc.get('kernelBaseUrl'),
        'sidecarAsOf': sc.get('asOf'),
        'seen8770': bool(pid),
    }


def ready(s):
    return (bool(s['owner']) and s['owner'] != OLD
            and s['healthz200'] and s['sidecarPid'] == s['owner']
            and str(s['sidecarKernelBase'] or '').rstrip('/') == EXPECTED_KERNEL_BASE)


def children(pid):
    try:
        import psutil
        p = psutil.Process(pid)
        return [(c.pid, c.name()) for c in p.children(recursive=True)]
    except Exception:
        return []


def supervisor_lines(t_mark):
    out = []
    try:
        with io.open(DEV58_LOG, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
        for line in lines[-4000:]:
            if ('shared-guardian' in line or 'respawn' in line) and line[:8] >= t_mark:
                out.append(line.rstrip())
    except OSError:
        pass
    try:
        with io.open(EVENTS, 'r', encoding='utf-8', errors='replace') as f:
            ev_lines = f.readlines()[-15:]
        out.append('--- bridge_guardian_events tail ---')
        out.extend(l.rstrip() for l in ev_lines)
    except OSError:
        pass
    return out


pre = snap('pre')
ev['pre'] = pre
OLD = pre['owner'] or EXPECTED_BRIDGE_PID
ev['oldBridgePid'] = OLD
ev['expectedBridgePid'] = EXPECTED_BRIDGE_PID
if OLD != EXPECTED_BRIDGE_PID:
    ev['bridgePidMismatch'] = {'expected': EXPECTED_BRIDGE_PID, 'actual': OLD}
log('pre owner=%s healthz=%s sidecar=%s' % (pre['owner'], pre['healthz200'], pre['sidecarPid']))
assert pre['healthz200'] and pre['sidecarPid'] == pre['owner'], '前置：桥非健康或 sidecar 不同步'

kids = children(OLD)
ev['oldChildren'] = kids
log('旧桥 %s 子进程：%s' % (OLD, kids))
non_conhost = [k for k in kids if 'conhost' not in k[1].lower()]

t_mark = datetime.datetime.now().strftime('%H:%M:%S')
ev['killAt'] = t_mark
r = subprocess.run(['taskkill', '/PID', str(OLD), '/F'], capture_output=True, text=True,
                   encoding='utf-8', errors='replace', creationflags=NO_WINDOW)
ev['kill'] = {'pid': OLD, 'rc': r.returncode, 'usedTree': False}
log('taskkill /PID %s /F rc=%s' % (OLD, r.returncode))

child_kills = []
for pid, name in non_conhost:
    rc = None
    try:
        import psutil
        if psutil.pid_exists(pid):
            rr = subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True,
                                text=True, encoding='utf-8', errors='replace',
                                creationflags=NO_WINDOW)
            rc = rr.returncode
    except Exception:
        pass
    child_kills.append({'pid': pid, 'name': name, 'rc': rc})
    log('taskkill /PID %s /F (child %s) rc=%s' % (pid, name, rc))
ev['childKills'] = child_kills

t0 = time.monotonic()
last_progress = t0
last_sig = None
final = pre
reason = 'deadline'
while time.monotonic() - t0 < DEADLINE_S:
    s = snap('wait')
    sig = (s['owner'], s['healthz200'], s['sidecarPid'], s['sidecarAsOf'])
    if sig != last_sig:
        last_sig = sig
        last_progress = time.monotonic()
        log('progress owner=%s healthz=%s sidecar=%s asOf=%s' % (
            s['owner'], s['healthz200'], s['sidecarPid'], s['sidecarAsOf']))
    if ready(s):
        final = s
        reason = 'ready'
        break
    if time.monotonic() - last_progress > STALL_S:
        reason = 'stall'
        final = s
        break
    time.sleep(POLL_S)
else:
    final = snap('final')

ev['wait'] = {'reason': reason, 'elapsed_s': round(time.monotonic() - t0, 3), 'final': final}
ev['final'] = final
ev['ok'] = bool(reason == 'ready' and ready(final))
ev['verdict'] = 'PASS' if ev['ok'] else 'BLOCKED'
ev['finishedAt'] = datetime.datetime.now().astimezone().isoformat()
ev['supervisorEvidence'] = supervisor_lines(t_mark)
with io.open(SD_LOG, 'w', encoding='utf-8') as f:
    f.write('\n'.join(ev['supervisorEvidence']))
dump()
log('FINAL verdict=%s reason=%s owner=%s healthz=%s sidecar=%s kernelBase=%s' % (
    ev['verdict'], reason, final['owner'], final['healthz200'], final['sidecarPid'],
    final['sidecarKernelBase']))

# B-106 约定：0=PASS / 4=BLOCKED（适配器会把非 0 记 FAIL，报告须并列语义 verdict）
timer.cancel()
sys.exit(0 if ev['ok'] else 4)
