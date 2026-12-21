# -*- coding: utf-8 -*-
"""w4 duplicate probe: second start must be already_running and must not kill/restart."""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    ap.add_argument('--offset', default=c.OFFSET)
    args = ap.parse_args()
    st_before = c.read_json(c.state_path(args.offset))
    assert st_before and st_before.get('status') in ('ready', 'degraded'), \
        f'no healthy instance to duplicate: {st_before}'
    pid_before = st_before.get('pid')

    t0 = time.monotonic()
    proc, payload = c.run_start(timeout=90, offset=args.offset)
    elapsed = time.monotonic() - t0
    c.log(f'duplicate rc={proc.returncode} elapsed={elapsed:.2f}s payload={payload}')
    assert payload is not None, f'no JSON payload; stderr={proc.stderr[-500:]}'

    if args.red:
        return c.red_assert_false(payload.get('status') == 'restarted',
                                  'duplicate reported restarted')

    assert proc.returncode == 0, f'duplicate exit {proc.returncode}'
    assert payload.get('status') == 'already_running', \
        f'expected already_running, got {payload.get("status")}'
    assert payload.get('pid') == pid_before, \
        f'instance pid changed: {pid_before} -> {payload.get("pid")}'
    st_after = c.read_json(c.state_path(args.offset))
    assert st_after and st_after.get('pid') == pid_before, 'state pid changed'
    assert c.detached_alive(pid_before), 'original child no longer alive'
    assert elapsed < 30, f'duplicate path too slow: {elapsed:.2f}s'
    c.assert_baseline_unchanged('duplicate')
    c.log(f'PASS duplicate already_running in {elapsed:.2f}s, pid={pid_before} unchanged')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
    except Exception as exc:  # noqa: BLE001
        print(f'FAIL {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
