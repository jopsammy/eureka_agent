# -*- coding: utf-8 -*-
"""f43 P3 · prebuilt 官方通道 Step1 批量测量（经 test_entry_adapter.py 执行）。

每个样本 = 一次官方 `test_f43_chatbox_step1.py`（start_dev --target chatbox --detach
--json，EUREKA_RENDERER=prebuilt）；PASS 判据完全由官方探针给出（runtime `chatbox_ready`
+ launcher 返回 + 未起 kernel/bridge + 外部共享核/桥存活）。本脚本只做 N 次采样与统计。

n = env `F43_P3_N`（默认 5；单案 ≤120s 内建样本数）。整轮多案聚合由 P3 报告复算。
"""
from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
PROBE = os.path.join(ROOT, 'test_reports', 'f43', 'p0', 'test_f43_chatbox_step1.py')
CASE_RESULT = os.environ.get('TEST_WALL_CASE_RESULT_FILE', 'case_result.json')
PROGRESS = os.environ.get('TEST_WALL_PROGRESS_FILE', '')
N = max(1, int(os.environ.get('F43_P3_N', '5')))
SAMPLE_TIMEOUT_S = float(os.environ.get('F43_P3_SAMPLE_TIMEOUT_S', '95'))
CASE_DEADLINE_S = float(os.environ.get('F43_P3_CASE_DEADLINE_S', '108'))
SETTLE_TIMEOUT_S = float(os.environ.get('F43_P3_SETTLE_TIMEOUT_S', '15'))
CREATE_NO_WINDOW = 0x08000000 if os.name == 'nt' else 0


def _progress(msg):
    if not PROGRESS:
        return
    try:
        with open(PROGRESS, 'a', encoding='utf-8') as fh:
            fh.write('[p3] %s %s\n' % (time.strftime('%H:%M:%S'), msg))
            fh.flush()
    except OSError:
        pass


def _port_listening(port):
    import socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(0.3)
    try:
        return sock.connect_ex(('127.0.0.1', int(port))) == 0
    except OSError:
        return False
    finally:
        try:
            sock.close()
        except OSError:
            pass


def _wait_released(ports=(5173, 9333, 23333), timeout_s=SETTLE_TIMEOUT_S):
    """上个样本退出后等端口释放，避免连续启动撞 single-instance/端口残留（诚实失败排除）。"""
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not any(_port_listening(p) for p in ports):
            return True
        time.sleep(0.4)
    return not any(_port_listening(p) for p in ports)


def _percentile(sorted_vals, q):
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return float(sorted_vals[0])
    pos = (len(sorted_vals) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return float(sorted_vals[lo] * (1 - frac) + sorted_vals[hi] * frac)


def _bootstrap_ci_median(vals, rounds=2000, seed=43):
    if len(vals) < 2:
        return None
    rnd = random.Random(seed)
    medians = []
    n = len(vals)
    for _ in range(rounds):
        medians.append(statistics.median(vals[rnd.randrange(n)] for _ in range(n)))
    medians.sort()
    return [_percentile(medians, 0.025), _percentile(medians, 0.975)]


def main():
    out_dir = os.path.dirname(CASE_RESULT) or '.'
    os.makedirs(out_dir, exist_ok=True)
    samples = []
    failures = []
    t0 = time.monotonic()
    for i in range(N):
        if time.monotonic() - t0 > CASE_DEADLINE_S:
            failures.append({'index': i, 'reason': 'case_deadline_before_sample'})
            break
        if i > 0:
            _wait_released()
        _progress('sample %d/%d starting' % (i + 1, N))
        sample_path = os.path.join(out_dir, 'sample_%02d.json' % i)
        env = dict(os.environ)
        env['EUREKA_RENDERER'] = 'prebuilt'
        env['TEST_WALL_CASE_RESULT_FILE'] = sample_path
        env.setdefault('F43_CHATBOX_DEADLINE_S', '40')
        started = time.monotonic()
        try:
            proc = subprocess.run(
                [sys.executable, PROBE], cwd=ROOT, env=env,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=SAMPLE_TIMEOUT_S, creationflags=CREATE_NO_WINDOW)
            rc = proc.returncode
        except subprocess.TimeoutExpired:
            rc = -9
        elapsed = round(time.monotonic() - started, 2)
        data = {}
        try:
            with open(sample_path, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
        except (OSError, ValueError):
            data = {}
        status = data.get('status')
        wall = data.get('wall_ms')
        _progress('sample %d/%d done status=%s wall_ms=%s' % (i + 1, N, status, wall))
        if status == 'PASS' and isinstance(wall, (int, float)):
            samples.append(float(wall))
        else:
            failures.append({'index': i, 'rc': rc, 'elapsed_s': elapsed,
                             'status': status, 'reason': data.get('reason'),
                             'sample': sample_path})

    vals = sorted(samples)
    stats = {
        'n': len(vals),
        'p50_ms': _percentile(vals, 0.50),
        'p95_ms': _percentile(vals, 0.95),
        'mean_ms': round(statistics.mean(vals), 1) if vals else None,
        'std_ms': round(statistics.pstdev(vals), 1) if len(vals) > 1 else None,
        'min_ms': vals[0] if vals else None,
        'max_ms': vals[-1] if vals else None,
        'bootstrap95_ci_median_ms': _bootstrap_ci_median(vals),
        'samples_ms': vals,
    }
    ok = len(vals) == N and not failures
    result = {
        'status': 'PASS' if ok else 'FAIL',
        'measurement': 'prebuilt_official_chatbox_step1',
        'channel': 'official (runtime chatbox_ready via start_dev observation)',
        'n_requested': N,
        'n_pass': len(vals),
        'failures': failures,
        'stats': stats,
    }
    try:
        with open(CASE_RESULT, 'w', encoding='utf-8') as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    print(json.dumps(result, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
