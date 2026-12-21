# -*- coding: utf-8 -*-
"""dev-58 共享桥精确重启（prokaryon）：只杀指定 PID，不 /T，不触碰 dev 栈。

用法（经 F40 唯一入口）：
    python test_reports/_harness/test_entry_adapter.py --script python \
        --script-arg test_reports/startup_prokaryon_default/restart_bridge_prokaryon.py ...

策略（time_wall 代码级）：
- 杀：仅 `taskkill /PID <OLD_PID> /F`（前置检查：该 pid 有子进程 → 不用 /T）。
- 等：≤60s 轮询 8770 LISTENING + owner≠旧 pid + /healthz 200 + sidecar pid 同步 +
  kernelBaseUrl=http://127.0.0.1:23336；stall 20s 无任何进展 → 早停进手动兜底。
- 兜底：按 start_dev 语义手动 hidden/detached 起桥（≤30s 等就绪）。
- 清理：仅旧桥子进程（b7_worker）若成孤儿，按**该自身 PID** 精确清理；不断 dev 栈。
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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, 'test_reports', 'startup_prokaryon_default', '20261117_0930',
                       'bridge_restart')
os.makedirs(OUT_DIR, exist_ok=True)
OUT_JSON = os.path.join(OUT_DIR, 'restart.json')
OUT_LOG = os.path.join(OUT_DIR, 'restart.log')

OLD_PID = 30180
BRIDGE_PORT = 8770
KERNEL_PORT = 23336
EXPECTED_KERNEL_BASE = 'http://127.0.0.1:%d' % KERNEL_PORT
SIDECAR = os.path.join(ROOT, 'test_reports', 'instances', 'dev-58', 'logs', 'bridge_instance.json')
LOG_DIR = os.path.join(ROOT, 'test_reports', 'instances', 'dev-58', 'logs')
RUNTIME_PORTS = os.path.join(ROOT, 'test_reports', 'runtime_ports_dev-58.json')
MODULE_DIR = os.path.join(ROOT, 'modules', '模块0_核适配层')
MODULE_FILE = os.path.join(MODULE_DIR, 'u0_kernel_adapter.py')

DEADLINE_S = 60.0
MANUAL_DEADLINE_S = 30.0
STALL_S = 20.0
POLL_S = 0.5
_HARD_STOP = threading.Event()
_evidence = {'startedAt': datetime.datetime.now().astimezone().isoformat(), 'steps': []}


def _hard_abort():
    _evidence['hardAbort'] = True
    _write_evidence()
    os._exit(3)


_timer = threading.Timer(115.0, _hard_abort)
_timer.daemon = True
_timer.start()


def log(msg):
    line = '%s %s' % (datetime.datetime.now().strftime('%H:%M:%S'), msg)
    print(line, flush=True)
    with io.open(OUT_LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def _write_evidence():
    try:
        with io.open(OUT_JSON, 'w', encoding='utf-8') as f:
            json.dump(_evidence, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def _step(name, value):
    _evidence['steps'].append({'at': datetime.datetime.now().isoformat(),
                               'name': name, 'value': value})


def _cfg(flags):
    return subprocess.CREATE_NO_WINDOW if flags and os.name == 'nt' else 0


def port_owner(port):
    out = subprocess.run(['netstat', '-ano'], capture_output=True, text=True,
                         encoding='utf-8', errors='replace', creationflags=_cfg(True)).stdout
    for line in out.splitlines():
        parts = line.split()
        if (len(parts) >= 5 and parts[0].startswith('TCP')
                and parts[1].endswith(':%d' % port) and parts[3] == 'LISTENING'):
            return int(parts[4])
    return None


def healthz_ok(port, timeout_s=3.0):
    import urllib.request
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/healthz' % port, timeout=timeout_s) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def read_sidecar():
    try:
        with io.open(SIDECAR, 'r', encoding='utf-8') as f:
            obj = json.load(f)
        return obj if isinstance(obj, dict) else {}
    except (OSError, ValueError):
        return {}


def snapshot(tag):
    sc = read_sidecar()
    pid = port_owner(BRIDGE_PORT)
    ok = healthz_ok(BRIDGE_PORT)
    snap = {
        'tag': tag,
        'at': datetime.datetime.now().astimezone().isoformat(),
        'bridgePortOwner': pid,
        'healthz200': ok,
        'sidecarPid': sc.get('pid'),
        'sidecarPort': sc.get('bridgePort'),
        'kernelBaseUrl': sc.get('kernelBaseUrl'),
        'sidecarAsOf': sc.get('asOf'),
        'moduleMtime': datetime.datetime.fromtimestamp(os.path.getmtime(MODULE_FILE)).astimezone().isoformat(),
    }
    return snap


def ready(snap):
    return (bool(snap['bridgePortOwner'])
            and snap['bridgePortOwner'] != OLD_PID
            and snap['healthz200']
            and snap['sidecarPid'] == snap['bridgePortOwner']
            and str(snap['kernelBaseUrl'] or '').rstrip('/') == EXPECTED_KERNEL_BASE)


def children_of(pid):
    try:
        import psutil
        p = psutil.Process(pid)
        return [(c.pid, c.name(), datetime.datetime.fromtimestamp(c.create_time()).isoformat(),
                 ' '.join(c.cmdline())[:200]) for c in p.children(recursive=True)]
    except Exception:
        return []


def wait_for_ready(deadline_s, tag):
    t0 = time.monotonic()
    last_progress = t0
    last_sig = None
    while time.monotonic() - t0 < deadline_s:
        snap = snapshot(tag)
        sig = (snap['bridgePortOwner'], snap['healthz200'], snap['sidecarPid'], snap['sidecarAsOf'])
        if sig != last_sig:
            last_sig = sig
            last_progress = time.monotonic()
            log('progress %s owner=%s healthz=%s sidecar_pid=%s asOf=%s' % (
                tag, snap['bridgePortOwner'], snap['healthz200'], snap['sidecarPid'], snap['sidecarAsOf']))
        else:
            log('waiting %s owner=%s healthz=%s' % (tag, snap['bridgePortOwner'], snap['healthz200']))
        if ready(snap):
            return True, snap, None
        if time.monotonic() - last_progress > STALL_S:
            return False, snap, 'stall'
        time.sleep(POLL_S)
    return False, snapshot(tag), 'deadline'


def main():
    import psutil
    mem = psutil.virtual_memory()
    rss = psutil.Process(os.getpid()).memory_info().rss
    _evidence['pre'] = snapshot('pre')
    _evidence['resource'] = {'avail_mb': round(mem.available / 1048576.0, 1),
                             'script_rss_mb': round(rss / 1048576.0, 1)}
    assert mem.available / 1048576.0 >= 6144, '资源门：avail < 6144MB'
    assert rss < 1024 * 1024 * 1024, '资源门：本进程 RSS ≥ 1GB'

    kids = children_of(OLD_PID)
    _evidence['pre']['oldChildren'] = kids
    log('旧桥 %s 子进程：%s' % (OLD_PID, kids))
    non_conhost = [k for k in kids if 'conhost' not in k[1].lower()]
    _evidence['pre']['oldNonConhostChildren'] = non_conhost

    # 1) 精确杀桥（不 /T；子进程另行按自身 PID 处理）
    t_kill = time.monotonic()
    proc = subprocess.run(['taskkill', '/PID', str(OLD_PID), '/F'], capture_output=True,
                          text=True, encoding='utf-8', errors='replace', creationflags=_cfg(True))
    log('taskkill /PID %s /F rc=%s stdout=%s' % (OLD_PID, proc.returncode, (proc.stdout or '').strip()[:200]))
    _step('kill', {'pid': OLD_PID, 'rc': proc.returncode, 'usedTree': False})

    # 2) 等 supervisor 重起
    ok, snap, reason = wait_for_ready(DEADLINE_S, 'supervisor')
    _evidence['supervisorWait'] = {'ok': ok, 'reason': reason, 'snap': snap,
                                   'elapsed_s': round(time.monotonic() - t_kill, 3)}
    mode = 'supervisor'

    # 3) 兜底：手动按 start_dev 语义起桥（仅当 8770 空闲且无新 pid）
    if not ok:
        log('supervisor 未在 %.1fs 内重起（reason=%s）→ 手动兜底' % (DEADLINE_S, reason))
        if port_owner(BRIDGE_PORT) is not None:
            log('8770 仍被占用（owner=%s）→ 不重复起桥，判失败' % port_owner(BRIDGE_PORT))
            _evidence['manual'] = {'spawned': False, 'reason': 'port_occupied'}
        else:
            env = dict(os.environ)
            env.update({
                'PYTHONPATH': os.path.join(ROOT, 'modules'),
                'EUREKA_KERNEL_BACKEND': 'prokaryon',
                'EUREKA_KERNEL_BASE_URL': EXPECTED_KERNEL_BASE,
                'EUREKA_KERNEL_PORT': str(KERNEL_PORT),
                'EUREKA_KERNEL_DEFAULT_MODEL': 'deepseek:deepseek-flash',
                'EUREKA_BRIDGE_PORT': str(BRIDGE_PORT),
                'EUREKA_BRIDGE_HOST': '127.0.0.1',
                'EUREKA_BRIDGE_SIDECAR_PATH': SIDECAR,
                'EUREKA_BRIDGE_LOG_DIR': LOG_DIR,
                'EUREKA_RUNTIME_PORTS_FILE': RUNTIME_PORTS,
                'EUREKA_SPECTRUM_OFFSET': '58',
                'EUREKA_INSTANCE_TAG': 'dev-58',
                'EUREKA_BRIDGE_BIND_MODE': 'strict',
            })
            log_path = os.path.join(LOG_DIR, 'bridge_standalone_restart.log')
            os.makedirs(LOG_DIR, exist_ok=True)
            flags = _cfg(True) | getattr(subprocess, 'DETACHED_PROCESS', 0x00000008)
            with io.open(log_path, 'ab') as fh:
                p = subprocess.Popen([sys.executable, '-m', '模块0_核适配层.u0_http_bridge'],
                                     cwd=MODULE_DIR, env=env, stdout=fh, stderr=subprocess.STDOUT,
                                     creationflags=flags)
            _evidence['manual'] = {'spawned': True, 'pid': p.pid, 'logPath': log_path}
            log('手动起桥 pid=%s（detached/hidden），log=%s' % (p.pid, log_path))
            ok, snap, reason = wait_for_ready(MANUAL_DEADLINE_S, 'manual')
            _evidence['manual'].update({'ok': ok, 'reason': reason, 'snap': snap})
            mode = 'manual'

    # 4) 旧桥子进程（b7_worker）若成孤儿 → 按自身 PID 精确清理（不按名/不 /T）
    time.sleep(1.0)
    orphan_kills = []
    for pid, name, created, cmd in non_conhost:
        if not psutil.pid_exists(pid):
            continue
        try:
            create_ts = psutil.Process(pid).create_time()
        except Exception:
            continue
        if create_ts >= t_kill:
            continue  # 新桥自起的子进程，保留
        r = subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True,
                           text=True, encoding='utf-8', errors='replace', creationflags=_cfg(True))
        orphan_kills.append({'pid': pid, 'name': name, 'rc': r.returncode})
        log('清理旧桥孤儿子进程 pid=%s name=%s rc=%s' % (pid, name, r.returncode))
    _evidence['orphanCleanup'] = orphan_kills

    final = snapshot('final')
    _evidence['final'] = final
    _evidence['mode'] = mode
    _evidence['ok'] = bool(ok and ready(final))
    _evidence['finishedAt'] = datetime.datetime.now().astimezone().isoformat()
    _write_evidence()
    log('FINAL ok=%s mode=%s owner=%s healthz=%s sidecar=%s kernelBase=%s' % (
        _evidence['ok'], mode, final['bridgePortOwner'], final['healthz200'],
        final['sidecarPid'], final['kernelBaseUrl']))
    return 0 if _evidence['ok'] else 1


if __name__ == '__main__':
    try:
        rc = main()
    except AssertionError as exc:
        _evidence['error'] = str(exc)
        _write_evidence()
        log('ASSERT FAIL: %s' % exc)
        rc = 1
    finally:
        _timer.cancel()
    sys.exit(rc)
