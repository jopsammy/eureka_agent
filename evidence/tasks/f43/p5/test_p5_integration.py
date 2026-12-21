# -*- coding: utf-8 -*-
"""f43 P5 · 预热联调（prebuilt chatbox + EUREKA_LAZY_RUNTIME=1，attach 共享核/桥）。

一次调用 = 一次 chatbox-only prebuilt 启动：launcher → chatbox_ready → 自动 prewarm
(kernel/bridge/api/models/agent)。本波不触发 click（click→eureka_ready 需真实模型/共享面协调，
单独判定）。

判据：
- launcher 在代码级 deadline 内返回 ready/degraded；runtime 有 chatbox_ready；
- prewarm 终态事件出现（done/degraded/skipped）；
- bridge 步骤状态记录（修复后应为 ok，attach 共享桥 8770）；
- 外部共享核/桥 + 他实例（dev-265）前后存活；不杀共享面。

输出 TEST_WALL_CASE_RESULT_FILE（缺省 case_result.json）。
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, os.path.join(ROOT, 'modules', '模块0_核适配层'))
import runtime_events as re  # noqa: E402

IS_WIN = os.name == 'nt'
CREATE_NO_WINDOW = 0x08000000 if IS_WIN else 0
DEADLINE_S = float(os.environ.get('F43_P5_DEADLINE_S', '110'))
TAG = os.environ.get('F43_P5_TAG', 'p5prewarm')
CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE',
                             os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          'live_prewarm', 'case_result.json'))
EXTERNAL_PIDS = [int(x) for x in os.environ.get(
    'F43_EXTERNAL_PIDS', '25248,26840,6780').split(',') if x.strip().isdigit()]
RUN_DIR = os.environ.get('F43_P5_RUN_DIR',
                         os.path.join(os.path.dirname(os.path.abspath(__file__)), 'live_prewarm'))
RUNTIME_DIR = os.path.join(RUN_DIR, 'runtime')


def _avail_mb():
    try:
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = MEMORYSTATUSEX()
        m.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        return int(m.ullAvailPhys / (1024 * 1024))
    except Exception:  # noqa: BLE001
        return None


def _pid_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:  # noqa: BLE001
        pass
    try:
        h = ctypes.windll.kernel32.OpenProcess(0x1000, 0, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return bool(ok) and code.value == 259
    except Exception:  # noqa: BLE001
        return False


def _kill_tree(pid):
    try:
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(int(pid))],
                       capture_output=True, timeout=20, creationflags=CREATE_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _run(cmd, timeout_s, env=None):
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding='utf-8', errors='replace', creationflags=CREATE_NO_WINDOW)
    fired = {'v': False}

    def _watch():
        if proc.poll() is None:
            fired['v'] = True
            _kill_tree(proc.pid)

    timer = threading.Timer(max(1.0, timeout_s), _watch)
    timer.daemon = True
    timer.start()
    try:
        out, err = proc.communicate()
    finally:
        timer.cancel()
    wall_ms = int((time.monotonic() - t0) * 1000)
    return proc.returncode, out or '', err or '', fired['v'], wall_ms


def _read_events():
    # 主进程 manager 用 EUREKA_RUNTIME_TAG（=TAG）作 run_id 前缀；start_dev 也会写自己的
    # dev-default 文件到同目录。优先读 TAG 前缀文件，避免两条 writer 的 run 混淆。
    cur = {}
    cur_path = os.path.join(RUNTIME_DIR, 'current.json')
    try:
        with open(cur_path, 'r', encoding='utf-8') as fh:
            cur = json.load(fh)
    except (OSError, ValueError):
        cur = {}
    tagged = None
    try:
        for name in os.listdir(RUNTIME_DIR):
            if name.startswith(TAG + '@') and name.endswith('.jsonl'):
                candidate = os.path.join(RUNTIME_DIR, name)
                if tagged is None or os.path.getmtime(candidate) > os.path.getmtime(tagged):
                    tagged = candidate
    except OSError:
        tagged = None
    path = tagged or cur.get('events')
    if not path:
        return cur, []
    try:
        return cur, re.read_runtime_events(path)
    except (OSError, ValueError):
        return cur, []


def _write(result):
    os.makedirs(os.path.dirname(CASE_RESULT), exist_ok=True)
    try:
        with open(CASE_RESULT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False))


def main():
    checks = []

    def check(name, ok, detail=''):
        checks.append({'name': name, 'ok': bool(ok), 'detail': str(detail)})
        return ok

    os.makedirs(RUNTIME_DIR, exist_ok=True)
    avail = _avail_mb()
    check('P0 avail>=6144MB', avail is None or avail >= 6144, 'avail=%sMB' % avail)
    pre_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}
    check('P0 external pids alive (pre)', all(pre_ext.values()), str(pre_ext))
    if avail is not None and avail < 6144:
        _write({'status': 'BLOCKED', 'reason': 'resource_avail_low', 'checks': checks, 'avail_mb': avail})
        return 0

    env = dict(os.environ)
    env.update({
        'EUREKA_LAZY_RUNTIME': '1',
        'EUREKA_PREWARM': '1',
        'EUREKA_TARGET': 'chatbox',
        'EUREKA_RENDERER': 'prebuilt',
        'EUREKA_RUNTIME_EVENT_DIR': RUNTIME_DIR,
        'EUREKA_RUNTIME_TAG': TAG,
    })

    rc, out, err, timed_out, wall_ms = _run(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'),
         '--target', 'chatbox', '--renderer', 'prebuilt', '--detach', '--json',
         '--allow-no-provider', '--no-cui'],
        DEADLINE_S, env=env)
    payload = None
    for line in reversed((out or '').strip().splitlines()):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    check('P1 launcher returned within deadline', (not timed_out) and payload is not None,
          'rc=%s timed_out=%s wall_ms=%d' % (rc, timed_out, wall_ms))
    status = (payload or {}).get('status')
    check('P1 status ready/degraded', status in ('ready', 'degraded'), 'status=%s' % status)

    # 轮询 runtime 事件直到 prewarm 终态（或超时）。
    terminal_events = ('prewarm_done', 'prewarm_degraded', 'prewarm_skipped')
    deadline = time.monotonic() + DEADLINE_S
    events = []
    cur = {}
    prewarm_terminal = None
    while time.monotonic() < deadline:
        cur, events = _read_events()
        for e in events:
            if e.get('event') in terminal_events:
                prewarm_terminal = e
        if prewarm_terminal is not None:
            break
        time.sleep(1.0)

    valid, problems = re.validate_runtime_sequence(events)
    check('P2 runtime seq contiguous + single run_id', valid, str(problems[:6]))
    cb = [e for e in events if e.get('event') == 'chatbox_ready']
    check('P2 chatbox_ready present', bool(cb),
          'seq=%s elapsed_ms=%s' % (cb[-1].get('seq') if cb else None,
                                    cb[-1].get('elapsed_ms') if cb else None))
    check('P2 prewarm terminal event present', prewarm_terminal is not None,
          prewarm_terminal.get('event') if prewarm_terminal else 'none')

    steps = {}
    for e in events:
        if e.get('event') == 'prewarm_step' and e.get('step'):
            steps[e['step']] = {'status': e.get('status'), 'duration_ms': e.get('duration_ms'),
                                'detail': e.get('detail'), 'error_code': e.get('error_code')}
    bridge_step = steps.get('bridge', {})
    check('P3 bridge step ok (shared attach, pid fix)', bridge_step.get('status') == 'ok',
          json.dumps(bridge_step, ensure_ascii=False))
    kernel_step = steps.get('kernel', {})
    check('P3 kernel step ok (shared attach)', kernel_step.get('status') == 'ok',
          json.dumps(kernel_step, ensure_ascii=False))

    # 清理：只停本实例（offset 0 / dev-default）
    _run([sys.executable, os.path.join(ROOT, 'start_dev.py'),
          '--target', 'chatbox', '--stop', '--json'], 60, env=env)
    time.sleep(1.0)
    post_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}
    check('P3 external pids alive (post)', all(post_ext.values()), str(post_ext))

    prewarm_ok = prewarm_terminal is not None and prewarm_terminal.get('event') == 'prewarm_done'
    hard = [c for c in checks if c['name'].startswith(('P0', 'P1', 'P2', 'P3 external'))]
    state = 'PASS' if (all(c['ok'] for c in hard) and prewarm_ok and bridge_step.get('status') == 'ok') else (
        'DEGRADED' if all(c['ok'] for c in hard) else 'FAIL')
    result = {
        'status': state,
        'measurement': 'p5_prewarm',
        'tag': TAG,
        'chatbox_ready_ms': cb[-1].get('elapsed_ms') if cb else None,
        'prewarm_terminal': prewarm_terminal.get('event') if prewarm_terminal else None,
        'steps': steps,
        'events_count': len(events),
        'launcher_wall_ms': wall_ms,
        'checks': checks,
    }
    _write(result)
    return 0 if state in ('PASS', 'DEGRADED') else 1


if __name__ == '__main__':
    sys.exit(main())
