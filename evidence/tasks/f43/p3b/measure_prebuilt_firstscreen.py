# -*- coding: utf-8 -*-
"""f43 P3b · prebuilt Step1 measurement via the app's own first-screen log.

WHY: In prebuilt (`electron-vite preview`, NODE_ENV=production) the official
`chatbox_ready` observation is dead by design:
  - CDP remote-debugging switch is dev-gated  (src/main/index.ts: isDev)
  - LoggerService console/stdout is dev-gated  (LoggerService.ts: if (isDev))
  - start_dev  additionally sets ELECTRON_NO_ATTACH_CONSOLE=1
The *same* strict first-screen gate still fires and is written to the app log
(process=renderer, module=bb-probe, marker=first-screen-interactive). This probe
reads that line as a second evidence source, so prebuilt Step1 is measurable
without touching source.

One invocation = one prebuilt chatbox launch at offset 0. Launch via start_dev
--detach (same lifecycle/ports/cleanup), poll the app log for the NEW
`first-screen-interactive` line, record launch->ready wall, stop the instance.

Runs via test_reports/_harness/test_entry_adapter.py. Writes TEST_WALL_CASE_RESULT_FILE.
"""
from __future__ import annotations

import ctypes
import datetime as _dt
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0

DEADLINE_S = float(os.environ.get('F43_PREBUILT_READY_DEADLINE_S', '90'))
TAG = os.environ.get('F43_CHATBOX_TAG', 'dev-default')
CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json')
EXTERNAL_PIDS = [int(x) for x in os.environ.get('F43_EXTERNAL_PIDS', '25248,26840').split(',')
                 if x.strip().isdigit()]
MARKER = 'first-screen-interactive'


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
        return False


def _app_log_path():
    base = os.path.join(os.environ.get('APPDATA', os.path.expanduser('~\\AppData\\Roaming')), 'EurekaAgent')
    day = _dt.datetime.now().strftime('%Y-%m-%d')
    return os.path.join(base, 'logs', 'app.%s.log' % day)


def _read_segment(path, start):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            fh.seek(0, os.SEEK_END)
            end = fh.tell()
            if end <= start:
                return '', end
            fh.seek(start)
            return fh.read(end - start), end
    except OSError:
        return '', start


def _parse_line(line):
    line = line.strip()
    if not line.startswith('{'):
        return None
    try:
        return json.loads(line)
    except ValueError:
        return None


def _find_ready(seg, launch_epoch):
    """Return (obj, iso_ts) of a NEW first-screen-interactive line after launch."""
    found = None
    for line in seg.splitlines():
        if MARKER not in line:
            continue
        o = _parse_line(line)
        if not o:
            continue
        msg = str(o.get('message', ''))
        if 'module-top' not in msg or MARKER not in msg:
            continue
        ts = str(o.get('timestamp', ''))
        try:
            ep = time.mktime(time.strptime(ts, '%Y-%m-%d %H:%M:%S'))
        except ValueError:
            ep = launch_epoch
        if ep < launch_epoch - 3:
            continue
        found = (o, ts)
    return found


def _stop():
    try:
        subprocess.run([sys.executable, os.path.join(ROOT, 'start_dev.py'),
                        '--target', 'chatbox', '--stop', '--json'], cwd=ROOT,
                       capture_output=True, timeout=90, creationflags=CREATE_NO_WINDOW)
    except Exception:  # noqa: BLE001
        pass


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
        _write({'status': 'BLOCKED', 'reason': 'resource_avail_low', 'checks': checks, 'avail_mb': avail})
        return 0

    log_path = _app_log_path()
    try:
        start = os.path.getsize(log_path)
    except OSError:
        start = 0

    env = dict(os.environ)
    env.pop('EUREKA_SPECTRUM_OFFSET', None)
    env['EUREKA_RENDERER'] = 'prebuilt'
    env['EUREKA_TARGET'] = 'chatbox'
    env['F43_CHATBOX_TAG'] = TAG

    launch_wall = _dt.datetime.now()
    t0 = time.monotonic()
    launcher_out = os.path.join(os.path.dirname(CASE_RESULT) or '.', 'launcher_%d.out' % os.getpid())
    lf = open(launcher_out, 'w', encoding='utf-8', errors='replace')
    proc = subprocess.Popen(
        [sys.executable, os.path.join(ROOT, 'start_dev.py'), '--target', 'chatbox',
         '--renderer', 'prebuilt', '--detach', '--json', '--allow-no-provider', '--no-cui'],
        cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT,
        creationflags=CREATE_NO_WINDOW)
    ready = None
    seg_all = ''
    try:
        deadline = t0 + DEADLINE_S
        while time.monotonic() < deadline:
            seg, start = _read_segment(log_path, start)
            if seg:
                seg_all += seg
                ready = _find_ready(seg, launch_wall.timestamp())
                if ready:
                    break
            if proc.poll() is not None:
                # launcher exited early (failure) -> one last read then stop
                seg, start = _read_segment(log_path, start)
                seg_all += seg
                ready = _find_ready(seg, launch_wall.timestamp())
                break
            time.sleep(0.2)
    finally:
        detect_ms = int((time.monotonic() - t0) * 1000)
        _stop()
        try:
            if proc.poll() is None:
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                               capture_output=True, timeout=20, creationflags=CREATE_NO_WINDOW)
        except Exception:  # noqa: BLE001
            pass
        lf.close()

    post_ext = {p: _pid_alive(p) for p in EXTERNAL_PIDS}

    if not ready:
        check('P1 first-screen-interactive observed', False,
              'not observed in %ss; detect_ms=%d' % (DEADLINE_S, detect_ms))
        _write({'status': 'FAIL', 'reason': 'first_screen_not_observed', 'measurement': 'prebuilt_file_firstscreen',
                'tag': TAG, 'wall_ms': None, 'detect_ms': detect_ms, 'checks': checks,
                'externals': {'pre': pre_ext, 'post': post_ext}})
        return 1

    obj, ts = ready
    msg = str(obj.get('message', ''))
    # Extract embedded JSON payload from the message string.
    payload = {}
    try:
        payload = json.loads(msg[msg.index('{'):msg.rindex('}') + 1])
    except (ValueError, IndexError):
        payload = {}
    has_input = bool(payload.get('hasInput'))
    recent_lt = payload.get('recentLongTaskMs')
    strict = payload.get('strict')
    is_ready = str(payload.get('reason', '')) == MARKER

    check('P1 first-screen-interactive observed', True, 'app_ts=%s detect_ms=%d' % (ts, detect_ms))
    check('P1 renderer interactive (hasInput + strict + reason)', bool(has_input) and is_ready,
          'hasInput=%s strict=%s reason=%s' % (has_input, strict, payload.get('reason')))
    check('P1 no recent longtask (>=50ms)', (recent_lt is None) or (float(recent_lt) < 50),
          'recentLongTaskMs=%s' % recent_lt)
    check('P3 external pids alive (post)', all(post_ext.values()), str(post_ext))

    launch_ep = launch_wall.timestamp()
    # phase timestamps from the appended log (second precision)
    phases = {}
    for line in seg_all.splitlines():
        o = _parse_line(line)
        if not o:
            continue
        ts2 = str(o.get('timestamp', ''))
        try:
            ep = time.mktime(time.strptime(ts2, '%Y-%m-%d %H:%M:%S'))
        except ValueError:
            continue
        m = str(o.get('message', ''))
        if m == 'Starting migration check...' and 'migration_check_s' not in phases:
            phases['migration_check_s'] = round(ep - launch_ep, 1)
        if m == 'API Server started successfully' and 'api_started_s' not in phases:
            phases['api_started_s'] = round(ep - launch_ep, 1)
        if MARKER in m and 'renderer_ready_s' not in phases:
            phases['renderer_ready_s'] = round(ep - launch_ep, 1)
    phases['vite'] = 'skip(prebuilt)'
    phases['app_eval_to_ready_ms'] = payload.get('elapsedMs')

    ok = all(c['ok'] for c in checks)
    result = {
        'status': 'PASS' if ok else 'FAIL',
        'measurement': 'prebuilt_file_firstscreen',
        'note': 'second evidence source: app-log strict first-screen gate (chatbox_ready plumbing is dev-gated in prebuilt)',
        'tag': TAG,
        'wall_ms': detect_ms,
        'app_ts': ts,
        'launch_wall': launch_wall.isoformat(timespec='milliseconds'),
        'bbprobe': {k: payload.get(k) for k in
                    ('marker', 'reason', 'hasInput', 'hasHomeShell', 'hasAgentShell', 'recentLongTaskMs',
                     'inputVisibleMs', 'elapsedMs', 'strict', 'frameCount')},
        'phases': phases,
        'checks': checks,
        'externals': {'pre': pre_ext, 'post': post_ext},
    }
    _write(result)
    return 0 if ok else 1


def _write(result):
    try:
        with open(CASE_RESULT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    sys.exit(main())
