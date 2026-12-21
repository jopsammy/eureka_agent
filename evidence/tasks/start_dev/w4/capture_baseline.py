# -*- coding: utf-8 -*-
"""Capture the shared-surface baseline (read-only) for w4 probes."""
import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w4_common as c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', default=c.BASELINE)
    args = ap.parse_args()
    data = {
        'capturedAt': time_now(),
        'ports': list(c.SHARED_PORTS),
        'owners': c.owners(c.SHARED_PORTS),
        'dev59Expected': {'vite': 5232, 'api': 23392, 'cdp': 9392,
                          'bridge': 8770, 'kernel': 23336, 'hsg': 8779},
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(json.dumps(data, ensure_ascii=False))
    missing = [p for p, pid in data['owners'].items() if not pid]
    if missing:
        print(f'WARN not listening: {missing}', file=sys.stderr)
    return 0


def time_now():
    import datetime
    return datetime.datetime.now().astimezone().isoformat(timespec='seconds')


if __name__ == '__main__':
    raise SystemExit(main())
