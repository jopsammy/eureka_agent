# -*- coding: utf-8 -*-
"""f43 P5 · Step1/预热 批量测量（调用 test_p5_integration.py 逐次，汇总 p50/p95/CI）。

用法: python run_batch.py --n 7 --start 1 --out batch1.json
每轮 ≤300s；单次调用是本轮的一个样本。
"""
from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
HARNESS = os.path.join(HERE, 'test_p5_integration.py')


def bootstrap_ci_median(values, iters=2000, seed=12345):
    if len(values) < 3:
        return [None, None]
    import random
    rnd = random.Random(seed)
    meds = []
    n = len(values)
    for _ in range(iters):
        sample = [values[rnd.randrange(n)] for _ in range(n)]
        meds.append(statistics.median(sample))
    meds.sort()
    lo = meds[int(0.025 * iters)]
    hi = meds[int(0.975 * iters) - 1]
    return [round(lo, 1), round(hi, 1)]


def pctl(values, p):
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    k = (len(s) - 1) * p
    f = int(k)
    c = min(f + 1, len(s) - 1)
    if f == c:
        return s[f]
    return s[f] + (s[c] - s[f]) * (k - f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--n', type=int, default=7)
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--out', default=os.path.join(HERE, 'batch.json'))
    ap.add_argument('--deadline', type=float, default=110)
    a = ap.parse_args()

    samples = []
    failures = []
    for i in range(a.start, a.start + a.n):
        tag = 'p5step1b%d' % i
        run_dir = os.path.join(HERE, 'batch_runs', tag)
        os.makedirs(run_dir, exist_ok=True)
        env = dict(os.environ)
        env.update({
            'F43_P5_TAG': tag,
            'F43_P5_RUN_DIR': run_dir,
            'TEST_WALL_CASE_RESULT_FILE': os.path.join(run_dir, 'case_result.json'),
            'F43_P5_DEADLINE_S': str(a.deadline),
        })
        t0 = time.monotonic()
        try:
            subprocess.run([sys.executable, HARNESS], cwd=HERE, env=env, timeout=a.deadline + 90,
                           capture_output=True, text=True, encoding='utf-8', errors='replace',
                           creationflags=0x08000000 if os.name == 'nt' else 0)
        except subprocess.TimeoutExpired:
            failures.append({'i': i, 'reason': 'harness_timeout'})
            continue
        elapsed = round(time.monotonic() - t0, 1)
        path = os.path.join(run_dir, 'case_result.json')
        try:
            with open(path, 'r', encoding='utf-8') as fh:
                result = json.load(fh)
        except (OSError, ValueError):
            failures.append({'i': i, 'reason': 'no_case_result', 'elapsed': elapsed})
            continue
        row = {
            'i': i,
            'status': result.get('status'),
            'chatbox_ready_ms': result.get('chatbox_ready_ms'),
            'prewarm_terminal': result.get('prewarm_terminal'),
            'launcher_wall_ms': result.get('launcher_wall_ms'),
            'steps': result.get('steps'),
            'elapsed': elapsed,
        }
        samples.append(row)
        print(json.dumps(row, ensure_ascii=False), flush=True)

    cb = [s['chatbox_ready_ms'] for s in samples if isinstance(s.get('chatbox_ready_ms'), (int, float))]
    prewarm_ok = [s for s in samples if s.get('prewarm_terminal') == 'prewarm_done']
    prewarm_total = [sum((s.get('steps') or {}).get(k, {}).get('duration_ms') or 0 for k in
                         ('kernel', 'bridge', 'api', 'models', 'agent')) for s in prewarm_ok]
    summary = {
        'n_requested': a.n,
        'n_samples': len(samples),
        'n_failures': len(failures),
        'failures': failures,
        'step1_chatbox_ready': {
            'n': len(cb),
            'p50': round(pctl(cb, 0.50), 1) if cb else None,
            'p95': round(pctl(cb, 0.95), 1) if cb else None,
            'mean': round(statistics.mean(cb), 1) if cb else None,
            'std': round(statistics.pstdev(cb), 1) if len(cb) > 1 else None,
            'ci95_median': bootstrap_ci_median(cb),
            'min': min(cb) if cb else None,
            'max': max(cb) if cb else None,
        },
        'prewarm_done_total_ms': {
            'n': len(prewarm_total),
            'p50': round(pctl(prewarm_total, 0.50), 1) if prewarm_total else None,
            'p95': round(pctl(prewarm_total, 0.95), 1) if prewarm_total else None,
        },
        'samples': samples,
    }
    with open(a.out, 'w', encoding='utf-8') as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print('SUMMARY ' + json.dumps({k: summary[k] for k in
                                   ('n_samples', 'n_failures', 'step1_chatbox_ready', 'prewarm_done_total_ms')},
                                  ensure_ascii=False))


if __name__ == '__main__':
    main()
