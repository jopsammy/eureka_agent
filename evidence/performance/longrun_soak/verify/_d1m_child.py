# -*- coding: utf-8 -*-
"""Child process: run a cold catch_up on the given 1M DB copy and emit JSON.
Monitored by probe_d1_million.py (RSS gate / deadline handled by the parent).
"""
from __future__ import annotations

import json
import os
import sys
import time

REPO = r"D:\eureka_agent"
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from modules.模块i_EurekaProkaryon.readmodel.projector import ReadModelProjector  # noqa: E402


def main() -> int:
    db = sys.argv[1]
    t0 = time.perf_counter()
    p = ReadModelProjector(db)
    try:
        res = p.catch_up()
    finally:
        p.close()
    ms = round((time.perf_counter() - t0) * 1000.0, 3)
    print(json.dumps({"ms": ms, "applied": int(res.get("applied", 0)),
                      "skipped": int(res.get("skipped_out_of_order", 0))}))
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    raise SystemExit(main())
