# -*- coding: utf-8 -*-
"""w4 launch probe: DEFAULT command with provider absent (offset 72, no --legacy-kernel).

Spawns detached, exits immediately; readiness/absent semantics judged by verify_default_no_key.py.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    args = ap.parse_args()
    c.reset_state_files(c.OFFSET_DEFAULT)
    if args.red:
        return c.red_assert_false(c.port_listening(c.vite_port(c.OFFSET_DEFAULT)),
                                  'default-no-key vite already listening before launch')
    pid, out_path, err_path = c.spawn_detached(
        args=['--json', '--no-kill'], offset=c.OFFSET_DEFAULT, tag='default-no-key')
    meta = {'parentPid': pid, 'out': out_path, 'err': err_path,
            'offset': c.OFFSET_DEFAULT, 'args': ['--json', '--no-kill']}
    meta_path = os.path.join(c.W4, 'evidence', 'launch', 'default_no_key_meta.json')
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    time.sleep(0.8)
    c.log(f'LAUNCHED default-no-key parent={pid} alive={c.detached_alive(pid)}')
    assert c.detached_alive(pid), 'detached parent not alive after spawn'
    c.log('PASS launch action (default command, provider absent)')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
