# -*- coding: utf-8 -*-
"""w4 stop probe: --stop releases only this instance's ports/PIDs; shared surface untouched."""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--red', action='store_true')
    ap.add_argument('--hsg-port', type=int, default=None)
    ap.add_argument('--offset', default=c.OFFSET)
    args = ap.parse_args()

    proc, payload = c.run_start(args=['--stop', '--json'], timeout=90, offset=args.offset)
    c.log(f'stop rc={proc.returncode} payload={payload}')
    assert payload is not None, f'no JSON; stderr={proc.stderr[-500:]}'

    if args.red:
        return c.red_assert_false(c.port_listening(c.vite_port(args.offset)),
                                  'vite still listening after stop')

    assert proc.returncode == 0, f'stop exit {proc.returncode}'
    assert payload.get('status') == 'stopped', f'status={payload.get("status")}'
    assert payload.get('ports_released') is True, 'ports not released'
    for p in (payload.get('instance_ports') or []):
        assert not c.port_listening(p), f'owned port {p} still listening'
    if args.hsg_port:
        assert not c.port_listening(args.hsg_port), \
            f'owned HSG port {args.hsg_port} still listening'
    st = c.read_json(c.state_path(args.offset))
    assert st and st.get('status') == 'stopped', f'state not stopped: {st}'
    c.assert_baseline_unchanged('stop')
    c.log(f'PASS stop: owned ports released; shared intact; killed={payload.get("killed")}')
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
