# -*- coding: utf-8 -*-
"""w4 occupied-port probe: default must fail explicitly and keep the foreign listener alive."""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c

HOLD = os.path.join(c.W4, 'probe_hold_port.py')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    ap.add_argument('--default-mode', action='store_true',
                    help='omit --no-kill to exercise the default occupied-port branch')
    args = ap.parse_args()
    c.reset_state_files()
    dummy = subprocess.Popen(
        [sys.executable, HOLD, '--port', '5244', '--seconds', '45'],
        cwd=c.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=c.NO_WINDOW)
    try:
        t0 = time.monotonic()
        while time.monotonic() - t0 < 10 and not c.port_listening(5244):
            time.sleep(0.2)
        assert c.port_listening(5244), 'dummy failed to bind 5244'
        c.log(f'DUMMY listening on 5244 pid={dummy.pid}')

        start_args = ['--json', '--legacy-kernel']
        if not args.default_mode:
            start_args.insert(1, '--no-kill')
        proc, payload = c.run_start(args=start_args, timeout=90)
        c.log(f'start rc={proc.returncode} payload={payload}')
        assert payload is not None, f'no JSON; stderr={proc.stderr[-500:]}'

        if args.red:
            return c.red_assert_false(not c.detached_alive(dummy.pid),
                                      'occupied-port run killed the foreign listener')

        assert proc.returncode == 1, f'expected exit 1, got {proc.returncode}'
        assert payload.get('status') == 'failed', f'status={payload.get("status")}'
        assert 'ports occupied' in str(payload.get('error') or ''), \
            f'error={payload.get("error")}'
        assert c.detached_alive(dummy.pid), 'foreign listener was killed (scene not preserved)'
        c.assert_baseline_unchanged('occupied-port')
        c.log('PASS occupied-port: explicit fail, foreign listener preserved')
        return 0
    finally:
        c.kill_own_tree(dummy.pid)
        try:
            dummy.wait(timeout=5)
        except Exception:
            pass


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:  # noqa: BLE001
        print(f'FAIL {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
