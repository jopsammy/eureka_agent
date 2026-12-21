# -*- coding: utf-8 -*-
"""w4 alive-but-unhealthy probe: preserve scene, do not spawn a second same-tag child.

Builds a synthetic state whose pid is a live dummy but whose core ports are not listening.
Expected: default start returns status=unhealthy/exit 1, dummy stays alive, no new child.
"""
import argparse
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    c.reset_state_files()
    dummy = subprocess.Popen(
        [sys.executable, '-c', 'import time; time.sleep(60)'],
        cwd=c.ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, creationflags=c.NO_WINDOW)
    try:
        now = time.strftime('%Y-%m-%dT%H:%M:%S')
        state = {
            'schema': 'eureka-start-dev-state/v1', 'tag': 'dev-71', 'offset': 71,
            'status': 'ready', 'phase': 'ports_ready', 'pid': dummy.pid,
            'child_pid': dummy.pid, 'parent_pid': 0, 'detached': True,
            'startedAt': now, 'updatedAt': now,
            'ports': {'vite': 5244, 'cdp': 9404, 'api': 23404, 'api1': 23405,
                      'kernel': None, 'bridge': 8770},
            'bridge': {'port': 8770, 'owned': False, 'pid': None, 'mode': 'shared-attach'},
            'kernel': {'backend': 'opencode', 'port': None, 'owned': False},
            'hsg': {'port': 8779, 'status': 'attached', 'owned': False},
            'logs': {}, 'warnings': [], 'error': None,
        }
        os.makedirs(os.path.dirname(c.state_path()), exist_ok=True)
        with open(c.state_path(), 'w', encoding='utf-8') as f:
            json.dump(state, f, ensure_ascii=False, indent=2)
        time.sleep(0.5)

        proc, payload = c.run_start(args=['--json', '--no-kill', '--legacy-kernel'], timeout=60)
        c.log(f'alive-unhealthy rc={proc.returncode} payload={payload}')
        assert payload is not None, f'no JSON; stderr={proc.stderr[-500:]}'

        if args.red:
            return c.red_assert_false(payload.get('status') in ('ready', 'already_running'),
                                      'alive-but-unhealthy reported ready/already_running')

        assert proc.returncode == 1, f'exit {proc.returncode}'
        assert payload.get('status') == 'unhealthy', f'status={payload.get("status")}'
        assert payload.get('reason') == 'instance_alive_unhealthy', \
            f'reason={payload.get("reason")}'
        assert c.detached_alive(dummy.pid), 'existing pid was killed (scene not preserved)'
        st = c.read_json(c.state_path())
        assert st and st.get('pid') == dummy.pid, 'state pid changed (new child spawned?)'
        assert st.get('status') == 'ready', f'state mutated: {st.get("status")}'
        for p in c.DEV_PORTS:
            assert not c.port_listening(p), f'new child started on {p}'
        c.assert_baseline_unchanged('alive-unhealthy')
        c.log('PASS alive-but-unhealthy: explicit fail, scene preserved, no second child')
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
