# -*- coding: utf-8 -*-
"""w4 readiness probe: verify detached parent returned fast + child is healthy + HSG 200.

Read-only observation (does not spawn dev, does not stop). Requires a prior detached launch.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def wait_ready(deadline_s):
    t0 = time.monotonic()
    last = None
    last_log = t0
    while time.monotonic() - t0 < deadline_s:
        pr = c.read_json(c.parent_result_path())
        st = c.read_json(c.state_path())
        sig = (bool(pr), (st or {}).get('status'), (st or {}).get('phase'))
        if sig != last:
            last = sig
            c.log(f'WAIT parent_result={bool(pr)} state_status={(st or {}).get("status")} '
                  f'phase={(st or {}).get("phase")}')
            last_log = time.monotonic()
        elif time.monotonic() - last_log > 5:
            c.log(f'HEARTBEAT waiting {time.monotonic() - t0:.0f}s '
                  f'status={(st or {}).get("status")} phase={(st or {}).get("phase")}')
            last_log = time.monotonic()
        if pr and pr.get('status') in ('ready', 'degraded') and st \
                and st.get('status') in ('ready', 'degraded'):
            return pr, st
        if pr and pr.get('status') in ('failed', 'timeout', 'stall'):
            raise AssertionError(
                f'start failed: status={pr.get("status")} error={pr.get("error")} '
                f'reason={pr.get("reason")}')
        time.sleep(0.3)
    raise TimeoutError(f'readiness not observed within {deadline_s}s')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeout', type=float, default=100.0)
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()

    pr, st = wait_ready(max(5.0, min(110.0, args.timeout)))
    ports = st.get('ports') or {}
    hsg = st.get('hsg') or {}
    elapsed_ms = pr.get('elapsedMs')
    if elapsed_ms is None:
        elapsed_ms = pr.get('durationMs')
    c.log(f'PARENT_RESULT status={pr.get("status")} elapsedMs={elapsed_ms} '
          f'pid={pr.get("pid")}')
    c.log(f'STATE status={st.get("status")} pid={st.get("pid")} ports={ports} hsg={hsg}')

    # Instrument self-check: we are observing the intended instance.
    assert int(st.get('offset')) == int(c.OFFSET), f'wrong offset: {st.get("offset")}'
    assert st.get('pid') and c.detached_alive(st.get('pid')), 'state pid not alive'

    if args.red:
        return c.red_assert_false(int(elapsed_ms or 0) < 0,
                                  'parent elapsedMs < 0')

    assert pr.get('pid') == st.get('pid'), 'parent/child pid mismatch'
    assert not c.detached_alive(pr.get('parent_pid')), 'parent still alive (did not return)'
    assert elapsed_ms is not None and 0 < int(elapsed_ms) <= 120000, \
        f'parent exceeded 120s or missing elapsed: {elapsed_ms}ms'
    assert st.get('status') in ('ready', 'degraded'), f'bad state: {st.get("status")}'
    assert c.port_listening(ports.get('vite')), 'vite not listening'
    assert any(c.port_listening(p) for p in (ports.get('api'), ports.get('api1'))), \
        'api not listening'
    assert c.port_listening(ports.get('bridge')), 'bridge not listening'
    hp = hsg.get('port')
    assert hp and c.hsg_summary_ok(hp), f'HSG summary not 200 on {hp}'
    assert hsg.get('status') in ('attached', 'ready'), f'HSG status {hsg.get("status")}'
    c.assert_baseline_unchanged('ready')
    c.log(f'PASS detached ready: {pr.get("durationMs")}ms, ports={ports}, '
          f'hsg={hsg.get("status")}@{hp}')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
    except (TimeoutError, OSError) as exc:
        print(f'FAIL {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
