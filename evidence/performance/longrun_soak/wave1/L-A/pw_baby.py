# -*- coding: utf-8 -*-
"""Parent-watchdog baby: starts REAL start_parent_watchdog(--parent-pid) then idles.

Writes its pid to --marker-file. When the parent dies the watchdog calls exit_fn
(default os._exit(0)) -> baby must disappear with no orphan.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="pw_baby")
    ap.add_argument("--parent-pid", type=int, required=True)
    ap.add_argument("--marker-file", required=True)
    ap.add_argument("--log", default="")
    args = ap.parse_args()

    module_dir = os.environ.get("MODULE0_DIR", "")
    if module_dir:
        sys.path.insert(0, module_dir)

    def _log(m: str) -> None:
        if args.log:
            try:
                with open(args.log, "a", encoding="utf-8") as fh:
                    fh.write("%s %s\n" % (time.strftime("%H:%M:%S"), m))
            except OSError:
                pass

    try:
        from u0_parent_watchdog import start_parent_watchdog
        start_parent_watchdog(args.parent_pid, interval_s=0.5,
                              logger=_log)
    except Exception as exc:  # noqa: BLE001
        _log("watchdog_start_failed: %r" % (exc,))
    with open(args.marker_file, "w", encoding="utf-8") as fh:
        fh.write(str(os.getpid()))
    _log("baby_up pid=%d parent=%d" % (os.getpid(), args.parent_pid))
    while True:
        time.sleep(1.0)


if __name__ == "__main__":
    sys.exit(main())
