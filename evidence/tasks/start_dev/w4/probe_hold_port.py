# -*- coding: utf-8 -*-
"""w4 helper: hold a localhost port (test-only) to exercise occupied-port failure paths.

Usage: python probe_hold_port.py --port 5244 [--seconds 60]
Prints READY once bound; exits on timeout. Code-level deadline (default 60s, cap 120s).
"""
import argparse
import socket
import sys
import time


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, required=True)
    ap.add_argument('--seconds', type=float, default=60.0)
    args = ap.parse_args()
    seconds = max(1.0, min(120.0, float(args.seconds)))
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(('127.0.0.1', args.port))
        s.listen(5)
    except OSError as exc:
        print(f'BIND_FAIL {exc}', file=sys.stderr, flush=True)
        return 2
    print(f'READY {args.port}', flush=True)
    deadline = time.monotonic() + seconds
    try:
        while time.monotonic() < deadline:
            time.sleep(0.2)
    finally:
        s.close()
    print('DONE', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
