# -*- coding: utf-8 -*-
"""w4 launch probe: start_dev detached launch, then exit immediately (DUT outside case tree).

This probe only proves the launch action happened; readiness is judged by verify_ready.py.
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    c.reset_state_files()

    if args.red:
        # Counterfactual: a blocking process must NOT have returned within 0.2s.
        blocker = subprocess.Popen(
            [sys.executable, '-c', 'import time; time.sleep(5)'], cwd=c.ROOT,
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, close_fds=True,
            creationflags=c.DETACHED | c.NEW_GROUP | c.NO_WINDOW)
        time.sleep(0.2)
        alive = c.detached_alive(blocker.pid)
        c.kill_own_tree(blocker.pid)
        return c.red_assert_false(not alive, 'blocking process returned within 0.2s')

    pid, out_path, err_path = c.spawn_detached(tag='detach-green')
    meta = {
        'launchedAt': time.strftime('%Y-%m-%dT%H:%M:%S'),
        'parentPid': pid, 'out': out_path, 'err': err_path,
        'offset': c.OFFSET, 'args': ['--json', '--no-kill', '--legacy-kernel'],
    }
    meta_path = os.path.join(c.W4, 'evidence', 'launch', 'launch_meta.json')
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    # Instrument self-check: the launch action really happened (PID alive at +0.8s).
    time.sleep(0.8)
    c.log(f'LAUNCHED parent={pid} alive={c.detached_alive(pid)} out={out_path}')
    assert c.detached_alive(pid), 'detached parent not alive right after spawn'
    c.log('PASS launch action (detached parent alive; probe exits before heavy boot)')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
