# -*- coding: utf-8 -*-
"""w4 default-prokaryon precondition probe.

Current environment: Cherry-deepseek.options.apiKey is EMPTY (external precondition).
Expected/product-correct behaviour = parent returns fast, explicit failed state, no orphan.
This probe does NOT claim end-to-end prokaryon readiness (that is BLOCKED on the key).
"""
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
    t0 = time.monotonic()
    proc, payload = c.run_start(args=['--json', '--no-kill'], timeout=90)
    elapsed = time.monotonic() - t0
    c.log(f'default-prokaryon rc={proc.returncode} wall={elapsed:.2f}s payload={payload}')
    assert payload is not None, f'no JSON; stderr={proc.stderr[-800:]}'

    if args.red:
        return c.red_assert_false(payload.get('status') in ('ready', 'degraded'),
                                  'apiKey-absent default run reported ready')

    assert elapsed < 30, f'parent not fast: {elapsed:.2f}s'
    assert proc.returncode != 0, f'expected nonzero, got {proc.returncode}'
    assert payload.get('status') == 'failed', f'status={payload.get("status")}'
    err = str(payload.get('error') or '')
    assert 'apiKey' in err, f'error={err}'
    st = c.read_json(c.state_path())
    assert st and st.get('status') == 'failed', f'state={st}'
    for p in c.DEV_PORTS:
        assert not c.port_listening(p), f'orphan listener {p}'
    c.assert_baseline_unchanged('default-prokaryon')
    c.log('PASS fail-fast + explicit error + no orphan; '
          'PRECONDITION=BLOCKED(provider_apiKey_absent) for prokaryon end-to-end')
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
