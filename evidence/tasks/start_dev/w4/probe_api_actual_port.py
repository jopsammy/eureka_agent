# -*- coding: utf-8 -*-
"""w4 API actual-port discovery: wait_api_ready must use runtime_ports actual port.

Function-level probe with a dummy listener on a non-candidate port (no dev start).
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c

HOLD = os.path.join(c.W4, 'probe_hold_port.py')
ACTUAL = 23550
BASE = 23404


def load_start_dev():
    import importlib.util
    spec = importlib.util.spec_from_file_location('start_dev_api_probe', c.START_DEV)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    dummy = subprocess.Popen(
        [sys.executable, HOLD, '--port', str(ACTUAL), '--seconds', '30'],
        cwd=c.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=c.NO_WINDOW)
    fd, rp = tempfile.mkstemp(suffix='.json')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'ports': {'api': ACTUAL}}, f)
        t0 = time.monotonic()
        while time.monotonic() - t0 < 10 and not c.port_listening(ACTUAL):
            time.sleep(0.2)
        assert c.port_listening(ACTUAL), 'dummy actual API port not listening'
        m = load_start_dev()
        got = m.wait_api_ready({'api': BASE}, 5.0, 'probe', rp_path=rp)
        c.log(f'wait_api_ready returned {got} (base={BASE}, actual={ACTUAL})')
        if args.red:
            return c.red_assert_false(got == BASE,
                                      'wait_api_ready returned only the base candidate')
        assert got == ACTUAL, f'expected actual {ACTUAL}, got {got}'
        c.log('PASS API actual-port discovery via runtime_ports')
        return 0
    finally:
        try:
            os.remove(rp)
        except OSError:
            pass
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
