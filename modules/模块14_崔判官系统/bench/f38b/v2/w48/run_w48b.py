#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W48-b thin driver: timed equal-budget experiment into a run-scoped evidence dir.

Delegates to :mod:`equal_budget`.  Code-level deadline lives inside that module.
Offline only; reads the real f38-b traces; writes only into the evidence dir.
"""

from __future__ import annotations

import datetime as _dt
import os
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "..", ".."))
if WORKSPACE not in sys.path:
    sys.path.insert(0, WORKSPACE)

from modules.模块14_崔判官系统.bench.f38b.v2.w48 import equal_budget  # noqa: E402


def main() -> int:
    utc = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = os.path.join(WORKSPACE, "evidence", "tasks", "f38")
    out = os.path.join(base, "f38b_w48_b_%s" % utc)
    rep = equal_budget.run(base, out, n_seeds=60, n_seeds_selfcheck=40, deadline_s=110.0)
    print("[w48b] status=%s elapsed=%.1fs selfcheck_ok=%s red_green_ok=%s"
          % (rep.get("status"), rep.get("elapsed_s", -1),
             (rep.get("instrument_selfcheck") or {}).get("ok"),
             (rep.get("red_green") or {}).get("all_pairs_ok")))
    print("[w48b] evidence=%s" % out)
    return 0 if rep.get("status") == "completed" else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except BaseException as exc:  # noqa: BLE001
        print("INTERNAL_ERROR: %s: %s" % (type(exc).__name__, exc), file=sys.stderr)
        print(traceback.format_exc(), file=sys.stderr)
        raise SystemExit(1)
