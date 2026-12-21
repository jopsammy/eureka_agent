# -*- coding: utf-8 -*-
"""w4 launch probe (HSG failure): detached start with EUREKA_HSG_PORT=8789 + FAIL_HSG hook."""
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
    c.reset_state_files()
    if args.red:
        return c.red_assert_false(c.hsg_summary_ok(c.OWNED_HSG),
                                  '8789 already healthy before failure launch')
    pid, out_path, err_path = c.spawn_detached(
        tag='hsg-fail-green',
        extra_env={'EUREKA_HSG_PORT': c.OWNED_HSG,
                   'EUREKA_START_DEV_TEST_FAIL_HSG': '1'})
    meta = {'parentPid': pid, 'out': out_path, 'err': err_path,
            'hsgPort': c.OWNED_HSG, 'hook': 'FAIL_HSG'}
    meta_path = os.path.join(c.W4, 'evidence', 'launch', 'hsg_fail_meta.json')
    os.makedirs(os.path.dirname(meta_path), exist_ok=True)
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    time.sleep(0.8)
    c.log(f'LAUNCHED hsg-fail parent={pid} alive={c.detached_alive(pid)}')
    assert c.detached_alive(pid), 'detached parent not alive after spawn'
    c.log('PASS launch action (HSG-failure variant)')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except AssertionError as exc:
        print(f'FAIL {exc}', file=sys.stderr)
        raise SystemExit(1)
