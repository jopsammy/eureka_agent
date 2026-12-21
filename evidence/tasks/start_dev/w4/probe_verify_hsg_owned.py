# -*- coding: utf-8 -*-
"""w4 owned-HSG probe: state.hsg.owned=true, /api/summary 200, actual bridge port on cmdline."""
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
        raise TimeoutError('owned-HSG instance not ready in time')

    hsg = st.get('hsg') or {}
    bridge = st.get('bridge') or {}
    c.log(f'STATE hsg={hsg} bridge={bridge} parent={pr.get("status")}')

    if args.red:
        return c.red_assert_false(str(hsg.get('bridgeUrl') or '').endswith('8781'),
                                  'HSG bridgeUrl ends with old fixed port 8781')

    assert hsg.get('owned') is True, 'HSG not owned'
    assert int(hsg.get('port') or 0) == c.OWNED_HSG, f'HSG port {hsg.get("port")}'
    assert c.detached_alive(hsg.get('pid')), 'owned HSG pid not alive'
    assert c.hsg_summary_ok(c.OWNED_HSG), 'owned HSG /api/summary not 200'
    assert str(hsg.get('bridgeUrl') or '').endswith(f':{bridge.get("port")}'), \
        f'HSG bridgeUrl {hsg.get("bridgeUrl")} != actual bridge {bridge.get("port")}'
    try:
        import psutil
        cmd = ' '.join(psutil.Process(int(hsg['pid'])).cmdline())
        c.log(f'HSG cmdline={cmd}')
        assert '--bridge-url' in cmd, 'HSG cmdline missing --bridge-url'
        assert f'127.0.0.1:{bridge.get("port")}' in cmd, \
            'HSG cmdline bridge-url != actual bridge port'
        assert f'--port {c.OWNED_HSG}' in cmd or f'--port={c.OWNED_HSG}' in cmd, \
            'HSG cmdline port mismatch'
    except ImportError:
        c.log('WARN psutil missing; cmdline check skipped')
    c.assert_baseline_unchanged('hsg-owned')
    c.log(f'PASS owned HSG: port={c.OWNED_HSG} bridge={bridge.get("port")} pid={hsg.get("pid")}')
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
