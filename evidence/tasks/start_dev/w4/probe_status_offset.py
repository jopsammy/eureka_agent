# -*- coding: utf-8 -*-
"""w4 status/offset contract: --status is read-only and offset-addressable.

- EUREKA_SPECTRUM_OFFSET=59 --status --json -> tag=dev-59, offset=59, healthy, source=runtime_ports
- default --status --json -> tag=dev-default, absent (stale runtime_ports must not resurrect)
- no file mtime/size changes; shared surface untouched.
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c

RP59 = os.path.join(c.ROOT, 'test_reports', 'runtime_ports_dev-59.json')
RPDEFAULT = os.path.join(c.ROOT, 'test_reports', 'runtime_ports.json')


def fingerprint(path):
    try:
        return (os.path.getmtime(path), os.path.getsize(path))
    except OSError:
        return None


def run_status(offset):
    env = dict(os.environ)
    if offset is None:
        env.pop('EUREKA_SPECTRUM_OFFSET', None)
    else:
        env['EUREKA_SPECTRUM_OFFSET'] = str(offset)
    proc = subprocess.run(
        [sys.executable, c.START_DEV, '--status', '--json'], cwd=c.ROOT, env=env,
        capture_output=True, text=True, encoding='utf-8', errors='replace',
        timeout=60, creationflags=c.NO_WINDOW)
    payload = None
    for line in reversed((proc.stdout or '').splitlines()):
        line = line.strip()
        if line.startswith('{'):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                pass
    return proc, payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    fp_before = {p: fingerprint(p) for p in (RP59, RPDEFAULT, c.state_path('59'))}

    proc59, p59 = run_status(59)
    proc0, p0 = run_status(None)
    c.log(f'status59 rc={proc59.returncode} {p59}')
    c.log(f'status-default rc={proc0.returncode} {p0}')
    assert p59 is not None and p0 is not None, 'status did not emit JSON'

    if args.red:
        return c.red_assert_false(p59.get('status') == 'absent',
                                  'offset-59 status reported absent')

    assert p59.get('tag') == 'dev-59', f'tag={p59.get("tag")}'
    assert int(p59.get('offset')) == 59, f'offset={p59.get("offset")}'
    assert p59.get('state_source') == 'runtime_ports', \
        f'source={p59.get("state_source")}'
    assert p59.get('status') in ('healthy', 'running_degraded'), \
        f'status={p59.get("status")}'
    assert p59.get('ports', {}).get('vite') == 5232, f'ports={p59.get("ports")}'
    assert p59.get('ports', {}).get('api') == 23392, f'ports={p59.get("ports")}'
    assert p0.get('tag') == 'dev-default', f'tag={p0.get("tag")}'
    assert p0.get('status') == 'absent', f'default status={p0.get("status")}'

    fp_after = {p: fingerprint(p) for p in (RP59, RPDEFAULT, c.state_path('59'))}
    assert fp_before == fp_after, f'status modified files: {fp_before} -> {fp_after}'
    c.assert_baseline_unchanged('status-offset')
    c.log('PASS status offset contract: dev-59 visible via offset, default absent, read-only')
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
