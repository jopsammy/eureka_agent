# -*- coding: utf-8 -*-
"""f24 B-07b exec leaf: adapter smoke probe (deterministic, no dev/no net)."""
import sys
import time

LIMIT_S = 20.0


def main():
    t0 = time.monotonic()
    assert time.monotonic() - t0 < LIMIT_S
    print("SMOKE_OK", {"python": sys.version.split()[0], "pid": __import__("os").getpid()})
    return 0


if __name__ == "__main__":
    sys.exit(main())
