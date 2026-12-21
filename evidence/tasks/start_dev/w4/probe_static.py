# -*- coding: utf-8 -*-
"""w4 static probe: py_compile / --help / --status read-only.

Exit 0 = PASS (or RED_CONFIRMED with --red).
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
    py = sys.executable

    comp = subprocess.run([py, '-m', 'py_compile', c.START_DEV], cwd=c.ROOT,
                          capture_output=True, text=True, encoding='utf-8',
                          errors='replace', timeout=30,
                          creationflags=c.NO_WINDOW)
    c.log(f'py_compile rc={comp.returncode} stderr={comp.stderr[-300:]}')
    assert comp.returncode == 0, 'py_compile failed'

    help_proc = subprocess.run([py, c.START_DEV, '--help'], cwd=c.ROOT,
                               capture_output=True, text=True, encoding='utf-8',
                               errors='replace', timeout=30,
                               creationflags=c.NO_WINDOW)
    c.log(f'--help rc={help_proc.returncode}')
    assert help_proc.returncode == 0, '--help nonzero'
    for flag in ('--status', '--stop', '--foreground', '--detach', '--json',
                 '--require-provider'):
        assert flag in help_proc.stdout, f'--help missing {flag}'

    sp = c.state_path()
    before = None
    if os.path.isfile(sp):
        before = (os.path.getmtime(sp), os.path.getsize(sp))
    st = subprocess.run([py, c.START_DEV, '--status', '--json'], cwd=c.ROOT,
                        env=c.env_for(), capture_output=True, text=True,
                        encoding='utf-8', errors='replace', timeout=30,
                        creationflags=c.NO_WINDOW)
    payload = None
    for line in reversed((st.stdout or '').splitlines()):
        line = line.strip()
        if line.startswith('{'):
            try:
                payload = json.loads(line)
                break
            except ValueError:
                pass
    c.log(f'--status rc={st.returncode} payload={payload}')
    assert payload is not None, '--status did not emit JSON'
    assert payload.get('action') == 'status', 'unexpected action'
    if before is not None:
        after = (os.path.getmtime(sp), os.path.getsize(sp))
        assert after == before, f'--status modified state file: {before} -> {after}'
    else:
        assert not os.path.isfile(sp), '--status created a state file (must be read-only)'

    if args.red:
        return c.red_assert_false(help_proc.returncode != 0,
                                  'assert --help returned nonzero')
    c.log('PASS static probes (py_compile/help/status read-only)')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
    except subprocess.TimeoutExpired as exc:
        print(f'FAIL timeout {exc}', file=sys.stderr)
        raise SystemExit(1)
