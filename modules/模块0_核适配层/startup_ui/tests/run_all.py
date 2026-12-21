"""Channel-A test runner with a code-level watchdog (adapter wraps it too)."""

from __future__ import annotations

import os
import pathlib
import sys
import threading

_HERE = pathlib.Path(__file__).resolve()
_PKG_PARENT = _HERE.parents[2]  # .../modules/模块0_核适配层
if str(_PKG_PARENT) not in sys.path:
    sys.path.insert(0, str(_PKG_PARENT))

WATCHDOG_S = 100.0
_done = threading.Event()


def _watchdog() -> None:
    if not _done.wait(WATCHDOG_S):
        print(f"run_all: watchdog fired after {WATCHDOG_S:.0f}s", file=sys.stderr)
        os._exit(124)


def main() -> int:
    import pytest

    threading.Thread(target=_watchdog, daemon=True).start()
    rc = pytest.main(
        [
            str(_HERE.parent),
            "-q",
            "--no-header",
            "-p",
            "no:cacheprovider",
        ]
    )
    _done.set()
    return int(rc)


if __name__ == "__main__":
    raise SystemExit(main())
