# -*- coding: utf-8 -*-
"""w4 --force probe: explicit force cleans this instance's occupied port, then starts.

Uses EUREKA_START_DEV_TEST_FAIL_DEV=1 so the post-cleanup start fails fast (light, no electron).
Green: dummy killed, explicit failed state (dev hook), ports free, shared intact.
Red: counterfactual "dummy survived --force" must fail.
"""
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

        proc, payload = c.run_start(
            args=['--json', '--force', '--legacy-kernel'], timeout=110,
            extra_env={'EUREKA_START_DEV_TEST_FAIL_DEV': '1'})
        c.log(f'force rc={proc.returncode} payload={payload}')
        assert payload is not None, f'no JSON; stderr={proc.stderr[-500:]}'

        if args.red:
            return c.red_assert_false(c.detached_alive(dummy.pid),
                                      'foreign listener survived --force cleanup')

        assert not c.detached_alive(dummy.pid), '--force did not clean the occupied port'
        assert payload.get('status') == 'failed', f'status={payload.get("status")}'
        assert 'dev exited' in str(payload.get('error') or ''), \
            f'error={payload.get("error")}'
        for p in c.DEV_PORTS:
            assert not c.port_listening(p), f'orphan listener {p}'
        c.assert_baseline_unchanged('force-cleanup')
        c.log('PASS --force: occupied port cleaned, explicit failure, no orphan, shared intact')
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
