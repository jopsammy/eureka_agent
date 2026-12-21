# -*- coding: utf-8 -*-
"""f43 P0 · Step 1 基线：launcher → chatbox_ready（chatbox-only）。

一次调用 = 一次 chatbox-only 启动测量（单例）。正式执行经
`test_reports/_harness/test_entry_adapter.py`（run-scoped 证据）。

判据：
- 启动在代码级 deadline 内返回 `status ∈ {ready,degraded}`；
- runtime JSONL 有 `chatbox_ready`（seq 连续、run_id 恒定、terminal 收口）；
- chatbox 目标**未起 kernel/bridge**（payload kernel/bridge 为空）；
- 外部共享核/桥（默认 25248/26840）前后存活。

输出：`TEST_WALL_CASE_RESULT_FILE`（缺省 case_result.json）= 适配器证据契约。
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
DEADLINE_S = float(os.environ.get('F43_CHATBOX_DEADLINE_S', '115'))
TAG = os.environ.get('F43_CHATBOX_TAG', 'dev-default')
CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json')
EXTERNAL_PIDS = [int(x) for x in os.environ.get(
    'F43_EXTERNAL_PIDS', '25248,26840').split(',') if x.strip().isdigit()]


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
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        h = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, int(pid))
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
                       capture_output=True, timeout=20)
    except Exception:  # noqa: BLE001
        pass


def _run(cmd, timeout_s):
    """代码级时间墙：watchdog 线程到点强杀本进程树；返回 (rc, out, err, timed_out, wall_ms)。"""
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding='utf-8', errors='replace',
                            creationflags=CREATE_NO_WINDOW)
    fired = {'v': False}

    def _watch():
        if proc.poll() is None:
            fired['v'] = True
            _kill_tree(proc.pid)

    timer = threading.Timer(max(1.0, timeout_s), _watch)
    timer.daemon = True
    timer.start()
    stop_hb = threading.Event()

    def _hb():
        while not stop_hb.wait(8):
            print('[hb] chatbox startup waiting ~%ds' % int(time.monotonic() - t0), flush=True)

    hb = threading.Thread(target=_hb, daemon=True)
    hb.start()
    try:
        out, err = proc.communicate()
    finally:
        stop_hb.set()
        timer.cancel()
    wall_ms = int((time.monotonic() - t0) * 1000)
    return proc.returncode, out or '', err or '', fired['v'], wall_ms


def _write(result):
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

    avail = _avail_mb()
    check('P0 avail>=6144MB', avail is None or avail >= 6144, 'avail=%sMB' % avail)
    pre_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}
    check('P0 external pids alive (pre)', all(pre_ext.values()), str(pre_ext))
    if avail is not None and avail < 6144:
        _write({'status': 'BLOCKED', 'reason': 'resource_avail_low', 'checks': checks,
                'avail_mb': avail})
        return 0

    t0 = time.monotonic()
    rc, out, err, timed_out, wall_ms = _run(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'),
         '--target', 'chatbox', '--detach', '--json',
         '--allow-no-provider', '--no-cui'],
        DEADLINE_S)
    # 取最后一行 JSON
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
    check('P1 no kernel/bridge started (chatbox)',
          not (payload or {}).get('kernel') and not (payload or {}).get('bridge'),
          'kernel=%s bridge=%s' % ((payload or {}).get('kernel'), (payload or {}).get('bridge')))

    # runtime 事件核对
    cur_path = os.path.join(ROOT, 'test_reports', 'instances', TAG, 'runtime', 'current.json')
    events = []
    try:
        with open(cur_path, 'r', encoding='utf-8') as fh:
            cur = json.load(fh)
        events = re.read_runtime_events(cur.get('events'))
    except (OSError, ValueError):
        cur = {}
    valid, problems = re.validate_runtime_sequence(events)
    check('P2 runtime seq contiguous + single run_id', valid, str(problems[:6]))
    cb = [e for e in events if e.get('event') == 'chatbox_ready']
    check('P2 chatbox_ready event present', bool(cb),
          'seq=%s elapsed_ms=%s' % (cb[-1].get('seq') if cb else None,
                                    cb[-1].get('elapsed_ms') if cb else None))
    term = [e for e in events if e.get('terminal')]
    check('P2 terminal run closeout present', bool(term), 'terminal=%s' % (term[-1].get('status') if term else None))
    cb_elapsed = cb[-1].get('elapsed_ms') if cb else None

    # 清理：只停本实例
    _run([sys.executable, os.path.join(ROOT, 'start_dev.py'),
          '--target', 'chatbox', '--stop', '--json'], 60)
    time.sleep(1.0)
    post_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}
    check('P3 external pids alive (post)', all(post_ext.values()), str(post_ext))

    ok = all(c['ok'] for c in checks)
    result = {
        'status': 'PASS' if ok else 'FAIL',
        'measurement': 'step1_chatbox',
        'tag': TAG,
        'wall_ms': cb_elapsed if cb_elapsed is not None else wall_ms,
        'launcher_wall_ms': wall_ms,
        'provider': (payload or {}).get('provider'),
        'checks': checks,
    }
    _write(result)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
