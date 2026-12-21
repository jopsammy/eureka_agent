# -*- coding: utf-8 -*-
"""f43 P5 · 点击联调（dev chatbox + EUREKA_LAZY_RUNTIME=1，CDP 驱动真实按钮）。

流程：launcher → chatbox_ready → auto prewarm（attach 共享核/桥）→ CDP 点击 MadokaSwitch
→ click 与预 warm 合并同一 operation → activation/governance → `eureka_ready`
（governance handshake + 首 prompt 接受）。缺一 → degraded/blocked 如实（不假绿）。

输出 TEST_WALL_CASE_RESULT_FILE。测试结束 best-effort 把共享桥 madoka 恢复 disabled。
"""
from __future__ import annotations

import asyncio
import ctypes
import json
import os
import re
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
DEADLINE_S = float(os.environ.get('F43_P5_DEADLINE_S', '150'))
CLICK_DEADLINE_S = float(os.environ.get('F43_P5_CLICK_DEADLINE_S', '75'))
TAG = os.environ.get('F43_P5_TAG', 'p5click')
RUN_DIR = os.environ.get('F43_P5_RUN_DIR', os.path.join(HERE, 'live_click'))
RUNTIME_DIR = os.path.join(RUN_DIR, 'runtime')
CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE', os.path.join(RUN_DIR, 'case_result.json'))
EXTERNAL_PIDS = [int(x) for x in os.environ.get('F43_EXTERNAL_PIDS', '25248,26840,6780').split(',') if x.strip().isdigit()]
TOKEN_PATH = os.path.join(ROOT, 'modules', '模块0_核适配层', 'data', 'logs', 'bridge_mode_token')

CLICK_JS = r"""
(() => {
  try {
    const w = document.querySelector('[data-madoka-switch]');
    if (!w) return { found: false, reason: 'no [data-madoka-switch]' };
    const before = {
      state: w.getAttribute('data-madoka-state'),
      phase: w.getAttribute('data-madoka-phase'),
      prewarm: w.getAttribute('data-prewarm')
    };
    const target = w.querySelector('[role="switch"], button, [data-eureka-toggle]') || w;
    target.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true, view: window }));
    return { found: true, before, clicked: true };
  } catch (e) { return { found: false, reason: String(e) }; }
})()
"""

READ_JS = r"""
(() => {
  const w = document.querySelector('[data-madoka-switch]');
  return w ? { state: w.getAttribute('data-madoka-state'),
               phase: w.getAttribute('data-madoka-phase'),
               prewarm: w.getAttribute('data-prewarm') } : null;
})()
"""


def _avail_mb():
    try:
        class M(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                        ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                        ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                        ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                        ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
        m = M()
        m.dwLength = ctypes.sizeof(M)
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
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(int(pid))], capture_output=True,
                       timeout=20, creationflags=CREATE_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


def _launch(env):
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'), '--target', 'chatbox',
         '--detach', '--json', '--allow-no-provider', '--no-cui'],
        cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding='utf-8', errors='replace', creationflags=CREATE_NO_WINDOW)
    fired = {'v': False}

    def _watch():
        if proc.poll() is None:
            fired['v'] = True
            _kill_tree(proc.pid)

    t = threading.Timer(DEADLINE_S, _watch)
    t.daemon = True
    t.start()
    out = proc.communicate()[0] or ''
    t.cancel()
    payload = None
    for line in reversed(out.strip().splitlines()):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    return proc.returncode, payload, fired['v']


def _find_cdp_port():
    try:
        import psutil
        for p in psutil.process_iter(['name', 'cmdline']):
            try:
                if p.info['name'] and 'electron' in p.info['name'].lower():
                    cmd = ' '.join(p.info['cmdline'] or [])
                    if 'cherry-studio-v1.9' in cmd:
                        m = re.search(r'--remote-debugging-port=(\d+)', cmd)
                        if m:
                            return int(m.group(1))
            except Exception:  # noqa: BLE001
                pass
    except Exception:  # noqa: BLE001
        return None
    return None


def _page_ws(port):
    import requests
    try:
        for t in requests.get(f'http://127.0.0.1:{port}/json/list', timeout=1).json():
            u = t.get('url') or ''
            if t.get('type') == 'page' and '127.0.0.1:' in u and 'devtools' not in u:
                return t.get('webSocketDebuggerUrl')
    except Exception:  # noqa: BLE001
        return None
    return None


async def _evaluate(url, expr):
    import websockets
    ws = await websockets.connect(url, max_size=8 * 1024 * 1024)
    try:
        await ws.send(json.dumps({'id': 1, 'method': 'Runtime.evaluate',
                                  'params': {'expression': expr, 'returnByValue': True, 'awaitPromise': True}}))
        msg = json.loads(await asyncio.wait_for(ws.recv(), 10))
        return (msg.get('result') or {}).get('result', {}).get('value')
    finally:
        await ws.close()


def _read_events():
    try:
        with open(os.path.join(RUNTIME_DIR, 'current.json'), 'r', encoding='utf-8') as fh:
            cur = json.load(fh)
        return cur, re.read_runtime_events(cur.get('events'))
    except (OSError, ValueError):
        return {}, []


def _wait_events(predicate, deadline_s):
    end = time.monotonic() + deadline_s
    while time.monotonic() < end:
        cur, events = _read_events()
        if predicate(events):
            return events
        time.sleep(1.0)
    return _read_events()[1]


def _write(result):
    os.makedirs(os.path.dirname(CASE_RESULT), exist_ok=True)
    try:
        with open(CASE_RESULT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False))


def _restore_madoka_disabled():
    try:
        import requests
        token = open(TOKEN_PATH, 'r', encoding='utf-8').read().strip()
        if not token:
            return {'ok': False, 'reason': 'empty token'}
        r = requests.post('http://127.0.0.1:8770/api/madoka/state', json={'enabled': False},
                          headers={'X-Eureka-Mode-Token': token, 'Content-Type': 'application/json'}, timeout=5)
        return {'ok': r.status_code < 300, 'status': r.status_code}
    except Exception as e:  # noqa: BLE001
        return {'ok': False, 'reason': str(e)}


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
        _write({'status': 'BLOCKED', 'reason': 'resource_avail_low', 'checks': checks})
        return 0

    env = dict(os.environ)
    env.update({
        'EUREKA_LAZY_RUNTIME': '1', 'EUREKA_PREWARM': '1',
        'EUREKA_TARGET': 'chatbox', 'EUREKA_RENDERER': 'dev',
        'EUREKA_RUNTIME_EVENT_DIR': RUNTIME_DIR, 'EUREKA_RUNTIME_TAG': TAG,
    })

    rc, payload, timed_out = _launch(env)
    check('P1 launcher returned within deadline', (not timed_out) and payload is not None,
          'rc=%s timed_out=%s status=%s' % (rc, timed_out, (payload or {}).get('status')))

    # 等 prewarm 终态
    events = _wait_events(lambda ev: any(e.get('event') in
                          ('prewarm_done', 'prewarm_degraded', 'prewarm_skipped') for e in ev), DEADLINE_S)
    prewarm_terminal = next((e for e in reversed(events) if e.get('event') in
                            ('prewarm_done', 'prewarm_degraded', 'prewarm_skipped')), None)
    check('P1 chatbox_ready present', any(e.get('event') == 'chatbox_ready' for e in events),
          'prewarm_terminal=%s' % (prewarm_terminal.get('event') if prewarm_terminal else None))

    # CDP 点击
    click_info = {'found': False, 'reason': 'cdp_not_found'}
    cdp_port = None
    for _ in range(60):
        cdp_port = _find_cdp_port()
        if cdp_port and _page_ws(cdp_port):
            break
        time.sleep(0.5)
    if cdp_port:
        url = _page_ws(cdp_port)
        if url:
            try:
                before = asyncio.run(_evaluate(url, READ_JS))
                click_info = asyncio.run(_evaluate(url, CLICK_JS)) or {}
                click_info['pre_state'] = before
            except Exception as e:  # noqa: BLE001
                click_info = {'found': False, 'reason': 'cdp eval error: %s' % e}
    check('P2 madoka switch found + clicked', bool(click_info.get('found')),
          json.dumps(click_info, ensure_ascii=False)[:400])

    # 等 eureka_ready / eureka_error
    events = _wait_events(lambda ev: any(e.get('event') in ('eureka_ready', 'eureka_error') for e in ev),
                          CLICK_DEADLINE_S)
    ready = next((e for e in reversed(events) if e.get('event') == 'eureka_ready'), None)
    err = next((e for e in reversed(events) if e.get('event') == 'eureka_error'), None)
    check('P3 eureka_ready reached', ready is not None,
          'ready=%s error=%s' % (bool(ready), json.dumps(err, ensure_ascii=False)[:300] if err else None))

    valid, problems = re.validate_runtime_sequence(events)
    check('P3 runtime seq contiguous', valid, str(problems[:6]))
    steps = {}
    for e in events:
        if e.get('event') == 'eureka_step' and e.get('step'):
            steps[e['step']] = {'status': e.get('status'), 'duration_ms': e.get('duration_ms'),
                                'detail': e.get('detail'), 'error_code': e.get('error_code')}

    # 收尾：停本实例 + 恢复 madoka
    subprocess.run([sys.executable, os.path.join(ROOT, 'start_dev.py'), '--target', 'chatbox', '--stop', '--json'],
                   cwd=ROOT, env=env, capture_output=True, timeout=60, creationflags=CREATE_NO_WINDOW)
    time.sleep(1.0)
    restore = _restore_madoka_disabled()
    post_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}
    check('P3 external pids alive (post)', all(post_ext.values()), str(post_ext))

    hard = [c for c in checks if c['name'].startswith(('P0', 'P1', 'P2', 'P3 external', 'P3 runtime'))]
    state = 'PASS' if (all(c['ok'] for c in hard) and ready is not None) else (
        'DEGRADED' if all(c['ok'] for c in hard) else 'FAIL')
    result = {
        'status': state,
        'measurement': 'p5_click',
        'tag': TAG,
        'chatbox_ready_ms': next((e.get('elapsed_ms') for e in events if e.get('event') == 'chatbox_ready'), None),
        'prewarm_terminal': prewarm_terminal.get('event') if prewarm_terminal else None,
        'eureka_ready': bool(ready),
        'eureka_ready_evidence': ready.get('evidence_ref') if ready else None,
        'eureka_error': err,
        'steps': steps,
        'click': click_info,
        'restore_madoka': restore,
        'events_count': len(events),
        'checks': checks,
    }
    _write(result)
    return 0 if state in ('PASS', 'DEGRADED') else 1


if __name__ == '__main__':
    sys.exit(main())
