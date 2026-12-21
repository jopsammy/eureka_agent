# -*- coding: utf-8 -*-
"""w4 --require-provider: provider absent must fail loudly (no dev start, no orphan)."""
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
    c.reset_state_files(c.OFFSET_DEFAULT)
    t0 = time.monotonic()
    proc, payload = c.run_start(
        args=['--json', '--no-kill', '--require-provider'],
        offset=c.OFFSET_DEFAULT, timeout=60)
    elapsed = time.monotonic() - t0
    c.log(f'require-provider rc={proc.returncode} elapsed={elapsed:.2f}s payload={payload}')
    assert payload is not None, f'no JSON; stderr={proc.stderr[-500:]}'

    if args.red:
        return c.red_assert_false(proc.returncode == 0,
                                  '--require-provider exited 0 with absent key')

    assert proc.returncode != 0, f'expected nonzero, got {proc.returncode}'
    assert payload.get('status') == 'failed', f'status={payload.get("status")}'
    err = str(payload.get('error') or '')
    assert 'require-provider' in err, f'error={err}'
    assert 'apiKey' in err, f'error={err}'
    assert elapsed < 30, f'fail-loud too slow: {elapsed:.2f}s'
    for p in c.DEV72_PORTS:
        assert not c.port_listening(p), f'dev port {p} listening after require-provider fail'
    st = c.read_json(c.state_path(c.OFFSET_DEFAULT))
    assert st and st.get('status') == 'failed', f'state={st}'
    c.assert_baseline_unchanged('require-provider')
    c.log('PASS --require-provider: explicit fail, no dev, no orphan, shared intact')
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
