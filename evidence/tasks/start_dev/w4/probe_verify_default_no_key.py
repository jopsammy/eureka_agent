# -*- coding: utf-8 -*-
"""w4 verify: DEFAULT no-key start is degraded (not failed), dev/UI up, no key injected.

Checks offset 72 (default command, no --legacy-kernel):
  - parent returned < 120s; state ready/degraded (expect degraded)
  - provider.status=absent, credential_present=false; warnings visible
  - dev vite/api/bridge up; HSG /api/summary 200
  - kernel: reused 23336 (healthy) or honest failed status (cold-start case)
  - child + dev env: no DEEPSEEK_API_KEY, EUREKA_PROVIDER_ABSENT=1
  - shared dev-59 baseline unchanged
"""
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
    pr = st = None
    while time.monotonic() - t0 < min(110.0, max(5.0, args.timeout)):
        pr = c.read_json(c.parent_result_path(c.OFFSET_DEFAULT))
        st = c.read_json(c.state_path(c.OFFSET_DEFAULT))
        if pr and pr.get('status') in ('ready', 'degraded') and st \
                and st.get('status') in ('ready', 'degraded'):
            break
        if pr and pr.get('status') in ('failed', 'timeout', 'stall'):
            raise AssertionError(f'default no-key start failed: {pr.get("error") or pr.get("reason")}')
        if time.monotonic() - last_log > 5:
            c.log(f'HEARTBEAT waiting {time.monotonic() - t0:.0f}s '
                  f'status={(st or {}).get("status")} phase={(st or {}).get("phase")}')
            last_log = time.monotonic()
        time.sleep(0.3)
    else:
        raise TimeoutError('default no-key instance not ready in time')

    provider = st.get('provider') or {}
    ports = st.get('ports') or {}
    hsg = st.get('hsg') or {}
    kernel = st.get('kernel') or {}
    c.log(f'STATE status={st.get("status")} provider={provider} ports={ports}')
    c.log(f'KERNEL={kernel} HSG={hsg} warnings={st.get("warnings")}')

    if args.red:
        return c.red_assert_false(provider.get('status') == 'present',
                                  'provider-absent run reported provider present')

    assert int(st.get('offset')) == int(c.OFFSET_DEFAULT), f'offset={st.get("offset")}'
    assert st.get('status') == 'degraded', f'expected degraded, got {st.get("status")}'
    assert provider.get('status') == 'absent', f'provider={provider}'
    assert provider.get('credential_present') is False, f'provider={provider}'
    assert any('provider' in w for w in (st.get('warnings') or [])), \
        f'warnings={st.get("warnings")}'
    assert pr.get('elapsedMs') and pr['elapsedMs'] <= 120000, \
        f'parent elapsed={pr.get("elapsedMs")}'
    assert not c.detached_alive(pr.get('parent_pid')), 'parent did not return'
    assert c.port_listening(ports.get('vite')), 'vite not listening'
    assert any(c.port_listening(p) for p in (ports.get('api'), ports.get('api1'))), \
        'api not listening'
    assert c.port_listening(ports.get('bridge')), 'bridge not listening'
    assert hsg.get('port') and c.hsg_summary_ok(hsg['port']), 'HSG summary not 200'
    kstatus = kernel.get('status')
    assert kstatus in ('ready', 'failed'), f'kernel status={kstatus}'
    if kstatus == 'ready':
        assert kernel.get('port') == 23336, f'kernel port={kernel.get("port")}'
    else:
        c.log(f'KERNEL_UNAVAILABLE_UNDER_ABSENT {kernel.get("error")}')

    try:
        import psutil
        for pid in (st.get('pid'), (st.get('dev') or {}).get('pid')):
            if not pid:
                continue
            env = psutil.Process(int(pid)).environ()
            assert not env.get('DEEPSEEK_API_KEY'), f'key injected into pid {pid}'
            assert env.get('EUREKA_PROVIDER_ABSENT') == '1', \
                f'provider-absent marker missing for pid {pid}'
    except ImportError:
        c.log('WARN psutil missing; env check skipped')

    c.assert_baseline_unchanged('default-no-key')
    c.log('PASS default no-key: degraded (dev/UI up, HSG 200, model unavailable, no key injected)')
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
