# -*- coding: utf-8 -*-
"""w4 HSG-failure probe: dev continues degraded, HSG failure visible, no owned HSG orphan."""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--timeout', type=float, default=100.0)
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    t0 = time.monotonic()
    last_log = t0
    st = None
    pr = None
    while time.monotonic() - t0 < min(110.0, max(5.0, args.timeout)):
        pr = c.read_json(c.parent_result_path())
        st = c.read_json(c.state_path())
        if pr and pr.get('status') in ('ready', 'degraded') and st \
                and st.get('status') in ('ready', 'degraded'):
            break
        if pr and pr.get('status') in ('failed', 'timeout', 'stall'):
            raise AssertionError(f'start failed: {pr.get("error") or pr.get("reason")}')
        if time.monotonic() - last_log > 5:
            c.log(f'HEARTBEAT waiting {time.monotonic() - t0:.0f}s '
                  f'status={(st or {}).get("status")} phase={(st or {}).get("phase")}')
            last_log = time.monotonic()
        time.sleep(0.3)
    else:
        raise TimeoutError('HSG-failure instance not ready in time')

    hsg = st.get('hsg') or {}
    ports = st.get('ports') or {}
    c.log(f'STATE status={st.get("status")} hsg={hsg} warnings={st.get("warnings")}')

    if args.red:
        return c.red_assert_false(hsg.get('status') in ('ready', 'attached'),
                                  'HSG failure hook reported healthy HSG')

    assert st.get('status') == 'degraded', f'state status={st.get("status")}'
    assert hsg.get('status') == 'failed', f'hsg={hsg}'
    assert hsg.get('owned') is False, f'hsg owned={hsg.get("owned")}'
    assert not c.port_listening(c.OWNED_HSG), '8789 unexpectedly listening'
    assert any('FAIL_HSG' in w or '测试钩子' in w for w in (st.get('warnings') or [])), \
        f'warnings={st.get("warnings")}'
    assert c.port_listening(ports.get('vite')), 'dev vite not ready (dev should continue)'
    assert any(c.port_listening(p) for p in (ports.get('api'), ports.get('api1'))), \
        'dev api not ready'
    c.assert_baseline_unchanged('hsg-degraded')
    c.log('PASS HSG failure: degraded visible, dev continues, no owned HSG orphan')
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
