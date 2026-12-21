# -*- coding: utf-8 -*-
"""w4 failure-cleanup probe: injected dev early-exit => explicit fail, no orphans, ports free."""
import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    c.reset_state_files()
    pid, out_path, _ = c.spawn_detached(
        tag='fail-dev-red' if args.red else 'fail-dev-green',
        extra_env={'EUREKA_START_DEV_TEST_FAIL_DEV': '1'})
    c.log(f'LAUNCHED fail-dev parent={pid} red={args.red}')

    t0 = time.monotonic()
    last_log = t0
    pr = None
    while time.monotonic() - t0 < 60:
        pr = c.read_json(c.parent_result_path())
        if pr and pr.get('status') in ('failed', 'ready', 'degraded', 'timeout', 'stall'):
            break
        if time.monotonic() - last_log > 5:
            c.log(f'HEARTBEAT waiting {time.monotonic() - t0:.0f}s for parent result')
            last_log = time.monotonic()
        time.sleep(0.3)
    assert pr is not None, f'no parent result; out={out_path}'
    c.log(f'PARENT_RESULT status={pr.get("status")} error={pr.get("error")} '
          f'elapsedMs={pr.get("elapsedMs")}')

    if args.red:
        return c.red_assert_false(pr.get('status') in ('ready', 'degraded'),
                                  'injected dev failure reported ready')

    assert pr.get('status') == 'failed', f'expected failed, got {pr.get("status")}'
    assert 'dev exited' in str(pr.get('error') or ''), f'error={pr.get("error")}'
    # Cleanup settles shortly after the parent result; bounded wait.
    t1 = time.monotonic()
    while time.monotonic() - t1 < 30:
        if not any(c.port_listening(p) for p in c.DEV_PORTS) and not c.detached_alive(pid):
            break
        time.sleep(0.3)
    for p in c.DEV_PORTS:
        assert not c.port_listening(p), f'orphan listener on {p}'
    assert not c.detached_alive(pid), f'child {pid} still alive'
    st = c.read_json(c.state_path())
    assert st and st.get('status') == 'failed', f'state={st}'
    try:
        import psutil
        residue = []
        for proc in psutil.process_iter(['pid', 'cmdline']):
            cmd = ' '.join(proc.info.get('cmdline') or [])
            if 'dev-71' in cmd:
                residue.append((proc.info['pid'], cmd[:120]))
        assert not residue, f'residue: {residue}'
    except ImportError:
        pass
    c.assert_baseline_unchanged('failure-cleanup')
    c.log('PASS failure cleanup: explicit fail, ports free, no orphan, shared intact')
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
