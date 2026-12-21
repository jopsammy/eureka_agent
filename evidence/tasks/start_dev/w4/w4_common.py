# -*- coding: utf-8 -*-
"""w4 shared helpers for start_dev probes (test-only; code-level deadlines).

No product imports. All waits have explicit deadlines; no unbounded loops.
"""
import json
import os
import socket
import subprocess
import sys
import time

ROOT = r'D:\eureka_agent'
START_DEV = os.path.join(ROOT, 'start_dev.py')
W4 = os.path.join(ROOT, 'test_reports', 'start_dev', 'w4')
BASELINE = os.path.join(W4, 'baseline.json')
NO_WINDOW = 0x08000000 if os.name == 'nt' else 0
DETACHED = 0x00000008 if os.name == 'nt' else 0
NEW_GROUP = 0x00000200 if os.name == 'nt' else 0
OFFSET = '71'
OFFSET_DEFAULT = '72'
DEFAULT_HSG = 8779
OWNED_HSG = 8789
DEV_PORTS = (5244, 9404, 23404, 23405)
DEV72_PORTS = (5245, 9405, 23405, 23406)
SHARED_PORTS = (5232, 9392, 23392, 8770, 23336, 8779)


def vite_port(offset):
    return 5173 + int(offset)


def log(msg):
    print(msg, flush=True)


def port_listening(port, timeout=0.5):
    try:
        with socket.create_connection(('127.0.0.1', int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def http_ok(url, timeout=3):
    import urllib.request
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= int(r.status) < 300
    except Exception:
        return False


def hsg_summary_ok(port):
    return port_listening(port) and http_ok(f'http://127.0.0.1:{int(port)}/api/summary')


def owner(port):
    try:
        import psutil
        for c in psutil.net_connections(kind='inet'):
            if c.status == psutil.CONN_LISTEN and c.laddr and int(c.laddr.port) == int(port):
                return int(c.pid)
    except Exception:
        pass
    return None


def owners(ports):
    return {str(p): owner(p) for p in ports}


def state_path(offset=OFFSET):
    return os.path.join(ROOT, 'test_reports', 'instances', f'dev-{offset}',
                        'start_dev_state.json')


def parent_result_path(offset=OFFSET):
    return os.path.join(ROOT, 'test_reports', 'instances', f'dev-{offset}',
                        'start_dev_parent_result.json')


def read_json(path):
    try:
        with open(path, 'r', encoding='utf-8') as f:
            obj = json.load(f)
    except (OSError, ValueError):
        return None
    return obj if isinstance(obj, dict) else None


def reset_state_files(offset=OFFSET):
    """Test-side: remove previous round state/result so a launch cannot read stale outcomes."""
    removed = []
    for path in (state_path(offset), parent_result_path(offset)):
        try:
            os.remove(path)
            removed.append(path)
        except OSError:
            pass
    return removed


def env_for(offset=OFFSET, extra=None):
    env = dict(os.environ)
    env['EUREKA_SPECTRUM_OFFSET'] = str(offset)
    if extra:
        env.update({k: str(v) for k, v in extra.items()})
    return env


def run_start(args=None, offset=OFFSET, timeout=110, extra_env=None):
    argv = [sys.executable, START_DEV] + list(args or ['--json', '--no-kill', '--legacy-kernel'])
    proc = subprocess.run(
        argv, cwd=ROOT, env=env_for(offset, extra_env), capture_output=True,
        text=True, encoding='utf-8', errors='replace', timeout=timeout,
        creationflags=NO_WINDOW)
    payload = None
    for line in reversed((proc.stdout or '').splitlines()):
        line = line.strip()
        if line.startswith('{') and line.endswith('}'):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                continue
    return proc, payload


def spawn_detached(args=None, offset=OFFSET, extra_env=None, tag='launch'):
    out_dir = os.path.join(W4, 'evidence', 'launch')
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, f'{tag}.out.log')
    err_path = os.path.join(out_dir, f'{tag}.err.log')
    argv = [sys.executable, START_DEV] + list(
        args or ['--json', '--no-kill', '--legacy-kernel'])
    out_f = open(out_path, 'ab')
    err_f = open(err_path, 'ab')
    try:
        proc = subprocess.Popen(
            argv, cwd=ROOT, env=env_for(offset, extra_env),
            stdin=subprocess.DEVNULL, stdout=out_f, stderr=err_f,
            close_fds=True, creationflags=DETACHED | NEW_GROUP | NO_WINDOW)
    finally:
        out_f.close()
        err_f.close()
    return proc.pid, out_path, err_path


def wait_until(predicate, deadline_s, step_s=0.5, label='condition'):
    t0 = time.monotonic()
    while True:
        if time.monotonic() - t0 > deadline_s:
            raise TimeoutError(f'{label} not met within {deadline_s}s')
        if predicate():
            return True
        time.sleep(step_s)


def load_baseline():
    data = read_json(BASELINE)
    if not data:
        raise AssertionError('baseline.json missing; run capture_baseline.py first')
    return data


def assert_baseline_unchanged(label='baseline'):
    base = load_baseline()
    now = owners(SHARED_PORTS)
    problems = []
    for port, pid in base.get('owners', {}).items():
        if now.get(port) != pid:
            problems.append(f'{port}: {pid} -> {now.get(port)}')
    assert not problems, f'{label} shared owners changed: {problems}; now={now}'
    log(f'BASELINE_OK {label} {now}')


def detached_alive(pid):
    try:
        import psutil
        return psutil.pid_exists(int(pid))
    except Exception:
        return False


def kill_own_tree(pid):
    if not pid:
        return
    subprocess.run(['taskkill', '/PID', str(int(pid)), '/T', '/F'],
                   capture_output=True, creationflags=NO_WINDOW)


def red_assert_false(expr_result, what):
    try:
        assert expr_result, f'counterfactual unexpectedly true: {what}'
    except AssertionError:
        log(f'RED_CONFIRMED {what}')
        return 0
    log(f'RED_NOT_CONFIRMED {what}')
    return 1
